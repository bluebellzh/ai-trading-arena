#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import time
import schedule
import logging
from datetime import datetime, timedelta

from src.trading_bot import TradingBot
from src.trading_journal import TradeRecorder, TradingJournal
from src.strategies.performance_tracker import PerformanceTracker


class AutomatedQQETrader:
    def __init__(self):
        self.bot = TradingBot(use_qqe=True)
        self.recorder = TradeRecorder()
        self.tracker = PerformanceTracker()
        self.logger = self._setup_logger()
        self.start_time = datetime.now()
        
    def _setup_logger(self):
        logger = logging.getLogger('AutoQQE')
        logger.setLevel(logging.INFO)
        
        # File handler for detailed logs
        fh = logging.FileHandler('logs/auto_qqe_trading.log')
        fh.setLevel(logging.DEBUG)
        
        # Console handler for important updates
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)
        
        logger.addHandler(fh)
        logger.addHandler(ch)
        
        return logger
    
    def run_trading_cycle(self):
        """Enhanced trading cycle with trade recording"""
        self.logger.info("="*60)
        self.logger.info("Starting automated QQE trading cycle")
        
        try:
            # Run the trading bot cycle
            self.bot.run_trading_cycle()
            
            # Record any new trades
            # This would be integrated with the bot's trade execution
            # For now, we'll check for recent trades
            
            # Get portfolio summary
            summary = self.bot.trader.get_portfolio_summary()
            
            # Log current status
            self.logger.info(f"Portfolio Value: ${summary['total_value']:.2f}")
            self.logger.info(f"Open Positions: {summary['open_positions']}/{summary['max_positions']}")
            self.logger.info(f"Total Return: {summary['total_return']:.2f}%")
            
            if summary['positions']:
                self.logger.info("Active Positions:")
                for pos in summary['positions']:
                    self.logger.info(f"  - {pos['symbol']}: ${pos['current_price']:.2f} ({pos['unrealized_pnl_percent']:.1f}%)")
            
        except Exception as e:
            self.logger.error(f"Error in trading cycle: {e}", exc_info=True)
    
    def generate_daily_report(self):
        """Generate and log daily performance report"""
        self.logger.info("\n" + "="*60)
        self.logger.info("DAILY PERFORMANCE REPORT")
        self.logger.info("="*60)
        
        # Get today's metrics
        metrics = self.tracker.calculate_daily_metrics()
        
        self.logger.info(f"Date: {datetime.now().strftime('%Y-%m-%d')}")
        self.logger.info(f"Total Trades Today: {metrics['total_trades']}")
        self.logger.info(f"Win Rate: {metrics['win_rate']:.1f}%")
        self.logger.info(f"Daily P&L: ${metrics['total_pnl']:.2f}")
        
        # Get portfolio summary
        summary = self.bot.trader.get_portfolio_summary()
        
        # Record daily snapshot
        self.recorder.daily_update({
            'total_value': summary['total_value'],
            'cash_balance': summary['cash_balance'],
            'positions_value': summary['positions_value'],
            'total_return': summary['total_return'],
            'open_positions': summary['open_positions'],
            'day_trades': metrics['total_trades'],
            'day_pnl': metrics['total_pnl']
        })
        
        # Generate journal report
        journal = TradingJournal()
        report = journal.generate_report()
        self.logger.info(report)
        
        # Save metrics
        self.tracker.save_daily_metrics(metrics)
    
    def check_system_health(self):
        """Monitor system health and alert on issues"""
        try:
            # Check if we're getting data
            with self.bot.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT COUNT(*) FROM market_data 
                    WHERE timestamp > ?
                """, (int((datetime.now() - timedelta(minutes=10)).timestamp()),))
                
                recent_data = cursor.fetchone()[0]
                
                if recent_data < 10:
                    self.logger.warning("⚠️ Low data flow detected!")
            
            # Check for stuck positions
            summary = self.bot.trader.get_portfolio_summary()
            for pos in summary['positions']:
                if pos['unrealized_pnl_percent'] < -5:
                    self.logger.warning(f"⚠️ Large loss on {pos['symbol']}: {pos['unrealized_pnl_percent']:.1f}%")
            
            # Log uptime
            uptime = datetime.now() - self.start_time
            self.logger.info(f"System uptime: {uptime}")
            
        except Exception as e:
            self.logger.error(f"Health check error: {e}")
    
    def run(self):
        """Main execution loop"""
        self.logger.info("🚀 Starting QQE Automated Trading System")
        self.logger.info(f"Strategy: QQE Momentum")
        self.logger.info(f"Initial Balance: $10,000")
        self.logger.info(f"Start Time: {self.start_time}")
        
        # Schedule tasks
        # Trading cycles every 5 minutes
        schedule.every(5).minutes.do(self.run_trading_cycle)
        
        # Daily report at midnight
        schedule.every().day.at("00:00").do(self.generate_daily_report)
        
        # Health check every hour
        schedule.every().hour.do(self.check_system_health)
        
        # Run initial cycle
        self.run_trading_cycle()
        
        # Main loop
        self.logger.info("Entering main trading loop...")
        try:
            while True:
                schedule.run_pending()
                time.sleep(30)  # Check every 30 seconds
                
        except KeyboardInterrupt:
            self.logger.info("\n🛑 Shutting down automated trading...")
            self.generate_daily_report()
            self.logger.info("Final report generated. Goodbye!")


def main():
    print("""
    ╔══════════════════════════════════════════════════╗
    ║        QQE MOMENTUM AUTOMATED TRADING BOT        ║
    ║                                                  ║
    ║  Strategy: QQE(14,5) with Dynamic Exits          ║
    ║  Risk: 1.2% Stop Loss, 2.5% Take Profit         ║
    ║  Position Size: 10% of Portfolio                ║
    ║  Max Positions: 5                               ║
    ║                                                  ║
    ║  Press Ctrl+C to stop                           ║
    ╚══════════════════════════════════════════════════╝
    """)
    
    trader = AutomatedQQETrader()
    trader.run()


if __name__ == '__main__':
    main()