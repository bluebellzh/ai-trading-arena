"""Test AI Agent Base Class"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.alpha_arena.core.ai_agent import AIAgent
from src.alpha_arena.core.models import MarketData, TradingDecision, TradeAction, Position


# Mock AI Agent for testing
class MockAIAgent(AIAgent):
    """Mock agent for testing base functionality"""

    async def make_decision(self, market_data):
        return []

    def get_system_prompt(self):
        return "Mock agent for testing"


def test_ai_agent():
    """Test AI agent base class functionality"""
    print("\n" + "="*60)
    print("Testing AI Agent Base Class")
    print("="*60)

    # Test 1: Agent initialization
    print("\n[1] Testing agent initialization...")
    try:
        agent = MockAIAgent(
            agent_id="test_agent",
            name="Test Agent",
            model_name="Test Model",
            initial_balance=10000.0
        )

        assert agent.agent_id == "test_agent"
        assert agent.name == "Test Agent"
        assert agent.portfolio.cash_balance == 10000.0
        assert agent.portfolio.total_value == 10000.0
        assert agent.portfolio.max_daily_loss_pct == 20.0
        assert agent.portfolio.trading_suspended == False
        print("✓ Agent initialized correctly")

    except Exception as e:
        print(f"❌ Error initializing agent: {e}")
        raise

    # Test 2: LONG execution (with fees)
    print("\n[2] Testing LONG execution...")
    try:
        initial_cash = agent.portfolio.cash_balance
        success = agent.execute_long("BTC/USDT", 2000.0, 67000.0, leverage=2.0, volatility_24h=3.0)
        assert success, "❌ LONG execution failed"

        # Verify portfolio updated (cash - amount - fee)
        fee = 2000.0 * 0.001  # 0.1% fee
        expected_cash = initial_cash - 2000.0 - fee
        assert abs(agent.portfolio.cash_balance - expected_cash) < 0.01, f"❌ Cash incorrect: expected {expected_cash}, got {agent.portfolio.cash_balance}"
        assert "BTC/USDT" in agent.portfolio.positions, "❌ Position not created"

        position = agent.portfolio.positions["BTC/USDT"]
        expected_amount = 2000.0 / 67000.0
        assert abs(position.amount - expected_amount) < 0.0001, "❌ Incorrect position amount"
        assert position.leverage == 2.0, "❌ Incorrect leverage"
        assert position.stop_loss_pct == 10.0, "❌ Default stop-loss not set"
        assert position.cycles_in_loss == 0, "❌ cycles_in_loss should be 0"

        print(f"✓ LONG executed: {position.amount:.6f} BTC @ ${position.entry_price:,.2f} (2x leverage)")
        print(f"  Fee charged: ${fee:.2f}")

    except Exception as e:
        print(f"❌ Error executing LONG: {e}")
        raise

    # Test 3: Portfolio update with price changes
    print("\n[3] Testing portfolio value update and cycles_in_loss tracking...")
    try:
        # Update with lower price (position will be in loss)
        new_prices = {
            "BTC/USDT": 66000.0,  # Price decreased
            "ETH/USDT": 3500.0,
            "SOL/USDT": 150.0,
            "BNB/USDT": 640.0,
            "ADA/USDT": 0.45,
            "XRP/USDT": 2.10,
            "DOGE/USDT": 0.38
        }

        agent.update_portfolio(new_prices)

        position = agent.portfolio.positions["BTC/USDT"]
        assert position.unrealized_pnl < 0, "❌ Should have negative P&L"
        assert position.cycles_in_loss == 1, "❌ cycles_in_loss should be 1"

        # Update with higher price (position becomes profitable)
        new_prices["BTC/USDT"] = 68000.0
        agent.update_portfolio(new_prices)

        position = agent.portfolio.positions["BTC/USDT"]
        assert position.unrealized_pnl > 0, "❌ Should have positive P&L"
        assert position.cycles_in_loss == 0, "❌ cycles_in_loss should reset to 0"

        print(f"✓ Portfolio updated: ${agent.portfolio.total_value:,.2f}")
        print(f"  Unrealized P&L: ${agent.portfolio.unrealized_pnl:+,.2f}")
        print(f"  cycles_in_loss tracking works correctly")

    except Exception as e:
        print(f"❌ Error updating portfolio: {e}")
        raise

    # Test 4: SHORT execution
    print("\n[4] Testing SHORT execution...")
    try:
        success = agent.execute_short("ETH/USDT", 1500.0, 3500.0, leverage=1.0, volatility_24h=2.0)
        assert success, "❌ SHORT execution failed"

        assert "ETH/USDT" in agent.portfolio.positions, "❌ SHORT position not created"
        position = agent.portfolio.positions["ETH/USDT"]
        assert position.direction.value == "SHORT", "❌ Position should be SHORT"

        print(f"✓ SHORT executed: {position.amount:.6f} ETH @ ${position.entry_price:,.2f}")

    except Exception as e:
        print(f"❌ Error executing SHORT: {e}")
        raise

    # Test 5: CLOSE execution (with fees)
    print("\n[5] Testing CLOSE execution...")
    try:
        position = agent.portfolio.positions["BTC/USDT"]
        initial_realized_pnl = agent.portfolio.realized_pnl

        close_info = agent.execute_close("BTC/USDT", 68000.0)
        assert close_info.get('success'), "❌ CLOSE execution failed"

        # Verify position removed
        assert "BTC/USDT" not in agent.portfolio.positions, "❌ Position not removed"

        # Verify realized P&L updated (should include fees)
        assert agent.portfolio.realized_pnl != initial_realized_pnl, "❌ Realized P&L not updated"

        print(f"✓ CLOSE executed successfully")
        print(f"  Realized P&L: ${close_info['realized_pnl']:+,.2f}")

    except Exception as e:
        print(f"❌ Error executing CLOSE: {e}")
        raise

    # Test 6: Leverage validation
    print("\n[6] Testing leverage validation...")
    try:
        # High volatility should cap leverage
        validated_lev = agent.validate_leverage("SOL/USDT", 10.0, volatility_24h=12.0)
        assert validated_lev == 2.0, f"❌ High volatility should cap at 2x, got {validated_lev}x"

        # Low volatility allows high leverage
        validated_lev = agent.validate_leverage("SOL/USDT", 10.0, volatility_24h=1.0)
        assert validated_lev == 10.0, f"❌ Low volatility should allow 10x, got {validated_lev}x"

        print("✓ Leverage validation working correctly")

    except Exception as e:
        print(f"❌ Error in leverage validation: {e}")
        raise

    # Test 7: Market regime detection
    print("\n[7] Testing market regime detection...")
    try:
        market_data = MarketData(
            timestamp=datetime.now(),
            prices={"BTC/USDT": 67000.0, "ETH/USDT": 3500.0},
            volume_24h={"BTC/USDT": 28000000000.0},
            price_change_24h={"BTC/USDT": 2.5, "ETH/USDT": 12.0},
            price_change_1h={"BTC/USDT": 0.5},
            indicators={"BTC/USDT": {"ema_50": 63000.0}, "ETH/USDT": {"ema_50": 3500.0}}
        )

        # Test high volatility detection
        regime = agent.detect_market_regime("ETH/USDT", market_data)
        assert regime == "HIGHLY_VOLATILE", f"❌ Expected HIGHLY_VOLATILE, got {regime}"

        # Test strong uptrend detection
        regime = agent.detect_market_regime("BTC/USDT", market_data)
        assert regime == "STRONG_UPTREND", f"❌ Expected STRONG_UPTREND, got {regime}"

        print("✓ Market regime detection working correctly")

    except Exception as e:
        print(f"❌ Error in regime detection: {e}")
        raise

    # Test 8: Stop-loss calculations
    print("\n[8] Testing stop-loss functionality...")
    try:
        # Open a position
        agent.execute_short("SOL/USDT", 1000.0, 150.0, leverage=5.0, volatility_24h=4.0)
        position = agent.portfolio.positions["SOL/USDT"]

        # Test stop-loss price calculation
        stop_price = position.get_stop_loss_price()
        # With 5x leverage and 10% stop, adjusted stop = 10/5 = 2%
        # SHORT position, so stop is above entry: 150 * 1.02 = 153
        expected_stop = 150.0 * 1.02
        assert abs(stop_price - expected_stop) < 0.01, f"❌ Stop price incorrect: expected {expected_stop}, got {stop_price}"

        # Test should_stop_out
        should_stop = position.should_stop_out(153.5)
        assert should_stop, "❌ Should trigger stop-loss at 153.5"

        should_stop = position.should_stop_out(151.0)
        assert not should_stop, "❌ Should not trigger stop-loss at 151.0"

        print("✓ Stop-loss calculations correct")

    except Exception as e:
        print(f"❌ Error testing stop-loss: {e}")
        raise

    # Test 9: Circuit breaker
    print("\n[9] Testing circuit breaker...")
    try:
        # Simulate large loss
        agent.portfolio.total_value = 7500.0  # -25% from initial 10000

        is_triggered = agent.portfolio.is_circuit_breaker_triggered(agent.initial_balance)
        assert is_triggered, "❌ Circuit breaker should trigger at -25%"

        loss_pct = agent.portfolio.get_current_loss_pct(agent.initial_balance)
        assert loss_pct == 25.0, f"❌ Loss should be 25%, got {loss_pct}%"

        print("✓ Circuit breaker working correctly")

    except Exception as e:
        print(f"❌ Error testing circuit breaker: {e}")
        raise

    # Test 10: Time-based stop
    print("\n[10] Testing time-based stop...")
    try:
        position = agent.portfolio.positions["SOL/USDT"]

        # Simulate 6 losing cycles
        position.cycles_in_loss = 6
        position.unrealized_pnl = -50.0

        should_stop = position.should_time_stop()
        assert should_stop, "❌ Should trigger time-based stop after 6 cycles"

        # Reset
        position.cycles_in_loss = 3
        should_stop = position.should_time_stop()
        assert not should_stop, "❌ Should not trigger time-based stop at 3 cycles"

        print("✓ Time-based stop working correctly")

    except Exception as e:
        print(f"❌ Error testing time-based stop: {e}")
        raise

    # Test 11: Performance summary
    print("\n[11] Testing performance summary...")
    try:
        summary = agent.get_performance_summary()

        assert 'total_value' in summary
        assert 'return_pct' in summary
        assert 'realized_pnl' in summary

        print("✓ Performance summary generated")
        print(f"  Total Value: ${summary['total_value']:,.2f}")
        print(f"  Return: {summary['return_pct']:+.2f}%")

    except Exception as e:
        print(f"❌ Error getting summary: {e}")
        raise

    # Test 12: Prompt building with new features
    print("\n[12] Testing enhanced prompt building...")
    try:
        market_data = MarketData(
            timestamp=datetime.now(),
            prices={"BTC/USDT": 67000.0, "ETH/USDT": 3500.0, "SOL/USDT": 150.0,
                    "BNB/USDT": 640.0, "ADA/USDT": 0.45, "XRP/USDT": 2.10, "DOGE/USDT": 0.38},
            volume_24h={"BTC/USDT": 28000000000.0},
            price_change_24h={"BTC/USDT": 2.5, "ETH/USDT": 3.0, "SOL/USDT": 4.5},
            price_change_1h={"BTC/USDT": 0.5},
            indicators={"BTC/USDT": {"rsi": 55.0, "macd": 0.0012, "bb_upper": 68000.0,
                                     "bb_middle": 67000.0, "bb_lower": 66000.0,
                                     "ema_20": 67200.0, "ema_50": 66800.0,
                                     "macd_signal": 0.0010, "macd_hist": 0.0002,
                                     "atr": 1200.0, "obv": 15000000}}
        )

        prompt = agent.build_market_prompt(market_data)

        # Check for new features in prompt
        assert "PORTFOLIO" in prompt
        assert "MARKET DATA" in prompt
        assert "Market Regime" in prompt
        assert "ATR" in prompt
        assert "OBV" in prompt
        assert "CORRELATION RISK" in prompt
        assert "PATTERN RECOGNITION" in prompt
        assert "EXPECTED VALUE" in prompt
        assert len(prompt) > 1000, f"❌ Prompt too short: {len(prompt)} characters"

        print("✓ Enhanced market prompt built successfully")
        print(f"  Prompt length: {len(prompt)} characters")

    except Exception as e:
        print(f"❌ Error building prompt: {e}")
        raise

    print("\n" + "="*60)
    print("✅ AI Agent Tests: PASSED")
    print("="*60)
    return True


if __name__ == "__main__":
    try:
        success = test_ai_agent()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Tests failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
