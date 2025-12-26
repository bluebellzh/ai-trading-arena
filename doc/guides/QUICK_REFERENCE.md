# 🚀 Trading Bot Quick Reference

## Essential Commands

### 1️⃣ Choose Trading Strategy
```bash
# Single Strategy (Higher frequency)
python auto_trade_qqe.py

# Ensemble Strategy (Higher quality)
python auto_trade_ensemble.py
```

### 2️⃣ Open Dashboard
```bash
python start_dashboard.py
# Then open http://localhost:8000
```

### 3️⃣ Monitor Positions
```bash
python monitor_trades.py
```

## Daily Operations

### Morning Check
```bash
# Check overnight positions
python monitor_trades.py

# View performance
python main.py performance

# Check for new signals
python main.py signals
```

### API Setup (One-time)
```bash
# Check API status
python check_api_status.py

# Test APIs
python test_social_sentiment.py
```

### Testing Features
```bash
# Test trailing stops
python test_trailing_stops.py

# Initialize trailing stops (if needed)
python initialize_trailing_stops.py
```

## Data Management

### Historical Data
```bash
# Download 30 days
python main.py download

# Run backtest
python main.py backtest
```

### Database
```bash
# Check data stats
python main.py stats

# View recent trades
python main.py performance --trades 20
```

## Troubleshooting

### Check Logs
```bash
tail -f logs/trading_bot.log
```

### Stop All Processes
```bash
# Find python processes
ps aux | grep python

# Kill specific process
kill [PID]
```

### Dashboard on Different Port
```bash
python -m uvicorn src.web_dashboard.app:app --port 8001
```

## File Locations
- **Config**: `config.py`
- **API Keys**: `.env`
- **Database**: `data/trading.db`
- **Logs**: `logs/trading_bot.log`
- **Journal**: `trade_journal.json`

## Key Features Status
- ✅ Web Dashboard: `http://localhost:8000`
- ✅ Trailing Stops: Active on all positions
- ✅ Social Sentiment: Active if APIs configured
- ✅ Multi-Strategy Ensemble: Weighted voting system
- ✅ QQE Strategy: Single strategy option
- ✅ Portfolio Calculation: Fixed and accurate

## Performance Shortcuts
```bash
# Today's P&L
python main.py performance --days 1

# This week
python main.py performance --days 7

# This month
python main.py performance --days 30
```

Remember: This is paper trading only - no real money at risk! 📊