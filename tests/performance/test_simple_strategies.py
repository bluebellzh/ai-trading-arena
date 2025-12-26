#!/usr/bin/env python3
import sys
from pathlib import Path
# Add project root to path (go up 2 levels from tests/performance/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from datetime import datetime, timedelta
import pandas as pd
import numpy as np

from src.database.schema import Database
from src.strategies.simple_strategies import (
    SimpleMACD, SimpleRSI, SimpleBollinger,
    SimpleMA, SimpleMomentum, SimpleVolumeBreakout
)
import config


def run_simple_backtest(strategy_name, strategy, symbols, start_date, end_date):
    """Run backtest for a simple strategy"""
    db = Database()
    initial_balance = 10000
    cash = initial_balance
    positions = {}
    trades = []
    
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
            
        if df.empty:
            continue
            
        prices = df['close'].to_numpy()
        volumes = df['volume'].to_numpy()
        
        # Get signals based on strategy type
        if isinstance(strategy, SimpleVolumeBreakout):
            signals = strategy.get_signals(prices, volumes)
        else:
            signals = strategy.get_signals(prices)
        
        # Simulate trading
        position = None
        for i in range(len(df)):
            # Check exit conditions for existing position
            if position is not None:
                current_price = prices[i]
                
                # Check stop loss or take profit
                if current_price <= position['stop_loss'] or current_price >= position['take_profit']:
                    # Close position
                    exit_price = current_price
                    pnl = (exit_price - position['entry_price']) * position['shares']
                    pnl_percent = (pnl / (position['entry_price'] * position['shares'])) * 100
                    
                    cash += exit_price * position['shares']
                    
                    trades.append({
                        'symbol': symbol,
                        'entry_price': position['entry_price'],
                        'exit_price': exit_price,
                        'pnl': pnl,
                        'pnl_percent': pnl_percent
                    })
                    
                    position = None
            
            # Check entry signal
            if position is None and i < len(signals) and signals[i]:
                # Check if we have enough positions
                position_count = 1 if position else 0
                if position_count < config.MAX_POSITIONS:
                    # Open position
                    position_size = cash * (config.POSITION_SIZE_PERCENT / 100)
                    if position_size <= cash:
                        entry_price = prices[i]
                        shares = position_size / entry_price
                        
                        position = {
                            'entry_price': entry_price,
                            'shares': shares,
                            'stop_loss': entry_price * (1 - config.STOP_LOSS_PERCENT / 100),
                            'take_profit': entry_price * (1 + config.TAKE_PROFIT_PERCENT / 100)
                        }
                        
                        cash -= position_size
    
    # Calculate metrics
    if not trades:
        return {
            'strategy': strategy_name,
            'total_trades': 0,
            'win_rate': 0,
            'total_return': 0,
            'avg_win': 0,
            'avg_loss': 0,
            'profit_factor': 0
        }
    
    winning_trades = [t for t in trades if t['pnl'] > 0]
    losing_trades = [t for t in trades if t['pnl'] <= 0]
    
    total_pnl = sum(t['pnl'] for t in trades)
    total_return = (total_pnl / initial_balance) * 100
    win_rate = len(winning_trades) / len(trades) * 100
    
    avg_win = sum(t['pnl'] for t in winning_trades) / len(winning_trades) if winning_trades else 0
    avg_loss = sum(t['pnl'] for t in losing_trades) / len(losing_trades) if losing_trades else 0
    profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else 0
    
    return {
        'strategy': strategy_name,
        'total_trades': len(trades),
        'win_rate': win_rate,
        'total_return': total_return,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'final_balance': cash + sum(position['shares'] * position['entry_price'] for position in [position] if position)
    }


def main():
    # Setup
    symbols = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT']
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    print(f"\n=== Testing Trading Strategies ===")
    print(f"Period: {start_date.date()} to {end_date.date()}")
    print(f"Symbols: {', '.join(symbols)}")
    print(f"Starting Balance: $10,000")
    print("\nRunning backtests...")
    
    # Define strategies
    strategies = [
        ("MACD(12,26,9)", SimpleMACD(12, 26, 9)),
        ("MACD(5,13,5)", SimpleMACD(5, 13, 5)),
        ("RSI(14) OS30", SimpleRSI(14, 30, 70)),
        ("RSI(9) OS25", SimpleRSI(9, 25, 75)),
        ("Bollinger(20,2)", SimpleBollinger(20, 2)),
        ("Bollinger(10,1.5)", SimpleBollinger(10, 1.5)),
        ("MA Cross(10,20)", SimpleMA(10, 20)),
        ("MA Cross(5,20)", SimpleMA(5, 20)),
        ("Momentum(10)", SimpleMomentum(10, 0.02)),
        ("Momentum(5)", SimpleMomentum(5, 0.015)),
        ("Volume Breakout", SimpleVolumeBreakout(2.0, 0.01)),
    ]
    
    # Run backtests
    results = []
    for name, strategy in strategies:
        print(f"Testing {name}...")
        result = run_simple_backtest(name, strategy, symbols, start_date, end_date)
        results.append(result)
    
    # Sort by total return
    results.sort(key=lambda x: x['total_return'], reverse=True)
    
    # Display results
    print("\n=== STRATEGY COMPARISON RESULTS ===")
    print("-" * 90)
    print(f"{'Strategy':20} {'Trades':8} {'Win%':8} {'Return%':10} {'Avg Win':10} {'Avg Loss':10} {'PF':8}")
    print("-" * 90)
    
    for result in results:
        print(f"{result['strategy']:20} {result['total_trades']:8} "
              f"{result['win_rate']:7.1f}% {result['total_return']:9.1f}% "
              f"${result['avg_win']:9.2f} ${result['avg_loss']:9.2f} "
              f"{result['profit_factor']:7.2f}")
    
    # Show top 3 in detail
    print("\n=== TOP 3 STRATEGIES ===")
    for i, result in enumerate(results[:3]):
        print(f"\n{i+1}. {result['strategy']}")
        print(f"   Total Return: {result['total_return']:.1f}%")
        print(f"   Total Trades: {result['total_trades']}")
        print(f"   Win Rate: {result['win_rate']:.1f}%")
        print(f"   Profit Factor: {result['profit_factor']:.2f}")
    
    # Analysis
    print("\n=== ANALYSIS ===")
    
    # Most active
    most_active = max(results, key=lambda x: x['total_trades'])
    print(f"Most Active: {most_active['strategy']} ({most_active['total_trades']} trades)")
    
    # Best win rate
    best_win_rate = max(results, key=lambda x: x['win_rate'] if x['total_trades'] > 0 else 0)
    if best_win_rate['total_trades'] > 0:
        print(f"Best Win Rate: {best_win_rate['strategy']} ({best_win_rate['win_rate']:.1f}%)")
    
    # Strategy types
    macd_avg = np.mean([r['total_return'] for r in results if 'MACD' in r['strategy']])
    rsi_avg = np.mean([r['total_return'] for r in results if 'RSI' in r['strategy']])
    ma_avg = np.mean([r['total_return'] for r in results if 'MA Cross' in r['strategy']])
    
    print(f"\nAverage Returns by Type:")
    print(f"MACD Strategies: {macd_avg:.1f}%")
    print(f"RSI Strategies: {rsi_avg:.1f}%")
    print(f"MA Strategies: {ma_avg:.1f}%")


if __name__ == '__main__':
    main()