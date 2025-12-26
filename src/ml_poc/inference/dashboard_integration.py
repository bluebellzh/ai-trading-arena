"""
Dashboard Integration for ML Predictions
Adds ML signals to the existing web dashboard
"""

import asyncio
import json
from typing import Dict, Optional
from datetime import datetime
import logging

from ml_integration import MLTradingIntegration

logger = logging.getLogger(__name__)


class MLDashboardExtension:
    """Extension to add ML predictions to existing dashboard"""
    
    def __init__(self, ml_integration: MLTradingIntegration):
        self.ml = ml_integration
        self.update_interval = 60  # Update ML predictions every 60 seconds
        self.latest_predictions = {}
    
    async def get_ml_dashboard_data(self, symbol: str) -> Dict:
        """Get ML data formatted for dashboard display"""
        try:
            # Get ML signals
            signals = await self.ml.get_ml_signals_async(symbol)
            
            # Format for dashboard
            dashboard_data = {
                'timestamp': signals['timestamp'].isoformat(),
                'symbol': symbol,
                'ml_enabled': True,
                'prediction': self._format_prediction(signals.get('price_prediction')),
                'patterns': self._format_patterns_dashboard(signals.get('patterns', {})),
                'sentiment': self._format_sentiment_dashboard(signals.get('sentiment')),
                'anomalies': self._format_anomalies_dashboard(signals.get('anomalies', [])),
                'recommendation': self._format_recommendation(signals.get('recommendation')),
                'confidence': signals.get('ml_confidence', 0)
            }
            
            # Cache the results
            self.latest_predictions[symbol] = dashboard_data
            
            return dashboard_data
            
        except Exception as e:
            logger.error(f"Error getting ML dashboard data: {e}")
            return self._empty_dashboard_data(symbol)
    
    def _format_prediction(self, prediction: Optional[Dict]) -> Dict:
        """Format price prediction for dashboard"""
        if not prediction:
            return {
                'available': False,
                'message': 'Model not trained'
            }
        
        return {
            'available': True,
            'direction': prediction['predicted_direction'].upper(),
            'probabilities': {
                'up': f"{prediction['up_probability']:.1%}",
                'down': f"{prediction['down_probability']:.1%}",
                'sideways': f"{prediction['sideways_probability']:.1%}"
            },
            'chart_data': {
                'labels': ['Up', 'Down', 'Sideways'],
                'values': [
                    prediction['up_probability'],
                    prediction['down_probability'],
                    prediction['sideways_probability']
                ]
            }
        }
    
    def _format_patterns_dashboard(self, patterns: Dict) -> Dict:
        """Format patterns for dashboard display"""
        detected_patterns = []
        
        for pattern_name, pattern_data in patterns.items():
            if pattern_data.get('detected'):
                detected_patterns.append({
                    'name': pattern_name.replace('_', ' ').title(),
                    'confidence': f"{pattern_data['confidence']:.0%}",
                    'direction': pattern_data['direction'].upper(),
                    'direction_color': 'success' if pattern_data['direction'] == 'bullish' else 'danger'
                })
        
        return {
            'detected_count': len(detected_patterns),
            'patterns': detected_patterns[:5],  # Show top 5 patterns
            'summary': f"{len(detected_patterns)} patterns detected" if detected_patterns else "No patterns detected"
        }
    
    def _format_sentiment_dashboard(self, sentiment: Optional[Dict]) -> Dict:
        """Format sentiment for dashboard display"""
        if not sentiment:
            return {
                'available': False,
                'message': 'No social data'
            }
        
        overall = sentiment.get('overall', 0)
        
        return {
            'available': True,
            'score': overall,
            'score_formatted': f"{overall:+.2f}",
            'sentiment_text': 'POSITIVE' if overall > 0.2 else 'NEGATIVE' if overall < -0.2 else 'NEUTRAL',
            'sentiment_color': 'success' if overall > 0.2 else 'danger' if overall < -0.2 else 'warning',
            'positive_ratio': f"{sentiment.get('positive_ratio', 0):.0%}",
            'negative_ratio': f"{sentiment.get('negative_ratio', 0):.0%}",
            'sample_size': sentiment.get('sample_size', 0)
        }
    
    def _format_anomalies_dashboard(self, anomalies: list) -> Dict:
        """Format anomalies for dashboard display"""
        if not anomalies:
            return {
                'detected': False,
                'count': 0,
                'message': 'No recent anomalies'
            }
        
        # Format recent anomalies
        formatted_anomalies = []
        for anomaly in anomalies[:3]:  # Show last 3
            formatted_anomalies.append({
                'time': anomaly.get('timestamp', 'Unknown'),
                'type': anomaly.get('type', 'Unknown').replace('_', ' ').title(),
                'score': f"{anomaly.get('score', 0):.2f}",
                'alert_level': 'danger' if anomaly.get('score', 0) > 0.8 else 'warning'
            })
        
        return {
            'detected': True,
            'count': len(anomalies),
            'recent': formatted_anomalies,
            'message': f"{len(anomalies)} anomalies in last 24h"
        }
    
    def _format_recommendation(self, recommendation: Optional[Dict]) -> Dict:
        """Format trading recommendation for dashboard"""
        if not recommendation:
            return {
                'action': 'HOLD',
                'strength': 0,
                'color': 'secondary',
                'icon': 'pause',
                'reasons': []
            }
        
        action = recommendation.get('action', 'HOLD')
        strength = recommendation.get('strength', 0)
        
        # Determine color and icon based on action
        if action == 'BUY':
            color = 'success'
            icon = 'arrow-up'
        elif action == 'SELL':
            color = 'danger'
            icon = 'arrow-down'
        else:
            color = 'secondary'
            icon = 'pause'
        
        return {
            'action': action,
            'strength': f"{strength:.0%}",
            'strength_value': strength,
            'color': color,
            'icon': icon,
            'reasons': recommendation.get('reasons', [])[:3],  # Top 3 reasons
            'confidence': f"{recommendation.get('ml_confidence', 0):.0%}"
        }
    
    def _empty_dashboard_data(self, symbol: str) -> Dict:
        """Return empty dashboard data structure"""
        return {
            'timestamp': datetime.now().isoformat(),
            'symbol': symbol,
            'ml_enabled': False,
            'prediction': {'available': False, 'message': 'ML not available'},
            'patterns': {'detected_count': 0, 'patterns': [], 'summary': 'ML not available'},
            'sentiment': {'available': False, 'message': 'ML not available'},
            'anomalies': {'detected': False, 'count': 0, 'message': 'ML not available'},
            'recommendation': self._format_recommendation(None),
            'confidence': 0
        }
    
    def get_ml_widget_html(self) -> str:
        """Generate HTML widget for ML predictions"""
        return """
        <div class="col-md-12">
            <div class="card">
                <div class="card-header">
                    <h4 class="card-title">
                        <i class="fas fa-brain"></i> ML Predictions
                        <span class="float-right badge badge-info" id="ml-confidence">
                            Confidence: <span id="ml-confidence-value">0%</span>
                        </span>
                    </h4>
                </div>
                <div class="card-body">
                    <div class="row">
                        <!-- Price Prediction -->
                        <div class="col-md-3">
                            <div class="ml-widget">
                                <h5>Price Direction (1H)</h5>
                                <div id="price-prediction-chart" style="height: 150px;"></div>
                                <div class="text-center mt-2">
                                    <h3 id="predicted-direction" class="mb-0">-</h3>
                                </div>
                            </div>
                        </div>
                        
                        <!-- Pattern Detection -->
                        <div class="col-md-3">
                            <div class="ml-widget">
                                <h5>Patterns Detected</h5>
                                <div id="patterns-list" class="pattern-list">
                                    <p class="text-muted">No patterns</p>
                                </div>
                            </div>
                        </div>
                        
                        <!-- Sentiment Analysis -->
                        <div class="col-md-3">
                            <div class="ml-widget">
                                <h5>Market Sentiment</h5>
                                <div class="sentiment-gauge">
                                    <h3 id="sentiment-score" class="mb-0">-</h3>
                                    <p id="sentiment-text" class="mb-0">-</p>
                                    <small id="sentiment-sample">0 samples</small>
                                </div>
                            </div>
                        </div>
                        
                        <!-- Recommendation -->
                        <div class="col-md-3">
                            <div class="ml-widget">
                                <h5>ML Recommendation</h5>
                                <div class="recommendation-box text-center">
                                    <h2 id="ml-action" class="mb-0">
                                        <i id="ml-action-icon" class="fas fa-pause"></i>
                                        <span id="ml-action-text">HOLD</span>
                                    </h2>
                                    <p class="mb-0">Strength: <span id="ml-strength">0%</span></p>
                                    <small id="ml-reasons"></small>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Anomaly Alerts -->
                    <div class="row mt-3">
                        <div class="col-md-12">
                            <div id="anomaly-alerts"></div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <style>
        .ml-widget {
            padding: 15px;
            background: #f8f9fa;
            border-radius: 8px;
            height: 100%;
        }
        
        .pattern-list {
            max-height: 150px;
            overflow-y: auto;
        }
        
        .pattern-item {
            padding: 5px 10px;
            margin: 2px 0;
            border-radius: 4px;
            background: white;
        }
        
        .sentiment-gauge {
            text-align: center;
            padding: 20px;
        }
        
        .recommendation-box {
            padding: 20px;
        }
        
        #ml-action-text {
            font-weight: bold;
        }
        </style>
        """
    
    def get_ml_update_script(self) -> str:
        """Generate JavaScript for updating ML predictions"""
        return """
        <script>
        // ML Dashboard Update Functions
        function updateMLPredictions(data) {
            if (!data.ml_enabled) {
                $('#ml-confidence-value').text('N/A');
                return;
            }
            
            // Update confidence
            $('#ml-confidence-value').text(Math.round(data.confidence * 100) + '%');
            
            // Update price prediction
            if (data.prediction.available) {
                updatePricePredictionChart(data.prediction.chart_data);
                $('#predicted-direction').text(data.prediction.direction)
                    .removeClass('text-success text-danger text-warning')
                    .addClass(
                        data.prediction.direction === 'UP' ? 'text-success' : 
                        data.prediction.direction === 'DOWN' ? 'text-danger' : 
                        'text-warning'
                    );
            }
            
            // Update patterns
            updatePatternsList(data.patterns);
            
            // Update sentiment
            if (data.sentiment.available) {
                $('#sentiment-score').text(data.sentiment.score_formatted)
                    .removeClass('text-success text-danger text-warning')
                    .addClass('text-' + data.sentiment.sentiment_color);
                $('#sentiment-text').text(data.sentiment.sentiment_text);
                $('#sentiment-sample').text(data.sentiment.sample_size + ' samples');
            }
            
            // Update recommendation
            updateRecommendation(data.recommendation);
            
            // Update anomalies
            updateAnomalies(data.anomalies);
        }
        
        function updatePricePredictionChart(chartData) {
            // Use Chart.js or similar to update the chart
            // This is a placeholder - integrate with your charting library
            console.log('Updating price prediction chart:', chartData);
        }
        
        function updatePatternsList(patterns) {
            const listEl = $('#patterns-list');
            listEl.empty();
            
            if (patterns.detected_count === 0) {
                listEl.html('<p class="text-muted">No patterns detected</p>');
                return;
            }
            
            patterns.patterns.forEach(pattern => {
                const item = $('<div class="pattern-item">');
                item.html(`
                    <strong>${pattern.name}</strong>
                    <span class="float-right">
                        <span class="badge badge-${pattern.direction_color}">
                            ${pattern.direction}
                        </span>
                        <span class="badge badge-light">${pattern.confidence}</span>
                    </span>
                `);
                listEl.append(item);
            });
        }
        
        function updateRecommendation(rec) {
            $('#ml-action-icon').removeClass()
                .addClass('fas fa-' + rec.icon);
            $('#ml-action-text').text(rec.action);
            $('#ml-action').removeClass('text-success text-danger text-secondary')
                .addClass('text-' + rec.color);
            $('#ml-strength').text(rec.strength);
            
            if (rec.reasons.length > 0) {
                $('#ml-reasons').text(rec.reasons[0]);
            }
        }
        
        function updateAnomalies(anomalies) {
            const alertsEl = $('#anomaly-alerts');
            alertsEl.empty();
            
            if (!anomalies.detected) {
                return;
            }
            
            const alert = $('<div class="alert alert-warning">');
            alert.html(`
                <strong><i class="fas fa-exclamation-triangle"></i> Anomalies Detected:</strong> 
                ${anomalies.message}
            `);
            alertsEl.append(alert);
        }
        
        // WebSocket integration for real-time updates
        if (typeof socket !== 'undefined') {
            socket.on('ml_update', function(data) {
                updateMLPredictions(data);
            });
        }
        </script>
        """


# Function to integrate ML into existing dashboard
def add_ml_to_dashboard_routes(app, ml_integration: MLTradingIntegration):
    """Add ML routes to existing FastAPI dashboard app"""
    from fastapi import WebSocket
    import json
    
    ml_extension = MLDashboardExtension(ml_integration)
    
    @app.get("/api/ml/{symbol}")
    async def get_ml_predictions(symbol: str):
        """Get ML predictions for a symbol"""
        return await ml_extension.get_ml_dashboard_data(symbol)
    
    @app.websocket("/ws/ml/{symbol}")
    async def ml_websocket(websocket: WebSocket, symbol: str):
        """WebSocket endpoint for real-time ML updates"""
        await websocket.accept()
        
        try:
            while True:
                # Send ML updates every minute
                data = await ml_extension.get_ml_dashboard_data(symbol)
                await websocket.send_json(data)
                await asyncio.sleep(60)
                
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
        finally:
            await websocket.close()
    
    return ml_extension