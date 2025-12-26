#!/usr/bin/env python3
"""
Test ML predictions to verify they're working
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

def test_ml_predictions():
    logger.info("Testing ML predictions...")
    
    try:
        # Import after path is set
        from src.database.schema import Database
        from src.ml_poc.models.price_prediction import SimplePricePrediction
        from src.ml_poc.models.pattern_recognition import AdvancedPatternRecognition
        
        # Initialize database
        db = Database()
        
        # Fetch some recent data
        symbol = 'BTC/USDT'
        days = 7
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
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
            logger.error("No data found for testing!")
            return
        
        # Convert Unix timestamp to datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df.set_index('timestamp', inplace=True)
        
        logger.info(f"Loaded {len(df)} data points for testing")
        logger.info(f"Data range: {df.index[0]} to {df.index[-1]}")
        
        # Test price prediction
        logger.info("\n=== Testing Price Prediction ===")
        price_model = SimplePricePrediction(model_path="models/price_prediction")
        
        if price_model.load_model():
            logger.info("✅ Price prediction model loaded!")
            
            try:
                prediction = price_model.predict(df)
                logger.info(f"🔮 Price Prediction:")
                logger.info(f"   Direction: {prediction['predicted_direction']}")
                logger.info(f"   Up probability: {prediction['up_probability']:.2%}")
                logger.info(f"   Down probability: {prediction['down_probability']:.2%}")
                logger.info(f"   Sideways probability: {prediction['sideways_probability']:.2%}")
            except Exception as e:
                logger.error(f"❌ Price prediction failed: {e}")
        else:
            logger.warning("⚠️ Price prediction model not found - needs training")
        
        # Test pattern recognition
        logger.info("\n=== Testing Pattern Recognition ===")
        pattern_model = AdvancedPatternRecognition(model_path="models/pattern_recognition")
        
        try:
            patterns = pattern_model.detect_all_patterns(df.tail(100))
            total_patterns = sum(len(p) for p in patterns.values())
            logger.info(f"🔍 Pattern Recognition found {total_patterns} patterns:")
            
            for pattern_type, results in patterns.items():
                if results:
                    logger.info(f"   {pattern_type}: {len(results)} patterns")
                    # Show most confident pattern
                    best_pattern = max(results, key=lambda x: x.confidence)
                    logger.info(f"     Best: {best_pattern.direction} (confidence: {best_pattern.confidence:.2%})")
            
            if total_patterns == 0:
                logger.info("   No patterns detected in recent data")
                
        except Exception as e:
            logger.error(f"❌ Pattern recognition failed: {e}")
        
        # Show current price info
        current_price = df['close'].iloc[-1]
        price_change = ((current_price - df['close'].iloc[0]) / df['close'].iloc[0]) * 100
        
        logger.info(f"\n=== Market Summary ===")
        logger.info(f"Current {symbol} price: ${current_price:.2f}")
        logger.info(f"7-day change: {price_change:+.2f}%")
        logger.info(f"Recent high: ${df['high'].tail(24).max():.2f}")
        logger.info(f"Recent low: ${df['low'].tail(24).min():.2f}")
        
        logger.info("\n✅ ML predictions test completed!")
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_ml_predictions()