import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging
from collections import defaultdict

from .data_collector import AnalyticsDataCollector

logger = logging.getLogger(__name__)

class ProfitAttributionAnalyzer:
    """Analyzes profit attribution across various dimensions"""
    
    def __init__(self):
        self.data_collector = AnalyticsDataCollector()
        
    def analyze_profit_attribution(self, days: int = 30) -> Dict[str, Dict]:
        """Comprehensive profit attribution analysis"""
        trades_df = self.data_collector.get_strategy_performance_data(days)
        
        if trades_df.empty:
            return {}
            
        completed_trades = trades_df[trades_df['status'] == 'closed']
        
        if completed_trades.empty:
            return {}
            
        attribution = {
            'by_strategy': self._analyze_strategy_attribution(completed_trades),
            'by_symbol': self._analyze_symbol_attribution(completed_trades),
            'by_time': self._analyze_time_attribution(completed_trades),
            'by_confidence': self._analyze_confidence_attribution(completed_trades),
            'by_position_size': self._analyze_position_size_attribution(completed_trades),
            'by_duration': self._analyze_duration_attribution(completed_trades),
            'by_market_condition': self._analyze_market_condition_attribution(completed_trades)
        }
        
        # Add summary statistics
        attribution['summary'] = self._generate_attribution_summary(completed_trades, attribution)
        
        return attribution
        
    def _analyze_strategy_attribution(self, trades_df: pd.DataFrame) -> Dict[str, Dict]:
        """Analyze profit attribution by strategy"""
        total_pnl = trades_df['pnl_amount'].sum()
        
        attribution = {}
        
        for strategy in trades_df['strategy_name'].unique():
            strategy_trades = trades_df[trades_df['strategy_name'] == strategy]
            strategy_pnl = strategy_trades['pnl_amount'].sum()
            
            wins = strategy_trades[strategy_trades['pnl_amount'] > 0]
            losses = strategy_trades[strategy_trades['pnl_amount'] <= 0]
            
            attribution[strategy] = {
                'total_pnl': strategy_pnl,
                'contribution_percent': (strategy_pnl / total_pnl * 100) if total_pnl != 0 else 0,
                'trade_count': len(strategy_trades),
                'win_count': len(wins),
                'loss_count': len(losses),
                'win_rate': len(wins) / len(strategy_trades) * 100 if len(strategy_trades) > 0 else 0,
                'avg_win': wins['pnl_amount'].mean() if not wins.empty else 0,
                'avg_loss': losses['pnl_amount'].mean() if not losses.empty else 0,
                'best_trade': strategy_trades['pnl_amount'].max(),
                'worst_trade': strategy_trades['pnl_amount'].min(),
                'total_win_amount': wins['pnl_amount'].sum() if not wins.empty else 0,
                'total_loss_amount': losses['pnl_amount'].sum() if not losses.empty else 0,
                'profit_factor': abs(wins['pnl_amount'].sum() / losses['pnl_amount'].sum()) if not losses.empty and losses['pnl_amount'].sum() != 0 else float('inf')
            }
            
        return attribution
        
    def _analyze_symbol_attribution(self, trades_df: pd.DataFrame) -> Dict[str, Dict]:
        """Analyze profit attribution by trading symbol"""
        total_pnl = trades_df['pnl_amount'].sum()
        
        attribution = {}
        
        for symbol in trades_df['symbol'].unique():
            symbol_trades = trades_df[trades_df['symbol'] == symbol]
            symbol_pnl = symbol_trades['pnl_amount'].sum()
            
            wins = symbol_trades[symbol_trades['pnl_amount'] > 0]
            losses = symbol_trades[symbol_trades['pnl_amount'] <= 0]
            
            attribution[symbol] = {
                'total_pnl': symbol_pnl,
                'contribution_percent': (symbol_pnl / total_pnl * 100) if total_pnl != 0 else 0,
                'trade_count': len(symbol_trades),
                'win_rate': len(wins) / len(symbol_trades) * 100 if len(symbol_trades) > 0 else 0,
                'avg_trade': symbol_pnl / len(symbol_trades) if len(symbol_trades) > 0 else 0,
                'volatility': symbol_trades['pnl_amount'].std(),
                'strategies_used': symbol_trades['strategy_name'].unique().tolist()
            }
            
        return attribution
        
    def _analyze_time_attribution(self, trades_df: pd.DataFrame) -> Dict[str, Dict]:
        """Analyze profit attribution by time factors"""
        if 'entry_datetime' not in trades_df.columns:
            return {}
            
        total_pnl = trades_df['pnl_amount'].sum()
        
        # Add time features
        trades_df = trades_df.copy()
        trades_df['hour'] = trades_df['entry_datetime'].dt.hour
        trades_df['day_of_week'] = trades_df['entry_datetime'].dt.day_name()
        trades_df['week_of_year'] = trades_df['entry_datetime'].dt.isocalendar().week
        
        attribution = {
            'by_hour': self._calculate_time_attribution(trades_df, 'hour', total_pnl),
            'by_day_of_week': self._calculate_time_attribution(trades_df, 'day_of_week', total_pnl),
            'by_week': self._calculate_time_attribution(trades_df, 'week_of_year', total_pnl)
        }
        
        return attribution
        
    def _calculate_time_attribution(self, trades_df: pd.DataFrame, time_column: str, total_pnl: float) -> Dict[str, Dict]:
        """Helper method to calculate attribution for a time dimension"""
        attribution = {}
        
        for time_value in trades_df[time_column].unique():
            time_trades = trades_df[trades_df[time_column] == time_value]
            time_pnl = time_trades['pnl_amount'].sum()
            
            attribution[str(time_value)] = {
                'total_pnl': time_pnl,
                'contribution_percent': (time_pnl / total_pnl * 100) if total_pnl != 0 else 0,
                'trade_count': len(time_trades),
                'avg_trade': time_pnl / len(time_trades) if len(time_trades) > 0 else 0,
                'win_rate': (time_trades['pnl_amount'] > 0).sum() / len(time_trades) * 100 if len(time_trades) > 0 else 0
            }
            
        return attribution
        
    def _analyze_confidence_attribution(self, trades_df: pd.DataFrame) -> Dict[str, Dict]:
        """Analyze profit attribution by confidence score ranges"""
        if 'confidence_score' not in trades_df.columns:
            return {}
            
        total_pnl = trades_df['pnl_amount'].sum()
        
        # Define confidence ranges
        trades_df = trades_df.copy()
        confidence_bins = [0, 0.5, 0.7, 0.8, 0.9, 1.0]
        confidence_labels = ['Low (0-50%)', 'Medium (50-70%)', 'High (70-80%)', 'Very High (80-90%)', 'Extreme (90-100%)']
        
        trades_df['confidence_range'] = pd.cut(
            trades_df['confidence_score'], 
            bins=confidence_bins,
            labels=confidence_labels,
            include_lowest=True
        )
        
        attribution = {}
        
        for conf_range in trades_df['confidence_range'].unique():
            if pd.isna(conf_range):
                continue
                
            conf_trades = trades_df[trades_df['confidence_range'] == conf_range]
            conf_pnl = conf_trades['pnl_amount'].sum()
            
            attribution[str(conf_range)] = {
                'total_pnl': conf_pnl,
                'contribution_percent': (conf_pnl / total_pnl * 100) if total_pnl != 0 else 0,
                'trade_count': len(conf_trades),
                'avg_trade': conf_pnl / len(conf_trades) if len(conf_trades) > 0 else 0,
                'win_rate': (conf_trades['pnl_amount'] > 0).sum() / len(conf_trades) * 100 if len(conf_trades) > 0 else 0,
                'avg_confidence': conf_trades['confidence_score'].mean()
            }
            
        return attribution
        
    def _analyze_position_size_attribution(self, trades_df: pd.DataFrame) -> Dict[str, Dict]:
        """Analyze profit attribution by position size ranges"""
        total_pnl = trades_df['pnl_amount'].sum()
        
        # Define position size quartiles
        position_quartiles = trades_df['position_size'].quantile([0, 0.25, 0.5, 0.75, 1.0])
        
        size_ranges = {
            'Small (Q1)': (position_quartiles[0], position_quartiles[0.25]),
            'Medium-Small (Q2)': (position_quartiles[0.25], position_quartiles[0.5]),
            'Medium-Large (Q3)': (position_quartiles[0.5], position_quartiles[0.75]),
            'Large (Q4)': (position_quartiles[0.75], position_quartiles[1.0])
        }
        
        attribution = {}
        
        for range_name, (min_size, max_size) in size_ranges.items():
            if range_name == 'Large (Q4)':
                range_trades = trades_df[
                    (trades_df['position_size'] >= min_size) & 
                    (trades_df['position_size'] <= max_size)
                ]
            else:
                range_trades = trades_df[
                    (trades_df['position_size'] >= min_size) & 
                    (trades_df['position_size'] < max_size)
                ]
                
            if range_trades.empty:
                continue
                
            range_pnl = range_trades['pnl_amount'].sum()
            
            attribution[range_name] = {
                'total_pnl': range_pnl,
                'contribution_percent': (range_pnl / total_pnl * 100) if total_pnl != 0 else 0,
                'trade_count': len(range_trades),
                'avg_trade': range_pnl / len(range_trades) if len(range_trades) > 0 else 0,
                'avg_position_size': range_trades['position_size'].mean(),
                'win_rate': (range_trades['pnl_amount'] > 0).sum() / len(range_trades) * 100 if len(range_trades) > 0 else 0,
                'size_range': f"${min_size:.0f} - ${max_size:.0f}"
            }
            
        return attribution
        
    def _analyze_duration_attribution(self, trades_df: pd.DataFrame) -> Dict[str, Dict]:
        """Analyze profit attribution by trade duration"""
        if 'duration_hours' not in trades_df.columns:
            return {}
            
        total_pnl = trades_df['pnl_amount'].sum()
        
        # Define duration ranges
        duration_ranges = {
            'Very Short (< 1h)': (0, 1),
            'Short (1-6h)': (1, 6),
            'Medium (6-24h)': (6, 24),
            'Long (1-3 days)': (24, 72),
            'Very Long (> 3 days)': (72, float('inf'))
        }
        
        attribution = {}
        
        for range_name, (min_hours, max_hours) in duration_ranges.items():
            if max_hours == float('inf'):
                range_trades = trades_df[trades_df['duration_hours'] >= min_hours]
            else:
                range_trades = trades_df[
                    (trades_df['duration_hours'] >= min_hours) & 
                    (trades_df['duration_hours'] < max_hours)
                ]
                
            if range_trades.empty:
                continue
                
            range_pnl = range_trades['pnl_amount'].sum()
            
            attribution[range_name] = {
                'total_pnl': range_pnl,
                'contribution_percent': (range_pnl / total_pnl * 100) if total_pnl != 0 else 0,
                'trade_count': len(range_trades),
                'avg_trade': range_pnl / len(range_trades) if len(range_trades) > 0 else 0,
                'avg_duration': range_trades['duration_hours'].mean(),
                'win_rate': (range_trades['pnl_amount'] > 0).sum() / len(range_trades) * 100 if len(range_trades) > 0 else 0
            }
            
        return attribution
        
    def _analyze_market_condition_attribution(self, trades_df: pd.DataFrame) -> Dict[str, Dict]:
        """Analyze profit attribution by market conditions"""
        # This is a simplified implementation
        # In practice, you'd integrate with market data to determine conditions
        
        if trades_df.empty:
            return {}
            
        total_pnl = trades_df['pnl_amount'].sum()
        
        # Simple heuristic: use trade outcomes to infer market conditions
        # Better implementation would use actual market data
        trades_df = trades_df.copy()
        trades_df['market_condition'] = 'Unknown'
        
        # Group by time periods and analyze overall performance
        if 'entry_datetime' in trades_df.columns:
            trades_df['date'] = trades_df['entry_datetime'].dt.date
            
            daily_performance = trades_df.groupby('date')['pnl_amount'].sum()
            
            for date in daily_performance.index:
                daily_pnl = daily_performance[date]
                if daily_pnl > 50:  # Arbitrary threshold
                    market_condition = 'Bullish'
                elif daily_pnl < -50:
                    market_condition = 'Bearish'
                else:
                    market_condition = 'Sideways'
                    
                trades_df.loc[trades_df['date'] == date, 'market_condition'] = market_condition
        
        attribution = {}
        
        for condition in trades_df['market_condition'].unique():
            condition_trades = trades_df[trades_df['market_condition'] == condition]
            condition_pnl = condition_trades['pnl_amount'].sum()
            
            attribution[condition] = {
                'total_pnl': condition_pnl,
                'contribution_percent': (condition_pnl / total_pnl * 100) if total_pnl != 0 else 0,
                'trade_count': len(condition_trades),
                'avg_trade': condition_pnl / len(condition_trades) if len(condition_trades) > 0 else 0,
                'win_rate': (condition_trades['pnl_amount'] > 0).sum() / len(condition_trades) * 100 if len(condition_trades) > 0 else 0
            }
            
        return attribution
        
    def _generate_attribution_summary(self, trades_df: pd.DataFrame, attribution: Dict) -> Dict[str, any]:
        """Generate summary statistics for attribution analysis"""
        total_pnl = trades_df['pnl_amount'].sum()
        
        # Find top contributors
        strategy_contrib = attribution.get('by_strategy', {})
        symbol_contrib = attribution.get('by_symbol', {})
        
        top_strategy = max(strategy_contrib.keys(), key=lambda k: strategy_contrib[k]['total_pnl']) if strategy_contrib else None
        top_symbol = max(symbol_contrib.keys(), key=lambda k: symbol_contrib[k]['total_pnl']) if symbol_contrib else None
        
        # Calculate concentration metrics
        strategy_concentration = self._calculate_concentration(strategy_contrib)
        symbol_concentration = self._calculate_concentration(symbol_contrib)
        
        summary = {
            'total_pnl': total_pnl,
            'total_trades': len(trades_df),
            'top_contributing_strategy': top_strategy,
            'top_contributing_symbol': top_symbol,
            'strategy_concentration': strategy_concentration,
            'symbol_concentration': symbol_concentration,
            'attribution_quality': self._assess_attribution_quality(attribution)
        }
        
        return summary
        
    def _calculate_concentration(self, attribution_dict: Dict[str, Dict]) -> float:
        """Calculate concentration ratio (Herfindahl index)"""
        if not attribution_dict:
            return 0
            
        contributions = [item['contribution_percent'] for item in attribution_dict.values()]
        
        # Normalize to proportions
        total_contrib = sum(abs(c) for c in contributions)
        if total_contrib == 0:
            return 0
            
        proportions = [abs(c) / total_contrib for c in contributions]
        
        # Herfindahl-Hirschman Index
        hhi = sum(p ** 2 for p in proportions)
        
        return hhi
        
    def _assess_attribution_quality(self, attribution: Dict) -> str:
        """Assess the quality of attribution diversification"""
        strategy_concentration = attribution.get('summary', {}).get('strategy_concentration', 0)
        symbol_concentration = attribution.get('summary', {}).get('symbol_concentration', 0)
        
        # Higher concentration = lower diversification quality
        avg_concentration = (strategy_concentration + symbol_concentration) / 2
        
        if avg_concentration < 0.2:
            return 'Excellent Diversification'
        elif avg_concentration < 0.4:
            return 'Good Diversification'
        elif avg_concentration < 0.6:
            return 'Moderate Diversification'
        elif avg_concentration < 0.8:
            return 'Poor Diversification'
        else:
            return 'Highly Concentrated'
            
    def generate_attribution_report(self, days: int = 30) -> Dict[str, any]:
        """Generate comprehensive profit attribution report"""
        attribution = self.analyze_profit_attribution(days)
        
        if not attribution:
            return {
                'error': 'No trade data available for attribution analysis',
                'days': days,
                'generated_at': datetime.now().isoformat()
            }
            
        # Create insights and recommendations
        insights = self._generate_attribution_insights(attribution)
        
        report = {
            'analysis_period': days,
            'generated_at': datetime.now().isoformat(),
            'attribution_analysis': attribution,
            'insights': insights,
            'recommendations': self._generate_attribution_recommendations(attribution)
        }
        
        return report
        
    def _generate_attribution_insights(self, attribution: Dict) -> List[str]:
        """Generate insights from attribution analysis"""
        insights = []
        
        strategy_attr = attribution.get('by_strategy', {})
        symbol_attr = attribution.get('by_symbol', {})
        time_attr = attribution.get('by_time', {})
        
        # Strategy insights
        if strategy_attr:
            best_strategy = max(strategy_attr.keys(), key=lambda k: strategy_attr[k]['total_pnl'])
            best_strategy_pnl = strategy_attr[best_strategy]['total_pnl']
            best_strategy_contrib = strategy_attr[best_strategy]['contribution_percent']
            
            insights.append(f"Best performing strategy: {best_strategy} contributed {best_strategy_contrib:.1f}% (${best_strategy_pnl:.2f})")
            
        # Symbol insights
        if symbol_attr:
            best_symbol = max(symbol_attr.keys(), key=lambda k: symbol_attr[k]['total_pnl'])
            best_symbol_contrib = symbol_attr[best_symbol]['contribution_percent']
            
            insights.append(f"Top performing symbol: {best_symbol} contributed {best_symbol_contrib:.1f}% of profits")
            
        # Time insights
        hour_attr = time_attr.get('by_hour', {})
        if hour_attr:
            best_hour = max(hour_attr.keys(), key=lambda k: hour_attr[k]['total_pnl'])
            insights.append(f"Most profitable trading hour: {best_hour}:00")
            
        return insights
        
    def _generate_attribution_recommendations(self, attribution: Dict) -> List[str]:
        """Generate recommendations based on attribution analysis"""
        recommendations = []
        
        summary = attribution.get('summary', {})
        
        # Diversification recommendations
        quality = summary.get('attribution_quality', '')
        if 'Concentrated' in quality or 'Poor' in quality:
            recommendations.append("Consider diversifying across more strategies and symbols to reduce concentration risk")
            
        # Strategy recommendations
        strategy_attr = attribution.get('by_strategy', {})
        if strategy_attr:
            profitable_strategies = {k: v for k, v in strategy_attr.items() if v['total_pnl'] > 0}
            unprofitable_strategies = {k: v for k, v in strategy_attr.items() if v['total_pnl'] <= 0}
            
            if profitable_strategies:
                best_strategy = max(profitable_strategies.keys(), key=lambda k: profitable_strategies[k]['total_pnl'])
                recommendations.append(f"Consider increasing allocation to {best_strategy} strategy")
                
            if unprofitable_strategies:
                worst_strategy = min(unprofitable_strategies.keys(), key=lambda k: unprofitable_strategies[k]['total_pnl'])
                recommendations.append(f"Review and potentially reduce allocation to {worst_strategy} strategy")
                
        return recommendations