import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import logging
import importlib
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
import pandas as pd
import numpy as np

from src.database.schema import Database
import config


class MultiStrategyBacktester:
    def __init__(self, initial_balance: float = config.INITIAL_BALANCE):
        self.db = Database()
        self.initial_balance = initial_balance
        self.logger = logging.getLogger(__name__)
        
    def load_strategy(self, strategy_name: str, args: Dict = None):
        """Dynamically load a strategy from the strategy folder"""
        try:
            module = importlib.import_module(f'strategy.{strategy_name}')
            strategy_class = getattr(module, strategy_name)
            return strategy_class(args or {})
        except Exception as e:
            self.logger.error(f"Failed to load strategy {strategy_name}: {e}")
            return None
    
    def prepare_data_for_strategy(self, symbol: str, exchange: str, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """Prepare data in the format expected by strategies"""
        start_ts = int(start_date.timestamp())
        end_ts = int(end_date.timestamp())
        
        with self.db.get_connection() as conn:
            query = """
                SELECT timestamp, open, high, low, close, volume
                FROM market_data
                WHERE symbol = ? AND exchange = ? 
                AND timestamp >= ? AND timestamp <= ?
                ORDER BY timestamp
            """
            df = pd.read_sql_query(query, conn, params=(symbol, exchange, start_ts, end_ts))
            
        if df.empty:
            return df
            
        # Convert timestamp to datetime
        df['date'] = pd.to_datetime(df['timestamp'], unit='s')
        df.set_index('date', inplace=True)
        
        # Rename columns to match strategy expectations
        df.rename(columns={
            'open': 'o',
            'high': 'h', 
            'low': 'l',
            'close': 'c',
            'volume': 'v'
        }, inplace=True)
        
        return df
    
    def run_strategy_backtest(
        self,
        strategy_name: str,
        strategy_args: Dict = None,
        symbols: List[str] = None,
        start_date: datetime = None,
        end_date: datetime = None,
        exchange: str = 'binance'
    ) -> Dict:
        """Run backtest for a specific strategy"""
        
        if not symbols:
            symbols = config.DEFAULT_SYMBOLS[:5]
            
        if not end_date:
            end_date = datetime.now()
        if not start_date:
            start_date = end_date - timedelta(days=30)
            
        self.logger.info(f"Running {strategy_name} backtest from {start_date} to {end_date}")
        
        # Load strategy
        strategy = self.load_strategy(strategy_name, strategy_args)
        if not strategy:
            return {'error': f'Failed to load strategy {strategy_name}'}
        
        # Initialize portfolio
        portfolio = {
            'cash': self.initial_balance,
            'positions': {},
            'trades': [],
            'equity_curve': []
        }
        
        all_signals = []
        
        # Process each symbol
        for symbol in symbols:
            self.logger.info(f"Processing {symbol}...")
            
            # Get data
            df = self.prepare_data_for_strategy(symbol, exchange, start_date, end_date)
            if df.empty:
                continue
                
            # Convert to format expected by strategies
            data = {
                'date': df.index.to_numpy(),
                'o': df['o'].to_numpy(),
                'h': df['h'].to_numpy(),
                'l': df['l'].to_numpy(),
                'c': df['c'].to_numpy(),
                'v': df['v'].to_numpy()
            }
            
            try:
                # Get buy signals
                buy_signals = strategy.find(data)
                
                # Get sell signals if available
                sell_signals = None
                if hasattr(strategy, 'findSell'):
                    sell_signals = strategy.findSell(data)
                
                # Process signals
                for i in range(len(df)):
                    date = df.index[i]
                    
                    # Check for sell signal first
                    if symbol in portfolio['positions'] and sell_signals is not None and i < len(sell_signals):
                        if sell_signals[i]:
                            self._close_position(portfolio, symbol, df.iloc[i]['c'], date, 'SELL_SIGNAL')
                    
                    # Check for buy signal
                    if symbol not in portfolio['positions'] and i < len(buy_signals):
                        if buy_signals[i] and len(portfolio['positions']) < config.MAX_POSITIONS:
                            self._open_position(portfolio, symbol, df.iloc[i]['c'], date, strategy_name)
                    
                    # Apply stop loss and take profit
                    if symbol in portfolio['positions']:
                        position = portfolio['positions'][symbol]
                        current_price = df.iloc[i]['c']
                        
                        # Check stop loss
                        if current_price <= position['stop_loss']:
                            self._close_position(portfolio, symbol, current_price, date, 'STOP_LOSS')
                        # Check take profit
                        elif current_price >= position['take_profit']:
                            self._close_position(portfolio, symbol, current_price, date, 'TAKE_PROFIT')
                
                # Record signals for analysis
                all_signals.append({
                    'symbol': symbol,
                    'buy_count': int(np.sum(buy_signals)) if buy_signals is not None else 0,
                    'sell_count': int(np.sum(sell_signals)) if sell_signals is not None else 0
                })
                
            except Exception as e:
                self.logger.error(f"Error processing {symbol}: {e}")
                continue
        
        # Close all remaining positions
        symbols_to_close = list(portfolio['positions'].keys())
        for symbol in symbols_to_close:
            df = self.prepare_data_for_strategy(symbol, exchange, start_date, end_date)
            if not df.empty:
                self._close_position(portfolio, symbol, df.iloc[-1]['c'], df.index[-1], 'END_OF_TEST')
        
        # Calculate performance metrics
        metrics = self._calculate_performance_metrics(portfolio)
        
        return {
            'strategy': strategy_name,
            'args': strategy_args,
            'metrics': metrics,
            'trades': portfolio['trades'],
            'signals': all_signals
        }
    
    def _open_position(self, portfolio: Dict, symbol: str, price: float, date: datetime, strategy: str):
        """Open a new position"""
        position_size = portfolio['cash'] * (config.POSITION_SIZE_PERCENT / 100)
        
        if position_size > portfolio['cash']:
            return
            
        shares = position_size / price
        
        portfolio['positions'][symbol] = {
            'entry_price': price,
            'shares': shares,
            'entry_time': date,
            'stop_loss': price * (1 - config.STOP_LOSS_PERCENT / 100),
            'take_profit': price * (1 + config.TAKE_PROFIT_PERCENT / 100),
            'strategy': strategy
        }
        
        portfolio['cash'] -= position_size
        
    def _close_position(self, portfolio: Dict, symbol: str, price: float, date: datetime, reason: str):
        """Close a position"""
        if symbol not in portfolio['positions']:
            return
            
        position = portfolio['positions'].pop(symbol)
        
        # Calculate P&L
        entry_value = position['shares'] * position['entry_price']
        exit_value = position['shares'] * price
        pnl = exit_value - entry_value
        pnl_percent = (pnl / entry_value) * 100
        
        # Update cash
        portfolio['cash'] += exit_value
        
        # Record trade
        trade = {
            'symbol': symbol,
            'entry_time': position['entry_time'],
            'entry_price': position['entry_price'],
            'exit_time': date,
            'exit_price': price,
            'shares': position['shares'],
            'pnl': pnl,
            'pnl_percent': pnl_percent,
            'reason': reason,
            'strategy': position['strategy']
        }
        
        portfolio['trades'].append(trade)
        
    def _calculate_performance_metrics(self, portfolio: Dict) -> Dict:
        """Calculate performance metrics"""
        trades = portfolio['trades']
        
        if not trades:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'total_pnl': 0,
                'total_return': 0,
                'average_win': 0,
                'average_loss': 0,
                'profit_factor': 0,
                'final_equity': self.initial_balance
            }
        
        # Basic metrics
        winning_trades = [t for t in trades if t['pnl'] > 0]
        losing_trades = [t for t in trades if t['pnl'] <= 0]
        
        total_pnl = sum(t['pnl'] for t in trades)
        total_return = (total_pnl / self.initial_balance) * 100
        
        # Win/loss metrics
        win_rate = len(winning_trades) / len(trades) * 100
        avg_win = sum(t['pnl'] for t in winning_trades) / len(winning_trades) if winning_trades else 0
        avg_loss = sum(t['pnl'] for t in losing_trades) / len(losing_trades) if losing_trades else 0
        
        # Exit reason breakdown
        exit_reasons = {}
        for trade in trades:
            reason = trade.get('reason', 'UNKNOWN')
            exit_reasons[reason] = exit_reasons.get(reason, 0) + 1
        
        return {
            'total_trades': len(trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'total_return': total_return,
            'average_win': avg_win,
            'average_loss': avg_loss,
            'profit_factor': abs(avg_win / avg_loss) if avg_loss != 0 else 0,
            'final_equity': portfolio['cash'],
            'exit_reasons': exit_reasons
        }
    
    def compare_strategies(
        self,
        strategies: List[Dict[str, Any]],
        symbols: List[str] = None,
        start_date: datetime = None,
        end_date: datetime = None
    ) -> List[Dict]:
        """Compare multiple strategies"""
        results = []
        
        for strategy_config in strategies:
            strategy_name = strategy_config['name']
            strategy_args = strategy_config.get('args', {})
            
            self.logger.info(f"\nTesting {strategy_name} with args: {strategy_args}")
            
            result = self.run_strategy_backtest(
                strategy_name=strategy_name,
                strategy_args=strategy_args,
                symbols=symbols,
                start_date=start_date,
                end_date=end_date
            )
            
            results.append(result)
        
        return results