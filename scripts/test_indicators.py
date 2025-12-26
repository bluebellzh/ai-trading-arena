"""Test script to verify technical indicator calculations"""

import numpy as np
import ccxt
import sys

# Import the market feed
sys.path.append('/Users/haiyanzhang/dev/tradingapp')
from src.alpha_arena.data.market_feed import MarketDataFeed

def test_rsi_calculation():
    """Test RSI calculation against known values"""
    print("=" * 60)
    print("TESTING RSI CALCULATION")
    print("=" * 60)

    # Test with simple data
    prices = np.array([44, 44.5, 45, 45.5, 45, 44.5, 44, 43.5, 44, 44.5, 45, 45.5, 46, 46.5, 47, 47.5, 48, 48.5, 49, 49.5])

    feed = MarketDataFeed()
    rsi = feed._calculate_rsi(prices, 14)
    print(f"Test RSI: {rsi:.2f}")

    # Manual calculation using Wilder's smoothing (correct method)
    deltas = np.diff(prices)
    gains = np.where(deltas > 0, deltas, 0)
    losses = np.where(deltas < 0, -deltas, 0)

    # Current implementation (SMA)
    avg_gain_sma = np.mean(gains[-14:])
    avg_loss_sma = np.mean(losses[-14:])

    if avg_loss_sma == 0:
        rsi_sma = 100.0
    else:
        rs_sma = avg_gain_sma / avg_loss_sma
        rsi_sma = 100 - (100 / (1 + rs_sma))

    print(f"RSI using SMA (old method): {rsi_sma:.2f}")

    # Correct implementation (Wilder's EMA)
    avg_gain_ema = np.mean(gains[:14])  # First value is SMA
    avg_loss_ema = np.mean(losses[:14])

    # Then apply Wilder's smoothing for remaining values
    for i in range(14, len(gains)):
        avg_gain_ema = (avg_gain_ema * 13 + gains[i]) / 14
        avg_loss_ema = (avg_loss_ema * 13 + losses[i]) / 14

    if avg_loss_ema == 0:
        rsi_ema = 100.0
    else:
        rs_ema = avg_gain_ema / avg_loss_ema
        rsi_ema = 100 - (100 / (1 + rs_ema))

    print(f"RSI using Wilder's EMA (correct method): {rsi_ema:.2f}")
    print(f"Difference: {abs(rsi - rsi_ema):.2f}")

    if abs(rsi - rsi_ema) < 0.1:
        print("✓✓✓ RSI FIX VERIFIED: Now using Wilder's EMA correctly!")
        return True
    else:
        print(f"⚠️  WARNING: RSI calculation still differs from Wilder's method by {abs(rsi - rsi_ema):.2f}")
        return False

def test_macd_calculation():
    """Test MACD calculation"""
    print("\n" + "=" * 60)
    print("TESTING MACD CALCULATION")
    print("=" * 60)

    # Generate test data
    np.random.seed(42)
    prices = np.cumsum(np.random.randn(100) * 0.5) + 100

    feed = MarketDataFeed()
    macd, signal, hist = feed._calculate_macd(prices, 12, 26, 9)

    print(f"MACD: {macd:.4f}")
    print(f"Signal: {signal:.4f}")
    print(f"Histogram: {hist:.4f}")

    # Verify histogram = macd - signal
    expected_hist = macd - signal
    if abs(hist - expected_hist) < 0.0001:
        print("✓ MACD histogram calculation is correct")
        return True
    else:
        print(f"⚠️  WARNING: Histogram mismatch! Expected: {expected_hist:.4f}, Got: {hist:.4f}")
        return False

def test_with_real_data():
    """Test with real market data from Binance"""
    print("\n" + "=" * 60)
    print("TESTING WITH REAL BINANCE DATA")
    print("=" * 60)

    try:
        exchange = ccxt.binance({'enableRateLimit': True})

        # Fetch BTC data
        print("\nFetching BTC/USDT data from Binance...")
        ohlcv = exchange.fetch_ohlcv('BTC/USDT', '5m', limit=100)

        feed = MarketDataFeed()
        indicators = feed._calculate_indicators(ohlcv)

        print("\nCalculated Indicators:")
        print(f"  RSI: {indicators.get('rsi', 0):.2f}")
        print(f"  MACD: {indicators.get('macd', 0):.4f}")
        print(f"  MACD Signal: {indicators.get('macd_signal', 0):.4f}")
        print(f"  MACD Histogram: {indicators.get('macd_hist', 0):.4f}")
        print(f"  BB Upper: ${indicators.get('bb_upper', 0):,.2f}")
        print(f"  BB Middle: ${indicators.get('bb_middle', 0):,.2f}")
        print(f"  BB Lower: ${indicators.get('bb_lower', 0):,.2f}")
        print(f"  EMA 20: ${indicators.get('ema_20', 0):,.2f}")
        print(f"  EMA 50: ${indicators.get('ema_50', 0):,.2f}")
        print(f"  ATR: {indicators.get('atr', 0):.2f}")
        print(f"  OBV: {indicators.get('obv', 0):,.0f}")

        # Sanity checks
        current_price = ohlcv[-1][4]  # Last close
        print(f"\nCurrent BTC Price: ${current_price:,.2f}")

        issues = []

        # RSI should be 0-100
        if not (0 <= indicators['rsi'] <= 100):
            issues.append(f"RSI out of range: {indicators['rsi']}")

        # BB middle should be close to current price
        bb_middle = indicators['bb_middle']
        if abs(bb_middle - current_price) / current_price > 0.05:  # >5% difference
            issues.append(f"BB middle (${bb_middle:,.2f}) is >5% away from current price (${current_price:,.2f})")

        # EMA 20 should be close to current price
        ema_20 = indicators['ema_20']
        if abs(ema_20 - current_price) / current_price > 0.10:  # >10% difference
            issues.append(f"EMA 20 (${ema_20:,.2f}) is >10% away from current price (${current_price:,.2f})")

        # BB upper should be > middle > lower
        if not (indicators['bb_upper'] > indicators['bb_middle'] > indicators['bb_lower']):
            issues.append("BB bands are not properly ordered")

        if issues:
            print("\n⚠️  POTENTIAL ISSUES FOUND:")
            for issue in issues:
                print(f"   - {issue}")
            return False
        else:
            print("\n✓ All sanity checks passed")
            return True

    except Exception as e:
        print(f"⚠️  Error fetching real data: {e}")
        return False

def main():
    print("\n🔍 TECHNICAL INDICATOR VERIFICATION TEST\n")

    results = []

    # Run tests
    results.append(("RSI Calculation", test_rsi_calculation()))
    results.append(("MACD Calculation", test_macd_calculation()))
    results.append(("Real Data Test", test_with_real_data()))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {test_name}")

    all_passed = all(r[1] for r in results)

    if not all_passed:
        print("\n⚠️  CRITICAL: Some indicator calculations may be incorrect!")
        print("   This could explain why the AI agent is losing money.")
    else:
        print("\n✓ All tests passed - indicators appear to be calculated correctly")

if __name__ == "__main__":
    main()
