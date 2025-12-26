import sqlite3
from datetime import datetime
from pathlib import Path


class Database:
    def __init__(self, db_path="data/trading.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        self.init_database()

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def init_database(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Market data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS market_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp INTEGER NOT NULL,
                    exchange TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume REAL NOT NULL,
                    UNIQUE(timestamp, exchange, symbol)
                )
            """)
            
            # Create index for faster queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_market_data_symbol_timestamp 
                ON market_data(symbol, timestamp DESC)
            """)
            
            # Signals table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at INTEGER NOT NULL,
                    symbol TEXT NOT NULL,
                    exchange TEXT NOT NULL,
                    signal_type TEXT NOT NULL,
                    momentum_score REAL NOT NULL,
                    entry_price REAL NOT NULL,
                    stop_loss REAL,
                    take_profit REAL,
                    metadata TEXT
                )
            """)
            
            # Paper trades table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS paper_trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    signal_id INTEGER NOT NULL,
                    entry_time INTEGER NOT NULL,
                    entry_price REAL NOT NULL,
                    position_size REAL NOT NULL,
                    exit_time INTEGER,
                    exit_price REAL,
                    pnl_amount REAL,
                    pnl_percent REAL,
                    status TEXT NOT NULL DEFAULT 'open',
                    FOREIGN KEY (signal_id) REFERENCES signals(id)
                )
            """)
            
            # Performance metrics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL UNIQUE,
                    total_trades INTEGER NOT NULL DEFAULT 0,
                    winning_trades INTEGER NOT NULL DEFAULT 0,
                    losing_trades INTEGER NOT NULL DEFAULT 0,
                    total_pnl REAL NOT NULL DEFAULT 0,
                    win_rate REAL,
                    average_win REAL,
                    average_loss REAL,
                    sharpe_ratio REAL,
                    max_drawdown REAL
                )
            """)
            
            conn.commit()

    def insert_market_data(self, data_list):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany("""
                INSERT OR REPLACE INTO market_data 
                (timestamp, exchange, symbol, open, high, low, close, volume)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, data_list)
            conn.commit()

    def get_latest_price(self, symbol, exchange):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT close FROM market_data 
                WHERE symbol = ? AND exchange = ?
                ORDER BY timestamp DESC 
                LIMIT 1
            """, (symbol, exchange))
            result = cursor.fetchone()
            return result[0] if result else None
    
    def get_recent_trades(self, limit=50):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    pt.*, 
                    s.symbol,
                    s.exchange
                FROM paper_trades pt
                JOIN signals s ON pt.signal_id = s.id
                ORDER BY pt.entry_time DESC
                LIMIT ?
            """, (limit,))
            
            columns = [description[0] for description in cursor.description]
            trades = []
            for row in cursor.fetchall():
                trade = dict(zip(columns, row))
                trade['entry_time'] = datetime.fromtimestamp(trade['entry_time'])
                if trade['exit_time']:
                    trade['exit_time'] = datetime.fromtimestamp(trade['exit_time'])
                trades.append(trade)
            return trades
    
    def get_recent_signals(self, limit=50):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM signals
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,))
            
            columns = [description[0] for description in cursor.description]
            signals = []
            for row in cursor.fetchall():
                signal = dict(zip(columns, row))
                signal['timestamp'] = datetime.fromtimestamp(signal['created_at'])
                signal['score'] = signal['momentum_score']
                signal['price'] = signal['entry_price']
                signals.append(signal)
            return signals
    
    def get_performance_metrics(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get overall metrics
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_trades,
                    SUM(CASE WHEN pnl_amount > 0 THEN 1 ELSE 0 END) as winning_trades,
                    SUM(CASE WHEN pnl_amount < 0 THEN 1 ELSE 0 END) as losing_trades,
                    SUM(pnl_amount) as total_pnl,
                    AVG(CASE WHEN pnl_amount > 0 THEN pnl_percent ELSE NULL END) as avg_win_percent,
                    AVG(CASE WHEN pnl_amount < 0 THEN pnl_percent ELSE NULL END) as avg_loss_percent
                FROM paper_trades
                WHERE status = 'closed'
            """)
            
            result = cursor.fetchone()
            if not result or result[0] == 0:
                return {
                    'total_trades': 0,
                    'winning_trades': 0,
                    'losing_trades': 0,
                    'win_rate': 0,
                    'total_return': 0,
                    'sharpe_ratio': 0,
                    'max_drawdown': 0
                }
            
            total_trades = result[0]
            winning_trades = result[1] or 0
            losing_trades = result[2] or 0
            total_pnl = result[3] or 0
            
            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
            
            # Calculate total return percent (assuming $10,000 starting capital)
            total_return = (total_pnl / 10000 * 100) if total_pnl else 0
            
            # TODO: Calculate Sharpe ratio and max drawdown properly
            # For now, return simplified metrics
            return {
                'total_trades': total_trades,
                'winning_trades': winning_trades,
                'losing_trades': losing_trades,
                'win_rate': win_rate,
                'total_return': total_return,
                'sharpe_ratio': 0,  # Placeholder
                'max_drawdown': 0   # Placeholder
            }


# Create an alias for compatibility
DatabaseManager = Database