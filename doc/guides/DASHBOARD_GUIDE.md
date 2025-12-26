# Trading Bot Web Dashboard

## Overview
Real-time web dashboard for monitoring your QQE momentum trading bot.

## Features
- **Live Portfolio Tracking**: Monitor total value, cash balance, and positions
- **Real-time Updates**: WebSocket connection for instant data updates
- **Performance Metrics**: Track win rate, total return, and trading statistics
- **Position Management**: View all open positions with P&L
- **Trade History**: Review recent closed trades
- **Signal Monitoring**: See recent trading signals
- **Interactive Charts**: Portfolio value visualization over time

## Starting the Dashboard

1. **Quick Start**:
   ```bash
   python start_dashboard.py
   ```
   The browser will automatically open to http://localhost:8000

2. **Manual Start**:
   ```bash
   python -m uvicorn src.web_dashboard.app:app --host 0.0.0.0 --port 8000
   ```

## Dashboard Sections

### Portfolio Overview
- Total portfolio value
- Available cash balance
- Current positions value
- Total P&L (profit/loss)

### Performance Metrics
- Total number of trades
- Win rate percentage
- Total return percentage
- Sharpe ratio (when available)

### Trading Activity
- Number of open positions
- Winning trades count
- Losing trades count
- Maximum drawdown

### Live Charts
- Portfolio value over time (updates every 5 seconds)
- Automatic data point management (keeps last 50 points)

### Tables
1. **Open Positions**: Current holdings with real-time P&L
2. **Recent Signals**: Latest QQE momentum signals
3. **Recent Trades**: Closed trades with results

## WebSocket Connection
- Automatic reconnection on disconnect
- Status indicator (green = connected, red = disconnected)
- Real-time data push every 5 seconds

## Customization

### Update Frequency
Edit `broadcast_updates()` in `app.py`:
```python
await asyncio.sleep(5)  # Change to desired seconds
```

### Chart Settings
Modify in `dashboard.js`:
```javascript
// Keep only last 50 data points
if (portfolioData.labels.length > 50) {
    // Change 50 to desired number
}
```

## Troubleshooting

### Dashboard won't start
- Check if port 8000 is already in use
- Ensure all dependencies are installed: `pip install -r requirements.txt`

### No data showing
- Verify the trading bot is running
- Check database connection in `src/database/schema.py`

### WebSocket disconnects
- Normal behavior, auto-reconnects after 5 seconds
- Check browser console for errors

## Mobile Access
The dashboard is responsive and works on mobile devices. Access it using:
```
http://[your-computer-ip]:8000
```

## Security Note
Currently configured for local access only. For remote access, consider:
- Adding authentication
- Using HTTPS
- Configuring firewall rules