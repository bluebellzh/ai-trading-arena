"""
Trailing Stop Loss Manager
Implements dynamic trailing stops with ATR-based adjustments
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import numpy as np
from src.database.schema import Database


class TrailingStopManager:
    """Manages trailing stop losses for open positions"""
    
    def __init__(self):
        self.db = Database()
        self.logger = logging.getLogger(__name__)
        
        # Default parameters
        self.default_trail_percent = 1.5  # 1.5% trailing stop
        self.breakeven_threshold = 1.0    # Move to breakeven at 1% profit
        self.atr_multiplier = 2.0         # ATR multiplier for dynamic stops
        
        # Initialize trailing stops table
        self._init_trailing_stops_table()
        
    def _init_trailing_stops_table(self):
        """Create trailing stops tracking table"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trailing_stops (
                    trade_id INTEGER PRIMARY KEY,
                    current_stop REAL NOT NULL,
                    highest_price REAL NOT NULL,
                    trail_percent REAL NOT NULL,
                    is_breakeven BOOLEAN DEFAULT 0,
                    last_updated INTEGER NOT NULL,
                    FOREIGN KEY (trade_id) REFERENCES paper_trades(id)
                )
            """)
            conn.commit()
    
    def initialize_trailing_stop(self, trade_id: int, entry_price: float, 
                               initial_stop: float, symbol: str) -> None:
        """Initialize trailing stop for a new position"""
        trail_percent = self._calculate_trail_percent(symbol)
        
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO trailing_stops 
                (trade_id, current_stop, highest_price, trail_percent, is_breakeven, last_updated)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                trade_id,
                initial_stop,
                entry_price,
                trail_percent,
                False,
                int(datetime.now().timestamp())
            ))
            conn.commit()
            
        self.logger.info(f"Initialized trailing stop for trade {trade_id}: "
                        f"Stop=${initial_stop:.2f}, Trail={trail_percent:.1f}%")
    
    def _calculate_trail_percent(self, symbol: str) -> float:
        """Calculate optimal trail percentage based on ATR"""
        try:
            # Get recent price data for ATR calculation
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT high, low, close
                    FROM market_data
                    WHERE symbol = ?
                    ORDER BY timestamp DESC
                    LIMIT 20
                """, (symbol,))
                
                data = cursor.fetchall()
                if len(data) < 14:
                    return self.default_trail_percent
                
                # Calculate ATR
                highs = np.array([row[0] for row in data])
                lows = np.array([row[1] for row in data])
                closes = np.array([row[2] for row in data])
                
                # True Range calculation
                high_low = highs - lows
                high_close = np.abs(highs[1:] - closes[:-1])
                low_close = np.abs(lows[1:] - closes[:-1])
                
                true_ranges = np.maximum(high_low[1:], np.maximum(high_close, low_close))
                atr = np.mean(true_ranges[-14:])  # 14-period ATR
                
                # Calculate trail percent based on ATR
                current_price = closes[0]
                atr_percent = (atr / current_price) * 100
                
                # Dynamic trail: ATR * multiplier, bounded between 0.5% and 3%
                trail_percent = np.clip(atr_percent * self.atr_multiplier, 0.5, 3.0)
                
                return trail_percent
                
        except Exception as e:
            self.logger.warning(f"Error calculating ATR for {symbol}: {e}")
            return self.default_trail_percent
    
    def update_trailing_stops(self) -> Dict[int, float]:
        """Update all trailing stops and return trades that hit stops"""
        trades_to_close = {}
        
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get all active trailing stops
            cursor.execute("""
                SELECT ts.trade_id, ts.current_stop, ts.highest_price, 
                       ts.trail_percent, ts.is_breakeven, ts.last_updated,
                       pt.signal_id, s.symbol, s.exchange
                FROM trailing_stops ts
                JOIN paper_trades pt ON ts.trade_id = pt.id
                JOIN signals s ON pt.signal_id = s.id
                WHERE pt.status = 'open'
            """)
            
            active_stops = cursor.fetchall()
            
            for row in active_stops:
                trade_id = row[0]
                current_stop = row[1]
                highest_price = row[2]
                trail_percent = row[3]
                is_breakeven = bool(row[4])
                symbol = row[7]
                exchange = row[8]
                
                # Get current price
                current_price = self.db.get_latest_price(symbol, exchange)
                if not current_price:
                    continue
                
                # Check if stop hit
                if current_price <= current_stop:
                    trades_to_close[trade_id] = current_stop
                    self.logger.info(f"Trailing stop hit for {symbol}: "
                                   f"Price=${current_price:.2f} <= Stop=${current_stop:.2f}")
                    continue
                
                # Update trailing stop if price has moved up
                new_highest = max(highest_price, current_price)
                new_stop = current_stop
                
                if current_price > highest_price:
                    # Price made new high, update trailing stop
                    new_stop = current_price * (1 - trail_percent / 100)
                    
                    # Only update if new stop is higher than current
                    if new_stop > current_stop:
                        # Check breakeven protection
                        if not is_breakeven and self._should_move_to_breakeven(trade_id, current_price):
                            entry_price = self._get_entry_price(trade_id)
                            new_stop = max(new_stop, entry_price * 1.001)  # Breakeven + 0.1%
                            is_breakeven = True
                            self.logger.info(f"Moving {symbol} to breakeven: Stop=${new_stop:.2f}")
                        
                        # Update the stop
                        cursor.execute("""
                            UPDATE trailing_stops
                            SET current_stop = ?, highest_price = ?, is_breakeven = ?, last_updated = ?
                            WHERE trade_id = ?
                        """, (new_stop, new_highest, is_breakeven, int(datetime.now().timestamp()), trade_id))
                        
                        self.logger.info(f"Updated trailing stop for {symbol}: "
                                       f"Stop=${new_stop:.2f} (was ${current_stop:.2f})")
            
            conn.commit()
        
        return trades_to_close
    
    def _should_move_to_breakeven(self, trade_id: int, current_price: float) -> bool:
        """Check if position should move to breakeven"""
        entry_price = self._get_entry_price(trade_id)
        if not entry_price:
            return False
            
        profit_percent = ((current_price - entry_price) / entry_price) * 100
        return profit_percent >= self.breakeven_threshold
    
    def _get_entry_price(self, trade_id: int) -> Optional[float]:
        """Get entry price for a trade"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT entry_price FROM paper_trades WHERE id = ?", (trade_id,))
            result = cursor.fetchone()
            return result[0] if result else None
    
    def get_trailing_stop_info(self, trade_id: int) -> Optional[Dict]:
        """Get current trailing stop information for a trade"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT current_stop, highest_price, trail_percent, is_breakeven
                FROM trailing_stops
                WHERE trade_id = ?
            """, (trade_id,))
            
            result = cursor.fetchone()
            if result:
                return {
                    'current_stop': result[0],
                    'highest_price': result[1],
                    'trail_percent': result[2],
                    'is_breakeven': bool(result[3])
                }
            return None
    
    def manually_adjust_trail(self, trade_id: int, new_trail_percent: float) -> bool:
        """Manually adjust trail percentage for a specific trade"""
        if new_trail_percent < 0.1 or new_trail_percent > 10:
            self.logger.warning(f"Invalid trail percent: {new_trail_percent}")
            return False
            
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE trailing_stops
                SET trail_percent = ?, last_updated = ?
                WHERE trade_id = ?
            """, (new_trail_percent, int(datetime.now().timestamp()), trade_id))
            
            if cursor.rowcount > 0:
                conn.commit()
                self.logger.info(f"Updated trail percent for trade {trade_id} to {new_trail_percent}%")
                return True
        
        return False