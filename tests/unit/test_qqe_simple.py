#!/usr/bin/env python3
import sys
from pathlib import Path
# Add project root to path (go up 2 levels from tests/unit/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from datetime import datetime
import pandas as pd
import numpy as np

from src.database.schema import Database
from src.strategies.qe_momentum_strategy import QQEMomentumStrategy

def analyze_current_market():
    """Analyze current market with QQE strategy"""
    db = Database()
    
    print("\n=== QQE Strategy Analysis - Current Market ===")
    print(f"Time: {datetime.now()}")
    
    # Get top symbols
    symbols = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT', 'XRP/USDT', 
               'ADA/USDT', 'DOGE/USDT', 'AVAX/USDT', 'DOT/USDT', 'MATIC/USDT']
    
    strategy = QQEMomentumStrategy()
    
    print("\nAnalyzing symbols...")
    print("-" * 80)
    print(f"{'Symbol':10} {'Price':10} {'QQE':8} {'RSI':8} {'Volume':10} {'Score':8} {'Signal':8}")
    print("-" * 80)
    
    signals = []
    
    for symbol in symbols:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get recent data
            cursor.execute("""
                SELECT timestamp, close, volume
                FROM market_data
                WHERE symbol = ? 
                ORDER BY timestamp DESC
                LIMIT 200
            """, (symbol,))
            
            data = cursor.fetchall()
            
            if len(data) < 100:
                continue
            
            # Get current values
            current_price = data[0][1]
            current_volume = data[0][2]
            
            # Calculate average volume
            recent_volumes = [row[2] for row in data[:20]]
            avg_volume = np.mean(recent_volumes)
            volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
            
            # Get closes for QQE
            closes = np.array([row[1] for row in reversed(data)])
            
            # Calculate QQE
            qqe_data = strategy.calculate_qqe(closes)
            current_qqe = qqe_data['rsi_ma'][-1]
            current_rsi = qqe_data['rsi'][-1]
            
            # Simple score calculation
            score = 0
            signal = "NEUTRAL"
            
            # QQE above 50
            if current_qqe > 50:
                score += 0.3
                if current_qqe > 60:
                    score += 0.1
            
            # Volume spike
            if volume_ratio > 1.5:
                score += 0.2
            
            # RSI not overbought
            if current_rsi < 70:
                score += 0.1
            
            # Check for QQE cross
            if len(qqe_data['rsi_ma']) > 1:
                prev_qqe = qqe_data['rsi_ma'][-2]
                if current_qqe > 50 and prev_qqe <= 50:
                    score += 0.2
                    signal = "BUY CROSS"
                elif current_qqe > 50:
                    signal = "BULLISH"
                elif current_qqe < 50:
                    signal = "BEARISH"
            
            print(f"{symbol:10} ${current_price:9.2f} {current_qqe:7.1f} {current_rsi:7.1f} "
                  f"{volume_ratio:9.1f}x {score:7.2f} {signal:8}")
            
            if score >= 0.55:
                signals.append({
                    'symbol': symbol,
                    'price': current_price,
                    'qqe': current_qqe,
                    'rsi': current_rsi,
                    'score': score,
                    'signal': signal
                })
    
    print("-" * 80)
    
    if signals:
        print(f"\n🚀 FOUND {len(signals)} TRADING SIGNALS:")
        for sig in signals:
            print(f"\n  {sig['symbol']}:")
            print(f"    Entry Price: ${sig['price']:.2f}")
            print(f"    QQE Value: {sig['qqe']:.1f}")
            print(f"    Score: {sig['score']:.2f}")
            print(f"    Signal Type: {sig['signal']}")
            print(f"    Stop Loss: ${sig['price'] * 0.988:.2f} (-1.2%)")
            print(f"    Take Profit: ${sig['price'] * 1.025:.2f} (+2.5%)")
    else:
        print("\n❌ No signals found in current market conditions")
    
    # Market overview
    print("\n=== MARKET OVERVIEW ===")
    
    bullish_count = 0
    bearish_count = 0
    
    with db.get_connection() as conn:
        for symbol in symbols[:5]:  # Top 5 for overview
            cursor = conn.cursor()
            cursor.execute("""
                SELECT close FROM market_data
                WHERE symbol = ? 
                ORDER BY timestamp DESC
                LIMIT 2
            """, (symbol,))
            
            prices = cursor.fetchall()
            if len(prices) == 2:
                change = (prices[0][0] - prices[1][0]) / prices[1][0] * 100
                if change > 0:
                    bullish_count += 1
                else:
                    bearish_count += 1
                
                print(f"{symbol}: ${prices[0][0]:.2f} ({change:+.2f}%)")
    
    print(f"\nMarket Sentiment: {bullish_count} Bullish / {bearish_count} Bearish")
    
    return signals

if __name__ == '__main__':
    # First collect latest data
    print("Collecting latest market data...")
    from src.data_collection.collector import DataCollector
    collector = DataCollector()
    collector.run_once()
    
    # Then analyze
    signals = analyze_current_market()
    
    # Recommendation
    print("\n=== TRADING RECOMMENDATION ===")
    if signals:
        print("✅ Market conditions favorable for QQE strategy")
        print("Consider opening positions in signaled symbols")
        print("Risk management: 1.2% stop loss, 2.5% take profit")
    else:
        print("⏸️  Wait for better entry signals")
        print("Market may be in consolidation or transition")
        print("Continue monitoring for QQE crosses above 50")