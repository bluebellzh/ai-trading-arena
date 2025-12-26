#!/usr/bin/env python3
"""
Compare single strategy vs ensemble performance
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.strategies.qe_momentum_strategy import QQEMomentumStrategy
from src.strategies.strategy_ensemble import StrategyEnsemble
from src.data_collection.exchange_connector import ExchangeConnector
from datetime import datetime


def compare_strategies():
    print("="*80)
    print("SINGLE STRATEGY vs ENSEMBLE COMPARISON")
    print("="*80)
    print(f"Time: {datetime.now()}")
    print()
    
    # Initialize components
    qqe_strategy = QQEMomentumStrategy()
    ensemble = StrategyEnsemble()
    connector = ExchangeConnector()
    
    # Get top symbols
    print("Fetching top trading symbols...")
    symbols = connector.fetch_top_symbols(limit=15)
    
    # Track signals
    qqe_signals = []
    ensemble_signals = []
    
    print("\nAnalyzing symbols...")
    print("-"*80)
    
    for symbol in symbols:
        print(f"\n{symbol}:")
        
        # Get QQE signal
        qqe_signal = qqe_strategy.calculate_momentum_score(symbol, 'binance')
        if qqe_signal and qqe_signal.get('score', 0) >= 0.6:
            qqe_signals.append(qqe_signal)
            print(f"  QQE: ✅ Signal (score={qqe_signal['score']:.2f})")
        else:
            print(f"  QQE: ❌ No signal")
        
        # Get ensemble signal
        ensemble_signal = ensemble.calculate_ensemble_signal(symbol, 'binance')
        if ensemble_signal:
            ensemble_signals.append(ensemble_signal)
            print(f"  Ensemble: ✅ Signal (confidence={ensemble_signal['confidence']:.2%}, "
                  f"{ensemble_signal['strategies_agreed']} strategies)")
        else:
            print(f"  Ensemble: ❌ No signal (insufficient agreement)")
    
    # Summary comparison
    print("\n" + "="*80)
    print("SUMMARY COMPARISON")
    print("="*80)
    
    print(f"\nSignals Generated:")
    print(f"  QQE Strategy: {len(qqe_signals)} signals")
    print(f"  Ensemble: {len(ensemble_signals)} signals")
    print(f"  Reduction: {((len(qqe_signals) - len(ensemble_signals)) / len(qqe_signals) * 100):.1f}% fewer signals")
    
    print(f"\nQQE Signals (Top 5):")
    qqe_signals.sort(key=lambda x: x['score'], reverse=True)
    for i, signal in enumerate(qqe_signals[:5]):
        print(f"  {i+1}. {signal['symbol']}: score={signal['score']:.2f}")
    
    print(f"\nEnsemble Signals (All):")
    ensemble_signals.sort(key=lambda x: x['confidence'], reverse=True)
    for i, signal in enumerate(ensemble_signals):
        print(f"  {i+1}. {signal['symbol']}: confidence={signal['confidence']:.2%} "
              f"({', '.join(signal['active_strategies'])})")
    
    # Analysis
    print("\n" + "="*80)
    print("ANALYSIS")
    print("="*80)
    
    print("\n📊 Key Differences:")
    print("1. Signal Quantity:")
    print(f"   - QQE generates more signals (good for active trading)")
    print(f"   - Ensemble is more selective (good for quality)")
    
    print("\n2. Confidence Level:")
    print(f"   - QQE: Single indicator confidence")
    print(f"   - Ensemble: Multi-strategy validation")
    
    print("\n3. Risk Profile:")
    print(f"   - QQE: Higher frequency, more false positives")
    print(f"   - Ensemble: Lower frequency, higher conviction")
    
    print("\n4. Best Use Cases:")
    print(f"   - QQE: Traders wanting more opportunities")
    print(f"   - Ensemble: Traders prioritizing win rate")
    
    # Show which QQE signals were filtered out
    filtered_symbols = []
    for qqe_sig in qqe_signals:
        if not any(ens_sig['symbol'] == qqe_sig['symbol'] for ens_sig in ensemble_signals):
            filtered_symbols.append(qqe_sig['symbol'])
    
    if filtered_symbols:
        print(f"\n🔍 QQE signals filtered out by ensemble:")
        for symbol in filtered_symbols[:5]:
            print(f"   - {symbol} (insufficient multi-strategy agreement)")
    
    print("\n💡 Recommendation:")
    print("   Use ensemble for main positions (higher confidence)")
    print("   Use QQE for smaller exploratory trades")


if __name__ == "__main__":
    compare_strategies()