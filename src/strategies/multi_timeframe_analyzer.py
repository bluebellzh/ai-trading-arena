import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import asyncio
from concurrent.futures import ThreadPoolExecutor

from ..monitoring.enhanced_logger import get_enhanced_logger, log_performance, log_error
from ..utils.indicators import calculate_qqe, calculate_rsi, calculate_macd, calculate_supertrend
from ..data_collection.exchange_connector import ExchangeConnector

class TimeFrame(Enum):
    """Supported timeframes"""
    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    M30 = "30m"
    H1 = "1h"
    H4 = "4h"
    D1 = "1d"

@dataclass
class TimeFrameSignal:
    """Signal from a specific timeframe"""
    timeframe: TimeFrame
    signal_type: str  # 'buy', 'sell', 'neutral'
    strength: float   # 0.0 to 1.0
    indicators: Dict[str, Any]
    timestamp: datetime
    confidence: float

@dataclass
class MultiTimeFrameAnalysis:
    """Complete multi-timeframe analysis result"""
    symbol: str
    signals: Dict[TimeFrame, TimeFrameSignal]
    overall_signal: str
    overall_strength: float
    overall_confidence: float
    trend_alignment: float
    momentum_score: float
    volatility_adjusted_signal: str
    risk_level: str
    recommendation: str
    timestamp: datetime

class MultiTimeFrameAnalyzer:
    """Advanced multi-timeframe technical analysis system"""
    
    def __init__(self):
        self.logger = get_enhanced_logger()
        self.exchange_connector = ExchangeConnector()
        
        # Timeframe configuration
        self.timeframes = [
            TimeFrame.M5,   # Short-term momentum
            TimeFrame.M15,  # Entry timing
            TimeFrame.H1,   # Medium-term trend
            TimeFrame.H4,   # Primary trend
            TimeFrame.D1    # Long-term direction
        ]
        
        # Timeframe weights for signal aggregation
        self.timeframe_weights = {
            TimeFrame.M5: 0.10,   # 10% - Timing
            TimeFrame.M15: 0.15,  # 15% - Entry confirmation
            TimeFrame.M30: 0.20,  # 20% - Short-term trend
            TimeFrame.H1: 0.25,   # 25% - Medium-term trend
            TimeFrame.H4: 0.30,   # 30% - Primary trend
            TimeFrame.D1: 0.35    # 35% - Long-term direction
        }
        
        # Strategy configurations for each timeframe
        self.strategy_configs = {
            TimeFrame.M5: {
                'qqe_period': 14,
                'qqe_smoothing': 5,
                'rsi_period': 14,
                'macd_fast': 12,
                'macd_slow': 26,
                'macd_signal': 9
            },
            TimeFrame.M15: {
                'qqe_period': 14,
                'qqe_smoothing': 5,
                'rsi_period': 14,
                'macd_fast': 12,
                'macd_slow': 26,
                'macd_signal': 9
            },
            TimeFrame.H1: {
                'qqe_period': 14,
                'qqe_smoothing': 5,
                'rsi_period': 21,
                'macd_fast': 12,
                'macd_slow': 26,
                'macd_signal': 9
            },
            TimeFrame.H4: {
                'qqe_period': 14,
                'qqe_smoothing': 5,
                'rsi_period': 21,
                'macd_fast': 12,
                'macd_slow': 26,
                'macd_signal': 9
            },
            TimeFrame.D1: {
                'qqe_period': 14,
                'qqe_smoothing': 5,
                'rsi_period': 21,
                'macd_fast': 12,
                'macd_slow': 26,
                'macd_signal': 9
            }
        }
        
        # Cache for historical data
        self._data_cache = {}
        self._cache_expiry = {}
        
    async def analyze_multi_timeframe(self, 
                                    symbol: str,
                                    timeframes: Optional[List[TimeFrame]] = None) -> MultiTimeFrameAnalysis:
        """Perform comprehensive multi-timeframe analysis"""
        try:
            if timeframes is None:
                timeframes = self.timeframes
                
            # Fetch data for all timeframes in parallel
            timeframe_data = await self._fetch_multi_timeframe_data(symbol, timeframes)
            
            # Analyze each timeframe in parallel
            with ThreadPoolExecutor(max_workers=len(timeframes)) as executor:
                analysis_tasks = []
                
                for timeframe in timeframes:
                    if timeframe in timeframe_data and timeframe_data[timeframe] is not None:
                        task = asyncio.get_event_loop().run_in_executor(
                            executor,
                            self._analyze_single_timeframe,
                            symbol, timeframe, timeframe_data[timeframe]
                        )
                        analysis_tasks.append((timeframe, task))
                        
                # Wait for all analyses to complete
                signals = {}
                for timeframe, task in analysis_tasks:
                    try:
                        signal = await task
                        signals[timeframe] = signal
                    except Exception as e:
                        log_error('TIMEFRAME_ANALYSIS_ERROR', f"Failed to analyze {timeframe.value} for {symbol}: {e}", e)
                        
            # Aggregate signals across timeframes
            analysis_result = self._aggregate_timeframe_signals(symbol, signals)
            
            log_performance(
                'multi_timeframe_analysis_completed',
                len(signals),
                unit='timeframes',
                symbol=symbol,
                overall_signal=analysis_result.overall_signal,
                confidence=analysis_result.overall_confidence
            )
            
            return analysis_result
            
        except Exception as e:
            log_error('MULTI_TIMEFRAME_ANALYSIS_ERROR', f"Multi-timeframe analysis failed for {symbol}: {e}", e)
            
            # Return neutral analysis on error
            return MultiTimeFrameAnalysis(
                symbol=symbol,
                signals={},
                overall_signal='neutral',
                overall_strength=0.0,
                overall_confidence=0.0,
                trend_alignment=0.0,
                momentum_score=0.0,
                volatility_adjusted_signal='neutral',
                risk_level='high',
                recommendation='Unable to analyze - insufficient data',
                timestamp=datetime.now()
            )
            
    async def _fetch_multi_timeframe_data(self, 
                                        symbol: str, 
                                        timeframes: List[TimeFrame]) -> Dict[TimeFrame, Optional[pd.DataFrame]]:
        """Fetch data for multiple timeframes in parallel"""
        data_tasks = []
        
        # Create async tasks for each timeframe
        for timeframe in timeframes:
            task = self._fetch_timeframe_data(symbol, timeframe)
            data_tasks.append((timeframe, task))
            
        # Wait for all data fetches to complete
        timeframe_data = {}
        for timeframe, task in data_tasks:
            try:
                data = await task
                timeframe_data[timeframe] = data
            except Exception as e:
                log_error('TIMEFRAME_DATA_ERROR', f"Failed to fetch {timeframe.value} data for {symbol}: {e}", e)
                timeframe_data[timeframe] = None
                
        return timeframe_data
        
    async def _fetch_timeframe_data(self, 
                                  symbol: str, 
                                  timeframe: TimeFrame,
                                  limit: int = 100) -> Optional[pd.DataFrame]:
        """Fetch OHLCV data for specific timeframe"""
        try:
            # Check cache first
            cache_key = f"{symbol}_{timeframe.value}"
            current_time = datetime.now()
            
            if (cache_key in self._data_cache and 
                cache_key in self._cache_expiry and
                current_time < self._cache_expiry[cache_key]):
                return self._data_cache[cache_key]
                
            # Fetch fresh data
            ohlcv_data = await asyncio.get_event_loop().run_in_executor(
                None,
                self.exchange_connector.fetch_ohlcv,
                symbol, timeframe.value, limit
            )
            
            if ohlcv_data is None or len(ohlcv_data) < 20:
                return None
                
            # Convert to DataFrame
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            # Cache the data
            cache_duration = self._get_cache_duration(timeframe)
            self._data_cache[cache_key] = df
            self._cache_expiry[cache_key] = current_time + cache_duration
            
            return df
            
        except Exception as e:
            log_error('DATA_FETCH_ERROR', f"Failed to fetch {timeframe.value} data for {symbol}: {e}", e)
            return None
            
    def _get_cache_duration(self, timeframe: TimeFrame) -> timedelta:
        """Get appropriate cache duration for timeframe"""
        durations = {
            TimeFrame.M1: timedelta(minutes=1),
            TimeFrame.M5: timedelta(minutes=2),
            TimeFrame.M15: timedelta(minutes=5),
            TimeFrame.M30: timedelta(minutes=10),
            TimeFrame.H1: timedelta(minutes=15),
            TimeFrame.H4: timedelta(hours=1),
            TimeFrame.D1: timedelta(hours=4)
        }
        return durations.get(timeframe, timedelta(minutes=5))
        
    def _analyze_single_timeframe(self, 
                                symbol: str,
                                timeframe: TimeFrame, 
                                data: pd.DataFrame) -> TimeFrameSignal:
        """Analyze single timeframe and generate signal"""
        try:
            config = self.strategy_configs[timeframe]
            indicators = {}
            
            # Calculate QQE
            qqe_value, qqe_signal = calculate_qqe(
                data, 
                config['qqe_period'], 
                config['qqe_smoothing']
            )
            indicators['qqe'] = {
                'value': qqe_value,
                'signal': qqe_signal,
                'trend': 'bullish' if qqe_value > 50 else 'bearish'
            }
            
            # Calculate RSI
            rsi = calculate_rsi(data, config['rsi_period'])
            indicators['rsi'] = {
                'value': rsi,
                'oversold': rsi < 30,
                'overbought': rsi > 70,
                'trend': 'bullish' if rsi > 50 else 'bearish'
            }
            
            # Calculate MACD
            macd_line, macd_signal, macd_histogram = calculate_macd(
                data, 
                config['macd_fast'], 
                config['macd_slow'], 
                config['macd_signal']
            )
            indicators['macd'] = {
                'line': macd_line,
                'signal': macd_signal,
                'histogram': macd_histogram,
                'bullish_crossover': macd_line > macd_signal,
                'trend': 'bullish' if macd_histogram > 0 else 'bearish'
            }
            
            # Calculate Supertrend
            supertrend_value, supertrend_signal = calculate_supertrend(data)
            indicators['supertrend'] = {
                'value': supertrend_value,
                'signal': supertrend_signal,
                'trend': 'bullish' if supertrend_signal == 1 else 'bearish'
            }
            
            # Calculate price action indicators
            indicators['price_action'] = self._analyze_price_action(data)
            
            # Calculate volume indicators
            indicators['volume'] = self._analyze_volume(data)
            
            # Generate signal and strength
            signal_type, strength, confidence = self._generate_timeframe_signal(indicators, timeframe)
            
            return TimeFrameSignal(
                timeframe=timeframe,
                signal_type=signal_type,
                strength=strength,
                indicators=indicators,
                timestamp=datetime.now(),
                confidence=confidence
            )
            
        except Exception as e:
            log_error('SINGLE_TIMEFRAME_ERROR', f"Single timeframe analysis failed for {symbol} {timeframe.value}: {e}", e)
            
            # Return neutral signal on error
            return TimeFrameSignal(
                timeframe=timeframe,
                signal_type='neutral',
                strength=0.0,
                indicators={},
                timestamp=datetime.now(),
                confidence=0.0
            )
            
    def _analyze_price_action(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Analyze price action patterns"""
        try:
            latest = data.iloc[-1]
            prev = data.iloc[-2] if len(data) > 1 else latest
            
            # Candle analysis
            body_size = abs(latest['close'] - latest['open'])
            candle_range = latest['high'] - latest['low']
            body_ratio = body_size / candle_range if candle_range > 0 else 0
            
            # Recent price movement
            price_change = (latest['close'] - prev['close']) / prev['close'] if prev['close'] > 0 else 0
            
            # Support/Resistance levels (simplified)
            recent_highs = data['high'].rolling(window=10).max()
            recent_lows = data['low'].rolling(window=10).min()
            
            return {
                'body_ratio': body_ratio,
                'price_change': price_change,
                'bullish_candle': latest['close'] > latest['open'],
                'strong_candle': body_ratio > 0.7,
                'near_resistance': latest['close'] / recent_highs.iloc[-1] > 0.95,
                'near_support': latest['close'] / recent_lows.iloc[-1] < 1.05,
                'momentum': 'bullish' if price_change > 0.01 else 'bearish' if price_change < -0.01 else 'neutral'
            }
            
        except Exception:
            return {'momentum': 'neutral'}
            
    def _analyze_volume(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Analyze volume indicators"""
        try:
            if 'volume' not in data.columns:
                return {'trend': 'neutral'}
                
            latest_volume = data['volume'].iloc[-1]
            avg_volume = data['volume'].rolling(window=20).mean().iloc[-1]
            volume_ratio = latest_volume / avg_volume if avg_volume > 0 else 1
            
            # Volume trend
            recent_volume_trend = data['volume'].rolling(window=5).mean().iloc[-1] / data['volume'].rolling(window=20).mean().iloc[-1]
            
            return {
                'volume_ratio': volume_ratio,
                'high_volume': volume_ratio > 1.5,
                'volume_trend': 'increasing' if recent_volume_trend > 1.1 else 'decreasing' if recent_volume_trend < 0.9 else 'stable',
                'volume_confirmation': volume_ratio > 1.2  # Volume confirms price movement
            }
            
        except Exception:
            return {'trend': 'neutral'}
            
    def _generate_timeframe_signal(self, 
                                 indicators: Dict[str, Any],
                                 timeframe: TimeFrame) -> Tuple[str, float, float]:
        """Generate signal, strength, and confidence for timeframe"""
        try:
            bullish_signals = 0
            bearish_signals = 0
            total_signals = 0
            signal_strength = 0.0
            
            # QQE Analysis
            if 'qqe' in indicators:
                qqe = indicators['qqe']
                total_signals += 1
                if qqe['signal'] == 1:  # Bullish QQE
                    bullish_signals += 1
                    signal_strength += 0.3
                elif qqe['signal'] == -1:  # Bearish QQE
                    bearish_signals += 1
                    signal_strength += 0.3
                    
            # RSI Analysis
            if 'rsi' in indicators:
                rsi = indicators['rsi']
                total_signals += 1
                if rsi['value'] < 30:  # Oversold - potential buy
                    bullish_signals += 1
                    signal_strength += 0.2
                elif rsi['value'] > 70:  # Overbought - potential sell
                    bearish_signals += 1
                    signal_strength += 0.2
                elif rsi['value'] > 50:  # Above midline - bullish bias
                    bullish_signals += 0.5
                    signal_strength += 0.1
                else:  # Below midline - bearish bias
                    bearish_signals += 0.5
                    signal_strength += 0.1
                    
            # MACD Analysis
            if 'macd' in indicators:
                macd = indicators['macd']
                total_signals += 1
                if macd['bullish_crossover'] and macd['histogram'] > 0:
                    bullish_signals += 1
                    signal_strength += 0.25
                elif not macd['bullish_crossover'] and macd['histogram'] < 0:
                    bearish_signals += 1
                    signal_strength += 0.25
                    
            # Supertrend Analysis
            if 'supertrend' in indicators:
                supertrend = indicators['supertrend']
                total_signals += 1
                if supertrend['signal'] == 1:  # Bullish
                    bullish_signals += 1
                    signal_strength += 0.25
                elif supertrend['signal'] == -1:  # Bearish
                    bearish_signals += 1
                    signal_strength += 0.25
                    
            # Price Action Analysis
            if 'price_action' in indicators:
                pa = indicators['price_action']
                total_signals += 1
                if pa['momentum'] == 'bullish' and pa.get('strong_candle', False):
                    bullish_signals += 1
                    signal_strength += 0.2
                elif pa['momentum'] == 'bearish' and pa.get('strong_candle', False):
                    bearish_signals += 1
                    signal_strength += 0.2
                    
            # Volume Confirmation
            volume_multiplier = 1.0
            if 'volume' in indicators:
                volume = indicators['volume']
                if volume.get('volume_confirmation', False):
                    volume_multiplier = 1.2  # Boost signal strength with volume confirmation
                    
            # Determine overall signal
            if total_signals == 0:
                return 'neutral', 0.0, 0.0
                
            bullish_ratio = bullish_signals / total_signals
            bearish_ratio = bearish_signals / total_signals
            
            if bullish_ratio > 0.6:
                signal_type = 'buy'
                strength = bullish_ratio * volume_multiplier
            elif bearish_ratio > 0.6:
                signal_type = 'sell'
                strength = bearish_ratio * volume_multiplier
            else:
                signal_type = 'neutral'
                strength = 0.5
                
            # Calculate confidence based on signal agreement
            confidence = max(bullish_ratio, bearish_ratio)
            
            # Adjust for timeframe importance
            timeframe_boost = self.timeframe_weights.get(timeframe, 0.2)
            confidence *= (1 + timeframe_boost)
            
            return signal_type, min(strength, 1.0), min(confidence, 1.0)
            
        except Exception as e:
            log_error('SIGNAL_GENERATION_ERROR', f"Signal generation failed for {timeframe.value}: {e}", e)
            return 'neutral', 0.0, 0.0
            
    def _aggregate_timeframe_signals(self, 
                                   symbol: str,
                                   signals: Dict[TimeFrame, TimeFrameSignal]) -> MultiTimeFrameAnalysis:
        """Aggregate signals from multiple timeframes"""
        try:
            if not signals:
                return MultiTimeFrameAnalysis(
                    symbol=symbol,
                    signals={},
                    overall_signal='neutral',
                    overall_strength=0.0,
                    overall_confidence=0.0,
                    trend_alignment=0.0,
                    momentum_score=0.0,
                    volatility_adjusted_signal='neutral',
                    risk_level='high',
                    recommendation='No signals available',
                    timestamp=datetime.now()
                )
                
            # Calculate weighted signal strength
            total_buy_strength = 0.0
            total_sell_strength = 0.0
            total_weight = 0.0
            
            for timeframe, signal in signals.items():
                weight = self.timeframe_weights.get(timeframe, 0.2)
                total_weight += weight
                
                if signal.signal_type == 'buy':
                    total_buy_strength += signal.strength * weight
                elif signal.signal_type == 'sell':
                    total_sell_strength += signal.strength * weight
                    
            # Normalize by total weight
            if total_weight > 0:
                total_buy_strength /= total_weight
                total_sell_strength /= total_weight
                
            # Determine overall signal
            if total_buy_strength > total_sell_strength and total_buy_strength > 0.6:
                overall_signal = 'buy'
                overall_strength = total_buy_strength
            elif total_sell_strength > total_buy_strength and total_sell_strength > 0.6:
                overall_signal = 'sell'
                overall_strength = total_sell_strength
            else:
                overall_signal = 'neutral'
                overall_strength = max(total_buy_strength, total_sell_strength)
                
            # Calculate trend alignment (how many timeframes agree)
            trend_alignment = self._calculate_trend_alignment(signals)
            
            # Calculate momentum score
            momentum_score = self._calculate_momentum_score(signals)
            
            # Calculate overall confidence
            overall_confidence = self._calculate_overall_confidence(signals, trend_alignment)
            
            # Adjust for volatility
            volatility_adjusted_signal = self._adjust_for_volatility(overall_signal, signals)
            
            # Determine risk level
            risk_level = self._determine_risk_level(signals, trend_alignment, overall_confidence)
            
            # Generate recommendation
            recommendation = self._generate_recommendation(
                overall_signal, overall_strength, overall_confidence, trend_alignment, risk_level
            )
            
            return MultiTimeFrameAnalysis(
                symbol=symbol,
                signals=signals,
                overall_signal=overall_signal,
                overall_strength=overall_strength,
                overall_confidence=overall_confidence,
                trend_alignment=trend_alignment,
                momentum_score=momentum_score,
                volatility_adjusted_signal=volatility_adjusted_signal,
                risk_level=risk_level,
                recommendation=recommendation,
                timestamp=datetime.now()
            )
            
        except Exception as e:
            log_error('SIGNAL_AGGREGATION_ERROR', f"Signal aggregation failed for {symbol}: {e}", e)
            
            return MultiTimeFrameAnalysis(
                symbol=symbol,
                signals=signals,
                overall_signal='neutral',
                overall_strength=0.0,
                overall_confidence=0.0,
                trend_alignment=0.0,
                momentum_score=0.0,
                volatility_adjusted_signal='neutral',
                risk_level='high',
                recommendation='Analysis failed - recommend manual review',
                timestamp=datetime.now()
            )
            
    def _calculate_trend_alignment(self, signals: Dict[TimeFrame, TimeFrameSignal]) -> float:
        """Calculate how well timeframes align in trend direction"""
        if not signals:
            return 0.0
            
        signal_types = [signal.signal_type for signal in signals.values()]
        
        # Count agreements
        buy_count = signal_types.count('buy')
        sell_count = signal_types.count('sell')
        total_count = len(signal_types)
        
        # Calculate alignment as percentage of agreeing signals
        max_agreement = max(buy_count, sell_count)
        alignment = max_agreement / total_count if total_count > 0 else 0.0
        
        return alignment
        
    def _calculate_momentum_score(self, signals: Dict[TimeFrame, TimeFrameSignal]) -> float:
        """Calculate overall momentum score across timeframes"""
        if not signals:
            return 0.0
            
        momentum_scores = []
        
        for timeframe, signal in signals.items():
            # Extract momentum indicators
            indicators = signal.indicators
            
            momentum = 0.0
            
            # Price action momentum
            if 'price_action' in indicators:
                pa_momentum = indicators['price_action'].get('price_change', 0)
                momentum += pa_momentum * 0.3
                
            # RSI momentum
            if 'rsi' in indicators:
                rsi_value = indicators['rsi'].get('value', 50)
                rsi_momentum = (rsi_value - 50) / 50  # Normalize to -1 to 1
                momentum += rsi_momentum * 0.3
                
            # MACD momentum
            if 'macd' in indicators:
                macd_histogram = indicators['macd'].get('histogram', 0)
                momentum += macd_histogram * 0.4
                
            momentum_scores.append(momentum)
            
        return np.mean(momentum_scores) if momentum_scores else 0.0
        
    def _calculate_overall_confidence(self, 
                                    signals: Dict[TimeFrame, TimeFrameSignal],
                                    trend_alignment: float) -> float:
        """Calculate overall confidence in the analysis"""
        if not signals:
            return 0.0
            
        # Average confidence across timeframes
        confidences = [signal.confidence for signal in signals.values()]
        avg_confidence = np.mean(confidences)
        
        # Boost confidence with trend alignment
        alignment_boost = trend_alignment * 0.3
        
        # Reduce confidence if we have conflicting signals
        conflict_penalty = (1 - trend_alignment) * 0.2
        
        overall_confidence = avg_confidence + alignment_boost - conflict_penalty
        
        return max(0.0, min(1.0, overall_confidence))
        
    def _adjust_for_volatility(self, 
                             signal: str,
                             signals: Dict[TimeFrame, TimeFrameSignal]) -> str:
        """Adjust signal based on market volatility"""
        # Simple volatility adjustment
        # In high volatility, be more conservative
        
        volatility_indicators = []
        
        for signal_data in signals.values():
            if 'price_action' in signal_data.indicators:
                price_change = abs(signal_data.indicators['price_action'].get('price_change', 0))
                volatility_indicators.append(price_change)
                
        if volatility_indicators:
            avg_volatility = np.mean(volatility_indicators)
            
            # If volatility is very high, reduce signal strength
            if avg_volatility > 0.05:  # >5% moves
                if signal in ['buy', 'sell']:
                    return 'neutral'  # Be more conservative
                    
        return signal
        
    def _determine_risk_level(self, 
                            signals: Dict[TimeFrame, TimeFrameSignal],
                            trend_alignment: float,
                            confidence: float) -> str:
        """Determine risk level of the trade"""
        # High risk if:
        # - Low trend alignment
        # - Low confidence
        # - Conflicting signals
        # - High volatility
        
        if trend_alignment < 0.5 or confidence < 0.4:
            return 'high'
        elif trend_alignment < 0.7 or confidence < 0.6:
            return 'medium'
        else:
            return 'low'
            
    def _generate_recommendation(self, 
                               signal: str,
                               strength: float,
                               confidence: float,
                               alignment: float,
                               risk_level: str) -> str:
        """Generate human-readable recommendation"""
        
        if signal == 'neutral' or risk_level == 'high':
            return "Wait for better setup - signals not aligned or too risky"
            
        if signal == 'buy':
            if strength > 0.8 and confidence > 0.7 and alignment > 0.7:
                return "Strong BUY signal - multiple timeframes aligned"
            elif strength > 0.6 and confidence > 0.6:
                return "Moderate BUY signal - consider smaller position"
            else:
                return "Weak BUY signal - wait for confirmation"
                
        if signal == 'sell':
            if strength > 0.8 and confidence > 0.7 and alignment > 0.7:
                return "Strong SELL signal - multiple timeframes aligned"
            elif strength > 0.6 and confidence > 0.6:
                return "Moderate SELL signal - consider smaller position"
            else:
                return "Weak SELL signal - wait for confirmation"
                
        return "No clear direction - monitor for better setup"

# Global multi-timeframe analyzer instance
_mtf_analyzer = None

def get_mtf_analyzer() -> MultiTimeFrameAnalyzer:
    """Get global multi-timeframe analyzer instance"""
    global _mtf_analyzer
    if _mtf_analyzer is None:
        _mtf_analyzer = MultiTimeFrameAnalyzer()
    return _mtf_analyzer

# Convenience functions
async def analyze_multi_timeframe(symbol: str,
                                timeframes: Optional[List[TimeFrame]] = None) -> MultiTimeFrameAnalysis:
    """Analyze symbol across multiple timeframes"""
    return await get_mtf_analyzer().analyze_multi_timeframe(symbol, timeframes)