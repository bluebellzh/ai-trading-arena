import ccxt
import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging


class ExchangeConnector:
    def __init__(self, exchange_name: str = "binance"):
        self.exchange_name = exchange_name
        self.exchange = self._init_exchange(exchange_name)
        self.logger = logging.getLogger(__name__)
        
    def _init_exchange(self, exchange_name: str) -> ccxt.Exchange:
        exchange_class = getattr(ccxt, exchange_name)
        exchange = exchange_class({
            'enableRateLimit': True,
            'rateLimit': 1200,  # milliseconds between requests
        })
        return exchange

    def fetch_markets(self) -> Dict:
        try:
            return self.exchange.load_markets()
        except Exception as e:
            self.logger.error(f"Error loading markets: {e}")
            return {}

    def fetch_ohlcv(self, symbol: str, timeframe: str = '5m', limit: int = 100) -> List:
        try:
            return self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        except Exception as e:
            self.logger.error(f"Error fetching OHLCV for {symbol}: {e}")
            return []

    def fetch_ticker(self, symbol: str) -> Optional[Dict]:
        try:
            return self.exchange.fetch_ticker(symbol)
        except Exception as e:
            self.logger.error(f"Error fetching ticker for {symbol}: {e}")
            return None

    def fetch_top_symbols(self, quote_currency: str = 'USDT', limit: int = 20) -> List[str]:
        try:
            markets = self.fetch_markets()
            usdt_pairs = [
                symbol for symbol in markets 
                if symbol.endswith(f'/{quote_currency}') and markets[symbol]['active']
            ]
            
            # Fetch tickers to sort by volume
            tickers = {}
            for symbol in usdt_pairs[:100]:  # Check top 100 to find highest volume
                ticker = self.fetch_ticker(symbol)
                if ticker and ticker.get('quoteVolume'):
                    tickers[symbol] = ticker['quoteVolume']
                time.sleep(0.1)  # Rate limiting
            
            # Sort by volume and return top N
            sorted_symbols = sorted(tickers.items(), key=lambda x: x[1], reverse=True)
            return [symbol for symbol, _ in sorted_symbols[:limit]]
            
        except Exception as e:
            self.logger.error(f"Error fetching top symbols: {e}")
            # Fallback to popular pairs
            return [
                'BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT', 'XRP/USDT',
                'ADA/USDT', 'DOGE/USDT', 'AVAX/USDT', 'DOT/USDT', 'MATIC/USDT'
            ][:limit]

    def format_ohlcv_data(self, symbol: str, ohlcv_data: List) -> List[tuple]:
        formatted_data = []
        for candle in ohlcv_data:
            timestamp, open_price, high, low, close, volume = candle
            formatted_data.append((
                int(timestamp / 1000),  # Convert to seconds
                self.exchange_name,
                symbol,
                open_price,
                high,
                low,
                close,
                volume
            ))
        return formatted_data