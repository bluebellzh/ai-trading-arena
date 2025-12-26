"""Test Database Operations"""

import sys
from pathlib import Path
from datetime import datetime
import tempfile
import os

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.alpha_arena.database.arena_db import ArenaDatabase
from src.alpha_arena.core.models import TradingDecision, Trade, TradeAction, AgentPerformance


def test_database():
    """Test database operations"""
    print("\n" + "="*60)
    print("Testing Database Operations")
    print("="*60)

    # Use temporary database for testing
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_arena.db")
        db = ArenaDatabase(db_path)

        # Test 1: Register agents
        print("\n[1] Testing agent registration...")
        try:
            db.register_agent("test_agent_1", "Test Agent 1", "Test Model", 10000.0)
            db.register_agent("test_agent_2", "Test Agent 2", "Test Model", 10000.0)

            agents = db.get_active_agents()
            assert len(agents) == 2, f"❌ Expected 2 agents, got {len(agents)}"
            print(f"✓ Registered {len(agents)} agents")

        except Exception as e:
            print(f"❌ Error registering agents: {e}")
            raise

        # Test 2: Save trading decision
        print("\n[2] Testing trading decisions...")
        try:
            decision = TradingDecision(
                agent_id="test_agent_1",
                action=TradeAction.LONG,
                symbol="BTC/USDT",
                amount=1000.0,
                reasoning="Test trade",
                confidence=0.85,
                leverage=2.0
            )

            decision_id = db.save_decision(decision)
            assert decision_id > 0, "❌ Invalid decision ID"
            print(f"✓ Saved decision with ID: {decision_id}")

            db.mark_decision_executed(decision_id)
            print("✓ Marked decision as executed")

        except Exception as e:
            print(f"❌ Error saving decision: {e}")
            raise

        # Test 3: Save trade
        print("\n[3] Testing trade storage...")
        try:
            trade = Trade(
                agent_id="test_agent_1",
                symbol="BTC/USDT",
                action="LONG",
                amount=0.015,
                price=67000.0,
                value=1005.0,
                timestamp=datetime.now(),
                reasoning="Test trade",
                entry_price=67000.0,
                leverage=2.0,
                realized_pnl=None  # Not closed yet
            )

            db.save_trade(trade, decision_id)

            # Retrieve trades
            trades = db.get_agent_trades("test_agent_1", limit=10)
            assert len(trades) == 1, f"❌ Expected 1 trade, got {len(trades)}"
            print(f"✓ Saved and retrieved {len(trades)} trade(s)")

        except Exception as e:
            print(f"❌ Error saving trade: {e}")
            raise

        # Test 4: Save portfolio snapshot
        print("\n[4] Testing portfolio snapshots...")
        try:
            db.save_portfolio_snapshot(
                agent_id="test_agent_1",
                cash=9000.0,
                total_value=10050.0,
                unrealized_pnl=50.0,
                realized_pnl=0.0,
                positions={"BTC/USDT": {"amount": 0.015, "entry_price": 67000.0}}
            )
            print("✓ Saved portfolio snapshot")

        except Exception as e:
            print(f"❌ Error saving portfolio: {e}")
            raise

        # Test 5: Save performance metrics
        print("\n[5] Testing performance metrics...")
        try:
            performance = AgentPerformance(
                agent_id="test_agent_1",
                agent_name="Test Agent 1",
                total_value=10050.0,
                total_return_pct=0.5,
                realized_pnl=0.0,
                unrealized_pnl=50.0,
                num_trades=1,
                win_rate=0.0,
                sharpe_ratio=0.0,
                max_drawdown_pct=0.0,
                current_positions=1,
                last_updated=datetime.now()
            )

            db.save_performance(performance)

            latest_perf = db.get_latest_performance("test_agent_1")
            assert latest_perf is not None, "❌ Failed to retrieve performance"
            print(f"✓ Saved and retrieved performance metrics")

        except Exception as e:
            print(f"❌ Error saving performance: {e}")
            raise

        # Test 6: Leaderboard
        print("\n[6] Testing leaderboard...")
        try:
            rankings = [
                {"agent_id": "test_agent_1", "total_value": 10050.0, "return_pct": 0.5},
                {"agent_id": "test_agent_2", "total_value": 9800.0, "return_pct": -2.0}
            ]

            db.save_leaderboard(rankings)

            leaderboard = db.get_current_leaderboard()
            assert len(leaderboard) == 2, f"❌ Expected 2 entries, got {len(leaderboard)}"
            print(f"✓ Saved and retrieved leaderboard with {len(leaderboard)} entries")

        except Exception as e:
            print(f"❌ Error with leaderboard: {e}")
            raise

        # Test 7: Market data
        print("\n[7] Testing market data storage...")
        try:
            db.save_market_data(
                symbol="BTC/USDT",
                price=67000.0,
                volume_24h=28000000000.0,
                price_change_24h=2.5,
                indicators={"rsi": 55.0, "macd": 0.0012}
            )
            print("✓ Saved market data snapshot")

        except Exception as e:
            print(f"❌ Error saving market data: {e}")
            raise

        # Test 8: Get all recent trades
        print("\n[8] Testing recent trades retrieval...")
        try:
            all_trades = db.get_all_recent_trades(limit=100)
            assert len(all_trades) > 0, "❌ No trades found"
            print(f"✓ Retrieved {len(all_trades)} recent trade(s)")

        except Exception as e:
            print(f"❌ Error retrieving trades: {e}")
            raise

    print("\n" + "="*60)
    print("✅ Database Tests: PASSED")
    print("="*60)
    return True


if __name__ == "__main__":
    try:
        success = test_database()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Tests failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
