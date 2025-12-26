#!/usr/bin/env python3
"""
ML Models Setup Script
Quick setup for Phase 4 Machine Learning models
"""

import os
import sys
import logging
import subprocess
from datetime import datetime, timedelta

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def check_dependencies():
    """Check if ML dependencies are installed"""
    required_packages = {
        'tensorflow': '2.13.0',
        'transformers': '4.35.0',
        'torch': None  # Optional version
    }
    
    missing = []
    
    for package, version in required_packages.items():
        try:
            __import__(package)
            logger.info(f"✅ {package} is installed")
        except ImportError:
            missing.append(f"{package}=={version}" if version else package)
            logger.warning(f"❌ {package} is NOT installed")
    
    return missing


def install_dependencies(packages):
    """Install missing packages"""
    if not packages:
        return True
    
    logger.info("\nInstalling missing ML dependencies...")
    for package in packages:
        logger.info(f"Installing {package}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            logger.info(f"✅ {package} installed successfully")
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to install {package}: {e}")
            return False
    
    return True


def check_data_availability():
    """Check if we have enough historical data for training"""
    from data_collection.database import Database
    
    db = Database()
    
    # Check data for main symbols
    symbols = ['BTC/USDT', 'ETH/USDT']
    data_status = {}
    
    for symbol in symbols:
        query = """
            SELECT 
                COUNT(*) as count,
                MIN(timestamp) as oldest,
                MAX(timestamp) as newest
            FROM ohlcv_data
            WHERE symbol = ? AND timeframe = '5m'
        """
        
        result = db.conn.execute(query, (symbol,)).fetchone()
        
        if result and result[0] > 0:
            oldest = datetime.fromisoformat(result[1]) if result[1] else None
            newest = datetime.fromisoformat(result[2]) if result[2] else None
            days = (newest - oldest).days if oldest and newest else 0
            
            data_status[symbol] = {
                'count': result[0],
                'days': days,
                'sufficient': days >= 30
            }
        else:
            data_status[symbol] = {
                'count': 0,
                'days': 0,
                'sufficient': False
            }
    
    return data_status


def download_training_data(symbol='BTC/USDT', days=90):
    """Download historical data for training"""
    logger.info(f"\nDownloading {days} days of historical data for {symbol}...")
    
    try:
        subprocess.check_call([
            sys.executable, "main.py", "download",
            "--symbol", symbol,
            "--days", str(days)
        ])
        logger.info("✅ Data download completed")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"❌ Data download failed: {e}")
        return False


def train_ml_models(symbol='BTC/USDT', days=90):
    """Train all ML models"""
    logger.info(f"\nTraining ML models on {days} days of {symbol} data...")
    logger.info("This will take 2-6 hours on a laptop CPU. You can continue using your computer.")
    
    try:
        subprocess.check_call([
            sys.executable, "src/ml_poc/training/train_models.py",
            "--symbol", symbol,
            "--days", str(days),
            "--evaluate"
        ])
        logger.info("✅ ML model training completed!")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"❌ Model training failed: {e}")
        return False


def test_ml_integration():
    """Test if ML models are working"""
    logger.info("\nTesting ML integration...")
    
    try:
        from src.ml_poc.inference.ml_integration import MLTradingIntegration
        
        ml = MLTradingIntegration()
        signals = ml.get_ml_signals('BTC/USDT')
        
        if signals and signals.get('ml_confidence', 0) > 0:
            logger.info("✅ ML integration test passed!")
            logger.info(f"   - ML Confidence: {signals['ml_confidence']:.2%}")
            logger.info(f"   - Recommendation: {signals['recommendation']['action']}")
            return True
        else:
            logger.warning("⚠️ ML models may not be trained yet")
            return False
            
    except Exception as e:
        logger.error(f"❌ ML integration test failed: {e}")
        return False


def main():
    """Main setup flow"""
    print("="*60)
    print("🤖 ML Models Setup for Trading App - Phase 4")
    print("="*60)
    
    # Step 1: Check dependencies
    logger.info("\n1. Checking ML dependencies...")
    missing = check_dependencies()
    
    if missing:
        response = input(f"\nInstall missing packages {missing}? (y/n): ")
        if response.lower() == 'y':
            if not install_dependencies(missing):
                logger.error("Failed to install dependencies. Please install manually.")
                return
        else:
            logger.warning("ML features require these packages. Please install manually.")
            return
    
    # Step 2: Check data availability
    logger.info("\n2. Checking historical data availability...")
    data_status = check_data_availability()
    
    need_data = False
    for symbol, status in data_status.items():
        if status['sufficient']:
            logger.info(f"✅ {symbol}: {status['days']} days of data available")
        else:
            logger.warning(f"❌ {symbol}: Only {status['days']} days available (need 30+)")
            need_data = True
    
    # Step 3: Download data if needed
    if need_data:
        response = input("\nDownload 90 days of historical data? (y/n): ")
        if response.lower() == 'y':
            for symbol in ['BTC/USDT', 'ETH/USDT']:
                if not download_training_data(symbol, 90):
                    logger.error("Data download failed. Please check your connection.")
                    return
        else:
            logger.warning("ML models need at least 30 days of data for training.")
    
    # Step 4: Train models
    logger.info("\n3. ML Model Training")
    print("\nML model training will:")
    print("  - Train LSTM price prediction model")
    print("  - Train pattern recognition CNN")
    print("  - Train anomaly detection models")
    print("  - Download pre-trained sentiment models")
    print("\nEstimated time: 2-6 hours on laptop CPU")
    
    response = input("\nStart ML model training now? (y/n): ")
    if response.lower() == 'y':
        if train_ml_models('BTC/USDT', 90):
            logger.info("\n✅ ML models trained successfully!")
        else:
            logger.error("\n❌ Model training failed. Check logs for details.")
            return
    else:
        logger.info("\nYou can train models later with:")
        logger.info("python src/ml_poc/training/train_models.py --symbol BTC/USDT --days 90")
    
    # Step 5: Test integration
    test_ml_integration()
    
    # Final instructions
    print("\n" + "="*60)
    print("🎉 ML Setup Complete!")
    print("="*60)
    print("\nNext steps:")
    print("1. View ML predictions in dashboard: python start_dashboard.py")
    print("2. Enable ML in trading: python auto_trade_ensemble.py --enable-ml")
    print("3. Check ML performance: python src/ml_poc/tests/test_ml_models.py")
    print("\nFor more information, see: src/ml_poc/README.md")


if __name__ == "__main__":
    main()