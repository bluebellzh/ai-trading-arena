#!/usr/bin/env python3
import sys
from pathlib import Path
# Add project root to path (go up 2 levels from tests/integration/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import time
from datetime import datetime
from src.trading_bot import TradingBot

def test_qqe_strategy():
    print("\n=== Testing QQE Strategy with Live Market ===")
    print(f"Start time: {datetime.now()}")
    print("Running 5 trading cycles with 2-minute intervals...\n")
    
    bot = TradingBot(use_qqe=True)
    
    for i in range(5):
        print(f"\n--- Cycle {i+1}/5 ---")
        bot.run_trading_cycle()
        
        # Show current status
        summary = bot.trader.get_portfolio_summary()
        print(f"\nPortfolio Update:")
        print(f"  Total Value: ${summary['total_value']:.2f}")
        print(f"  Open Positions: {summary['open_positions']}")
        print(f"  Total Return: {summary['total_return']:.2f}%")
        
        if summary['positions']:
            print("  Positions:")
            for pos in summary['positions']:
                print(f"    - {pos['symbol']}: ${pos['current_price']:.2f} ({pos['unrealized_pnl_percent']:.1f}%)")
        
        if i < 4:  # Don't sleep after last cycle
            print(f"\nWaiting 2 minutes for next cycle...")
            time.sleep(120)
    
    # Final summary
    print("\n=== FINAL RESULTS ===")
    final_summary = bot.trader.get_portfolio_summary()
    print(f"Total Value: ${final_summary['total_value']:.2f}")
    print(f"Total Return: {final_summary['total_return']:.2f}%")
    print(f"Cash Balance: ${final_summary['cash_balance']:.2f}")
    
    # Check if any trades were made
    from src.strategies.performance_tracker import PerformanceTracker
    tracker = PerformanceTracker()
    trades = tracker.get_trade_history(limit=10)
    
    if trades:
        print(f"\nTrades Executed: {len(trades)}")
        for trade in trades:
            if trade['status'] == 'closed':
                print(f"  - {trade['symbol']}: {trade['pnl_percent']:.1f}% P&L")
    else:
        print("\nNo trades executed during test period")
    
    print(f"\nEnd time: {datetime.now()}")

if __name__ == '__main__':
    test_qqe_strategy()