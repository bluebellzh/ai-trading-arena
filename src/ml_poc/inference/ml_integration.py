"""
ML Integration Layer
Connects ML models with existing trading system
Provides unified interface for all ML predictions
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging
from datetime import datetime, timedelta
import asyncio
import json
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from ml_poc.models.price_prediction import SimplePricePrediction
from ml_poc.models.pattern_recognition import AdvancedPatternRecognition
from ml_poc.models.sentiment_enhanced import EnhancedSentiment
from ml_poc.models.anomaly_detection import SimpleAnomalyDetection

# Import existing system components
from database.schema import Database
from strategies.base_strategy import BaseStrategy

logger = logging.getLogger(__name__)


class MLTradingIntegration:
    """Unified ML integration for trading system"""
    
    def __init__(self, 
                 db_path: str = "trading_data.db",
                 models_path: str = "models"):
        self.db = Database(db_path)
        self.models_path = models_path
        
        # Initialize ML models
        self.price_predictor = SimplePricePrediction(
            model_path=os.path.join(models_path, "price_prediction")
        )
        self.pattern_recognizer = AdvancedPatternRecognition(
            model_path=os.path.join(models_path, "pattern_recognition")
        )
        self.sentiment_analyzer = EnhancedSentiment(
            cache_dir=os.path.join(models_path, "sentiment_cache")
        )
        self.anomaly_detector = SimpleAnomalyDetection(
            model_path=os.path.join(models_path, "anomaly_detection")
        )
        
        # Load pre-trained models if available
        self._load_models()
        
        # Cache for recent predictions
        self.prediction_cache = {}
        self.cache_ttl = 300  # 5 minutes
    
    def _load_models(self):
        """Load pre-trained models if available"""
        models_loaded = {
            'price_prediction': self.price_predictor.load_model(),
            'pattern_recognition': self.pattern_recognizer.load_model(),
            'anomaly_detection': self.anomaly_detector.load_model()
        }
        
        for model_name, loaded in models_loaded.items():
            if loaded:
                logger.info(f"{model_name} model loaded successfully")
            else:
                logger.warning(f"{model_name} model not found, training required")
    
    def get_ml_signals(self, 
                      symbol: str, 
                      timeframe: str = '5m',
                      lookback_periods: int = 100) -> Dict[str, any]:
        """Get combined ML signals for a symbol"""
        
        # Check cache first
        cache_key = f"{symbol}_{timeframe}_{lookback_periods}"
        if cache_key in self.prediction_cache:
            cached_time, cached_data = self.prediction_cache[cache_key]
            if datetime.now() - cached_time < timedelta(seconds=self.cache_ttl):
                return cached_data
        
        try:
            # Fetch recent price data
            df = self._fetch_price_data(symbol, timeframe, lookback_periods)
            
            if df is None or len(df) < lookback_periods:
                logger.warning(f"Insufficient data for {symbol}")
                return self._empty_signals()
            
            # Get all ML predictions
            signals = {
                'timestamp': datetime.now(),
                'symbol': symbol,
                'timeframe': timeframe
            }
            
            # Price prediction
            if self.price_predictor.is_trained:
                try:
                    price_pred = self.price_predictor.predict(df)
                    signals['price_prediction'] = price_pred
                except Exception as e:
                    logger.error(f"Price prediction error: {e}")
                    signals['price_prediction'] = None
            else:
                signals['price_prediction'] = None
            
            # Pattern recognition
            if self.pattern_recognizer.is_trained or True:  # Rule-based patterns work without training
                try:
                    patterns = self.pattern_recognizer.detect_all_patterns(df)
                    signals['patterns'] = self._format_patterns(patterns)
                except Exception as e:
                    logger.error(f"Pattern recognition error: {e}")
                    signals['patterns'] = {}
            else:
                signals['patterns'] = {}
            
            # Anomaly detection
            if self.anomaly_detector.is_trained:
                try:
                    anomalies = self.anomaly_detector.detect_anomalies(df)
                    recent_anomalies = anomalies[anomalies['is_anomaly'] == 1].tail(5)
                    signals['anomalies'] = self._format_anomalies(recent_anomalies)
                except Exception as e:
                    logger.error(f"Anomaly detection error: {e}")
                    signals['anomalies'] = []
            else:
                signals['anomalies'] = []
            
            # Fetch and analyze social sentiment
            social_data = self._fetch_social_data(symbol)
            if social_data is not None and not social_data.empty:
                try:
                    sentiment = self.sentiment_analyzer.analyze_social_data(social_data)
                    signals['sentiment'] = self._format_sentiment(sentiment)
                except Exception as e:
                    logger.error(f"Sentiment analysis error: {e}")
                    signals['sentiment'] = None
            else:
                signals['sentiment'] = None
            
            # Generate combined confidence score
            signals['ml_confidence'] = self._calculate_ml_confidence(signals)
            
            # Generate trading recommendation
            signals['recommendation'] = self._generate_recommendation(signals)
            
            # Cache the results
            self.prediction_cache[cache_key] = (datetime.now(), signals)
            
            return signals
            
        except Exception as e:
            logger.error(f"Error generating ML signals: {e}")
            return self._empty_signals()
    
    def _fetch_price_data(self, symbol: str, timeframe: str, periods: int) -> Optional[pd.DataFrame]:
        """Fetch price data from database"""
        try:
            # Calculate start time based on timeframe
            timeframe_minutes = {
                '1m': 1, '5m': 5, '15m': 15, '30m': 30,
                '1h': 60, '4h': 240, '1d': 1440
            }
            
            minutes = timeframe_minutes.get(timeframe, 5)
            start_time = datetime.now() - timedelta(minutes=minutes * periods)
            
            # Query database
            start_timestamp = int(start_time.timestamp())
            
            query = """
                SELECT timestamp, open, high, low, close, volume
                FROM market_data
                WHERE symbol = ? AND timestamp >= ?
                ORDER BY timestamp ASC
            """
            
            with self.db.get_connection() as conn:
                df = pd.read_sql_query(
                    query,
                    conn,
                    params=(symbol, start_timestamp)
                )
            
            if not df.empty:
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
                df.set_index('timestamp', inplace=True)
            
            return df
            
        except Exception as e:
            logger.error(f"Error fetching price data: {e}")
            return None
    
    def _fetch_social_data(self, symbol: str, hours: int = 24) -> Optional[pd.DataFrame]:
        """Fetch recent social media data"""
        try:
            start_time = datetime.now() - timedelta(hours=hours)
            
            query = """
                SELECT timestamp, source, text, sentiment_score
                FROM social_data
                WHERE symbol = ? AND timestamp >= ?
                ORDER BY timestamp DESC
                LIMIT 1000
            """
            
            df = pd.read_sql_query(
                query,
                self.db.conn,
                params=(symbol, start_time.isoformat())
            )
            
            if not df.empty:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            return df
            
        except Exception as e:
            logger.error(f"Error fetching social data: {e}")
            return None
    
    def _format_patterns(self, patterns: Dict) -> Dict:
        """Format pattern detection results"""
        formatted = {}
        
        for pattern_type, results in patterns.items():
            if results:
                # Take the most recent pattern of each type
                most_recent = max(results, key=lambda x: x.end_idx)
                formatted[pattern_type] = {
                    'detected': True,
                    'confidence': float(most_recent.confidence),
                    'direction': most_recent.direction,
                    'bars_ago': len(results) - most_recent.end_idx,
                    'metadata': most_recent.metadata
                }
            else:
                formatted[pattern_type] = {'detected': False}
        
        return formatted
    
    def _format_anomalies(self, anomalies_df: pd.DataFrame) -> List[Dict]:
        """Format anomaly detection results"""
        anomalies = []
        
        for _, row in anomalies_df.iterrows():
            anomalies.append({
                'timestamp': row.name.isoformat() if hasattr(row.name, 'isoformat') else str(row.name),
                'type': row['anomaly_type'],
                'score': float(row['anomaly_score']),
                'price': float(row['close']),
                'volume': float(row['volume'])
            })
        
        return anomalies
    
    def _format_sentiment(self, sentiment_df: pd.DataFrame) -> Dict:
        """Format sentiment analysis results"""
        if sentiment_df.empty:
            return {'overall': 0.0, 'confidence': 0.0}
        
        recent = sentiment_df.tail(100)  # Last 100 posts
        
        return {
            'overall': float(recent['sentiment_compound'].mean()),
            'positive_ratio': float((recent['sentiment_compound'] > 0.2).mean()),
            'negative_ratio': float((recent['sentiment_compound'] < -0.2).mean()),
            'sample_size': len(recent),
            'confidence': float(1 - recent['sentiment_compound'].std())
        }
    
    def _calculate_ml_confidence(self, signals: Dict) -> float:
        """Calculate overall ML confidence score"""
        confidence_scores = []
        
        # Price prediction confidence
        if signals.get('price_prediction'):
            pred = signals['price_prediction']
            # Higher confidence if one direction is strongly favored
            max_prob = max(pred['up_probability'], pred['down_probability'], pred['sideways_probability'])
            confidence_scores.append(max_prob)
        
        # Pattern confidence
        if signals.get('patterns'):
            pattern_confidences = [
                p['confidence'] for p in signals['patterns'].values() 
                if p.get('detected') and p.get('confidence')
            ]
            if pattern_confidences:
                confidence_scores.append(np.mean(pattern_confidences))
        
        # Sentiment confidence
        if signals.get('sentiment') and signals['sentiment'].get('confidence'):
            confidence_scores.append(signals['sentiment']['confidence'])
        
        # Anomaly impact (inverse - high anomaly score reduces confidence)
        if signals.get('anomalies'):
            anomaly_scores = [a['score'] for a in signals['anomalies']]
            if anomaly_scores:
                anomaly_impact = 1 - min(1, np.mean(anomaly_scores))
                confidence_scores.append(anomaly_impact)
        
        # Calculate weighted average
        if confidence_scores:
            return float(np.mean(confidence_scores))
        else:
            return 0.0
    
    def _generate_recommendation(self, signals: Dict) -> Dict:
        """Generate trading recommendation based on all ML signals"""
        recommendation = {
            'action': 'HOLD',
            'strength': 0.0,
            'reasons': []
        }
        
        bullish_score = 0
        bearish_score = 0
        
        # Price prediction signal
        if signals.get('price_prediction'):
            pred = signals['price_prediction']
            if pred['predicted_direction'] == 'up':
                bullish_score += pred['up_probability']
                recommendation['reasons'].append(f"Price prediction: UP ({pred['up_probability']:.2%})")
            elif pred['predicted_direction'] == 'down':
                bearish_score += pred['down_probability']
                recommendation['reasons'].append(f"Price prediction: DOWN ({pred['down_probability']:.2%})")
        
        # Pattern signals
        if signals.get('patterns'):
            for pattern_name, pattern_data in signals['patterns'].items():
                if pattern_data.get('detected'):
                    if pattern_data['direction'] == 'bullish':
                        bullish_score += pattern_data['confidence'] * 0.8
                        recommendation['reasons'].append(
                            f"{pattern_name}: BULLISH ({pattern_data['confidence']:.2%})"
                        )
                    elif pattern_data['direction'] == 'bearish':
                        bearish_score += pattern_data['confidence'] * 0.8
                        recommendation['reasons'].append(
                            f"{pattern_name}: BEARISH ({pattern_data['confidence']:.2%})"
                        )
        
        # Sentiment signal
        if signals.get('sentiment'):
            sentiment = signals['sentiment']['overall']
            if sentiment > 0.2:
                bullish_score += sentiment * 0.5
                recommendation['reasons'].append(f"Sentiment: POSITIVE ({sentiment:.2f})")
            elif sentiment < -0.2:
                bearish_score += abs(sentiment) * 0.5
                recommendation['reasons'].append(f"Sentiment: NEGATIVE ({sentiment:.2f})")
        
        # Anomaly adjustment
        if signals.get('anomalies') and len(signals['anomalies']) > 0:
            # Recent anomalies reduce confidence
            avg_anomaly_score = np.mean([a['score'] for a in signals['anomalies']])
            reduction_factor = 1 - (avg_anomaly_score * 0.5)
            bullish_score *= reduction_factor
            bearish_score *= reduction_factor
            recommendation['reasons'].append(f"Anomalies detected: {len(signals['anomalies'])}")
        
        # Determine final recommendation
        net_score = bullish_score - bearish_score
        
        if net_score > 0.3:
            recommendation['action'] = 'BUY'
            recommendation['strength'] = min(1.0, net_score)
        elif net_score < -0.3:
            recommendation['action'] = 'SELL'
            recommendation['strength'] = min(1.0, abs(net_score))
        else:
            recommendation['action'] = 'HOLD'
            recommendation['strength'] = 1 - abs(net_score)
        
        # Add ML confidence to recommendation
        recommendation['ml_confidence'] = signals['ml_confidence']
        
        return recommendation
    
    def _empty_signals(self) -> Dict:
        """Return empty signals structure"""
        return {
            'timestamp': datetime.now(),
            'symbol': None,
            'timeframe': None,
            'price_prediction': None,
            'patterns': {},
            'sentiment': None,
            'anomalies': [],
            'ml_confidence': 0.0,
            'recommendation': {
                'action': 'HOLD',
                'strength': 0.0,
                'reasons': ['Insufficient data for ML analysis']
            }
        }
    
    async def get_ml_signals_async(self, symbol: str, timeframe: str = '5m') -> Dict:
        """Async version of get_ml_signals for integration with async trading systems"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.get_ml_signals, symbol, timeframe)
    
    def train_all_models(self, symbol: str, start_date: str, end_date: str):
        """Train all ML models with historical data"""
        logger.info(f"Starting ML model training for {symbol}")
        
        # Fetch training data
        start_timestamp = int(pd.to_datetime(start_date).timestamp())
        end_timestamp = int(pd.to_datetime(end_date).timestamp())
        
        query = """
            SELECT timestamp, open, high, low, close, volume
            FROM market_data
            WHERE symbol = ? 
            AND timestamp BETWEEN ? AND ?
            ORDER BY timestamp ASC
        """
        
        with self.db.get_connection() as conn:
            df = pd.read_sql_query(
                query,
                conn,
                params=(symbol, start_timestamp, end_timestamp)
            )
        
        if df.empty:
            logger.error("No training data available")
            return False
        
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df.set_index('timestamp', inplace=True)
        
        results = {}
        
        # Train price prediction
        try:
            logger.info("Training price prediction model...")
            history = self.price_predictor.train(df)
            results['price_prediction'] = 'Success'
        except Exception as e:
            logger.error(f"Price prediction training failed: {e}")
            results['price_prediction'] = f'Failed: {e}'
        
        # Train pattern recognition CNN
        try:
            logger.info("Training pattern recognition model...")
            history = self.pattern_recognizer.train_cnn(df)
            results['pattern_recognition'] = 'Success'
        except Exception as e:
            logger.error(f"Pattern recognition training failed: {e}")
            results['pattern_recognition'] = f'Failed: {e}'
        
        # Train anomaly detection
        try:
            logger.info("Training anomaly detection model...")
            training_results = self.anomaly_detector.train(df)
            results['anomaly_detection'] = 'Success'
        except Exception as e:
            logger.error(f"Anomaly detection training failed: {e}")
            results['anomaly_detection'] = f'Failed: {e}'
        
        logger.info(f"Model training completed: {results}")
        return results


class MLStrategy(BaseStrategy):
    """Trading strategy that incorporates ML signals"""
    
    def __init__(self, ml_integration: MLTradingIntegration, base_strategy: BaseStrategy):
        super().__init__()
        self.ml = ml_integration
        self.base_strategy = base_strategy
        self.ml_weight = 0.5  # Weight given to ML signals vs base strategy
    
    def analyze(self, df: pd.DataFrame, symbol: str) -> pd.DataFrame:
        """Analyze using both base strategy and ML signals"""
        # Get base strategy signals
        base_signals = self.base_strategy.analyze(df, symbol)
        
        # Get ML signals
        ml_signals = self.ml.get_ml_signals(symbol, timeframe='5m')
        
        # Combine signals
        combined_df = base_signals.copy()
        
        # Add ML recommendation to dataframe
        if ml_signals['recommendation']['action'] == 'BUY':
            ml_signal = 1
        elif ml_signals['recommendation']['action'] == 'SELL':
            ml_signal = -1
        else:
            ml_signal = 0
        
        # Weight the signals
        combined_df['ml_signal'] = ml_signal
        combined_df['ml_confidence'] = ml_signals['ml_confidence']
        
        # Combine base and ML signals
        combined_df['signal'] = (
            (1 - self.ml_weight) * combined_df.get('signal', 0) +
            self.ml_weight * ml_signal * ml_signals['ml_confidence']
        )
        
        # Add ML metadata
        combined_df['ml_prediction'] = str(ml_signals.get('price_prediction', {}))
        combined_df['ml_patterns'] = str(ml_signals.get('patterns', {}))
        combined_df['ml_sentiment'] = str(ml_signals.get('sentiment', {}))
        
        return combined_df