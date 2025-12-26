import time
import logging
from datetime import datetime
import schedule

from src.data_collection.collector import DataCollector
from src.strategies.momentum_strategy import MomentumStrategy
from src.strategies.qe_momentum_strategy import QQEMomentumStrategy
from src.strategies.paper_trader import PaperTrader
from src.strategies.performance_tracker import PerformanceTracker
import config


class TradingBot:
    def __init__(self, use_qqe=True):
        self.logger = self._setup_logger()
        self.collector = DataCollector()
        # Use QQE strategy by default, fallback to original momentum
        if use_qqe:
            self.strategy = QQEMomentumStrategy()
            self.logger.info("Using QQE Momentum Strategy")
        else:
            self.strategy = MomentumStrategy()
            self.logger.info("Using Original Momentum Strategy")
        self.trader = PaperTrader()
        self.tracker = PerformanceTracker()
        self.open_positions = {}  # Track QQE values for exit signals
        
    def _setup_logger(self):
        logger = logging.getLogger('TradingBot')
        logger.setLevel(logging.INFO)
        
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        
        # File handler
        fh = logging.FileHandler('logs/trading_bot.log')
        fh.setLevel(logging.DEBUG)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        ch.setFormatter(formatter)
        fh.setFormatter(formatter)
        
        logger.addHandler(ch)
        logger.addHandler(fh)
        
        return logger
    
    def run_trading_cycle(self):
        """Run a complete trading cycle"""
        self.logger.info("="*50)
        self.logger.info("Starting trading cycle")
        
        try:
            # Step 1: Collect latest market data
            self.logger.info("Collecting market data...")
            self.collector.run_once()
            
            # Step 2: Check existing positions for stop loss/take profit
            self.logger.info("Checking existing positions...")
            
            # First check QQE exit signals if using QQE strategy
            if isinstance(self.strategy, QQEMomentumStrategy):
                for position in self.trader.positions[:]:  # Copy list to allow modification
                    symbol = position['symbol']
                    if symbol in self.open_positions:
                        entry_qqe = self.open_positions[symbol].get('qqe_value', 50)
                        if self.strategy.check_exit_signal(symbol, 'binance', entry_qqe):
                            # Get current price and close position
                            current_price = self.trader.db.get_latest_price(symbol, 'binance')
                            if current_price:
                                self.logger.info(f"QQE exit signal for {symbol}")
                                result = self.trader.close_position(position['id'], current_price)
                                if result:
                                    self.open_positions.pop(symbol, None)
            
            # Then check regular stop loss/take profit
            closed_trades = self.trader.check_stop_loss_take_profit()
            
            if closed_trades:
                self.logger.info(f"Closed {len(closed_trades)} positions")
                for trade in closed_trades:
                    self.logger.info(
                        f"  - {trade['symbol']}: {trade['pnl_percent']:.2f}% "
                        f"(${trade['pnl_amount']:.2f})"
                    )
                    # Remove from tracking
                    self.open_positions.pop(trade['symbol'], None)
            
            # Step 3: Scan for new signals
            self.logger.info("Scanning for momentum signals...")
            signals = self.strategy.scan_for_signals()
            
            if signals:
                self.logger.info(f"Found {len(signals)} potential signals")
                
                # Step 4: Open new positions if we have capacity
                for signal in signals:
                    if not self.trader.can_open_position():
                        self.logger.info("Max positions reached, skipping remaining signals")
                        break
                    
                    # Generate detailed trading signal
                    trading_signal = self.strategy.generate_trading_signal(signal)
                    
                    # Save signal to database
                    signal_id = self.strategy.save_signal(trading_signal)
                    
                    # Open paper trade position
                    trade_id = self.trader.open_position(
                        signal_id,
                        trading_signal['entry_price'],
                        trading_signal['symbol']
                    )
                    
                    if trade_id:
                        self.logger.info(
                            f"Opened position: {trading_signal['symbol']} "
                            f"Score: {trading_signal['momentum_score']:.2f}"
                        )
                        
                        # Track QQE value for exit signals
                        if isinstance(self.strategy, QQEMomentumStrategy):
                            self.open_positions[trading_signal['symbol']] = {
                                'qqe_value': signal.get('qqe_value', 50),
                                'entry_time': datetime.now()
                            }
            else:
                self.logger.info("No signals found")
            
            # Step 5: Update performance metrics
            self.update_performance_metrics()
            
            # Step 6: Log portfolio summary
            self.log_portfolio_summary()
            
        except Exception as e:
            self.logger.error(f"Error in trading cycle: {e}", exc_info=True)
        
        self.logger.info("Trading cycle completed")
        self.logger.info("="*50)
    
    def update_performance_metrics(self):
        """Update daily performance metrics"""
        try:
            metrics = self.tracker.calculate_daily_metrics()
            self.tracker.save_daily_metrics(metrics)
            
            if metrics['total_trades'] > 0:
                self.logger.info(
                    f"Today's performance: {metrics['total_trades']} trades, "
                    f"Win rate: {metrics['win_rate']:.1f}%, "
                    f"P&L: ${metrics['total_pnl']:.2f}"
                )
        except Exception as e:
            self.logger.error(f"Error updating performance metrics: {e}")
    
    def log_portfolio_summary(self):
        """Log current portfolio status"""
        try:
            summary = self.trader.get_portfolio_summary()
            
            self.logger.info("Portfolio Summary:")
            self.logger.info(f"  Total Value: ${summary['total_value']:.2f}")
            self.logger.info(f"  Total Return: {summary['total_return']:.2f}%")
            self.logger.info(f"  Cash Balance: ${summary['cash_balance']:.2f}")
            self.logger.info(f"  Open Positions: {summary['open_positions']}/{summary['max_positions']}")
            
            if summary['positions']:
                self.logger.info("  Active Positions:")
                for pos in summary['positions']:
                    self.logger.info(
                        f"    - {pos['symbol']}: ${pos['current_price']:.2f} "
                        f"({pos['unrealized_pnl_percent']:.2f}%)"
                    )
        except Exception as e:
            self.logger.error(f"Error logging portfolio summary: {e}")
    
    def run_continuous(self, interval_minutes: int = 5):
        """Run bot continuously"""
        self.logger.info(f"Starting continuous trading bot (interval: {interval_minutes} minutes)")
        
        # Run once immediately
        self.run_trading_cycle()
        
        # Schedule periodic runs
        schedule.every(interval_minutes).minutes.do(self.run_trading_cycle)
        
        # Also schedule daily performance summary
        schedule.every().day.at("00:00").do(self.generate_daily_report)
        
        while True:
            schedule.run_pending()
            time.sleep(1)
    
    def generate_daily_report(self):
        """Generate daily performance report"""
        try:
            self.logger.info("Generating daily performance report...")
            
            # Get performance summary
            summary = self.tracker.get_performance_summary(days=1)
            
            # Get trade history
            trades = self.tracker.get_trade_history(limit=20)
            
            # Log report
            self.logger.info("="*50)
            self.logger.info("DAILY PERFORMANCE REPORT")
            self.logger.info("="*50)
            
            if summary['daily_metrics']:
                metrics = summary['daily_metrics'][0]
                self.logger.info(f"Date: {metrics['date']}")
                self.logger.info(f"Total Trades: {metrics['total_trades']}")
                self.logger.info(f"Win Rate: {metrics['win_rate']:.1f}%")
                self.logger.info(f"Total P&L: ${metrics['total_pnl']:.2f}")
                self.logger.info(f"Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
                self.logger.info(f"Max Drawdown: ${metrics['max_drawdown']:.2f}")
            
            self.logger.info("="*50)
            
        except Exception as e:
            self.logger.error(f"Error generating daily report: {e}")
    
    def run_once(self):
        """Run a single trading cycle"""
        self.run_trading_cycle()