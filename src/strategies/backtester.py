import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pandas as pd

from src.database.schema import Database
from src.strategies.momentum_strategy import MomentumStrategy
from src.utils.indicators import TechnicalIndicators
import config


class Backtester:
    def __init__(self, initial_balance: float = config.INITIAL_BALANCE):
        self.db = Database()
        self.strategy = MomentumStrategy()
        self.indicators = TechnicalIndicators()
        self.initial_balance = initial_balance
        self.logger = logging.getLogger(__name__)
        
    def run_backtest(
        self, 
        symbols: List[str] = None,
        start_date: datetime = None,
        end_date: datetime = None,
        exchange: str = 'binance'
    ) -> Dict:
        """Run backtest on historical data"""
        
        if not symbols:
            symbols = config.DEFAULT_SYMBOLS[:10]
            
        if not end_date:
            end_date = datetime.now()
        if not start_date:
            start_date = end_date - timedelta(days=30)
            
        self.logger.info(f"Running backtest from {start_date} to {end_date}")
        
        # Initialize portfolio
        portfolio = {
            'cash': self.initial_balance,
            'positions': {},
            'trades': [],
            'equity_curve': []
        }
        
        # Get all timestamps in range
        start_ts = int(start_date.timestamp())
        end_ts = int(end_date.timestamp())
        
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DISTINCT timestamp 
                FROM market_data 
                WHERE timestamp >= ? AND timestamp <= ?
                ORDER BY timestamp
            """, (start_ts, end_ts))
            
            timestamps = [row[0] for row in cursor.fetchall()]
            
        self.logger.info(f"Processing {len(timestamps)} time periods...")
        
        # Process each timestamp
        for i, timestamp in enumerate(timestamps):
            if i % 100 == 0:
                self.logger.debug(f"Processing timestamp {i}/{len(timestamps)}")
                
            # Check for exit signals on existing positions
            self._check_exits(portfolio, timestamp, exchange)
            
            # Skip signal generation if max positions reached
            if len(portfolio['positions']) >= config.MAX_POSITIONS:
                continue
                
            # Look for entry signals
            for symbol in symbols:
                if symbol in portfolio['positions']:
                    continue  # Already have position
                    
                signal = self._check_entry_signal(symbol, timestamp, exchange)
                if signal:
                    self._open_position(portfolio, signal, timestamp)
            
            # Record equity
            equity = self._calculate_equity(portfolio, timestamp, exchange)
            portfolio['equity_curve'].append({
                'timestamp': timestamp,
                'equity': equity,
                'cash': portfolio['cash'],
                'positions': len(portfolio['positions'])
            })
        
        # Close all remaining positions at end
        self._close_all_positions(portfolio, timestamps[-1], exchange)
        
        # Calculate performance metrics
        metrics = self._calculate_performance_metrics(portfolio)
        
        return {
            'metrics': metrics,
            'trades': portfolio['trades'],
            'equity_curve': portfolio['equity_curve']
        }
    
    def _check_entry_signal(self, symbol: str, timestamp: int, exchange: str) -> Optional[Dict]:
        """Check if there's an entry signal at this timestamp"""
        # Get historical data up to this point
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get last 100 candles before this timestamp
            cursor.execute("""
                SELECT timestamp, open, high, low, close, volume
                FROM market_data
                WHERE symbol = ? AND exchange = ? AND timestamp <= ?
                ORDER BY timestamp DESC
                LIMIT 100
            """, (symbol, exchange, timestamp))
            
            data = cursor.fetchall()
            
            if len(data) < 50:  # Need minimum data
                return None
                
            # Reverse to get chronological order
            data = list(reversed(data))
            
            # Extract arrays
            closes = [row[4] for row in data]
            volumes = [row[5] for row in data]
            current_price = closes[-1]
            current_volume = volumes[-1]
            
            # Calculate indicators
            rsi = self.indicators.calculate_rsi(closes)
            volume_ratio = self.indicators.calculate_volume_ratio(volumes[:-1], current_volume)
            breakout = self.indicators.detect_breakout(closes)
            momentum = self.indicators.calculate_momentum(closes)
            
            # Calculate momentum score (without social sentiment for backtest)
            volume_score = min(volume_ratio / config.VOLUME_SPIKE_THRESHOLD, 2.0) * 0.4
            breakout_score = 1.0 if breakout else 0.0
            
            rsi_score = 0.0
            if rsi:
                if 40 <= rsi <= 70:
                    rsi_score = 1.0
                elif 30 <= rsi < 40 or 70 < rsi <= 80:
                    rsi_score = 0.5
                    
            momentum_score_component = 0.0
            if momentum and momentum > 0:
                momentum_score_component = min(momentum / 5.0, 1.0)
                
            # Total score (adjusted without social sentiment)
            total_score = (
                volume_score +
                breakout_score * 0.35 +
                rsi_score * 0.15 +
                momentum_score_component * 0.1
            )
            
            if total_score >= 0.65:  # Slightly lower threshold for backtest
                return {
                    'symbol': symbol,
                    'score': total_score,
                    'price': current_price,
                    'volume_ratio': volume_ratio,
                    'rsi': rsi,
                    'momentum': momentum,
                    'breakout': breakout
                }
                
        return None
    
    def _open_position(self, portfolio: Dict, signal: Dict, timestamp: int):
        """Open a new position"""
        position_size = portfolio['cash'] * (config.POSITION_SIZE_PERCENT / 100)
        
        if position_size > portfolio['cash']:
            return  # Not enough cash
            
        entry_price = signal['price']
        shares = position_size / entry_price
        
        portfolio['positions'][signal['symbol']] = {
            'entry_price': entry_price,
            'shares': shares,
            'entry_time': timestamp,
            'stop_loss': entry_price * (1 - config.STOP_LOSS_PERCENT / 100),
            'take_profit': entry_price * (1 + config.TAKE_PROFIT_PERCENT / 100),
            'signal': signal
        }
        
        portfolio['cash'] -= position_size
        
        self.logger.debug(f"Opened position: {signal['symbol']} at ${entry_price:.2f}")
    
    def _check_exits(self, portfolio: Dict, timestamp: int, exchange: str):
        """Check if any positions should be closed"""
        positions_to_close = []
        
        for symbol, position in portfolio['positions'].items():
            # Get current price
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT close FROM market_data
                    WHERE symbol = ? AND exchange = ? AND timestamp = ?
                """, (symbol, exchange, timestamp))
                
                result = cursor.fetchone()
                if not result:
                    continue
                    
                current_price = result[0]
                
                # Check stop loss or take profit
                if current_price <= position['stop_loss'] or current_price >= position['take_profit']:
                    positions_to_close.append((symbol, current_price))
        
        # Close positions
        for symbol, exit_price in positions_to_close:
            self._close_position(portfolio, symbol, exit_price, timestamp)
    
    def _close_position(self, portfolio: Dict, symbol: str, exit_price: float, timestamp: int):
        """Close a position and record the trade"""
        position = portfolio['positions'].pop(symbol)
        
        # Calculate P&L
        entry_value = position['shares'] * position['entry_price']
        exit_value = position['shares'] * exit_price
        pnl = exit_value - entry_value
        pnl_percent = (pnl / entry_value) * 100
        
        # Update cash
        portfolio['cash'] += exit_value
        
        # Record trade
        trade = {
            'symbol': symbol,
            'entry_time': position['entry_time'],
            'entry_price': position['entry_price'],
            'exit_time': timestamp,
            'exit_price': exit_price,
            'shares': position['shares'],
            'pnl': pnl,
            'pnl_percent': pnl_percent,
            'signal_score': position['signal']['score']
        }
        
        portfolio['trades'].append(trade)
        
        self.logger.debug(f"Closed {symbol}: P&L ${pnl:.2f} ({pnl_percent:.1f}%)")
    
    def _close_all_positions(self, portfolio: Dict, timestamp: int, exchange: str):
        """Close all open positions at market price"""
        symbols = list(portfolio['positions'].keys())
        
        for symbol in symbols:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT close FROM market_data
                    WHERE symbol = ? AND exchange = ? AND timestamp <= ?
                    ORDER BY timestamp DESC
                    LIMIT 1
                """, (symbol, exchange, timestamp))
                
                result = cursor.fetchone()
                if result:
                    self._close_position(portfolio, symbol, result[0], timestamp)
    
    def _calculate_equity(self, portfolio: Dict, timestamp: int, exchange: str) -> float:
        """Calculate total portfolio value"""
        equity = portfolio['cash']
        
        for symbol, position in portfolio['positions'].items():
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT close FROM market_data
                    WHERE symbol = ? AND exchange = ? AND timestamp = ?
                """, (symbol, exchange, timestamp))
                
                result = cursor.fetchone()
                if result:
                    equity += position['shares'] * result[0]
                    
        return equity
    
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
                'sharpe_ratio': 0,
                'max_drawdown': 0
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
        
        # Calculate Sharpe ratio from equity curve
        returns = []
        equity_curve = portfolio['equity_curve']
        for i in range(1, len(equity_curve)):
            daily_return = (equity_curve[i]['equity'] - equity_curve[i-1]['equity']) / equity_curve[i-1]['equity']
            returns.append(daily_return)
            
        if returns:
            avg_return = sum(returns) / len(returns)
            std_return = (sum((r - avg_return) ** 2 for r in returns) / len(returns)) ** 0.5
            sharpe_ratio = (avg_return / std_return * (252 ** 0.5)) if std_return > 0 else 0
        else:
            sharpe_ratio = 0
            
        # Calculate max drawdown
        max_drawdown = 0
        peak = self.initial_balance
        
        for point in equity_curve:
            if point['equity'] > peak:
                peak = point['equity']
            drawdown = (peak - point['equity']) / peak * 100
            max_drawdown = max(max_drawdown, drawdown)
        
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
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'final_equity': equity_curve[-1]['equity'] if equity_curve else self.initial_balance
        }