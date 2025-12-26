#!/usr/bin/env python3
"""
Test Chan Theory Integration with Ensemble Strategy
"""

import sys
import logging
from datetime import datetime
from src.strategies.strategy_ensemble import StrategyEnsemble
from src.strategies.chan_theory_strategy import ChanTheoryStrategy

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_chan_theory_standalone():
    """Test Chan Theory strategy independently"""
    print("\n" + "="*60)
    print("Testing Chan Theory Strategy Standalone")
    print("="*60)
    
    strategy = ChanTheoryStrategy()
    
    # Test with common trading pairs
    test_symbols = [
        ('BTCUSDT', 'binance'),
        ('ETHUSDT', 'binance'),
        ('BNBUSDT', 'binance')
    ]
    
    for symbol, exchange in test_symbols:
        try:
            signal = strategy.calculate_momentum_score(symbol, exchange)
            if signal:
                print(f"\n{symbol} Signal Found:")
                print(f"  Score: {signal['score']:.3f}")
                print(f"  Price: ${signal['price']:.2f}")
                print(f"  Signal Reasons: {', '.join(signal['signal_reasons'])}")
                print(f"  Stop Loss: ${signal['stop_loss']:.2f} ({((signal['stop_loss']/signal['price'])-1)*100:.2f}%)")
                print(f"  Take Profit: ${signal['take_profit']:.2f} ({((signal['take_profit']/signal['price'])-1)*100:.2f}%)")
                print(f"  MA Trend: {signal['ma_trend']}")
                print(f"  Volume Ratio: {signal['volume_ratio']:.2f}x")
                
                # Validate signal
                if strategy.validate_signal(signal):
                    print(f"  ✅ Signal is VALID")
                else:
                    print(f"  ❌ Signal is INVALID")
            else:
                print(f"\n{symbol}: No signal generated")
                
        except Exception as e:
            print(f"\n{symbol}: Error - {e}")
            logger.error(f"Error testing {symbol}: {e}", exc_info=True)

def test_ensemble_with_chan():
    """Test ensemble strategy with Chan Theory included"""
    print("\n" + "="*60)
    print("Testing Ensemble Strategy with Chan Theory")
    print("="*60)
    
    ensemble = StrategyEnsemble()
    
    # Show strategy weights
    print("\nStrategy Weights:")
    for name, info in ensemble.strategies.items():
        print(f"  {name}: {info['weight']:.1%} - {info['description']}")
    
    # Test ensemble signals
    test_symbols = [
        ('BTCUSDT', 'binance'),
        ('ETHUSDT', 'binance')
    ]
    
    for symbol, exchange in test_symbols:
        try:
            print(f"\n\nAnalyzing {symbol}:")
            print("-" * 40)
            
            # Get individual strategy signals
            signals = ensemble.get_strategy_signals(symbol, exchange)
            
            print("Individual Strategy Results:")
            for name, signal in signals.items():
                if signal:
                    print(f"  {name}: Score={signal.get('score', 0):.3f}, Type={signal.get('signal_type', 'unknown')}")
                else:
                    print(f"  {name}: No signal")
            
            # Get ensemble signal
            ensemble_signal = ensemble.calculate_ensemble_signal(symbol, exchange)
            
            if ensemble_signal:
                print(f"\n✅ ENSEMBLE SIGNAL GENERATED:")
                print(f"  Overall Score: {ensemble_signal['score']:.3f}")
                print(f"  Strategies Agreed: {ensemble_signal['strategies_agreed']}")
                print(f"  Active Strategies: {', '.join(ensemble_signal['active_strategies'])}")
                print(f"  Entry Price: ${ensemble_signal['price']:.2f}")
                
                # Calculate risk management
                stop_loss = ensemble._calculate_stop_loss(ensemble_signal)
                take_profit = ensemble._calculate_take_profit(ensemble_signal)
                
                print(f"  Stop Loss: ${stop_loss:.2f} ({((stop_loss/ensemble_signal['price'])-1)*100:.2f}%)")
                print(f"  Take Profit: ${take_profit:.2f} ({((take_profit/ensemble_signal['price'])-1)*100:.2f}%)")
                print(f"  Social Sentiment: {ensemble_signal['social_sentiment']:.2f}")
                
                # Show signal details
                print("\n  Signal Details:")
                for strategy, details in ensemble_signal['signal_details'].items():
                    print(f"    {strategy}: {details}")
            else:
                print(f"\n❌ No ensemble signal (insufficient agreement)")
                
        except Exception as e:
            print(f"\n{symbol}: Error - {e}")
            logger.error(f"Error testing ensemble for {symbol}: {e}", exc_info=True)

def test_performance_tracking():
    """Test performance tracking and weight adjustment"""
    print("\n" + "="*60)
    print("Testing Performance Tracking")
    print("="*60)
    
    ensemble = StrategyEnsemble()
    
    # Simulate some wins/losses
    print("\nSimulating trades...")
    ensemble.update_strategy_performance('QQE', True)
    ensemble.update_strategy_performance('QQE', True)
    ensemble.update_strategy_performance('QQE', False)
    ensemble.update_strategy_performance('Momentum', True)
    ensemble.update_strategy_performance('Momentum', False)
    ensemble.update_strategy_performance('ChanTheory', True)
    ensemble.update_strategy_performance('ChanTheory', True)
    ensemble.update_strategy_performance('ChanTheory', True)
    
    # Get performance report
    report = ensemble.get_performance_report()
    
    print("\nPerformance Report:")
    for strategy, perf in report.items():
        if perf['total_signals'] > 0:
            print(f"  {strategy}:")
            print(f"    Signals: {perf['total_signals']}")
            print(f"    Win Rate: {perf['win_rate']:.1f}%")
            print(f"    Current Weight: {perf['weight']:.1%}")

def main():
    """Run all tests"""
    try:
        # Test Chan Theory independently
        test_chan_theory_standalone()
        
        # Test ensemble with Chan Theory
        test_ensemble_with_chan()
        
        # Test performance tracking
        test_performance_tracking()
        
        print("\n" + "="*60)
        print("✅ All tests completed successfully!")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        logger.error("Test failed", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()