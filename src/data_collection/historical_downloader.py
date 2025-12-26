import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pandas as pd

from src.data_collection.exchange_connector import ExchangeConnector
from src.database.schema import Database
import config


class HistoricalDataDownloader:
    def __init__(self, exchange: str = 'binance'):
        self.exchange_name = exchange
        self.connector = ExchangeConnector(exchange)
        self.db = Database()
        self.logger = logging.getLogger(__name__)
        
    def download_historical_data(
        self, 
        symbols: List[str] = None, 
        days: int = 30,
        timeframe: str = '5m'
    ) -> Dict[str, int]:
        """Download historical data for multiple symbols"""
        
        if not symbols:
            symbols = config.DEFAULT_SYMBOLS[:10]  # Top 10 by default
            
        self.logger.info(f"Downloading {days} days of {timeframe} data for {len(symbols)} symbols...")
        
        stats = {
            'total_candles': 0,
            'symbols_processed': 0,
            'errors': 0
        }
        
        # Calculate how many candles we need
        if timeframe == '5m':
            candles_per_day = 288  # 24 * 60 / 5
        elif timeframe == '1h':
            candles_per_day = 24
        elif timeframe == '1d':
            candles_per_day = 1
        else:
            candles_per_day = 288
            
        total_candles = candles_per_day * days
        
        for symbol in symbols:
            try:
                self.logger.info(f"Downloading {symbol}...")
                
                # CCXT limit is usually 1000 candles per request
                batch_size = min(1000, total_candles)
                all_candles = []
                
                # Calculate start time
                end_time = int(datetime.now().timestamp() * 1000)
                
                # Download in batches going backwards
                remaining_candles = total_candles
                current_end = end_time
                
                while remaining_candles > 0:
                    # Fetch batch
                    candles = self.connector.exchange.fetch_ohlcv(
                        symbol,
                        timeframe=timeframe,
                        limit=min(batch_size, remaining_candles),
                        params={'endTime': current_end}
                    )
                    
                    if not candles:
                        break
                        
                    all_candles.extend(candles)
                    remaining_candles -= len(candles)
                    
                    # Move end time to before the oldest candle in this batch
                    if candles:
                        current_end = candles[0][0] - 1
                    
                    # Rate limiting
                    time.sleep(0.5)
                    
                    self.logger.debug(f"Downloaded {len(all_candles)}/{total_candles} candles for {symbol}")
                
                # Sort by timestamp (oldest first)
                all_candles.sort(key=lambda x: x[0])
                
                # Format and store
                if all_candles:
                    formatted_data = self.connector.format_ohlcv_data(symbol, all_candles)
                    self.db.insert_market_data(formatted_data)
                    stats['total_candles'] += len(formatted_data)
                    stats['symbols_processed'] += 1
                    self.logger.info(f"Stored {len(formatted_data)} candles for {symbol}")
                
            except Exception as e:
                self.logger.error(f"Error downloading {symbol}: {e}")
                stats['errors'] += 1
                continue
                
        self.logger.info(f"Download complete: {stats}")
        return stats
    
    def download_for_backtest(self, symbols: List[str] = None, days: int = 30):
        """Download data specifically for backtesting"""
        # Download 5m data for momentum calculation
        stats = self.download_historical_data(symbols, days, '5m')
        
        # Also download 1h data for longer-term trends
        self.logger.info("Downloading hourly data for trend analysis...")
        hourly_stats = self.download_historical_data(symbols, days, '1h')
        
        return {
            '5m_stats': stats,
            '1h_stats': hourly_stats
        }
    
    def get_available_date_range(self, symbol: str) -> Optional[Dict]:
        """Get the date range of available data for a symbol"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT MIN(timestamp), MAX(timestamp), COUNT(*)
                FROM market_data
                WHERE symbol = ?
            """, (symbol,))
            
            result = cursor.fetchone()
            if result and result[0]:
                return {
                    'symbol': symbol,
                    'start_date': datetime.fromtimestamp(result[0]),
                    'end_date': datetime.fromtimestamp(result[1]),
                    'candle_count': result[2]
                }
            return None