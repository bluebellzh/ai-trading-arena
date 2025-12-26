import os
import logging
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional
from telegram import Update, Bot
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    MessageHandler,
    filters,
    ContextTypes
)
from dotenv import load_dotenv

from ..database.schema import DatabaseManager
from ..strategies.paper_trader import PaperTrader
from ..trading_journal import TradingJournal

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TradingTelegramBot:
    """Telegram bot for trading notifications and commands"""
    
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID')
        
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN not found in environment variables")
        
        self.bot = Bot(token=self.token)
        self.application = ApplicationBuilder().token(self.token).build()
        
        # Initialize components
        self.db = DatabaseManager()
        self.paper_trader = PaperTrader(self.db)
        self.journal = TradingJournal()
        
        # Register handlers
        self._register_handlers()
        
    def _register_handlers(self):
        """Register command handlers"""
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("status", self.status))
        self.application.add_handler(CommandHandler("portfolio", self.portfolio))
        self.application.add_handler(CommandHandler("trades", self.trades))
        self.application.add_handler(CommandHandler("performance", self.performance))
        self.application.add_handler(CommandHandler("alerts", self.alerts))
        self.application.add_handler(CommandHandler("report", self.report))
        
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Start command handler"""
        welcome_msg = (
            "🤖 *Trading Bot Assistant*\n\n"
            "Welcome to your crypto trading bot!\n\n"
            "Available commands:\n"
            "/status - Current system status\n"
            "/portfolio - Portfolio summary\n"
            "/trades - Recent trade history\n"
            "/performance - Performance metrics\n"
            "/alerts - Toggle notifications\n"
            "/report - Generate performance report\n"
            "/help - Show help\n\n"
            "💡 Tip: Use /alerts to enable trade notifications!"
        )
        await update.message.reply_text(welcome_msg, parse_mode='Markdown')
        
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Help command handler"""
        help_text = (
            "🤖 *Trading Bot Commands:*\n\n"
            "/status - Current system status\n"
            "/portfolio - Portfolio summary\n"
            "/trades - Recent trade history\n"
            "/performance - Performance metrics\n"
            "/alerts on/off - Toggle notifications\n"
            "/report - Generate performance report\n"
            "/help - Show this help\n\n"
            "📊 *Quick Stats Format:*\n"
            "Portfolio: $X,XXX (+X.X%)\n"
            "Open Positions: X/5\n"
            "Today's P&L: +$XX.XX\n"
            "Win Rate: XX%"
        )
        await update.message.reply_text(help_text, parse_mode='Markdown')
        
    async def status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """System status command"""
        try:
            # Get recent data to check system health
            recent_data = self.db.get_recent_data(hours=1)
            open_positions = self.paper_trader.get_open_positions()
            
            status_msg = (
                "🟢 *System Status: ONLINE*\n\n"
                f"📊 Data Collection: {'✅ Active' if recent_data else '❌ Inactive'}\n"
                f"💰 Paper Trading: ✅ Active\n"
                f"📈 Open Positions: {len(open_positions)}/5\n"
                f"🕐 Last Update: {datetime.now().strftime('%H:%M:%S')}\n\n"
                "Use /portfolio for detailed info"
            )
            
            await update.message.reply_text(status_msg, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in status command: {e}")
            await update.message.reply_text(
                "❌ Error checking system status. Please try again."
            )
            
    async def portfolio(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Portfolio summary command"""
        try:
            portfolio_data = self.paper_trader.get_portfolio_summary()
            
            total_value = portfolio_data.get('total_value', 0)
            cash = portfolio_data.get('cash', 0)
            positions_value = portfolio_data.get('positions_value', 0)
            unrealized_pnl = portfolio_data.get('unrealized_pnl', 0)
            
            # Calculate percentage change from initial
            initial_balance = 10000  # From config
            pct_change = ((total_value - initial_balance) / initial_balance) * 100
            
            portfolio_msg = (
                "💰 *Portfolio Summary*\n\n"
                f"💵 Total Value: ${total_value:,.2f}\n"
                f"💸 Cash: ${cash:,.2f}\n"
                f"📈 Positions: ${positions_value:,.2f}\n"
                f"📊 Unrealized P&L: ${unrealized_pnl:+.2f}\n"
                f"📈 Total Return: {pct_change:+.2f}%\n\n"
            )
            
            # Add open positions
            open_positions = self.paper_trader.get_open_positions()
            if open_positions:
                portfolio_msg += "📋 *Open Positions:*\n"
                for pos in open_positions[:5]:  # Show first 5
                    pnl = pos.get('unrealized_pnl', 0)
                    portfolio_msg += f"• {pos['symbol']}: ${pos['current_value']:.2f} ({pnl:+.2f})\n"
            else:
                portfolio_msg += "📋 No open positions\n"
                
            await update.message.reply_text(portfolio_msg, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in portfolio command: {e}")
            await update.message.reply_text(
                "❌ Error retrieving portfolio data. Please try again."
            )
            
    async def trades(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Recent trades command"""
        try:
            recent_trades = self.db.get_recent_trades(limit=10)
            
            if not recent_trades:
                await update.message.reply_text("📊 No recent trades found.")
                return
                
            trades_msg = "📈 *Recent Trades:*\n\n"
            
            for trade in recent_trades[:5]:  # Show last 5 trades
                action = "🟢 BUY" if trade['action'] == 'buy' else "🔴 SELL"
                timestamp = trade['timestamp'][:16]  # YYYY-MM-DD HH:MM
                
                trades_msg += (
                    f"{action} {trade['symbol']}\n"
                    f"💰 ${trade['price']:.2f} × {trade['quantity']:.4f}\n"
                    f"🕐 {timestamp}\n\n"
                )
                
            await update.message.reply_text(trades_msg, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in trades command: {e}")
            await update.message.reply_text(
                "❌ Error retrieving trades. Please try again."
            )
            
    async def performance(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Performance metrics command"""
        try:
            metrics = self.db.get_performance_metrics()
            
            if not metrics:
                await update.message.reply_text("📊 No performance data available yet.")
                return
                
            perf_msg = (
                "📊 *Performance Metrics*\n\n"
                f"🎯 Win Rate: {metrics.get('win_rate', 0):.1f}%\n"
                f"💰 Total P&L: ${metrics.get('total_pnl', 0):+.2f}\n"
                f"📈 Profit Factor: {metrics.get('profit_factor', 0):.2f}\n"
                f"🔄 Total Trades: {metrics.get('total_trades', 0)}\n"
                f"⚖️ Avg Trade: ${metrics.get('avg_trade_pnl', 0):+.2f}\n"
                f"📉 Max Drawdown: {metrics.get('max_drawdown', 0):.2f}%\n"
            )
            
            await update.message.reply_text(perf_msg, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in performance command: {e}")
            await update.message.reply_text(
                "❌ Error retrieving performance data. Please try again."
            )
            
    async def alerts(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Toggle alerts command"""
        args = context.args
        
        if not args:
            await update.message.reply_text(
                "🔔 *Alert Settings*\n\n"
                "Usage: /alerts [on|off]\n\n"
                "Current: Notifications enabled\n"
                "Use /alerts off to disable"
            )
            return
            
        setting = args[0].lower()
        if setting == 'on':
            msg = "🔔 Notifications enabled! You'll receive trade alerts."
        elif setting == 'off':
            msg = "🔕 Notifications disabled."
        else:
            msg = "❌ Invalid option. Use: /alerts on or /alerts off"
            
        await update.message.reply_text(msg)
        
    async def report(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Generate performance report command"""
        try:
            # Get today's performance summary
            today = datetime.now().strftime('%Y-%m-%d')
            trades_today = self.db.get_trades_by_date(today)
            portfolio = self.paper_trader.get_portfolio_summary()
            
            report_msg = (
                f"📋 *Daily Report - {today}*\n\n"
                f"💰 Portfolio Value: ${portfolio.get('total_value', 0):,.2f}\n"
                f"📊 Today's Trades: {len(trades_today)}\n"
                f"💸 Cash Available: ${portfolio.get('cash', 0):,.2f}\n"
                f"📈 Open Positions: {len(self.paper_trader.get_open_positions())}\n\n"
                "📈 Use /performance for detailed metrics"
            )
            
            await update.message.reply_text(report_msg, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in report command: {e}")
            await update.message.reply_text(
                "❌ Error generating report. Please try again."
            )
            
    async def send_trade_notification(self, trade_data: Dict[str, Any]):
        """Send trade notification to chat"""
        if not self.chat_id:
            logger.warning("No chat_id configured, skipping notification")
            return
            
        try:
            action_emoji = "🟢" if trade_data['action'] == 'buy' else "🔴"
            action_text = "BOUGHT" if trade_data['action'] == 'buy' else "SOLD"
            
            message = (
                f"{action_emoji} *TRADE EXECUTED*\n\n"
                f"🪙 Symbol: {trade_data['symbol']}\n"
                f"💰 Price: ${trade_data['price']:.2f}\n"
                f"📊 Quantity: {trade_data['quantity']:.4f}\n"
                f"💵 Value: ${trade_data['value']:.2f}\n"
                f"🕐 Time: {datetime.now().strftime('%H:%M:%S')}\n\n"
                f"Strategy: {trade_data.get('strategy', 'QQE')}"
            )
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Error sending trade notification: {e}")
            
    async def send_daily_summary(self):
        """Send daily performance summary"""
        if not self.chat_id:
            return
            
        try:
            portfolio = self.paper_trader.get_portfolio_summary()
            today = datetime.now().strftime('%Y-%m-%d')
            trades_today = self.db.get_trades_by_date(today)
            
            summary = (
                "🌅 *Daily Summary*\n\n"
                f"📅 Date: {today}\n"
                f"💰 Portfolio: ${portfolio.get('total_value', 0):,.2f}\n"
                f"📊 Today's Trades: {len(trades_today)}\n"
                f"📈 P&L Today: ${portfolio.get('daily_pnl', 0):+.2f}\n"
                f"🎯 Win Rate: {portfolio.get('win_rate', 0):.1f}%\n\n"
                "📊 Use /portfolio for detailed view"
            )
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=summary,
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Error sending daily summary: {e}")
            
    async def send_error_alert(self, error_msg: str):
        """Send error alert to chat"""
        if not self.chat_id:
            return
            
        try:
            alert = (
                "🚨 *SYSTEM ALERT*\n\n"
                f"❌ Error: {error_msg}\n"
                f"🕐 Time: {datetime.now().strftime('%H:%M:%S')}\n\n"
                "Please check the system logs."
            )
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=alert,
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Error sending error alert: {e}")
            
    async def run(self):
        """Start the bot"""
        logger.info("Starting Telegram bot...")
        await self.application.run_polling()
        
    def run_sync(self):
        """Run bot in sync mode"""
        asyncio.run(self.run())

if __name__ == "__main__":
    bot = TradingTelegramBot()
    bot.run_sync()