import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
from pathlib import Path

from .data_collector import AnalyticsDataCollector
from .strategy_analyzer import StrategyAnalyzer
from .risk_analyzer import RiskAnalyzer
from .profit_attribution import ProfitAttributionAnalyzer
from .report_generator import PerformanceReportGenerator

logger = logging.getLogger(__name__)

class AnalyticsDashboard:
    """Main analytics dashboard for performance analysis and visualization"""
    
    def __init__(self):
        self.data_collector = AnalyticsDataCollector()
        self.strategy_analyzer = StrategyAnalyzer()
        self.risk_analyzer = RiskAnalyzer()
        self.attribution_analyzer = ProfitAttributionAnalyzer()
        self.report_generator = PerformanceReportGenerator()
        
        # Set up matplotlib style
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
        
    def generate_comprehensive_analysis(self, days: int = 30) -> Dict[str, any]:
        """Generate comprehensive performance analysis"""
        logger.info(f"Generating comprehensive analysis for {days} days")
        
        try:
            # Collect all data
            performance_data = self.data_collector.get_performance_summary(days)
            strategy_analysis = self.strategy_analyzer.generate_strategy_report(days)
            risk_analysis = self.risk_analyzer.generate_risk_report(days)
            attribution_analysis = self.attribution_analyzer.generate_attribution_report(days)
            
            # Generate insights
            insights = self._generate_insights(performance_data, strategy_analysis, risk_analysis, attribution_analysis)
            
            comprehensive_analysis = {
                'analysis_period': days,
                'generated_at': datetime.now().isoformat(),
                'performance_summary': performance_data,
                'strategy_analysis': strategy_analysis,
                'risk_analysis': risk_analysis,
                'attribution_analysis': attribution_analysis,
                'insights': insights,
                'charts': self._generate_chart_data(days),
                'recommendations': self._generate_recommendations(strategy_analysis, risk_analysis, attribution_analysis)
            }
            
            logger.info("Comprehensive analysis completed successfully")
            return comprehensive_analysis
            
        except Exception as e:
            logger.error(f"Error generating comprehensive analysis: {e}")
            return {
                'error': str(e),
                'analysis_period': days,
                'generated_at': datetime.now().isoformat()
            }
            
    def create_portfolio_performance_chart(self, days: int = 30) -> str:
        """Create interactive portfolio performance chart"""
        try:
            portfolio_df = self.data_collector.get_portfolio_history(days)
            
            if portfolio_df.empty:
                return "No portfolio data available"
                
            # Create plotly chart
            fig = go.Figure()
            
            # Portfolio value line
            fig.add_trace(go.Scatter(
                x=portfolio_df['date'],
                y=portfolio_df['portfolio_value'],
                mode='lines',
                name='Portfolio Value',
                line=dict(color='#2E86AB', width=3),
                hovertemplate='Date: %{x}<br>Value: $%{y:,.2f}<extra></extra>'
            ))
            
            # Add initial balance reference line
            fig.add_hline(
                y=10000, 
                line_dash="dash", 
                line_color="gray", 
                annotation_text="Initial Balance"
            )
            
            fig.update_layout(
                title='Portfolio Performance Over Time',
                xaxis_title='Date',
                yaxis_title='Portfolio Value ($)',
                template='plotly_white',
                hovermode='x unified'
            )
            
            chart_path = Path("charts") / f"portfolio_performance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            chart_path.parent.mkdir(exist_ok=True)
            fig.write_html(str(chart_path))
            
            return str(chart_path)
            
        except Exception as e:
            logger.error(f"Error creating portfolio chart: {e}")
            return f"Error: {e}"
            
    def create_strategy_comparison_chart(self, days: int = 30) -> str:
        """Create strategy comparison visualization"""
        try:
            strategy_metrics = self.strategy_analyzer.compare_strategies(days)
            
            if not strategy_metrics:
                return "No strategy data available"
                
            # Prepare data
            strategies = list(strategy_metrics.keys())
            total_pnls = [metrics.total_pnl for metrics in strategy_metrics.values()]
            win_rates = [metrics.win_rate for metrics in strategy_metrics.values()]
            trade_counts = [metrics.total_trades for metrics in strategy_metrics.values()]
            
            # Create subplot with multiple metrics
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=('Total P&L', 'Win Rate', 'Trade Count', 'Risk-Adjusted Return'),
                specs=[[{"type": "bar"}, {"type": "bar"}],
                       [{"type": "bar"}, {"type": "bar"}]]
            )
            
            # Total P&L
            colors = ['green' if pnl >= 0 else 'red' for pnl in total_pnls]
            fig.add_trace(
                go.Bar(x=strategies, y=total_pnls, marker_color=colors, name="P&L"),
                row=1, col=1
            )
            
            # Win Rate
            fig.add_trace(
                go.Bar(x=strategies, y=win_rates, marker_color='blue', name="Win Rate"),
                row=1, col=2
            )
            
            # Trade Count
            fig.add_trace(
                go.Bar(x=strategies, y=trade_counts, marker_color='orange', name="Trades"),
                row=2, col=1
            )
            
            # Risk-Adjusted Return
            risk_adjusted = [metrics.risk_adjusted_return for metrics in strategy_metrics.values()]
            fig.add_trace(
                go.Bar(x=strategies, y=risk_adjusted, marker_color='purple', name="Risk-Adj"),
                row=2, col=2
            )
            
            fig.update_layout(
                title_text="Strategy Performance Comparison",
                showlegend=False,
                template='plotly_white'
            )
            
            chart_path = Path("charts") / f"strategy_comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            chart_path.parent.mkdir(exist_ok=True)
            fig.write_html(str(chart_path))
            
            return str(chart_path)
            
        except Exception as e:
            logger.error(f"Error creating strategy comparison chart: {e}")
            return f"Error: {e}"
            
    def create_risk_analysis_chart(self, days: int = 30) -> str:
        """Create risk analysis visualization"""
        try:
            risk_metrics = self.risk_analyzer.calculate_portfolio_risk(days)
            portfolio_df = self.data_collector.get_portfolio_history(days)
            
            if portfolio_df.empty:
                return "No portfolio data available for risk analysis"
                
            # Calculate daily returns and drawdown
            portfolio_df['daily_return'] = portfolio_df['portfolio_value'].pct_change() * 100
            portfolio_df['cumulative_return'] = (portfolio_df['portfolio_value'] / portfolio_df['portfolio_value'].iloc[0] - 1) * 100
            
            # Calculate rolling drawdown
            peak = portfolio_df['portfolio_value'].expanding().max()
            portfolio_df['drawdown'] = (portfolio_df['portfolio_value'] - peak) / peak * 100
            
            # Create subplots
            fig = make_subplots(
                rows=3, cols=1,
                subplot_titles=('Portfolio Value & Drawdown', 'Daily Returns Distribution', 'Risk Metrics'),
                specs=[[{"secondary_y": True}], [{}], [{}]],
                vertical_spacing=0.08
            )
            
            # Portfolio value and drawdown
            fig.add_trace(
                go.Scatter(
                    x=portfolio_df['date'], 
                    y=portfolio_df['portfolio_value'],
                    name='Portfolio Value',
                    line=dict(color='blue')
                ),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Scatter(
                    x=portfolio_df['date'], 
                    y=portfolio_df['drawdown'],
                    name='Drawdown %',
                    fill='tonexty',
                    fillcolor='rgba(255,0,0,0.3)',
                    line=dict(color='red')
                ),
                row=1, col=1, secondary_y=True
            )
            
            # Daily returns histogram
            fig.add_trace(
                go.Histogram(
                    x=portfolio_df['daily_return'].dropna(),
                    nbinsx=20,
                    name='Daily Returns',
                    marker_color='lightblue'
                ),
                row=2, col=1
            )
            
            # Risk metrics bar chart
            risk_labels = ['VaR 95%', 'Max Drawdown', 'Volatility', 'Sortino Ratio']
            risk_values = [
                risk_metrics.value_at_risk_95,
                risk_metrics.max_drawdown,
                risk_metrics.volatility,
                risk_metrics.sortino_ratio * 10  # Scale for visibility
            ]
            
            fig.add_trace(
                go.Bar(
                    x=risk_labels,
                    y=risk_values,
                    name='Risk Metrics',
                    marker_color=['red', 'orange', 'yellow', 'green']
                ),
                row=3, col=1
            )
            
            fig.update_layout(
                title_text="Risk Analysis Dashboard",
                template='plotly_white',
                height=1000
            )
            
            chart_path = Path("charts") / f"risk_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            chart_path.parent.mkdir(exist_ok=True)
            fig.write_html(str(chart_path))
            
            return str(chart_path)
            
        except Exception as e:
            logger.error(f"Error creating risk analysis chart: {e}")
            return f"Error: {e}"
            
    def create_profit_attribution_chart(self, days: int = 30) -> str:
        """Create profit attribution visualization"""
        try:
            attribution = self.attribution_analyzer.analyze_profit_attribution(days)
            
            if not attribution:
                return "No attribution data available"
                
            # Create pie charts for different attribution dimensions
            fig = make_subplots(
                rows=2, cols=2,
                specs=[[{"type": "pie"}, {"type": "pie"}],
                       [{"type": "pie"}, {"type": "pie"}]],
                subplot_titles=('By Strategy', 'By Symbol', 'By Confidence', 'By Position Size')
            )
            
            # Strategy attribution
            strategy_attr = attribution.get('by_strategy', {})
            if strategy_attr:
                labels = list(strategy_attr.keys())
                values = [attr['total_pnl'] for attr in strategy_attr.values()]
                
                fig.add_trace(
                    go.Pie(labels=labels, values=values, name="Strategy"),
                    row=1, col=1
                )
                
            # Symbol attribution
            symbol_attr = attribution.get('by_symbol', {})
            if symbol_attr:
                # Take top 5 symbols
                sorted_symbols = sorted(symbol_attr.items(), key=lambda x: x[1]['total_pnl'], reverse=True)[:5]
                labels = [item[0] for item in sorted_symbols]
                values = [item[1]['total_pnl'] for item in sorted_symbols]
                
                fig.add_trace(
                    go.Pie(labels=labels, values=values, name="Symbol"),
                    row=1, col=2
                )
                
            # Confidence attribution
            conf_attr = attribution.get('by_confidence', {})
            if conf_attr:
                labels = list(conf_attr.keys())
                values = [attr['total_pnl'] for attr in conf_attr.values()]
                
                fig.add_trace(
                    go.Pie(labels=labels, values=values, name="Confidence"),
                    row=2, col=1
                )
                
            # Position size attribution
            size_attr = attribution.get('by_position_size', {})
            if size_attr:
                labels = list(size_attr.keys())
                values = [attr['total_pnl'] for attr in size_attr.values()]
                
                fig.add_trace(
                    go.Pie(labels=labels, values=values, name="Position Size"),
                    row=2, col=2
                )
                
            fig.update_layout(
                title_text="Profit Attribution Analysis",
                template='plotly_white'
            )
            
            chart_path = Path("charts") / f"profit_attribution_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            chart_path.parent.mkdir(exist_ok=True)
            fig.write_html(str(chart_path))
            
            return str(chart_path)
            
        except Exception as e:
            logger.error(f"Error creating attribution chart: {e}")
            return f"Error: {e}"
            
    def _generate_chart_data(self, days: int) -> Dict[str, str]:
        """Generate all chart data"""
        charts = {}
        
        try:
            charts['portfolio_performance'] = self.create_portfolio_performance_chart(days)
            charts['strategy_comparison'] = self.create_strategy_comparison_chart(days)
            charts['risk_analysis'] = self.create_risk_analysis_chart(days)
            charts['profit_attribution'] = self.create_profit_attribution_chart(days)
        except Exception as e:
            logger.error(f"Error generating charts: {e}")
            
        return charts
        
    def _generate_insights(self, performance_data: Dict, strategy_analysis: Dict, risk_analysis: Dict, attribution_analysis: Dict) -> List[str]:
        """Generate analytical insights"""
        insights = []
        
        try:
            # Performance insights
            current_value = performance_data.get('current_portfolio_value', 10000)
            total_return = (current_value / 10000 - 1) * 100
            
            if total_return > 0:
                insights.append(f"Portfolio is up {total_return:.1f}% from initial balance")
            else:
                insights.append(f"Portfolio is down {abs(total_return):.1f}% from initial balance")
                
            # Strategy insights
            best_strategy = performance_data.get('best_strategy')
            if best_strategy:
                insights.append(f"Best performing strategy: {best_strategy}")
                
            # Risk insights
            risk_level = risk_analysis.get('risk_assessment', {}).get('overall_risk_level', 'Unknown')
            insights.append(f"Current risk level: {risk_level}")
            
            max_dd = risk_analysis.get('portfolio_risk', {}).get('max_drawdown_percent', 0)
            if max_dd > 10:
                insights.append(f"High drawdown detected: {max_dd:.1f}%")
            elif max_dd > 5:
                insights.append(f"Moderate drawdown: {max_dd:.1f}%")
            else:
                insights.append(f"Low drawdown: {max_dd:.1f}%")
                
            # Win rate insight
            win_rate = performance_data.get('win_rate', 0)
            if win_rate > 60:
                insights.append(f"Strong win rate of {win_rate:.1f}%")
            elif win_rate > 40:
                insights.append(f"Moderate win rate of {win_rate:.1f}%")
            else:
                insights.append(f"Low win rate of {win_rate:.1f}% - review strategies")
                
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            insights.append("Error generating insights")
            
        return insights
        
    def _generate_recommendations(self, strategy_analysis: Dict, risk_analysis: Dict, attribution_analysis: Dict) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        try:
            # Strategy recommendations
            rankings = strategy_analysis.get('rankings', [])
            if rankings:
                best_strategy = rankings[0][0]
                recommendations.append(f"Consider increasing allocation to {best_strategy} (top performer)")
                
                if len(rankings) > 1:
                    worst_strategy = rankings[-1][0]
                    recommendations.append(f"Review {worst_strategy} strategy performance")
                    
            # Risk recommendations
            warnings = risk_analysis.get('risk_assessment', {}).get('warnings', [])
            if warnings:
                recommendations.extend([f"Risk warning: {warning}" for warning in warnings[:2]])
            else:
                recommendations.append("Risk levels are within acceptable limits")
                
            # Attribution recommendations
            attr_recs = attribution_analysis.get('recommendations', [])
            recommendations.extend(attr_recs[:2])
            
            # General recommendations
            recommendations.append("Review performance metrics weekly")
            recommendations.append("Maintain diversification across strategies")
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            recommendations.append("Error generating recommendations")
            
        return recommendations
        
    def generate_quick_summary(self, days: int = 7) -> Dict[str, any]:
        """Generate quick performance summary"""
        try:
            performance_data = self.data_collector.get_performance_summary(days)
            
            current_value = performance_data.get('current_portfolio_value', 10000)
            total_pnl = performance_data.get('total_pnl', 0)
            win_rate = performance_data.get('win_rate', 0)
            total_trades = performance_data.get('total_trades', 0)
            
            return {
                'period': f"Last {days} days",
                'portfolio_value': f"${current_value:,.2f}",
                'total_pnl': f"${total_pnl:+.2f}",
                'return_percent': f"{((current_value / 10000 - 1) * 100):+.1f}%",
                'win_rate': f"{win_rate:.1f}%",
                'total_trades': total_trades,
                'status': 'Profitable' if total_pnl > 0 else 'Loss' if total_pnl < 0 else 'Break-even'
            }
            
        except Exception as e:
            logger.error(f"Error generating quick summary: {e}")
            return {'error': str(e)}