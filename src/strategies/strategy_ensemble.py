"""
Multi-Strategy Ensemble System
Combines multiple trading strategies with weighted voting to reduce false signals
"""
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.database.schema import Database
from src.strategies.qe_momentum_strategy import QQEMomentumStrategy
from src.strategies.momentum_strategy import MomentumStrategy
from src.strategies.chan_theory_strategy import ChanTheoryStrategy
from src.data_collection.social_sentiment import SocialSentimentAnalyzer
import config


class StrategyEnsemble:
    """Combines multiple strategies for better signal quality"""
    
    def __init__(self):
        self.db = Database()
        self.logger = logging.getLogger(__name__)
        
        # Initialize strategies with their weights
        self.strategies = {
            'QQE': {
                'instance': QQEMomentumStrategy(),
                'weight': 0.3,  # 30% weight - reduced to accommodate Chan Theory
                'min_score': 0.6,
                'description': 'Quantitative Qualitative Estimation'
            },
            'Momentum': {
                'instance': MomentumStrategy(),
                'weight': 0.25,  # 25% weight
                'min_score': 0.7,
                'description': 'Volume spike and breakout'
            },
            'ChanTheory': {
                'instance': ChanTheoryStrategy(),
                'weight': 0.25,  # 25% weight - new strategy with good backtest results
                'min_score': 0.6,
                'description': 'Chan Theory (缠论) fractal and divergence'
            },
            'Supertrend': {
                'instance': None,  # Will implement
                'weight': 0.15,  # 15% weight
                'min_score': 0.5,
                'description': 'Trend following indicator'
            },
            'MACD': {
                'instance': None,  # Will implement
                'weight': 0.05,  # 5% weight
                'min_score': 0.6,
                'description': 'Momentum oscillator'
            }
        }
        
        # Ensemble parameters
        self.min_strategies_agree = 2  # At least 2 strategies must agree
        self.min_confidence = 0.6      # Minimum ensemble confidence
        self.social_boost = 0.1        # Social sentiment boost factor
        
        # Performance tracking
        self.strategy_performance = {
            name: {'signals': 0, 'wins': 0, 'losses': 0}
            for name in self.strategies.keys()
        }
    
    def _create_supertrend_strategy(self):
        """Create a simple Supertrend strategy"""
        class SupertrendStrategy:
            def __init__(self):
                self.db = Database()
                self.logger = logging.getLogger(__name__)
                
            def calculate_momentum_score(self, symbol: str, exchange: str) -> Optional[Dict]:
                """Calculate Supertrend signal"""
                try:
                    with self.db.get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute("""
                            SELECT high, low, close
                            FROM market_data
                            WHERE symbol = ? AND exchange = ?
                            ORDER BY timestamp DESC
                            LIMIT 50
                        """, (symbol, exchange))
                        
                        data = cursor.fetchall()
                        if len(data) < 20:
                            return None
                        
                        # Simple Supertrend calculation
                        highs = np.array([row[0] for row in reversed(data)])
                        lows = np.array([row[1] for row in reversed(data)])
                        closes = np.array([row[2] for row in reversed(data)])
                        
                        # ATR calculation
                        high_low = highs - lows
                        atr = np.mean(high_low[-10:])
                        
                        # Basic bands
                        hl_avg = (highs[-1] + lows[-1]) / 2
                        multiplier = 2.0
                        upper_band = hl_avg + (multiplier * atr)
                        lower_band = hl_avg - (multiplier * atr)
                        
                        # Trend detection
                        current_price = closes[-1]
                        if current_price > upper_band and closes[-2] <= upper_band:
                            # Bullish signal
                            return {
                                'symbol': symbol,
                                'exchange': exchange,
                                'score': 0.7,
                                'price': current_price,
                                'signal_type': 'supertrend_bullish',
                                'upper_band': upper_band,
                                'lower_band': lower_band
                            }
                    
                    return None
                    
                except Exception as e:
                    self.logger.error(f"Supertrend error for {symbol}: {e}")
                    return None
        
        return SupertrendStrategy()
    
    def _create_macd_strategy(self):
        """Create a simple MACD strategy"""
        class MACDStrategy:
            def __init__(self):
                self.db = Database()
                self.logger = logging.getLogger(__name__)
                
            def calculate_momentum_score(self, symbol: str, exchange: str) -> Optional[Dict]:
                """Calculate MACD signal"""
                try:
                    with self.db.get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute("""
                            SELECT close
                            FROM market_data
                            WHERE symbol = ? AND exchange = ?
                            ORDER BY timestamp DESC
                            LIMIT 50
                        """, (symbol, exchange))
                        
                        data = cursor.fetchall()
                        if len(data) < 26:
                            return None
                        
                        closes = np.array([row[0] for row in reversed(data)])
                        
                        # Simple MACD calculation
                        exp1 = np.convolve(closes, np.ones(12)/12, mode='valid')[-1]
                        exp2 = np.convolve(closes, np.ones(26)/26, mode='valid')[-1]
                        macd = exp1 - exp2
                        
                        # Signal line (9-period average)
                        if len(data) >= 35:
                            macd_values = []
                            for i in range(9):
                                exp1_i = np.convolve(closes[:-i-1], np.ones(12)/12, mode='valid')[-1]
                                exp2_i = np.convolve(closes[:-i-1], np.ones(26)/26, mode='valid')[-1]
                                macd_values.append(exp1_i - exp2_i)
                            signal = np.mean(macd_values)
                            
                            # Bullish crossover
                            if macd > signal and macd > 0:
                                return {
                                    'symbol': symbol,
                                    'exchange': exchange,
                                    'score': 0.65,
                                    'price': closes[-1],
                                    'signal_type': 'macd_bullish',
                                    'macd': macd,
                                    'signal': signal
                                }
                    
                    return None
                    
                except Exception as e:
                    self.logger.error(f"MACD error for {symbol}: {e}")
                    return None
        
        return MACDStrategy()
    
    def initialize_strategies(self):
        """Initialize all strategy instances"""
        if self.strategies['Supertrend']['instance'] is None:
            self.strategies['Supertrend']['instance'] = self._create_supertrend_strategy()
        
        if self.strategies['MACD']['instance'] is None:
            self.strategies['MACD']['instance'] = self._create_macd_strategy()
    
    def get_strategy_signals(self, symbol: str, exchange: str) -> Dict[str, Optional[Dict]]:
        """Get signals from all strategies in parallel"""
        self.initialize_strategies()
        
        signals = {}
        
        # Use ThreadPoolExecutor for parallel execution
        with ThreadPoolExecutor(max_workers=len(self.strategies)) as executor:
            # Submit all strategy calculations
            future_to_strategy = {}
            for name, strategy_info in self.strategies.items():
                if strategy_info['instance']:
                    future = executor.submit(
                        strategy_info['instance'].calculate_momentum_score,
                        symbol,
                        exchange
                    )
                    future_to_strategy[future] = name
            
            # Collect results
            for future in as_completed(future_to_strategy):
                strategy_name = future_to_strategy[future]
                try:
                    result = future.result()
                    signals[strategy_name] = result
                except Exception as e:
                    self.logger.error(f"Error in {strategy_name}: {e}")
                    signals[strategy_name] = None
        
        return signals
    
    def calculate_ensemble_signal(self, symbol: str, exchange: str) -> Optional[Dict]:
        """Calculate ensemble signal from multiple strategies"""
        # Get signals from all strategies
        strategy_signals = self.get_strategy_signals(symbol, exchange)
        
        # Count votes and calculate weighted score
        votes = 0
        weighted_score = 0
        active_strategies = []
        signal_details = {}
        
        for name, signal in strategy_signals.items():
            if signal and signal.get('score', 0) >= self.strategies[name]['min_score']:
                votes += 1
                weighted_score += signal['score'] * self.strategies[name]['weight']
                active_strategies.append(name)
                signal_details[name] = {
                    'score': signal['score'],
                    'signal_type': signal.get('signal_type', 'unknown')
                }
        
        # Check if enough strategies agree
        if votes < self.min_strategies_agree:
            return None
        
        # Normalize weighted score
        total_weight = sum(
            self.strategies[name]['weight'] 
            for name in active_strategies
        )
        if total_weight > 0:
            ensemble_score = weighted_score / total_weight
        else:
            return None
        
        # Apply social sentiment boost if available
        social_sentiment = SocialSentimentAnalyzer().get_combined_sentiment(symbol)
        social_score = social_sentiment.get('social_score', 0.5)
        
        if social_score > 0.6:  # Bullish sentiment
            ensemble_score *= (1 + self.social_boost)
        elif social_score < 0.4:  # Bearish sentiment
            ensemble_score *= (1 - self.social_boost)
        
        # Check minimum confidence
        if ensemble_score < self.min_confidence:
            return None
        
        # Get current price (use QQE's price as primary)
        current_price = None
        for name, signal in strategy_signals.items():
            if signal and 'price' in signal:
                current_price = signal['price']
                break
        
        if not current_price:
            return None
        
        # Create ensemble signal
        return {
            'symbol': symbol,
            'exchange': exchange,
            'score': ensemble_score,
            'confidence': ensemble_score,
            'price': current_price,
            'strategies_agreed': votes,
            'active_strategies': active_strategies,
            'signal_details': signal_details,
            'social_sentiment': social_score,
            'timestamp': datetime.now()
        }
    
    def update_strategy_performance(self, strategy_name: str, is_win: bool):
        """Update performance tracking for a strategy"""
        if strategy_name in self.strategy_performance:
            self.strategy_performance[strategy_name]['signals'] += 1
            if is_win:
                self.strategy_performance[strategy_name]['wins'] += 1
            else:
                self.strategy_performance[strategy_name]['losses'] += 1
    
    def get_performance_report(self) -> Dict:
        """Get performance report for all strategies"""
        report = {}
        for name, perf in self.strategy_performance.items():
            total = perf['signals']
            if total > 0:
                win_rate = (perf['wins'] / total) * 100
            else:
                win_rate = 0
            
            report[name] = {
                'total_signals': total,
                'wins': perf['wins'],
                'losses': perf['losses'],
                'win_rate': win_rate,
                'weight': self.strategies[name]['weight']
            }
        
        return report
    
    def adjust_strategy_weights(self):
        """Dynamically adjust strategy weights based on performance"""
        # Only adjust after sufficient data
        min_signals = 20
        
        performances = []
        for name, perf in self.strategy_performance.items():
            if perf['signals'] >= min_signals:
                win_rate = perf['wins'] / perf['signals']
                performances.append((name, win_rate))
        
        if len(performances) < 2:
            return  # Not enough data
        
        # Sort by performance
        performances.sort(key=lambda x: x[1], reverse=True)
        
        # Adjust weights (keep sum = 1.0)
        total_weight = 0
        new_weights = {}
        
        for i, (name, win_rate) in enumerate(performances):
            # Give more weight to better performers
            base_weight = 1 / (i + 1)
            new_weights[name] = base_weight
            total_weight += base_weight
        
        # Normalize weights
        for name in new_weights:
            self.strategies[name]['weight'] = new_weights[name] / total_weight
        
        self.logger.info("Adjusted strategy weights based on performance")
        for name, strategy in self.strategies.items():
            self.logger.info(f"{name}: {strategy['weight']:.2%}")
    
    def save_ensemble_signal(self, signal: Dict) -> int:
        """Save ensemble signal to database"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Convert signal details to JSON
            import json
            metadata = json.dumps({
                'ensemble': True,
                'strategies_agreed': signal['strategies_agreed'],
                'active_strategies': signal['active_strategies'],
                'signal_details': signal['signal_details'],
                'social_sentiment': signal['social_sentiment']
            })
            
            cursor.execute("""
                INSERT INTO signals 
                (created_at, symbol, exchange, signal_type, momentum_score, 
                 entry_price, stop_loss, take_profit, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                int(signal['timestamp'].timestamp()),
                signal['symbol'],
                signal['exchange'],
                'ensemble',
                signal['score'],
                signal['price'],
                self._calculate_stop_loss(signal),
                self._calculate_take_profit(signal),
                metadata
            ))
            
            conn.commit()
            return cursor.lastrowid
    
    def _calculate_stop_loss(self, signal: Dict) -> float:
        """Calculate adaptive stop loss based on signal details"""
        base_stop_loss = 0.012  # 1.2% base
        
        # Check if Chan Theory provided custom stop loss
        if 'ChanTheory' in signal.get('active_strategies', []):
            details = signal.get('signal_details', {})
            chan_details = details.get('ChanTheory', {})
            
            # Use Chan Theory's calculated stop loss if available
            for name, sig in self.get_strategy_signals(signal['symbol'], signal['exchange']).items():
                if name == 'ChanTheory' and sig and 'stop_loss' in sig:
                    return sig['stop_loss']
        
        # Adjust based on number of agreeing strategies
        strategies_agreed = signal.get('strategies_agreed', 2)
        if strategies_agreed >= 4:
            base_stop_loss = 0.015  # 1.5% for strong consensus
        elif strategies_agreed == 3:
            base_stop_loss = 0.013  # 1.3% for moderate consensus
        
        # Tighter stop loss for high confidence signals
        if signal.get('score', 0) > 0.8:
            base_stop_loss *= 1.1
        
        return signal['price'] * (1 - base_stop_loss)
    
    def _calculate_take_profit(self, signal: Dict) -> float:
        """Calculate adaptive take profit based on signal details"""
        base_take_profit = 0.025  # 2.5% base
        
        # Check if Chan Theory provided custom take profit
        if 'ChanTheory' in signal.get('active_strategies', []):
            details = signal.get('signal_details', {})
            chan_details = details.get('ChanTheory', {})
            
            # Use Chan Theory's calculated take profit if available
            for name, sig in self.get_strategy_signals(signal['symbol'], signal['exchange']).items():
                if name == 'ChanTheory' and sig and 'take_profit' in sig:
                    return sig['take_profit']
        
        # Adjust based on signal strength
        score = signal.get('score', 0.6)
        if score > 0.85:
            base_take_profit = 0.035  # 3.5% for very strong signals
        elif score > 0.75:
            base_take_profit = 0.03   # 3.0% for strong signals
        
        # Adjust based on social sentiment
        social_score = signal.get('social_sentiment', 0.5)
        if social_score > 0.7:
            base_take_profit *= 1.2  # Increase target with bullish sentiment
        
        return signal['price'] * (1 + base_take_profit)