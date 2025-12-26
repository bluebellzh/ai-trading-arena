#!/usr/bin/env python3
"""
Complete training for price prediction model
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

def train_price_model():
    logger.info("Starting price prediction model training...")
    
    try:
        # Import after path is set
        from src.database.schema import Database
        from src.ml_poc.models.price_prediction import SimplePricePrediction
        
        # Initialize
        db = Database()
        price_model = SimplePricePrediction(model_path="models/price_prediction")
        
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
            logger.error("No data found! Please ensure market data is available")
            return False
        
        # Convert Unix timestamp to datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df.set_index('timestamp', inplace=True)
        
        logger.info(f"Loaded {len(df)} data points from {df.index[0]} to {df.index[-1]}")
        
        # Train with fewer epochs to avoid timeout
        logger.info("Training price prediction model (reduced epochs for stability)...")
        
        try:
            # Use fewer epochs to ensure completion
            history = price_model.train(df, epochs=15, batch_size=64)
            logger.info("✅ Price prediction model trained successfully!")
            
            # Quick evaluation on recent data
            eval_data = df.tail(1000)
            eval_results = price_model.evaluate(eval_data)
            logger.info(f"   Model accuracy: {eval_results['accuracy']:.2%}")
            logger.info(f"   Up accuracy: {eval_results['class_accuracies']['up']:.2%}")
            logger.info(f"   Down accuracy: {eval_results['class_accuracies']['down']:.2%}")
            logger.info(f"   Sideways accuracy: {eval_results['class_accuracies']['sideways']:.2%}")
            
            # Test prediction
            logger.info("\n🔮 Testing prediction on latest data...")
            prediction = price_model.predict(df)
            logger.info(f"   Predicted direction: {prediction['predicted_direction']}")
            logger.info(f"   Up probability: {prediction['up_probability']:.2%}")
            logger.info(f"   Down probability: {prediction['down_probability']:.2%}")
            logger.info(f"   Sideways probability: {prediction['sideways_probability']:.2%}")
            
            logger.info(f"\n✅ Price prediction model training completed successfully!")
            logger.info(f"   Model saved to: models/price_prediction/")
            return True
            
        except Exception as e:
            logger.error(f"Training failed: {e}")
            return False
        
    except Exception as e:
        logger.error(f"Setup failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = train_price_model()
    if success:
        logger.info("🎉 Training completed! You can now test with: python test_ml_predictions.py")
    else:
        logger.error("❌ Training failed. Check the logs above for details.")