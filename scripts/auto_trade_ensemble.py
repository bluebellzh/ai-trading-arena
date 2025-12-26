#!/usr/bin/env python3
"""
Automated Ensemble Trading Bot
Uses multiple strategies with weighted voting for higher quality signals
Now with optional ML integration (Phase 4)
"""
import sys
import time
import signal
import logging
from datetime import datetime
from pathlib import Path
import argparse

sys.path.insert(0, str(Path(__file__).parent))

from src.ensemble_trading_bot import EnsembleTradingBot
from src.utils.logger import setup_logger

# ML Integration (Phase 4)
ML_ENABLED = False
ml_integration = None

try:
    from src.ml_poc.inference.ml_integration import MLTradingIntegration
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False

# Global flag for graceful shutdown
running = True


def signal_handler(signum, frame):
    global running
    print("\n\nShutting down ensemble trading bot...")
    running = False


def run_ensemble_trading(enable_ml=False):
    """Run the ensemble trading bot with optional ML integration"""
    global ML_ENABLED, ml_integration
    
    # Setup logging
    logger = setup_logger()
    
    # Create bot instance
    bot = EnsembleTradingBot()
    
    # Setup ML integration if enabled
    if enable_ml and ML_AVAILABLE:
        try:
            ml_integration = MLTradingIntegration()
            ML_ENABLED = True
            logger.info("ML integration enabled")
        except Exception as e:
            logger.warning(f"Failed to initialize ML integration: {e}")
            ML_ENABLED = False
    
    # Setup signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    print("\n" + "="*60)
    print("🤖 ENSEMBLE TRADING BOT STARTED")
    print("="*60)
    print("Strategy Weights:")
    for name, info in bot.ensemble.strategies.items():
        print(f"  {name}: {info['weight']:.0%} - {info['description']}")
    print(f"\nMinimum strategies required: {bot.ensemble.min_strategies_agree}")
    print(f"Minimum confidence: {bot.ensemble.min_confidence:.0%}")
    
    if ML_ENABLED:
        print("\n🤖 ML Integration: ENABLED")
        print("   - Price prediction")
        print("   - Pattern recognition (8 patterns)")
        print("   - Enhanced sentiment analysis")
        print("   - Anomaly detection")
    else:
        print("\n🤖 ML Integration: DISABLED")
    
    print("\nPress Ctrl+C to stop")
    print("="*60 + "\n")
    
    # Trading loop
    cycle_count = 0
    interval = 300  # 5 minutes
    
    while running:
        try:
            cycle_count += 1
            print(f"\n🔄 Trading Cycle #{cycle_count} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Get ML signals if enabled
            ml_signals = {}
            if ML_ENABLED and ml_integration:
                # Get ML signals for main trading pair
                symbol = bot.config['symbols'][0] if bot.config['symbols'] else 'BTC/USDT'
                ml_signals = ml_integration.get_ml_signals(symbol, timeframe='5m')
                
                # Display ML predictions
                if ml_signals.get('recommendation'):
                    rec = ml_signals['recommendation']
                    print(f"\n🤖 ML Recommendation: {rec['action']} "
                          f"(Strength: {rec['strength']:.0%}, "
                          f"Confidence: {ml_signals.get('ml_confidence', 0):.0%})")
                    
                    if ml_signals.get('patterns'):
                        patterns = [k for k, v in ml_signals['patterns'].items() if v.get('detected')]
                        if patterns:
                            print(f"   Patterns: {', '.join(patterns[:3])}")
            
            # Run trading cycle (could be enhanced to use ML signals)
            results = bot.run_trading_cycle()
            
            # Display results
            if results['new_trades']:
                print(f"\n✅ New Ensemble Trades: {len(results['new_trades'])}")
                for trade in results['new_trades']:
                    print(f"   {trade['symbol']}: ${trade['price']:.2f} "
                          f"(Confidence: {trade['confidence']:.2%}, "
                          f"Strategies: {', '.join(trade['strategies'])})")
            
            if results['closed_trades']:
                print(f"\n📊 Closed Trades: {len(results['closed_trades'])}")
                for trade in results['closed_trades']:
                    pnl_emoji = "🟢" if trade['pnl_amount'] > 0 else "🔴"
                    print(f"   {pnl_emoji} {trade['symbol']}: "
                          f"${trade['pnl_amount']:.2f} ({trade['pnl_percent']:.1f}%) "
                          f"- {trade.get('exit_reason', 'Unknown')}")
            
            # Portfolio summary
            portfolio = results['portfolio']
            print(f"\n💼 Portfolio: ${portfolio['total_value']:,.2f} "
                  f"({portfolio['total_return']:+.2f}%)")
            print(f"   Positions: {portfolio['open_positions']}/{portfolio['max_positions']}")
            
            # Performance summary
            if results['performance']['total_trades'] > 0:
                perf = results['performance']
                print(f"\n📈 Performance: {perf['win_rate']:.1f}% win rate "
                      f"({perf['winning_trades']}/{perf['total_trades']} trades)")
            
            # Sleep until next cycle
            if running:
                print(f"\n💤 Next cycle in {interval} seconds...")
                for _ in range(interval):
                    if not running:
                        break
                    time.sleep(1)
                    
        except Exception as e:
            logger.error(f"Error in trading cycle: {e}", exc_info=True)
            print(f"\n❌ Error: {e}")
            print("Waiting 60 seconds before retry...")
            time.sleep(60)
    
    print("\n✅ Ensemble trading bot stopped successfully")


def main():
    """Main entry point with ML integration option"""
    parser = argparse.ArgumentParser(description='Ensemble Trading Bot with ML Integration')
    parser.add_argument('--enable-ml', action='store_true', 
                       help='Enable ML predictions (requires trained models)')
    parser.add_argument('--no-confirm', action='store_true',
                       help='Skip confirmation prompt')
    
    args = parser.parse_args()
    
    print("\n" + "="*80)
    print("ENSEMBLE TRADING BOT - MULTI-STRATEGY SYSTEM")
    print("="*80)
    print("\nThis bot combines multiple strategies:")
    print("  • QQE (40%) - Quantitative Qualitative Estimation")
    print("  • Momentum (30%) - Volume spikes and breakouts")
    print("  • Supertrend (20%) - Trend following")
    print("  • MACD (10%) - Momentum oscillator")
    
    if args.enable_ml:
        if ML_AVAILABLE:
            print("\n🤖 ML INTEGRATION ENABLED:")
            print("  • LSTM Price Prediction")
            print("  • Pattern Recognition (8 patterns)")
            print("  • Enhanced Sentiment Analysis")
            print("  • Anomaly Detection")
        else:
            print("\n⚠️  ML integration requested but not available!")
            print("    Run: python setup_ml_models.py")
            return
    
    print("\nOnly trades when multiple strategies agree!")
    print("="*80)
    
    # Confirm start
    if not args.no_confirm:
        print("\n⚠️  This will start PAPER TRADING with ensemble signals.")
        response = input("Start ensemble trading? (yes/no): ")
        
        if response.lower() not in ['yes', 'y']:
            print("Trading cancelled.")
            return
    
    run_ensemble_trading(enable_ml=args.enable_ml)


if __name__ == "__main__":
    main()