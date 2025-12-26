#!/usr/bin/env python3
"""
Test the ensemble strategy system
"""
import sys
from pathlib import Path
# Add project root to path (go up 2 levels from tests/unit/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.strategies.strategy_ensemble import StrategyEnsemble
from src.data_collection.exchange_connector import ExchangeConnector
from datetime import datetime


def test_ensemble_signals():
    print("="*60)
    print("ENSEMBLE STRATEGY TEST")
    print("="*60)
    print(f"Time: {datetime.now()}")
    print()
    
    # Initialize components
    ensemble = StrategyEnsemble()
    connector = ExchangeConnector()
    
    # Initialize strategies
    ensemble.initialize_strategies()
    
    print("Strategy Configuration:")
    for name, info in ensemble.strategies.items():
        print(f"  {name}: {info['weight']:.0%} weight, "
              f"min score: {info['min_score']}")
    print(f"\nMinimum strategies required: {ensemble.min_strategies_agree}")
    print(f"Minimum confidence: {ensemble.min_confidence:.0%}")
    print()
    
    # Test on top symbols
    print("Testing ensemble on top symbols...")
    print("-"*60)
    
    symbols = connector.fetch_top_symbols(limit=10)
    found_signals = []
    
    for symbol in symbols:
        print(f"\n{symbol}:")
        
        # Get individual strategy signals
        signals = ensemble.get_strategy_signals(symbol, 'binance')
        
        # Show individual results
        active_count = 0
        for strategy, signal in signals.items():
            if signal:
                status = "✅" if signal['score'] >= ensemble.strategies[strategy]['min_score'] else "❌"
                print(f"  {strategy}: {status} Score={signal['score']:.2f}")
                if status == "✅":
                    active_count += 1
            else:
                print(f"  {strategy}: ⚫ No signal")
        
        # Calculate ensemble
        ensemble_signal = ensemble.calculate_ensemble_signal(symbol, 'binance')
        
        if ensemble_signal:
            print(f"\n  🎯 ENSEMBLE SIGNAL!")
            print(f"     Confidence: {ensemble_signal['confidence']:.2%}")
            print(f"     Strategies agreed: {ensemble_signal['strategies_agreed']}")
            print(f"     Active: {', '.join(ensemble_signal['active_strategies'])}")
            print(f"     Price: ${ensemble_signal['price']:.2f}")
            found_signals.append(ensemble_signal)
        else:
            if active_count > 0:
                print(f"\n  ❌ Not enough agreement ({active_count}/{ensemble.min_strategies_agree})")
            else:
                print(f"\n  ⚫ No ensemble signal")
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Symbols tested: {len(symbols)}")
    print(f"Ensemble signals found: {len(found_signals)}")
    
    if found_signals:
        print("\nTop signals by confidence:")
        found_signals.sort(key=lambda x: x['confidence'], reverse=True)
        for i, signal in enumerate(found_signals[:5]):
            print(f"{i+1}. {signal['symbol']}: {signal['confidence']:.2%} "
                  f"({len(signal['active_strategies'])} strategies)")
    
    # Test performance report
    print("\n" + "="*60)
    print("PERFORMANCE TRACKING TEST")
    print("="*60)
    
    # Simulate some trades
    print("Simulating strategy performance...")
    ensemble.update_strategy_performance('QQE', True)
    ensemble.update_strategy_performance('QQE', True)
    ensemble.update_strategy_performance('QQE', False)
    ensemble.update_strategy_performance('Momentum', True)
    ensemble.update_strategy_performance('Momentum', False)
    ensemble.update_strategy_performance('Momentum', False)
    
    report = ensemble.get_performance_report()
    print("\nStrategy Performance:")
    for name, stats in report.items():
        if stats['total_signals'] > 0:
            print(f"  {name}: {stats['win_rate']:.1f}% "
                  f"({stats['wins']}/{stats['total_signals']}) "
                  f"Weight: {stats['weight']:.0%}")


if __name__ == "__main__":
    test_ensemble_signals()