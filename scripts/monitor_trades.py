#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import json
import os
from datetime import datetime
from src.trading_journal import TradingJournal
from src.strategies.paper_trader import PaperTrader
from src.strategies.performance_tracker import PerformanceTracker


def display_dashboard():
    """Display current trading dashboard"""
    print("\n" + "="*80)
    print(f"QQE MOMENTUM TRADING DASHBOARD - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    print("💻 NEW: Web Dashboard available! Run: python start_dashboard.py")
    print("="*80)
    
    # Portfolio Summary
    trader = PaperTrader()
    portfolio = trader.get_portfolio_summary()
    
    print("\n📊 PORTFOLIO SUMMARY")
    print(f"Total Value: ${portfolio['total_value']:,.2f}")
    print(f"Cash Balance: ${portfolio['cash_balance']:,.2f}")
    print(f"Positions Value: ${portfolio['positions_value']:,.2f}")
    print(f"Total Return: {portfolio['total_return']:.2f}%")
    print(f"Realized P&L: ${portfolio.get('realized_pnl', 0):,.2f}")
    print(f"Unrealized P&L: ${portfolio.get('unrealized_pnl', 0):,.2f}")
    print(f"Total P&L: ${portfolio.get('total_pnl', 0):,.2f}")
    print(f"Open Positions: {portfolio['open_positions']}/{portfolio['max_positions']}")
    
    # Open Positions
    if portfolio['positions']:
        print("\n📈 OPEN POSITIONS")
        print("-" * 80)
        print(f"{'Symbol':10} {'Entry':10} {'Current':10} {'P&L':10} {'P&L %':8} {'Value':12}")
        print("-" * 80)
        
        for pos in portfolio['positions']:
            print(f"{pos['symbol']:10} "
                  f"${pos['entry_price']:9.2f} "
                  f"${pos['current_price']:9.2f} "
                  f"${pos['unrealized_pnl']:9.2f} "
                  f"{pos['unrealized_pnl_percent']:7.1f}% "
                  f"${pos['value']:11.2f}")
        print("-" * 80)
    
    # Trading Journal Summary
    journal = TradingJournal()
    if os.path.exists(journal.journal_file):
        summary = journal.get_summary()
        
        print("\n📝 TRADING JOURNAL")
        print(f"Total Trades: {summary['total_trades']}")
        print(f"Open Trades: {summary['open_trades']}")
        print(f"Win Rate: {summary['win_rate']:.1f}%")
        print(f"Total P&L: ${summary['total_pnl']:.2f}")
        
        # Recent trades
        with open(journal.journal_file, 'r') as f:
            journal_data = json.load(f)
        
        recent_trades = sorted(journal_data['trades'], 
                              key=lambda x: x['entry_time'], 
                              reverse=True)[:5]
        
        if recent_trades:
            print("\n🕒 RECENT TRADES")
            print("-" * 80)
            for trade in recent_trades:
                status = "OPEN" if trade['status'] == 'OPEN' else f"CLOSED ({trade['pnl_percent']:.1f}%)"
                entry_time = datetime.fromisoformat(trade['entry_time']).strftime('%m-%d %H:%M')
                print(f"{entry_time} | {trade['symbol']:10} | "
                      f"Entry: ${trade['entry_price']:.2f} | "
                      f"QQE: {trade['qqe_value']:.1f} | "
                      f"{status}")
    
    # Performance Metrics
    tracker = PerformanceTracker()
    perf_summary = tracker.get_performance_summary(days=7)
    
    print("\n📊 PERFORMANCE METRICS (7 Days)")
    if perf_summary['daily_metrics']:
        print("-" * 80)
        print(f"{'Date':12} {'Trades':8} {'Win%':8} {'P&L':10}")
        print("-" * 80)
        
        for day in perf_summary['daily_metrics'][:7]:
            print(f"{day['date']:12} {day['total_trades']:8} "
                  f"{day['win_rate']:7.1f}% ${day['total_pnl']:9.2f}")
    
    # Market Overview
    print("\n🌐 MARKET CONDITIONS")
    # This would show current QQE signals
    
    print("\n" + "="*80)


def continuous_monitor():
    """Run continuous monitoring"""
    import time
    
    print("Starting continuous trade monitoring...")
    print("Press Ctrl+C to stop")
    
    try:
        while True:
            os.system('clear' if os.name == 'posix' else 'cls')
            display_dashboard()
            time.sleep(60)  # Update every minute
            
    except KeyboardInterrupt:
        print("\nMonitoring stopped.")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Monitor QQE Trading Performance')
    parser.add_argument('--continuous', '-c', action='store_true', 
                       help='Run continuous monitoring')
    
    args = parser.parse_args()
    
    if args.continuous:
        continuous_monitor()
    else:
        display_dashboard()