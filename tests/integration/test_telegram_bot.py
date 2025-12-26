#!/usr/bin/env python3
"""
Telegram Bot Integration Test

Tests the Telegram bot functionality without requiring actual trading.

Usage:
    python test_telegram_bot.py
    
Requires:
    - TELEGRAM_BOT_TOKEN in environment
    - TELEGRAM_CHAT_ID in environment (optional, for notifications)
"""

import os
import sys
import time
from pathlib import Path

# Add project root to path (go up 2 levels from tests/integration/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.telegram_bot.notifier import (
    get_notifier, 
    notify_trade, 
    notify_signal, 
    notify_error
)

def test_notifications():
    """Test all notification types"""
    print("🤖 Testing Telegram notifications...")
    
    notifier = get_notifier()
    
    if not notifier.is_enabled():
        print("⚠️  Telegram bot is not enabled (missing token or chat_id)")
        print("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in your .env file")
        return False
        
    print("✅ Telegram bot is enabled")
    
    # Test trade notification
    print("📊 Testing trade notification...")
    try:
        notify_trade(
            symbol='BTC/USDT',
            action='buy',
            price=45000.0,
            quantity=0.0222,
            value=1000.0,
            strategy='QQE Test'
        )
        print("✅ Trade notification sent")
        time.sleep(2)  # Rate limiting
    except Exception as e:
        print(f"❌ Trade notification failed: {e}")
        return False
    
    # Test signal notification
    print("📈 Testing signal notification...")
    try:
        notify_signal(
            symbol='ETH/USDT',
            action='sell',
            price=3000.0,
            confidence=85.5,
            strategy='QQE Test'
        )
        print("✅ Signal notification sent")
        time.sleep(2)
    except Exception as e:
        print(f"❌ Signal notification failed: {e}")
        return False
    
    # Test error notification
    print("🚨 Testing error notification...")
    try:
        notify_error(
            message="This is a test error notification",
            component="Test Suite"
        )
        print("✅ Error notification sent")
        time.sleep(2)
    except Exception as e:
        print(f"❌ Error notification failed: {e}")
        return False
        
    return True

def test_bot_commands():
    """Test bot command functionality"""
    print("🤖 Testing bot commands...")
    
    try:
        from src.telegram_bot.bot import TradingTelegramBot
        
        bot = TradingTelegramBot()
        print("✅ Bot initialized successfully")
        print("📱 Bot is ready to receive commands")
        print("📝 Send /start to your bot to test commands")
        
        return True
        
    except Exception as e:
        print(f"❌ Bot initialization failed: {e}")
        return False

def main():
    """
    Run all tests
    """
    print("🚀 Starting Telegram Bot Integration Tests\n")
    
    # Check environment setup
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')
    
    print("Environment Check:")
    token_status = '\u2705 Set' if token else '\u274c Not set'
    chat_status = '\u2705 Set' if chat_id else '\u26a0\ufe0f  Not set (notifications disabled)'
    print(f"TELEGRAM_BOT_TOKEN: {token_status}")
    print(f"TELEGRAM_CHAT_ID: {chat_status}")
    print()
    
    if not token:
        print("❌ Cannot run tests without TELEGRAM_BOT_TOKEN")
        print("Please set up your .env file with your bot token.")
        print("See .env.example for reference.")
        return 1
        
    # Test notifications
    if test_notifications():
        print("✅ Notification tests passed\n")
    else:
        print("❌ Notification tests failed\n")
        return 1
        
    # Test bot commands
    if test_bot_commands():
        print("✅ Bot command tests passed\n")
    else:
        print("❌ Bot command tests failed\n")
        return 1
        
    print("🎉 All tests passed!")
    print("\n📢 Next steps:")
    print("1. Start the bot: python start_telegram_bot.py")
    print("2. Send /start to your bot in Telegram")
    print("3. Try commands like /status, /portfolio, /help")
    print("4. Run your trading bot to see live notifications")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())