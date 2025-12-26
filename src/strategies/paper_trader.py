import json
from datetime import datetime
from typing import List, Dict, Optional
import logging

from src.database.schema import Database
from src.strategies.trailing_stop_manager import TrailingStopManager
from src.telegram_bot.notifier import notify_trade, notify_error
import config


class PaperTrader:
    def __init__(self, initial_balance: float = config.INITIAL_BALANCE):
        self.db = Database()
        self.trailing_stop_manager = TrailingStopManager()
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.positions = []
        self.logger = logging.getLogger(__name__)
        self._load_state()
        
    def _load_state(self):
        """Load existing positions from database"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM paper_trades 
                WHERE status = 'open'
            """)
            
            for row in cursor.fetchall():
                position = {
                    'id': row[0],
                    'signal_id': row[1],
                    'entry_time': row[2],
                    'entry_price': row[3],
                    'position_size': row[4],
                    'symbol': self._get_symbol_from_signal(row[1])
                }
                self.positions.append(position)
            
            # Calculate actual cash balance based on trades
            self._update_cash_balance()
    
    def _get_symbol_from_signal(self, signal_id: int) -> str:
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT symbol FROM signals WHERE id = ?", (signal_id,))
            result = cursor.fetchone()
            return result[0] if result else ""
    
    def _update_cash_balance(self):
        """Update cash balance based on actual trades"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Calculate total spent on open positions
            cursor.execute("""
                SELECT SUM(position_size) 
                FROM paper_trades 
                WHERE status = 'open'
            """)
            open_positions_cost = cursor.fetchone()[0] or 0
            
            # Calculate realized P&L from closed trades
            cursor.execute("""
                SELECT SUM(pnl_amount) 
                FROM paper_trades 
                WHERE status = 'closed'
            """)
            realized_pnl = cursor.fetchone()[0] or 0
            
            # Update cash balance
            self.balance = self.initial_balance - open_positions_cost + realized_pnl
    
    def can_open_position(self) -> bool:
        """Check if we can open a new position"""
        return len(self.positions) < config.MAX_POSITIONS
    
    def calculate_position_size(self) -> float:
        """Calculate position size based on portfolio percentage"""
        return self.balance * (config.POSITION_SIZE_PERCENT / 100)
    
    def open_position(self, signal_id: int, entry_price: float, symbol: str) -> Optional[int]:
        """Open a new paper trading position"""
        if not self.can_open_position():
            self.logger.warning(f"Max positions ({config.MAX_POSITIONS}) reached")
            return None
        
        position_size = self.calculate_position_size()
        
        if position_size > self.balance:
            self.logger.warning("Insufficient balance for new position")
            return None
        
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO paper_trades
                (signal_id, entry_time, entry_price, position_size, status)
                VALUES (?, ?, ?, ?, 'open')
            """, (
                signal_id,
                int(datetime.now().timestamp()),
                entry_price,
                position_size
            ))
            
            conn.commit()
            trade_id = cursor.lastrowid
            
            # Update local state
            self.balance -= position_size
            
            # Ensure balance consistency
            self._update_cash_balance()
            self.positions.append({
                'id': trade_id,
                'signal_id': signal_id,
                'entry_time': int(datetime.now().timestamp()),
                'entry_price': entry_price,
                'position_size': position_size,
                'symbol': symbol
            })
            
            self.logger.info(f"Opened position: {symbol} at ${entry_price:.2f}, size: ${position_size:.2f}")
            
            # Send trade notification
            try:
                quantity = position_size / entry_price
                notify_trade(
                    symbol=symbol,
                    action='buy',
                    price=entry_price,
                    quantity=quantity,
                    value=position_size,
                    strategy='QQE'
                )
            except Exception as e:
                self.logger.error(f"Failed to send trade notification: {e}")
            
            # Initialize trailing stop
            # Get initial stop loss from signal
            cursor.execute("SELECT stop_loss FROM signals WHERE id = ?", (signal_id,))
            result = cursor.fetchone()
            if result and result[0]:
                initial_stop = result[0]
                self.trailing_stop_manager.initialize_trailing_stop(
                    trade_id, entry_price, initial_stop, symbol
                )
            
            return trade_id
    
    def close_position(self, trade_id: int, exit_price: float) -> Optional[Dict]:
        """Close a paper trading position"""
        position = None
        for i, pos in enumerate(self.positions):
            if pos['id'] == trade_id:
                position = pos
                self.positions.pop(i)
                break
        
        if not position:
            self.logger.error(f"Position {trade_id} not found")
            return None
        
        # Calculate P&L
        entry_value = position['position_size']
        shares = entry_value / position['entry_price']
        exit_value = shares * exit_price
        pnl_amount = exit_value - entry_value
        pnl_percent = (pnl_amount / entry_value) * 100
        
        # Update balance
        self.balance += exit_value
        
        # Also update cash balance from database to ensure consistency
        self._update_cash_balance()
        
        # Update database
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE paper_trades
                SET exit_time = ?, exit_price = ?, pnl_amount = ?, 
                    pnl_percent = ?, status = 'closed'
                WHERE id = ?
            """, (
                int(datetime.now().timestamp()),
                exit_price,
                pnl_amount,
                pnl_percent,
                trade_id
            ))
            
            conn.commit()
        
        self.logger.info(
            f"Closed position: {position['symbol']} at ${exit_price:.2f}, "
            f"P&L: ${pnl_amount:.2f} ({pnl_percent:.2f}%)"
        )
        
        # Send trade notification
        try:
            shares = entry_value / position['entry_price']
            notify_trade(
                symbol=position['symbol'],
                action='sell',
                price=exit_price,
                quantity=shares,
                value=exit_value,
                strategy='QQE'
            )
        except Exception as e:
            self.logger.error(f"Failed to send trade notification: {e}")
        
        return {
            'trade_id': trade_id,
            'symbol': position['symbol'],
            'entry_price': position['entry_price'],
            'exit_price': exit_price,
            'pnl_amount': pnl_amount,
            'pnl_percent': pnl_percent
        }
    
    def check_stop_loss_take_profit(self) -> List[Dict]:
        """Check all positions for stop loss or take profit hits"""
        closed_trades = []
        
        # First, update and check trailing stops
        trades_hit_trailing = self.trailing_stop_manager.update_trailing_stops()
        for trade_id, stop_price in trades_hit_trailing.items():
            result = self.close_position(trade_id, stop_price)
            if result:
                result['exit_reason'] = 'trailing_stop'
                closed_trades.append(result)
        
        for position in self.positions[:]:  # Copy list to allow modification
            # Skip if already closed by trailing stop
            if position['id'] in trades_hit_trailing:
                continue
                
            # Get signal details
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT stop_loss, take_profit, symbol, exchange
                    FROM signals
                    WHERE id = ?
                """, (position['signal_id'],))
                
                signal = cursor.fetchone()
                if not signal:
                    continue
                
                original_stop_loss, take_profit, symbol, exchange = signal
                
                # Get current price
                current_price = self.db.get_latest_price(symbol, exchange)
                if not current_price:
                    continue
                
                # Get trailing stop info
                trailing_info = self.trailing_stop_manager.get_trailing_stop_info(position['id'])
                if trailing_info:
                    # Use trailing stop instead of original if it's higher
                    stop_loss = max(trailing_info['current_stop'], original_stop_loss)
                else:
                    stop_loss = original_stop_loss
                
                # Check stop loss (original or trailing)
                if current_price <= stop_loss:
                    self.logger.info(f"Stop loss hit for {symbol} at ${current_price:.2f}")
                    result = self.close_position(position['id'], current_price)
                    if result:
                        result['exit_reason'] = 'stop_loss'
                        closed_trades.append(result)
                
                # Check take profit
                elif current_price >= take_profit:
                    self.logger.info(f"Take profit hit for {symbol} at ${current_price:.2f}")
                    result = self.close_position(position['id'], current_price)
                    if result:
                        result['exit_reason'] = 'take_profit'
                        closed_trades.append(result)
        
        return closed_trades
    
    def get_portfolio_summary(self) -> Dict:
        """Get current portfolio summary"""
        # Ensure cash balance is up to date
        self._update_cash_balance()
        
        # Calculate unrealized P&L
        unrealized_pnl = 0
        position_details = []
        
        for position in self.positions:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT symbol, exchange FROM signals
                    WHERE id = ?
                """, (position['signal_id'],))
                
                signal = cursor.fetchone()
                if signal:
                    symbol, exchange = signal
                    current_price = self.db.get_latest_price(symbol, exchange)
                    
                    if current_price:
                        shares = position['position_size'] / position['entry_price']
                        current_value = shares * current_price
                        unrealized = current_value - position['position_size']
                        unrealized_pnl += unrealized
                        
                        position_details.append({
                            'symbol': symbol,
                            'entry_price': position['entry_price'],
                            'current_price': current_price,
                            'shares': shares,
                            'value': current_value,
                            'unrealized_pnl': unrealized,
                            'unrealized_pnl_percent': (unrealized / position['position_size']) * 100
                        })
        
        # Get realized P&L
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT SUM(pnl_amount) 
                FROM paper_trades 
                WHERE status = 'closed'
            """)
            realized_pnl = cursor.fetchone()[0] or 0
        
        # Calculate total portfolio value
        positions_value = sum(pos['value'] for pos in position_details)
        total_value = self.balance + positions_value
        total_pnl = realized_pnl + unrealized_pnl
        total_return = ((total_value - self.initial_balance) / self.initial_balance) * 100
        
        return {
            'cash_balance': self.balance,
            'positions_value': positions_value,
            'total_value': total_value,
            'initial_balance': self.initial_balance,
            'total_return': total_return,
            'unrealized_pnl': unrealized_pnl,
            'realized_pnl': realized_pnl,
            'total_pnl': total_pnl,
            'open_positions': len(self.positions),
            'max_positions': config.MAX_POSITIONS,
            'positions': position_details
        }
    
    def get_open_positions(self) -> List[Dict]:
        """Get all open positions with current market data"""
        open_positions = []
        
        for position in self.positions:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT s.symbol, s.exchange, s.stop_loss, s.take_profit
                    FROM signals s
                    WHERE s.id = ?
                """, (position['signal_id'],))
                
                signal = cursor.fetchone()
                if signal:
                    symbol, exchange, stop_loss, take_profit = signal
                    current_price = self.db.get_latest_price(symbol, exchange)
                    
                    if current_price:
                        shares = position['position_size'] / position['entry_price']
                        current_value = shares * current_price
                        pnl = current_value - position['position_size']
                        pnl_percent = (pnl / position['position_size']) * 100
                        
                        # Get trailing stop info
                        trailing_info = self.trailing_stop_manager.get_trailing_stop_info(position['id'])
                        
                        position_data = {
                            'id': position['id'],
                            'symbol': symbol,
                            'entry_price': position['entry_price'],
                            'current_price': current_price,
                            'quantity': shares,
                            'position_size': position['position_size'],
                            'current_value': current_value,
                            'pnl': pnl,
                            'pnl_percent': pnl_percent,
                            'stop_loss': stop_loss,
                            'take_profit': take_profit,
                            'entry_time': datetime.fromtimestamp(position['entry_time'])
                        }
                        
                        # Add trailing stop info if available
                        if trailing_info:
                            position_data['trailing_stop'] = trailing_info['current_stop']
                            position_data['highest_price'] = trailing_info['highest_price']
                            position_data['trail_percent'] = trailing_info['trail_percent']
                            position_data['is_breakeven'] = trailing_info['is_breakeven']
                            # Use trailing stop if it's higher than original
                            position_data['effective_stop'] = max(trailing_info['current_stop'], stop_loss)
                        else:
                            position_data['effective_stop'] = stop_loss
                        
                        open_positions.append(position_data)
        
        return open_positions