import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging

from ..database.schema import Database as DatabaseManager
import config

logger = logging.getLogger(__name__)

class AnalyticsDataCollector:
    """Collects and processes data for performance analytics"""
    
    def __init__(self):
        self.db = DatabaseManager()
        
    def get_strategy_performance_data(self, days: int = 30) -> pd.DataFrame:
        """Get strategy performance data for analysis"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        with self.db.get_connection() as conn:
            query = """
            SELECT 
                pt.id,
                s.symbol,
                s.signal_type as strategy_name,
                s.created_at as signal_time,
                COALESCE(s.momentum_score, 0.5) as confidence_score,
                pt.entry_time,
                pt.entry_price,
                pt.exit_time,
                pt.exit_price,
                pt.position_size,
                pt.pnl_amount,
                pt.pnl_percent,
                pt.status,
                s.take_profit,
                s.stop_loss
            FROM paper_trades pt
            JOIN signals s ON pt.signal_id = s.id
            WHERE datetime(pt.entry_time, 'unixepoch') >= ?
            ORDER BY pt.entry_time DESC
            """
            
            df = pd.read_sql_query(
                query, 
                conn, 
                params=(start_date.timestamp(),),
            )
            
        if not df.empty:
            # Convert Unix timestamps to datetime
            df['entry_datetime'] = pd.to_datetime(df['entry_time'], unit='s')
            df['exit_datetime'] = pd.to_datetime(df['exit_time'], unit='s', errors='coerce')
            df['signal_datetime'] = pd.to_datetime(df['signal_time'], unit='s')
            
            # Calculate trade duration in hours
            df['duration_hours'] = (df['exit_datetime'] - df['entry_datetime']).dt.total_seconds() / 3600
            
            # Add day of week and hour for timing analysis
            df['entry_day'] = df['entry_datetime'].dt.day_name()
            df['entry_hour'] = df['entry_datetime'].dt.hour
            
        return df
        
    def get_portfolio_history(self, days: int = 30) -> pd.DataFrame:
        """Get portfolio value history"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # Get all trades to calculate portfolio value over time
        trades_df = self.get_strategy_performance_data(days)
        
        if trades_df.empty:
            return pd.DataFrame()
            
        # Create daily portfolio snapshots
        date_range = pd.date_range(start=start_date.date(), end=end_date.date(), freq='D')
        portfolio_history = []
        
        initial_balance = config.INITIAL_BALANCE
        
        for date in date_range:
            # Get trades completed by this date
            completed_trades = trades_df[
                (trades_df['exit_datetime'].notna()) & 
                (trades_df['exit_datetime'].dt.date <= date.date())
            ]
            
            # Calculate cumulative P&L
            total_pnl = completed_trades['pnl_amount'].sum() if not completed_trades.empty else 0
            portfolio_value = initial_balance + total_pnl
            
            # Get open positions on this date
            open_trades = trades_df[
                (trades_df['entry_datetime'].dt.date <= date.date()) & 
                ((trades_df['exit_datetime'].isna()) | (trades_df['exit_datetime'].dt.date > date.date()))
            ]
            
            portfolio_history.append({
                'date': date,
                'portfolio_value': portfolio_value,
                'total_pnl': total_pnl,
                'completed_trades': len(completed_trades),
                'open_positions': len(open_trades),
                'cash_balance': portfolio_value - open_trades['position_size'].sum() if not open_trades.empty else portfolio_value
            })
            
        return pd.DataFrame(portfolio_history)
        
    def get_strategy_comparison_data(self) -> Dict[str, Dict]:
        """Get data for strategy comparison analysis"""
        trades_df = self.get_strategy_performance_data()
        
        if trades_df.empty:
            return {}
            
        strategy_stats = {}
        
        for strategy in trades_df['strategy_name'].unique():
            strategy_trades = trades_df[trades_df['strategy_name'] == strategy]
            completed_trades = strategy_trades[strategy_trades['status'] == 'closed']
            
            if completed_trades.empty:
                continue
                
            wins = completed_trades[completed_trades['pnl_amount'] > 0]
            losses = completed_trades[completed_trades['pnl_amount'] <= 0]
            
            strategy_stats[strategy] = {
                'total_trades': len(completed_trades),
                'win_rate': len(wins) / len(completed_trades) * 100 if len(completed_trades) > 0 else 0,
                'total_pnl': completed_trades['pnl_amount'].sum(),
                'avg_win': wins['pnl_amount'].mean() if not wins.empty else 0,
                'avg_loss': losses['pnl_amount'].mean() if not losses.empty else 0,
                'best_trade': completed_trades['pnl_amount'].max(),
                'worst_trade': completed_trades['pnl_amount'].min(),
                'avg_duration': completed_trades['duration_hours'].mean() if 'duration_hours' in completed_trades.columns else 0,
                'profit_factor': abs(wins['pnl_amount'].sum() / losses['pnl_amount'].sum()) if not losses.empty and losses['pnl_amount'].sum() != 0 else float('inf'),
                'avg_confidence': strategy_trades['confidence_score'].mean(),
                'recent_performance': completed_trades.tail(10)['pnl_amount'].mean() if len(completed_trades) >= 10 else completed_trades['pnl_amount'].mean()
            }
            
        return strategy_stats
        
    def get_risk_metrics(self, days: int = 30) -> Dict[str, float]:
        """Calculate risk metrics for the portfolio"""
        portfolio_df = self.get_portfolio_history(days)
        
        if portfolio_df.empty or len(portfolio_df) < 2:
            return {}
            
        # Calculate daily returns
        portfolio_df['daily_return'] = portfolio_df['portfolio_value'].pct_change()
        returns = portfolio_df['daily_return'].dropna()
        
        if returns.empty:
            return {}
            
        # Risk metrics
        risk_metrics = {
            'total_return': (portfolio_df['portfolio_value'].iloc[-1] / portfolio_df['portfolio_value'].iloc[0] - 1) * 100,
            'volatility': returns.std() * np.sqrt(252) * 100,  # Annualized volatility
            'sharpe_ratio': (returns.mean() * 252) / (returns.std() * np.sqrt(252)) if returns.std() > 0 else 0,
            'max_drawdown': self._calculate_max_drawdown(portfolio_df['portfolio_value']),
            'var_95': np.percentile(returns, 5) * 100,  # 95% Value at Risk
            'var_99': np.percentile(returns, 1) * 100,  # 99% Value at Risk
            'avg_daily_return': returns.mean() * 100,
            'best_day': returns.max() * 100,
            'worst_day': returns.min() * 100,
            'positive_days': (returns > 0).sum() / len(returns) * 100,
            'consecutive_losses': self._calculate_max_consecutive_losses(returns)
        }
        
        return risk_metrics
        
    def _calculate_max_drawdown(self, values: pd.Series) -> float:
        """Calculate maximum drawdown percentage"""
        peak = values.expanding().max()
        drawdown = (values - peak) / peak * 100
        return abs(drawdown.min())
        
    def _calculate_max_consecutive_losses(self, returns: pd.Series) -> int:
        """Calculate maximum consecutive losing days"""
        losing_days = returns < 0
        consecutive = 0
        max_consecutive = 0
        
        for loss in losing_days:
            if loss:
                consecutive += 1
                max_consecutive = max(max_consecutive, consecutive)
            else:
                consecutive = 0
                
        return max_consecutive
        
    def get_profit_attribution(self) -> Dict[str, Dict]:
        """Analyze profit attribution by various factors"""
        trades_df = self.get_strategy_performance_data()
        
        if trades_df.empty:
            return {}
            
        completed_trades = trades_df[trades_df['status'] == 'closed']
        
        if completed_trades.empty:
            return {}
            
        attribution = {
            'by_strategy': self._calculate_attribution(completed_trades, 'strategy_name'),
            'by_symbol': self._calculate_attribution(completed_trades, 'symbol'),
            'by_day_of_week': self._calculate_attribution(completed_trades, 'entry_day') if 'entry_day' in completed_trades.columns else {},
            'by_hour': self._calculate_attribution(completed_trades, 'entry_hour') if 'entry_hour' in completed_trades.columns else {},
            'by_confidence': self._calculate_confidence_attribution(completed_trades)
        }
        
        return attribution
        
    def _calculate_attribution(self, df: pd.DataFrame, group_by: str) -> Dict[str, Dict]:
        """Calculate profit attribution for a grouping factor"""
        attribution = {}
        total_pnl = df['pnl_amount'].sum()
        
        for group in df[group_by].unique():
            group_trades = df[df[group_by] == group]
            group_pnl = group_trades['pnl_amount'].sum()
            
            attribution[str(group)] = {
                'total_pnl': group_pnl,
                'contribution_pct': (group_pnl / total_pnl * 100) if total_pnl != 0 else 0,
                'trade_count': len(group_trades),
                'avg_pnl': group_pnl / len(group_trades) if len(group_trades) > 0 else 0,
                'win_rate': (group_trades['pnl_amount'] > 0).sum() / len(group_trades) * 100 if len(group_trades) > 0 else 0
            }
            
        return attribution
        
    def _calculate_confidence_attribution(self, df: pd.DataFrame) -> Dict[str, Dict]:
        """Calculate profit attribution by confidence score ranges"""
        if 'confidence_score' not in df.columns:
            return {}
            
        # Define confidence ranges
        df['confidence_range'] = pd.cut(
            df['confidence_score'], 
            bins=[0, 0.5, 0.7, 0.8, 0.9, 1.0],
            labels=['Low (0-50%)', 'Medium (50-70%)', 'High (70-80%)', 'Very High (80-90%)', 'Extreme (90-100%)']
        )
        
        return self._calculate_attribution(df, 'confidence_range')
        
    def get_performance_summary(self, days: int = 30) -> Dict[str, any]:
        """Get comprehensive performance summary"""
        trades_df = self.get_strategy_performance_data(days)
        portfolio_df = self.get_portfolio_history(days)
        strategy_stats = self.get_strategy_comparison_data()
        risk_metrics = self.get_risk_metrics(days)
        profit_attribution = self.get_profit_attribution()
        
        # Overall statistics
        completed_trades = trades_df[trades_df['status'] == 'closed'] if not trades_df.empty else pd.DataFrame()
        
        summary = {
            'period_days': days,
            'generated_at': datetime.now().isoformat(),
            'total_trades': len(completed_trades),
            'open_positions': len(trades_df[trades_df['status'] == 'open']) if not trades_df.empty else 0,
            'current_portfolio_value': portfolio_df['portfolio_value'].iloc[-1] if not portfolio_df.empty else config.INITIAL_BALANCE,
            'total_pnl': completed_trades['pnl_amount'].sum() if not completed_trades.empty else 0,
            'win_rate': (completed_trades['pnl_amount'] > 0).sum() / len(completed_trades) * 100 if not completed_trades.empty else 0,
            'best_strategy': max(strategy_stats.keys(), key=lambda k: strategy_stats[k]['total_pnl']) if strategy_stats else None,
            'strategy_performance': strategy_stats,
            'risk_metrics': risk_metrics,
            'profit_attribution': profit_attribution,
            'portfolio_history': portfolio_df.to_dict('records') if not portfolio_df.empty else [],
            'recent_trades': trades_df.head(10).to_dict('records') if not trades_df.empty else []
        }
        
        return summary