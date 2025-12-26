"""Test Risk Monitor"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
import tempfile
import os

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.alpha_arena.core.risk_monitor import RiskMonitor
from src.alpha_arena.core.ai_agent import AIAgent
from src.alpha_arena.core.models import MarketData, Position, PositionDirection
from src.alpha_arena.data.market_feed import MarketDataFeed
from src.alpha_arena.database.arena_db import ArenaDatabase


# Mock AI Agent for testing
class MockAIAgent(AIAgent):
    """Mock agent for testing"""

    async def make_decision(self, market_data):
        return []

    def get_system_prompt(self):
        return "Mock agent for testing"


async def test_risk_monitor():
    """Test Risk Monitor functionality"""
    print("\n" + "="*60)
    print("Testing Risk Monitor")
    print("="*60)

    # Setup temporary database
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_arena.db")
        db = ArenaDatabase(db_path)

        # Register test agent
        db.register_agent("test_agent", "Test Agent", "Test Model", 10000.0)

        # Create mock market feed
        class MockMarketFeed:
            async def get_latest_data(self):
                return MarketData(
                    timestamp=datetime.now(),
                    prices={"BTC/USDT": 67000.0, "ETH/USDT": 3500.0, "SOL/USDT": 150.0},
                    volume_24h={"BTC/USDT": 28000000000.0},
                    price_change_24h={"BTC/USDT": 2.5},
                    price_change_1h={"BTC/USDT": 0.5},
                    indicators={}
                )

        market_feed = MockMarketFeed()
        risk_monitor = RiskMonitor(market_feed, db, check_interval=0.1)  # Fast checks for testing

        # Test 1: Create agent with position
        print("\n[1] Setting up test agent with position...")
        try:
            agent = MockAIAgent(
                agent_id="test_agent",
                name="Test Agent",
                model_name="Test Model",
                initial_balance=10000.0
            )

            # Open a leveraged LONG position
            success = agent.execute_long("BTC/USDT", 2000.0, 67000.0, leverage=10.0, volatility_24h=2.0)
            assert success, "❌ Failed to open position"

            position = agent.portfolio.positions["BTC/USDT"]
            print(f"✓ Position opened: {position.amount:.6f} BTC @ ${position.entry_price:,.2f} (10x leverage)")
            print(f"  Stop-loss will trigger at: ${position.get_stop_loss_price():,.2f}")

        except Exception as e:
            print(f"❌ Error setting up agent: {e}")
            raise

        # Test 2: Price-based stop-loss trigger
        print("\n[2] Testing price-based stop-loss...")
        try:
            position = agent.portfolio.positions["BTC/USDT"]

            # With 10x leverage and 10% stop, adjusted stop = 1%
            # LONG position: stop if price drops to 67000 * 0.99 = 66330
            stop_price = position.get_stop_loss_price()

            # Price drops below stop-loss
            market_feed = MockMarketFeed()

            class MockMarketFeedWithLowPrice:
                async def get_latest_data(self):
                    return MarketData(
                        timestamp=datetime.now(),
                        prices={"BTC/USDT": 66000.0, "ETH/USDT": 3500.0, "SOL/USDT": 150.0},  # Price dropped
                        volume_24h={"BTC/USDT": 28000000000.0},
                        price_change_24h={"BTC/USDT": -1.5},
                        price_change_1h={"BTC/USDT": -1.0},
                        indicators={}
                    )

            risk_monitor.market_feed = MockMarketFeedWithLowPrice()

            # Check position manually for stop-loss
            should_stop = position.should_stop_out(66000.0)
            assert should_stop, "❌ Should trigger stop-loss at 66000"

            print(f"✓ Price-based stop-loss correctly triggers at ${66000:.2f}")
            print(f"  Entry: ${position.entry_price:.2f}, Stop: ${stop_price:.2f}")

        except Exception as e:
            print(f"❌ Error testing price stop: {e}")
            raise

        # Test 3: Time-based stop-loss
        print("\n[3] Testing time-based stop-loss...")
        try:
            # Create new agent with position
            agent2 = MockAIAgent(
                agent_id="test_agent_2",
                name="Test Agent 2",
                model_name="Test Model",
                initial_balance=10000.0
            )

            agent2.execute_long("ETH/USDT", 1500.0, 3500.0, leverage=2.0, volatility_24h=3.0)
            position = agent2.portfolio.positions["ETH/USDT"]

            # Simulate losing for multiple cycles
            for i in range(7):
                position.update_price(3450.0)  # Price drops, creates loss

            # Check time-based stop
            should_stop = position.should_time_stop()
            assert should_stop, f"❌ Should trigger time stop after {position.cycles_in_loss} cycles"
            assert position.cycles_in_loss >= 6, f"❌ Should have 6+ cycles in loss, got {position.cycles_in_loss}"

            print(f"✓ Time-based stop triggers after {position.cycles_in_loss} losing cycles")

        except Exception as e:
            print(f"❌ Error testing time stop: {e}")
            raise

        # Test 4: Circuit breaker
        print("\n[4] Testing circuit breaker...")
        try:
            agent3 = MockAIAgent(
                agent_id="test_agent_3",
                name="Test Agent 3",
                model_name="Test Model",
                initial_balance=10000.0
            )

            # Simulate large loss
            agent3.portfolio.total_value = 7500.0  # -25% loss

            is_triggered = agent3.portfolio.is_circuit_breaker_triggered(agent3.initial_balance)
            assert is_triggered, "❌ Circuit breaker should trigger at -25%"

            loss_pct = agent3.portfolio.get_current_loss_pct(agent3.initial_balance)
            assert loss_pct == 25.0, f"❌ Loss should be 25%, got {loss_pct}%"

            print(f"✓ Circuit breaker triggers at {loss_pct:.1f}% loss")
            print(f"  Threshold: {agent3.portfolio.max_daily_loss_pct}%")

        except Exception as e:
            print(f"❌ Error testing circuit breaker: {e}")
            raise

        # Test 5: Risk monitor initialization
        print("\n[5] Testing risk monitor initialization...")
        try:
            risk_monitor2 = RiskMonitor(market_feed, db, check_interval=60)

            assert risk_monitor2.check_interval == 60, "❌ Check interval not set"
            assert not risk_monitor2.is_running, "❌ Should not be running initially"

            print("✓ Risk monitor initialized correctly")

        except Exception as e:
            print(f"❌ Error initializing risk monitor: {e}")
            raise

        # Test 6: Position with no stop-loss trigger
        print("\n[6] Testing position that should NOT trigger stop...")
        try:
            agent4 = MockAIAgent(
                agent_id="test_agent_4",
                name="Test Agent 4",
                model_name="Test Model",
                initial_balance=10000.0
            )

            agent4.execute_long("SOL/USDT", 1000.0, 150.0, leverage=1.0, volatility_24h=2.0)
            position = agent4.portfolio.positions["SOL/USDT"]

            # Small price drop, shouldn't trigger stop
            should_stop = position.should_stop_out(149.0)
            assert not should_stop, "❌ Should not trigger stop at small drop"

            # Time stop should also not trigger with few cycles
            position.cycles_in_loss = 2
            should_stop = position.should_time_stop()
            assert not should_stop, "❌ Should not trigger time stop at 2 cycles"

            print("✓ Stop-loss correctly does NOT trigger on small moves")

        except Exception as e:
            print(f"❌ Error testing no-trigger case: {e}")
            raise

        # Test 7: Stop-loss calculations with different leverages
        print("\n[7] Testing stop-loss with different leverages...")
        try:
            # 1x leverage
            agent5 = MockAIAgent(agent_id="test5", name="Test5", model_name="Test", initial_balance=10000.0)
            agent5.execute_long("BTC/USDT", 1000.0, 67000.0, leverage=1.0, volatility_24h=2.0)
            pos1x = agent5.portfolio.positions["BTC/USDT"]
            stop_1x = pos1x.get_stop_loss_price()
            # 1x leverage: 10% stop = 10% price drop = 67000 * 0.9 = 60300
            expected_1x = 67000.0 * 0.9
            assert abs(stop_1x - expected_1x) < 1.0, f"❌ 1x leverage stop incorrect: {stop_1x} vs {expected_1x}"

            # 5x leverage
            agent6 = MockAIAgent(agent_id="test6", name="Test6", model_name="Test", initial_balance=10000.0)
            agent6.execute_long("BTC/USDT", 1000.0, 67000.0, leverage=5.0, volatility_24h=2.0)
            pos5x = agent6.portfolio.positions["BTC/USDT"]
            stop_5x = pos5x.get_stop_loss_price()
            # 5x leverage: 10% stop / 5 = 2% price drop = 67000 * 0.98 = 65660
            expected_5x = 67000.0 * 0.98
            assert abs(stop_5x - expected_5x) < 1.0, f"❌ 5x leverage stop incorrect: {stop_5x} vs {expected_5x}"

            print("✓ Stop-loss calculations correct for different leverages")
            print(f"  1x leverage: ${stop_1x:,.2f} (10% drop)")
            print(f"  5x leverage: ${stop_5x:,.2f} (2% drop)")

        except Exception as e:
            print(f"❌ Error testing leverage stops: {e}")
            raise

    print("\n" + "="*60)
    print("✅ Risk Monitor Tests: PASSED")
    print("="*60)
    return True


if __name__ == "__main__":
    try:
        success = asyncio.run(test_risk_monitor())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Tests failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
