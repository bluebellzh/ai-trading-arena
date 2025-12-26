import numpy as np
import pandas as pd
from typing import List, Tuple, Optional


class TechnicalIndicators:
    
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> Optional[float]:
        """Calculate Relative Strength Index"""
        if len(prices) < period + 1:
            return None
            
        prices_array = np.array(prices)
        deltas = np.diff(prices_array)
        gains = deltas.copy()
        losses = deltas.copy()
        
        gains[gains < 0] = 0
        losses[losses > 0] = 0
        losses = abs(losses)
        
        avg_gain = np.mean(gains[:period])
        avg_loss = np.mean(losses[:period])
        
        for i in range(period, len(deltas)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        
        if avg_loss == 0:
            return 100
            
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def calculate_sma(prices: List[float], period: int) -> Optional[float]:
        """Calculate Simple Moving Average"""
        if len(prices) < period:
            return None
        return np.mean(prices[-period:])
    
    @staticmethod
    def calculate_ema(prices: List[float], period: int) -> Optional[float]:
        """Calculate Exponential Moving Average"""
        if len(prices) < period:
            return None
            
        prices_series = pd.Series(prices)
        ema = prices_series.ewm(span=period, adjust=False).mean()
        return ema.iloc[-1]
    
    @staticmethod
    def calculate_bollinger_bands(prices: List[float], period: int = 20, std_dev: int = 2) -> Tuple[Optional[float], Optional[float], Optional[float]]:
        """Calculate Bollinger Bands (upper, middle, lower)"""
        if len(prices) < period:
            return None, None, None
            
        sma = TechnicalIndicators.calculate_sma(prices, period)
        if sma is None:
            return None, None, None
            
        std = np.std(prices[-period:])
        upper_band = sma + (std * std_dev)
        lower_band = sma - (std * std_dev)
        
        return upper_band, sma, lower_band
    
    @staticmethod
    def calculate_volume_ratio(volumes: List[float], current_volume: float, period: int = 24) -> float:
        """Calculate volume spike ratio"""
        if len(volumes) < period:
            return 1.0
            
        avg_volume = np.mean(volumes[-period:])
        if avg_volume == 0:
            return 1.0
            
        return current_volume / avg_volume
    
    @staticmethod
    def detect_breakout(prices: List[float], lookback: int = 20, threshold: float = 0.02) -> bool:
        """Detect if price has broken out of recent range"""
        if len(prices) < lookback + 1:
            return False
            
        recent_high = max(prices[-lookback:-1])
        recent_low = min(prices[-lookback:-1])
        current_price = prices[-1]
        
        # Check if broke above resistance
        if current_price > recent_high * (1 + threshold):
            return True
            
        return False
    
    @staticmethod
    def calculate_momentum(prices: List[float], period: int = 10) -> Optional[float]:
        """Calculate price momentum"""
        if len(prices) < period + 1:
            return None
            
        return ((prices[-1] - prices[-period-1]) / prices[-period-1]) * 100