import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# Database
DATABASE_PATH = DATA_DIR / "trading.db"

# Trading configuration
DEFAULT_SYMBOLS = [
    'BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT', 'XRP/USDT',
    'ADA/USDT', 'DOGE/USDT', 'AVAX/USDT', 'DOT/USDT', 'MATIC/USDT'
]

# Data collection
COLLECTION_INTERVAL_MINUTES = 5
CANDLE_TIMEFRAME = '5m'
CANDLES_TO_FETCH = 12  # 1 hour of 5-minute candles

# Trading strategy parameters
VOLUME_SPIKE_THRESHOLD = 3.0  # 3x average volume
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70
TAKE_PROFIT_PERCENT = 3.0
STOP_LOSS_PERCENT = 1.5

# Paper trading
INITIAL_BALANCE = 10000  # USD
MAX_POSITIONS = 5
POSITION_SIZE_PERCENT = 10  # 10% of portfolio per trade