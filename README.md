# Crypto Trading Platform

A full-stack cryptocurrency trading platform featuring **AI-powered trading agents**, **real-time market analysis**, and **comprehensive risk management**.

## Key Features

### Alpha Arena: AI Trading Competition
Autonomous AI agents (Qwen, DeepSeek, Grok) compete in real-time trading:
- **5-minute trading cycles** with live Binance market data
- **Advanced risk management**: stop-losses, circuit breakers, position limits
- **Leveraged trading** (1-10x) with volatility-based caps
- **Real-time leaderboard** with WebSocket updates

### Trading Engine
- **Multi-strategy ensemble** with weighted voting (QQE, MACD, Bollinger Bands, Supertrend)
- **55+ technical indicators** including Chan Theory (缠论) strategies
- **Social sentiment analysis** (Twitter, Reddit, CryptoPanic)
- **ML-enhanced signals** with LSTM price prediction and pattern recognition

### Risk Management
- **Dynamic position sizing** with Kelly Criterion
- **Trailing stop-loss** with ATR-based adjustments
- **Portfolio drawdown protection** with emergency protocols
- **Multi-timeframe analysis** (5m, 15m, 1h, 4h, 1d)

### Monitoring & Analytics
- **Real-time web dashboard** (FastAPI + WebSocket)
- **Telegram bot** for notifications and commands
- **Performance analytics** with PDF reports
- **Comprehensive logging** and health monitoring

## Tech Stack

| Category | Technologies |
|----------|-------------|
| **Backend** | Python 3.10+, FastAPI, asyncio, SQLAlchemy |
| **AI/ML** | TensorFlow, LSTM, Hugging Face Transformers, VADER Sentiment |
| **Data** | pandas, numpy, ccxt (exchange API), ta (technical analysis) |
| **Database** | SQLite with full schema versioning |
| **Frontend** | HTML5, JavaScript, WebSocket, Chart.js |
| **APIs** | Binance, Twitter, Reddit, CryptoPanic, OpenAI-compatible LLMs |
| **DevOps** | pytest, black, flake8 |

## Architecture

```
tradingapp/
├── src/
│   ├── alpha_arena/           # AI Trading Competition
│   │   ├── core/              # Orchestrator, AI agent base, risk monitor
│   │   ├── agents/            # Qwen, DeepSeek, Grok implementations
│   │   ├── data/              # Market feed with indicators
│   │   ├── dashboard/         # FastAPI + WebSocket server
│   │   └── database/          # SQLite schema and manager
│   ├── strategies/            # Trading strategies (QQE, ensemble, trailing stops)
│   ├── risk_management/       # Position sizing, correlation, drawdown protection
│   ├── analytics/             # Performance reporting and visualization
│   ├── data_collection/       # Exchange connectors and data pipeline
│   ├── ml_poc/                # ML models (LSTM, pattern recognition)
│   ├── telegram_bot/          # Notification service
│   └── web_dashboard/         # Main trading dashboard
├── strategy/                  # 55+ technical indicator implementations
├── scripts/                   # Utility and maintenance scripts
├── tests/                     # Unit, integration, and performance tests
└── doc/                       # Documentation and guides
```

## Quick Start

```bash
# Clone and setup
git clone <repository-url>
cd tradingapp
pip install -r requirements.txt

# Configure (copy template and add your API keys)
cp .env.example .env

# Start the trading dashboard
python start_dashboard.py
# Open http://localhost:8000

# Or start the AI Arena competition
python start_alpha_arena.py
# Dashboard at http://localhost:8001
```

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
# AI Agent APIs (for Alpha Arena)
DASHSCOPE_API_KEY=your_key    # Qwen (Alibaba Cloud)
DEEPSEEK_API_KEY=your_key     # DeepSeek
XAI_API_KEY=your_key          # Grok (xAI)

# Social Sentiment APIs (optional)
TWITTER_BEARER_TOKEN=your_token
REDDIT_CLIENT_ID=your_id
REDDIT_CLIENT_SECRET=your_secret
```

## Testing

```bash
# Run all tests
python -m pytest tests/

# Run specific test categories
python -m pytest tests/unit/
python -m pytest tests/integration/
```

## Project Highlights

### Software Engineering
- **Clean architecture** with separation of concerns
- **Async/await** throughout for high performance
- **Comprehensive error handling** with circuit breakers
- **Extensive test coverage** (unit, integration, performance)

### AI/ML Integration
- **LLM orchestration** with multiple AI providers
- **Prompt engineering** for trading decision-making
- **LSTM neural networks** for price prediction
- **NLP sentiment analysis** for market signals

### Financial Domain
- **Real-time market data** processing
- **Technical analysis** with 55+ indicators
- **Risk-adjusted position sizing** (Kelly Criterion, VaR)
- **Paper trading** with realistic fee simulation

## Documentation

- [Alpha Arena Guide](ALPHA_ARENA_README.md) - AI competition documentation
- [doc/guides/](doc/guides/) - Setup and usage guides
- [doc/features/](doc/features/) - Feature implementations

## License

Personal project for educational purposes.
