# Machine Learning Integration Guide - Phase 4

This guide explains how to use the Phase 4 Machine Learning features in the trading app.

## 📚 Table of Contents

1. [Overview](#overview)
2. [Initial Setup](#initial-setup)
3. [Training Models](#training-models)
4. [Using ML in Trading](#using-ml-in-trading)
5. [Dashboard Integration](#dashboard-integration)
6. [Performance Monitoring](#performance-monitoring)
7. [API Reference](#api-reference)
8. [Troubleshooting](#troubleshooting)

## Overview

The Phase 4 ML integration adds four key capabilities to the trading system:

1. **Price Prediction** - LSTM model predicting 1-hour price direction
2. **Pattern Recognition** - Detects 8 technical chart patterns
3. **Enhanced Sentiment** - Free Hugging Face NLP models
4. **Anomaly Detection** - Market behavior anomaly alerts

All ML features run on laptop CPU with zero infrastructure cost.

## Initial Setup

### 1. Install ML Dependencies

```bash
# Basic installation
pip install tensorflow==2.13.0 transformers==4.35.0

# Or use the setup script
python setup_ml_models.py
```

### 2. Download Historical Data

Ensure you have at least 90 days of historical data for training:

```bash
python main.py download --symbol BTC/USDT --days 90
```

### 3. Train Models

Train all ML models using the training script:

```bash
# Train all models (takes 2-6 hours on laptop)
python src/ml_poc/training/train_models.py --symbol BTC/USDT --days 90

# Evaluate after training
python src/ml_poc/training/train_models.py --symbol BTC/USDT --evaluate
```

## Training Models

### Model Training Options

```bash
# Train specific model only
python src/ml_poc/training/train_models.py --model price_prediction

# Train with custom parameters
python src/ml_poc/training/train_models.py --symbol ETH/USDT --days 60 --epochs 30

# Use Google Colab for faster training
# Upload the training script to Colab and run with GPU
```

### Training Output

```
Training Results:
─────────────────────────────────────────────────
Symbol: BTC/USDT
Data Points: 25920
Date Range: 2023-04-15 to 2023-07-13

Model Results:

price_prediction:
  ✅ Training successful
  - validation_accuracy: 0.576
  - samples_trained: 20736

pattern_recognition:
  ✅ Training successful
  - patterns_detected: 42
  - pattern_types: ['head_shoulders', 'double_top_bottom', ...]

anomaly_detection:
  ✅ Training successful
  - threshold: 0.0234
  - test_anomalies: 8

3/3 models trained successfully!
```

## Using ML in Trading

### 1. Enable ML in Ensemble Trading Bot

```bash
# Run trading bot with ML enabled
python auto_trade_ensemble.py --enable-ml

# Skip confirmation prompt
python auto_trade_ensemble.py --enable-ml --no-confirm
```

### 2. ML Signal Integration

When ML is enabled, the bot will:
- Display ML recommendations before each trading cycle
- Show detected patterns and confidence levels
- Alert on anomalies
- Enhance sentiment analysis

Example output:
```
🔄 Trading Cycle #1 - 2023-07-13 10:30:00

🤖 ML Recommendation: BUY (Strength: 72%, Confidence: 68%)
   Patterns: double_bottom, support_resistance, channel_breakout
```

### 3. Programmatic ML Access

```python
from src.ml_poc.inference.ml_integration import MLTradingIntegration

# Initialize ML integration
ml = MLTradingIntegration()

# Get ML signals
signals = ml.get_ml_signals('BTC/USDT', timeframe='5m')

# Access individual components
price_pred = signals['price_prediction']
patterns = signals['patterns']
sentiment = signals['sentiment']
anomalies = signals['anomalies']
recommendation = signals['recommendation']

print(f"Direction: {price_pred['predicted_direction']}")
print(f"Confidence: {signals['ml_confidence']:.1%}")
print(f"Action: {recommendation['action']}")
```

## Dashboard Integration

### ML Dashboard Features

The web dashboard automatically displays ML predictions when models are trained:

1. **Price Direction Chart** - Doughnut chart showing up/down/sideways probabilities
2. **Pattern List** - Detected patterns with confidence scores
3. **Enhanced Sentiment** - ML-powered sentiment score
4. **ML Recommendation** - Buy/Sell/Hold with strength indicator
5. **Anomaly Alerts** - Real-time anomaly notifications

### Accessing ML Dashboard

```bash
# Start dashboard (ML widgets appear automatically if models are trained)
python start_dashboard.py

# Open browser to http://localhost:8000
```

### ML API Endpoints

```bash
# Get ML predictions for a symbol
GET /api/ml/BTC_USDT

# WebSocket for real-time ML updates
WS /ws/ml/BTC_USDT
```

## Performance Monitoring

### Real-time ML Performance Monitor

```bash
# Monitor ML performance continuously
python monitor_ml_performance.py --symbols BTC/USDT ETH/USDT

# Run once for current performance
python monitor_ml_performance.py --once

# Custom update interval
python monitor_ml_performance.py --interval 30
```

### Performance Metrics Tracked

- **Price Prediction Accuracy** - % correct directional predictions
- **Pattern Detection Count** - Number of patterns found
- **Sentiment Correlation** - Correlation with price movement
- **Anomaly Detection Rate** - Anomalies per time period
- **Overall ML Confidence** - Combined confidence score

### Sample Performance Output

```
╭─────────────────────────────────────────────────────╮
│        ML Performance Monitor - BTC/USDT            │
├─────────────────────────────────────────────────────┤
│ Metric                  │ Value           │ Status │
├─────────────────────────┼─────────────────┼────────┤
│ ML Confidence           │ 68.5%           │   🟢   │
│ Current Recommendation  │ BUY             │   📊   │
│ Price Prediction Acc.   │ 57.6% (144)     │   🟡   │
│ Patterns Detected       │ 3 (avg: 72.3%)  │   🔍   │
│ Sentiment Score         │ +0.42 (85.0%)   │   😊   │
│ Anomalies Detected      │ 0 anomalies     │   ✅   │
╰─────────────────────────────────────────────────────╯
```

## API Reference

### MLTradingIntegration Class

```python
class MLTradingIntegration:
    def get_ml_signals(symbol: str, timeframe: str = '5m') -> dict:
        """
        Get all ML signals for a symbol
        
        Returns:
        {
            'timestamp': datetime,
            'symbol': str,
            'price_prediction': {
                'predicted_direction': 'up'|'down'|'sideways',
                'up_probability': float,
                'down_probability': float,
                'sideways_probability': float
            },
            'patterns': {
                'pattern_name': {
                    'detected': bool,
                    'confidence': float,
                    'direction': 'bullish'|'bearish'|'neutral'
                }
            },
            'sentiment': {
                'overall': float,
                'positive_ratio': float,
                'sample_size': int
            },
            'anomalies': [
                {
                    'type': str,
                    'score': float,
                    'timestamp': str
                }
            ],
            'recommendation': {
                'action': 'BUY'|'SELL'|'HOLD',
                'strength': float,
                'reasons': [str]
            },
            'ml_confidence': float
        }
        """
```

### Pattern Types

1. **head_shoulders** - Head and shoulders reversal pattern
2. **double_top_bottom** - Double top/bottom reversal
3. **triangles** - Ascending/descending/symmetrical triangles
4. **flag_pennant** - Continuation patterns
5. **cup_handle** - Cup and handle bullish pattern
6. **wedges** - Rising/falling wedge patterns
7. **support_resistance** - Key price levels
8. **channel_breakout** - Channel break signals

## Troubleshooting

### Common Issues

#### 1. "Model not trained" Error
```bash
# Solution: Train the models first
python src/ml_poc/training/train_models.py --symbol BTC/USDT --days 90
```

#### 2. TensorFlow Import Error
```bash
# Solution: Install TensorFlow CPU version
pip install tensorflow==2.13.0 --upgrade
```

#### 3. Insufficient Data for Training
```bash
# Solution: Download more historical data
python main.py download --symbol BTC/USDT --days 90
```

#### 4. High Memory Usage
```python
# Solution: Reduce batch size in training
# Edit src/ml_poc/models/price_prediction.py
batch_size = 16  # Reduce from 32
```

#### 5. Slow Inference
```python
# Solution: Disable certain models
ml = MLTradingIntegration()
# Only use price prediction
ml.pattern_recognizer = None  # Disable patterns
ml.anomaly_detector = None    # Disable anomalies
```

### Performance Tips

1. **Use SSD Storage** - Faster model loading
2. **Close Other Apps** - Free up RAM for training
3. **Train Overnight** - Long training won't interrupt work
4. **Use Google Colab** - Free GPU for faster training
5. **Cache Predictions** - Reduce redundant calculations

### Getting Help

1. Check logs in `logs/` directory
2. Run tests: `python src/ml_poc/tests/test_ml_models.py`
3. Review model configs in `models/*/model_config.pkl`
4. Check data quality with `python main.py analyze`

## Next Steps

After successful ML integration:

1. **Fine-tune Models** - Adjust hyperparameters for better accuracy
2. **Add More Data** - Include order book, on-chain metrics
3. **Ensemble Methods** - Combine multiple ML models
4. **Custom Indicators** - Create domain-specific features
5. **Cloud Scaling** - Move to GPU infrastructure when ready

---

For more details, see the [ML POC README](../../src/ml_poc/README.md)