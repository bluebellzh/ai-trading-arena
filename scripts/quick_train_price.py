#!/usr/bin/env python3
"""
Quick training for price prediction model (minimal epochs)
"""
import os
import sys
import logging
from datetime import datetime, timedelta
import tensorflow as tf

# Reduce TensorFlow verbosity
tf.get_logger().setLevel('ERROR')
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def quick_train():
    logger.info("Quick training price prediction model...")
    
    try:
        # Import after path is set
        from src.database.schema import Database
        from src.ml_poc.models.price_prediction import SimplePricePrediction
        
        # Initialize
        db = Database()
        price_model = SimplePricePrediction(model_path="models/price_prediction")
        
        # Fetch smaller dataset for quick training
        symbol = 'BTC/USDT'
        days = 30  # Reduced from 90
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        logger.info(f"Fetching {days} days of data for quick training...")
        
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
            logger.error("No data found!")
            return False
        
        # Convert Unix timestamp to datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df.set_index('timestamp', inplace=True)
        
        logger.info(f"Loaded {len(df)} data points")
        
        # Quick training with minimal epochs
        logger.info("Starting quick training (5 epochs only)...")
        
        try:
            # Train with very few epochs for demonstration
            history = price_model.train(df, epochs=5, batch_size=128)
            logger.info("✅ Quick training completed!")
            
            # Test prediction
            logger.info("Testing prediction...")
            prediction = price_model.predict(df)
            logger.info(f"   Direction: {prediction['predicted_direction']}")
            logger.info(f"   Confidence: {prediction[prediction['predicted_direction'] + '_probability']:.1%}")
            
            logger.info(f"\n✅ Price prediction model is now available!")
            logger.info(f"   Model saved to: models/price_prediction/")
            logger.info(f"   You can now run: python test_ml_predictions.py")
            return True
            
        except Exception as e:
            logger.error(f"Training failed: {e}")
            return False
        
    except Exception as e:
        logger.error(f"Setup failed: {e}")
        return False

if __name__ == "__main__":
    success = quick_train()
    if success:
        logger.info("🎉 Quick training successful! Price prediction model is ready.")
    else:
        logger.error("❌ Quick training failed.")