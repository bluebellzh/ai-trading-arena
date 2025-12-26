#!/usr/bin/env python3
"""
Test Portfolio Persistence
Verifies that portfolios are saved and loaded correctly across restarts
"""

import os
import sys
from pathlib import Path
from datetime import datetime
import sqlite3

# Setup environment for testing
os.environ['ENABLE_QWEN_AGENT'] = 'true'
os.environ['ENABLE_DEEPSEEK_AGENT'] = 'false'
os.environ['ENABLE_GROK_AGENT'] = 'false'
os.environ['DASHSCOPE_API_KEY'] = 'test_key_for_persistence_test'

from src.alpha_arena.core.orchestrator import AlphaArenaOrchestrator
from src.alpha_arena.core.models import Position, PositionDirection
from src.alpha_arena.database.arena_db import ArenaDatabase


def clear_test_database():
    """Clear test database"""
    db_path = "data/alpha_arena.db"
    if Path(db_path).exists():
        conn = sqlite3.connect(db_path)
        conn.execute("DELETE FROM arena_portfolios")
        conn.execute("DELETE FROM arena_agents")
        conn.execute("DELETE FROM arena_trades")
        conn.commit()
        conn.close()
        print("✓ Cleared test database\n")


def test_save_and_load():
    """Test saving and loading portfolio state"""

    print("=" * 60)
    print("Testing Portfolio Persistence")
    print("=" * 60)

    # Clean slate
    clear_test_database()

    # PHASE 1: Create portfolios and save
    print("\n📝 PHASE 1: Creating and saving portfolio state...")
    print("-" * 60)

    orchestrator1 = AlphaArenaOrchestrator()
    orchestrator1.register_agents()

    if len(orchestrator1.agents) == 0:
        print("❌ No agents registered. Check ENABLE_*_AGENT settings.")
        return False

    agent1 = orchestrator1.agents[0]
    print(f"Agent: {agent1.name} ({agent1.agent_id})")
    print(f"Initial state:")
    print(f"  Cash: ${agent1.portfolio.cash_balance:,.2f}")
    print(f"  Positions: {len(agent1.portfolio.positions)}")

    # Modify portfolio state
    agent1.portfolio.cash_balance = 7500.0
    agent1.portfolio.realized_pnl = 250.0

    # Add test positions
    agent1.portfolio.positions['BTC/USDT'] = Position(
        symbol='BTC/USDT',
        direction=PositionDirection.LONG,
        amount=0.05,
        entry_price=50000.0,
        entry_time=datetime.now(),
        current_price=52000.0,
        unrealized_pnl=100.0,
        unrealized_pnl_pct=4.0
    )

    agent1.portfolio.positions['ETH/USDT'] = Position(
        symbol='ETH/USDT',
        direction=PositionDirection.SHORT,
        amount=0.5,
        entry_price=3000.0,
        entry_time=datetime.now(),
        current_price=2900.0,
        unrealized_pnl=50.0,
        unrealized_pnl_pct=3.33
    )

    # Update total value with current prices
    current_prices = {
        'BTC/USDT': 52000.0,
        'ETH/USDT': 2900.0
    }
    agent1.portfolio.update_total_value(current_prices)

    print(f"\nModified state:")
    print(f"  Cash: ${agent1.portfolio.cash_balance:,.2f}")
    print(f"  Realized P&L: ${agent1.portfolio.realized_pnl:,.2f}")
    print(f"  Positions: {len(agent1.portfolio.positions)}")
    for symbol, pos in agent1.portfolio.positions.items():
        print(f"    • {symbol}: {pos.direction.value} {pos.amount} @ ${pos.entry_price:,.2f}")
        print(f"      Current: ${pos.current_price:,.2f}, P&L: ${pos.unrealized_pnl:,.2f}")
    print(f"  Total Value: ${agent1.portfolio.total_value:,.2f}")

    # Save portfolio state
    orchestrator1._save_portfolio_states()
    print("\n✓ Portfolio saved to database")

    # PHASE 2: Load portfolios in new instance
    print("\n📂 PHASE 2: Loading portfolio from database...")
    print("-" * 60)

    orchestrator2 = AlphaArenaOrchestrator()
    orchestrator2.register_agents()

    if len(orchestrator2.agents) == 0:
        print("❌ No agents registered in second instance.")
        return False

    agent2 = orchestrator2.agents[0]
    print(f"Agent: {agent2.name} ({agent2.agent_id})")
    print(f"Loaded state:")
    print(f"  Cash: ${agent2.portfolio.cash_balance:,.2f}")
    print(f"  Realized P&L: ${agent2.portfolio.realized_pnl:,.2f}")
    print(f"  Positions: {len(agent2.portfolio.positions)}")
    for symbol, pos in agent2.portfolio.positions.items():
        print(f"    • {symbol}: {pos.direction.value} {pos.amount} @ ${pos.entry_price:,.2f}")
        print(f"      Current: ${pos.current_price:,.2f}, P&L: ${pos.unrealized_pnl:,.2f}")
    print(f"  Total Value: ${agent2.portfolio.total_value:,.2f}")

    # PHASE 3: Verify data matches
    print("\n✅ PHASE 3: Verification")
    print("-" * 60)

    all_checks_passed = True

    # Check cash balance
    if abs(agent2.portfolio.cash_balance - 7500.0) < 0.01:
        print("✓ Cash balance restored correctly")
    else:
        print(f"✗ Cash balance mismatch: {agent2.portfolio.cash_balance} != 7500.0")
        all_checks_passed = False

    # Check realized P&L
    if abs(agent2.portfolio.realized_pnl - 250.0) < 0.01:
        print("✓ Realized P&L restored correctly")
    else:
        print(f"✗ Realized P&L mismatch: {agent2.portfolio.realized_pnl} != 250.0")
        all_checks_passed = False

    # Check number of positions
    if len(agent2.portfolio.positions) == 2:
        print("✓ Position count restored correctly")
    else:
        print(f"✗ Position count mismatch: {len(agent2.portfolio.positions)} != 2")
        all_checks_passed = False

    # Check BTC position
    if 'BTC/USDT' in agent2.portfolio.positions:
        btc_pos = agent2.portfolio.positions['BTC/USDT']
        checks = [
            (btc_pos.direction == PositionDirection.LONG, "BTC direction is LONG"),
            (abs(btc_pos.amount - 0.05) < 0.0001, "BTC amount is 0.05"),
            (abs(btc_pos.entry_price - 50000.0) < 0.01, "BTC entry price is 50000"),
        ]
        for check, desc in checks:
            if check:
                print(f"✓ {desc}")
            else:
                print(f"✗ {desc}")
                all_checks_passed = False
    else:
        print("✗ BTC/USDT position not found")
        all_checks_passed = False

    # Check ETH position
    if 'ETH/USDT' in agent2.portfolio.positions:
        eth_pos = agent2.portfolio.positions['ETH/USDT']
        checks = [
            (eth_pos.direction == PositionDirection.SHORT, "ETH direction is SHORT"),
            (abs(eth_pos.amount - 0.5) < 0.0001, "ETH amount is 0.5"),
            (abs(eth_pos.entry_price - 3000.0) < 0.01, "ETH entry price is 3000"),
        ]
        for check, desc in checks:
            if check:
                print(f"✓ {desc}")
            else:
                print(f"✗ {desc}")
                all_checks_passed = False
    else:
        print("✗ ETH/USDT position not found")
        all_checks_passed = False

    print("\n" + "=" * 60)
    if all_checks_passed:
        print("✅ ALL TESTS PASSED - Portfolio persistence is working!")
    else:
        print("❌ SOME TESTS FAILED - Please review the issues above")
    print("=" * 60 + "\n")

    return all_checks_passed


if __name__ == "__main__":
    try:
        success = test_save_and_load()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
