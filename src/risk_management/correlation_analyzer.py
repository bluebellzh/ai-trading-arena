import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import sqlite3
from pathlib import Path
import asyncio
from concurrent.futures import ThreadPoolExecutor

from ..monitoring.enhanced_logger import get_enhanced_logger, log_performance, log_error, log_system_event
from ..monitoring.config_manager import get_config_value

@dataclass
class CorrelationData:
    """Correlation data between assets"""
    symbol1: str
    symbol2: str
    correlation: float
    confidence: float
    timeframe: str
    last_updated: datetime

@dataclass
class CorrelationAlert:
    """Correlation-based alert"""
    alert_type: str  # 'high_correlation', 'concentration_risk', 'diversification_opportunity'
    symbols: List[str]
    correlation: float
    risk_level: str  # 'low', 'medium', 'high', 'critical'
    message: str
    recommendation: str
    timestamp: datetime

@dataclass
class DiversificationMetrics:
    """Portfolio diversification metrics"""
    diversification_ratio: float
    effective_positions: float
    concentration_index: float
    correlation_risk_score: float
    max_correlation: float
    avg_correlation: float
    risk_contribution: Dict[str, float]

class CorrelationAnalyzer:
    """Advanced correlation analysis for portfolio management"""
    
    def __init__(self, db_path: str = "data/trading_bot.db"):
        self.db_path = db_path
        self.logger = get_enhanced_logger()
        
        # Configuration
        self.config = {
            'correlation_threshold_high': 0.8,
            'correlation_threshold_medium': 0.6,
            'concentration_threshold': 0.3,
            'min_data_points': 20,
            'lookback_days': 30,
            'update_frequency_hours': 6,
            'correlation_decay_factor': 0.95  # For exponential weighting
        }
        
        # Correlation cache
        self._correlation_cache: Dict[Tuple[str, str], CorrelationData] = {}
        self._cache_timestamp = None
        
        # Real-time correlation tracking
        self._price_buffer: Dict[str, List[Tuple[datetime, float]]] = {}
        self._buffer_size = 1000
        
        # Alert history
        self._alert_history: List[CorrelationAlert] = []
        
    async def analyze_portfolio_correlations(self, 
                                           current_positions: Dict[str, float],
                                           portfolio_value: float) -> Dict[str, Any]:
        """Comprehensive portfolio correlation analysis"""
        try:
            symbols = list(current_positions.keys())
            
            if len(symbols) < 2:
                return {
                    'status': 'insufficient_positions',
                    'message': 'Need at least 2 positions for correlation analysis'
                }
                
            # Calculate correlation matrix
            correlation_matrix = await self._calculate_correlation_matrix(symbols)
            
            # Calculate diversification metrics
            diversification_metrics = self._calculate_diversification_metrics(
                symbols, current_positions, correlation_matrix
            )
            
            # Check for correlation alerts
            alerts = self._check_correlation_alerts(
                symbols, current_positions, correlation_matrix
            )
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                symbols, current_positions, correlation_matrix, diversification_metrics
            )
            
            # Calculate risk contributions
            risk_contributions = self._calculate_risk_contributions(
                symbols, current_positions, correlation_matrix
            )
            
            analysis_result = {
                'timestamp': datetime.now().isoformat(),
                'portfolio_value': portfolio_value,
                'position_count': len(symbols),
                'correlation_matrix': {
                    'symbols': symbols,
                    'matrix': correlation_matrix.tolist(),
                    'max_correlation': float(np.max(correlation_matrix[np.triu_indices_from(correlation_matrix, k=1)])),
                    'avg_correlation': float(np.mean(correlation_matrix[np.triu_indices_from(correlation_matrix, k=1)]))
                },
                'diversification_metrics': {
                    'diversification_ratio': diversification_metrics.diversification_ratio,
                    'effective_positions': diversification_metrics.effective_positions,
                    'concentration_index': diversification_metrics.concentration_index,
                    'correlation_risk_score': diversification_metrics.correlation_risk_score
                },
                'risk_contributions': risk_contributions,
                'alerts': [self._alert_to_dict(alert) for alert in alerts],
                'recommendations': recommendations
            }
            
            log_performance(
                'correlation_analysis_completed',
                len(symbols),
                unit='positions',
                max_correlation=analysis_result['correlation_matrix']['max_correlation'],
                diversification_ratio=diversification_metrics.diversification_ratio
            )
            
            return analysis_result
            
        except Exception as e:
            log_error('CORRELATION_ANALYSIS_ERROR', f"Correlation analysis failed: {e}", e)
            return {'status': 'error', 'message': str(e)}
            
    async def _calculate_correlation_matrix(self, symbols: List[str]) -> np.ndarray:
        """Calculate correlation matrix for given symbols"""
        n = len(symbols)
        correlation_matrix = np.eye(n)
        
        # Use ThreadPoolExecutor for parallel correlation calculations
        with ThreadPoolExecutor(max_workers=4) as executor:
            correlation_tasks = []
            
            for i in range(n):
                for j in range(i + 1, n):
                    task = asyncio.get_event_loop().run_in_executor(
                        executor,
                        self._calculate_pairwise_correlation,
                        symbols[i], symbols[j]
                    )
                    correlation_tasks.append((i, j, task))
                    
            # Wait for all correlations to complete
            for i, j, task in correlation_tasks:
                correlation = await task
                correlation_matrix[i, j] = correlation
                correlation_matrix[j, i] = correlation
                
        return correlation_matrix
        
    def _calculate_pairwise_correlation(self, symbol1: str, symbol2: str) -> float:
        """Calculate correlation between two symbols"""
        try:
            # Check cache first
            cache_key = tuple(sorted([symbol1, symbol2]))
            if cache_key in self._correlation_cache:
                cached_data = self._correlation_cache[cache_key]
                # Check if cache is still valid
                if (datetime.now() - cached_data.last_updated).total_seconds() < self.config['update_frequency_hours'] * 3600:
                    return cached_data.correlation
                    
            # Get price data for both symbols
            prices1 = self._get_price_series(symbol1)
            prices2 = self._get_price_series(symbol2)
            
            if len(prices1) < self.config['min_data_points'] or len(prices2) < self.config['min_data_points']:
                # Use static correlation for insufficient data
                correlation = self._get_static_correlation(symbol1, symbol2)
            else:
                # Calculate returns
                returns1 = self._calculate_returns(prices1)
                returns2 = self._calculate_returns(prices2)
                
                # Align data points by timestamp
                aligned_returns1, aligned_returns2 = self._align_returns(returns1, returns2)
                
                if len(aligned_returns1) < self.config['min_data_points']:
                    correlation = self._get_static_correlation(symbol1, symbol2)
                else:
                    # Calculate correlation with exponential weighting
                    correlation = self._calculate_weighted_correlation(aligned_returns1, aligned_returns2)
                    
            # Cache the result
            self._correlation_cache[cache_key] = CorrelationData(
                symbol1=symbol1,
                symbol2=symbol2,
                correlation=correlation,
                confidence=min(len(prices1), len(prices2)) / 100.0,  # Confidence based on data points
                timeframe=f"{self.config['lookback_days']}d",
                last_updated=datetime.now()
            )
            
            return correlation
            
        except Exception as e:
            log_error('PAIRWISE_CORRELATION_ERROR', f"Failed to calculate correlation between {symbol1} and {symbol2}: {e}", e)
            return self._get_static_correlation(symbol1, symbol2)
            
    def _get_price_series(self, symbol: str) -> List[Tuple[datetime, float]]:
        """Get price series for symbol from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get recent trade prices as proxy for market prices
            cutoff_date = datetime.now() - timedelta(days=self.config['lookback_days'])
            
            cursor.execute("""
                SELECT created_at, entry_price
                FROM paper_trades 
                WHERE symbol = ? AND entry_price IS NOT NULL
                AND datetime(created_at) > datetime(?)
                ORDER BY created_at
            """, (symbol, cutoff_date.isoformat()))
            
            prices = []
            for row in cursor.fetchall():
                timestamp = datetime.fromisoformat(row[0].replace('Z', '+00:00'))
                price = float(row[1])
                prices.append((timestamp, price))
                
            conn.close()
            
            # If we don't have enough trade data, use synthetic data
            if len(prices) < self.config['min_data_points']:
                prices = self._generate_synthetic_prices(symbol)
                
            return prices
            
        except Exception as e:
            log_error('PRICE_SERIES_ERROR', f"Failed to get price series for {symbol}: {e}", e)
            return self._generate_synthetic_prices(symbol)
            
    def _generate_synthetic_prices(self, symbol: str) -> List[Tuple[datetime, float]]:
        """Generate synthetic price data for correlation calculation"""
        base_price = 100.0  # Base price
        volatility = self._get_symbol_volatility(symbol)
        
        prices = []
        current_time = datetime.now() - timedelta(days=self.config['lookback_days'])
        current_price = base_price
        
        for i in range(self.config['lookback_days'] * 24):  # Hourly data
            # Random walk with drift
            price_change = np.random.normal(0, volatility * current_price / np.sqrt(365 * 24))
            current_price += price_change
            current_price = max(current_price, base_price * 0.1)  # Prevent negative prices
            
            prices.append((current_time, current_price))
            current_time += timedelta(hours=1)
            
        return prices
        
    def _get_symbol_volatility(self, symbol: str) -> float:
        """Get symbol volatility for synthetic data generation"""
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
        
    def _extract_base_symbol(self, symbol: str) -> str:
        """Extract base symbol from trading pair"""
        if '/' in symbol:
            return symbol.split('/')[0]
        else:
            return symbol.replace('USDT', '').replace('USD', '')
            
    def _calculate_returns(self, prices: List[Tuple[datetime, float]]) -> List[Tuple[datetime, float]]:
        """Calculate returns from price series"""
        if len(prices) < 2:
            return []
            
        returns = []
        for i in range(1, len(prices)):
            timestamp = prices[i][0]
            price_return = (prices[i][1] - prices[i-1][1]) / prices[i-1][1]
            returns.append((timestamp, price_return))
            
        return returns
        
    def _align_returns(self, 
                      returns1: List[Tuple[datetime, float]], 
                      returns2: List[Tuple[datetime, float]]) -> Tuple[List[float], List[float]]:
        """Align returns by timestamp"""
        # Convert to dictionaries for easier lookup
        dict1 = {timestamp: ret for timestamp, ret in returns1}
        dict2 = {timestamp: ret for timestamp, ret in returns2}
        
        # Find common timestamps
        common_timestamps = set(dict1.keys()) & set(dict2.keys())
        common_timestamps = sorted(common_timestamps)
        
        aligned1 = [dict1[ts] for ts in common_timestamps]
        aligned2 = [dict2[ts] for ts in common_timestamps]
        
        return aligned1, aligned2
        
    def _calculate_weighted_correlation(self, returns1: List[float], returns2: List[float]) -> float:
        """Calculate correlation with exponential weighting (more recent data weighted higher)"""
        if len(returns1) != len(returns2) or len(returns1) < 2:
            return 0.0
            
        # Create exponential weights (more recent = higher weight)
        n = len(returns1)
        weights = np.array([self.config['correlation_decay_factor'] ** (n - i - 1) for i in range(n)])
        weights = weights / np.sum(weights)  # Normalize
        
        # Calculate weighted correlation
        mean1 = np.average(returns1, weights=weights)
        mean2 = np.average(returns2, weights=weights)
        
        # Weighted covariance
        cov = np.average((np.array(returns1) - mean1) * (np.array(returns2) - mean2), weights=weights)
        
        # Weighted standard deviations
        std1 = np.sqrt(np.average((np.array(returns1) - mean1) ** 2, weights=weights))
        std2 = np.sqrt(np.average((np.array(returns2) - mean2) ** 2, weights=weights))
        
        if std1 == 0 or std2 == 0:
            return 0.0
            
        correlation = cov / (std1 * std2)
        return max(-1.0, min(1.0, correlation))  # Clamp to [-1, 1]
        
    def _get_static_correlation(self, symbol1: str, symbol2: str) -> float:
        """Get static correlation between symbols for fallback"""
        base1 = self._extract_base_symbol(symbol1)
        base2 = self._extract_base_symbol(symbol2)
        
        if base1 == base2:
            return 1.0
            
        # Static correlation matrix for major crypto pairs
        correlation_map = {
            ('BTC', 'ETH'): 0.85,
            ('BTC', 'ADA'): 0.72,
            ('BTC', 'DOT'): 0.78,
            ('BTC', 'MATIC'): 0.65,
            ('BTC', 'LINK'): 0.68,
            ('ETH', 'ADA'): 0.68,
            ('ETH', 'DOT'): 0.75,
            ('ETH', 'MATIC'): 0.82,
            ('ETH', 'LINK'): 0.79,
            ('ADA', 'DOT'): 0.58,
            ('ADA', 'MATIC'): 0.52,
            ('ADA', 'LINK'): 0.55,
            ('DOT', 'MATIC'): 0.61,
            ('DOT', 'LINK'): 0.64,
            ('MATIC', 'LINK'): 0.71
        }
        
        # Check both directions
        correlation = correlation_map.get((base1, base2))
        if correlation is None:
            correlation = correlation_map.get((base2, base1))
            
        return correlation or 0.4  # Default moderate correlation
        
    def _calculate_diversification_metrics(self, 
                                         symbols: List[str],
                                         positions: Dict[str, float],
                                         correlation_matrix: np.ndarray) -> DiversificationMetrics:
        """Calculate portfolio diversification metrics"""
        n = len(symbols)
        weights = np.array([positions[symbol] for symbol in symbols])
        
        # Diversification ratio (portfolio volatility / weighted average volatility)
        individual_vols = np.array([self._get_symbol_volatility(symbol) for symbol in symbols])
        portfolio_variance = np.dot(weights, np.dot(correlation_matrix * np.outer(individual_vols, individual_vols), weights))
        portfolio_vol = np.sqrt(portfolio_variance)
        weighted_avg_vol = np.dot(weights, individual_vols)
        
        diversification_ratio = weighted_avg_vol / portfolio_vol if portfolio_vol > 0 else 1.0
        
        # Effective number of positions (inverse of sum of squared weights)
        effective_positions = 1.0 / np.sum(weights ** 2) if np.sum(weights ** 2) > 0 else 1.0
        
        # Concentration index (Herfindahl index)
        concentration_index = np.sum(weights ** 2)
        
        # Correlation risk score (average correlation weighted by position sizes)
        correlation_risk = 0.0
        total_weight_pairs = 0.0
        
        for i in range(n):
            for j in range(i + 1, n):
                pair_weight = weights[i] * weights[j]
                correlation_risk += pair_weight * abs(correlation_matrix[i, j])
                total_weight_pairs += pair_weight
                
        correlation_risk_score = correlation_risk / total_weight_pairs if total_weight_pairs > 0 else 0.0
        
        # Risk contribution by position
        risk_contributions = {}
        for i, symbol in enumerate(symbols):
            # Marginal contribution to risk
            marginal_risk = np.dot(correlation_matrix[i] * individual_vols[i] * individual_vols, weights) / portfolio_vol
            risk_contribution = weights[i] * marginal_risk / portfolio_vol
            risk_contributions[symbol] = risk_contribution
            
        return DiversificationMetrics(
            diversification_ratio=diversification_ratio,
            effective_positions=effective_positions,
            concentration_index=concentration_index,
            correlation_risk_score=correlation_risk_score,
            max_correlation=float(np.max(correlation_matrix[np.triu_indices_from(correlation_matrix, k=1)])),
            avg_correlation=float(np.mean(correlation_matrix[np.triu_indices_from(correlation_matrix, k=1)])),
            risk_contribution=risk_contributions
        )
        
    def _check_correlation_alerts(self, 
                                symbols: List[str],
                                positions: Dict[str, float],
                                correlation_matrix: np.ndarray) -> List[CorrelationAlert]:
        """Check for correlation-based alerts"""
        alerts = []
        n = len(symbols)
        
        # Check for high correlations
        for i in range(n):
            for j in range(i + 1, n):
                correlation = correlation_matrix[i, j]
                combined_position = positions[symbols[i]] + positions[symbols[j]]
                
                if correlation > self.config['correlation_threshold_high']:
                    risk_level = 'critical' if combined_position > 0.4 else 'high'
                    alerts.append(CorrelationAlert(
                        alert_type='high_correlation',
                        symbols=[symbols[i], symbols[j]],
                        correlation=correlation,
                        risk_level=risk_level,
                        message=f"High correlation ({correlation:.2f}) between {symbols[i]} and {symbols[j]}",
                        recommendation=f"Consider reducing position in one of these assets (combined: {combined_position*100:.1f}%)",
                        timestamp=datetime.now()
                    ))
                    
        # Check for concentration risk
        max_position = max(positions.values())
        if max_position > self.config['concentration_threshold']:
            max_symbol = max(positions.keys(), key=lambda k: positions[k])
            alerts.append(CorrelationAlert(
                alert_type='concentration_risk',
                symbols=[max_symbol],
                correlation=1.0,
                risk_level='high' if max_position > 0.5 else 'medium',
                message=f"High concentration in {max_symbol} ({max_position*100:.1f}%)",
                recommendation="Consider diversifying into other assets",
                timestamp=datetime.now()
            ))
            
        # Store alerts in history
        self._alert_history.extend(alerts)
        
        # Keep only recent alerts
        cutoff_time = datetime.now() - timedelta(days=7)
        self._alert_history = [a for a in self._alert_history if a.timestamp > cutoff_time]
        
        return alerts
        
    def _generate_recommendations(self, 
                                symbols: List[str],
                                positions: Dict[str, float],
                                correlation_matrix: np.ndarray,
                                diversification_metrics: DiversificationMetrics) -> List[str]:
        """Generate portfolio optimization recommendations"""
        recommendations = []
        
        # Diversification recommendations
        if diversification_metrics.diversification_ratio < 1.2:
            recommendations.append("Portfolio shows low diversification benefit. Consider adding uncorrelated assets.")
            
        if diversification_metrics.effective_positions < len(symbols) * 0.7:
            recommendations.append("Position sizes are uneven. Consider rebalancing for better diversification.")
            
        if diversification_metrics.correlation_risk_score > 0.6:
            recommendations.append("High correlation risk detected. Review position sizes in correlated assets.")
            
        # Concentration recommendations
        if diversification_metrics.concentration_index > 0.4:
            recommendations.append("Portfolio concentration is high. Consider spreading positions more evenly.")
            
        # Specific asset recommendations
        max_correlation_pair = None
        max_correlation = 0
        
        for i in range(len(symbols)):
            for j in range(i + 1, len(symbols)):
                if correlation_matrix[i, j] > max_correlation:
                    max_correlation = correlation_matrix[i, j]
                    max_correlation_pair = (symbols[i], symbols[j])
                    
        if max_correlation > 0.8 and max_correlation_pair:
            combined_position = positions[max_correlation_pair[0]] + positions[max_correlation_pair[1]]
            if combined_position > 0.3:
                recommendations.append(
                    f"Consider reducing exposure to {max_correlation_pair[0]} or {max_correlation_pair[1]} "
                    f"due to high correlation ({max_correlation:.2f})"
                )
                
        return recommendations
        
    def _calculate_risk_contributions(self, 
                                    symbols: List[str],
                                    positions: Dict[str, float],
                                    correlation_matrix: np.ndarray) -> Dict[str, float]:
        """Calculate risk contribution of each position"""
        risk_contributions = {}
        
        # This is a simplified risk contribution calculation
        # In practice, you might want to use more sophisticated methods
        
        for i, symbol in enumerate(symbols):
            # Calculate this position's contribution to overall portfolio correlation
            position_correlation_impact = 0.0
            
            for j, other_symbol in enumerate(symbols):
                if i != j:
                    correlation_impact = abs(correlation_matrix[i, j]) * positions[symbol] * positions[other_symbol]
                    position_correlation_impact += correlation_impact
                    
            risk_contributions[symbol] = position_correlation_impact
            
        # Normalize to percentages
        total_risk = sum(risk_contributions.values())
        if total_risk > 0:
            risk_contributions = {k: (v / total_risk) * 100 for k, v in risk_contributions.items()}
            
        return risk_contributions
        
    def _alert_to_dict(self, alert: CorrelationAlert) -> Dict[str, Any]:
        """Convert alert to dictionary"""
        return {
            'alert_type': alert.alert_type,
            'symbols': alert.symbols,
            'correlation': alert.correlation,
            'risk_level': alert.risk_level,
            'message': alert.message,
            'recommendation': alert.recommendation,
            'timestamp': alert.timestamp.isoformat()
        }
        
    def get_correlation_summary(self, days: int = 7) -> Dict[str, Any]:
        """Get correlation analysis summary"""
        recent_alerts = [
            a for a in self._alert_history 
            if a.timestamp > datetime.now() - timedelta(days=days)
        ]
        
        alert_counts = {}
        for alert in recent_alerts:
            alert_counts[alert.alert_type] = alert_counts.get(alert.alert_type, 0) + 1
            
        return {
            'total_alerts': len(recent_alerts),
            'alert_breakdown': alert_counts,
            'cache_size': len(self._correlation_cache),
            'last_analysis': self._cache_timestamp.isoformat() if self._cache_timestamp else None,
            'config': self.config
        }

# Global correlation analyzer instance
_correlation_analyzer = None

def get_correlation_analyzer() -> CorrelationAnalyzer:
    """Get global correlation analyzer instance"""
    global _correlation_analyzer
    if _correlation_analyzer is None:
        _correlation_analyzer = CorrelationAnalyzer()
    return _correlation_analyzer

# Convenience functions
async def analyze_portfolio_correlations(current_positions: Dict[str, float],
                                       portfolio_value: float) -> Dict[str, Any]:
    """Analyze portfolio correlations"""
    return await get_correlation_analyzer().analyze_portfolio_correlations(
        current_positions, portfolio_value
    )