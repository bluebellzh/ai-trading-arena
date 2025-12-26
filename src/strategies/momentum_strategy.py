import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import logging

from src.database.schema import Database
from src.utils.indicators import TechnicalIndicators
from src.data_collection.social_sentiment import SocialSentimentAnalyzer
import config


class MomentumStrategy:
    def __init__(self):
        self.db = Database()
        self.indicators = TechnicalIndicators()
        self.social_analyzer = SocialSentimentAnalyzer()
        self.logger = logging.getLogger(__name__)
        
    def calculate_momentum_score(self, symbol: str, exchange: str) -> Optional[Dict]:
        """Calculate momentum score for a symbol"""
        try:
            # Get recent price and volume data
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get last 100 candles (about 8 hours of 5-min data)
                cursor.execute("""
                    SELECT timestamp, open, high, low, close, volume
                    FROM market_data
                    WHERE symbol = ? AND exchange = ?
                    ORDER BY timestamp DESC
                    LIMIT 100
                """, (symbol, exchange))
                
                data = cursor.fetchall()
                
                if len(data) < 50:  # Need minimum data
                    return None
                
                # Reverse to get chronological order
                data = list(reversed(data))
                
                # Extract price and volume arrays
                closes = [row[4] for row in data]
                volumes = [row[5] for row in data]
                current_price = closes[-1]
                current_volume = volumes[-1]
                
                # Calculate indicators
                rsi = self.indicators.calculate_rsi(closes)
                volume_ratio = self.indicators.calculate_volume_ratio(volumes[:-1], current_volume)
                breakout = self.indicators.detect_breakout(closes)
                momentum = self.indicators.calculate_momentum(closes)
                
                # Calculate component scores
                volume_score = min(volume_ratio / config.VOLUME_SPIKE_THRESHOLD, 2.0) * 0.4
                
                # Breakout score
                breakout_score = 1.0 if breakout else 0.0
                
                # RSI score (best between 40-70)
                rsi_score = 0.0
                if rsi:
                    if 40 <= rsi <= 70:
                        rsi_score = 1.0
                    elif 30 <= rsi < 40 or 70 < rsi <= 80:
                        rsi_score = 0.5
                
                # Momentum score
                momentum_score_component = 0.0
                if momentum and momentum > 0:
                    momentum_score_component = min(momentum / 5.0, 1.0)  # Cap at 5% momentum
                
                # Get social sentiment score
                social_sentiment = self.social_analyzer.get_combined_sentiment(symbol)
                social_score = social_sentiment.get('social_score', 0.5)  # Default to neutral
                
                # Log if we got social data
                if social_sentiment.get('sources_used'):
                    self.logger.info(f"Social sentiment for {symbol}: {social_score:.2f} from {social_sentiment['sources_used']}")
                
                # Final score with social sentiment
                total_score = (
                    volume_score +
                    breakout_score * 0.3 +
                    rsi_score * 0.1 +
                    momentum_score_component * 0.1 +
                    social_score * 0.2  # 20% weight for social sentiment
                )
                
                # Generate signal if score is high enough
                if total_score >= 0.7:  # Threshold for signal
                    return {
                        'symbol': symbol,
                        'exchange': exchange,
                        'score': total_score,
                        'price': current_price,
                        'volume_ratio': volume_ratio,
                        'rsi': rsi,
                        'momentum': momentum,
                        'breakout': breakout,
                        'social_sentiment': social_sentiment,
                        'timestamp': datetime.now().timestamp()
                    }
                    
                return None
                
        except Exception as e:
            self.logger.error(f"Error calculating momentum score for {symbol}: {e}")
            return None
    
    def scan_for_signals(self, symbols: List[str] = None, exchange: str = 'binance') -> List[Dict]:
        """Scan multiple symbols for momentum signals"""
        signals = []
        
        # Get symbols to scan
        if not symbols:
            symbols = self._get_active_symbols(exchange)
        
        self.logger.info(f"Scanning {len(symbols)} symbols for momentum signals...")
        
        for symbol in symbols:
            signal = self.calculate_momentum_score(symbol, exchange)
            if signal:
                signals.append(signal)
                self.logger.info(f"Signal found: {symbol} with score {signal['score']:.2f}")
        
        # Sort by score
        signals.sort(key=lambda x: x['score'], reverse=True)
        
        return signals
    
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
        
        # Calculate stop loss and take profit
        stop_loss = entry_price * (1 - config.STOP_LOSS_PERCENT / 100)
        take_profit = entry_price * (1 + config.TAKE_PROFIT_PERCENT / 100)
        
        # Risk/reward ratio
        risk = entry_price - stop_loss
        reward = take_profit - entry_price
        risk_reward_ratio = reward / risk if risk > 0 else 0
        
        trading_signal = {
            'symbol': signal['symbol'],
            'exchange': signal['exchange'],
            'signal_type': 'BUY',
            'momentum_score': signal['score'],
            'entry_price': entry_price,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'risk_reward_ratio': risk_reward_ratio,
            'metadata': json.dumps({
                'volume_ratio': signal['volume_ratio'],
                'rsi': signal['rsi'],
                'momentum': signal['momentum'],
                'breakout': signal['breakout']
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