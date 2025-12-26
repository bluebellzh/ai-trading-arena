# Trading Bot Test Suite

Comprehensive test organization for the crypto trading bot.

## 📁 Test Structure

```
tests/
├── unit/               # Unit tests (fast, isolated)
│   ├── test_qqe_simple.py
│   ├── test_ensemble.py
│   └── test_trailing_stops.py
├── integration/        # Integration tests (external services)
│   ├── test_collection.py
│   ├── test_social_sentiment.py
│   ├── test_telegram_bot.py
│   └── test_qqe_live.py
└── performance/        # Performance/backtesting tests (slow)
    ├── test_simple_strategies.py
    └── test_sophisticated_strategies.py
```

## 🚀 Running Tests

### Quick Testing (Development)
```bash
# All quick tests
python quick_test.py

# Unit tests only
python quick_test.py --unit

# Integration tests only
python quick_test.py --integration

# Telegram bot test only
python quick_test.py --telegram
```

### Comprehensive Testing
```bash
# All tests with detailed reporting
python run_tests.py

# Specific categories
python run_tests.py --unit
python run_tests.py --integration
python run_tests.py --performance

# Quick mode (skip performance tests)
python run_tests.py --quick

# Verbose output
python run_tests.py --verbose
```

### Individual Tests
```bash
# Run specific test
python tests/unit/test_trailing_stops.py
python tests/integration/test_collection.py
python tests/performance/test_simple_strategies.py
```

## 📋 Test Categories

### Unit Tests (< 60s)
**Purpose**: Test individual components in isolation

- **test_qqe_simple.py** - QQE strategy calculation and signals
- **test_ensemble.py** - Multi-strategy ensemble voting system
- **test_trailing_stops.py** - Trailing stop loss functionality

**Characteristics**:
- Fast execution (< 1 minute each)
- No external dependencies
- Test core business logic
- Run during development

### Integration Tests (< 180s)
**Purpose**: Test system integration with external services

- **test_collection.py** - Data collection from exchanges
- **test_social_sentiment.py** - Social media API integration
- **test_telegram_bot.py** - Telegram bot functionality
- **test_qqe_live.py** - Live trading bot simulation

**Characteristics**:
- Require external services (exchanges, APIs)
- Test end-to-end workflows
- May require API keys
- Network dependent

### Performance Tests (< 300s)
**Purpose**: Strategy backtesting and performance analysis

- **test_simple_strategies.py** - Basic strategy backtests
- **test_sophisticated_strategies.py** - Advanced strategy backtests

**Characteristics**:
- Long-running (up to 5 minutes)
- Historical data analysis
- Strategy validation
- Performance benchmarking

## 📊 Test Results

### Latest Test Status

#### Unit Tests ✅
- ✅ **Trailing Stops** - All functionality working
- ⏰ **QQE Strategy** - Working but slow (data collection)
- ⏰ **Ensemble Strategy** - Working but slow (data collection)

#### Integration Tests ✅
- ✅ **Data Collection** - Successfully collecting market data
- ✅ **Social Sentiment** - APIs configured correctly (graceful fallback)
- ✅ **Telegram Bot** - Environment check working correctly
- ⏰ **QQE Live** - Full trading cycle test (slow)

#### Performance Tests ✅
- ✅ **Simple Strategies** - 11 strategies backtested successfully
- ✅ **Sophisticated Strategies** - 12 strategies backtested successfully

### Performance Metrics
- **Unit Tests**: ~60s total
- **Integration Tests**: ~180s total  
- **Performance Tests**: ~300s total
- **All Tests**: ~540s total

## 🔧 Test Configuration

### Environment Requirements

**Optional (graceful degradation)**:
- `TELEGRAM_BOT_TOKEN` - For Telegram bot tests
- `TELEGRAM_CHAT_ID` - For notification tests
- `TWITTER_BEARER_TOKEN` - For Twitter sentiment
- `REDDIT_CLIENT_ID/SECRET` - For Reddit sentiment
- `CRYPTOPANIC_API_KEY` - For CryptoPanic sentiment

**Required**:
- Database access (SQLite)
- Exchange data access (CCXT/Binance)

### Test Data

Tests use:
- ✅ **Live market data** - Real exchange data
- ✅ **Existing database** - Historical data if available
- ✅ **Simulated trading** - Paper trading mode
- ❌ **No real money** - All trades are simulated

## 🐛 Troubleshooting

### Common Issues

**Import Errors**:
```bash
# Ensure you're running from project root
cd /path/to/tradingapp
python tests/unit/test_trailing_stops.py
```

**Timeout Issues**:
- QQE and Ensemble tests may take 30-60s (data collection)
- Performance tests take 2-5 minutes (normal)
- Use `quick_test.py` for faster development testing

**Network Issues**:
- Integration tests require internet connectivity
- Exchange data collection may be slow
- Social sentiment APIs are optional

**Missing Dependencies**:
```bash
pip install -r requirements.txt
```

### Expected Behavior

**Unit Tests**:
- Should run quickly in isolation
- May show warnings (normal)
- All should pass

**Integration Tests**:
- May take longer due to network calls
- Graceful fallback for missing API keys
- Should show realistic data

**Performance Tests**:
- Will take several minutes
- Show detailed strategy analysis
- Generate extensive backtest reports

## 📈 Test Metrics

### Coverage Areas

- ✅ **Trading Strategies** - QQE, Ensemble, Simple, Sophisticated
- ✅ **Risk Management** - Trailing stops, position sizing
- ✅ **Data Collection** - Exchange data, social sentiment
- ✅ **Notifications** - Telegram bot integration
- ✅ **Paper Trading** - Simulated trading execution
- ✅ **Performance Tracking** - P&L, win rates, metrics

### Success Criteria

**Unit Tests**: Fast execution, isolated testing ✅
**Integration Tests**: Real-world functionality ✅  
**Performance Tests**: Strategy validation ✅
**Overall**: Comprehensive coverage ✅

## 🔄 Continuous Testing

### Development Workflow

1. **Feature Development**:
   ```bash
   python quick_test.py --unit  # Fast feedback
   ```

2. **Integration Testing**:
   ```bash
   python quick_test.py --integration
   ```

3. **Full Validation**:
   ```bash
   python run_tests.py --quick  # Skip performance
   ```

4. **Release Testing**:
   ```bash
   python run_tests.py  # Full suite
   ```

### Automated Testing

Tests are designed to be:
- ✅ **Deterministic** - Consistent results
- ✅ **Independent** - No test dependencies
- ✅ **Fast** - Quick feedback loop
- ✅ **Reliable** - Minimal flakiness

## 📚 Adding New Tests

### Test File Template

```python
#!/usr/bin/env python3
import sys
from pathlib import Path
# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def test_your_feature():
    """Test description"""
    # Your test code here
    assert True

if __name__ == "__main__":
    test_your_feature()
    print("✅ Test passed")
```

### Test Categories

- **Unit Test**: `tests/unit/test_*.py` - Fast, isolated
- **Integration Test**: `tests/integration/test_*.py` - External services
- **Performance Test**: `tests/performance/test_*.py` - Backtesting

### Best Practices

1. **Naming**: Use descriptive test names
2. **Speed**: Keep unit tests under 30s
3. **Independence**: Tests should not depend on each other
4. **Documentation**: Include clear test descriptions
5. **Assertions**: Use meaningful assertions

## 🎯 Test Goals

- ✅ **Functionality** - All features work correctly
- ✅ **Integration** - Systems work together
- ✅ **Performance** - Strategies are validated
- ✅ **Reliability** - System is stable
- ✅ **Usability** - Easy to run and understand

Happy Testing! 🚀