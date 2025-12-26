"""Leaderboard Calculator for Alpha Arena"""

from typing import List, Dict
from src.alpha_arena.core.ai_agent import AIAgent


class LeaderboardCalculator:
    """Calculates and maintains leaderboard rankings"""

    def calculate_rankings(self, agents: List[AIAgent]) -> List[Dict]:
        """
        Calculate current rankings based on portfolio values.

        Args:
            agents: List of AI agents

        Returns:
            List of rankings sorted by performance
        """
        rankings = []

        for agent in agents:
            total_return_pct = agent.portfolio.get_total_return_pct(agent.initial_balance)

            rankings.append({
                'agent_id': agent.agent_id,
                'name': agent.name,
                'model': agent.model_name,
                'total_value': agent.portfolio.total_value,
                'return_pct': total_return_pct,
                'cash': agent.portfolio.cash_balance,
                'unrealized_pnl': agent.portfolio.unrealized_pnl,
                'realized_pnl': agent.portfolio.realized_pnl,
                'num_positions': len(agent.portfolio.positions)
            })

        # Sort by total portfolio value (descending)
        rankings.sort(key=lambda x: x['total_value'], reverse=True)

        return rankings

    def get_top_performers(self, agents: List[AIAgent], n: int = 3) -> List[Dict]:
        """Get top N performing agents"""
        rankings = self.calculate_rankings(agents)
        return rankings[:n]

    def get_performance_comparison(self, agents: List[AIAgent]) -> Dict:
        """Get comparative performance statistics"""
        if not agents:
            return {}

        values = [agent.portfolio.total_value for agent in agents]
        returns = [agent.portfolio.get_total_return_pct(agent.initial_balance) for agent in agents]

        return {
            'best_value': max(values),
            'worst_value': min(values),
            'avg_value': sum(values) / len(values),
            'best_return': max(returns),
            'worst_return': min(returns),
            'avg_return': sum(returns) / len(returns),
            'spread': max(values) - min(values)
        }
