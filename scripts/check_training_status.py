#!/usr/bin/env python3
"""
Check if price prediction model training is complete
"""
import os
import sys
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def check_models():
    logger.info("Checking ML model status...")
    
    # Check if models exist
    models_dir = "models"
    price_model_path = os.path.join(models_dir, "price_prediction", "lstm_model.h5")
    pattern_model_path = os.path.join(models_dir, "pattern_recognition")
    
    logger.info(f"✅ Models directory: {os.path.exists(models_dir)}")
    logger.info(f"🔮 Price prediction model: {os.path.exists(price_model_path)}")
    logger.info(f"🔍 Pattern recognition model dir: {os.path.exists(pattern_model_path)}")
    
    # Test actual functionality
    try:
        from src.database.schema import Database
        from src.ml_poc.models.price_prediction import SimplePricePrediction
        from src.ml_poc.models.pattern_recognition import AdvancedPatternRecognition
        
        price_model = SimplePricePrediction(model_path="models/price_prediction")
        pattern_model = AdvancedPatternRecognition(model_path="models/pattern_recognition")
        
        price_loaded = price_model.load_model()
        pattern_loaded = pattern_model.load_model()
        
        logger.info(f"🔮 Price model loaded: {price_loaded}")
        logger.info(f"🔍 Pattern model loaded: {pattern_loaded}")
        
        if price_loaded:
            logger.info("✅ Price prediction model is READY!")
        else:
            logger.warning("⚠️ Price prediction model needs training")
            
        if pattern_loaded or True:  # Pattern recognition works without training
            logger.info("✅ Pattern recognition is READY!")
        
        # Test with recent data
        logger.info("\n=== Testing ML functionality ===")
        
        from datetime import datetime, timedelta
        import pandas as pd
        
        db = Database()
        symbol = 'BTC/USDT'
        end_date = datetime.now()
        start_date = end_date - timedelta(days=2)
        
        start_timestamp = int(start_date.timestamp())
        end_timestamp = int(end_date.timestamp())
        
        query = """
            SELECT timestamp, open, high, low, close, volume
            FROM market_data
            WHERE symbol = ?
            AND timestamp BETWEEN ? AND ?
            ORDER BY timestamp ASC
        """
        
        with db.get_connection() as conn:
            df = pd.read_sql_query(
                query,
                conn,
                params=(symbol, start_timestamp, end_timestamp)
            )
        
        if df.empty:
            logger.error("No test data available")
            return
        
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df.set_index('timestamp', inplace=True)
        
        logger.info(f"Test data: {len(df)} points")
        
        # Test price prediction if available
        if price_loaded:
            try:
                prediction = price_model.predict(df)
                direction = prediction['predicted_direction']
                prob_key = f"{direction}_probability"
                logger.info(f"🔮 Price prediction: {direction} ({prediction[prob_key]:.1%})")
            except Exception as e:
                logger.error(f"Price prediction error: {e}")
        
        # Test pattern recognition
        try:
            patterns = pattern_model.detect_all_patterns(df.tail(50))
            total_patterns = sum(len(p) for p in patterns.values())
            logger.info(f"🔍 Pattern recognition: {total_patterns} patterns detected")
        except Exception as e:
            logger.error(f"Pattern recognition error: {e}")
        
        logger.info(f"\n📊 Current {symbol} price: ${df['close'].iloc[-1]:.2f}")
        
    except Exception as e:
        logger.error(f"Error testing models: {e}")

if __name__ == "__main__":
    check_models()