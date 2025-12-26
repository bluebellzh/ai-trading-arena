"""
Test suite for ML models
Tests both individual models and integrated system
"""

import unittest
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import tempfile
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from ml_poc.models.price_prediction import SimplePricePrediction
from ml_poc.models.pattern_recognition import AdvancedPatternRecognition
from ml_poc.models.sentiment_enhanced import EnhancedSentiment
from ml_poc.models.anomaly_detection import SimpleAnomalyDetection


class TestPricePrediction(unittest.TestCase):
    """Test price prediction model"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.model = SimplePricePrediction(model_path=self.temp_dir)
        
    def test_feature_extraction(self):
        """Test feature extraction from price data"""
        # Create sample data
        dates = pd.date_range(start='2023-01-01', periods=100, freq='5min')
        df = pd.DataFrame({
            'timestamp': dates,
            'open': np.random.randn(100).cumsum() + 100,
            'high': np.random.randn(100).cumsum() + 101,
            'low': np.random.randn(100).cumsum() + 99,
            'close': np.random.randn(100).cumsum() + 100,
            'volume': np.random.rand(100) * 1000000
        })
        df.set_index('timestamp', inplace=True)
        
        # Extract features
        features = self.model.prepare_features(df)
        
        # Check features
        self.assertIsInstance(features, pd.DataFrame)
        self.assertEqual(len(features), len(df))
        self.assertIn('returns', features.columns)
        self.assertIn('rsi', features.columns)
        self.assertIn('volatility', features.columns)
        
    def test_sequence_creation(self):
        """Test LSTM sequence creation"""
        # Create sample features
        features = np.random.randn(200, 10)
        prices = np.random.randn(200).cumsum() + 100
        
        # Create sequences
        X, y = self.model.create_sequences(features, prices)
        
        # Check sequences
        self.assertEqual(X.shape[1], self.model.sequence_length)
        self.assertEqual(X.shape[2], features.shape[1])
        self.assertEqual(y.shape[1], 3)  # 3 classes
        self.assertEqual(np.sum(y, axis=1).tolist(), [1.0] * len(y))  # One-hot encoded
        
    def test_model_creation(self):
        """Test LSTM model architecture"""
        model = self.model.create_model(input_shape=(60, 10))
        
        # Check model structure
        self.assertEqual(len(model.layers), 6)  # Input + 2 LSTM + 2 Dense + Dropout
        self.assertEqual(model.output_shape, (None, 3))
        
    def test_prediction_without_training(self):
        """Test that prediction fails without training"""
        df = pd.DataFrame({
            'open': [100], 'high': [101], 'low': [99], 
            'close': [100], 'volume': [1000]
        })
        
        with self.assertRaises(ValueError):
            self.model.predict(df)


class TestPatternRecognition(unittest.TestCase):
    """Test pattern recognition model"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.model = AdvancedPatternRecognition(model_path=self.temp_dir)
        
    def create_sample_data(self, periods=100):
        """Create sample OHLCV data"""
        dates = pd.date_range(start='2023-01-01', periods=periods, freq='5min')
        
        # Create trending data with some patterns
        trend = np.linspace(100, 110, periods)
        noise = np.random.randn(periods) * 0.5
        
        df = pd.DataFrame({
            'timestamp': dates,
            'open': trend + noise,
            'high': trend + noise + np.abs(np.random.randn(periods)),
            'low': trend + noise - np.abs(np.random.randn(periods)),
            'close': trend + noise + np.random.randn(periods) * 0.3,
            'volume': np.random.rand(periods) * 1000000
        })
        
        return df
        
    def test_head_shoulders_detection(self):
        """Test head and shoulders pattern detection"""
        # Create data with head and shoulders pattern
        periods = 100
        df = self.create_sample_data(periods)
        
        # Inject a head and shoulders pattern
        mid = periods // 2
        df.loc[mid-10:mid-5, 'high'] = 105  # Left shoulder
        df.loc[mid-2:mid+2, 'high'] = 110   # Head
        df.loc[mid+5:mid+10, 'high'] = 105  # Right shoulder
        
        patterns = self.model.detect_head_shoulders(df)
        
        # Check that patterns are detected (may or may not find depending on random data)
        self.assertIsInstance(patterns, list)
        
    def test_support_resistance_detection(self):
        """Test support and resistance level detection"""
        df = self.create_sample_data(200)
        
        # Create clear support/resistance levels
        df.loc[df.index % 20 == 0, 'low'] = 98
        df.loc[df.index % 20 == 10, 'high'] = 112
        
        patterns = self.model.detect_support_resistance(df)
        
        self.assertIsInstance(patterns, list)
        if patterns:
            self.assertIn('level', patterns[0].metadata)
            
    def test_all_pattern_detection(self):
        """Test detection of all patterns"""
        df = self.create_sample_data(200)
        
        all_patterns = self.model.detect_all_patterns(df)
        
        # Check that all pattern types are included
        expected_patterns = [
            'head_shoulders', 'double_top_bottom', 'triangles',
            'flag_pennant', 'cup_handle', 'wedges',
            'support_resistance', 'channel_breakout'
        ]
        
        for pattern in expected_patterns:
            self.assertIn(pattern, all_patterns)
            self.assertIsInstance(all_patterns[pattern], list)


class TestSentimentAnalysis(unittest.TestCase):
    """Test enhanced sentiment analysis"""
    
    def setUp(self):
        self.model = EnhancedSentiment()
        
    def test_single_text_analysis(self):
        """Test sentiment analysis on single text"""
        texts = [
            "Bitcoin is going to the moon! Buy now!",
            "Crypto market crash incoming, sell everything",
            "The market is moving sideways today"
        ]
        
        for text in texts:
            result = self.model.analyze_text(text)
            
            # Check result structure
            self.assertIn('positive', result)
            self.assertIn('negative', result)
            self.assertIn('neutral', result)
            
            # Check probabilities sum to 1
            total = sum(result.values())
            self.assertAlmostEqual(total, 1.0, places=2)
            
    def test_batch_analysis(self):
        """Test batch sentiment analysis"""
        texts = [
            "Great investment opportunity!",
            "Market is crashing",
            "Normal trading day",
            "",  # Empty text
            "BTC to 100k!"
        ]
        
        results = self.model.analyze_batch(texts)
        
        # Check results
        self.assertEqual(len(results), len(texts))
        for result in results:
            self.assertIn('positive', result)
            self.assertIn('negative', result)
            self.assertIn('neutral', result)
            
    def test_social_data_analysis(self):
        """Test social media data analysis"""
        # Create sample social data
        social_df = pd.DataFrame({
            'timestamp': pd.date_range('2023-01-01', periods=10, freq='1h'),
            'text': [
                "Bitcoin looking bullish",
                "Sell signal on ETH",
                "Market analysis for today",
                "Crypto winter is here",
                "Buy the dip!",
                "Technical breakout confirmed",
                "Bear market continues",
                "Neutral market conditions",
                "To the moon!",
                "Market crash warning"
            ],
            'source': ['twitter'] * 10
        })
        
        result_df = self.model.analyze_social_data(social_df)
        
        # Check results
        self.assertEqual(len(result_df), len(social_df))
        self.assertIn('sentiment_positive', result_df.columns)
        self.assertIn('sentiment_compound', result_df.columns)


class TestAnomalyDetection(unittest.TestCase):
    """Test anomaly detection model"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.model = SimpleAnomalyDetection(model_path=self.temp_dir)
        
    def create_sample_data_with_anomalies(self, periods=500):
        """Create sample data with injected anomalies"""
        dates = pd.date_range(start='2023-01-01', periods=periods, freq='5min')
        
        # Normal data
        trend = np.linspace(100, 110, periods)
        noise = np.random.randn(periods) * 0.5
        
        df = pd.DataFrame({
            'timestamp': dates,
            'open': trend + noise,
            'high': trend + noise + np.abs(np.random.randn(periods)),
            'low': trend + noise - np.abs(np.random.randn(periods)),
            'close': trend + noise,
            'volume': np.random.rand(periods) * 1000000
        })
        
        # Inject anomalies
        anomaly_indices = [100, 200, 300, 400]
        for idx in anomaly_indices:
            df.loc[idx, 'close'] *= 1.1  # 10% spike
            df.loc[idx, 'volume'] *= 5   # Volume surge
            
        return df, anomaly_indices
        
    def test_feature_extraction(self):
        """Test anomaly detection feature extraction"""
        df, _ = self.create_sample_data_with_anomalies(100)
        
        features = self.model.extract_features(df)
        
        # Check features
        self.assertIsInstance(features, pd.DataFrame)
        self.assertEqual(len(features), len(df))
        self.assertIn('volume_ratio', features.columns)
        self.assertIn('realized_volatility', features.columns)
        self.assertIn('bb_distance', features.columns)
        
    def test_isolation_forest_creation(self):
        """Test isolation forest initialization"""
        self.assertIsNotNone(self.model.isolation_forest)
        self.assertEqual(self.model.isolation_forest.contamination, 0.05)
        
    def test_autoencoder_architecture(self):
        """Test autoencoder model creation"""
        autoencoder, encoder = self.model.create_autoencoder(input_dim=20)
        
        # Check architecture
        self.assertEqual(autoencoder.input_shape, (None, 20))
        self.assertEqual(autoencoder.output_shape, (None, 20))
        self.assertEqual(encoder.output_shape, (None, 16))  # Encoded dimension


class TestMLIntegration(unittest.TestCase):
    """Test ML integration with trading system"""
    
    def setUp(self):
        # This would require a test database setup
        pass
        
    def test_empty_signals_generation(self):
        """Test that system returns empty signals properly"""
        # Would test the integration layer
        pass
        
    def test_recommendation_generation(self):
        """Test trading recommendation logic"""
        # Would test recommendation generation from signals
        pass


def run_performance_tests():
    """Run performance benchmarks for ML models"""
    print("\n" + "="*50)
    print("ML Model Performance Benchmarks")
    print("="*50)
    
    # Test inference speed
    print("\n1. Inference Speed Tests:")
    
    # Price prediction
    model = SimplePricePrediction()
    df = pd.DataFrame({
        'open': np.random.randn(100).cumsum() + 100,
        'high': np.random.randn(100).cumsum() + 101,
        'low': np.random.randn(100).cumsum() + 99,
        'close': np.random.randn(100).cumsum() + 100,
        'volume': np.random.rand(100) * 1000000
    })
    
    import time
    
    # Feature extraction speed
    start = time.time()
    features = model.prepare_features(df)
    feature_time = time.time() - start
    print(f"  - Feature extraction: {feature_time*1000:.2f}ms")
    
    # Pattern detection speed
    pattern_model = AdvancedPatternRecognition()
    start = time.time()
    patterns = pattern_model.detect_all_patterns(df)
    pattern_time = time.time() - start
    print(f"  - Pattern detection (all 8): {pattern_time*1000:.2f}ms")
    
    # Sentiment analysis speed
    sentiment_model = EnhancedSentiment()
    texts = ["Bitcoin to the moon!"] * 10
    start = time.time()
    sentiments = sentiment_model.analyze_batch(texts)
    sentiment_time = time.time() - start
    print(f"  - Sentiment batch (10 texts): {sentiment_time*1000:.2f}ms")
    
    print("\n2. Memory Usage:")
    import psutil
    import os
    
    process = psutil.Process(os.getpid())
    memory_info = process.memory_info()
    print(f"  - Current memory usage: {memory_info.rss / 1024 / 1024:.2f} MB")


if __name__ == '__main__':
    # Run unit tests
    unittest.main(argv=[''], exit=False, verbosity=2)
    
    # Run performance tests
    run_performance_tests()