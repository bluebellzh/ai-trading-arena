import asyncio
import traceback
import inspect
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable, Union
from dataclasses import dataclass, field
from collections import defaultdict, deque
from functools import wraps
import sys
import threading
from pathlib import Path

from .enhanced_logger import get_enhanced_logger, log_error, log_system_event
from .config_manager import get_config_value

@dataclass
class ErrorEvent:
    """Error event information"""
    timestamp: datetime
    error_type: str
    error_code: str
    message: str
    module: str
    function: str
    line_number: int
    traceback_info: str
    context: Dict[str, Any] = field(default_factory=dict)
    severity: str = "error"  # error, warning, critical
    resolved: bool = False
    resolution_time: Optional[datetime] = None
    occurrences: int = 1

@dataclass
class ErrorPattern:
    """Error pattern for pattern recognition"""
    pattern_id: str
    error_types: List[str]
    modules: List[str]
    frequency_threshold: int
    time_window_minutes: int
    severity: str
    alert_cooldown_minutes: int = 30
    last_alert: Optional[datetime] = None

class ErrorMonitor:
    """Advanced error monitoring and alerting system"""
    
    def __init__(self):
        self.logger = get_enhanced_logger()
        
        # Error tracking
        self.error_history: deque = deque(maxlen=1000)  # Last 1000 errors
        self.error_counts: Dict[str, int] = defaultdict(int)
        self.error_patterns: Dict[str, ErrorPattern] = {}
        
        # Error suppression
        self.suppressed_errors: Dict[str, datetime] = {}
        self.suppression_duration = timedelta(minutes=5)
        
        # Recovery callbacks
        self.recovery_callbacks: Dict[str, List[Callable]] = defaultdict(list)
        
        # Alert thresholds
        self.alert_thresholds = {
            'error_rate_per_minute': 5,
            'critical_error_threshold': 1,
            'unique_errors_threshold': 10,
            'module_error_threshold': 3
        }
        
        # Initialize error patterns
        self._initialize_error_patterns()
        
        # Start background monitoring
        self._start_background_monitoring()
        
    def _initialize_error_patterns(self):
        """Initialize common error patterns"""
        self.error_patterns = {
            'database_connection': ErrorPattern(
                pattern_id='db_connection_failure',
                error_types=['sqlite3.OperationalError', 'ConnectionError', 'DatabaseError'],
                modules=['database', 'sqlite3'],
                frequency_threshold=3,
                time_window_minutes=5,
                severity='critical'
            ),
            'network_errors': ErrorPattern(
                pattern_id='network_failures',
                error_types=['requests.ConnectionError', 'urllib3.exceptions', 'TimeoutError'],
                modules=['requests', 'urllib3', 'ccxt'],
                frequency_threshold=5,
                time_window_minutes=10,
                severity='warning'
            ),
            'trading_errors': ErrorPattern(
                pattern_id='trading_failures',
                error_types=['TradingError', 'OrderError', 'InsufficientBalance'],
                modules=['paper_trader', 'trading_bot', 'strategies'],
                frequency_threshold=2,
                time_window_minutes=15,
                severity='critical'
            ),
            'telegram_errors': ErrorPattern(
                pattern_id='telegram_failures',
                error_types=['telegram.error', 'TelegramError'],
                modules=['telegram_bot', 'notifier'],
                frequency_threshold=3,
                time_window_minutes=10,
                severity='error'
            ),
            'memory_errors': ErrorPattern(
                pattern_id='memory_issues',
                error_types=['MemoryError', 'OutOfMemoryError'],
                modules=['*'],
                frequency_threshold=1,
                time_window_minutes=5,
                severity='critical'
            )
        }
        
    def _start_background_monitoring(self):
        """Start background error monitoring tasks"""
        def monitor_loop():
            while True:
                try:
                    self._analyze_error_patterns()
                    self._cleanup_old_errors()
                    self._check_error_rates()
                except Exception as e:
                    # Avoid infinite recursion
                    print(f"Error monitor background task failed: {e}")
                
                # Sleep for 1 minute
                threading.Event().wait(60)
                
        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
        
    def capture_error(self, 
                     exception: Exception, 
                     context: Optional[Dict[str, Any]] = None,
                     error_code: Optional[str] = None,
                     severity: str = "error") -> str:
        """Capture and process an error"""
        try:
            # Extract error information
            error_type = type(exception).__name__
            error_message = str(exception)
            
            # Get caller information
            frame = inspect.currentframe().f_back
            module = frame.f_globals.get('__name__', 'unknown')
            function = frame.f_code.co_name
            line_number = frame.f_lineno
            
            # Generate error code if not provided
            if not error_code:
                error_code = f"{error_type}_{module}_{function}_{line_number}"
                
            # Check if error should be suppressed
            if self._should_suppress_error(error_code):
                return error_code
                
            # Create error event
            error_event = ErrorEvent(
                timestamp=datetime.now(),
                error_type=error_type,
                error_code=error_code,
                message=error_message,
                module=module,
                function=function,
                line_number=line_number,
                traceback_info=traceback.format_exc(),
                context=context or {},
                severity=severity
            )
            
            # Check for duplicate errors
            existing_error = self._find_similar_error(error_event)
            if existing_error:
                existing_error.occurrences += 1
                existing_error.timestamp = datetime.now()
            else:
                self.error_history.append(error_event)
                
            # Update error counts
            self.error_counts[error_code] += 1
            self.error_counts[f"module_{module}"] += 1
            self.error_counts[f"type_{error_type}"] += 1
            
            # Log the error
            log_error(
                error_code,
                error_message,
                exception,
                module=module,
                function=function,
                line_number=line_number,
                severity=severity,
                **context or {}
            )
            
            # Check for immediate alerts
            self._check_immediate_alerts(error_event)
            
            # Attempt auto-recovery
            self._attempt_auto_recovery(error_event)
            
            return error_code
            
        except Exception as e:
            # Fallback error handling
            print(f"Error monitor failed to capture error: {e}")
            return "ERROR_MONITOR_FAILURE"
            
    def _should_suppress_error(self, error_code: str) -> bool:
        """Check if error should be suppressed due to recent occurrence"""
        if error_code in self.suppressed_errors:
            time_since_suppression = datetime.now() - self.suppressed_errors[error_code]
            if time_since_suppression < self.suppression_duration:
                return True
            else:
                del self.suppressed_errors[error_code]
                
        return False
        
    def _find_similar_error(self, error_event: ErrorEvent) -> Optional[ErrorEvent]:
        """Find similar error in recent history"""
        for existing_error in reversed(self.error_history):
            if (existing_error.error_type == error_event.error_type and
                existing_error.module == error_event.module and
                existing_error.function == error_event.function and
                existing_error.line_number == error_event.line_number):
                
                # Check if within time window (last 5 minutes)
                time_diff = error_event.timestamp - existing_error.timestamp
                if time_diff < timedelta(minutes=5):
                    return existing_error
                    
        return None
        
    def _check_immediate_alerts(self, error_event: ErrorEvent):
        """Check if immediate alerts should be sent"""
        if error_event.severity == "critical":
            self._send_critical_alert(error_event)
        elif error_event.severity == "error":
            # Check error rate
            recent_errors = self._get_recent_errors(minutes=1)
            if len(recent_errors) >= self.alert_thresholds['error_rate_per_minute']:
                self._send_rate_alert(recent_errors)
                
    def _send_critical_alert(self, error_event: ErrorEvent):
        """Send critical error alert"""
        try:
            from ..telegram_bot.notifier import notify_error
            
            alert_message = (
                f"🚨 CRITICAL ERROR\n"
                f"Module: {error_event.module}\n"
                f"Function: {error_event.function}\n"
                f"Error: {error_event.message}\n"
                f"Time: {error_event.timestamp.strftime('%H:%M:%S')}"
            )
            
            notify_error(alert_message, "Error Monitor")
            
        except Exception as e:
            print(f"Failed to send critical alert: {e}")
            
    def _send_rate_alert(self, recent_errors: List[ErrorEvent]):
        """Send error rate alert"""
        try:
            from ..telegram_bot.notifier import notify_error
            
            error_types = set(e.error_type for e in recent_errors)
            alert_message = (
                f"⚠️ HIGH ERROR RATE\n"
                f"Errors in last minute: {len(recent_errors)}\n"
                f"Error types: {', '.join(error_types)}\n"
                f"Time: {datetime.now().strftime('%H:%M:%S')}"
            )
            
            notify_error(alert_message, "Error Monitor")
            
        except Exception as e:
            print(f"Failed to send rate alert: {e}")
            
    def _attempt_auto_recovery(self, error_event: ErrorEvent):
        """Attempt automatic error recovery"""
        recovery_key = f"{error_event.module}_{error_event.error_type}"
        
        if recovery_key in self.recovery_callbacks:
            for callback in self.recovery_callbacks[recovery_key]:
                try:
                    callback(error_event)
                    log_system_event(
                        'AUTO_RECOVERY_ATTEMPTED',
                        f"Auto recovery attempted for {error_event.error_code}"
                    )
                except Exception as e:
                    log_error(
                        'AUTO_RECOVERY_FAILED',
                        f"Auto recovery failed for {error_event.error_code}: {e}",
                        e
                    )
                    
    def _analyze_error_patterns(self):
        """Analyze errors for patterns and trends"""
        current_time = datetime.now()
        
        for pattern in self.error_patterns.values():
            # Check if pattern matches recent errors
            matching_errors = []
            
            for error in self.error_history:
                time_diff = current_time - error.timestamp
                if time_diff <= timedelta(minutes=pattern.time_window_minutes):
                    # Check if error matches pattern
                    if (any(et in error.error_type for et in pattern.error_types) and
                        (pattern.modules == ['*'] or any(mod in error.module for mod in pattern.modules))):
                        matching_errors.append(error)
                        
            # Check if pattern threshold is exceeded
            if len(matching_errors) >= pattern.frequency_threshold:
                self._handle_pattern_detection(pattern, matching_errors)
                
    def _handle_pattern_detection(self, pattern: ErrorPattern, matching_errors: List[ErrorEvent]):
        """Handle detected error pattern"""
        current_time = datetime.now()
        
        # Check cooldown
        if (pattern.last_alert and 
            current_time - pattern.last_alert < timedelta(minutes=pattern.alert_cooldown_minutes)):
            return
            
        try:
            from ..telegram_bot.notifier import notify_error
            
            alert_message = (
                f"🔴 ERROR PATTERN DETECTED\n"
                f"Pattern: {pattern.pattern_id}\n"
                f"Occurrences: {len(matching_errors)} in {pattern.time_window_minutes} minutes\n"
                f"Severity: {pattern.severity.upper()}\n"
                f"Last error: {matching_errors[-1].message[:100]}"
            )
            
            notify_error(alert_message, "Error Pattern Monitor")
            pattern.last_alert = current_time
            
            log_system_event(
                'ERROR_PATTERN_DETECTED',
                f"Error pattern detected: {pattern.pattern_id} ({len(matching_errors)} occurrences)"
            )
            
        except Exception as e:
            print(f"Failed to send pattern alert: {e}")
            
    def _cleanup_old_errors(self):
        """Clean up old error data"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        
        # Clean up suppressed errors
        self.suppressed_errors = {
            k: v for k, v in self.suppressed_errors.items()
            if v > cutoff_time
        }
        
    def _check_error_rates(self):
        """Check overall error rates and system health"""
        recent_errors = self._get_recent_errors(minutes=60)  # Last hour
        
        if len(recent_errors) > 50:  # High error rate
            log_system_event(
                'HIGH_ERROR_RATE_DETECTED',
                f"High error rate detected: {len(recent_errors)} errors in last hour"
            )
            
    def _get_recent_errors(self, minutes: int = 60) -> List[ErrorEvent]:
        """Get errors from recent time period"""
        cutoff_time = datetime.now() - timedelta(minutes=minutes)
        return [error for error in self.error_history if error.timestamp > cutoff_time]
        
    def register_recovery_callback(self, 
                                  module: str, 
                                  error_type: str, 
                                  callback: Callable[[ErrorEvent], None]):
        """Register auto-recovery callback for specific error types"""
        recovery_key = f"{module}_{error_type}"
        self.recovery_callbacks[recovery_key].append(callback)
        
        log_system_event(
            'RECOVERY_CALLBACK_REGISTERED',
            f"Recovery callback registered for {recovery_key}"
        )
        
    def suppress_error(self, error_code: str, duration_minutes: int = 5):
        """Suppress specific error for given duration"""
        self.suppressed_errors[error_code] = datetime.now()
        log_system_event(
            'ERROR_SUPPRESSED',
            f"Error {error_code} suppressed for {duration_minutes} minutes"
        )
        
    def resolve_error(self, error_code: str, resolution_notes: str = ""):
        """Mark error as resolved"""
        for error in self.error_history:
            if error.error_code == error_code and not error.resolved:
                error.resolved = True
                error.resolution_time = datetime.now()
                
                log_system_event(
                    'ERROR_RESOLVED',
                    f"Error {error_code} marked as resolved: {resolution_notes}"
                )
                break
                
    def get_error_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get error summary for specified time period"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_errors = [e for e in self.error_history if e.timestamp > cutoff_time]
        
        # Calculate statistics
        error_by_type = defaultdict(int)
        error_by_module = defaultdict(int)
        error_by_severity = defaultdict(int)
        
        for error in recent_errors:
            error_by_type[error.error_type] += 1
            error_by_module[error.module] += 1
            error_by_severity[error.severity] += 1
            
        return {
            'total_errors': len(recent_errors),
            'unique_errors': len(set(e.error_code for e in recent_errors)),
            'by_type': dict(error_by_type),
            'by_module': dict(error_by_module),
            'by_severity': dict(error_by_severity),
            'recent_errors': [
                {
                    'timestamp': e.timestamp.isoformat(),
                    'type': e.error_type,
                    'message': e.message,
                    'module': e.module,
                    'severity': e.severity,
                    'occurrences': e.occurrences
                }
                for e in list(recent_errors)[-10:]  # Last 10 errors
            ]
        }
        
    def get_error_trends(self, days: int = 7) -> Dict[str, Any]:
        """Get error trends over time"""
        cutoff_time = datetime.now() - timedelta(days=days)
        errors = [e for e in self.error_history if e.timestamp > cutoff_time]
        
        # Group by day
        daily_counts = defaultdict(int)
        for error in errors:
            day_key = error.timestamp.strftime('%Y-%m-%d')
            daily_counts[day_key] += 1
            
        return {
            'daily_error_counts': dict(daily_counts),
            'total_errors': len(errors),
            'average_per_day': len(errors) / max(days, 1),
            'most_common_errors': [
                (error_type, count) 
                for error_type, count in 
                sorted(defaultdict(int, {e.error_type: 1 for e in errors}).items(), 
                       key=lambda x: x[1], reverse=True)[:5]
            ]
        }

def error_handler(error_code: Optional[str] = None, 
                 severity: str = "error",
                 context: Optional[Dict[str, Any]] = None,
                 suppress_duration: int = 0):
    """Decorator for automatic error handling"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_monitor = get_error_monitor()
                captured_error_code = error_monitor.capture_error(
                    e, context, error_code, severity
                )
                
                if suppress_duration > 0:
                    error_monitor.suppress_error(captured_error_code, suppress_duration)
                    
                raise  # Re-raise the exception
                
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                error_monitor = get_error_monitor()
                captured_error_code = error_monitor.capture_error(
                    e, context, error_code, severity
                )
                
                if suppress_duration > 0:
                    error_monitor.suppress_error(captured_error_code, suppress_duration)
                    
                raise  # Re-raise the exception
                
        return async_wrapper if asyncio.iscoroutinefunction(func) else wrapper
    return decorator

# Global error monitor instance
_error_monitor = None

def get_error_monitor() -> ErrorMonitor:
    """Get global error monitor instance"""
    global _error_monitor
    if _error_monitor is None:
        _error_monitor = ErrorMonitor()
    return _error_monitor

# Convenience functions
def capture_error(exception: Exception, 
                 context: Optional[Dict[str, Any]] = None,
                 error_code: Optional[str] = None,
                 severity: str = "error") -> str:
    """Capture an error with the global error monitor"""
    return get_error_monitor().capture_error(exception, context, error_code, severity)

def register_recovery_callback(module: str, 
                             error_type: str, 
                             callback: Callable[[ErrorEvent], None]):
    """Register auto-recovery callback"""
    get_error_monitor().register_recovery_callback(module, error_type, callback)

def suppress_error(error_code: str, duration_minutes: int = 5):
    """Suppress specific error"""
    get_error_monitor().suppress_error(error_code, duration_minutes)

def resolve_error(error_code: str, resolution_notes: str = ""):
    """Mark error as resolved"""
    get_error_monitor().resolve_error(error_code, resolution_notes)