#!/usr/bin/env python3
"""
Initialize trailing stops for existing positions
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.strategies.paper_trader import PaperTrader
from src.database.schema import Database


def initialize_existing_trailing_stops():
    print("Initializing trailing stops for existing positions...")
    
    trader = PaperTrader()
    db = Database()
    
    # Get all open positions
    positions = trader.get_open_positions()
    
    if not positions:
        print("No open positions found.")
        return
    
    initialized = 0
    
    for pos in positions:
        # Check if trailing stop already exists
        existing = trader.trailing_stop_manager.get_trailing_stop_info(pos['id'])
        
        if not existing:
            # Initialize trailing stop
            trader.trailing_stop_manager.initialize_trailing_stop(
                pos['id'],
                pos['entry_price'],
                pos['stop_loss'],
                pos['symbol']
            )
            initialized += 1
            print(f"✅ Initialized trailing stop for {pos['symbol']} (Trade #{pos['id']})")
        else:
            print(f"⏭️  {pos['symbol']} already has trailing stop")
    
    print(f"\nInitialized {initialized} trailing stops.")
    
    # Show current status
    print("\nCurrent trailing stop status:")
    print("-" * 60)
    
    for pos in trader.get_open_positions():
        info = trader.trailing_stop_manager.get_trailing_stop_info(pos['id'])
        if info:
            print(f"{pos['symbol']}:")
            print(f"  Current Stop: ${info['current_stop']:.2f}")
            print(f"  Trail %: {info['trail_percent']:.1f}%")
            print(f"  Breakeven: {'Yes' if info['is_breakeven'] else 'No'}")


if __name__ == "__main__":
    initialize_existing_trailing_stops()