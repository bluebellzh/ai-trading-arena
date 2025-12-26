"""Performance Calculator for Alpha Arena"""

import numpy as np
from typing import List
from datetime import datetime

from src.alpha_arena.core.ai_agent import AIAgent
from src.alpha_arena.core.models import AgentPerformance
from src.alpha_arena.database.arena_db import ArenaDatabase


class PerformanceCalculator:
    """Calculates performance metrics for AI agents"""

    def calculate_performance(self, agent: AIAgent, db: ArenaDatabase) -> AgentPerformance:
        """
        Calculate comprehensive performance metrics for an agent.

        Args:
            agent: AI agent
            db: Database connection

        Returns:
            AgentPerformance object with all metrics
        """
        # Get agent statistics
        stats = db.get_agent_stats(agent.agent_id)
        trades = db.get_agent_trades(agent.agent_id, limit=1000)

        # Calculate win rate
        win_rate = self._calculate_win_rate(trades)

        # Calculate Sharpe ratio (simplified)
        sharpe_ratio = self._calculate_sharpe_ratio(agent, trades)

        # Calculate max drawdown
        max_drawdown = self._calculate_max_drawdown(agent, db)

        # Calculate new trading behavior statistics
        total_fees = self._calculate_total_fees(trades)
        avg_leverage = self._calculate_avg_leverage(trades)
        avg_confidence = self._calculate_avg_confidence(agent, db)
        biggest_win, biggest_loss = self._calculate_biggest_trades(trades)
        hold_times = self._calculate_hold_times(agent, db)

        return AgentPerformance(
            agent_id=agent.agent_id,
            agent_name=agent.name,
            total_value=agent.portfolio.total_value,
            total_return_pct=agent.portfolio.get_total_return_pct(agent.initial_balance),
            realized_pnl=agent.portfolio.realized_pnl,
            unrealized_pnl=agent.portfolio.unrealized_pnl,
            num_trades=stats['num_trades'],
            win_rate=win_rate,
            sharpe_ratio=sharpe_ratio,
            max_drawdown_pct=max_drawdown,
            current_positions=len(agent.portfolio.positions),
            last_updated=datetime.now(),
            total_fees_paid=total_fees,
            avg_leverage=avg_leverage,
            avg_confidence=avg_confidence,
            biggest_win=biggest_win,
            biggest_loss=biggest_loss,
            hold_time_long_pct=hold_times['long_pct'],
            hold_time_short_pct=hold_times['short_pct'],
            hold_time_flat_pct=hold_times['flat_pct']
        )

    def _calculate_win_rate(self, trades: List) -> float:
        """
        Calculate win rate from closed positions (CLOSE trades).

        Win rate = (Number of profitable closes) / (Total closes) * 100
        """
        if not trades:
            return 0.0

        # Count CLOSE trades (positions that were closed)
        close_trades = [t for t in trades if 'CLOSE' in t['action']]

        if not close_trades:
            return 0.0

        # Count profitable closes (realized_pnl > 0)
        profitable_closes = [t for t in close_trades if t.get('realized_pnl', 0) > 0]

        win_rate = (len(profitable_closes) / len(close_trades)) * 100
        return float(win_rate)

    def calculate_profit_factor(self, trades: List) -> float:
        """
        Calculate profit factor.

        Profit Factor = (Total Profit from Winning Trades) / (Total Loss from Losing Trades)

        > 1.0 = profitable overall
        < 1.0 = losing overall
        2.0+ = very good
        """
        if not trades:
            return 0.0

        close_trades = [t for t in trades if 'CLOSE' in t['action']]

        if not close_trades:
            return 0.0

        total_profit = sum([t.get('realized_pnl', 0) for t in close_trades if t.get('realized_pnl', 0) > 0])
        total_loss = abs(sum([t.get('realized_pnl', 0) for t in close_trades if t.get('realized_pnl', 0) < 0]))

        if total_loss == 0:
            return 999.99 if total_profit > 0 else 0.0

        return float(total_profit / total_loss)

    def calculate_expectancy(self, trades: List) -> float:
        """
        Calculate expectancy (average profit/loss per trade).

        Expectancy = (Win Rate × Avg Win) - (Loss Rate × Avg Loss)

        Positive = expect to make money over time
        Negative = expect to lose money over time
        """
        if not trades:
            return 0.0

        close_trades = [t for t in trades if 'CLOSE' in t['action']]

        if not close_trades:
            return 0.0

        winning_trades = [t for t in close_trades if t.get('realized_pnl', 0) > 0]
        losing_trades = [t for t in close_trades if t.get('realized_pnl', 0) < 0]

        if not winning_trades and not losing_trades:
            return 0.0

        win_rate = len(winning_trades) / len(close_trades) if close_trades else 0
        loss_rate = len(losing_trades) / len(close_trades) if close_trades else 0

        avg_win = sum([t['realized_pnl'] for t in winning_trades]) / len(winning_trades) if winning_trades else 0
        avg_loss = sum([t['realized_pnl'] for t in losing_trades]) / len(losing_trades) if losing_trades else 0

        expectancy = (win_rate * avg_win) - (loss_rate * abs(avg_loss))
        return float(expectancy)

    def _calculate_sharpe_ratio(self, agent: AIAgent, trades: List) -> float:
        """
        Calculate Sharpe ratio (risk-adjusted return).
        Simplified version using daily returns.
        """
        if not trades or len(trades) < 2:
            return 0.0

        # TODO: Calculate from portfolio value history
        # For now, return simplified version
        total_return = agent.portfolio.get_total_return_pct(agent.initial_balance)
        return total_return / 10.0  # Placeholder

    def _calculate_max_drawdown(self, agent: AIAgent, db: ArenaDatabase) -> float:
        """Calculate maximum drawdown percentage"""
        # Get portfolio history
        with db.get_connection() as conn:
            cursor = conn.execute("""
                SELECT total_value FROM arena_portfolios
                WHERE agent_id = ?
                ORDER BY timestamp
            """, (agent.agent_id,))
            values = [row[0] for row in cursor.fetchall()]

        if len(values) < 2:
            return 0.0

        # Calculate drawdowns
        peak = values[0]
        max_dd = 0.0

        for value in values:
            if value > peak:
                peak = value
            dd = ((value - peak) / peak) * 100
            if dd < max_dd:
                max_dd = dd

        return abs(max_dd)

    def _calculate_total_fees(self, trades: List) -> float:
        """Calculate total transaction fees paid"""
        if not trades:
            return 0.0

        total_fees = sum([t.get('fee', 0.0) for t in trades])
        return float(total_fees)

    def _calculate_avg_leverage(self, trades: List) -> float:
        """Calculate average leverage used across all trades"""
        if not trades:
            return 1.0

        # Only count LONG and SHORT trades (not CLOSE trades)
        open_trades = [t for t in trades if t['action'] in ['LONG', 'SHORT']]

        if not open_trades:
            return 1.0

        total_leverage = sum([t.get('leverage', 1.0) for t in open_trades])
        return float(total_leverage / len(open_trades))

    def _calculate_avg_confidence(self, agent: AIAgent, db: ArenaDatabase) -> float:
        """Calculate average decision confidence"""
        with db.get_connection() as conn:
            cursor = conn.execute("""
                SELECT AVG(confidence) as avg_conf
                FROM arena_decisions
                WHERE agent_id = ? AND confidence IS NOT NULL
            """, (agent.agent_id,))
            row = cursor.fetchone()

            if row and row[0] is not None:
                return float(row[0])

        return 0.0

    def _calculate_biggest_trades(self, trades: List) -> tuple:
        """Calculate biggest winning and losing trades"""
        if not trades:
            return (0.0, 0.0)

        close_trades = [t for t in trades if 'CLOSE' in t['action']]

        if not close_trades:
            return (0.0, 0.0)

        # Get all realized P&L values
        pnls = [t.get('realized_pnl', 0.0) for t in close_trades]

        if not pnls:
            return (0.0, 0.0)

        biggest_win = max(pnls)
        biggest_loss = min(pnls)

        return (float(biggest_win), float(biggest_loss))

    def _calculate_hold_times(self, agent: AIAgent, db: ArenaDatabase) -> dict:
        """
        Calculate percentage of time holding LONG, SHORT, or FLAT (no positions).

        This is calculated from portfolio snapshots taken every 5 minutes.
        """
        with db.get_connection() as conn:
            cursor = conn.execute("""
                SELECT positions_json FROM arena_portfolios
                WHERE agent_id = ?
                ORDER BY timestamp
            """, (agent.agent_id,))
            snapshots = cursor.fetchall()

        if not snapshots:
            return {'long_pct': 0.0, 'short_pct': 0.0, 'flat_pct': 100.0}

        long_count = 0
        short_count = 0
        flat_count = 0

        for snapshot in snapshots:
            positions_json = snapshot[0]

            if not positions_json or positions_json == '{}':
                flat_count += 1
                continue

            # Parse positions and determine if LONG or SHORT
            import json
            positions = json.loads(positions_json)

            if not positions:
                flat_count += 1
            else:
                # Check if any LONG positions
                has_long = any(p.get('direction') == 'LONG' for p in positions.values())
                # Check if any SHORT positions
                has_short = any(p.get('direction') == 'SHORT' for p in positions.values())

                if has_long:
                    long_count += 1
                elif has_short:
                    short_count += 1
                else:
                    flat_count += 1

        total = len(snapshots)
        if total == 0:
            return {'long_pct': 0.0, 'short_pct': 0.0, 'flat_pct': 100.0}

        return {
            'long_pct': float((long_count / total) * 100),
            'short_pct': float((short_count / total) * 100),
            'flat_pct': float((flat_count / total) * 100)
        }
