import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import numpy as np
import pandas as pd

from src.database.schema import Database
from src.utils.indicators import TechnicalIndicators
from src.data_collection.social_sentiment import SocialSentimentAnalyzer
import config


class QQEMomentumStrategy:
    """QQE-based momentum strategy with social sentiment"""
    
    def __init__(self, rsi_period=14, sf=5):
        self.db = Database()
        self.indicators = TechnicalIndicators()
        self.social_analyzer = SocialSentimentAnalyzer()
        self.logger = logging.getLogger(__name__)
        self.rsi_period = rsi_period
        self.sf = sf  # Smoothing factor
        
    def calculate_rsi(self, prices: np.ndarray) -> np.ndarray:
        """Calculate RSI"""
        if len(prices) < self.rsi_period + 1:
            return np.full(len(prices), 50.0)
            
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gains = pd.Series(gains).rolling(self.rsi_period).mean()
        avg_losses = pd.Series(losses).rolling(self.rsi_period).mean()
        
        rs = avg_gains / avg_losses
        rsi = 100 - (100 / (1 + rs))
        
        # Prepend NaN for the first value to match original length
        rsi_full = np.full(len(prices), np.nan)
        rsi_full[1:] = rsi.values
        rsi_full[0] = 50  # Default first value
        
        return pd.Series(rsi_full).fillna(50).values
    
    def calculate_qqe(self, prices: np.ndarray) -> Dict:
        """Calculate QQE indicator"""
        # Calculate RSI
        rsi = self.calculate_rsi(prices)
        
        # Smooth RSI with EMA
        rsi_ma = pd.Series(rsi).ewm(span=self.sf, adjust=False).mean().values
        
        # Calculate ATR of smoothed RSI
        rsi_diff = np.abs(np.diff(rsi_ma))
        atr_rsi = pd.Series(rsi_diff).rolling(27).mean()
        atr_rsi = pd.Series(atr_rsi).ewm(span=27, adjust=False).mean().fillna(0).values
        
        # Create dynamic bands
        factor = 4.236
        upper = np.full(len(rsi_ma), np.nan)
        lower = np.full(len(rsi_ma), np.nan)
        
        # Calculate bands (offset by 1 due to diff)
        upper[1:] = rsi_ma[1:] + factor * atr_rsi
        lower[1:] = rsi_ma[1:] - factor * atr_rsi
        
        # QQE line (smoothed RSI with trend filter)
        qqe_line = np.copy(rsi_ma)
        
        return {
            'rsi': rsi,
            'rsi_ma': rsi_ma,
            'qqe': qqe_line,
            'upper': upper,
            'lower': lower
        }
    
    def calculate_momentum_score(self, symbol: str, exchange: str) -> Optional[Dict]:
        """Calculate momentum score based on QQE"""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get last 200 candles for QQE calculation
                cursor.execute("""
                    SELECT timestamp, open, high, low, close, volume
                    FROM market_data
                    WHERE symbol = ? AND exchange = ?
                    ORDER BY timestamp DESC
                    LIMIT 200
                """, (symbol, exchange))
                
                data = cursor.fetchall()
                
                if len(data) < 100:  # Need minimum data
                    return None
                
                # Reverse to get chronological order
                data = list(reversed(data))
                
                # Extract arrays
                timestamps = [row[0] for row in data]
                opens = np.array([row[1] for row in data])
                highs = np.array([row[2] for row in data])
                lows = np.array([row[3] for row in data])
                closes = np.array([row[4] for row in data])
                volumes = np.array([row[5] for row in data])
                
                # Calculate QQE
                qqe_data = self.calculate_qqe(closes)
                qqe = qqe_data['qqe']
                rsi_ma = qqe_data['rsi_ma']
                
                # Check for QQE buy signal (cross above 50)
                current_qqe = rsi_ma[-1]
                prev_qqe = rsi_ma[-2]
                
                # Basic QQE signal
                qqe_signal = current_qqe > 50 and prev_qqe <= 50
                
                # Additional filters
                # 1. Volume confirmation
                avg_volume = np.mean(volumes[-20:])
                current_volume = volumes[-1]
                volume_spike = current_volume > avg_volume * 1.5
                
                # 2. Price momentum
                momentum = self.indicators.calculate_momentum(closes)
                positive_momentum = momentum and momentum > 0
                
                # 3. Not overbought
                current_rsi = qqe_data['rsi'][-1]
                not_overbought = current_rsi < 70
                
                # Calculate score
                score = 0
                if qqe_signal:
                    score += 0.4
                if current_qqe > 50:  # Bullish bias
                    score += 0.2
                if volume_spike:
                    score += 0.2
                if positive_momentum:
                    score += 0.1
                if not_overbought:
                    score += 0.1
                
                # Get social sentiment
                social_sentiment = self.social_analyzer.get_combined_sentiment(symbol)
                social_score = social_sentiment.get('social_score', 0.5)
                
                # Add social component (reduced weight for QQE strategy)
                score += social_score * 0.1
                
                # Generate signal if score is high enough
                if score >= 0.55:  # Lowered threshold for current market conditions
                    return {
                        'symbol': symbol,
                        'exchange': exchange,
                        'score': score,
                        'price': closes[-1],
                        'qqe_value': current_qqe,
                        'rsi': current_rsi,
                        'volume_ratio': current_volume / avg_volume,
                        'momentum': momentum,
                        'social_sentiment': social_sentiment,
                        'timestamp': datetime.now().timestamp()
                    }
                    
                return None
                
        except Exception as e:
            self.logger.error(f"Error calculating QQE momentum score for {symbol}: {e}")
            return None
    
    def scan_for_signals(self, symbols: List[str] = None, exchange: str = 'binance') -> List[Dict]:
        """Scan multiple symbols for QQE momentum signals"""
        signals = []
        
        # Get symbols to scan
        if not symbols:
            symbols = self._get_active_symbols(exchange)
        
        self.logger.info(f"Scanning {len(symbols)} symbols for QQE momentum signals...")
        
        for symbol in symbols:
            signal = self.calculate_momentum_score(symbol, exchange)
            if signal:
                signals.append(signal)
                self.logger.info(f"QQE Signal found: {symbol} with score {signal['score']:.2f}")
        
        # Sort by score
        signals.sort(key=lambda x: x['score'], reverse=True)
        
        return signals
    
    def check_exit_signal(self, symbol: str, exchange: str, entry_qqe: float) -> bool:
        """Check if we should exit based on QQE"""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get recent data
                cursor.execute("""
                    SELECT close FROM market_data
                    WHERE symbol = ? AND exchange = ?
                    ORDER BY timestamp DESC
                    LIMIT 100
                """, (symbol, exchange))
                
                data = cursor.fetchall()
                
                if len(data) < 50:
                    return False
                
                # Reverse to get chronological order
                closes = np.array([row[0] for row in reversed(data)])
                
                # Calculate current QQE
                qqe_data = self.calculate_qqe(closes)
                current_qqe = qqe_data['rsi_ma'][-1]
                prev_qqe = qqe_data['rsi_ma'][-2]
                
                # Exit signal: QQE crosses below 50
                if current_qqe < 50 and prev_qqe >= 50:
                    self.logger.info(f"QQE exit signal for {symbol}: QQE crossed below 50")
                    return True
                
                # Also exit if QQE drops significantly from entry
                if current_qqe < entry_qqe - 10:
                    self.logger.info(f"QQE exit signal for {symbol}: QQE dropped from {entry_qqe:.1f} to {current_qqe:.1f}")
                    return True
                    
                return False
                
        except Exception as e:
            self.logger.error(f"Error checking exit signal for {symbol}: {e}")
            return False
    
    def _get_active_symbols(self, exchange: str) -> List[str]:
        """Get symbols with recent data"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get symbols with data in last hour
            one_hour_ago = int((datetime.now() - timedelta(hours=1)).timestamp())
            
            cursor.execute("""
                SELECT DISTINCT symbol 
                FROM market_data 
                WHERE exchange = ? AND timestamp > ?
            """, (exchange, one_hour_ago))
            
            return [row[0] for row in cursor.fetchall()]
    
    def generate_trading_signal(self, signal: Dict) -> Dict:
        """Generate detailed trading signal with entry, stop loss, and take profit"""
        entry_price = signal['price']
        
        # QQE-based stops (tighter than momentum)
        stop_loss = entry_price * (1 - 1.2 / 100)  # 1.2% stop
        take_profit = entry_price * (1 + 2.5 / 100)  # 2.5% target
        
        # Risk/reward ratio
        risk = entry_price - stop_loss
        reward = take_profit - entry_price
        risk_reward_ratio = reward / risk if risk > 0 else 0
        
        trading_signal = {
            'symbol': signal['symbol'],
            'exchange': signal['exchange'],
            'signal_type': 'BUY',
            'strategy': 'QQE_MOMENTUM',
            'momentum_score': signal['score'],
            'entry_price': entry_price,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'risk_reward_ratio': risk_reward_ratio,
            'qqe_value': signal['qqe_value'],
            'metadata': json.dumps({
                'qqe': signal['qqe_value'],
                'rsi': signal['rsi'],
                'volume_ratio': signal['volume_ratio'],
                'momentum': signal['momentum']
            })
        }
        
        return trading_signal
    
    def save_signal(self, signal: Dict) -> int:
        """Save signal to database"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO signals 
                (created_at, symbol, exchange, signal_type, momentum_score, 
                 entry_price, stop_loss, take_profit, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                int(datetime.now().timestamp()),
                signal['symbol'],
                signal['exchange'],
                signal['signal_type'],
                signal['momentum_score'],
                signal['entry_price'],
                signal['stop_loss'],
                signal['take_profit'],
                signal['metadata']
            ))
            
            conn.commit()
            return cursor.lastrowid