"""Arena Database Manager"""

import sqlite3
import json
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
import logging

from src.alpha_arena.core.models import Trade, TradingDecision, AgentPerformance


class ArenaDatabase:
    """Database manager for Alpha Arena"""

    def __init__(self, db_path: str = "data/alpha_arena.db"):
        self.db_path = db_path
        self.logger = logging.getLogger("AlphaArena.Database")
        self._init_database()

    def _init_database(self):
        """Initialize database schema"""
        # Ensure data directory exists
        Path(self.db_path).parent.mkdir(exist_ok=True, parents=True)

        # Read schema file
        schema_path = Path(__file__).parent / "schema.sql"
        with open(schema_path, 'r') as f:
            schema = f.read()

        # Create tables
        with self.get_connection() as conn:
            conn.executescript(schema)

        self.logger.info(f"Database initialized: {self.db_path}")

    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # Agent Management
    def register_agent(self, agent_id: str, name: str, model_name: str, initial_balance: float):
        """Register a new AI agent"""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO arena_agents (agent_id, name, model_name, initial_balance)
                VALUES (?, ?, ?, ?)
            """, (agent_id, name, model_name, initial_balance))
        self.logger.info(f"Registered agent: {name} ({model_name})")

    def get_active_agents(self) -> List[Dict]:
        """Get all active agents"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT agent_id, name, model_name, initial_balance
                FROM arena_agents
                WHERE is_active = TRUE
            """)
            return [dict(row) for row in cursor.fetchall()]

    # Portfolio Management
    def save_portfolio_snapshot(self, agent_id: str, cash: float, total_value: float,
                                 unrealized_pnl: float, realized_pnl: float, positions: Dict):
        """Save portfolio snapshot"""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO arena_portfolios
                (agent_id, cash_balance, total_value, unrealized_pnl, realized_pnl, positions_json)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (agent_id, cash, total_value, unrealized_pnl, realized_pnl, json.dumps(positions)))

    def load_latest_portfolio(self, agent_id: str) -> Optional[Dict]:
        """Load the most recent portfolio state for an agent"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT cash_balance, total_value, unrealized_pnl, realized_pnl, positions_json, timestamp
                FROM arena_portfolios
                WHERE agent_id = ?
                ORDER BY timestamp DESC
                LIMIT 1
            """, (agent_id,))
            row = cursor.fetchone()

            if row:
                return {
                    'cash_balance': row['cash_balance'],
                    'total_value': row['total_value'],
                    'unrealized_pnl': row['unrealized_pnl'],
                    'realized_pnl': row['realized_pnl'],
                    'positions': json.loads(row['positions_json']) if row['positions_json'] else {},
                    'timestamp': row['timestamp']
                }
            return None

    # Trading Decisions
    def save_decision(self, decision: TradingDecision) -> int:
        """Save AI trading decision"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO arena_decisions
                (agent_id, action, symbol, amount, reasoning, confidence)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (decision.agent_id, decision.action.value, decision.symbol,
                  decision.amount, decision.reasoning, decision.confidence))
            return cursor.lastrowid

    def save_filtered_decision(self, agent_id: str, action: str, symbol: str,
                                amount: float, reasoning: str, confidence: float,
                                filter_reason: str):
        """Save a filtered (rejected) trading decision for tracking"""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO arena_decisions
                (agent_id, action, symbol, amount, reasoning, confidence, filtered, filter_reason)
                VALUES (?, ?, ?, ?, ?, ?, TRUE, ?)
            """, (agent_id, action, symbol, amount, reasoning, confidence, filter_reason))

    def mark_decision_executed(self, decision_id: int):
        """Mark decision as executed"""
        with self.get_connection() as conn:
            conn.execute("""
                UPDATE arena_decisions SET executed = TRUE WHERE id = ?
            """, (decision_id,))

    # Trade Execution
    def save_trade(self, trade: Trade, decision_id: Optional[int] = None):
        """Save executed trade"""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO arena_trades
                (agent_id, decision_id, action, symbol, amount, price, value, reasoning, realized_pnl, entry_price, leverage, fee)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (trade.agent_id, decision_id, trade.action, trade.symbol,
                  trade.amount, trade.price, trade.value, trade.reasoning,
                  trade.realized_pnl, trade.entry_price, trade.leverage, trade.fee))
        self.logger.info(f"Saved trade: {trade.agent_id} {trade.action} {trade.amount:.6f} {trade.symbol} (fee: ${trade.fee:.2f})")

    def get_agent_trades(self, agent_id: str, limit: int = 50) -> List[Dict]:
        """Get recent trades for an agent"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM arena_trades
                WHERE agent_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (agent_id, limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_all_recent_trades(self, limit: int = 100) -> List[Dict]:
        """Get recent trades across all agents"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT t.*, a.name as agent_name
                FROM arena_trades t
                JOIN arena_agents a ON t.agent_id = a.agent_id
                ORDER BY t.timestamp DESC
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]

    # Performance Tracking
    def save_performance(self, perf: AgentPerformance):
        """Save performance metrics"""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO arena_performance
                (agent_id, total_value, total_return_pct, realized_pnl, unrealized_pnl,
                 num_trades, win_rate, sharpe_ratio, max_drawdown_pct, total_fees_paid,
                 avg_leverage, avg_confidence, biggest_win, biggest_loss,
                 hold_time_long_pct, hold_time_short_pct, hold_time_flat_pct)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (perf.agent_id, perf.total_value, perf.total_return_pct,
                  perf.realized_pnl, perf.unrealized_pnl, perf.num_trades,
                  perf.win_rate, perf.sharpe_ratio, perf.max_drawdown_pct, perf.total_fees_paid,
                  perf.avg_leverage, perf.avg_confidence, perf.biggest_win, perf.biggest_loss,
                  perf.hold_time_long_pct, perf.hold_time_short_pct, perf.hold_time_flat_pct))

    def get_latest_performance(self, agent_id: str) -> Optional[Dict]:
        """Get latest performance metrics for agent"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM arena_performance
                WHERE agent_id = ?
                ORDER BY timestamp DESC
                LIMIT 1
            """, (agent_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    # Leaderboard
    def save_leaderboard(self, rankings: List[Dict]):
        """Save current leaderboard rankings"""
        with self.get_connection() as conn:
            timestamp = datetime.now()
            for rank, agent_data in enumerate(rankings, 1):
                conn.execute("""
                    INSERT INTO arena_leaderboard
                    (agent_id, timestamp, rank, total_value, total_return_pct)
                    VALUES (?, ?, ?, ?, ?)
                """, (agent_data['agent_id'], timestamp, rank,
                      agent_data['total_value'], agent_data['return_pct']))

    def get_current_leaderboard(self) -> List[Dict]:
        """Get current leaderboard"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT l.rank, l.total_value, l.total_return_pct,
                       a.name, a.model_name, a.agent_id
                FROM arena_leaderboard l
                JOIN arena_agents a ON l.agent_id = a.agent_id
                WHERE l.timestamp = (SELECT MAX(timestamp) FROM arena_leaderboard)
                ORDER BY l.rank
            """)
            return [dict(row) for row in cursor.fetchall()]

    # Market Data
    def save_market_data(self, symbol: str, price: float, volume_24h: float,
                          price_change_24h: float, indicators: Dict):
        """Save market data snapshot"""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO arena_market_data
                (symbol, price, volume_24h, price_change_24h, indicators_json)
                VALUES (?, ?, ?, ?, ?)
            """, (symbol, price, volume_24h, price_change_24h, json.dumps(indicators)))

    # Portfolio Reviews
    def save_portfolio_review(self, agent_id: str, review_text: str,
                               cycle_number: int, portfolio_value: float):
        """Save AI agent's portfolio review/summary"""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO arena_portfolio_reviews
                (agent_id, review_text, cycle_number, portfolio_value)
                VALUES (?, ?, ?, ?)
            """, (agent_id, review_text, cycle_number, portfolio_value))

    def get_portfolio_reviews(self, agent_id: str, limit: int = 20) -> List[Dict]:
        """Get recent portfolio reviews for an agent"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT review_text, cycle_number, portfolio_value, timestamp
                FROM arena_portfolio_reviews
                WHERE agent_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (agent_id, limit))
            return [dict(row) for row in cursor.fetchall()]

    # Statistics
    def get_agent_stats(self, agent_id: str) -> Dict:
        """Get comprehensive statistics for an agent"""
        with self.get_connection() as conn:
            # Total trades
            cursor = conn.execute("""
                SELECT COUNT(*) as num_trades FROM arena_trades WHERE agent_id = ?
            """, (agent_id,))
            num_trades = cursor.fetchone()[0]

            # Win rate (simplified - need entry/exit matching for accurate calculation)
            cursor = conn.execute("""
                SELECT
                    COUNT(CASE WHEN action = 'SELL' THEN 1 END) as sells
                FROM arena_trades WHERE agent_id = ?
            """, (agent_id,))
            sells = cursor.fetchone()[0]

            return {
                'num_trades': num_trades,
                'num_sells': sells,
                'win_rate': 0.0  # Placeholder - calculate from matched trades
            }

    def get_filtered_decisions(self, agent_id: str, limit: int = 100) -> List[Dict]:
        """Get filtered (rejected) decisions for an agent"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT action, symbol, amount, confidence, filter_reason, timestamp
                FROM arena_decisions
                WHERE agent_id = ? AND filtered = TRUE
                ORDER BY timestamp DESC
                LIMIT ?
            """, (agent_id, limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_filter_statistics(self, agent_id: str, hours: int = 24) -> Dict:
        """Get statistics about filtered vs executed decisions"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT
                    COUNT(*) as total_decisions,
                    SUM(CASE WHEN filtered = TRUE THEN 1 ELSE 0 END) as filtered_count,
                    SUM(CASE WHEN executed = TRUE THEN 1 ELSE 0 END) as executed_count,
                    AVG(CASE WHEN filtered = TRUE THEN confidence END) as avg_confidence_filtered,
                    AVG(CASE WHEN executed = TRUE THEN confidence END) as avg_confidence_executed
                FROM arena_decisions
                WHERE agent_id = ?
                AND timestamp > datetime('now', '-' || ? || ' hours')
            """, (agent_id, hours))
            row = cursor.fetchone()

            if row:
                total = row['total_decisions'] or 0
                filtered = row['filtered_count'] or 0
                executed = row['executed_count'] or 0
                filter_rate = (filtered / total * 100) if total > 0 else 0.0

                return {
                    'total_decisions': total,
                    'filtered_count': filtered,
                    'executed_count': executed,
                    'filter_rate': round(filter_rate, 2),
                    'avg_confidence_filtered': round(row['avg_confidence_filtered'] or 0.0, 2),
                    'avg_confidence_executed': round(row['avg_confidence_executed'] or 0.0, 2)
                }

            return {
                'total_decisions': 0,
                'filtered_count': 0,
                'executed_count': 0,
                'filter_rate': 0.0,
                'avg_confidence_filtered': 0.0,
                'avg_confidence_executed': 0.0
            }
