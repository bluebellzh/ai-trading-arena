"""
Machine Learning Proof of Concept Module
Phase 4 Implementation - Cost-Optimized for Local Development
"""

__version__ = "1.0.0"

from .models.price_prediction import SimplePricePrediction
from .models.pattern_recognition import AdvancedPatternRecognition
from .models.sentiment_enhanced import EnhancedSentiment
from .models.anomaly_detection import SimpleAnomalyDetection

__all__ = [
    "SimplePricePrediction",
    "AdvancedPatternRecognition", 
    "EnhancedSentiment",
    "SimpleAnomalyDetection"
]