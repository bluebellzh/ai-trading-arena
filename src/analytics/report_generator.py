import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.barcharts import VerticalBarChart

from .data_collector import AnalyticsDataCollector
from .strategy_analyzer import StrategyAnalyzer
from .risk_analyzer import RiskAnalyzer
from .profit_attribution import ProfitAttributionAnalyzer

logger = logging.getLogger(__name__)

class PerformanceReportGenerator:
    """Generates comprehensive PDF performance reports"""
    
    def __init__(self):
        self.data_collector = AnalyticsDataCollector()
        self.strategy_analyzer = StrategyAnalyzer()
        self.risk_analyzer = RiskAnalyzer()
        self.attribution_analyzer = ProfitAttributionAnalyzer()
        
        # Create reports directory
        self.reports_dir = Path("reports")
        self.reports_dir.mkdir(exist_ok=True)
        
        # Create charts directory
        self.charts_dir = Path("charts")
        self.charts_dir.mkdir(exist_ok=True)
        
        # Set up styles
        self.styles = getSampleStyleSheet()
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            textColor=colors.darkblue
        )
        self.heading_style = ParagraphStyle(
            'CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            textColor=colors.darkgreen
        )
        
    def generate_daily_report(self, date: Optional[str] = None) -> str:
        """Generate daily performance report"""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
            
        report_data = self._collect_daily_data(date)
        filename = f"daily_report_{date}.pdf"
        filepath = self.reports_dir / filename
        
        doc = SimpleDocTemplate(str(filepath), pagesize=letter)
        story = []
        
        # Title
        story.append(Paragraph(f"Daily Trading Report - {date}", self.title_style))
        story.append(Spacer(1, 12))
        
        # Executive Summary
        story.extend(self._create_executive_summary(report_data))
        
        # Performance Metrics
        story.extend(self._create_performance_section(report_data))
        
        # Trades Summary
        story.extend(self._create_trades_section(report_data))
        
        # Risk Metrics
        story.extend(self._create_risk_section(report_data))
        
        doc.build(story)
        
        logger.info(f"Daily report generated: {filepath}")
        return str(filepath)
        
    def generate_weekly_report(self, days: int = 7) -> str:
        """Generate weekly performance report"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        report_data = self._collect_period_data(days)
        filename = f"weekly_report_{end_date.strftime('%Y-%m-%d')}.pdf"
        filepath = self.reports_dir / filename
        
        doc = SimpleDocTemplate(str(filepath), pagesize=letter)
        story = []
        
        # Title
        story.append(Paragraph(f"Weekly Trading Report ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')})", self.title_style))
        story.append(Spacer(1, 12))
        
        # Executive Summary
        story.extend(self._create_executive_summary(report_data))
        
        # Strategy Analysis
        story.extend(self._create_strategy_analysis_section(report_data))
        
        # Portfolio Performance Chart
        chart_path = self._create_portfolio_chart(report_data)
        if chart_path:
            story.append(Paragraph("Portfolio Performance", self.heading_style))
            story.append(Image(chart_path, width=6*inch, height=4*inch))
            story.append(Spacer(1, 12))
            
        # Risk Analysis
        story.extend(self._create_detailed_risk_section(report_data))
        
        # Profit Attribution
        story.extend(self._create_attribution_section(report_data))
        
        doc.build(story)
        
        logger.info(f"Weekly report generated: {filepath}")
        return str(filepath)
        
    def generate_monthly_report(self, days: int = 30) -> str:
        """Generate comprehensive monthly report"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        report_data = self._collect_period_data(days)
        filename = f"monthly_report_{end_date.strftime('%Y-%m')}.pdf"
        filepath = self.reports_dir / filename
        
        doc = SimpleDocTemplate(str(filepath), pagesize=A4)
        story = []
        
        # Title Page
        story.append(Paragraph(f"Monthly Trading Performance Report", self.title_style))
        story.append(Paragraph(f"Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}", self.styles['Normal']))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", self.styles['Normal']))
        story.append(Spacer(1, 30))
        
        # Executive Summary
        story.extend(self._create_comprehensive_summary(report_data))
        
        # Strategy Performance
        story.extend(self._create_strategy_rankings_section(report_data))
        
        # Charts
        portfolio_chart = self._create_portfolio_chart(report_data)
        if portfolio_chart:
            story.append(Paragraph("Portfolio Performance Over Time", self.heading_style))
            story.append(Image(portfolio_chart, width=7*inch, height=4*inch))
            story.append(Spacer(1, 12))
            
        strategy_chart = self._create_strategy_comparison_chart(report_data)
        if strategy_chart:
            story.append(Paragraph("Strategy Performance Comparison", self.heading_style))
            story.append(Image(strategy_chart, width=7*inch, height=4*inch))
            story.append(Spacer(1, 12))
            
        # Detailed Analysis
        story.extend(self._create_detailed_risk_section(report_data))
        story.extend(self._create_attribution_section(report_data))
        story.extend(self._create_recommendations_section(report_data))
        
        doc.build(story)
        
        logger.info(f"Monthly report generated: {filepath}")
        return str(filepath)
        
    def _collect_daily_data(self, date: str) -> Dict:
        """Collect data for daily report"""
        # Get single day data
        trades_df = self.data_collector.get_strategy_performance_data(1)
        today_trades = trades_df[trades_df['entry_datetime'].dt.date == pd.to_datetime(date).date()] if not trades_df.empty else pd.DataFrame()
        
        portfolio = self.data_collector.get_portfolio_history(1)
        current_value = portfolio['portfolio_value'].iloc[-1] if not portfolio.empty else 10000
        
        return {
            'date': date,
            'trades': today_trades,
            'portfolio_value': current_value,
            'total_trades': len(today_trades),
            'completed_trades': len(today_trades[today_trades['status'] == 'closed']) if not today_trades.empty else 0,
            'daily_pnl': today_trades['pnl_amount'].sum() if not today_trades.empty else 0
        }
        
    def _collect_period_data(self, days: int) -> Dict:
        """Collect comprehensive data for period reports"""
        # Collect all data
        performance_summary = self.data_collector.get_performance_summary(days)
        strategy_analysis = self.strategy_analyzer.generate_strategy_report(days)
        risk_analysis = self.risk_analyzer.generate_risk_report(days)
        attribution_analysis = self.attribution_analyzer.generate_attribution_report(days)
        
        return {
            'days': days,
            'performance': performance_summary,
            'strategies': strategy_analysis,
            'risk': risk_analysis,
            'attribution': attribution_analysis
        }
        
    def _create_executive_summary(self, data: Dict) -> List:
        """Create executive summary section"""
        story = []
        
        story.append(Paragraph("Executive Summary", self.heading_style))
        
        if 'performance' in data:
            perf = data['performance']
            summary_text = f"""
            <b>Portfolio Performance:</b><br/>
            • Current Value: ${perf.get('current_portfolio_value', 0):,.2f}<br/>
            • Total P&L: ${perf.get('total_pnl', 0):+.2f}<br/>
            • Win Rate: {perf.get('win_rate', 0):.1f}%<br/>
            • Total Trades: {perf.get('total_trades', 0)}<br/>
            • Open Positions: {perf.get('open_positions', 0)}<br/>
            """
        else:
            # Daily report format
            summary_text = f"""
            <b>Daily Performance:</b><br/>
            • Portfolio Value: ${data.get('portfolio_value', 0):,.2f}<br/>
            • Daily P&L: ${data.get('daily_pnl', 0):+.2f}<br/>
            • Trades Today: {data.get('total_trades', 0)}<br/>
            • Completed: {data.get('completed_trades', 0)}<br/>
            """
            
        story.append(Paragraph(summary_text, self.styles['Normal']))
        story.append(Spacer(1, 12))
        
        return story
        
    def _create_comprehensive_summary(self, data: Dict) -> List:
        """Create comprehensive summary for monthly reports"""
        story = []
        
        story.append(Paragraph("Executive Summary", self.heading_style))
        
        perf = data['performance']
        risk = data['risk']
        
        summary_text = f"""
        <b>Portfolio Overview:</b><br/>
        • Current Value: ${perf.get('current_portfolio_value', 0):,.2f}<br/>
        • Total Return: {((perf.get('current_portfolio_value', 10000) / 10000 - 1) * 100):+.2f}%<br/>
        • Total P&L: ${perf.get('total_pnl', 0):+.2f}<br/>
        • Win Rate: {perf.get('win_rate', 0):.1f}%<br/>
        • Total Trades: {perf.get('total_trades', 0)}<br/>
        • Best Strategy: {perf.get('best_strategy', 'N/A')}<br/><br/>
        
        <b>Risk Metrics:</b><br/>
        • Max Drawdown: {risk.get('portfolio_risk', {}).get('max_drawdown_percent', 0):.1f}%<br/>
        • VaR (95%): {risk.get('portfolio_risk', {}).get('var_95_percent', 0):.1f}%<br/>
        • Volatility: {risk.get('portfolio_risk', {}).get('volatility_percent', 0):.1f}%<br/>
        • Sharpe Ratio: {risk.get('portfolio_risk', {}).get('sortino_ratio', 0):.2f}<br/>
        """
        
        story.append(Paragraph(summary_text, self.styles['Normal']))
        story.append(Spacer(1, 12))
        
        return story
        
    def _create_performance_section(self, data: Dict) -> List:
        """Create performance metrics section"""
        story = []
        
        story.append(Paragraph("Performance Metrics", self.heading_style))
        
        # Create simple performance table
        if 'trades' in data and not data['trades'].empty:
            trades = data['trades']
            
            table_data = [
                ['Metric', 'Value'],
                ['Total Trades', str(len(trades))],
                ['Completed Trades', str(len(trades[trades['status'] == 'closed']))],
                ['Win Rate', f"{(trades['pnl_amount'] > 0).sum() / len(trades) * 100:.1f}%" if len(trades) > 0 else '0%'],
                ['Total P&L', f"${trades['pnl_amount'].sum():.2f}"],
                ['Avg Trade', f"${trades['pnl_amount'].mean():.2f}" if len(trades) > 0 else '$0.00']
            ]
            
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
        else:
            story.append(Paragraph("No trades executed today.", self.styles['Normal']))
            
        story.append(Spacer(1, 12))
        return story
        
    def _create_strategy_analysis_section(self, data: Dict) -> List:
        """Create strategy analysis section"""
        story = []
        
        story.append(Paragraph("Strategy Analysis", self.heading_style))
        
        strategies = data.get('strategies', {}).get('strategy_metrics', {})
        
        if strategies:
            # Create strategy performance table
            table_data = [['Strategy', 'Trades', 'Win Rate', 'Total P&L', 'Avg Trade']]
            
            for strategy, metrics in strategies.items():
                table_data.append([
                    strategy,
                    str(metrics['total_trades']),
                    f"{metrics['win_rate']:.1f}%",
                    f"${metrics['total_pnl']:.2f}",
                    f"${metrics['avg_trade']:.2f}"
                ])
                
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
        else:
            story.append(Paragraph("No strategy data available.", self.styles['Normal']))
            
        story.append(Spacer(1, 12))
        return story
        
    def _create_strategy_rankings_section(self, data: Dict) -> List:
        """Create strategy rankings section"""
        story = []
        
        story.append(Paragraph("Strategy Rankings", self.heading_style))
        
        rankings = data.get('strategies', {}).get('rankings', [])
        
        if rankings:
            ranking_text = "<b>Strategy Performance Ranking:</b><br/>"
            for i, (strategy, score) in enumerate(rankings[:5], 1):
                ranking_text += f"{i}. {strategy} (Score: {score:.1f})<br/>"
                
            story.append(Paragraph(ranking_text, self.styles['Normal']))
            
            # Recommendations
            recommendations = data.get('strategies', {}).get('recommendations', {})
            if recommendations:
                rec_text = "<br/><b>Recommendations:</b><br/>"
                rec_text += f"• Best Overall: {recommendations.get('best_overall', 'N/A')}<br/>"
                rec_text += f"• Most Consistent: {recommendations.get('most_consistent', 'N/A')}<br/>"
                rec_text += f"• Best Risk-Adjusted: {recommendations.get('best_risk_adjusted', 'N/A')}<br/>"
                
                story.append(Paragraph(rec_text, self.styles['Normal']))
        else:
            story.append(Paragraph("No strategy rankings available.", self.styles['Normal']))
            
        story.append(Spacer(1, 12))
        return story
        
    def _create_trades_section(self, data: Dict) -> List:
        """Create trades section"""
        story = []
        
        story.append(Paragraph("Recent Trades", self.heading_style))
        
        if 'trades' in data and not data['trades'].empty:
            trades = data['trades'].head(10)  # Show last 10 trades
            
            table_data = [['Symbol', 'Strategy', 'Action', 'Price', 'P&L', 'Status']]
            
            for _, trade in trades.iterrows():
                action = 'BUY' if trade.get('entry_price', 0) > 0 else 'SELL'
                table_data.append([
                    trade.get('symbol', 'N/A'),
                    trade.get('strategy_name', 'N/A'),
                    action,
                    f"${trade.get('entry_price', 0):.2f}",
                    f"${trade.get('pnl_amount', 0):+.2f}",
                    trade.get('status', 'N/A')
                ])
                
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
        else:
            story.append(Paragraph("No trades to display.", self.styles['Normal']))
            
        story.append(Spacer(1, 12))
        return story
        
    def _create_risk_section(self, data: Dict) -> List:
        """Create basic risk section"""
        story = []
        
        story.append(Paragraph("Risk Overview", self.heading_style))
        
        risk_text = """
        • Position Limit: 5 concurrent positions<br/>
        • Stop Loss: -1.2% per trade<br/>
        • Take Profit: +2.5% per trade<br/>
        • Portfolio Risk: Paper trading mode<br/>
        """
        
        story.append(Paragraph(risk_text, self.styles['Normal']))
        story.append(Spacer(1, 12))
        
        return story
        
    def _create_detailed_risk_section(self, data: Dict) -> List:
        """Create detailed risk analysis section"""
        story = []
        
        story.append(Paragraph("Risk Analysis", self.heading_style))
        
        risk_data = data.get('risk', {}).get('portfolio_risk', {})
        
        if risk_data:
            risk_text = f"""
            <b>Portfolio Risk Metrics:</b><br/>
            • Value at Risk (95%): {risk_data.get('var_95_percent', 0):.2f}%<br/>
            • Maximum Drawdown: {risk_data.get('max_drawdown_percent', 0):.2f}%<br/>
            • Volatility (Annualized): {risk_data.get('volatility_percent', 0):.2f}%<br/>
            • Sortino Ratio: {risk_data.get('sortino_ratio', 0):.2f}<br/>
            • Beta: {risk_data.get('beta', 0):.2f}<br/>
            • Market Correlation: {risk_data.get('market_correlation', 0):.2f}<br/>
            """
            
            story.append(Paragraph(risk_text, self.styles['Normal']))
            
            # Risk warnings
            warnings = data.get('risk', {}).get('risk_assessment', {}).get('warnings', [])
            if warnings:
                warning_text = "<br/><b>Risk Warnings:</b><br/>"
                for warning in warnings:
                    warning_text += f"⚠️ {warning}<br/>"
                    
                story.append(Paragraph(warning_text, self.styles['Normal']))
        else:
            story.append(Paragraph("Risk analysis not available.", self.styles['Normal']))
            
        story.append(Spacer(1, 12))
        return story
        
    def _create_attribution_section(self, data: Dict) -> List:
        """Create profit attribution section"""
        story = []
        
        story.append(Paragraph("Profit Attribution", self.heading_style))
        
        attribution = data.get('attribution', {}).get('attribution_analysis', {})
        
        if attribution:
            # Strategy attribution
            strategy_attr = attribution.get('by_strategy', {})
            if strategy_attr:
                attr_text = "<b>By Strategy:</b><br/>"
                for strategy, metrics in list(strategy_attr.items())[:3]:  # Top 3
                    attr_text += f"• {strategy}: {metrics['contribution_percent']:.1f}% (${metrics['total_pnl']:.2f})<br/>"
                    
                story.append(Paragraph(attr_text, self.styles['Normal']))
            
            # Symbol attribution
            symbol_attr = attribution.get('by_symbol', {})
            if symbol_attr:
                attr_text = "<br/><b>By Symbol:</b><br/>"
                for symbol, metrics in list(symbol_attr.items())[:3]:  # Top 3
                    attr_text += f"• {symbol}: {metrics['contribution_percent']:.1f}% (${metrics['total_pnl']:.2f})<br/>"
                    
                story.append(Paragraph(attr_text, self.styles['Normal']))
        else:
            story.append(Paragraph("Attribution analysis not available.", self.styles['Normal']))
            
        story.append(Spacer(1, 12))
        return story
        
    def _create_recommendations_section(self, data: Dict) -> List:
        """Create recommendations section"""
        story = []
        
        story.append(Paragraph("Recommendations", self.heading_style))
        
        # Strategy recommendations
        strategy_recs = data.get('strategies', {}).get('recommendations', {})
        attribution_recs = data.get('attribution', {}).get('recommendations', [])
        
        rec_text = "<b>Strategic Recommendations:</b><br/>"
        
        if strategy_recs:
            best_overall = strategy_recs.get('best_overall')
            if best_overall:
                rec_text += f"• Consider increasing allocation to {best_overall} strategy<br/>"
                
        if attribution_recs:
            for rec in attribution_recs[:3]:  # Top 3 recommendations
                rec_text += f"• {rec}<br/>"
                
        # General recommendations
        rec_text += "<br/><b>General Recommendations:</b><br/>"
        rec_text += "• Monitor risk metrics regularly<br/>"
        rec_text += "• Maintain diversification across strategies<br/>"
        rec_text += "• Review and adjust position sizes based on performance<br/>"
        
        story.append(Paragraph(rec_text, self.styles['Normal']))
        story.append(Spacer(1, 12))
        
        return story
        
    def _create_portfolio_chart(self, data: Dict) -> Optional[str]:
        """Create portfolio performance chart"""
        try:
            portfolio_history = data.get('performance', {}).get('portfolio_history', [])
            
            if not portfolio_history:
                return None
                
            df = pd.DataFrame(portfolio_history)
            
            plt.figure(figsize=(10, 6))
            plt.plot(pd.to_datetime(df['date']), df['portfolio_value'], linewidth=2, color='#2E86AB')
            plt.title('Portfolio Value Over Time', fontsize=16, fontweight='bold')
            plt.xlabel('Date', fontsize=12)
            plt.ylabel('Portfolio Value ($)', fontsize=12)
            plt.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            chart_path = self.charts_dir / f"portfolio_chart_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            return str(chart_path)
            
        except Exception as e:
            logger.error(f"Error creating portfolio chart: {e}")
            return None
            
    def _create_strategy_comparison_chart(self, data: Dict) -> Optional[str]:
        """Create strategy comparison chart"""
        try:
            strategies = data.get('strategies', {}).get('strategy_metrics', {})
            
            if not strategies:
                return None
                
            strategy_names = list(strategies.keys())
            total_pnls = [strategies[name]['total_pnl'] for name in strategy_names]
            
            plt.figure(figsize=(10, 6))
            bars = plt.bar(strategy_names, total_pnls, color=['#2E86AB', '#A23B72', '#F18F01', '#C73E1D'])
            
            # Color bars based on positive/negative values
            for bar, pnl in zip(bars, total_pnls):
                if pnl >= 0:
                    bar.set_color('#2E86AB')  # Blue for positive
                else:
                    bar.set_color('#C73E1D')  # Red for negative
                    
            plt.title('Strategy Performance Comparison', fontsize=16, fontweight='bold')
            plt.xlabel('Strategy', fontsize=12)
            plt.ylabel('Total P&L ($)', fontsize=12)
            plt.xticks(rotation=45)
            plt.grid(True, alpha=0.3, axis='y')
            plt.tight_layout()
            
            chart_path = self.charts_dir / f"strategy_chart_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            return str(chart_path)
            
        except Exception as e:
            logger.error(f"Error creating strategy chart: {e}")
            return None
            
    def cleanup_old_files(self, days_to_keep: int = 30):
        """Clean up old report and chart files"""
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        # Clean up reports
        for file_path in self.reports_dir.glob('*.pdf'):
            if file_path.stat().st_mtime < cutoff_date.timestamp():
                file_path.unlink()
                logger.info(f"Deleted old report: {file_path}")
                
        # Clean up charts
        for file_path in self.charts_dir.glob('*.png'):
            if file_path.stat().st_mtime < cutoff_date.timestamp():
                file_path.unlink()
                logger.info(f"Deleted old chart: {file_path}")
                
    def list_reports(self) -> List[Dict[str, str]]:
        """List all available reports"""
        reports = []
        
        for file_path in self.reports_dir.glob('*.pdf'):
            reports.append({
                'filename': file_path.name,
                'path': str(file_path),
                'created': datetime.fromtimestamp(file_path.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
                'size': f"{file_path.stat().st_size / 1024:.1f} KB"
            })
            
        return sorted(reports, key=lambda x: x['created'], reverse=True)