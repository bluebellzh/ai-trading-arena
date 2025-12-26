import numpy as np
import pandas as pd
from typing import Dict, List, Optional


class SimpleMACD:
    """Simple MACD strategy without external dependencies"""
    def __init__(self, fast=12, slow=26, signal=9):
        self.fast = fast
        self.slow = slow
        self.signal = signal
        
    def calculate(self, prices: np.ndarray) -> Dict:
        # Calculate EMAs
        ema_fast = self._ema(prices, self.fast)
        ema_slow = self._ema(prices, self.slow)
        
        # MACD line
        macd = ema_fast - ema_slow
        
        # Signal line
        signal_line = self._ema(macd, self.signal)
        
        # Histogram
        histogram = macd - signal_line
        
        return {
            'macd': macd,
            'signal': signal_line,
            'histogram': histogram
        }
    
    def _ema(self, data: np.ndarray, period: int) -> np.ndarray:
        """Calculate EMA"""
        alpha = 2 / (period + 1)
        ema = np.zeros_like(data)
        ema[0] = data[0]
        
        for i in range(1, len(data)):
            ema[i] = alpha * data[i] + (1 - alpha) * ema[i-1]
            
        return ema
    
    def get_signals(self, prices: np.ndarray) -> np.ndarray:
        """Get buy signals (MACD crosses above signal)"""
        if len(prices) < self.slow + self.signal:
            return np.zeros(len(prices), dtype=bool)
            
        indicators = self.calculate(prices)
        macd = indicators['macd']
        signal = indicators['signal']
        
        # Golden cross: MACD crosses above signal
        signals = np.zeros(len(prices), dtype=bool)
        for i in range(1, len(prices)):
            if i < self.slow + self.signal:
                continue
            if macd[i] > signal[i] and macd[i-1] <= signal[i-1]:
                signals[i] = True
                
        return signals


class SimpleRSI:
    """Simple RSI strategy"""
    def __init__(self, period=14, oversold=30, overbought=70):
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
        
    def calculate(self, prices: np.ndarray) -> np.ndarray:
        """Calculate RSI"""
        if len(prices) < self.period + 1:
            return np.full(len(prices), 50.0)
            
        # Price changes
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        # Average gains and losses
        avg_gains = np.zeros(len(prices))
        avg_losses = np.zeros(len(prices))
        
        # Initial averages
        avg_gains[self.period] = np.mean(gains[:self.period])
        avg_losses[self.period] = np.mean(losses[:self.period])
        
        # Smooth averages
        for i in range(self.period + 1, len(prices)):
            avg_gains[i] = (avg_gains[i-1] * (self.period - 1) + gains[i-1]) / self.period
            avg_losses[i] = (avg_losses[i-1] * (self.period - 1) + losses[i-1]) / self.period
        
        # Calculate RSI
        rs = np.where(avg_losses > 0, avg_gains / avg_losses, 100)
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def get_signals(self, prices: np.ndarray) -> np.ndarray:
        """Get buy signals (RSI oversold bounce)"""
        rsi = self.calculate(prices)
        
        # Buy when RSI crosses above oversold level
        signals = np.zeros(len(prices), dtype=bool)
        for i in range(1, len(prices)):
            if rsi[i] > self.oversold and rsi[i-1] <= self.oversold:
                signals[i] = True
                
        return signals


class SimpleBollinger:
    """Simple Bollinger Bands strategy"""
    def __init__(self, period=20, std_dev=2):
        self.period = period
        self.std_dev = std_dev
        
    def calculate(self, prices: np.ndarray) -> Dict:
        """Calculate Bollinger Bands"""
        # Middle band (SMA)
        middle = pd.Series(prices).rolling(self.period).mean().to_numpy()
        
        # Standard deviation
        std = pd.Series(prices).rolling(self.period).std().to_numpy()
        
        # Upper and lower bands
        upper = middle + (std * self.std_dev)
        lower = middle - (std * self.std_dev)
        
        return {
            'upper': upper,
            'middle': middle,
            'lower': lower
        }
    
    def get_signals(self, prices: np.ndarray) -> np.ndarray:
        """Get buy signals (price bounces off lower band)"""
        if len(prices) < self.period:
            return np.zeros(len(prices), dtype=bool)
            
        bands = self.calculate(prices)
        lower = bands['lower']
        
        # Buy when price touches lower band and bounces
        signals = np.zeros(len(prices), dtype=bool)
        lows = prices  # Assuming prices are close prices
        
        for i in range(self.period, len(prices)):
            if np.isnan(lower[i]):
                continue
            # Price went below lower band and came back above
            if i > 0 and lows[i-1] < lower[i-1] and prices[i] > lower[i]:
                signals[i] = True
                
        return signals


class SimpleMA:
    """Simple Moving Average crossover strategy"""
    def __init__(self, fast=10, slow=20):
        self.fast = fast
        self.slow = slow
        
    def calculate(self, prices: np.ndarray) -> Dict:
        """Calculate moving averages"""
        ma_fast = pd.Series(prices).rolling(self.fast).mean().to_numpy()
        ma_slow = pd.Series(prices).rolling(self.slow).mean().to_numpy()
        
        return {
            'fast': ma_fast,
            'slow': ma_slow
        }
    
    def get_signals(self, prices: np.ndarray) -> np.ndarray:
        """Get buy signals (fast MA crosses above slow MA)"""
        if len(prices) < self.slow:
            return np.zeros(len(prices), dtype=bool)
            
        mas = self.calculate(prices)
        fast = mas['fast']
        slow = mas['slow']
        
        # Golden cross
        signals = np.zeros(len(prices), dtype=bool)
        for i in range(self.slow, len(prices)):
            if np.isnan(fast[i]) or np.isnan(slow[i]):
                continue
            if i > 0 and fast[i] > slow[i] and fast[i-1] <= slow[i-1]:
                signals[i] = True
                
        return signals


class SimpleMomentum:
    """Simple momentum strategy"""
    def __init__(self, period=10, threshold=0.02):
        self.period = period
        self.threshold = threshold
        
    def calculate(self, prices: np.ndarray) -> np.ndarray:
        """Calculate momentum (rate of change)"""
        if len(prices) < self.period + 1:
            return np.zeros(len(prices))
            
        momentum = np.zeros(len(prices))
        for i in range(self.period, len(prices)):
            momentum[i] = (prices[i] - prices[i-self.period]) / prices[i-self.period]
            
        return momentum
    
    def get_signals(self, prices: np.ndarray) -> np.ndarray:
        """Get buy signals (strong positive momentum)"""
        momentum = self.calculate(prices)
        
        # Buy when momentum exceeds threshold
        signals = momentum > self.threshold
        
        return signals


class SimpleVolumeBreakout:
    """Volume-based breakout strategy"""
    def __init__(self, volume_multiplier=2.0, price_breakout=0.01):
        self.volume_multiplier = volume_multiplier
        self.price_breakout = price_breakout
        
    def get_signals(self, prices: np.ndarray, volumes: np.ndarray) -> np.ndarray:
        """Get buy signals (volume spike with price breakout)"""
        if len(prices) < 20:
            return np.zeros(len(prices), dtype=bool)
            
        signals = np.zeros(len(prices), dtype=bool)
        
        for i in range(20, len(prices)):
            # Calculate average volume
            avg_volume = np.mean(volumes[i-20:i])
            
            # Check for volume spike
            if volumes[i] > avg_volume * self.volume_multiplier:
                # Check for price breakout
                recent_high = np.max(prices[i-20:i])
                if prices[i] > recent_high * (1 + self.price_breakout):
                    signals[i] = True
                    
        return signals