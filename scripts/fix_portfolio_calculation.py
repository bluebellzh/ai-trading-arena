#!/usr/bin/env python3
"""
Fix portfolio calculation by properly accounting for realized P&L
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.database.schema import Database
from src.strategies.paper_trader import PaperTrader
import config


def recalculate_cash_balance():
    """Recalculate cash balance based on closed trades"""
    db = Database()
    
    # Start with initial balance
    cash_balance = config.INITIAL_BALANCE
    
    # Get all trades
    with db.get_connection() as conn:
        cursor = conn.cursor()
        
        # Calculate total spent on open positions
        cursor.execute("""
            SELECT SUM(position_size) 
            FROM paper_trades 
            WHERE status = 'open'
        """)
        open_positions_cost = cursor.fetchone()[0] or 0
        
        # Calculate realized P&L from closed trades
        cursor.execute("""
            SELECT SUM(pnl_amount) 
            FROM paper_trades 
            WHERE status = 'closed'
        """)
        realized_pnl = cursor.fetchone()[0] or 0
        
        # Get detailed breakdown
        cursor.execute("""
            SELECT COUNT(*) as count, 
                   SUM(CASE WHEN pnl_amount > 0 THEN 1 ELSE 0 END) as wins,
                   SUM(CASE WHEN pnl_amount < 0 THEN 1 ELSE 0 END) as losses
            FROM paper_trades 
            WHERE status = 'closed'
        """)
        stats = cursor.fetchone()
        total_trades = stats[0] or 0
        winning_trades = stats[1] or 0
        losing_trades = stats[2] or 0
    
    # Calculate actual cash balance
    # Cash = Initial - OpenPositionsCost + RealizedPnL
    actual_cash = cash_balance - open_positions_cost + realized_pnl
    
    print("Portfolio Calculation Fix")
    print("=" * 60)
    print(f"Initial Balance: ${cash_balance:,.2f}")
    print(f"Open Positions Cost: ${open_positions_cost:,.2f}")
    print(f"Realized P&L: ${realized_pnl:,.2f}")
    print(f"Actual Cash Balance: ${actual_cash:,.2f}")
    print()
    print("Trade Statistics:")
    print(f"Total Closed Trades: {total_trades}")
    print(f"Winning Trades: {winning_trades}")
    print(f"Losing Trades: {losing_trades}")
    if total_trades > 0:
        print(f"Win Rate: {(winning_trades/total_trades)*100:.1f}%")
    print()
    
    # Get current portfolio value for comparison
    trader = PaperTrader()
    portfolio = trader.get_portfolio_summary()
    
    print("Current Portfolio:")
    print(f"Cash (as shown): ${portfolio['cash_balance']:,.2f}")
    print(f"Positions Value: ${portfolio['positions_value']:,.2f}")
    print(f"Total (as shown): ${portfolio['total_value']:,.2f}")
    print()
    print("Corrected Portfolio:")
    print(f"Cash (actual): ${actual_cash:,.2f}")
    print(f"Positions Value: ${portfolio['positions_value']:,.2f}")
    print(f"Total (corrected): ${actual_cash + portfolio['positions_value']:,.2f}")
    
    return actual_cash, portfolio['positions_value'], realized_pnl


if __name__ == "__main__":
    recalculate_cash_balance()