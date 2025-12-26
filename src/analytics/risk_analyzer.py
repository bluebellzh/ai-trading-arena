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
class RiskMetrics:
    """Container for risk analysis metrics"""
    value_at_risk_95: float
    value_at_risk_99: float
    expected_shortfall_95: float
    expected_shortfall_99: float
    max_drawdown: float
    calmar_ratio: float
    sortino_ratio: float
    beta: float
    alpha: float
    correlation_market: float
    volatility: float
    downside_deviation: float
    
class RiskAnalyzer:
    """Advanced risk analysis and metrics calculation"""
    
    def __init__(self):
        self.data_collector = AnalyticsDataCollector()
        
    def calculate_portfolio_risk(self, days: int = 30) -> RiskMetrics:
        """Calculate comprehensive risk metrics for the portfolio"""
        portfolio_df = self.data_collector.get_portfolio_history(days)
        
        if portfolio_df.empty or len(portfolio_df) < 2:
            return self._empty_risk_metrics()
            
        # Calculate daily returns
        portfolio_df['daily_return'] = portfolio_df['portfolio_value'].pct_change()
        returns = portfolio_df['daily_return'].dropna()
        
        if returns.empty:
            return self._empty_risk_metrics()
            
        # Get market benchmark (using BTC as proxy)
        market_returns = self._get_market_returns(days)
        
        return RiskMetrics(
            value_at_risk_95=self._calculate_var(returns, 0.05),
            value_at_risk_99=self._calculate_var(returns, 0.01),
            expected_shortfall_95=self._calculate_expected_shortfall(returns, 0.05),
            expected_shortfall_99=self._calculate_expected_shortfall(returns, 0.01),
            max_drawdown=self._calculate_max_drawdown(portfolio_df['portfolio_value']),
            calmar_ratio=self._calculate_calmar_ratio(returns, portfolio_df['portfolio_value']),
            sortino_ratio=self._calculate_sortino_ratio(returns),
            beta=self._calculate_beta(returns, market_returns),
            alpha=self._calculate_alpha(returns, market_returns),
            correlation_market=self._calculate_correlation(returns, market_returns),
            volatility=returns.std() * np.sqrt(252) * 100,
            downside_deviation=self._calculate_downside_deviation(returns)
        )
        
    def _empty_risk_metrics(self) -> RiskMetrics:
        """Return empty risk metrics"""
        return RiskMetrics(
            value_at_risk_95=0, value_at_risk_99=0,
            expected_shortfall_95=0, expected_shortfall_99=0,
            max_drawdown=0, calmar_ratio=0, sortino_ratio=0,
            beta=0, alpha=0, correlation_market=0,
            volatility=0, downside_deviation=0
        )
        
    def _calculate_var(self, returns: pd.Series, confidence_level: float) -> float:
        """Calculate Value at Risk"""
        return np.percentile(returns, confidence_level * 100) * 100
        
    def _calculate_expected_shortfall(self, returns: pd.Series, confidence_level: float) -> float:
        """Calculate Expected Shortfall (Conditional VaR)"""
        var_threshold = np.percentile(returns, confidence_level * 100)
        tail_losses = returns[returns <= var_threshold]
        return tail_losses.mean() * 100 if not tail_losses.empty else 0
        
    def _calculate_max_drawdown(self, portfolio_values: pd.Series) -> float:
        """Calculate maximum drawdown percentage"""
        peak = portfolio_values.expanding().max()
        drawdown = (portfolio_values - peak) / peak * 100
        return abs(drawdown.min())
        
    def _calculate_calmar_ratio(self, returns: pd.Series, portfolio_values: pd.Series) -> float:
        """Calculate Calmar ratio (annualized return / max drawdown)"""
        annual_return = returns.mean() * 252 * 100
        max_dd = self._calculate_max_drawdown(portfolio_values)
        return annual_return / max_dd if max_dd > 0 else 0
        
    def _calculate_sortino_ratio(self, returns: pd.Series) -> float:
        """Calculate Sortino ratio (return / downside deviation)"""
        annual_return = returns.mean() * 252
        downside_dev = self._calculate_downside_deviation(returns) / 100
        return annual_return / downside_dev if downside_dev > 0 else 0
        
    def _calculate_downside_deviation(self, returns: pd.Series) -> float:
        """Calculate downside deviation (volatility of negative returns)"""
        negative_returns = returns[returns < 0]
        return negative_returns.std() * np.sqrt(252) * 100 if not negative_returns.empty else 0
        
    def _get_market_returns(self, days: int) -> pd.Series:
        """Get market returns (using BTC as benchmark)"""
        # This is a simplified implementation
        # In practice, you'd fetch actual market data
        try:
            from ..data_collection.exchange_connector import ExchangeConnector
            
            connector = ExchangeConnector()
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            # Get BTC daily prices
            btc_data = connector.fetch_ohlcv('BTC/USDT', '1d', since=int(start_date.timestamp() * 1000))
            
            if btc_data:
                df = pd.DataFrame(btc_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
                df['return'] = df['close'].pct_change()
                return df['return'].dropna()
                
        except Exception as e:
            logger.warning(f"Could not fetch market data: {e}")
            
        # Fallback: return zero returns
        return pd.Series([0] * days)
        
    def _calculate_beta(self, portfolio_returns: pd.Series, market_returns: pd.Series) -> float:
        """Calculate portfolio beta vs market"""
        if len(portfolio_returns) != len(market_returns) or len(portfolio_returns) < 2:
            return 0
            
        # Align series
        aligned_portfolio = portfolio_returns[:min(len(portfolio_returns), len(market_returns))]
        aligned_market = market_returns[:min(len(portfolio_returns), len(market_returns))]
        
        if aligned_market.var() == 0:
            return 0
            
        covariance = np.cov(aligned_portfolio, aligned_market)[0, 1]
        market_variance = aligned_market.var()
        
        return covariance / market_variance
        
    def _calculate_alpha(self, portfolio_returns: pd.Series, market_returns: pd.Series) -> float:
        """Calculate portfolio alpha vs market"""
        if len(portfolio_returns) != len(market_returns) or len(portfolio_returns) < 2:
            return 0
            
        beta = self._calculate_beta(portfolio_returns, market_returns)
        
        portfolio_return = portfolio_returns.mean() * 252
        market_return = market_returns.mean() * 252
        risk_free_rate = 0.02  # Assume 2% risk-free rate
        
        alpha = portfolio_return - (risk_free_rate + beta * (market_return - risk_free_rate))
        return alpha * 100
        
    def _calculate_correlation(self, portfolio_returns: pd.Series, market_returns: pd.Series) -> float:
        """Calculate correlation with market"""
        if len(portfolio_returns) != len(market_returns) or len(portfolio_returns) < 2:
            return 0
            
        aligned_portfolio = portfolio_returns[:min(len(portfolio_returns), len(market_returns))]
        aligned_market = market_returns[:min(len(portfolio_returns), len(market_returns))]
        
        return aligned_portfolio.corr(aligned_market)
        
    def calculate_position_risk(self, days: int = 30) -> Dict[str, Dict]:
        """Calculate risk metrics for individual positions/symbols"""
        trades_df = self.data_collector.get_strategy_performance_data(days)
        
        if trades_df.empty:
            return {}
            
        position_risk = {}
        
        for symbol in trades_df['symbol'].unique():
            symbol_trades = trades_df[trades_df['symbol'] == symbol]
            completed_trades = symbol_trades[symbol_trades['status'] == 'closed']
            
            if completed_trades.empty:
                continue
                
            returns = completed_trades['pnl_percent'] / 100
            
            position_risk[symbol] = {
                'total_trades': len(completed_trades),
                'win_rate': (completed_trades['pnl_amount'] > 0).sum() / len(completed_trades) * 100,
                'avg_return': returns.mean() * 100,
                'volatility': returns.std() * 100,
                'var_95': np.percentile(returns, 5) * 100,
                'max_loss': returns.min() * 100,
                'max_gain': returns.max() * 100,
                'sharpe_ratio': returns.mean() / returns.std() if returns.std() > 0 else 0,
                'skewness': stats.skew(returns) if len(returns) > 2 else 0,
                'kurtosis': stats.kurtosis(returns) if len(returns) > 3 else 0
            }
            
        return position_risk
        
    def calculate_concentration_risk(self) -> Dict[str, float]:
        """Calculate portfolio concentration risk"""
        trades_df = self.data_collector.get_strategy_performance_data()
        
        if trades_df.empty:
            return {}
            
        open_trades = trades_df[trades_df['status'] == 'open']
        
        if open_trades.empty:
            return {'concentration_risk': 0, 'herfindahl_index': 0}
            
        # Calculate position sizes by symbol
        position_sizes = open_trades.groupby('symbol')['position_size'].sum()
        total_position_size = position_sizes.sum()
        
        if total_position_size == 0:
            return {'concentration_risk': 0, 'herfindahl_index': 0}
            
        # Calculate weights
        weights = position_sizes / total_position_size
        
        # Herfindahl-Hirschman Index (concentration measure)
        herfindahl_index = (weights ** 2).sum()
        
        # Concentration risk score (0-100, higher = more concentrated)
        max_weight = weights.max()
        concentration_score = max_weight * 100
        
        return {
            'concentration_risk': concentration_score,
            'herfindahl_index': herfindahl_index,
            'number_of_positions': len(position_sizes),
            'largest_position_pct': max_weight * 100,
            'top_3_concentration': weights.nlargest(3).sum() * 100 if len(weights) >= 3 else weights.sum() * 100
        }
        
    def generate_risk_report(self, days: int = 30) -> Dict[str, any]:
        """Generate comprehensive risk analysis report"""
        portfolio_risk = self.calculate_portfolio_risk(days)
        position_risk = self.calculate_position_risk(days)
        concentration_risk = self.calculate_concentration_risk()
        
        # Risk level assessment
        risk_level = self._assess_risk_level(portfolio_risk)
        
        # Risk warnings
        warnings = self._generate_risk_warnings(portfolio_risk, concentration_risk)
        
        report = {
            'analysis_period': days,
            'generated_at': datetime.now().isoformat(),
            'portfolio_risk': {
                'var_95_percent': round(portfolio_risk.value_at_risk_95, 2),
                'var_99_percent': round(portfolio_risk.value_at_risk_99, 2),
                'expected_shortfall_95': round(portfolio_risk.expected_shortfall_95, 2),
                'expected_shortfall_99': round(portfolio_risk.expected_shortfall_99, 2),
                'max_drawdown_percent': round(portfolio_risk.max_drawdown, 2),
                'calmar_ratio': round(portfolio_risk.calmar_ratio, 2),
                'sortino_ratio': round(portfolio_risk.sortino_ratio, 2),
                'beta': round(portfolio_risk.beta, 2),
                'alpha_percent': round(portfolio_risk.alpha, 2),
                'market_correlation': round(portfolio_risk.correlation_market, 2),
                'volatility_percent': round(portfolio_risk.volatility, 2),
                'downside_deviation': round(portfolio_risk.downside_deviation, 2)
            },
            'position_risk': position_risk,
            'concentration_risk': concentration_risk,
            'risk_assessment': {
                'overall_risk_level': risk_level,
                'warnings': warnings
            },
            'risk_limits': {
                'max_drawdown_limit': 15.0,
                'var_95_limit': -5.0,
                'concentration_limit': 25.0,
                'position_limit': 5
            }
        }
        
        return report
        
    def _assess_risk_level(self, risk_metrics: RiskMetrics) -> str:
        """Assess overall risk level"""
        risk_score = 0
        
        # Max drawdown assessment
        if risk_metrics.max_drawdown > 20:
            risk_score += 3
        elif risk_metrics.max_drawdown > 10:
            risk_score += 2
        elif risk_metrics.max_drawdown > 5:
            risk_score += 1
            
        # VaR assessment
        if risk_metrics.value_at_risk_95 < -10:
            risk_score += 3
        elif risk_metrics.value_at_risk_95 < -5:
            risk_score += 2
        elif risk_metrics.value_at_risk_95 < -2:
            risk_score += 1
            
        # Volatility assessment
        if risk_metrics.volatility > 50:
            risk_score += 3
        elif risk_metrics.volatility > 30:
            risk_score += 2
        elif risk_metrics.volatility > 15:
            risk_score += 1
            
        # Risk level mapping
        if risk_score >= 7:
            return 'Very High'
        elif risk_score >= 5:
            return 'High'
        elif risk_score >= 3:
            return 'Medium'
        elif risk_score >= 1:
            return 'Low'
        else:
            return 'Very Low'
            
    def _generate_risk_warnings(self, portfolio_risk: RiskMetrics, concentration_risk: Dict) -> List[str]:
        """Generate risk warnings based on metrics"""
        warnings = []
        
        if portfolio_risk.max_drawdown > 15:
            warnings.append(f"High drawdown risk: {portfolio_risk.max_drawdown:.1f}% exceeds 15% limit")
            
        if portfolio_risk.value_at_risk_95 < -5:
            warnings.append(f"High daily loss risk: 95% VaR of {portfolio_risk.value_at_risk_95:.1f}% exceeds -5% limit")
            
        if concentration_risk.get('concentration_risk', 0) > 25:
            warnings.append(f"High concentration risk: {concentration_risk['concentration_risk']:.1f}% in single position")
            
        if portfolio_risk.volatility > 40:
            warnings.append(f"High volatility: {portfolio_risk.volatility:.1f}% annualized volatility")
            
        if portfolio_risk.correlation_market > 0.8:
            warnings.append(f"High market correlation: {portfolio_risk.correlation_market:.2f} limits diversification")
            
        if portfolio_risk.sortino_ratio < 0.5:
            warnings.append(f"Poor risk-adjusted returns: Sortino ratio of {portfolio_risk.sortino_ratio:.2f}")
            
        return warnings