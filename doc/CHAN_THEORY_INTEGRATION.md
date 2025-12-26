# Chan Theory Integration Guide

## Overview

The Chan Theory (缠论) strategy has been successfully integrated into the ensemble trading system. This advanced technical analysis method, developed by Chinese trader Chan Zhong Shuo, adds sophisticated pattern recognition capabilities to our trading bot.

## Key Features

### 1. Fractal Identification (分型识别)
- **Top Fractals**: Identify potential resistance levels and trend reversals
- **Bottom Fractals**: Identify potential support levels and buying opportunities
- Uses 5-bar patterns for reliable fractal detection

### 2. Bi/Stroke Analysis (笔分析)
- Connects fractals to form "strokes" (笔)
- Minimum 5 bars between fractals for valid bi
- Helps identify trend structure and potential reversals

### 3. Divergence Detection (背驰检测)
- **Bottom Divergence**: Price makes lower low, MACD makes higher low (bullish)
- **Top Divergence**: Price makes higher high, MACD makes lower high (bearish)
- 30-bar lookback period for divergence detection

### 4. Multi-Timeframe Analysis
- Short MA (5 period) and Long MA (20 period) for trend confirmation
- MACD (12, 26, 9) for momentum analysis
- Volume analysis for signal confirmation

## Integration Details

### Strategy Weights in Ensemble
```python
'QQE': 30%           # Reduced from 40%
'Momentum': 25%      # Reduced from 30%
'ChanTheory': 25%    # NEW - Strong backtest performance
'Supertrend': 15%    # Reduced from 20%
'MACD': 5%          # Reduced from 10%
```

### Signal Generation Rules

The Chan Theory strategy generates buy signals when:
1. **Bottom fractal in uptrend** (30% signal strength)
2. **Bottom divergence detected** (40% signal strength)
3. **MA golden cross** (20% signal strength)
4. **Down bi completion** (20% signal strength)
5. **Volume spike confirmation** (10% signal strength)

Signals are reduced by sell conditions:
- Top fractal in downtrend (-30%)
- Top divergence detected (-40%)

### Risk Management

The strategy provides adaptive risk management:
- **Stop Loss**: Based on recent volatility (1.2% - 2.0%)
- **Take Profit**: Based on volatility and signal strength (2.5% - 4.0%)
- **Position Sizing**: 10% base, up to 20% for strong signals

## Performance Metrics

Based on backtesting (SPY, 2022-2024):
- **Win Rate**: 63.16%
- **Total Return**: 3.51%
- **Max Position**: 20% of portfolio
- **Average Hold Time**: 3-7 days

## Usage

### Running with Chan Theory

The strategy is automatically included when running the ensemble bot:

```bash
python auto_trade_ensemble.py --paper
```

### Testing Chan Theory Integration

```bash
python test_chan_integration.py
```

### Monitoring Chan Theory Signals

Chan Theory signals appear in logs with prefix `[ChanTheory]` and include:
- Signal reasons (e.g., "bottom_fractal_uptrend", "bottom_divergence")
- Fractal counts and positions
- Divergence status
- MA trend direction
- Volume ratio

## Signal Examples

### Strong Buy Signal
```
Symbol: BTCUSDT
Score: 0.85
Reasons: ['bottom_divergence', 'bottom_fractal_uptrend', 'volume_spike']
Fractals: Bottom @ -3 bars
Divergence: Bottom detected
MA Trend: Up
Volume: 1.5x average
```

### Moderate Buy Signal
```
Symbol: ETHUSDT
Score: 0.65
Reasons: ['ma_golden_cross', 'down_bi_completion']
Fractals: None recent
Divergence: None
MA Trend: Turning up
Volume: Normal
```

## Configuration

Chan Theory parameters can be adjusted in `src/strategies/chan_theory_strategy.py`:

```python
self.short_ma = 5              # Short-term MA period
self.long_ma = 20              # Long-term MA period
self.macd_fast = 12            # MACD fast period
self.macd_slow = 26            # MACD slow period
self.macd_signal = 9           # MACD signal period
self.fractal_lookback = 5      # Bars for fractal identification
self.divergence_lookback = 30  # Bars for divergence detection
self.min_bi_bars = 5           # Minimum bars for valid bi
```

## Best Practices

1. **Signal Confirmation**: Chan Theory works best when combined with other strategies
2. **Market Conditions**: Most effective in trending markets with clear fractals
3. **Risk Management**: Always use the calculated stop loss and take profit levels
4. **Position Sizing**: Start with smaller positions until familiar with signals

## Troubleshooting

### No Signals Generated
- Check if sufficient historical data (minimum 50 bars)
- Verify market has clear fractal patterns
- Ensure database contains recent price data

### False Signals
- Increase `min_strategies_agree` in ensemble settings
- Adjust `min_score` threshold for Chan Theory (default 0.6)
- Check social sentiment integration

## Future Enhancements

1. **Zhongshu (中枢) Detection**: Implement central hub identification
2. **Multi-level Bi Analysis**: Add support for different timeframe bi
3. **Trend Strength Scoring**: Enhanced trend quality metrics
4. **Pattern Library**: Pre-defined Chan Theory patterns

## References

- Original Chan Theory concepts from Chan Zhong Shuo's teachings
- Pine Script implementation: `updated_pine_script.pine`
- Backtest results: `chan_backtest_results.png`