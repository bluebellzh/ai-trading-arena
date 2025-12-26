# Telegram Bot Setup Guide

This guide walks you through setting up the Telegram bot for trading notifications and commands.

## 🤖 Step 1: Create a Telegram Bot

1. **Start a chat with BotFather**:
   - Open Telegram and search for `@BotFather`
   - Start a conversation with the official BotFather

2. **Create your bot**:
   ```
   /newbot
   ```
   
3. **Choose a name** (e.g., "My Trading Bot")

4. **Choose a username** (must end with 'bot', e.g., "mytradingbot" or "my_trading_bot")

5. **Save your bot token**:
   - BotFather will give you a token like: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`
   - Keep this token secure!

## 🆔 Step 2: Get Your Chat ID

### Option A: Using @userinfobot (Recommended)
1. Start a chat with `@userinfobot`
2. Send any message
3. The bot will reply with your user info including your Chat ID
4. Copy the number after "Id:" (e.g., `123456789`)

### Option B: Using your bot
1. Start a chat with your newly created bot
2. Send `/start` to your bot
3. Visit this URL in your browser (replace YOUR_BOT_TOKEN):
   ```
   https://api.telegram.org/botYOUR_BOT_TOKEN/getUpdates
   ```
4. Look for `"chat":{"id":123456789` in the response
5. Copy the chat ID number

## ⚙️ Step 3: Configure Environment

1. **Copy the example environment file**:
   ```bash
   cp .env.example .env
   ```

2. **Edit the .env file**:
   ```bash
   nano .env
   # or
   code .env
   ```

3. **Add your bot credentials**:
   ```env
   # Telegram Bot Configuration
   TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
   TELEGRAM_CHAT_ID=123456789
   ```

4. **Save the file**

## 🧪 Step 4: Test Your Setup

1. **Install dependencies** (if not already done):
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the test script**:
   ```bash
   python test_telegram_bot.py
   ```

3. **Expected output**:
   ```
   🚀 Starting Telegram Bot Integration Tests
   
   Environment Check:
   TELEGRAM_BOT_TOKEN: ✅ Set
   TELEGRAM_CHAT_ID: ✅ Set
   
   🤖 Testing Telegram notifications...
   ✅ Telegram bot is enabled
   📊 Testing trade notification...
   ✅ Trade notification sent
   📈 Testing signal notification...
   ✅ Signal notification sent
   🚨 Testing error notification...
   ✅ Error notification sent
   ✅ Notification tests passed
   ```

4. **Check your Telegram**:
   - You should receive test notifications in your chat with the bot

## 🚀 Step 5: Start the Bot

1. **Start the Telegram bot**:
   ```bash
   python start_telegram_bot.py
   ```

2. **In Telegram, send `/start` to your bot**:
   - You should get a welcome message with available commands

3. **Try some commands**:
   - `/status` - Check system status
   - `/portfolio` - View portfolio summary
   - `/help` - Show all commands

## 📱 Available Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message and setup |
| `/help` | Show all available commands |
| `/status` | Current system status |
| `/portfolio` | Portfolio summary with P&L |
| `/trades` | Recent trade history |
| `/performance` | Performance metrics |
| `/alerts on/off` | Toggle notifications |
| `/report` | Generate daily report |

## 🔔 Notification Types

Once configured, you'll receive:

### Trade Notifications
```
🟢 TRADE EXECUTED

🪙 Symbol: BTC/USDT
💰 Price: $45,123.45
📊 Quantity: 0.0222
💵 Value: $1,000.00
🕐 Time: 14:30:15

Strategy: QQE
```

### Daily Summaries
```
🌅 Daily Summary

📅 Date: 2024-01-15
💰 Portfolio: $10,234.56
📊 Today's Trades: 3
📈 P&L Today: +$45.67
🎯 Win Rate: 68.5%

📊 Use /portfolio for detailed view
```

### Error Alerts
```
🚨 SYSTEM ALERT

❌ Component: Trading Bot
📝 Error: Connection timeout
🕐 Time: 14:30:15

Please check the system logs.
```

## 🛠️ Troubleshooting

### Bot Token Issues
- **Error**: "Unauthorized"
- **Solution**: Double-check your bot token in the .env file
- **Verify**: Token should be exactly as provided by BotFather

### Chat ID Issues
- **Error**: Notifications not received
- **Solution**: Verify your chat ID is correct
- **Test**: Use @userinfobot to confirm your chat ID

### Permission Issues
- **Error**: "Forbidden: bot was blocked by the user"
- **Solution**: Start a chat with your bot and send `/start`
- **Note**: The bot cannot send messages until you initiate contact

### Network Issues
- **Error**: "Connection timeout"
- **Solution**: Check your internet connection
- **Retry**: Bot will automatically retry failed notifications

## 🔒 Security Best Practices

1. **Keep your bot token secure**:
   - Never commit .env files to version control
   - Don't share your token in screenshots or logs
   - Regenerate token if compromised

2. **Limit bot access**:
   - Only you should know your bot's username
   - Consider making your bot private

3. **Monitor usage**:
   - Check bot logs regularly
   - Watch for unexpected activity

## 🎛️ Advanced Configuration

### Custom Message Format
Edit `src/telegram_bot/notifier.py` to customize notification formats.

### Multiple Chat IDs
To send notifications to multiple chats, modify the notifier to support arrays.

### Rate Limiting
Telegram has rate limits (30 messages/second). The bot automatically handles this.

## 📞 Getting Help

### Common Issues
1. **Bot not responding**: Check if bot is running with `python start_telegram_bot.py`
2. **No notifications**: Verify TELEGRAM_CHAT_ID is set correctly
3. **Command errors**: Check logs in `logs/trading_bot.log`

### Logs Location
- Bot logs: `logs/trading_bot.log`
- Error logs: Check console output when running `start_telegram_bot.py`

### Support
If you encounter issues:
1. Check the troubleshooting section above
2. Review the logs for error messages
3. Test with `python test_telegram_bot.py`

## 🎉 Next Steps

Once your bot is working:
1. **Start your trading bot**: `python auto_trade_qqe.py`
2. **Monitor notifications**: You'll get real-time trade alerts
3. **Use commands**: Check portfolio and performance anytime
4. **Daily summaries**: Receive automated daily reports

Enjoy your automated trading notifications! 🚀