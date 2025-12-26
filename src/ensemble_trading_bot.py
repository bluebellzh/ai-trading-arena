"""
Ensemble Trading Bot
Uses multiple strategies with weighted voting for better signal quality
"""
import logging
from datetime import datetime
from typing import List, Dict, Optional

from src.strategies.strategy_ensemble import StrategyEnsemble
from src.strategies.paper_trader import PaperTrader
from src.strategies.performance_tracker import PerformanceTracker
from src.data_collection.exchange_connector import ExchangeConnector
from src.trading_journal import TradeRecorder
import config


class EnsembleTradingBot:
    """Trading bot that uses ensemble strategy for signals"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.ensemble = StrategyEnsemble()
        self.trader = PaperTrader()
        self.tracker = PerformanceTracker()
        self.connector = ExchangeConnector()
        self.recorder = TradeRecorder()
        
        # Track open positions for ensemble
        self.ensemble_positions = {}  # symbol -> signal details
    
    def scan_for_signals(self) -> List[Dict]:
        """Scan market for ensemble signals"""
        self.logger.info("Scanning for ensemble signals...")
        
        # Get top symbols
        symbols = self.connector.fetch_top_symbols(limit=20)
        signals = []
        
        for symbol in symbols:
            
            # Skip if already have position
            if any(pos['symbol'] == symbol for pos in self.trader.positions):
                continue
            
            # Get ensemble signal
            signal = self.ensemble.calculate_ensemble_signal(symbol, 'binance')
            
            if signal:
                self.logger.info(
                    f"Ensemble signal for {symbol}: "
                    f"Score={signal['score']:.2f}, "
                    f"Strategies={signal['strategies_agreed']}, "
                    f"Active={signal['active_strategies']}"
                )
                signals.append(signal)
        
        # Sort by confidence score
        signals.sort(key=lambda x: x['score'], reverse=True)
        
        self.logger.info(f"Found {len(signals)} ensemble signals")
        return signals
    
    def execute_trades(self, signals: List[Dict]) -> List[Dict]:
        """Execute trades based on ensemble signals"""
        executed_trades = []
        
        for signal in signals:
            if not self.trader.can_open_position():
                self.logger.info("Max positions reached, skipping remaining signals")
                break
            
            # Save ensemble signal
            signal_id = self.ensemble.save_ensemble_signal(signal)
            
            # Open position
            trade_id = self.trader.open_position(
                signal_id,
                signal['price'],
                signal['symbol']
            )
            
            if trade_id:
                # Track ensemble details
                self.ensemble_positions[signal['symbol']] = {
                    'trade_id': trade_id,
                    'signal_id': signal_id,
                    'strategies': signal['active_strategies'],
                    'confidence': signal['confidence'],
                    'entry_time': datetime.now()
                }
                
                # Record in journal
                self.recorder.record_signal(signal, trade_id)
                
                executed_trades.append({
                    'trade_id': trade_id,
                    'symbol': signal['symbol'],
                    'price': signal['price'],
                    'confidence': signal['confidence'],
                    'strategies': signal['active_strategies']
                })
                
                self.logger.info(
                    f"Executed ensemble trade: {signal['symbol']} "
                    f"at ${signal['price']:.2f} "
                    f"(Confidence: {signal['confidence']:.2f})"
                )
        
        return executed_trades
    
    def check_exit_conditions(self) -> List[Dict]:
        """Check positions for exit based on ensemble consensus"""
        closed_trades = []
        
        # First check standard stop loss/take profit
        closed_by_sl_tp = self.trader.check_stop_loss_take_profit()
        closed_trades.extend(closed_by_sl_tp)
        
        # Then check ensemble exit signals
        for position in self.trader.positions[:]:
            symbol = position['symbol']
            
            # Skip if already closed
            if any(t['trade_id'] == position['id'] for t in closed_trades):
                continue
            
            # Get current ensemble signal
            current_signal = self.ensemble.calculate_ensemble_signal(symbol, 'binance')
            
            # Exit conditions:
            # 1. No ensemble signal (strategies no longer agree)
            # 2. Confidence dropped significantly
            if symbol in self.ensemble_positions:
                original_confidence = self.ensemble_positions[symbol]['confidence']
                
                should_exit = False
                exit_reason = None
                
                if not current_signal:
                    should_exit = True
                    exit_reason = "No ensemble consensus"
                elif current_signal['confidence'] < 0.4:
                    should_exit = True
                    exit_reason = "Low confidence"
                elif current_signal['confidence'] < original_confidence * 0.6:
                    should_exit = True
                    exit_reason = "Confidence dropped 40%+"
                
                if should_exit:
                    current_price = self.connector.get_current_price(symbol, 'binance')
                    if current_price:
                        result = self.trader.close_position(position['id'], current_price)
                        if result:
                            result['exit_reason'] = exit_reason
                            closed_trades.append(result)
                            
                            # Update ensemble performance
                            is_win = result['pnl_amount'] > 0
                            for strategy in self.ensemble_positions[symbol]['strategies']:
                                self.ensemble.update_strategy_performance(strategy, is_win)
                            
                            # Clean up tracking
                            del self.ensemble_positions[symbol]
                            
                            self.logger.info(
                                f"Closed {symbol} - {exit_reason}: "
                                f"P&L=${result['pnl_amount']:.2f}"
                            )
        
        return closed_trades
    
    def run_trading_cycle(self):
        """Run one complete ensemble trading cycle"""
        self.logger.info("=" * 60)
        self.logger.info("Starting ensemble trading cycle")
        
        # Update market data
        self.logger.info("Collecting market data...")
        self.connector.collect_market_data()
        
        # Check existing positions
        closed_trades = self.check_exit_conditions()
        
        # Scan for new signals
        signals = self.scan_for_signals()
        
        # Execute new trades
        new_trades = self.execute_trades(signals)
        
        # Update performance tracking
        for trade in closed_trades:
            self.tracker.record_trade(
                trade['symbol'],
                trade['entry_price'],
                trade['exit_price'],
                trade['pnl_percent']
            )
        
        # Log portfolio summary
        portfolio = self.trader.get_portfolio_summary()
        perf_summary = self.tracker.get_performance_summary()
        
        self.logger.info("Portfolio Summary:")
        self.logger.info(f"  Total Value: ${portfolio['total_value']:,.2f}")
        self.logger.info(f"  Total Return: {portfolio['total_return']:.2f}%")
        self.logger.info(f"  Open Positions: {portfolio['open_positions']}/{portfolio['max_positions']}")
        
        # Log ensemble performance
        if perf_summary['total_trades'] > 0:
            self.logger.info("Ensemble Performance:")
            ensemble_report = self.ensemble.get_performance_report()
            for strategy, stats in ensemble_report.items():
                if stats['total_signals'] > 0:
                    self.logger.info(
                        f"  {strategy}: {stats['win_rate']:.1f}% win rate "
                        f"({stats['wins']}/{stats['total_signals']} trades)"
                    )
        
        self.logger.info("Trading cycle completed")
        self.logger.info("=" * 60)
        
        # Adjust strategy weights based on performance
        if perf_summary['total_trades'] > 50:
            self.ensemble.adjust_strategy_weights()
        
        return {
            'closed_trades': closed_trades,
            'new_trades': new_trades,
            'portfolio': portfolio,
            'performance': perf_summary
        }