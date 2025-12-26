#!/usr/bin/env python3
"""
Telegram Bot Launcher

Starts the Telegram bot for trading notifications and commands.

Usage:
    python start_telegram_bot.py
    
Environment Variables Required:
    - TELEGRAM_BOT_TOKEN: Bot token from @BotFather
    - TELEGRAM_CHAT_ID: Your chat ID (optional, for notifications)
"""

import os
import sys
import logging
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.telegram_bot.bot import TradingTelegramBot

def main():
    """
    Start the Telegram bot
    """
    print("🤖 Starting Trading Bot Telegram Interface...")
    
    # Check environment variables
    if not os.getenv('TELEGRAM_BOT_TOKEN'):
        print("❌ Error: TELEGRAM_BOT_TOKEN not found in environment")
        print("Please set up your .env file with your bot token.")
        print("See .env.example for reference.")
        return 1
        
    try:
        bot = TradingTelegramBot()
        print("✅ Telegram bot initialized successfully")
        print("📱 Bot is now running. Send /start to begin!")
        print("🔄 Press Ctrl+C to stop the bot")
        
        # Run the bot
        bot.run_sync()
        
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
        return 0
    except Exception as e:
        print(f"❌ Error starting bot: {e}")
        logging.exception("Bot startup error")
        return 1

if __name__ == "__main__":
    sys.exit(main())