"""Test Market Data Feed"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.alpha_arena.data.market_feed import MarketDataFeed


async def test_market_feed():
    """Test fetching market data from Binance"""
    print("\n" + "="*60)
    print("Testing Market Data Feed")
    print("="*60)

    feed = MarketDataFeed()

    # Test 1: Fetch market data
    print("\n[1] Fetching live market data...")
    try:
        market_data = await feed.get_latest_data()

        # Verify data structure
        assert market_data.prices, "❌ No prices fetched"
        assert len(market_data.prices) == 7, f"❌ Expected 7 symbols, got {len(market_data.prices)}"

        print(f"✓ Successfully fetched data for {len(market_data.prices)} symbols")

        # Check each symbol
        for symbol in ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'BNB/USDT', 'ADA/USDT', 'XRP/USDT', 'DOGE/USDT']:
            assert symbol in market_data.prices, f"❌ Missing symbol: {symbol}"
            price = market_data.prices[symbol]
            assert price > 0, f"❌ Invalid price for {symbol}: {price}"
            print(f"  {symbol:12} ${price:>10,.2f}")

        print("✓ All symbols have valid prices")

    except Exception as e:
        print(f"❌ Error fetching market data: {e}")
        raise

    # Test 2: Check indicators (including new ones)
    print("\n[2] Checking technical indicators...")
    try:
        for symbol, indicators in market_data.indicators.items():
            # Check original indicators
            assert 'rsi' in indicators, f"❌ Missing RSI for {symbol}"
            assert 'macd' in indicators, f"❌ Missing MACD for {symbol}"
            assert 'bb_upper' in indicators, f"❌ Missing Bollinger Bands for {symbol}"
            assert 'ema_20' in indicators, f"❌ Missing EMA 20 for {symbol}"
            assert 'ema_50' in indicators, f"❌ Missing EMA 50 for {symbol}"

            # Check new indicators
            assert 'atr' in indicators, f"❌ Missing ATR for {symbol}"
            assert 'obv' in indicators, f"❌ Missing OBV for {symbol}"

            # Verify RSI is in valid range (0-100)
            rsi = indicators['rsi']
            assert 0 <= rsi <= 100, f"❌ Invalid RSI value: {rsi}"

            # Verify ATR is positive
            atr = indicators['atr']
            assert atr >= 0, f"❌ ATR should be non-negative: {atr}"

            print(f"  {symbol}: RSI={rsi:.2f}, MACD={indicators['macd']:.4f}, ATR={atr:.2f}")

        print("✓ All indicators (including ATR & OBV) calculated correctly")

    except Exception as e:
        print(f"❌ Error checking indicators: {e}")
        raise

    # Test 3: Verify MACD calculation is correct
    print("\n[3] Verifying MACD calculation...")
    try:
        for symbol, indicators in market_data.indicators.items():
            macd = indicators.get('macd', 0)
            macd_signal = indicators.get('macd_signal', 0)
            macd_hist = indicators.get('macd_hist', 0)

            # MACD histogram should be MACD - Signal
            expected_hist = macd - macd_signal
            assert abs(macd_hist - expected_hist) < 0.0001, \
                f"❌ MACD histogram incorrect for {symbol}: {macd_hist} vs {expected_hist}"

        print("✓ MACD calculations verified")

    except Exception as e:
        print(f"❌ Error verifying MACD: {e}")
        raise

    # Test 4: Verify data freshness
    print("\n[4] Verifying data freshness...")
    from datetime import datetime, timedelta

    now = datetime.now()
    data_age = (now - market_data.timestamp).total_seconds()

    assert data_age < 60, f"❌ Data is too old: {data_age:.1f} seconds"
    print(f"✓ Data is fresh (age: {data_age:.1f}s)")

    # Test 5: Check price change data
    print("\n[5] Checking price change data...")
    try:
        assert len(market_data.price_change_24h) > 0, "❌ No 24h price changes"
        assert len(market_data.price_change_1h) > 0, "❌ No 1h price changes"

        for symbol in market_data.prices.keys():
            if symbol in market_data.price_change_24h:
                change_24h = market_data.price_change_24h[symbol]
                print(f"  {symbol}: 24h change {change_24h:+.2f}%")

        print("✓ Price change data available")

    except Exception as e:
        print(f"❌ Error checking price changes: {e}")
        raise

    print("\n" + "="*60)
    print("✅ Market Feed Tests: PASSED")
    print("="*60)
    return True


if __name__ == "__main__":
    try:
        success = asyncio.run(test_market_feed())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Tests failed: {e}")
        sys.exit(1)
