import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging
from scipy import stats
from dataclasses import dataclass

from .data_collector import AnalyticsDataCollector

logger = logging.getLogger(__name__)

@dataclass
class StrategyMetrics:
    """Container for strategy performance metrics"""
    name: str
    total_trades: int
    win_rate: float
    total_pnl: float
    avg_trade: float
    profit_factor: float
    max_drawdown: float
    sharpe_ratio: float
    avg_duration: float
    consistency_score: float
    risk_adjusted_return: float
    
class StrategyAnalyzer:
    """Advanced strategy comparison and analysis"""
    
    def __init__(self):
        self.data_collector = AnalyticsDataCollector()
        
    def compare_strategies(self, days: int = 30) -> Dict[str, StrategyMetrics]:
        """Compare all strategies with comprehensive metrics"""
        trades_df = self.data_collector.get_strategy_performance_data(days)
        
        if trades_df.empty:
            return {}
            
        strategy_metrics = {}
        
        for strategy in trades_df['strategy_name'].unique():
            metrics = self._calculate_strategy_metrics(trades_df, strategy)
            strategy_metrics[strategy] = metrics
            
        return strategy_metrics
        
    def _calculate_strategy_metrics(self, trades_df: pd.DataFrame, strategy_name: str) -> StrategyMetrics:
        """Calculate comprehensive metrics for a strategy"""
        strategy_trades = trades_df[trades_df['strategy_name'] == strategy_name]
        completed_trades = strategy_trades[strategy_trades['status'] == 'closed']
        
        if completed_trades.empty:
            return StrategyMetrics(
                name=strategy_name,
                total_trades=0,
                win_rate=0,
                total_pnl=0,
                avg_trade=0,
                profit_factor=0,
                max_drawdown=0,
                sharpe_ratio=0,
                avg_duration=0,
                consistency_score=0,
                risk_adjusted_return=0
            )
            
        # Basic metrics
        wins = completed_trades[completed_trades['pnl_amount'] > 0]
        losses = completed_trades[completed_trades['pnl_amount'] <= 0]
        
        total_trades = len(completed_trades)
        win_rate = len(wins) / total_trades * 100 if total_trades > 0 else 0
        total_pnl = completed_trades['pnl_amount'].sum()
        avg_trade = total_pnl / total_trades if total_trades > 0 else 0
        
        # Profit factor
        gross_profit = wins['pnl_amount'].sum() if not wins.empty else 0
        gross_loss = abs(losses['pnl_amount'].sum()) if not losses.empty else 0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Risk metrics
        max_drawdown = self._calculate_strategy_drawdown(completed_trades)
        sharpe_ratio = self._calculate_sharpe_ratio(completed_trades['pnl_amount'])
        
        # Duration analysis
        avg_duration = completed_trades['duration_hours'].mean() if 'duration_hours' in completed_trades.columns else 0
        
        # Consistency score (based on variance of returns)
        consistency_score = self._calculate_consistency_score(completed_trades['pnl_amount'])
        
        # Risk-adjusted return
        risk_adjusted_return = self._calculate_risk_adjusted_return(total_pnl, max_drawdown, total_trades)
        
        return StrategyMetrics(
            name=strategy_name,
            total_trades=total_trades,
            win_rate=win_rate,
            total_pnl=total_pnl,
            avg_trade=avg_trade,
            profit_factor=profit_factor,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
            avg_duration=avg_duration,
            consistency_score=consistency_score,
            risk_adjusted_return=risk_adjusted_return
        )
        
    def _calculate_strategy_drawdown(self, trades: pd.DataFrame) -> float:
        """Calculate maximum drawdown for a strategy"""
        if trades.empty:
            return 0
            
        # Sort by time and calculate cumulative P&L
        trades_sorted = trades.sort_values('entry_time')
        cumulative_pnl = trades_sorted['pnl_amount'].cumsum()
        
        # Calculate drawdown
        peak = cumulative_pnl.expanding().max()
        drawdown = (cumulative_pnl - peak) / peak.abs() * 100
        
        return abs(drawdown.min()) if not drawdown.empty else 0
        
    def _calculate_sharpe_ratio(self, returns: pd.Series) -> float:
        """Calculate Sharpe ratio for trade returns"""
        if returns.empty or returns.std() == 0:
            return 0
            
        return returns.mean() / returns.std() * np.sqrt(252)  # Annualized
        
    def _calculate_consistency_score(self, returns: pd.Series) -> float:
        """Calculate consistency score (0-100, higher is more consistent)"""
        if returns.empty or len(returns) < 3:
            return 0
            
        # Use coefficient of variation (inverted and normalized)
        cv = abs(returns.std() / returns.mean()) if returns.mean() != 0 else float('inf')
        
        # Convert to 0-100 score (lower CV = higher consistency)
        consistency = max(0, 100 - min(cv * 10, 100))
        
        return consistency
        
    def _calculate_risk_adjusted_return(self, total_pnl: float, max_drawdown: float, trades: int) -> float:
        """Calculate risk-adjusted return score"""
        if trades == 0 or max_drawdown == 0:
            return 0
            
        # Calmar ratio variation: return / max drawdown, adjusted for trade frequency
        base_ratio = total_pnl / max_drawdown if max_drawdown > 0 else 0
        frequency_adjustment = min(1.0, trades / 30)  # Favor strategies with more trades
        
        return base_ratio * frequency_adjustment
        
    def rank_strategies(self, days: int = 30) -> List[Tuple[str, float]]:
        """Rank strategies by overall performance score"""
        strategy_metrics = self.compare_strategies(days)
        
        if not strategy_metrics:
            return []
            
        strategy_scores = []
        
        for name, metrics in strategy_metrics.items():
            # Composite score considering multiple factors
            score = self._calculate_composite_score(metrics)
            strategy_scores.append((name, score))
            
        # Sort by score (highest first)
        return sorted(strategy_scores, key=lambda x: x[1], reverse=True)
        
    def _calculate_composite_score(self, metrics: StrategyMetrics) -> float:
        """Calculate composite performance score"""
        if metrics.total_trades == 0:
            return 0
            
        # Weighted scoring system
        weights = {
            'profitability': 0.3,    # Total P&L normalized
            'win_rate': 0.2,         # Win rate
            'risk_adjusted': 0.25,   # Risk-adjusted return
            'consistency': 0.15,     # Consistency score
            'profit_factor': 0.1     # Profit factor
        }
        
        # Normalize metrics to 0-100 scale
        profitability_score = max(0, min(100, metrics.total_pnl / 100 + 50))  # Centered around $0
        win_rate_score = metrics.win_rate
        risk_adjusted_score = max(0, min(100, metrics.risk_adjusted_return * 10 + 50))
        consistency_score = metrics.consistency_score
        profit_factor_score = max(0, min(100, (metrics.profit_factor - 1) * 50)) if metrics.profit_factor != float('inf') else 100
        
        composite_score = (
            weights['profitability'] * profitability_score +
            weights['win_rate'] * win_rate_score +
            weights['risk_adjusted'] * risk_adjusted_score +
            weights['consistency'] * consistency_score +
            weights['profit_factor'] * profit_factor_score
        )
        
        return composite_score
        
    def get_strategy_recommendations(self, days: int = 30) -> Dict[str, str]:
        """Get recommendations for strategy allocation"""
        rankings = self.rank_strategies(days)
        strategy_metrics = self.compare_strategies(days)
        
        if not rankings:
            return {'recommendation': 'No sufficient data for recommendations'}
            
        recommendations = {
            'best_overall': rankings[0][0] if rankings else None,
            'most_consistent': max(strategy_metrics.keys(), key=lambda k: strategy_metrics[k].consistency_score) if strategy_metrics else None,
            'best_risk_adjusted': max(strategy_metrics.keys(), key=lambda k: strategy_metrics[k].risk_adjusted_return) if strategy_metrics else None,
            'highest_win_rate': max(strategy_metrics.keys(), key=lambda k: strategy_metrics[k].win_rate) if strategy_metrics else None
        }
        
        # Generate allocation suggestions
        if len(rankings) >= 3:
            top_3 = rankings[:3]
            total_score = sum(score for _, score in top_3)
            
            if total_score > 0:
                allocations = {}
                for strategy, score in top_3:
                    allocation = (score / total_score) * 100
                    allocations[strategy] = round(allocation, 1)
                    
                recommendations['suggested_allocation'] = allocations
                
        return recommendations
        
    def analyze_strategy_evolution(self, strategy_name: str, days: int = 30, window: int = 7) -> Dict[str, List]:
        """Analyze how a strategy's performance evolves over time"""
        trades_df = self.data_collector.get_strategy_performance_data(days)
        
        if trades_df.empty:
            return {}
            
        strategy_trades = trades_df[
            (trades_df['strategy_name'] == strategy_name) & 
            (trades_df['status'] == 'closed')
        ].sort_values('entry_time')
        
        if len(strategy_trades) < window:
            return {}
            
        evolution = {
            'dates': [],
            'cumulative_pnl': [],
            'rolling_win_rate': [],
            'rolling_avg_trade': [],
            'rolling_sharpe': []
        }
        
        for i in range(window, len(strategy_trades) + 1):
            window_trades = strategy_trades.iloc[i-window:i]
            
            evolution['dates'].append(window_trades['entry_datetime'].iloc[-1].isoformat())
            evolution['cumulative_pnl'].append(strategy_trades.iloc[:i]['pnl_amount'].sum())
            
            wins = (window_trades['pnl_amount'] > 0).sum()
            evolution['rolling_win_rate'].append(wins / window * 100)
            evolution['rolling_avg_trade'].append(window_trades['pnl_amount'].mean())
            evolution['rolling_sharpe'].append(self._calculate_sharpe_ratio(window_trades['pnl_amount']))
            
        return evolution
        
    def detect_strategy_anomalies(self, days: int = 30) -> Dict[str, List[str]]:
        """Detect potential issues with strategies"""
        strategy_metrics = self.compare_strategies(days)
        anomalies = {}
        
        for name, metrics in strategy_metrics.items():
            strategy_anomalies = []
            
            # Check for concerning patterns
            if metrics.win_rate < 30:
                strategy_anomalies.append(f"Low win rate: {metrics.win_rate:.1f}%")
                
            if metrics.max_drawdown > 15:
                strategy_anomalies.append(f"High drawdown: {metrics.max_drawdown:.1f}%")
                
            if metrics.profit_factor < 1.2 and metrics.profit_factor != float('inf'):
                strategy_anomalies.append(f"Low profit factor: {metrics.profit_factor:.2f}")
                
            if metrics.consistency_score < 40:
                strategy_anomalies.append(f"Inconsistent performance: {metrics.consistency_score:.1f}/100")
                
            if metrics.total_trades < 5:
                strategy_anomalies.append(f"Insufficient trade sample: {metrics.total_trades} trades")
                
            if strategy_anomalies:
                anomalies[name] = strategy_anomalies
                
        return anomalies
        
    def generate_strategy_report(self, days: int = 30) -> Dict[str, any]:
        """Generate comprehensive strategy analysis report"""
        strategy_metrics = self.compare_strategies(days)
        rankings = self.rank_strategies(days)
        recommendations = self.get_strategy_recommendations(days)
        anomalies = self.detect_strategy_anomalies(days)
        
        report = {
            'analysis_period': days,
            'generated_at': datetime.now().isoformat(),
            'strategy_metrics': {name: {
                'total_trades': m.total_trades,
                'win_rate': round(m.win_rate, 1),
                'total_pnl': round(m.total_pnl, 2),
                'avg_trade': round(m.avg_trade, 2),
                'profit_factor': round(m.profit_factor, 2) if m.profit_factor != float('inf') else 'Infinite',
                'max_drawdown': round(m.max_drawdown, 1),
                'sharpe_ratio': round(m.sharpe_ratio, 2),
                'consistency_score': round(m.consistency_score, 1),
                'risk_adjusted_return': round(m.risk_adjusted_return, 2)
            } for name, m in strategy_metrics.items()},
            'rankings': rankings,
            'recommendations': recommendations,
            'anomalies': anomalies,
            'summary': {
                'total_strategies': len(strategy_metrics),
                'best_performer': rankings[0][0] if rankings else None,
                'strategies_with_issues': len(anomalies),
                'avg_win_rate': np.mean([m.win_rate for m in strategy_metrics.values()]) if strategy_metrics else 0
            }
        }
        
        return report