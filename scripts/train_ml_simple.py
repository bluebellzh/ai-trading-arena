#!/usr/bin/env python3
"""
Simple ML training script for quick start
"""
import os
import sys
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    logger.info("Starting ML model training...")
    
    try:
        # Import after path is set
        from src.database.schema import Database
        from src.ml_poc.models.price_prediction import SimplePricePrediction
        from src.ml_poc.models.pattern_recognition import AdvancedPatternRecognition
        from src.ml_poc.models.anomaly_detection import SimpleAnomalyDetection
        
        # Initialize database
        db = Database()
        
        # Fetch training data
        symbol = 'BTC/USDT'
        days = 90
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        logger.info(f"Fetching {days} days of data for {symbol}...")
        
        # Convert dates to Unix timestamps
        start_timestamp = int(start_date.timestamp())
        end_timestamp = int(end_date.timestamp())
        
        query = """
            SELECT timestamp, open, high, low, close, volume
            FROM market_data
            WHERE symbol = ?
            AND timestamp BETWEEN ? AND ?
            ORDER BY timestamp ASC
        """
        
        import pandas as pd
        with db.get_connection() as conn:
            df = pd.read_sql_query(
                query,
                conn,
                params=(symbol, start_timestamp, end_timestamp)
            )
        
        if df.empty:
            logger.error("No data found! Please run: python main.py download --days 90")
            return
        
        # Convert Unix timestamp to datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df.set_index('timestamp', inplace=True)
        
        logger.info(f"Loaded {len(df)} data points from {df.index[0]} to {df.index[-1]}")
        
        # Train price prediction model
        logger.info("\n1. Training Price Prediction Model...")
        price_model = SimplePricePrediction(model_path="models/price_prediction")
        
        try:
            history = price_model.train(df, epochs=30, batch_size=32)
            logger.info("✅ Price prediction model trained successfully!")
            
            # Evaluate
            eval_results = price_model.evaluate(df.tail(1000))
            logger.info(f"   Accuracy: {eval_results['accuracy']:.2%}")
        except Exception as e:
            logger.error(f"❌ Price prediction training failed: {e}")
        
        # Train pattern recognition (simplified)
        logger.info("\n2. Training Pattern Recognition...")
        pattern_model = AdvancedPatternRecognition(model_path="models/pattern_recognition")
        
        try:
            # Test pattern detection without CNN training
            patterns = pattern_model.detect_all_patterns(df.tail(200))
            patterns_found = sum(len(p) for p in patterns.values())
            logger.info(f"✅ Pattern recognition working! Found {patterns_found} patterns")
        except Exception as e:
            logger.error(f"❌ Pattern recognition failed: {e}")
        
        # Train anomaly detection
        logger.info("\n3. Training Anomaly Detection Model...")
        anomaly_model = SimpleAnomalyDetection(model_path="models/anomaly_detection")
        
        try:
            training_results = anomaly_model.train(df, epochs=30)
            logger.info("✅ Anomaly detection model trained successfully!")
            logger.info(f"   Threshold: {training_results['threshold']:.4f}")
        except Exception as e:
            logger.error(f"❌ Anomaly detection training failed: {e}")
        
        logger.info("\n✅ ML model training complete!")
        logger.info("\nNext steps:")
        logger.info("1. Start the dashboard: python start_dashboard.py")
        logger.info("2. Enable ML in trading: python auto_trade_ensemble.py --enable-ml")
        
    except Exception as e:
        logger.error(f"Training failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()