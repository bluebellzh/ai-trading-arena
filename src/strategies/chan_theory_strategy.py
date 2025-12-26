"""
Chan Theory Trading Strategy
缠论交易策略实现

Implements Chan Theory (缠论) concepts including:
- Fractal identification (分型识别)
- Bi/Stroke identification (笔识别)
- Central hub detection (中枢识别)
- Divergence detection (背驰检测)
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import numpy as np
from collections import deque

from src.database.schema import Database
from src.data_collection.social_sentiment import SocialSentimentAnalyzer
from src.utils.redis_manager import redis_manager
import config


class ChanTheoryStrategy:
    """Chan Theory strategy implementation"""
    
    def __init__(self):
        self.db = Database()
        self.logger = logging.getLogger(__name__)
        self.name = "ChanTheory"
        self.description = "Chan Theory (缠论) based trading strategy"
        
        # Strategy parameters
        self.short_ma = 5
        self.long_ma = 20
        self.macd_fast = 12
        self.macd_slow = 26
        self.macd_signal = 9
        self.fractal_lookback = 5
        self.divergence_lookback = 30
        self.min_bi_bars = 5
        self.zhongshu_overlap = 0.5
        
        # Caches
        self.fractal_cache = {}
        self.divergence_cache = {}
        self.bi_cache = {}
        
    def _calculate_fractals(self, highs: np.ndarray, lows: np.ndarray) -> Tuple[List[int], List[int]]:
        """
        Identify fractal patterns in price data
        
        Args:
            highs: Array of high prices
            lows: Array of low prices
            
        Returns:
            Tuple of (top_fractal_indices, bottom_fractal_indices)
        """
        top_fractals = []
        bottom_fractals = []
        
        # Need at least 5 bars for fractal identification
        if len(highs) < 5:
            return top_fractals, bottom_fractals
        
        for i in range(2, len(highs) - 2):
            # Top fractal: middle high > surrounding highs
            if (highs[i] > highs[i-1] and highs[i] > highs[i-2] and
                highs[i] > highs[i+1] and highs[i] > highs[i+2]):
                top_fractals.append(i)
            
            # Bottom fractal: middle low < surrounding lows
            if (lows[i] < lows[i-1] and lows[i] < lows[i-2] and
                lows[i] < lows[i+1] and lows[i] < lows[i+2]):
                bottom_fractals.append(i)
        
        return top_fractals, bottom_fractals
    
    def _calculate_macd(self, closes: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Calculate MACD indicator
        
        Args:
            closes: Array of closing prices
            
        Returns:
            Tuple of (macd_line, signal_line, histogram)
        """
        if len(closes) < self.macd_slow:
            return np.array([]), np.array([]), np.array([])
        
        # Calculate exponential moving averages
        ema_fast = self._ema(closes, self.macd_fast)
        ema_slow = self._ema(closes, self.macd_slow)
        
        # MACD line
        macd_line = ema_fast - ema_slow
        
        # Signal line
        signal_line = self._ema(macd_line, self.macd_signal)
        
        # Histogram
        histogram = macd_line - signal_line
        
        return macd_line, signal_line, histogram
    
    def _ema(self, data: np.ndarray, period: int) -> np.ndarray:
        """Calculate exponential moving average"""
        if len(data) < period:
            return np.array([])
        
        alpha = 2 / (period + 1)
        ema = np.zeros_like(data)
        ema[period-1] = np.mean(data[:period])
        
        for i in range(period, len(data)):
            ema[i] = alpha * data[i] + (1 - alpha) * ema[i-1]
        
        return ema[period-1:]
    
    def _detect_divergence(self, price_highs: np.ndarray, price_lows: np.ndarray,
                          macd_hist: np.ndarray, top_fractals: List[int], 
                          bottom_fractals: List[int]) -> Tuple[bool, bool]:
        """
        Detect MACD divergence patterns
        
        Args:
            price_highs: Array of high prices
            price_lows: Array of low prices
            macd_hist: MACD histogram values
            top_fractals: Indices of top fractals
            bottom_fractals: Indices of bottom fractals
            
        Returns:
            Tuple of (top_divergence, bottom_divergence)
        """
        top_divergence = False
        bottom_divergence = False
        
        # Need at least 2 fractals for divergence
        if len(macd_hist) == 0:
            return top_divergence, bottom_divergence
        
        # Check top divergence (bearish)
        if len(top_fractals) >= 2:
            # Get last two top fractals within lookback period
            recent_tops = [f for f in top_fractals if f < len(price_highs) and f < len(macd_hist)]
            if len(recent_tops) >= 2:
                curr_idx = recent_tops[-1]
                prev_idx = recent_tops[-2]
                
                if curr_idx - prev_idx <= self.divergence_lookback:
                    # Price makes higher high, but MACD makes lower high
                    if (price_highs[curr_idx] > price_highs[prev_idx] and
                        macd_hist[curr_idx] < macd_hist[prev_idx]):
                        top_divergence = True
        
        # Check bottom divergence (bullish)
        if len(bottom_fractals) >= 2:
            # Get last two bottom fractals within lookback period
            recent_bottoms = [f for f in bottom_fractals if f < len(price_lows) and f < len(macd_hist)]
            if len(recent_bottoms) >= 2:
                curr_idx = recent_bottoms[-1]
                prev_idx = recent_bottoms[-2]
                
                if curr_idx - prev_idx <= self.divergence_lookback:
                    # Price makes lower low, but MACD makes higher low
                    if (price_lows[curr_idx] < price_lows[prev_idx] and
                        macd_hist[curr_idx] > macd_hist[prev_idx]):
                        bottom_divergence = True
        
        return top_divergence, bottom_divergence
    
    def _identify_bi(self, highs: np.ndarray, lows: np.ndarray, 
                     top_fractals: List[int], bottom_fractals: List[int]) -> List[Dict]:
        """
        Identify Bi (笔) - strokes connecting fractals
        
        Args:
            highs: Array of high prices
            lows: Array of low prices
            top_fractals: Indices of top fractals
            bottom_fractals: Indices of bottom fractals
            
        Returns:
            List of bi/stroke dictionaries
        """
        bi_list = []
        
        # Combine and sort fractals by index
        all_fractals = []
        for idx in top_fractals:
            all_fractals.append({'index': idx, 'type': 'top', 'price': highs[idx]})
        for idx in bottom_fractals:
            all_fractals.append({'index': idx, 'type': 'bottom', 'price': lows[idx]})
        
        all_fractals.sort(key=lambda x: x['index'])
        
        # Connect fractals to form bi
        last_fractal = None
        for fractal in all_fractals:
            if last_fractal is not None:
                # Only connect if alternating types and minimum bars
                if (fractal['type'] != last_fractal['type'] and 
                    fractal['index'] - last_fractal['index'] >= self.min_bi_bars):
                    bi_list.append({
                        'start_index': last_fractal['index'],
                        'end_index': fractal['index'],
                        'start_price': last_fractal['price'],
                        'end_price': fractal['price'],
                        'direction': 'up' if fractal['type'] == 'top' else 'down',
                        'length': fractal['index'] - last_fractal['index']
                    })
                    last_fractal = fractal
            else:
                last_fractal = fractal
        
        return bi_list
    
    def calculate_momentum_score(self, symbol: str, exchange: str) -> Optional[Dict]:
        """Calculate Chan Theory trading signal"""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Fetch recent market data
                cursor.execute("""
                    SELECT timestamp, open, high, low, close, volume
                    FROM market_data
                    WHERE symbol = ? AND exchange = ?
                    ORDER BY timestamp DESC
                    LIMIT 100
                """, (symbol, exchange))
                
                data = cursor.fetchall()
                if len(data) < 50:  # Need sufficient data
                    return None
                
                # Convert to numpy arrays (reverse to chronological order)
                timestamps = np.array([row[0] for row in reversed(data)])
                opens = np.array([row[1] for row in reversed(data)])
                highs = np.array([row[2] for row in reversed(data)])
                lows = np.array([row[3] for row in reversed(data)])
                closes = np.array([row[4] for row in reversed(data)])
                volumes = np.array([row[5] for row in reversed(data)])
                
                # Calculate moving averages
                sma_short = np.convolve(closes, np.ones(self.short_ma)/self.short_ma, mode='valid')
                sma_long = np.convolve(closes, np.ones(self.long_ma)/self.long_ma, mode='valid')
                
                # Calculate MACD
                macd_line, signal_line, macd_hist = self._calculate_macd(closes)
                
                # Identify fractals
                top_fractals, bottom_fractals = self._calculate_fractals(highs, lows)
                
                # Detect divergence
                if len(macd_hist) > 0:
                    top_div, bottom_div = self._detect_divergence(
                        highs, lows, macd_hist, top_fractals, bottom_fractals
                    )
                else:
                    top_div, bottom_div = False, False
                
                # Identify bi/strokes
                bi_list = self._identify_bi(highs, lows, top_fractals, bottom_fractals)
                
                # Generate signals based on Chan Theory rules
                current_price = closes[-1]
                signal_score = 0
                signal_reasons = []
                
                # 1. Bottom fractal in uptrend (第一类买点)
                if (len(bottom_fractals) > 0 and 
                    bottom_fractals[-1] >= len(closes) - 3 and
                    len(sma_short) > 0 and len(sma_long) > 0 and
                    sma_short[-1] > sma_long[-1]):
                    signal_score += 0.3
                    signal_reasons.append("bottom_fractal_uptrend")
                
                # 2. Bottom divergence (底背驰)
                if bottom_div:
                    signal_score += 0.4
                    signal_reasons.append("bottom_divergence")
                
                # 3. MA golden cross (均线金叉)
                if (len(sma_short) >= 2 and len(sma_long) >= 2 and
                    sma_short[-1] > sma_long[-1] and 
                    sma_short[-2] <= sma_long[-2]):
                    signal_score += 0.2
                    signal_reasons.append("ma_golden_cross")
                
                # 4. Bi completion (笔完成)
                if len(bi_list) > 0:
                    last_bi = bi_list[-1]
                    if (last_bi['direction'] == 'down' and 
                        last_bi['end_index'] >= len(closes) - 5):
                        signal_score += 0.2
                        signal_reasons.append("down_bi_completion")
                
                # 5. Volume confirmation
                avg_volume = np.mean(volumes[-20:])
                if volumes[-1] > avg_volume * 1.2:
                    signal_score += 0.1
                    signal_reasons.append("volume_spike")
                
                # Check for sell signals (reduce score)
                # Top fractal in downtrend
                if (len(top_fractals) > 0 and 
                    top_fractals[-1] >= len(closes) - 3 and
                    len(sma_short) > 0 and len(sma_long) > 0 and
                    sma_short[-1] < sma_long[-1]):
                    signal_score -= 0.3
                    signal_reasons.append("top_fractal_downtrend")
                
                # Top divergence
                if top_div:
                    signal_score -= 0.4
                    signal_reasons.append("top_divergence")
                
                # Normalize score
                signal_score = max(0, min(1, signal_score))
                
                # Only return signal if score is significant
                if signal_score < 0.5:
                    return None
                
                # Get social sentiment
                sentiment = SocialSentimentAnalyzer().get_combined_sentiment(symbol)
                social_score = sentiment.get('social_score', 0.5)
                
                # Boost score with positive sentiment
                if social_score > 0.6:
                    signal_score *= 1.1
                elif social_score < 0.4:
                    signal_score *= 0.9
                
                # Calculate dynamic stop loss and take profit
                recent_volatility = np.std(closes[-20:]) / current_price
                stop_loss = current_price * (1 - max(0.012, min(0.02, recent_volatility * 2)))
                take_profit = current_price * (1 + max(0.025, min(0.04, recent_volatility * 4)))
                
                return {
                    'symbol': symbol,
                    'exchange': exchange,
                    'score': signal_score,
                    'confidence': signal_score,
                    'price': current_price,
                    'signal_type': 'chan_theory',
                    'signal_reasons': signal_reasons,
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'fractals': {
                        'top_count': len(top_fractals),
                        'bottom_count': len(bottom_fractals),
                        'last_top': top_fractals[-1] if top_fractals else None,
                        'last_bottom': bottom_fractals[-1] if bottom_fractals else None
                    },
                    'divergence': {
                        'top': top_div,
                        'bottom': bottom_div
                    },
                    'bi_count': len(bi_list),
                    'ma_trend': 'up' if len(sma_short) > 0 and len(sma_long) > 0 and sma_short[-1] > sma_long[-1] else 'down',
                    'volume_ratio': volumes[-1] / avg_volume if avg_volume > 0 else 1,
                    'social_sentiment': social_score,
                    'timestamp': datetime.now()
                }
                
        except Exception as e:
            self.logger.error(f"Chan Theory calculation error for {symbol}: {e}")
            return None
    
    def validate_signal(self, signal: Dict) -> bool:
        """Validate Chan Theory signal quality"""
        if not signal:
            return False
        
        # Must have minimum score
        if signal.get('score', 0) < 0.6:
            return False
        
        # Must have clear signal reasons
        reasons = signal.get('signal_reasons', [])
        if len(reasons) < 2:
            return False
        
        # Strong signals should have either divergence or fractal+trend
        strong_signals = ['bottom_divergence', 'bottom_fractal_uptrend', 'down_bi_completion']
        if not any(r in reasons for r in strong_signals):
            return False
        
        # Avoid conflicting signals
        if 'top_divergence' in reasons and 'bottom_divergence' in reasons:
            return False
        
        return True
    
    def calculate_position_size(self, signal: Dict, portfolio_value: float) -> float:
        """Calculate position size based on signal strength"""
        base_size = portfolio_value * 0.1  # 10% base position
        
        # Adjust based on signal score
        score = signal.get('score', 0.5)
        if score > 0.8:
            size_multiplier = 1.5
        elif score > 0.7:
            size_multiplier = 1.2
        else:
            size_multiplier = 1.0
        
        # Adjust based on signal reasons
        reasons = signal.get('signal_reasons', [])
        if 'bottom_divergence' in reasons:
            size_multiplier *= 1.2
        if 'volume_spike' in reasons:
            size_multiplier *= 1.1
        
        # Cap maximum position size
        return min(base_size * size_multiplier, portfolio_value * 0.2)
    
    def get_exit_conditions(self, signal: Dict) -> Dict:
        """Get exit conditions for Chan Theory signal"""
        return {
            'stop_loss': signal.get('stop_loss', signal['price'] * 0.98),
            'take_profit': signal.get('take_profit', signal['price'] * 1.025),
            'trailing_stop': 0.015,  # 1.5% trailing stop
            'time_limit': 24 * 7,    # 7 days maximum hold
            'exit_on_signal': True   # Exit on opposite signal
        }