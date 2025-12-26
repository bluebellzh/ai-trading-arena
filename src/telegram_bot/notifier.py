import os
import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from telegram import Bot
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class TelegramNotifier:
    """Standalone Telegram notifier for integration with trading systems"""
    
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID')
        
        if self.token:
            self.bot = Bot(token=self.token)
            self.enabled = True
            logger.info("Telegram notifier initialized")
        else:
            self.bot = None
            self.enabled = False
            logger.warning("Telegram notifier disabled (no token)")
            
    def is_enabled(self) -> bool:
        """Check if notifications are enabled"""
        return self.enabled and self.chat_id is not None
        
    async def send_trade_notification(self, trade_data: Dict[str, Any]):
        """Send trade notification"""
        if not self.is_enabled():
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
            
            logger.info(f"Trade notification sent: {trade_data['action']} {trade_data['symbol']}")
            
        except Exception as e:
            logger.error(f"Error sending trade notification: {e}")
            
    async def send_signal_notification(self, signal_data: Dict[str, Any]):
        """Send trading signal notification"""
        if not self.is_enabled():
            return
            
        try:
            signal_emoji = "🟢" if signal_data['action'] == 'buy' else "🔴"
            
            message = (
                f"{signal_emoji} *TRADING SIGNAL*\n\n"
                f"🪙 Symbol: {signal_data['symbol']}\n"
                f"📊 Action: {signal_data['action'].upper()}\n"
                f"💰 Price: ${signal_data['price']:.2f}\n"
                f"🎯 Confidence: {signal_data.get('confidence', 0):.1f}%\n"
                f"🕐 Time: {datetime.now().strftime('%H:%M:%S')}\n\n"
                f"Strategy: {signal_data.get('strategy', 'Unknown')}"
            )
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='Markdown'
            )
            
            logger.info(f"Signal notification sent: {signal_data['action']} {signal_data['symbol']}")
            
        except Exception as e:
            logger.error(f"Error sending signal notification: {e}")
            
    async def send_daily_summary(self, summary_data: Dict[str, Any]):
        """Send daily performance summary"""
        if not self.is_enabled():
            return
            
        try:
            today = datetime.now().strftime('%Y-%m-%d')
            
            summary = (
                "🌅 *Daily Summary*\n\n"
                f"📅 Date: {today}\n"
                f"💰 Portfolio: ${summary_data.get('total_value', 0):,.2f}\n"
                f"📊 Today's Trades: {summary_data.get('trades_count', 0)}\n"
                f"📈 P&L Today: ${summary_data.get('daily_pnl', 0):+.2f}\n"
                f"🎯 Win Rate: {summary_data.get('win_rate', 0):.1f}%\n"
                f"📉 Open Positions: {summary_data.get('open_positions', 0)}\n\n"
                "Have a great trading day! 🚀"
            )
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=summary,
                parse_mode='Markdown'
            )
            
            logger.info("Daily summary sent")
            
        except Exception as e:
            logger.error(f"Error sending daily summary: {e}")
            
    async def send_error_alert(self, error_msg: str, component: str = "System"):
        """Send error alert"""
        if not self.is_enabled():
            return
            
        try:
            alert = (
                "🚨 *SYSTEM ALERT*\n\n"
                f"❌ Component: {component}\n"
                f"📝 Error: {error_msg}\n"
                f"🕐 Time: {datetime.now().strftime('%H:%M:%S')}\n\n"
                "Please check the system logs."
            )
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=alert,
                parse_mode='Markdown'
            )
            
            logger.info(f"Error alert sent: {component} - {error_msg}")
            
        except Exception as e:
            logger.error(f"Error sending error alert: {e}")
            
    async def send_system_status(self, status_data: Dict[str, Any]):
        """Send system status update"""
        if not self.is_enabled():
            return
            
        try:
            status_emoji = "🟢" if status_data.get('healthy', True) else "🔴"
            
            data_status = '✅ Active' if status_data.get('data_active') else '❌ Inactive'
            trading_status = '✅ Active' if status_data.get('trading_active') else '❌ Inactive'
            
            message = (
                f"{status_emoji} *System Status*\n\n"
                f"📊 Data Collection: {data_status}\n"
                f"💰 Trading: {trading_status}\n"
                f"🕐 Uptime: {status_data.get('uptime', 'Unknown')}\n"
                f"📈 Open Positions: {status_data.get('open_positions', 0)}\n"
                f"📅 Last Trade: {status_data.get('last_trade', 'None')}\n"
            )
            
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='Markdown'
            )
            
            logger.info("System status sent")
            
        except Exception as e:
            logger.error(f"Error sending system status: {e}")
            
    def send_notification_sync(self, notification_type: str, data: Dict[str, Any]):
        """Send notification synchronously (for integration with sync code)"""
        if not self.is_enabled():
            return
            
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            if notification_type == 'trade':
                loop.run_until_complete(self.send_trade_notification(data))
            elif notification_type == 'signal':
                loop.run_until_complete(self.send_signal_notification(data))
            elif notification_type == 'error':
                loop.run_until_complete(self.send_error_alert(data['message'], data.get('component', 'System')))
            elif notification_type == 'status':
                loop.run_until_complete(self.send_system_status(data))
            elif notification_type == 'daily_summary':
                loop.run_until_complete(self.send_daily_summary(data))
                
            loop.close()
            
        except Exception as e:
            logger.error(f"Error in sync notification: {e}")

# Global notifier instance
_notifier = None

def get_notifier() -> TelegramNotifier:
    """Get global notifier instance"""
    global _notifier
    if _notifier is None:
        _notifier = TelegramNotifier()
    return _notifier

def notify_trade(symbol: str, action: str, price: float, quantity: float, value: float, strategy: str = "QQE"):
    """Send trade notification (sync wrapper)"""
    notifier = get_notifier()
    trade_data = {
        'symbol': symbol,
        'action': action,
        'price': price,
        'quantity': quantity,
        'value': value,
        'strategy': strategy
    }
    notifier.send_notification_sync('trade', trade_data)
    
def notify_signal(symbol: str, action: str, price: float, confidence: float = 0, strategy: str = "QQE"):
    """Send signal notification (sync wrapper)"""
    notifier = get_notifier()
    signal_data = {
        'symbol': symbol,
        'action': action,
        'price': price,
        'confidence': confidence,
        'strategy': strategy
    }
    notifier.send_notification_sync('signal', signal_data)
    
def notify_error(message: str, component: str = "System"):
    """Send error notification (sync wrapper)"""
    notifier = get_notifier()
    error_data = {
        'message': message,
        'component': component
    }
    notifier.send_notification_sync('error', error_data)