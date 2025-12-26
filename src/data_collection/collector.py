import time
import logging
from datetime import datetime
from typing import List, Dict
import schedule

from src.data_collection.exchange_connector import ExchangeConnector
from src.database.schema import Database


class DataCollector:
    def __init__(self, exchanges: List[str] = None, symbols: List[str] = None):
        self.exchanges = exchanges or ['binance']
        self.symbols = symbols
        self.db = Database()
        self.connectors = {}
        self.logger = self._setup_logger()
        
        for exchange in self.exchanges:
            self.connectors[exchange] = ExchangeConnector(exchange)
            
    def _setup_logger(self):
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.INFO)
        
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        
        # File handler
        fh = logging.FileHandler('logs/collector.log')
        fh.setLevel(logging.DEBUG)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        ch.setFormatter(formatter)
        fh.setFormatter(formatter)
        
        logger.addHandler(ch)
        logger.addHandler(fh)
        
        return logger

    def collect_data(self):
        self.logger.info("Starting data collection cycle...")
        
        for exchange_name, connector in self.connectors.items():
            try:
                # Get symbols if not specified
                if not self.symbols:
                    self.logger.info(f"Fetching top symbols from {exchange_name}...")
                    symbols = connector.fetch_top_symbols(limit=20)
                else:
                    symbols = self.symbols
                
                # Collect data for each symbol
                for symbol in symbols:
                    try:
                        self.logger.debug(f"Collecting {symbol} from {exchange_name}")
                        
                        # Fetch recent candles
                        ohlcv_data = connector.fetch_ohlcv(symbol, timeframe='5m', limit=12)
                        
                        if ohlcv_data:
                            # Format and store data
                            formatted_data = connector.format_ohlcv_data(symbol, ohlcv_data)
                            self.db.insert_market_data(formatted_data)
                            self.logger.debug(f"Stored {len(formatted_data)} candles for {symbol}")
                        
                        time.sleep(0.5)  # Rate limiting
                        
                    except Exception as e:
                        self.logger.error(f"Error collecting {symbol} from {exchange_name}: {e}")
                        continue
                        
            except Exception as e:
                self.logger.error(f"Error with {exchange_name}: {e}")
                continue
                
        self.logger.info("Data collection cycle completed")

    def calculate_volume_spike(self, symbol: str, exchange: str, window_hours: int = 24) -> float:
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get current timestamp
            current_ts = int(time.time())
            window_start = current_ts - (window_hours * 3600)
            
            # Get recent volume data
            cursor.execute("""
                SELECT volume FROM market_data
                WHERE symbol = ? AND exchange = ? AND timestamp > ?
                ORDER BY timestamp DESC
            """, (symbol, exchange, window_start))
            
            volumes = [row[0] for row in cursor.fetchall()]
            
            if len(volumes) < 2:
                return 0.0
                
            # Calculate average volume (excluding most recent)
            avg_volume = sum(volumes[1:]) / len(volumes[1:])
            current_volume = volumes[0]
            
            # Calculate spike multiplier
            if avg_volume > 0:
                return current_volume / avg_volume
            return 0.0

    def run_continuous(self, interval_minutes: int = 5):
        self.logger.info(f"Starting continuous data collection every {interval_minutes} minutes")
        
        # Run once immediately
        self.collect_data()
        
        # Schedule periodic runs
        schedule.every(interval_minutes).minutes.do(self.collect_data)
        
        while True:
            schedule.run_pending()
            time.sleep(1)

    def run_once(self):
        self.collect_data()