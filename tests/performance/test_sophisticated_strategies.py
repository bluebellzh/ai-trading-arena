#!/usr/bin/env python3
import sys
from pathlib import Path
# Add project root to path (go up 2 levels from tests/performance/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple

from src.database.schema import Database
import config


class SupertrendStrategy:
    """ATR-based trend following strategy"""
    def __init__(self, period=10, multiplier=3):
        self.period = period
        self.multiplier = multiplier
    
    def calculate(self, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> Dict:
        # Calculate ATR
        tr = np.maximum(high - low, 
                       np.maximum(abs(high - np.roll(close, 1)), 
                                 abs(low - np.roll(close, 1))))
        atr = pd.Series(tr).rolling(self.period).mean().to_numpy()
        
        # Basic bands
        hl_avg = (high + low) / 2
        upper = hl_avg + (self.multiplier * atr)
        lower = hl_avg - (self.multiplier * atr)
        
        # Initialize trend
        trend = np.zeros(len(close))
        trend[0] = 1
        
        # Calculate Supertrend
        for i in range(1, len(close)):
            if close[i] <= upper[i]:
                if close[i] >= lower[i]:
                    trend[i] = trend[i-1]
                else:
                    trend[i] = -1
            else:
                trend[i] = 1
                
        return {'trend': trend, 'upper': upper, 'lower': lower}
    
    def get_signals(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        result = self.calculate(data['high'].values, data['low'].values, data['close'].values)
        trend = result['trend']
        
        # Buy when trend changes from -1 to 1
        buy_signals = np.zeros(len(trend), dtype=bool)
        sell_signals = np.zeros(len(trend), dtype=bool)
        
        for i in range(1, len(trend)):
            if trend[i] == 1 and trend[i-1] == -1:
                buy_signals[i] = True
            elif trend[i] == -1 and trend[i-1] == 1:
                sell_signals[i] = True
                
        return buy_signals, sell_signals


class QQEStrategy:
    """Quantitative Qualitative Estimation"""
    def __init__(self, rsi_period=14, sf=5):
        self.rsi_period = rsi_period
        self.sf = sf  # Smoothing factor
    
    def calculate_rsi(self, prices: np.ndarray) -> np.ndarray:
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gains = pd.Series(gains).rolling(self.rsi_period).mean()
        avg_losses = pd.Series(losses).rolling(self.rsi_period).mean()
        
        rs = avg_gains / avg_losses
        rsi = 100 - (100 / (1 + rs))
        
        return rsi.fillna(50).values
    
    def calculate(self, close: np.ndarray) -> Dict:
        # Calculate RSI
        rsi = self.calculate_rsi(close)
        
        # Smooth RSI
        rsi_ma = pd.Series(rsi).ewm(span=self.sf, adjust=False).mean().values
        
        # Calculate QQE
        atr_rsi = pd.Series(abs(rsi_ma[1:] - rsi_ma[:-1])).rolling(27).mean()
        atr_rsi = pd.Series(atr_rsi).ewm(span=27, adjust=False).mean().fillna(0).values
        
        # Create bands
        factor = 4.236
        upper = rsi_ma[1:] + factor * atr_rsi
        lower = rsi_ma[1:] - factor * atr_rsi
        
        return {'rsi_ma': rsi_ma, 'upper': upper, 'lower': lower}
    
    def get_signals(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        close = data['close'].values
        
        if len(close) < self.rsi_period + 10:
            return np.zeros(len(close), dtype=bool), np.zeros(len(close), dtype=bool)
        
        result = self.calculate(close)
        rsi_ma = result['rsi_ma']
        
        # Buy when RSI_MA crosses above 50, sell when crosses below 50
        buy_signals = np.zeros(len(close), dtype=bool)
        sell_signals = np.zeros(len(close), dtype=bool)
        
        for i in range(1, len(rsi_ma)):
            if i >= len(buy_signals):
                break
            if rsi_ma[i] > 50 and rsi_ma[i-1] <= 50:
                buy_signals[i] = True
            elif rsi_ma[i] < 50 and rsi_ma[i-1] >= 50:
                sell_signals[i] = True
                
        return buy_signals, sell_signals


class MoneyFlowStrategy:
    """Money Flow with volume analysis"""
    def __init__(self, period=14):
        self.period = period
    
    def calculate_mfi(self, high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray) -> np.ndarray:
        # Typical price
        typical_price = (high + low + close) / 3
        
        # Money flow
        money_flow = typical_price * volume
        
        # Positive and negative money flow
        positive_flow = np.zeros(len(close))
        negative_flow = np.zeros(len(close))
        
        for i in range(1, len(close)):
            if typical_price[i] > typical_price[i-1]:
                positive_flow[i] = money_flow[i]
            else:
                negative_flow[i] = money_flow[i]
        
        # Calculate MFI
        positive_sum = pd.Series(positive_flow).rolling(self.period).sum()
        negative_sum = pd.Series(negative_flow).rolling(self.period).sum()
        
        mfi = 100 - (100 / (1 + positive_sum / negative_sum))
        
        return mfi.fillna(50).values
    
    def get_signals(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        mfi = self.calculate_mfi(data['high'].values, data['low'].values, 
                                data['close'].values, data['volume'].values)
        
        # Buy on oversold bounce, sell on overbought
        buy_signals = np.zeros(len(mfi), dtype=bool)
        sell_signals = np.zeros(len(mfi), dtype=bool)
        
        for i in range(1, len(mfi)):
            # Buy when MFI crosses above 20
            if mfi[i] > 20 and mfi[i-1] <= 20:
                buy_signals[i] = True
            # Sell when MFI crosses below 80
            elif mfi[i] < 80 and mfi[i-1] >= 80:
                sell_signals[i] = True
                
        return buy_signals, sell_signals


class TDSequentialStrategy:
    """Tom DeMark Sequential"""
    def __init__(self, countdown_target=9):
        self.countdown_target = countdown_target
    
    def calculate_td_sequential(self, close: np.ndarray) -> Dict:
        # Setup phase
        setup_count = np.zeros(len(close))
        
        for i in range(4, len(close)):
            # Bullish setup (closes less than 4 bars earlier)
            if close[i] < close[i-4]:
                if setup_count[i-1] > 0:
                    setup_count[i] = setup_count[i-1] + 1
                else:
                    setup_count[i] = 1
            # Bearish setup
            elif close[i] > close[i-4]:
                if setup_count[i-1] < 0:
                    setup_count[i] = setup_count[i-1] - 1
                else:
                    setup_count[i] = -1
            else:
                setup_count[i] = 0
                
        return {'setup': setup_count}
    
    def get_signals(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        close = data['close'].values
        result = self.calculate_td_sequential(close)
        setup = result['setup']
        
        buy_signals = np.zeros(len(close), dtype=bool)
        sell_signals = np.zeros(len(close), dtype=bool)
        
        # Buy after 9+ bullish setup bars
        # Sell after 9+ bearish setup bars
        for i in range(len(setup)):
            if setup[i] >= self.countdown_target:
                buy_signals[i] = True
            elif setup[i] <= -self.countdown_target:
                sell_signals[i] = True
                
        return buy_signals, sell_signals


class VolumeProfileStrategy:
    """Volume-based strategy similar to HDLY"""
    def __init__(self, lookback=20, volume_threshold=2.0):
        self.lookback = lookback
        self.volume_threshold = volume_threshold
    
    def calculate_vwap(self, high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray) -> np.ndarray:
        typical_price = (high + low + close) / 3
        vwap = pd.Series(typical_price * volume).rolling(self.lookback).sum() / pd.Series(volume).rolling(self.lookback).sum()
        return vwap.fillna(method='ffill').values
    
    def get_signals(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        high = data['high'].values
        low = data['low'].values
        close = data['close'].values
        volume = data['volume'].values
        
        vwap = self.calculate_vwap(high, low, close, volume)
        avg_volume = pd.Series(volume).rolling(self.lookback).mean().values
        
        buy_signals = np.zeros(len(close), dtype=bool)
        sell_signals = np.zeros(len(close), dtype=bool)
        
        for i in range(self.lookback, len(close)):
            # Buy when price below VWAP with volume spike
            if close[i] < vwap[i] * 0.98 and volume[i] > avg_volume[i] * self.volume_threshold:
                buy_signals[i] = True
            # Sell when price above VWAP with volume spike
            elif close[i] > vwap[i] * 1.02 and volume[i] > avg_volume[i] * self.volume_threshold:
                sell_signals[i] = True
                
        return buy_signals, sell_signals


class CCIStrategy:
    """Commodity Channel Index - similar to HeiMa"""
    def __init__(self, period=20, oversold=-100, overbought=100):
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
    
    def calculate_cci(self, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
        typical_price = (high + low + close) / 3
        sma = pd.Series(typical_price).rolling(self.period).mean()
        
        # Mean deviation
        mad = pd.Series(typical_price).rolling(self.period).apply(
            lambda x: np.mean(np.abs(x - np.mean(x)))
        )
        
        cci = (typical_price - sma) / (0.015 * mad)
        
        return cci.fillna(0).values
    
    def get_signals(self, data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        cci = self.calculate_cci(data['high'].values, data['low'].values, data['close'].values)
        
        buy_signals = np.zeros(len(cci), dtype=bool)
        sell_signals = np.zeros(len(cci), dtype=bool)
        
        for i in range(1, len(cci)):
            # Buy when CCI crosses above oversold
            if cci[i] > self.oversold and cci[i-1] <= self.oversold:
                buy_signals[i] = True
            # Sell when CCI crosses below overbought
            elif cci[i] < self.overbought and cci[i-1] >= self.overbought:
                sell_signals[i] = True
                
        return buy_signals, sell_signals


def run_sophisticated_backtest(strategy_name, strategy, symbols, start_date, end_date):
    """Run backtest for sophisticated strategies with both buy and sell signals"""
    db = Database()
    initial_balance = 10000
    results = {
        'strategy': strategy_name,
        'trades': [],
        'total_pnl': 0,
        'positions': {}
    }
    
    for symbol in symbols:
        # Get data
        start_ts = int(start_date.timestamp())
        end_ts = int(end_date.timestamp())
        
        with db.get_connection() as conn:
            query = """
                SELECT timestamp, open, high, low, close, volume
                FROM market_data
                WHERE symbol = ? AND timestamp >= ? AND timestamp <= ?
                ORDER BY timestamp
            """
            df = pd.read_sql_query(query, conn, params=(symbol, start_ts, end_ts))
            
        if df.empty or len(df) < 50:  # Need minimum data
            continue
        
        # Get signals
        buy_signals, sell_signals = strategy.get_signals(df)
        
        # Track position
        position = None
        
        for i in range(len(df)):
            current_price = df.iloc[i]['close']
            
            # Check for exit signal or stop loss/take profit
            if position is not None:
                # Strategy sell signal
                if sell_signals[i]:
                    # Close position
                    pnl = (current_price - position['entry_price']) / position['entry_price'] * 100
                    results['trades'].append({
                        'symbol': symbol,
                        'entry_price': position['entry_price'],
                        'exit_price': current_price,
                        'pnl_percent': pnl,
                        'exit_reason': 'SIGNAL'
                    })
                    position = None
                    continue
                
                # Stop loss
                if current_price <= position['stop_loss']:
                    pnl = (position['stop_loss'] - position['entry_price']) / position['entry_price'] * 100
                    results['trades'].append({
                        'symbol': symbol,
                        'entry_price': position['entry_price'],
                        'exit_price': position['stop_loss'],
                        'pnl_percent': pnl,
                        'exit_reason': 'STOP_LOSS'
                    })
                    position = None
                    continue
                
                # Take profit
                if current_price >= position['take_profit']:
                    pnl = (position['take_profit'] - position['entry_price']) / position['entry_price'] * 100
                    results['trades'].append({
                        'symbol': symbol,
                        'entry_price': position['entry_price'],
                        'exit_price': position['take_profit'],
                        'pnl_percent': pnl,
                        'exit_reason': 'TAKE_PROFIT'
                    })
                    position = None
                    continue
            
            # Check for entry signal
            if position is None and buy_signals[i]:
                position = {
                    'entry_price': current_price,
                    'stop_loss': current_price * (1 - config.STOP_LOSS_PERCENT / 100),
                    'take_profit': current_price * (1 + config.TAKE_PROFIT_PERCENT / 100)
                }
    
    # Calculate metrics
    if not results['trades']:
        return {
            'strategy': strategy_name,
            'total_trades': 0,
            'win_rate': 0,
            'avg_pnl': 0,
            'total_return': 0,
            'profit_factor': 0,
            'exit_breakdown': {}
        }
    
    trades = results['trades']
    winning_trades = [t for t in trades if t['pnl_percent'] > 0]
    losing_trades = [t for t in trades if t['pnl_percent'] <= 0]
    
    # Exit reason breakdown
    exit_breakdown = {}
    for trade in trades:
        reason = trade['exit_reason']
        exit_breakdown[reason] = exit_breakdown.get(reason, 0) + 1
    
    # Calculate returns (compound)
    total_return = 1.0
    for trade in trades:
        total_return *= (1 + trade['pnl_percent'] / 100)
    total_return = (total_return - 1) * 100
    
    win_rate = len(winning_trades) / len(trades) * 100 if trades else 0
    avg_win = sum(t['pnl_percent'] for t in winning_trades) / len(winning_trades) if winning_trades else 0
    avg_loss = sum(t['pnl_percent'] for t in losing_trades) / len(losing_trades) if losing_trades else 0
    
    return {
        'strategy': strategy_name,
        'total_trades': len(trades),
        'win_rate': win_rate,
        'avg_pnl': sum(t['pnl_percent'] for t in trades) / len(trades),
        'total_return': total_return,
        'profit_factor': abs(avg_win / avg_loss) if avg_loss != 0 else 0,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'exit_breakdown': exit_breakdown
    }


def main():
    # Setup
    symbols = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'ADA/USDT', 'DOT/USDT']
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    print(f"\n=== Testing Sophisticated Trading Strategies ===")
    print(f"Period: {start_date.date()} to {end_date.date()}")
    print(f"Symbols: {', '.join(symbols)}")
    print(f"Starting Balance: $10,000")
    print("\nRunning backtests...\n")
    
    # Define sophisticated strategies
    strategies = [
        ("Supertrend(10,3)", SupertrendStrategy(10, 3)),
        ("Supertrend(7,2)", SupertrendStrategy(7, 2)),  # More sensitive
        ("QQE(14,5)", QQEStrategy(14, 5)),
        ("QQE(6,3)", QQEStrategy(6, 3)),  # Faster
        ("MoneyFlow(14)", MoneyFlowStrategy(14)),
        ("MoneyFlow(21)", MoneyFlowStrategy(21)),  # Longer period
        ("TD Sequential(9)", TDSequentialStrategy(9)),
        ("TD Sequential(13)", TDSequentialStrategy(13)),  # Extended count
        ("Volume Profile(20)", VolumeProfileStrategy(20, 2.0)),
        ("Volume Profile(10)", VolumeProfileStrategy(10, 1.5)),  # More sensitive
        ("CCI(20)", CCIStrategy(20, -100, 100)),
        ("CCI(14)", CCIStrategy(14, -150, 150)),  # Wider bands
    ]
    
    # Run backtests
    results = []
    for name, strategy in strategies:
        print(f"Testing {name}...")
        result = run_sophisticated_backtest(name, strategy, symbols, start_date, end_date)
        results.append(result)
    
    # Sort by win rate
    results.sort(key=lambda x: x['win_rate'], reverse=True)
    
    # Display results
    print("\n=== SOPHISTICATED STRATEGY RESULTS (Sorted by Win Rate) ===")
    print("-" * 120)
    print(f"{'Strategy':20} {'Trades':8} {'Win Rate':10} {'Avg P&L':10} {'Total Return':12} {'Profit Factor':12} {'Exit Breakdown':30}")
    print("-" * 120)
    
    for result in results:
        exit_str = ', '.join([f"{k}:{v}" for k, v in result['exit_breakdown'].items()])
        print(f"{result['strategy']:20} {result['total_trades']:8} "
              f"{result['win_rate']:9.1f}% {result['avg_pnl']:9.2f}% "
              f"{result['total_return']:11.1f}% {result['profit_factor']:11.2f} "
              f"{exit_str:30}")
    
    # Analysis by strategy type
    print("\n=== ANALYSIS BY STRATEGY TYPE ===")
    
    strategy_types = {
        'Supertrend': [],
        'QQE': [],
        'MoneyFlow': [],
        'TD Sequential': [],
        'Volume Profile': [],
        'CCI': []
    }
    
    for result in results:
        for stype in strategy_types:
            if stype in result['strategy']:
                strategy_types[stype].append(result)
    
    for stype, sresults in strategy_types.items():
        if sresults:
            avg_win_rate = sum(r['win_rate'] for r in sresults) / len(sresults)
            avg_return = sum(r['total_return'] for r in sresults) / len(sresults)
            total_trades = sum(r['total_trades'] for r in sresults)
            
            print(f"\n{stype}:")
            print(f"  Average Win Rate: {avg_win_rate:.1f}%")
            print(f"  Average Return: {avg_return:.1f}%")
            print(f"  Total Trades: {total_trades}")
    
    # Top performers
    print("\n=== TOP 5 STRATEGIES BY WIN RATE ===")
    for i, result in enumerate(results[:5]):
        print(f"\n{i+1}. {result['strategy']}")
        print(f"   Win Rate: {result['win_rate']:.1f}%")
        print(f"   Total Return: {result['total_return']:.1f}%")
        print(f"   Profit Factor: {result['profit_factor']:.2f}")
        print(f"   Average Win: {result['avg_win']:.2f}%")
        print(f"   Average Loss: {result['avg_loss']:.2f}%")
        print(f"   Exit Reasons: {result['exit_breakdown']}")
    
    # Best overall (balance of win rate and return)
    print("\n=== BEST OVERALL STRATEGIES ===")
    
    # Score = normalized win rate + normalized return
    max_win_rate = max(r['win_rate'] for r in results if r['total_trades'] > 0)
    max_return = max(r['total_return'] for r in results if r['total_trades'] > 0)
    
    for result in results:
        if result['total_trades'] > 0:
            score = (result['win_rate'] / max_win_rate + result['total_return'] / max_return) / 2
            result['overall_score'] = score
        else:
            result['overall_score'] = 0
    
    results.sort(key=lambda x: x['overall_score'], reverse=True)
    
    for i, result in enumerate(results[:3]):
        if result['total_trades'] > 0:
            print(f"\n{i+1}. {result['strategy']} (Score: {result['overall_score']:.2f})")
            print(f"   Win Rate: {result['win_rate']:.1f}%")
            print(f"   Total Return: {result['total_return']:.1f}%")
            print(f"   Risk-Adjusted: {result['total_return'] / max(1, 100 - result['win_rate']):.2f}")


if __name__ == '__main__':
    main()