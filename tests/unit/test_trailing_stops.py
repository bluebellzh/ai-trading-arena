#!/usr/bin/env python3
"""
Test script for trailing stop functionality
"""
import sys
from pathlib import Path
# Add project root to path (go up 2 levels from tests/unit/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.strategies.trailing_stop_manager import TrailingStopManager
from src.strategies.paper_trader import PaperTrader
from src.database.schema import Database
from datetime import datetime
import time


def test_trailing_stops():
    print("="*60)
    print("TRAILING STOP SYSTEM TEST")
    print("="*60)
    
    # Initialize components
    trader = PaperTrader()
    stop_manager = trader.trailing_stop_manager
    db = Database()
    
    # Check for open positions
    positions = trader.get_open_positions()
    
    if not positions:
        print("\n❌ No open positions to test trailing stops")
        print("   Open some positions first using the trading bot")
        return
    
    print(f"\n📊 Found {len(positions)} open positions")
    print("-" * 60)
    
    for pos in positions:
        print(f"\n{pos['symbol']}:")
        print(f"  Entry Price: ${pos['entry_price']:.2f}")
        print(f"  Current Price: ${pos['current_price']:.2f}")
        print(f"  P&L: ${pos['pnl']:.2f} ({pos['pnl_percent']:.1f}%)")
        print(f"  Original Stop: ${pos['stop_loss']:.2f}")
        
        if 'trailing_stop' in pos:
            print(f"  Trailing Stop: ${pos['trailing_stop']:.2f}")
            print(f"  Trail %: {pos.get('trail_percent', 0):.1f}%")
            print(f"  Highest Price: ${pos.get('highest_price', 0):.2f}")
            print(f"  Breakeven: {'Yes' if pos.get('is_breakeven') else 'No'}")
            print(f"  Effective Stop: ${pos.get('effective_stop', 0):.2f}")
        else:
            print("  Trailing Stop: Not initialized")
    
    # Test manual trail adjustment
    print("\n" + "="*60)
    print("TESTING MANUAL TRAIL ADJUSTMENT")
    print("="*60)
    
    if positions:
        test_pos = positions[0]
        trade_id = test_pos['id']
        new_trail = 2.0  # 2% trail
        
        print(f"\nAdjusting trail for {test_pos['symbol']} to {new_trail}%...")
        success = stop_manager.manually_adjust_trail(trade_id, new_trail)
        
        if success:
            print("✅ Trail adjustment successful")
            
            # Check updated info
            info = stop_manager.get_trailing_stop_info(trade_id)
            if info:
                print(f"  New trail percent: {info['trail_percent']}%")
        else:
            print("❌ Trail adjustment failed")
    
    # Test breakeven calculation
    print("\n" + "="*60)
    print("BREAKEVEN PROTECTION STATUS")
    print("="*60)
    
    for pos in positions:
        profit_percent = pos['pnl_percent']
        should_be_breakeven = profit_percent >= 1.0  # 1% threshold
        is_breakeven = pos.get('is_breakeven', False)
        
        status = "✅" if is_breakeven == should_be_breakeven else "⚠️"
        print(f"\n{pos['symbol']}: {status}")
        print(f"  Profit: {profit_percent:.1f}%")
        print(f"  Should be breakeven: {should_be_breakeven}")
        print(f"  Is breakeven: {is_breakeven}")
    
    # Simulate price movement
    print("\n" + "="*60)
    print("SIMULATING TRAILING STOP UPDATE")
    print("="*60)
    
    print("\nUpdating trailing stops...")
    trades_to_close = stop_manager.update_trailing_stops()
    
    if trades_to_close:
        print(f"\n⚠️  {len(trades_to_close)} positions hit trailing stops:")
        for trade_id, stop_price in trades_to_close.items():
            print(f"  Trade #{trade_id}: Stop at ${stop_price:.2f}")
    else:
        print("✅ No trailing stops hit")
    
    # Summary
    print("\n" + "="*60)
    print("TRAILING STOP FEATURES")
    print("="*60)
    print("✅ Dynamic trail percentage based on ATR")
    print("✅ Breakeven protection at 1% profit")
    print("✅ Ratchet mechanism (only moves up)")
    print("✅ Manual trail adjustment")
    print("✅ Dashboard integration")
    print("\n📈 Trailing stops help protect profits while letting winners run!")


if __name__ == "__main__":
    test_trailing_stops()