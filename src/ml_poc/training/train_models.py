"""
Training script for all ML models
Run this to train models on historical data
"""

import os
import sys
import argparse
import logging
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.data_collection.database import Database
from src.ml_poc.models.price_prediction import SimplePricePrediction
from src.ml_poc.models.pattern_recognition import AdvancedPatternRecognition
from src.ml_poc.models.sentiment_enhanced import EnhancedSentiment
from src.ml_poc.models.anomaly_detection import SimpleAnomalyDetection

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ModelTrainer:
    """Utility class for training all ML models"""
    
    def __init__(self, db_path: str = "trading_data.db", models_path: str = "models"):
        self.db = Database(db_path)
        self.models_path = models_path
        
        # Ensure models directory exists
        os.makedirs(models_path, exist_ok=True)
        
        # Initialize models
        self.price_predictor = SimplePricePrediction(
            model_path=os.path.join(models_path, "price_prediction")
        )
        self.pattern_recognizer = AdvancedPatternRecognition(
            model_path=os.path.join(models_path, "pattern_recognition")
        )
        self.anomaly_detector = SimpleAnomalyDetection(
            model_path=os.path.join(models_path, "anomaly_detection")
        )
    
    def fetch_training_data(self, 
                          symbol: str, 
                          timeframe: str = '5m',
                          days_back: int = 90) -> pd.DataFrame:
        """Fetch historical data for training"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        
        query = """
            SELECT timestamp, open, high, low, close, volume
            FROM ohlcv_data
            WHERE symbol = ? AND timeframe = ?
            AND timestamp BETWEEN ? AND ?
            ORDER BY timestamp ASC
        """
        
        df = pd.read_sql_query(
            query,
            self.db.conn,
            params=(symbol, timeframe, start_date.isoformat(), end_date.isoformat())
        )
        
        if not df.empty:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df.set_index('timestamp', inplace=True)
            logger.info(f"Fetched {len(df)} rows of training data for {symbol}")
        else:
            logger.warning(f"No data found for {symbol} in the specified period")
        
        return df
    
    def train_price_prediction(self, df: pd.DataFrame, epochs: int = 50) -> Dict:
        """Train price prediction model"""
        logger.info("Starting price prediction model training...")
        
        if len(df) < 200:
            logger.error("Insufficient data for price prediction training (need at least 200 rows)")
            return {'status': 'failed', 'error': 'Insufficient data'}
        
        try:
            # Split data for training and validation
            train_size = int(len(df) * 0.8)
            train_df = df[:train_size]
            val_df = df[train_size:]
            
            # Train model
            history = self.price_predictor.train(train_df, epochs=epochs)
            
            # Evaluate on validation set
            eval_results = self.price_predictor.evaluate(val_df)
            
            logger.info(f"Price prediction training completed. Validation accuracy: {eval_results['accuracy']:.2%}")
            
            return {
                'status': 'success',
                'validation_accuracy': eval_results['accuracy'],
                'class_accuracies': eval_results['class_accuracies'],
                'samples_trained': train_size,
                'samples_validated': len(val_df)
            }
            
        except Exception as e:
            logger.error(f"Price prediction training failed: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    def train_pattern_recognition(self, df: pd.DataFrame, epochs: int = 30) -> Dict:
        """Train pattern recognition model"""
        logger.info("Starting pattern recognition model training...")
        
        if len(df) < 100:
            logger.error("Insufficient data for pattern recognition training")
            return {'status': 'failed', 'error': 'Insufficient data'}
        
        try:
            # Train CNN model
            history = self.pattern_recognizer.train_cnn(df, epochs=epochs)
            
            # Test pattern detection on recent data
            test_patterns = self.pattern_recognizer.detect_all_patterns(df.tail(100))
            
            patterns_found = sum(len(p) for p in test_patterns.values())
            
            logger.info(f"Pattern recognition training completed. Found {patterns_found} patterns in test data")
            
            return {
                'status': 'success',
                'patterns_detected': patterns_found,
                'pattern_types': list(test_patterns.keys()),
                'samples_trained': len(df)
            }
            
        except Exception as e:
            logger.error(f"Pattern recognition training failed: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    def train_anomaly_detection(self, df: pd.DataFrame, epochs: int = 50) -> Dict:
        """Train anomaly detection model"""
        logger.info("Starting anomaly detection model training...")
        
        if len(df) < 500:
            logger.error("Insufficient data for anomaly detection training (need at least 500 rows)")
            return {'status': 'failed', 'error': 'Insufficient data'}
        
        try:
            # Train model
            training_results = self.anomaly_detector.train(df, epochs=epochs)
            
            # Test on recent data
            test_df = df.tail(200)
            anomaly_results = self.anomaly_detector.detect_anomalies(test_df)
            anomaly_summary = self.anomaly_detector.get_anomaly_summary(anomaly_results)
            
            logger.info(f"Anomaly detection training completed. Found {anomaly_summary['total_anomalies']} anomalies in test data")
            
            return {
                'status': 'success',
                'threshold': training_results['threshold'],
                'test_anomalies': anomaly_summary['total_anomalies'],
                'anomaly_rate': anomaly_summary['anomaly_rate'],
                'anomaly_types': anomaly_summary['anomaly_types'],
                'samples_trained': len(df)
            }
            
        except Exception as e:
            logger.error(f"Anomaly detection training failed: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    def train_all_models(self, symbol: str, days_back: int = 90) -> Dict:
        """Train all ML models"""
        logger.info(f"Starting complete ML model training for {symbol}")
        
        # Fetch training data
        df = self.fetch_training_data(symbol, '5m', days_back)
        
        if df.empty:
            logger.error("No training data available")
            return {'status': 'failed', 'error': 'No data available'}
        
        results = {
            'symbol': symbol,
            'data_points': len(df),
            'date_range': f"{df.index[0]} to {df.index[-1]}",
            'models': {}
        }
        
        # Train each model
        results['models']['price_prediction'] = self.train_price_prediction(df)
        results['models']['pattern_recognition'] = self.train_pattern_recognition(df)
        results['models']['anomaly_detection'] = self.train_anomaly_detection(df)
        
        # Summary
        successful = sum(1 for m in results['models'].values() if m['status'] == 'success')
        results['summary'] = f"{successful}/3 models trained successfully"
        
        return results
    
    def evaluate_models(self, symbol: str, test_days: int = 7) -> Dict:
        """Evaluate all trained models on recent data"""
        logger.info(f"Evaluating ML models on recent {test_days} days of data")
        
        # Fetch test data
        df = self.fetch_training_data(symbol, '5m', test_days)
        
        if df.empty:
            logger.error("No test data available")
            return {'status': 'failed', 'error': 'No data available'}
        
        evaluation = {
            'symbol': symbol,
            'test_period': f"{df.index[0]} to {df.index[-1]}",
            'test_samples': len(df),
            'models': {}
        }
        
        # Evaluate price prediction
        if self.price_predictor.is_trained:
            try:
                eval_results = self.price_predictor.evaluate(df)
                evaluation['models']['price_prediction'] = {
                    'accuracy': eval_results['accuracy'],
                    'class_accuracies': eval_results['class_accuracies']
                }
            except Exception as e:
                evaluation['models']['price_prediction'] = {'error': str(e)}
        
        # Evaluate pattern recognition
        try:
            patterns = self.pattern_recognizer.detect_all_patterns(df)
            patterns_found = sum(len(p) for p in patterns.values())
            evaluation['models']['pattern_recognition'] = {
                'patterns_detected': patterns_found,
                'pattern_types': {k: len(v) for k, v in patterns.items() if v}
            }
        except Exception as e:
            evaluation['models']['pattern_recognition'] = {'error': str(e)}
        
        # Evaluate anomaly detection
        if self.anomaly_detector.is_trained:
            try:
                anomaly_results = self.anomaly_detector.detect_anomalies(df)
                anomaly_summary = self.anomaly_detector.get_anomaly_summary(anomaly_results)
                evaluation['models']['anomaly_detection'] = {
                    'anomalies_found': anomaly_summary['total_anomalies'],
                    'anomaly_rate': anomaly_summary['anomaly_rate'],
                    'types': anomaly_summary['anomaly_types']
                }
            except Exception as e:
                evaluation['models']['anomaly_detection'] = {'error': str(e)}
        
        return evaluation


def main():
    """Main training script"""
    parser = argparse.ArgumentParser(description='Train ML models for trading')
    parser.add_argument('--symbol', type=str, default='BTC/USDT', help='Trading symbol')
    parser.add_argument('--days', type=int, default=90, help='Days of historical data to use')
    parser.add_argument('--db', type=str, default='trading_data.db', help='Database path')
    parser.add_argument('--models', type=str, default='models', help='Models directory')
    parser.add_argument('--evaluate', action='store_true', help='Evaluate models after training')
    
    args = parser.parse_args()
    
    # Initialize trainer
    trainer = ModelTrainer(db_path=args.db, models_path=args.models)
    
    # Train models
    logger.info("="*50)
    logger.info("Starting ML Model Training")
    logger.info("="*50)
    
    results = trainer.train_all_models(args.symbol, args.days)
    
    # Print results
    print("\nTraining Results:")
    print("-"*50)
    print(f"Symbol: {results['symbol']}")
    print(f"Data Points: {results['data_points']}")
    print(f"Date Range: {results['date_range']}")
    print(f"\nModel Results:")
    
    for model_name, model_results in results['models'].items():
        print(f"\n{model_name}:")
        if model_results['status'] == 'success':
            print("  ✅ Training successful")
            for key, value in model_results.items():
                if key not in ['status', 'error']:
                    print(f"  - {key}: {value}")
        else:
            print(f"  ❌ Training failed: {model_results.get('error', 'Unknown error')}")
    
    print(f"\n{results['summary']}")
    
    # Evaluate if requested
    if args.evaluate:
        print("\n" + "="*50)
        print("Model Evaluation on Recent Data")
        print("="*50)
        
        eval_results = trainer.evaluate_models(args.symbol, test_days=7)
        
        print(f"\nEvaluation Period: {eval_results['test_period']}")
        print(f"Test Samples: {eval_results['test_samples']}")
        
        for model_name, model_eval in eval_results['models'].items():
            print(f"\n{model_name}:")
            if 'error' not in model_eval:
                for key, value in model_eval.items():
                    print(f"  - {key}: {value}")
            else:
                print(f"  ❌ Evaluation failed: {model_eval['error']}")


if __name__ == "__main__":
    main()