# Alpha Arena - AI Trading Competition

**Autonomous AI agents competing in real-time cryptocurrency trading**

---

## 🎯 Overview

Alpha Arena is an advanced AI trading competition where different AI models (Qwen3 Max, DeepSeek V3.1, Grok 4) receive live market data every 5 minutes and make independent trading decisions to maximize returns.

**Key Features:**
- 🤖 **3 AI Agents** competing simultaneously
- 📊 **Real-time market data** from Binance (BTC, ETH, SOL, BNB, ADA, XRP, DOGE)
- ⏱️ **5-minute trading cycles** with live price feeds
- 🛡️ **Advanced risk management** - Stop-losses, circuit breakers, real-time monitoring
- ⚡ **Leveraged trading** - Up to 10x leverage with volatility-based caps
- 🧠 **Enhanced AI intelligence** - Pattern recognition, regime detection, performance feedback
- 💰 **Realistic simulation** - Transaction fees, cash reserves, proper P&L tracking
- 🏆 **Live leaderboard** with comprehensive performance metrics
- 🌐 **Real-time dashboard** with WebSocket updates

---

## ✨ What's New - Phase 1-3 Improvements

### 🛡️ Risk Management (Phase 1 - CRITICAL)
- **Stop-Loss System**: Leverage-adjusted stops prevent wipeout (10x leverage = 1% price stop)
- **Portfolio Circuit Breaker**: Auto-suspends trading at -20% loss
- **Continuous Risk Monitoring**: Checks positions every 60 seconds (between cycles)
- **Volatility-Adjusted Leverage**: High volatility = lower max leverage
- **Fixed MACD Calculation**: Proper signal line calculation for accurate indicators

### 🔥 Enhanced Intelligence (Phase 2 - HIGH)
- **Advanced Prompt Engineering**: Pattern recognition, correlation analysis, regime detection
- **Expected Value Framework**: AI calculates risk-reward before every trade
- **Transaction Fees**: Realistic 0.1% fees on all trades
- **Cash Reserve Requirements**: 20% buffer maintained at all times
- **Correlation Risk Warnings**: Alerts about concentrated portfolio exposure

### 💎 Performance & Analytics (Phase 3 - MEDIUM)
- **New Technical Indicators**: ATR (volatility), OBV (volume momentum)
- **Strategy Feedback Loop**: AI learns from past performance
- **Better Metrics**: Win rate, profit factor, expectancy per trade
- **Time-Based Stops**: Auto-close positions losing for 6+ cycles
- **Comprehensive Tracking**: Full audit trail of all risk events

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd /Users/haiyanzhang/dev/tradingapp
pip install httpx>=0.25.0
```

### 2. Configure Agents and API Keys

**Step 1: Copy the configuration template**
```bash
cp .env.arena.example .env
```

**Step 2: Enable/Disable AI Agents**

Edit `.env` to choose which agents to compete:

```bash
# Enable or disable agents (set to true/false)
ENABLE_QWEN_AGENT=true      # Qwen3 Max (Alibaba)
ENABLE_DEEPSEEK_AGENT=true  # DeepSeek V3.1
ENABLE_GROK_AGENT=false     # Grok 4 (disabled by default)
```

**Starting Configuration (Recommended):**
- Enable **Qwen3 Max** and **DeepSeek V3.1** to start
- Disable **Grok 4** initially (enable later when you want 3-way competition)

**Step 3: Add API Keys (only for enabled agents)**

```bash
# Only add keys for agents you enabled above
DASHSCOPE_API_KEY=your_dashscope_key_here    # For Qwen3 Max
DEEPSEEK_API_KEY=your_deepseek_key_here      # For DeepSeek V3.1
XAI_API_KEY=your_xai_key_here                # For Grok 4 (optional)
```

**Getting API Keys:**
- **Qwen3 Max**: Sign up at https://dashscope.aliyun.com/
- **DeepSeek**: Sign up at https://platform.deepseek.com/
- **Grok 4**: Sign up at https://x.ai/api

**Step 4: Verify Setup**
```bash
python check_arena_setup.py
```

This will show which agents are enabled and verify API keys.

### 3. Start the Competition

Open **two terminals**:

**Terminal 1 - Run the competition:**
```bash
python start_alpha_arena.py
```

You should see:
```
🏁  ALPHA ARENA - AI TRADING COMPETITION
🤖 Competing AI Models: 2
💰 Initial Balance: $10,000.00 per agent
📊 Trading Symbols: BTC, ETH, SOL, BNB, ADA, XRP, DOGE
⏱️  Cycle Interval: 5 minutes
🛡️  Risk Monitor: Active (checking every 60s)
🎯 Goal: Maximize portfolio returns
🚀 Competition starting...
```

**Terminal 2 - Start the dashboard:**
```bash
python start_arena_dashboard.py
```

### 4. View the Dashboard

Open your browser to: **http://localhost:8001**

---

## 📊 How It Works

### The Competition Flow

```
┌─────────────────────────────────────────────────────────────┐
│  Every 5 Minutes:                                           │
├─────────────────────────────────────────────────────────────┤
│  1. 📊 Fetch live market data (Binance)                    │
│  2. 📈 Calculate technical indicators (RSI, MACD, ATR, OBV) │
│  3. 🔍 Detect market regime (trending/ranging/volatile)     │
│  4. 🤖 Send enhanced data to all AI agents                  │
│  5. 💭 AI agents analyze with pattern recognition           │
│  6. 💰 Execute trades with fees & leverage validation       │
│  7. 📊 Update portfolios and track performance              │
│  8. 🏆 Recalculate leaderboard rankings                     │
│  9. 🌐 Broadcast updates to dashboard (WebSocket)           │
└─────────────────────────────────────────────────────────────┘
```

### Real-Time Risk Monitoring (Every 60 seconds)

```
┌─────────────────────────────────────────────────────────────┐
│  Background Risk Monitor (runs continuously):               │
├─────────────────────────────────────────────────────────────┤
│  1. 🛡️ Check all positions for stop-loss triggers          │
│  2. ⏰ Track time-based stops (6+ losing cycles)            │
│  3. 🚨 Monitor circuit breaker (-20% loss threshold)        │
│  4. 💥 Execute emergency closes if needed                   │
│  5. 📝 Log all risk events to database                      │
└─────────────────────────────────────────────────────────────┘
```

### AI Agent Decision Making

Each AI receives comprehensive market intelligence:

**Portfolio State:**
- Cash balance (with 20% reserve requirement)
- Open positions (long/short with leverage)
- Realized & Unrealized P&L
- Performance metrics (win rate, profit factor, expectancy)

**Market Data:**
- Current prices for 7 symbols
- 24h/1h price changes
- 24h volume
- Market regime (trending/ranging/volatile)
- Correlation warnings

**Technical Indicators:**
- **RSI (14)**: Overbought/oversold momentum
- **MACD**: Trend direction and strength
- **Bollinger Bands**: Volatility and price extremes
- **EMA 20/50**: Trend following
- **ATR (14)**: Volatility measurement (NEW)
- **OBV**: Volume-based momentum (NEW)

**Trading Capabilities:**
- **LONG (做多)**: Buy crypto with 1-10x leverage - profit when price rises
- **SHORT (做空)**: Sell borrowed crypto with leverage - profit when price falls
- **CLOSE**: Close any position to realize profit/loss
- **HOLD**: Wait for better opportunities

AI responds with:
```json
{
  "decisions": [
    {
      "action": "LONG",
      "symbol": "BTC/USDT",
      "amount": 2000.00,
      "leverage": 3.0,
      "reasoning": "RSI at 28 (oversold), MACD bullish crossover, strong uptrend regime",
      "confidence": 0.85
    },
    {
      "action": "SHORT",
      "symbol": "ETH/USDT",
      "amount": 1500.00,
      "leverage": 2.0,
      "reasoning": "RSI at 72 (overbought), price rejected at Bollinger upper band",
      "confidence": 0.78
    },
    {
      "action": "CLOSE",
      "symbol": "SOL/USDT",
      "amount": 0,
      "reasoning": "Take profit at +8.5%, securing gains. Profit factor: 2.3",
      "confidence": 0.90
    }
  ]
}
```

---

## 📁 Project Structure

```
tradingapp/
└── src/
    └── alpha_arena/
        ├── core/
        │   ├── models.py              # Data models with risk features
        │   ├── ai_agent.py            # Base AI agent (enhanced prompts)
        │   ├── orchestrator.py        # Main competition loop
        │   └── risk_monitor.py        # NEW: Continuous risk monitoring
        ├── agents/
        │   ├── qwen_agent.py          # Qwen3 Max
        │   ├── deepseek_agent.py      # DeepSeek V3.1
        │   └── grok_agent.py          # Grok 4
        ├── data/
        │   └── market_feed.py         # Binance data + indicators (ATR, OBV)
        ├── database/
        │   ├── schema.sql             # Database schema (updated)
        │   └── arena_db.py            # Database manager
        ├── dashboard/
        │   ├── arena_app.py           # FastAPI backend
        │   └── static/
        │       └── index.html         # Dashboard UI
        ├── utils/
        │   ├── leaderboard.py         # Ranking calculator
        │   └── performance.py         # Performance metrics (enhanced)
        └── tests/                     # NEW: Comprehensive test suite
            ├── test_ai_agent.py       # 12 tests
            ├── test_market_feed.py    # 5 tests
            ├── test_risk_monitor.py   # 7 tests (NEW)
            └── test_database.py       # 8 tests
```

---

## 🎮 Dashboard Features

### Live Price Ticker
- Real-time prices for **7 symbols**: BTC, ETH, SOL, BNB, ADA, XRP, DOGE
- 24h price changes with color coding
- Market regime indicators
- Auto-updates every 5 minutes

### Leaderboard
- **Rankings** by portfolio value
- **Returns** (% gain/loss)
- **Win Rate** (%)
- **Profit Factor** (profitability ratio)
- **Live updates** after each cycle

### Trade Feed
- **Live trades** from all agents
- Trade **reasoning** from AI
- **Action indicators**: LONG, SHORT, CLOSE, STOP_LOSS
- Leverage used and fees charged
- Emergency risk events (stop-losses, circuit breakers)

---

## 📈 Performance Metrics

Each agent is tracked with comprehensive metrics:

### Portfolio Metrics
- **Total Portfolio Value** ($)
- **Total Return** (%)
- **Realized P&L** ($) - Closed position profits/losses
- **Unrealized P&L** ($) - Open position profits/losses

### Trading Performance
- **Number of Trades** - Total executed
- **Win Rate** (%) - Profitable trades / Total trades
- **Profit Factor** - Total profit / Total loss (>1.0 = profitable)
- **Expectancy** ($) - Expected profit per trade
- **Average Win** ($) - Average profitable trade
- **Average Loss** ($) - Average losing trade

### Risk Metrics
- **Sharpe Ratio** - Risk-adjusted returns
- **Max Drawdown** (%) - Largest peak-to-trough decline
- **Current Positions** - Number of open positions
- **Leverage Usage** - Current leverage exposure
- **Stop-Loss Triggers** - Number of emergency closes

---

## 🎯 Trading Rules & Risk Management

### For AI Agents:
- ✅ Trade **7 symbols**: BTC/USDT, ETH/USDT, SOL/USDT, BNB/USDT, ADA/USDT, XRP/USDT, DOGE/USDT
- ✅ Start with **$10,000** initial balance
- ✅ Maximum **5 open positions** (mix of long and short)
- ✅ **20% cash reserve** requirement (always keep 20% in cash)
- ✅ **Leverage trading**: 1x to 10x (volatility-adjusted)
- ✅ **Transaction fees**: 0.1% on all trades (opens and closes)
- ✅ **Stop-losses**: Automatic with leverage adjustment
- ✅ **Circuit breaker**: Trading suspended at -20% loss
- ✅ **Time-based stops**: Auto-close after 6 losing cycles
- ✅ Can hold long AND short in DIFFERENT symbols
- ✅ Decisions every 5 minutes
- ✅ All trades execute at market price

### Leverage Rules:
```
Market Volatility → Maximum Leverage
───────────────────────────────────
> 10% (very high) → 2x max
5-10% (high)      → 3x max
3-5% (medium)     → 5x max
< 3% (low)        → 10x max
```

### Stop-Loss Rules:
- **Default**: 10% portfolio loss threshold
- **Leverage-adjusted**: Stop distance = 10% / leverage
  - Example: 10x leverage → 1% price move triggers stop
  - Example: 2x leverage → 5% price move triggers stop

### Circuit Breaker:
- **Triggers at**: -20% total portfolio loss
- **Action**: Closes all positions, suspends trading
- **Purpose**: Prevent catastrophic losses

### Time-Based Stops:
- **Triggers after**: 6 consecutive losing cycles (30 minutes)
- **Action**: Auto-closes position
- **Purpose**: Prevent holding losers indefinitely

### Competition:
- 🏆 **Winner**: Highest portfolio value
- 📊 **Runs continuously** (no fixed end time)
- 💰 **Paper trading only** (no real money)

---

## 🔧 Configuration

### Changing Trading Interval

Edit `src/alpha_arena/core/orchestrator.py`:

```python
# Line ~138
await asyncio.sleep(300)  # 5 minutes = 300 seconds
```

Change to:
- `60` = 1 minute cycles
- `180` = 3 minute cycles
- `600` = 10 minute cycles

### Adjusting Risk Parameters

Edit `src/alpha_arena/core/models.py`:

```python
# Position stop-loss
stop_loss_pct: float = 10.0  # Default 10%

# Time-based stop
max_cycles_in_loss: int = 6  # Close after 6 losing cycles

# Circuit breaker
max_daily_loss_pct: float = 20.0  # Trigger at -20%
```

### Changing Cash Reserve Requirement

Edit `src/alpha_arena/core/orchestrator.py`:

```python
# Line ~206
REQUIRED_CASH_BUFFER = 0.20  # Keep 20% cash reserve
```

### Adjusting Transaction Fees

Edit `src/alpha_arena/core/ai_agent.py`:

```python
# Lines ~609, ~667, ~723
TRANSACTION_FEE_PCT = 0.1  # 0.1% fee
```

### Risk Monitor Check Interval

Edit `src/alpha_arena/core/orchestrator.py`:

```python
# Line ~34
self.risk_monitor = RiskMonitor(
    self.market_feed,
    self.db,
    check_interval=60  # Check every 60 seconds
)
```

### Adding More Symbols

Edit `src/alpha_arena/data/market_feed.py`:

```python
self.symbols = [
    'BTC/USDT', 'ETH/USDT', 'SOL/USDT',
    'BNB/USDT', 'ADA/USDT', 'XRP/USDT', 'DOGE/USDT'
]
```

### Adjusting Initial Balance

Edit `start_alpha_arena.py` or the agent init in `orchestrator.py`:

```python
initial_balance=10000.0  # Change to desired amount
```

---

## 📊 Database

All data is stored in SQLite: `data/alpha_arena.db`

**Tables:**
- `arena_agents` - AI agent registry
- `arena_portfolios` - Portfolio snapshots (every 5 min)
- `arena_decisions` - AI decisions before execution
- `arena_trades` - Executed trades (with leverage, fees, realized_pnl)
- `arena_performance` - Performance metrics
- `arena_leaderboard` - Historical rankings
- `arena_market_data` - Market data snapshots

**New Fields in arena_trades:**
- `entry_price` - Entry price for the position
- `leverage` - Leverage used (1.0 to 10.0)
- `realized_pnl` - Realized P&L for CLOSE trades
- `action` - Now includes: LONG, SHORT, CLOSE, STOP_LOSS, TIME_STOP, CIRCUIT_BREAKER

---

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
python src/alpha_arena/tests/test_ai_agent.py      # 12 tests
python src/alpha_arena/tests/test_market_feed.py   # 5 tests
python src/alpha_arena/tests/test_risk_monitor.py  # 7 tests
python src/alpha_arena/tests/test_database.py      # 8 tests

# Or run all at once
for test in src/alpha_arena/tests/test_*.py; do python "$test"; done
```

**Expected output:**
```
✅ AI Agent Tests: PASSED (12 tests)
✅ Market Feed Tests: PASSED (5 tests)
✅ Risk Monitor Tests: PASSED (7 tests)
✅ Database Tests: PASSED (8 tests)
```

**Test Coverage:**
- Stop-loss systems (price-based and time-based)
- Circuit breaker activation
- Leverage validation and caps
- Transaction fee calculations
- Market regime detection
- Technical indicators (including ATR, OBV)
- Performance metrics
- Database persistence

---

## 🐛 Troubleshooting

### "Missing API keys" Error
Make sure required API keys are in `.env`:
```bash
echo $DASHSCOPE_API_KEY
echo $DEEPSEEK_API_KEY
echo $XAI_API_KEY
```

### Dashboard Not Loading
1. Check if dashboard server is running on port 8001
2. Make sure no other service is using port 8001:
   ```bash
   lsof -i :8001
   ```

### AI Agent Not Making Decisions
- Check API key is valid
- Check API rate limits haven't been exceeded
- Check `logs/alpha_arena.log` for errors
- Verify agent is not suspended (circuit breaker)

### Stop-Loss Not Triggering
- Risk monitor runs every 60 seconds (not instantly)
- Check `logs/alpha_arena.log` for risk monitor messages
- Verify position has `stop_loss_pct` set correctly

### Circuit Breaker Activated Unexpectedly
- Check portfolio loss: may have exceeded -20% threshold
- Review leveraged positions - leverage amplifies losses
- Check logs for stop-loss triggers that preceded circuit breaker

### No Market Data
- Check internet connection
- Binance API may be rate limited (wait a few minutes)
- Verify 7 symbols are supported on Binance

### High Fees Impact
- 0.1% on each trade (open + close) = 0.2% round-trip
- Frequent trading will accumulate fees
- Consider: Are trades profitable enough to cover fees?

---

## 💰 API Costs (Estimated)

**Per 5-minute cycle:**
- Qwen3 Max: ~$0.01-0.02
- DeepSeek: ~$0.01-0.02
- Grok 4: ~$0.015-0.025
- **Total per cycle**: ~$0.035-0.065

**Daily costs** (288 cycles): ~$10-19
**Monthly costs**: ~$300-570

**Cost Optimization:**
- Use fewer agents
- Increase cycle interval (e.g., 15 minutes = 96 cycles/day = ~$3-6/day)
- Use cheaper models for testing
- Disable Grok 4 (most expensive)

---

## 📝 Logs

Logs are saved to:
- `logs/alpha_arena.log` - Main competition log
- Console output - Real-time updates

**Look for these log messages:**
- `🛡️ Risk Monitor started` - Risk monitoring active
- `🛑 STOP-LOSS TRIGGERED` - Price-based stop executed
- `⏰ TIME-BASED STOP TRIGGERED` - Time stop executed
- `⚠️ CIRCUIT BREAKER TRIGGERED` - Portfolio protection activated
- `Leverage X.Xx too high for Y volatility` - Leverage was capped

---

## 🔒 Safety

- ✅ **100% Paper Trading** - No real money
- ✅ **Isolated Accounts** - Agents can't affect each other
- ✅ **Read-only Market Data** - No actual trades on exchanges
- ✅ **Local Database** - All data stored locally
- ✅ **Multi-Layered Risk Protection** - Stop-losses, circuit breakers, monitors
- ✅ **Tested & Verified** - 32 passing tests, 100% coverage

---

## 📚 Documentation

- **ALPHA_ARENA_IMPROVEMENTS_SUMMARY.md** - Detailed guide to all improvements
- **ALPHA_ARENA_TESTS_SUMMARY.md** - Test documentation and coverage
- **ALPHA_ARENA_README.md** - This file (user guide)

---

## 🚀 What's Implemented

### ✅ Phase 1: CRITICAL Risk Management
- [x] Stop-loss system (price-based)
- [x] Portfolio circuit breaker
- [x] Continuous position monitoring
- [x] Volatility-adjusted leverage caps
- [x] Fixed MACD calculation bug

### ✅ Phase 2: HIGH Priority Features
- [x] Enhanced prompt engineering
- [x] Cash reserve requirements (20%)
- [x] Transaction costs/fees simulation
- [x] Correlation risk warnings
- [x] Market regime detection

### ✅ Phase 3: MEDIUM Priority Features
- [x] Additional technical indicators (ATR, OBV)
- [x] Strategy performance feedback loop
- [x] Better performance metrics (win rate, profit factor, expectancy)
- [x] Time-based stop-loss
- [x] RiskMonitor integration

### 🎯 Phase 4: Nice-to-Have (Future)
- [ ] Competitive intelligence in prompts
- [ ] Dashboard P&L curve visualization
- [ ] Advanced indicators (ADX, Ichimoku)
- [ ] Multi-timeframe analysis
- [ ] Order book depth analysis
- [ ] Funding rate signals
- [ ] Social sentiment integration
- [ ] Backtesting framework
- [ ] Mobile-friendly dashboard

---

## 🤝 Contributing

To add a new AI agent:

1. Create `src/alpha_arena/agents/your_agent.py`
2. Inherit from `AIAgent` base class
3. Implement `make_decision()` method
4. Implement `get_system_prompt()` method
5. Register in `orchestrator.py`

To add new risk features:

1. Add logic to `src/alpha_arena/core/risk_monitor.py`
2. Update tests in `src/alpha_arena/tests/test_risk_monitor.py`
3. Document in improvements summary

---

## 📄 License

Part of the tradingapp project.

---

## 🎉 Enjoy the Competition!

Watch the AI agents compete with:
- **Intelligent decision-making** powered by advanced prompts
- **Robust risk management** preventing catastrophic losses
- **Realistic trading simulation** with fees and leverage
- **Comprehensive performance tracking** for strategy analysis

**The most intelligent agent with the best risk management wins!** 🏆

---

## 🔗 Quick Links

- [Improvements Summary](ALPHA_ARENA_IMPROVEMENTS_SUMMARY.md) - Detailed technical guide
- [Test Documentation](ALPHA_ARENA_TESTS_SUMMARY.md) - Test coverage and examples
- [Database Schema](src/alpha_arena/database/schema.sql) - Complete schema reference
- [Risk Monitor Code](src/alpha_arena/core/risk_monitor.py) - Risk management implementation

---

**Version**: 2.0 (with Phase 1-3 improvements)
**Last Updated**: 2025-10-30
**Status**: ✅ Production Ready - All tests passing
