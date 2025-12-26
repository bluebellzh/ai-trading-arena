import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import sqlite3
from pathlib import Path
from enum import Enum

from ..monitoring.enhanced_logger import get_enhanced_logger, log_performance, log_error, log_system_event
from ..monitoring.config_manager import get_config_value

class ProtectionLevel(Enum):
    """Drawdown protection levels"""
    NONE = "none"
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"
    EMERGENCY = "emergency"

@dataclass
class DrawdownMetrics:
    """Drawdown metrics and statistics"""
    current_drawdown: float
    max_drawdown: float
    drawdown_duration_days: int
    underwater_percentage: float
    recovery_factor: float
    var_95: float
    var_99: float
    expected_shortfall: float
    calmar_ratio: float

@dataclass
class ProtectionAction:
    """Protection action to take"""
    action_type: str  # 'reduce_positions', 'pause_trading', 'emergency_exit', 'increase_cash'
    severity: str     # 'low', 'medium', 'high', 'critical'
    target_reduction: float  # Percentage to reduce positions
    affected_positions: List[str]
    reason: str
    timestamp: datetime
    estimated_impact: float

@dataclass
class ProtectionSettings:
    """Drawdown protection settings"""
    max_drawdown_threshold: float = 0.15  # 15% max drawdown
    daily_loss_threshold: float = 0.05    # 5% daily loss limit
    weekly_loss_threshold: float = 0.10   # 10% weekly loss limit
    var_threshold: float = 0.03           # 3% VaR threshold
    correlation_spike_threshold: float = 0.9  # High correlation threshold
    volatility_spike_threshold: float = 2.0   # 2x normal volatility
    recovery_threshold: float = 0.95      # 95% recovery to resume normal trading
    emergency_threshold: float = 0.25     # 25% drawdown triggers emergency

class DrawdownProtectionSystem:
    """Advanced drawdown protection and risk management system"""
    
    def __init__(self, db_path: str = "data/trading_bot.db"):
        self.db_path = db_path
        self.logger = get_enhanced_logger()
        
        # Protection settings
        self.settings = ProtectionSettings()
        
        # Current protection state
        self.current_protection_level = ProtectionLevel.NONE
        self.protection_start_time: Optional[datetime] = None
        self.baseline_portfolio_value: Optional[float] = None
        
        # Metrics tracking
        self.drawdown_history: List[Dict[str, Any]] = []
        self.protection_actions: List[ProtectionAction] = []
        
        # Portfolio state tracking
        self.portfolio_high_water_mark = 0.0
        self.daily_returns: List[float] = []
        self.volatility_estimates: Dict[str, float] = {}
        
    def evaluate_protection_status(self, 
                                 current_portfolio_value: float,
                                 current_positions: Dict[str, float],
                                 market_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Evaluate current protection status and recommend actions"""
        try:
            # Update high water mark
            if current_portfolio_value > self.portfolio_high_water_mark:
                self.portfolio_high_water_mark = current_portfolio_value
                
            # Calculate current drawdown metrics
            drawdown_metrics = self._calculate_drawdown_metrics(current_portfolio_value)
            
            # Assess market conditions
            market_stress_score = self._assess_market_stress(market_data)
            
            # Determine protection level needed
            required_protection_level = self._determine_protection_level(
                drawdown_metrics, market_stress_score, current_positions
            )
            
            # Generate protection actions if needed
            protection_actions = []
            if required_protection_level != ProtectionLevel.NONE:
                protection_actions = self._generate_protection_actions(
                    required_protection_level, drawdown_metrics, current_positions
                )
                
            # Update protection state
            self._update_protection_state(required_protection_level, protection_actions)
            
            # Log protection status
            log_performance(
                'drawdown_protection_evaluated',
                drawdown_metrics.current_drawdown * 100,
                unit='%',
                protection_level=required_protection_level.value,
                market_stress=market_stress_score
            )
            
            return {
                'timestamp': datetime.now().isoformat(),
                'portfolio_value': current_portfolio_value,
                'high_water_mark': self.portfolio_high_water_mark,
                'protection_level': required_protection_level.value,
                'protection_active': required_protection_level != ProtectionLevel.NONE,
                'drawdown_metrics': self._metrics_to_dict(drawdown_metrics),
                'market_stress_score': market_stress_score,
                'protection_actions': [self._action_to_dict(action) for action in protection_actions],
                'recommendations': self._generate_recommendations(drawdown_metrics, required_protection_level),
                'status': self._get_protection_status_message(required_protection_level, drawdown_metrics)
            }
            
        except Exception as e:
            log_error('DRAWDOWN_PROTECTION_ERROR', f"Drawdown protection evaluation failed: {e}", e)
            return {
                'timestamp': datetime.now().isoformat(),
                'status': 'error',
                'message': str(e)
            }
            
    def _calculate_drawdown_metrics(self, current_portfolio_value: float) -> DrawdownMetrics:
        """Calculate comprehensive drawdown metrics"""
        # Current drawdown
        current_drawdown = 0.0
        if self.portfolio_high_water_mark > 0:
            current_drawdown = (self.portfolio_high_water_mark - current_portfolio_value) / self.portfolio_high_water_mark
            
        # Get historical portfolio values
        historical_values = self._get_historical_portfolio_values()
        
        # Calculate max drawdown from historical data
        max_drawdown = self._calculate_max_drawdown(historical_values)
        
        # Calculate drawdown duration
        drawdown_duration_days = self._calculate_drawdown_duration(historical_values)
        
        # Calculate underwater percentage (time spent in drawdown)
        underwater_percentage = self._calculate_underwater_percentage(historical_values)
        
        # Calculate recovery factor
        recovery_factor = self._calculate_recovery_factor(historical_values)
        
        # Calculate VaR and Expected Shortfall
        returns = self._calculate_portfolio_returns(historical_values)
        var_95 = self._calculate_var(returns, 0.95) if returns else 0.0
        var_99 = self._calculate_var(returns, 0.99) if returns else 0.0
        expected_shortfall = self._calculate_expected_shortfall(returns, 0.95) if returns else 0.0
        
        # Calculate Calmar ratio
        calmar_ratio = self._calculate_calmar_ratio(returns, max_drawdown)
        
        return DrawdownMetrics(
            current_drawdown=current_drawdown,
            max_drawdown=max_drawdown,
            drawdown_duration_days=drawdown_duration_days,
            underwater_percentage=underwater_percentage,
            recovery_factor=recovery_factor,
            var_95=var_95,
            var_99=var_99,
            expected_shortfall=expected_shortfall,
            calmar_ratio=calmar_ratio
        )
        
    def _get_historical_portfolio_values(self, days: int = 90) -> List[Tuple[datetime, float]]:
        """Get historical portfolio values"""
        try:
            # In a real implementation, this would fetch actual portfolio values
            # For now, we'll create synthetic data based on trading history
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cutoff_date = datetime.now() - timedelta(days=days)
            
            # Get trade history to estimate portfolio performance
            cursor.execute("""
                SELECT DATE(created_at) as trade_date, SUM(pnl) as daily_pnl
                FROM paper_trades 
                WHERE datetime(created_at) > datetime(?)
                AND status = 'closed'
                GROUP BY DATE(created_at)
                ORDER BY trade_date
            """, (cutoff_date.isoformat(),))
            
            trade_data = cursor.fetchall()
            conn.close()
            
            # Build portfolio value series
            portfolio_values = []
            current_value = self.portfolio_high_water_mark or 10000.0  # Default starting value
            
            if trade_data:
                for date_str, daily_pnl in trade_data:
                    trade_date = datetime.strptime(date_str, '%Y-%m-%d')
                    if daily_pnl:
                        current_value += daily_pnl
                    portfolio_values.append((trade_date, current_value))
            else:
                # Generate synthetic portfolio history if no trade data
                portfolio_values = self._generate_synthetic_portfolio_history(days, current_value)
                
            return portfolio_values
            
        except Exception as e:
            log_error('HISTORICAL_VALUES_ERROR', f"Failed to get historical portfolio values: {e}", e)
            # Return synthetic data as fallback
            return self._generate_synthetic_portfolio_history(days, 10000.0)
            
    def _generate_synthetic_portfolio_history(self, days: int, starting_value: float) -> List[Tuple[datetime, float]]:
        """Generate synthetic portfolio history for testing"""
        values = []
        current_value = starting_value
        current_date = datetime.now() - timedelta(days=days)
        
        # Simulate portfolio with some volatility and potential drawdown
        np.random.seed(42)  # For reproducible results
        
        for i in range(days):
            # Add some daily return with volatility
            daily_return = np.random.normal(0.001, 0.02)  # 0.1% average daily return, 2% volatility
            
            # Add some market stress periods
            if i > 30 and i < 45:  # Simulate a drawdown period
                daily_return = np.random.normal(-0.003, 0.03)  # Negative returns with higher volatility
                
            current_value *= (1 + daily_return)
            values.append((current_date, current_value))
            current_date += timedelta(days=1)
            
        return values
        
    def _calculate_max_drawdown(self, portfolio_values: List[Tuple[datetime, float]]) -> float:
        """Calculate maximum drawdown from portfolio values"""
        if len(portfolio_values) < 2:
            return 0.0
            
        values = [v[1] for v in portfolio_values]
        peak = values[0]
        max_drawdown = 0.0
        
        for value in values:
            if value > peak:
                peak = value
            else:
                drawdown = (peak - value) / peak
                max_drawdown = max(max_drawdown, drawdown)
                
        return max_drawdown
        
    def _calculate_drawdown_duration(self, portfolio_values: List[Tuple[datetime, float]]) -> int:
        """Calculate current drawdown duration in days"""
        if len(portfolio_values) < 2:
            return 0
            
        values = [v[1] for v in portfolio_values]
        dates = [v[0] for v in portfolio_values]
        
        # Find the last peak
        peak_value = max(values)
        peak_index = len(values) - 1 - values[::-1].index(peak_value)
        
        # If we're still at peak, no drawdown
        if peak_index == len(values) - 1:
            return 0
            
        # Calculate days since peak
        peak_date = dates[peak_index]
        current_date = dates[-1]
        
        return (current_date - peak_date).days
        
    def _calculate_underwater_percentage(self, portfolio_values: List[Tuple[datetime, float]]) -> float:
        """Calculate percentage of time spent underwater (in drawdown)"""
        if len(portfolio_values) < 2:
            return 0.0
            
        values = [v[1] for v in portfolio_values]
        underwater_days = 0
        running_peak = values[0]
        
        for value in values:
            if value >= running_peak:
                running_peak = value
            else:
                underwater_days += 1
                
        return underwater_days / len(values)
        
    def _calculate_recovery_factor(self, portfolio_values: List[Tuple[datetime, float]]) -> float:
        """Calculate recovery factor (gain needed to recover from max drawdown)"""
        max_drawdown = self._calculate_max_drawdown(portfolio_values)
        if max_drawdown == 0:
            return 0.0
        return max_drawdown / (1 - max_drawdown)
        
    def _calculate_portfolio_returns(self, portfolio_values: List[Tuple[datetime, float]]) -> List[float]:
        """Calculate daily portfolio returns"""
        if len(portfolio_values) < 2:
            return []
            
        values = [v[1] for v in portfolio_values]
        returns = []
        
        for i in range(1, len(values)):
            if values[i-1] > 0:
                daily_return = (values[i] - values[i-1]) / values[i-1]
                returns.append(daily_return)
                
        return returns
        
    def _calculate_var(self, returns: List[float], confidence_level: float) -> float:
        """Calculate Value at Risk at given confidence level"""
        if not returns:
            return 0.0
        return -np.percentile(returns, (1 - confidence_level) * 100)
        
    def _calculate_expected_shortfall(self, returns: List[float], confidence_level: float) -> float:
        """Calculate Expected Shortfall (Conditional VaR)"""
        if not returns:
            return 0.0
        var = self._calculate_var(returns, confidence_level)
        tail_returns = [r for r in returns if r <= -var]
        return -np.mean(tail_returns) if tail_returns else 0.0
        
    def _calculate_calmar_ratio(self, returns: List[float], max_drawdown: float) -> float:
        """Calculate Calmar ratio (annual return / max drawdown)"""
        if not returns or max_drawdown == 0:
            return 0.0
        annual_return = np.mean(returns) * 252  # Assuming daily returns
        return annual_return / max_drawdown
        
    def _assess_market_stress(self, market_data: Optional[Dict[str, Any]]) -> float:
        """Assess market stress level (0-1, where 1 is maximum stress)"""
        stress_score = 0.0
        
        if not market_data:
            # Use default indicators if no market data provided
            return 0.3  # Moderate stress assumption
            
        # VIX-like volatility indicator
        if 'volatility' in market_data:
            vol = market_data['volatility']
            if vol > 0.5:  # Very high volatility
                stress_score += 0.4
            elif vol > 0.3:  # High volatility
                stress_score += 0.2
                
        # Correlation spike (when all assets move together)
        if 'avg_correlation' in market_data:
            corr = market_data['avg_correlation']
            if corr > 0.8:  # Very high correlation
                stress_score += 0.3
            elif corr > 0.6:  # High correlation
                stress_score += 0.15
                
        # Market direction (steep declines indicate stress)
        if 'market_trend' in market_data:
            trend = market_data['market_trend']
            if trend < -0.1:  # Sharp decline
                stress_score += 0.3
            elif trend < -0.05:  # Moderate decline
                stress_score += 0.15
                
        return min(stress_score, 1.0)
        
    def _determine_protection_level(self, 
                                  drawdown_metrics: DrawdownMetrics,
                                  market_stress_score: float,
                                  current_positions: Dict[str, float]) -> ProtectionLevel:
        """Determine required protection level based on current conditions"""
        
        # Emergency level - immediate action required
        if (drawdown_metrics.current_drawdown > self.settings.emergency_threshold or
            drawdown_metrics.var_99 > 0.15):
            return ProtectionLevel.EMERGENCY
            
        # Aggressive protection
        if (drawdown_metrics.current_drawdown > self.settings.max_drawdown_threshold or
            drawdown_metrics.var_95 > self.settings.var_threshold * 2 or
            market_stress_score > 0.8):
            return ProtectionLevel.AGGRESSIVE
            
        # Moderate protection
        if (drawdown_metrics.current_drawdown > self.settings.max_drawdown_threshold * 0.7 or
            drawdown_metrics.var_95 > self.settings.var_threshold or
            market_stress_score > 0.6 or
            drawdown_metrics.drawdown_duration_days > 14):
            return ProtectionLevel.MODERATE
            
        # Conservative protection
        if (drawdown_metrics.current_drawdown > self.settings.max_drawdown_threshold * 0.4 or
            market_stress_score > 0.4 or
            drawdown_metrics.underwater_percentage > 0.3):
            return ProtectionLevel.CONSERVATIVE
            
        return ProtectionLevel.NONE
        
    def _generate_protection_actions(self, 
                                   protection_level: ProtectionLevel,
                                   drawdown_metrics: DrawdownMetrics,
                                   current_positions: Dict[str, float]) -> List[ProtectionAction]:
        """Generate specific protection actions based on protection level"""
        actions = []
        
        if protection_level == ProtectionLevel.EMERGENCY:
            # Emergency: Close all positions
            actions.append(ProtectionAction(
                action_type='emergency_exit',
                severity='critical',
                target_reduction=1.0,  # 100% reduction
                affected_positions=list(current_positions.keys()),
                reason=f"Emergency drawdown protection triggered (drawdown: {drawdown_metrics.current_drawdown:.1%})",
                timestamp=datetime.now(),
                estimated_impact=-0.02  # Estimated 2% cost for emergency exit
            ))
            
        elif protection_level == ProtectionLevel.AGGRESSIVE:
            # Aggressive: Reduce positions by 75%
            actions.append(ProtectionAction(
                action_type='reduce_positions',
                severity='high',
                target_reduction=0.75,
                affected_positions=list(current_positions.keys()),
                reason=f"Aggressive protection due to high drawdown ({drawdown_metrics.current_drawdown:.1%})",
                timestamp=datetime.now(),
                estimated_impact=-0.01
            ))
            
            # Pause new trading
            actions.append(ProtectionAction(
                action_type='pause_trading',
                severity='high',
                target_reduction=0.0,
                affected_positions=[],
                reason="Pause trading until market conditions improve",
                timestamp=datetime.now(),
                estimated_impact=0.0
            ))
            
        elif protection_level == ProtectionLevel.MODERATE:
            # Moderate: Reduce positions by 50%
            actions.append(ProtectionAction(
                action_type='reduce_positions',
                severity='medium',
                target_reduction=0.50,
                affected_positions=list(current_positions.keys()),
                reason=f"Moderate protection due to drawdown ({drawdown_metrics.current_drawdown:.1%})",
                timestamp=datetime.now(),
                estimated_impact=-0.005
            ))
            
        elif protection_level == ProtectionLevel.CONSERVATIVE:
            # Conservative: Reduce positions by 25%
            actions.append(ProtectionAction(
                action_type='reduce_positions',
                severity='low',
                target_reduction=0.25,
                affected_positions=list(current_positions.keys()),
                reason=f"Conservative protection due to early drawdown warning",
                timestamp=datetime.now(),
                estimated_impact=-0.002
            ))
            
        return actions
        
    def _update_protection_state(self, 
                               protection_level: ProtectionLevel,
                               actions: List[ProtectionAction]):
        """Update internal protection state"""
        if protection_level != self.current_protection_level:
            log_system_event(
                'PROTECTION_LEVEL_CHANGED',
                f"Protection level changed from {self.current_protection_level.value} to {protection_level.value}"
            )
            
            self.current_protection_level = protection_level
            
            if protection_level != ProtectionLevel.NONE and self.protection_start_time is None:
                self.protection_start_time = datetime.now()
            elif protection_level == ProtectionLevel.NONE:
                self.protection_start_time = None
                
        # Store protection actions
        self.protection_actions.extend(actions)
        
        # Keep only recent actions (last 30 days)
        cutoff_date = datetime.now() - timedelta(days=30)
        self.protection_actions = [
            action for action in self.protection_actions 
            if action.timestamp > cutoff_date
        ]
        
    def _generate_recommendations(self, 
                                drawdown_metrics: DrawdownMetrics,
                                protection_level: ProtectionLevel) -> List[str]:
        """Generate human-readable recommendations"""
        recommendations = []
        
        if protection_level == ProtectionLevel.EMERGENCY:
            recommendations.append("EMERGENCY: Immediately exit all positions to prevent further losses")
            recommendations.append("Review and adjust risk management parameters before resuming trading")
            
        elif protection_level == ProtectionLevel.AGGRESSIVE:
            recommendations.append("Significantly reduce position sizes to limit further downside")
            recommendations.append("Pause automated trading until market conditions stabilize")
            recommendations.append("Consider reducing maximum position sizes for future trades")
            
        elif protection_level == ProtectionLevel.MODERATE:
            recommendations.append("Reduce position sizes to manage risk during uncertain period")
            recommendations.append("Monitor market conditions closely for signs of improvement")
            recommendations.append("Consider tightening stop-loss levels on remaining positions")
            
        elif protection_level == ProtectionLevel.CONSERVATIVE:
            recommendations.append("Consider small position size reduction as precautionary measure")
            recommendations.append("Monitor drawdown levels closely")
            recommendations.append("Be prepared to take more aggressive action if conditions worsen")
            
        else:
            if drawdown_metrics.max_drawdown > 0.1:
                recommendations.append("Review recent performance and consider risk management improvements")
            if drawdown_metrics.calmar_ratio < 0.5:
                recommendations.append("Consider strategies to improve risk-adjusted returns")
                
        return recommendations
        
    def _get_protection_status_message(self, 
                                     protection_level: ProtectionLevel,
                                     drawdown_metrics: DrawdownMetrics) -> str:
        """Get human-readable protection status message"""
        if protection_level == ProtectionLevel.EMERGENCY:
            return f"🚨 EMERGENCY PROTECTION ACTIVE - Drawdown: {drawdown_metrics.current_drawdown:.1%}"
        elif protection_level == ProtectionLevel.AGGRESSIVE:
            return f"🔴 AGGRESSIVE PROTECTION ACTIVE - Drawdown: {drawdown_metrics.current_drawdown:.1%}"
        elif protection_level == ProtectionLevel.MODERATE:
            return f"🟡 MODERATE PROTECTION ACTIVE - Drawdown: {drawdown_metrics.current_drawdown:.1%}"
        elif protection_level == ProtectionLevel.CONSERVATIVE:
            return f"🟠 CONSERVATIVE PROTECTION ACTIVE - Drawdown: {drawdown_metrics.current_drawdown:.1%}"
        else:
            return f"✅ NO PROTECTION NEEDED - Portfolio performing normally"
            
    def _metrics_to_dict(self, metrics: DrawdownMetrics) -> Dict[str, Any]:
        """Convert metrics to dictionary"""
        return {
            'current_drawdown': metrics.current_drawdown,
            'max_drawdown': metrics.max_drawdown,
            'drawdown_duration_days': metrics.drawdown_duration_days,
            'underwater_percentage': metrics.underwater_percentage,
            'recovery_factor': metrics.recovery_factor,
            'var_95': metrics.var_95,
            'var_99': metrics.var_99,
            'expected_shortfall': metrics.expected_shortfall,
            'calmar_ratio': metrics.calmar_ratio
        }
        
    def _action_to_dict(self, action: ProtectionAction) -> Dict[str, Any]:
        """Convert action to dictionary"""
        return {
            'action_type': action.action_type,
            'severity': action.severity,
            'target_reduction': action.target_reduction,
            'affected_positions': action.affected_positions,
            'reason': action.reason,
            'timestamp': action.timestamp.isoformat(),
            'estimated_impact': action.estimated_impact
        }
        
    def get_protection_summary(self) -> Dict[str, Any]:
        """Get protection system summary"""
        return {
            'current_protection_level': self.current_protection_level.value,
            'protection_active': self.current_protection_level != ProtectionLevel.NONE,
            'protection_start_time': self.protection_start_time.isoformat() if self.protection_start_time else None,
            'high_water_mark': self.portfolio_high_water_mark,
            'recent_actions': len([a for a in self.protection_actions if a.timestamp > datetime.now() - timedelta(days=7)]),
            'settings': {
                'max_drawdown_threshold': self.settings.max_drawdown_threshold,
                'daily_loss_threshold': self.settings.daily_loss_threshold,
                'var_threshold': self.settings.var_threshold,
                'emergency_threshold': self.settings.emergency_threshold
            }
        }

# Global drawdown protection system instance
_drawdown_protection = None

def get_drawdown_protection() -> DrawdownProtectionSystem:
    """Get global drawdown protection system instance"""
    global _drawdown_protection
    if _drawdown_protection is None:
        _drawdown_protection = DrawdownProtectionSystem()
    return _drawdown_protection

# Convenience functions
def evaluate_protection_status(current_portfolio_value: float,
                             current_positions: Dict[str, float],
                             market_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Evaluate protection status"""
    return get_drawdown_protection().evaluate_protection_status(
        current_portfolio_value, current_positions, market_data
    )