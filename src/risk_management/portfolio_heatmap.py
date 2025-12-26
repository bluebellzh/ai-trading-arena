import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import sqlite3
from pathlib import Path

from ..monitoring.enhanced_logger import get_enhanced_logger, log_performance, log_error

@dataclass
class PortfolioRiskData:
    """Portfolio risk data for visualization"""
    symbols: List[str]
    position_sizes: List[float]
    risk_amounts: List[float]
    correlations: List[List[float]]
    volatilities: List[float]
    returns: List[float]
    colors: List[str]
    risk_levels: List[str]

@dataclass
class HeatmapConfig:
    """Configuration for heatmap visualization"""
    title: str = "Portfolio Risk Heatmap"
    width: int = 1000
    height: int = 800
    color_scale: str = "RdYlGn_r"  # Red-Yellow-Green reversed
    show_labels: bool = True
    risk_threshold_low: float = 0.02
    risk_threshold_high: float = 0.05

class PortfolioHeatmapGenerator:
    """Generate portfolio risk heatmaps and visualizations"""
    
    def __init__(self, db_path: str = "data/trading_bot.db"):
        self.db_path = db_path
        self.logger = get_enhanced_logger()
        
        # Color schemes for different risk levels
        self.risk_colors = {
            'low': '#2E8B57',      # Sea Green
            'medium': '#FFD700',   # Gold
            'high': '#DC143C',     # Crimson
            'critical': '#8B0000'  # Dark Red
        }
        
        # Correlation matrix for major crypto pairs
        self.correlation_matrix = {
            ('BTC', 'ETH'): 0.85,
            ('BTC', 'ADA'): 0.72,
            ('BTC', 'DOT'): 0.78,
            ('BTC', 'MATIC'): 0.65,
            ('ETH', 'ADA'): 0.68,
            ('ETH', 'DOT'): 0.75,
            ('ETH', 'MATIC'): 0.82,
            ('ADA', 'DOT'): 0.58,
            ('ADA', 'MATIC'): 0.52,
            ('DOT', 'MATIC'): 0.61
        }
        
    def generate_portfolio_heatmap(self, 
                                 current_positions: Dict[str, float],
                                 portfolio_value: float,
                                 config: Optional[HeatmapConfig] = None) -> str:
        """Generate comprehensive portfolio risk heatmap"""
        try:
            if not config:
                config = HeatmapConfig()
                
            # Prepare portfolio risk data
            risk_data = self._prepare_risk_data(current_positions, portfolio_value)
            
            # Create subplot layout
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=[
                    'Position Size Heatmap',
                    'Risk Correlation Matrix', 
                    'Risk vs Return Scatter',
                    'Portfolio Risk Distribution'
                ],
                specs=[
                    [{"type": "xy"}, {"type": "xy"}],
                    [{"type": "xy"}, {"type": "xy"}]
                ]
            )
            
            # 1. Position Size Heatmap
            self._add_position_size_heatmap(fig, risk_data, row=1, col=1)
            
            # 2. Correlation Matrix
            self._add_correlation_matrix(fig, risk_data, row=1, col=2)
            
            # 3. Risk vs Return Scatter
            self._add_risk_return_scatter(fig, risk_data, row=2, col=1)
            
            # 4. Risk Distribution
            self._add_risk_distribution(fig, risk_data, row=2, col=2)
            
            # Update layout
            fig.update_layout(
                title=f"{config.title} - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                width=config.width,
                height=config.height,
                showlegend=True,
                template="plotly_dark"
            )
            
            # Save to file
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = Path('charts') / f'portfolio_heatmap_{timestamp}.html'
            output_path.parent.mkdir(exist_ok=True)
            
            fig.write_html(str(output_path))
            
            log_performance(
                'portfolio_heatmap_generated',
                len(current_positions),
                unit='positions',
                portfolio_value=portfolio_value
            )
            
            return str(output_path)
            
        except Exception as e:
            log_error('HEATMAP_GENERATION_ERROR', f"Failed to generate portfolio heatmap: {e}", e)
            return ""
            
    def _prepare_risk_data(self, 
                         current_positions: Dict[str, float],
                         portfolio_value: float) -> PortfolioRiskData:
        """Prepare risk data for visualization"""
        symbols = list(current_positions.keys())
        position_sizes = list(current_positions.values())
        
        # Calculate risk amounts (assume 2% stop loss)
        risk_amounts = [size * portfolio_value * 0.02 for size in position_sizes]
        
        # Get correlations
        correlations = self._build_correlation_matrix(symbols)
        
        # Get volatilities
        volatilities = [self._get_symbol_volatility(symbol) for symbol in symbols]
        
        # Get recent returns
        returns = [self._get_symbol_return(symbol) for symbol in symbols]
        
        # Determine colors based on risk levels
        colors = []
        risk_levels = []
        
        for i, symbol in enumerate(symbols):
            risk_level = self._determine_risk_level(
                position_sizes[i], volatilities[i], risk_amounts[i] / portfolio_value
            )
            risk_levels.append(risk_level)
            colors.append(self.risk_colors[risk_level])
            
        return PortfolioRiskData(
            symbols=symbols,
            position_sizes=position_sizes,
            risk_amounts=risk_amounts,
            correlations=correlations,
            volatilities=volatilities,
            returns=returns,
            colors=colors,
            risk_levels=risk_levels
        )
        
    def _build_correlation_matrix(self, symbols: List[str]) -> List[List[float]]:
        """Build correlation matrix for symbols"""
        n = len(symbols)
        matrix = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
        
        for i in range(n):
            for j in range(i + 1, n):
                symbol1 = self._extract_base_symbol(symbols[i])
                symbol2 = self._extract_base_symbol(symbols[j])
                
                correlation = self._get_correlation(symbol1, symbol2)
                matrix[i][j] = correlation
                matrix[j][i] = correlation
                
        return matrix
        
    def _extract_base_symbol(self, symbol: str) -> str:
        """Extract base symbol from trading pair"""
        if '/' in symbol:
            return symbol.split('/')[0]
        else:
            return symbol.replace('USDT', '').replace('USD', '')
            
    def _get_correlation(self, symbol1: str, symbol2: str) -> float:
        """Get correlation between two symbols"""
        if symbol1 == symbol2:
            return 1.0
            
        # Check both directions in correlation matrix
        correlation = self.correlation_matrix.get((symbol1, symbol2))
        if correlation is None:
            correlation = self.correlation_matrix.get((symbol2, symbol1))
            
        return correlation or 0.3  # Default moderate correlation
        
    def _get_symbol_volatility(self, symbol: str) -> float:
        """Get symbol volatility"""
        base_symbol = self._extract_base_symbol(symbol)
        volatility_map = {
            'BTC': 0.03,
            'ETH': 0.04,
            'ADA': 0.06,
            'DOT': 0.07,
            'MATIC': 0.08,
            'LINK': 0.09,
            'UNI': 0.10
        }
        return volatility_map.get(base_symbol, 0.08)
        
    def _get_symbol_return(self, symbol: str) -> float:
        """Get recent symbol return"""
        try:
            # Get recent trade performance for this symbol
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT AVG(
                    CASE 
                        WHEN exit_price IS NOT NULL AND entry_price IS NOT NULL 
                        THEN (exit_price - entry_price) / entry_price 
                        ELSE 0 
                    END
                ) as avg_return
                FROM paper_trades 
                WHERE symbol = ? AND status = 'closed' 
                AND created_at > datetime('now', '-30 days')
            """, (symbol,))
            
            result = cursor.fetchone()
            conn.close()
            
            return result[0] if result[0] is not None else 0.0
            
        except Exception:
            return 0.0
            
    def _determine_risk_level(self, position_size: float, volatility: float, risk_percent: float) -> str:
        """Determine risk level for position"""
        if risk_percent > 0.05 or position_size > 0.2 or volatility > 0.1:
            return 'critical'
        elif risk_percent > 0.03 or position_size > 0.15 or volatility > 0.08:
            return 'high'
        elif risk_percent > 0.02 or position_size > 0.1 or volatility > 0.05:
            return 'medium'
        else:
            return 'low'
            
    def _add_position_size_heatmap(self, fig, risk_data: PortfolioRiskData, row: int, col: int):
        """Add position size heatmap to subplot"""
        # Create a grid layout for positions
        n_symbols = len(risk_data.symbols)
        grid_size = int(np.ceil(np.sqrt(n_symbols)))
        
        # Create position grid
        x_coords = []
        y_coords = []
        sizes = []
        colors = []
        labels = []
        
        for i, (symbol, size, color, risk_level) in enumerate(zip(
            risk_data.symbols, risk_data.position_sizes, 
            risk_data.colors, risk_data.risk_levels
        )):
            x = i % grid_size
            y = i // grid_size
            x_coords.append(x)
            y_coords.append(y)
            sizes.append(size * 1000)  # Scale for visibility
            colors.append(color)
            labels.append(f"{symbol}<br>{size*100:.1f}%<br>{risk_level}")
            
        fig.add_trace(
            go.Scatter(
                x=x_coords,
                y=y_coords,
                mode='markers+text',
                marker=dict(
                    size=sizes,
                    color=colors,
                    opacity=0.7,
                    line=dict(width=2, color='white')
                ),
                text=labels,
                textposition="middle center",
                name="Positions"
            ),
            row=row, col=col
        )
        
    def _add_correlation_matrix(self, fig, risk_data: PortfolioRiskData, row: int, col: int):
        """Add correlation matrix heatmap"""
        fig.add_trace(
            go.Heatmap(
                z=risk_data.correlations,
                x=risk_data.symbols,
                y=risk_data.symbols,
                colorscale='RdBu',
                zmid=0,
                text=[[f"{val:.2f}" for val in row_vals] for row_vals in risk_data.correlations],
                texttemplate="%{text}",
                textfont={"size": 10},
                name="Correlation"
            ),
            row=row, col=col
        )
        
    def _add_risk_return_scatter(self, fig, risk_data: PortfolioRiskData, row: int, col: int):
        """Add risk vs return scatter plot"""
        fig.add_trace(
            go.Scatter(
                x=risk_data.volatilities,
                y=risk_data.returns,
                mode='markers+text',
                marker=dict(
                    size=[size * 500 for size in risk_data.position_sizes],
                    color=risk_data.colors,
                    opacity=0.7,
                    line=dict(width=2, color='white')
                ),
                text=risk_data.symbols,
                textposition="middle center",
                name="Risk/Return"
            ),
            row=row, col=col
        )
        
        # Add quadrant lines
        fig.add_hline(y=0, line_dash="dash", line_color="gray", row=row, col=col)
        fig.add_vline(x=np.mean(risk_data.volatilities), line_dash="dash", line_color="gray", row=row, col=col)
        
    def _add_risk_distribution(self, fig, risk_data: PortfolioRiskData, row: int, col: int):
        """Add risk distribution pie chart"""
        # Group by risk levels
        risk_level_counts = {}
        risk_level_values = {}
        
        for i, risk_level in enumerate(risk_data.risk_levels):
            if risk_level not in risk_level_counts:
                risk_level_counts[risk_level] = 0
                risk_level_values[risk_level] = 0
                
            risk_level_counts[risk_level] += 1
            risk_level_values[risk_level] += risk_data.position_sizes[i]
            
        labels = list(risk_level_values.keys())
        values = list(risk_level_values.values())
        colors = [self.risk_colors[level] for level in labels]
        
        fig.add_trace(
            go.Pie(
                labels=labels,
                values=values,
                marker=dict(colors=colors),
                name="Risk Distribution"
            ),
            row=row, col=col
        )
        
    def generate_risk_summary_table(self, 
                                  current_positions: Dict[str, float],
                                  portfolio_value: float) -> pd.DataFrame:
        """Generate risk summary table"""
        try:
            risk_data = self._prepare_risk_data(current_positions, portfolio_value)
            
            summary_data = []
            
            for i, symbol in enumerate(risk_data.symbols):
                summary_data.append({
                    'Symbol': symbol,
                    'Position Size (%)': f"{risk_data.position_sizes[i]*100:.1f}%",
                    'Position Value ($)': f"${risk_data.position_sizes[i] * portfolio_value:,.2f}",
                    'Risk Amount ($)': f"${risk_data.risk_amounts[i]:,.2f}",
                    'Risk (%)': f"{(risk_data.risk_amounts[i]/portfolio_value)*100:.2f}%",
                    'Volatility': f"{risk_data.volatilities[i]*100:.1f}%",
                    'Recent Return': f"{risk_data.returns[i]*100:.1f}%",
                    'Risk Level': risk_data.risk_levels[i].title()
                })
                
            df = pd.DataFrame(summary_data)
            
            # Add totals row
            total_position_value = sum(risk_data.position_sizes) * portfolio_value
            total_risk_amount = sum(risk_data.risk_amounts)
            
            totals = {
                'Symbol': 'TOTAL',
                'Position Size (%)': f"{sum(risk_data.position_sizes)*100:.1f}%",
                'Position Value ($)': f"${total_position_value:,.2f}",
                'Risk Amount ($)': f"${total_risk_amount:,.2f}",
                'Risk (%)': f"{(total_risk_amount/portfolio_value)*100:.2f}%",
                'Volatility': f"{np.mean(risk_data.volatilities)*100:.1f}%",
                'Recent Return': f"{np.mean(risk_data.returns)*100:.1f}%",
                'Risk Level': 'Portfolio'
            }
            
            df = pd.concat([df, pd.DataFrame([totals])], ignore_index=True)
            
            return df
            
        except Exception as e:
            log_error('RISK_SUMMARY_ERROR', f"Failed to generate risk summary: {e}", e)
            return pd.DataFrame()
            
    def generate_correlation_insights(self, 
                                    current_positions: Dict[str, float]) -> Dict[str, Any]:
        """Generate correlation insights and warnings"""
        try:
            symbols = list(current_positions.keys())
            correlations = self._build_correlation_matrix(symbols)
            
            insights = {
                'high_correlations': [],
                'diversification_score': 0.0,
                'concentration_risk': 'low',
                'recommendations': []
            }
            
            # Find high correlations
            for i in range(len(symbols)):
                for j in range(i + 1, len(symbols)):
                    correlation = correlations[i][j]
                    if correlation > 0.8:
                        insights['high_correlations'].append({
                            'pair': (symbols[i], symbols[j]),
                            'correlation': correlation,
                            'combined_position': current_positions[symbols[i]] + current_positions[symbols[j]]
                        })
                        
            # Calculate diversification score (lower correlation = higher diversification)
            if len(symbols) > 1:
                avg_correlation = np.mean([
                    correlations[i][j] for i in range(len(symbols)) 
                    for j in range(i + 1, len(symbols))
                ])
                insights['diversification_score'] = 1 - avg_correlation
            else:
                insights['diversification_score'] = 0.0
                
            # Assess concentration risk
            max_position = max(current_positions.values()) if current_positions else 0
            if max_position > 0.3:
                insights['concentration_risk'] = 'high'
            elif max_position > 0.2:
                insights['concentration_risk'] = 'medium'
            else:
                insights['concentration_risk'] = 'low'
                
            # Generate recommendations
            if insights['diversification_score'] < 0.3:
                insights['recommendations'].append("Consider diversifying into less correlated assets")
                
            if insights['concentration_risk'] == 'high':
                insights['recommendations'].append("Reduce position concentration to manage risk")
                
            if len(insights['high_correlations']) > 2:
                insights['recommendations'].append("Monitor highly correlated positions for concentration risk")
                
            return insights
            
        except Exception as e:
            log_error('CORRELATION_INSIGHTS_ERROR', f"Failed to generate correlation insights: {e}", e)
            return {}

# Global heatmap generator instance
_heatmap_generator = None

def get_heatmap_generator() -> PortfolioHeatmapGenerator:
    """Get global heatmap generator instance"""
    global _heatmap_generator
    if _heatmap_generator is None:
        _heatmap_generator = PortfolioHeatmapGenerator()
    return _heatmap_generator

# Convenience functions
def generate_portfolio_heatmap(current_positions: Dict[str, float],
                             portfolio_value: float,
                             config: Optional[HeatmapConfig] = None) -> str:
    """Generate portfolio risk heatmap"""
    return get_heatmap_generator().generate_portfolio_heatmap(
        current_positions, portfolio_value, config
    )

def generate_risk_summary_table(current_positions: Dict[str, float],
                              portfolio_value: float) -> pd.DataFrame:
    """Generate risk summary table"""
    return get_heatmap_generator().generate_risk_summary_table(
        current_positions, portfolio_value
    )