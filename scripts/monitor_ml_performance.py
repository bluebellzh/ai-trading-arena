#!/usr/bin/env python3
"""
ML Performance Monitoring Script
Tracks and reports on ML model performance in real-time
"""

import time
import logging
from datetime import datetime, timedelta
from collections import defaultdict
import pandas as pd
import numpy as np
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.layout import Layout
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.ml_poc.inference.ml_integration import MLTradingIntegration
from data_collection.database import Database

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

console = Console()


class MLPerformanceMonitor:
    """Monitor ML model performance in real-time"""
    
    def __init__(self, db_path="trading_data.db"):
        self.db = Database(db_path)
        self.ml = MLTradingIntegration(db_path)
        self.performance_history = defaultdict(list)
        self.start_time = datetime.now()
        
    def evaluate_price_predictions(self, symbol: str, lookback_hours: int = 24) -> dict:
        """Evaluate recent price predictions against actual outcomes"""
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=lookback_hours)
        
        # Get historical predictions (would need to store these)
        # For now, simulate with current predictions
        predictions_correct = 0
        predictions_total = 0
        direction_accuracy = {'up': 0, 'down': 0, 'sideways': 0}
        
        # Fetch recent price data
        query = """
            SELECT timestamp, close 
            FROM ohlcv_data 
            WHERE symbol = ? AND timeframe = '5m' 
            AND timestamp BETWEEN ? AND ?
            ORDER BY timestamp
        """
        
        df = pd.read_sql_query(
            query, 
            self.db.conn,
            params=(symbol, start_time.isoformat(), end_time.isoformat())
        )
        
        if len(df) < 12:  # Need at least 1 hour of data
            return {
                'accuracy': 0,
                'total_predictions': 0,
                'direction_accuracy': direction_accuracy
            }
        
        # Simulate predictions vs actual (in production, would compare stored predictions)
        for i in range(len(df) - 12):
            current_price = df.iloc[i]['close']
            future_price = df.iloc[i + 12]['close']  # 1 hour later
            
            # Actual direction
            price_change = (future_price - current_price) / current_price
            if price_change > 0.002:
                actual = 'up'
            elif price_change < -0.002:
                actual = 'down'
            else:
                actual = 'sideways'
            
            # Get ML prediction for this point
            ml_signals = self.ml.get_ml_signals(symbol, timeframe='5m')
            if ml_signals.get('price_prediction'):
                predicted = ml_signals['price_prediction']['predicted_direction']
                predictions_total += 1
                
                if predicted == actual:
                    predictions_correct += 1
                    direction_accuracy[actual] += 1
        
        accuracy = predictions_correct / predictions_total if predictions_total > 0 else 0
        
        return {
            'accuracy': accuracy,
            'total_predictions': predictions_total,
            'correct_predictions': predictions_correct,
            'direction_accuracy': direction_accuracy
        }
    
    def evaluate_pattern_detection(self, symbol: str) -> dict:
        """Evaluate pattern detection performance"""
        ml_signals = self.ml.get_ml_signals(symbol, timeframe='5m')
        patterns = ml_signals.get('patterns', {})
        
        detected_patterns = []
        total_confidence = 0
        
        for pattern_name, pattern_data in patterns.items():
            if pattern_data.get('detected'):
                detected_patterns.append({
                    'name': pattern_name,
                    'confidence': pattern_data['confidence'],
                    'direction': pattern_data['direction']
                })
                total_confidence += pattern_data['confidence']
        
        avg_confidence = total_confidence / len(detected_patterns) if detected_patterns else 0
        
        return {
            'patterns_detected': len(detected_patterns),
            'average_confidence': avg_confidence,
            'patterns': detected_patterns
        }
    
    def evaluate_sentiment_accuracy(self, symbol: str) -> dict:
        """Evaluate sentiment analysis accuracy"""
        ml_signals = self.ml.get_ml_signals(symbol, timeframe='5m')
        sentiment = ml_signals.get('sentiment', {})
        
        if not sentiment:
            return {
                'sentiment_score': 0,
                'sample_size': 0,
                'correlation_with_price': 0
            }
        
        # Check correlation between sentiment and price movement
        # In production, would track this over time
        sentiment_score = sentiment.get('overall', 0)
        
        # Get recent price trend
        query = """
            SELECT close FROM ohlcv_data 
            WHERE symbol = ? AND timeframe = '5m' 
            ORDER BY timestamp DESC LIMIT 12
        """
        
        prices = pd.read_sql_query(query, self.db.conn, params=(symbol,))['close'].values
        
        if len(prices) >= 2:
            price_trend = (prices[0] - prices[-1]) / prices[-1]
            # Simple correlation: positive sentiment should correlate with positive price movement
            correlation = 1 - abs(np.sign(sentiment_score) - np.sign(price_trend)) / 2
        else:
            correlation = 0
        
        return {
            'sentiment_score': sentiment_score,
            'sample_size': sentiment.get('sample_size', 0),
            'correlation_with_price': correlation
        }
    
    def evaluate_anomaly_detection(self, symbol: str) -> dict:
        """Evaluate anomaly detection performance"""
        ml_signals = self.ml.get_ml_signals(symbol, timeframe='5m')
        anomalies = ml_signals.get('anomalies', [])
        
        return {
            'anomalies_detected': len(anomalies),
            'anomaly_types': [a['type'] for a in anomalies],
            'average_score': np.mean([a['score'] for a in anomalies]) if anomalies else 0
        }
    
    def get_overall_ml_performance(self, symbol: str) -> dict:
        """Get comprehensive ML performance metrics"""
        price_eval = self.evaluate_price_predictions(symbol)
        pattern_eval = self.evaluate_pattern_detection(symbol)
        sentiment_eval = self.evaluate_sentiment_accuracy(symbol)
        anomaly_eval = self.evaluate_anomaly_detection(symbol)
        
        ml_signals = self.ml.get_ml_signals(symbol, timeframe='5m')
        
        return {
            'symbol': symbol,
            'timestamp': datetime.now(),
            'ml_confidence': ml_signals.get('ml_confidence', 0),
            'recommendation': ml_signals.get('recommendation', {}).get('action', 'HOLD'),
            'price_prediction': {
                'accuracy': price_eval['accuracy'],
                'total_predictions': price_eval['total_predictions']
            },
            'pattern_detection': {
                'patterns_found': pattern_eval['patterns_detected'],
                'avg_confidence': pattern_eval['average_confidence']
            },
            'sentiment_analysis': {
                'score': sentiment_eval['sentiment_score'],
                'correlation': sentiment_eval['correlation_with_price']
            },
            'anomaly_detection': {
                'anomalies': anomaly_eval['anomalies_detected'],
                'avg_score': anomaly_eval['average_score']
            }
        }
    
    def create_performance_table(self, performance_data: dict) -> Table:
        """Create a rich table for performance display"""
        table = Table(title=f"ML Performance Monitor - {performance_data['symbol']}")
        
        table.add_column("Metric", style="cyan", no_wrap=True)
        table.add_column("Value", style="magenta")
        table.add_column("Status", justify="center")
        
        # ML Confidence
        confidence = performance_data['ml_confidence']
        confidence_status = "🟢" if confidence > 0.7 else "🟡" if confidence > 0.5 else "🔴"
        table.add_row(
            "ML Confidence",
            f"{confidence:.1%}",
            confidence_status
        )
        
        # Recommendation
        rec = performance_data['recommendation']
        rec_color = "green" if rec == "BUY" else "red" if rec == "SELL" else "yellow"
        table.add_row(
            "Current Recommendation",
            f"[{rec_color}]{rec}[/{rec_color}]",
            "📊"
        )
        
        # Price Prediction Accuracy
        price_acc = performance_data['price_prediction']['accuracy']
        price_status = "🟢" if price_acc > 0.6 else "🟡" if price_acc > 0.5 else "🔴"
        table.add_row(
            "Price Prediction Accuracy",
            f"{price_acc:.1%} ({performance_data['price_prediction']['total_predictions']} samples)",
            price_status
        )
        
        # Pattern Detection
        patterns = performance_data['pattern_detection']['patterns_found']
        pattern_conf = performance_data['pattern_detection']['avg_confidence']
        table.add_row(
            "Patterns Detected",
            f"{patterns} patterns (avg conf: {pattern_conf:.1%})",
            "🔍"
        )
        
        # Sentiment Analysis
        sentiment = performance_data['sentiment_analysis']['score']
        correlation = performance_data['sentiment_analysis']['correlation']
        sentiment_emoji = "😊" if sentiment > 0.2 else "😟" if sentiment < -0.2 else "😐"
        table.add_row(
            "Sentiment Score",
            f"{sentiment:+.2f} (correlation: {correlation:.1%})",
            sentiment_emoji
        )
        
        # Anomaly Detection
        anomalies = performance_data['anomaly_detection']['anomalies']
        anomaly_status = "⚠️" if anomalies > 0 else "✅"
        table.add_row(
            "Anomalies Detected",
            f"{anomalies} anomalies",
            anomaly_status
        )
        
        return table
    
    def create_layout(self) -> Layout:
        """Create the dashboard layout"""
        layout = Layout()
        
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        
        # Header
        layout["header"].update(
            Panel(
                f"[bold blue]🤖 ML Performance Monitor[/bold blue] | Started: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}",
                style="white on blue"
            )
        )
        
        # Footer
        layout["footer"].update(
            Panel(
                "[dim]Press Ctrl+C to exit[/dim]",
                style="white on grey23"
            )
        )
        
        return layout
    
    def monitor_continuous(self, symbols: list, update_interval: int = 60):
        """Continuously monitor ML performance"""
        layout = self.create_layout()
        
        with Live(layout, refresh_per_second=1) as live:
            while True:
                try:
                    # Create main content
                    main_content = []
                    
                    for symbol in symbols:
                        performance = self.get_overall_ml_performance(symbol)
                        table = self.create_performance_table(performance)
                        main_content.append(table)
                        
                        # Store history
                        self.performance_history[symbol].append({
                            'timestamp': performance['timestamp'],
                            'confidence': performance['ml_confidence'],
                            'price_accuracy': performance['price_prediction']['accuracy']
                        })
                    
                    # Update layout
                    if len(main_content) == 1:
                        layout["main"].update(main_content[0])
                    else:
                        # Split for multiple symbols
                        layout["main"].split_row(*[Layout(table) for table in main_content])
                    
                    # Sleep until next update
                    time.sleep(update_interval)
                    
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    console.print(f"[red]Error: {e}[/red]")
                    time.sleep(5)
    
    def generate_performance_report(self):
        """Generate a performance report"""
        console.print("\n[bold]ML Performance Report[/bold]")
        console.print("=" * 50)
        
        for symbol, history in self.performance_history.items():
            if not history:
                continue
                
            console.print(f"\n[cyan]Symbol: {symbol}[/cyan]")
            
            # Calculate statistics
            confidences = [h['confidence'] for h in history]
            accuracies = [h['price_accuracy'] for h in history if h['price_accuracy'] > 0]
            
            if confidences:
                console.print(f"  Average ML Confidence: {np.mean(confidences):.1%}")
                console.print(f"  Confidence Std Dev: {np.std(confidences):.1%}")
            
            if accuracies:
                console.print(f"  Average Price Prediction Accuracy: {np.mean(accuracies):.1%}")
                console.print(f"  Best Accuracy: {max(accuracies):.1%}")
                console.print(f"  Worst Accuracy: {min(accuracies):.1%}")
            
            console.print(f"  Total Evaluations: {len(history)}")


def main():
    """Main monitoring function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Monitor ML model performance')
    parser.add_argument('--symbols', nargs='+', default=['BTC/USDT'], help='Symbols to monitor')
    parser.add_argument('--interval', type=int, default=60, help='Update interval in seconds')
    parser.add_argument('--once', action='store_true', help='Run once and exit')
    
    args = parser.parse_args()
    
    monitor = MLPerformanceMonitor()
    
    if args.once:
        # Run once and display results
        for symbol in args.symbols:
            performance = monitor.get_overall_ml_performance(symbol)
            table = monitor.create_performance_table(performance)
            console.print(table)
    else:
        # Continuous monitoring
        try:
            monitor.monitor_continuous(args.symbols, args.interval)
        finally:
            # Generate report on exit
            monitor.generate_performance_report()


if __name__ == "__main__":
    main()