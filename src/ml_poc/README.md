# Machine Learning POC Module

This module implements Phase 4 of the trading app roadmap - Machine Learning & AI integration. It's designed as a cost-optimized proof of concept that runs entirely on laptop resources with free cloud services.

## 🎯 Features

### 1. Price Prediction (LSTM)
- Predicts 1-hour price direction (up/down/sideways)
- Lightweight LSTM model optimized for CPU
- Features: technical indicators, volume patterns, price momentum
- Target accuracy: >55%

### 2. Advanced Pattern Recognition (8 Patterns)
- **Head and Shoulders** - Reversal pattern detection
- **Double Top/Bottom** - Peak/valley analysis
- **Triangle Patterns** - Ascending, descending, symmetrical
- **Flag and Pennant** - Continuation patterns
- **Cup and Handle** - Bullish continuation
- **Wedge Patterns** - Rising/falling wedges
- **Support/Resistance** - Key price levels
- **Channel Breakouts** - Trend channel breaks

### 3. Enhanced Sentiment Analysis
- Uses free Hugging Face models (no training required)
- Multiple models: general, crypto-specific, financial
- Social media integration (Twitter, Reddit)
- Real-time sentiment scoring

### 4. Anomaly Detection
- Hybrid approach: Isolation Forest + Autoencoder
- Detects: price spikes, volume surges, volatility extremes
- Real-time anomaly scoring
- Pattern-based anomaly classification

## 📁 Project Structure

```
ml_poc/
├── models/                    # ML model implementations
│   ├── price_prediction.py    # LSTM price predictor
│   ├── pattern_recognition.py # 8-pattern detector
│   ├── sentiment_enhanced.py  # NLP sentiment analysis
│   └── anomaly_detection.py   # Anomaly detector
├── training/                  # Training utilities
│   └── train_models.py       # Model training script
├── inference/                 # Integration layer
│   ├── ml_integration.py     # Trading system integration
│   └── dashboard_integration.py # Dashboard widgets
├── tests/                     # Test suite
│   └── test_ml_models.py     # Unit tests
└── notebooks/                 # Jupyter notebooks (optional)
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Core ML libraries (if not already installed)
pip install tensorflow==2.13.0
pip install transformers==4.35.0
pip install torch  # Optional, for GPU acceleration
pip install scikit-learn scipy

# Existing dependencies should already be installed:
# pandas, numpy, ta-lib, etc.
```

### 2. Train Models

```bash
# Train all models on historical data
python src/ml_poc/training/train_models.py --symbol BTC/USDT --days 90

# Train specific model
python src/ml_poc/training/train_models.py --symbol ETH/USDT --days 60 --model price_prediction

# Evaluate models after training
python src/ml_poc/training/train_models.py --symbol BTC/USDT --evaluate
```

### 3. Integration with Trading System

```python
from ml_poc.inference.ml_integration import MLTradingIntegration

# Initialize ML integration
ml = MLTradingIntegration(db_path="trading_data.db")

# Get ML signals for trading
signals = ml.get_ml_signals("BTC/USDT", timeframe="5m")

# Access predictions
price_prediction = signals['price_prediction']
patterns = signals['patterns']
sentiment = signals['sentiment']
recommendation = signals['recommendation']
```

### 4. Add to Dashboard

```python
from web_dashboard.app import app
from ml_poc.inference.dashboard_integration import add_ml_to_dashboard_routes

# Add ML routes to existing dashboard
ml_extension = add_ml_to_dashboard_routes(app, ml_integration)

# ML predictions now available at:
# GET /api/ml/BTC_USDT
# WS  /ws/ml/BTC_USDT
```

## 📊 Performance Metrics

### Inference Speed (Laptop CPU)
- Price prediction: <50ms
- Pattern detection (8 patterns): <300ms
- Sentiment analysis (batch): <200ms
- Anomaly detection: <30ms
- **Total ML inference**: <300ms

### Memory Usage
- Models loaded: <2GB
- Runtime memory: <500MB additional
- Model storage: <150MB on disk

### Accuracy Targets
- Price direction: >55%
- Pattern detection: 60-80% per pattern
- Sentiment correlation: >70% with price moves
- Anomaly detection: <5% false positive rate

## 🔧 Configuration

### Model Parameters

```python
# Price Prediction
sequence_length = 60      # 5 hours of 5-min data
prediction_horizon = 12   # 1 hour ahead

# Pattern Recognition
min_pattern_length = 20   # Minimum candles for pattern
accuracy_threshold = 0.6  # Confidence threshold

# Anomaly Detection
contamination = 0.05      # Expected 5% anomaly rate
```

### Free Resources Used

1. **Google Colab**: For heavy training tasks (12 hours/day free GPU)
2. **Hugging Face Hub**: Pre-trained NLP models
3. **Kaggle Notebooks**: Additional GPU time (30 hours/week)

## 🧪 Testing

```bash
# Run unit tests
python -m pytest src/ml_poc/tests/test_ml_models.py -v

# Run performance benchmarks
python src/ml_poc/tests/test_ml_models.py

# Test integration
python -c "from ml_poc.inference.ml_integration import MLTradingIntegration; ml = MLTradingIntegration(); print(ml.get_ml_signals('BTC/USDT'))"
```

## 📈 Results Interpretation

### ML Signals Response
```json
{
  "timestamp": "2023-07-13T10:30:00",
  "symbol": "BTC/USDT",
  "price_prediction": {
    "predicted_direction": "up",
    "up_probability": 0.65,
    "down_probability": 0.25,
    "sideways_probability": 0.10
  },
  "patterns": {
    "support_resistance": {
      "detected": true,
      "confidence": 0.85,
      "direction": "neutral"
    }
  },
  "sentiment": {
    "overall": 0.42,
    "positive_ratio": 0.68,
    "sample_size": 150
  },
  "recommendation": {
    "action": "BUY",
    "strength": 0.72,
    "reasons": ["Price prediction: UP", "Positive sentiment"]
  },
  "ml_confidence": 0.68
}
```

## 🎓 Next Steps

### If POC Succeeds (>60% accuracy):
1. **Scale Infrastructure**: Move to cloud GPU training
2. **Advanced Models**: Implement Transformers, larger LSTMs
3. **Real-time Pipeline**: Stream processing for <10ms latency
4. **Reinforcement Learning**: Add when infrastructure ready

### Improvements Possible:
1. **More Data**: Include order book, on-chain metrics
2. **Ensemble Methods**: Combine multiple model predictions
3. **Custom Features**: Engineer domain-specific indicators
4. **Active Learning**: Continuously improve from trading results

## ⚠️ Limitations

1. **CPU Training**: Slower than GPU (but free!)
2. **Model Complexity**: Limited by laptop resources
3. **Real-time Constraints**: 300ms latency may be too high for HFT
4. **Data Quality**: Depends on historical data availability

## 📚 References

- [TensorFlow Lite](https://www.tensorflow.org/lite) - For model optimization
- [Hugging Face Models](https://huggingface.co/models) - Pre-trained NLP
- [TA-Lib](https://mrjbq7.github.io/ta-lib/) - Technical indicators
- [Pattern Recognition Guide](https://www.investopedia.com/articles/technical/112601.asp)

---

**Note**: This is a proof of concept. Always backtest thoroughly and never rely solely on ML predictions for trading decisions.