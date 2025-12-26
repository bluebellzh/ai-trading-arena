import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import sqlite3
from pathlib import Path

from ..monitoring.enhanced_logger import get_enhanced_logger, log_performance, log_error
from ..monitoring.config_manager import get_config_value

@dataclass
class PositionSizeRecommendation:
    """Position size recommendation with risk metrics"""
    symbol: str
    recommended_size_percent: float
    recommended_size_usd: float
    max_size_percent: float
    kelly_fraction: float
    win_rate: float
    avg_win: float
    avg_loss: float
    confidence_score: float
    risk_level: str  # low, medium, high
    reasoning: str

@dataclass
class RiskMetrics:
    """Risk metrics for position sizing"""
    portfolio_value: float
    max_position_risk: float
    current_exposure: float
    available_capital: float
    risk_per_trade: float
    max_correlation_threshold: float

class DynamicPositionSizer:
    """Dynamic position sizing using Kelly Criterion and risk management"""
    
    def __init__(self, db_path: str = "data/trading_bot.db"):
        self.db_path = db_path
        self.logger = get_enhanced_logger()
        
        # Configuration
        self.config = {
            'max_kelly_fraction': 0.25,  # Cap Kelly at 25%
            'min_position_size': 0.01,   # Minimum 1%
            'max_position_size': 0.20,   # Maximum 20%
            'default_position_size': 0.10,  # Default 10%
            'kelly_lookback_trades': 50,  # Trades to analyze for Kelly
            'volatility_adjustment': True,
            'correlation_adjustment': True,
            'confidence_threshold': 0.6,  # Minimum confidence for full Kelly
            'risk_free_rate': 0.02  # Annual risk-free rate
        }
        
        # Risk metrics cache
        self._risk_metrics_cache = {}
        self._cache_timestamp = None
        self._cache_duration = timedelta(minutes=5)
        
    def calculate_position_size(self, 
                              symbol: str, 
                              signal_confidence: float,
                              portfolio_value: float,
                              current_positions: Optional[Dict[str, float]] = None) -> PositionSizeRecommendation:
        """Calculate optimal position size for a trade"""
        try:
            # Get historical performance for Kelly calculation
            kelly_fraction = self._calculate_kelly_fraction(symbol)
            
            # Get risk metrics
            risk_metrics = self._get_risk_metrics(portfolio_value, current_positions or {})
            
            # Calculate base position size using Kelly
            base_size = self._apply_kelly_criterion(kelly_fraction, signal_confidence)
            
            # Apply risk adjustments
            adjusted_size = self._apply_risk_adjustments(
                symbol, base_size, risk_metrics, current_positions or {}
            )
            
            # Apply portfolio constraints
            final_size = self._apply_portfolio_constraints(adjusted_size, risk_metrics)
            
            # Calculate dollar amount
            size_usd = final_size * portfolio_value
            
            # Determine risk level
            risk_level = self._determine_risk_level(final_size, kelly_fraction, signal_confidence)
            
            # Generate reasoning
            reasoning = self._generate_reasoning(
                kelly_fraction, signal_confidence, base_size, adjusted_size, final_size
            )
            
            recommendation = PositionSizeRecommendation(
                symbol=symbol,
                recommended_size_percent=final_size,
                recommended_size_usd=size_usd,
                max_size_percent=self.config['max_position_size'],
                kelly_fraction=kelly_fraction,
                win_rate=self._get_win_rate(symbol),
                avg_win=self._get_avg_win(symbol),
                avg_loss=self._get_avg_loss(symbol),
                confidence_score=signal_confidence,
                risk_level=risk_level,
                reasoning=reasoning
            )
            
            # Log the recommendation
            log_performance(
                'position_size_calculated',
                final_size * 100,
                unit='%',
                symbol=symbol,
                kelly_fraction=kelly_fraction,
                confidence=signal_confidence,
                risk_level=risk_level
            )
            
            return recommendation
            
        except Exception as e:
            log_error('POSITION_SIZE_ERROR', f"Failed to calculate position size for {symbol}: {e}", e)
            
            # Return conservative fallback
            return PositionSizeRecommendation(
                symbol=symbol,
                recommended_size_percent=self.config['default_position_size'],
                recommended_size_usd=self.config['default_position_size'] * portfolio_value,
                max_size_percent=self.config['max_position_size'],
                kelly_fraction=0.0,
                win_rate=0.5,
                avg_win=0.02,
                avg_loss=-0.01,
                confidence_score=signal_confidence,
                risk_level="medium",
                reasoning="Fallback sizing due to calculation error"
            )
            
    def _calculate_kelly_fraction(self, symbol: str) -> float:
        """Calculate Kelly Criterion fraction for symbol"""
        try:
            # Get recent trade history
            trades = self._get_recent_trades(symbol, self.config['kelly_lookback_trades'])
            
            if len(trades) < 10:  # Need minimum trades for Kelly
                return 0.1  # Conservative default
                
            # Calculate win rate and average returns
            wins = [t for t in trades if t['pnl'] > 0]
            losses = [t for t in trades if t['pnl'] < 0]
            
            if not wins or not losses:
                return 0.1  # Conservative if no wins or losses
                
            win_rate = len(wins) / len(trades)
            avg_win = np.mean([t['pnl_percent'] for t in wins])
            avg_loss = abs(np.mean([t['pnl_percent'] for t in losses]))
            
            # Kelly formula: f* = (bp - q) / b
            # where b = avg_win/avg_loss, p = win_rate, q = 1 - win_rate
            if avg_loss == 0:
                return 0.1
                
            b = avg_win / avg_loss
            p = win_rate
            q = 1 - win_rate
            
            kelly_fraction = (b * p - q) / b
            
            # Apply safety caps
            kelly_fraction = max(0, min(kelly_fraction, self.config['max_kelly_fraction']))
            
            return kelly_fraction
            
        except Exception as e:
            log_error('KELLY_CALCULATION_ERROR', f"Kelly calculation failed for {symbol}: {e}", e)
            return 0.1
            
    def _get_recent_trades(self, symbol: str, limit: int) -> List[Dict[str, Any]]:
        """Get recent trades for Kelly calculation"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT 
                    symbol,
                    entry_price,
                    exit_price,
                    quantity,
                    pnl,
                    created_at,
                    closed_at
                FROM paper_trades 
                WHERE symbol = ? AND status = 'closed' AND exit_price IS NOT NULL
                ORDER BY closed_at DESC 
                LIMIT ?
            """, (symbol, limit))
            
            trades = []
            for row in cursor.fetchall():
                entry_price = row[1]
                exit_price = row[2]
                if entry_price and exit_price:
                    pnl_percent = (exit_price - entry_price) / entry_price
                    trades.append({
                        'symbol': row[0],
                        'entry_price': entry_price,
                        'exit_price': exit_price,
                        'quantity': row[3],
                        'pnl': row[4],
                        'pnl_percent': pnl_percent,
                        'created_at': row[5],
                        'closed_at': row[6]
                    })
                    
            conn.close()
            return trades
            
        except Exception as e:
            log_error('TRADES_FETCH_ERROR', f"Failed to fetch trades for {symbol}: {e}", e)
            return []
            
    def _get_win_rate(self, symbol: str) -> float:
        """Get win rate for symbol"""
        trades = self._get_recent_trades(symbol, 100)  # More trades for accurate win rate
        if not trades:
            return 0.5
        wins = len([t for t in trades if t['pnl'] > 0])
        return wins / len(trades)
        
    def _get_avg_win(self, symbol: str) -> float:
        """Get average win percentage"""
        trades = self._get_recent_trades(symbol, 100)
        wins = [t['pnl_percent'] for t in trades if t['pnl'] > 0]
        return np.mean(wins) if wins else 0.02
        
    def _get_avg_loss(self, symbol: str) -> float:
        """Get average loss percentage"""
        trades = self._get_recent_trades(symbol, 100)
        losses = [t['pnl_percent'] for t in trades if t['pnl'] < 0]
        return np.mean(losses) if losses else -0.01
        
    def _apply_kelly_criterion(self, kelly_fraction: float, signal_confidence: float) -> float:
        """Apply Kelly criterion with confidence adjustment"""
        # Adjust Kelly based on signal confidence
        confidence_multiplier = signal_confidence / self.config['confidence_threshold']
        confidence_multiplier = min(confidence_multiplier, 1.0)
        
        adjusted_kelly = kelly_fraction * confidence_multiplier
        
        # Apply minimum and maximum bounds
        return max(
            self.config['min_position_size'],
            min(adjusted_kelly, self.config['max_position_size'])
        )
        
    def _get_risk_metrics(self, portfolio_value: float, current_positions: Dict[str, float]) -> RiskMetrics:
        """Get current risk metrics"""
        # Check cache
        if (self._cache_timestamp and 
            datetime.now() - self._cache_timestamp < self._cache_duration):
            return self._risk_metrics_cache.get('risk_metrics')
            
        # Calculate current exposure
        current_exposure = sum(abs(pos) for pos in current_positions.values())
        
        # Get configuration values
        max_position_risk = get_config_value('trading.max_position_risk', 0.02)
        risk_per_trade = get_config_value('trading.risk_per_trade', 0.01)
        max_correlation = get_config_value('risk_management.max_correlation', 0.7)
        
        risk_metrics = RiskMetrics(
            portfolio_value=portfolio_value,
            max_position_risk=max_position_risk,
            current_exposure=current_exposure,
            available_capital=portfolio_value * (1 - current_exposure),
            risk_per_trade=risk_per_trade,
            max_correlation_threshold=max_correlation
        )
        
        # Cache the result
        self._risk_metrics_cache['risk_metrics'] = risk_metrics
        self._cache_timestamp = datetime.now()
        
        return risk_metrics
        
    def _apply_risk_adjustments(self, 
                              symbol: str, 
                              base_size: float, 
                              risk_metrics: RiskMetrics,
                              current_positions: Dict[str, float]) -> float:
        """Apply risk adjustments to position size"""
        adjusted_size = base_size
        
        # Volatility adjustment
        if self.config['volatility_adjustment']:
            volatility = self._get_symbol_volatility(symbol)
            if volatility > 0.05:  # High volatility (>5% daily)
                volatility_factor = 0.05 / volatility
                adjusted_size *= min(volatility_factor, 1.0)
                
        # Correlation adjustment
        if self.config['correlation_adjustment']:
            correlation_factor = self._calculate_correlation_adjustment(symbol, current_positions)
            adjusted_size *= correlation_factor
            
        # Portfolio heat adjustment
        portfolio_heat = sum(abs(pos) for pos in current_positions.values())
        if portfolio_heat > 0.8:  # High portfolio exposure
            heat_factor = 0.8 / portfolio_heat
            adjusted_size *= heat_factor
            
        return adjusted_size
        
    def _get_symbol_volatility(self, symbol: str, days: int = 30) -> float:
        """Calculate symbol volatility over specified days"""
        try:
            # This would typically fetch price data
            # For now, return a reasonable default based on crypto pairs
            volatility_map = {
                'BTC': 0.03,
                'ETH': 0.04,
                'ADA': 0.06,
                'DOT': 0.07,
                'MATIC': 0.08
            }
            
            # Extract base symbol
            base_symbol = symbol.split('/')[0] if '/' in symbol else symbol.replace('USDT', '')
            return volatility_map.get(base_symbol, 0.05)  # Default 5%
            
        except Exception:
            return 0.05  # Conservative default
            
    def _calculate_correlation_adjustment(self, 
                                        symbol: str, 
                                        current_positions: Dict[str, float]) -> float:
        """Calculate position size adjustment based on correlation"""
        if not current_positions:
            return 1.0
            
        # Simplified correlation model
        # In production, this would use actual price correlation data
        correlation_map = {
            ('BTC', 'ETH'): 0.8,
            ('ETH', 'ADA'): 0.6,
            ('ETH', 'DOT'): 0.7,
            ('ADA', 'DOT'): 0.5,
            ('MATIC', 'ETH'): 0.7
        }
        
        base_symbol = symbol.split('/')[0] if '/' in symbol else symbol.replace('USDT', '')
        max_correlation = 0.0
        
        for existing_symbol in current_positions.keys():
            existing_base = existing_symbol.split('/')[0] if '/' in existing_symbol else existing_symbol.replace('USDT', '')
            
            # Check correlation
            correlation = correlation_map.get((base_symbol, existing_base), 0.0)
            correlation = max(correlation, correlation_map.get((existing_base, base_symbol), 0.0))
            
            if correlation > max_correlation:
                max_correlation = correlation
                
        # Reduce position size if high correlation exists
        if max_correlation > 0.7:
            return 0.5  # Reduce by 50%
        elif max_correlation > 0.5:
            return 0.75  # Reduce by 25%
        else:
            return 1.0  # No adjustment
            
    def _apply_portfolio_constraints(self, adjusted_size: float, risk_metrics: RiskMetrics) -> float:
        """Apply final portfolio constraints"""
        # Check if we have enough available capital
        if adjusted_size > risk_metrics.available_capital / risk_metrics.portfolio_value:
            adjusted_size = risk_metrics.available_capital / risk_metrics.portfolio_value
            
        # Apply hard limits
        final_size = max(
            self.config['min_position_size'],
            min(adjusted_size, self.config['max_position_size'])
        )
        
        return final_size
        
    def _determine_risk_level(self, 
                            position_size: float, 
                            kelly_fraction: float, 
                            signal_confidence: float) -> str:
        """Determine risk level of the position"""
        if position_size > 0.15 or kelly_fraction > 0.2:
            return "high"
        elif position_size < 0.05 or signal_confidence < 0.5:
            return "low"
        else:
            return "medium"
            
    def _generate_reasoning(self, 
                          kelly_fraction: float,
                          signal_confidence: float,
                          base_size: float,
                          adjusted_size: float,
                          final_size: float) -> str:
        """Generate human-readable reasoning for position size"""
        reasons = []
        
        if kelly_fraction > 0.15:
            reasons.append("Strong historical performance suggests larger position")
        elif kelly_fraction < 0.05:
            reasons.append("Weak historical performance suggests smaller position")
            
        if signal_confidence > 0.8:
            reasons.append("High signal confidence")
        elif signal_confidence < 0.5:
            reasons.append("Low signal confidence reduces size")
            
        if adjusted_size < base_size:
            reduction = (1 - adjusted_size / base_size) * 100
            reasons.append(f"Size reduced by {reduction:.1f}% due to risk factors")
            
        if final_size != adjusted_size:
            reasons.append("Portfolio constraints applied")
            
        return "; ".join(reasons) if reasons else "Standard position sizing applied"
        
    def get_portfolio_risk_summary(self, 
                                 portfolio_value: float,
                                 current_positions: Dict[str, float]) -> Dict[str, Any]:
        """Get comprehensive portfolio risk summary"""
        risk_metrics = self._get_risk_metrics(portfolio_value, current_positions)
        
        # Calculate position-level risks
        position_risks = {}
        total_risk = 0
        
        for symbol, size in current_positions.items():
            position_value = size * portfolio_value
            stop_loss_risk = position_value * 0.02  # Assume 2% stop loss
            position_risks[symbol] = {
                'position_size_percent': size * 100,
                'position_value': position_value,
                'risk_amount': stop_loss_risk,
                'risk_percent': (stop_loss_risk / portfolio_value) * 100
            }
            total_risk += stop_loss_risk
            
        return {
            'portfolio_value': portfolio_value,
            'total_exposure_percent': risk_metrics.current_exposure * 100,
            'available_capital_percent': (risk_metrics.available_capital / portfolio_value) * 100,
            'total_risk_amount': total_risk,
            'total_risk_percent': (total_risk / portfolio_value) * 100,
            'position_count': len(current_positions),
            'max_positions': get_config_value('trading.max_positions', 5),
            'position_risks': position_risks,
            'risk_level': 'high' if total_risk / portfolio_value > 0.1 else 'medium' if total_risk / portfolio_value > 0.05 else 'low'
        }

# Global position sizer instance
_position_sizer = None

def get_position_sizer() -> DynamicPositionSizer:
    """Get global position sizer instance"""
    global _position_sizer
    if _position_sizer is None:
        _position_sizer = DynamicPositionSizer()
    return _position_sizer

# Convenience functions
def calculate_position_size(symbol: str, 
                          signal_confidence: float,
                          portfolio_value: float,
                          current_positions: Optional[Dict[str, float]] = None) -> PositionSizeRecommendation:
    """Calculate optimal position size"""
    return get_position_sizer().calculate_position_size(
        symbol, signal_confidence, portfolio_value, current_positions
    )