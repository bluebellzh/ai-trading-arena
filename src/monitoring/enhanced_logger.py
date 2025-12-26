import logging
import logging.handlers
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import traceback
from contextlib import contextmanager

class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging"""
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
            'process_id': os.getpid(),
            'thread_id': record.thread
        }
        
        # Add extra fields if present
        if hasattr(record, 'trade_id'):
            log_entry['trade_id'] = record.trade_id
        if hasattr(record, 'symbol'):
            log_entry['symbol'] = record.symbol
        if hasattr(record, 'strategy'):
            log_entry['strategy'] = record.strategy
        if hasattr(record, 'execution_time'):
            log_entry['execution_time'] = record.execution_time
        if hasattr(record, 'error_code'):
            log_entry['error_code'] = record.error_code
            
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': traceback.format_exception(*record.exc_info)
            }
            
        return json.dumps(log_entry)

class EnhancedLogger:
    """Enhanced logging system with structured JSON logging and monitoring"""
    
    def __init__(self, name: str = 'TradingBot', log_dir: str = 'logs'):
        self.name = name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Initialize loggers
        self.setup_loggers()
        
        # Performance tracking
        self.performance_metrics = {
            'log_counts': {'DEBUG': 0, 'INFO': 0, 'WARNING': 0, 'ERROR': 0, 'CRITICAL': 0},
            'error_patterns': {},
            'last_critical_error': None
        }
        
    def setup_loggers(self):
        """Setup multiple loggers for different purposes"""
        
        # Main application logger
        self.app_logger = logging.getLogger(f'{self.name}.app')
        self.app_logger.setLevel(logging.INFO)
        
        # Trading-specific logger
        self.trading_logger = logging.getLogger(f'{self.name}.trading')
        self.trading_logger.setLevel(logging.INFO)
        
        # Performance logger
        self.perf_logger = logging.getLogger(f'{self.name}.performance')
        self.perf_logger.setLevel(logging.INFO)
        
        # Error logger
        self.error_logger = logging.getLogger(f'{self.name}.error')
        self.error_logger.setLevel(logging.WARNING)
        
        # Setup handlers
        self._setup_handlers()
        
    def _setup_handlers(self):
        """Setup various log handlers"""
        
        # JSON formatter for structured logging
        json_formatter = JSONFormatter()
        
        # Standard formatter for console
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(console_formatter)
        
        # Main application file handler (rotating)
        app_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / 'application.log',
            maxBytes=50*1024*1024,  # 50MB
            backupCount=5
        )
        app_handler.setLevel(logging.INFO)
        app_handler.setFormatter(json_formatter)
        
        # Trading-specific handler
        trading_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / 'trading.log',
            maxBytes=25*1024*1024,  # 25MB
            backupCount=10
        )
        trading_handler.setLevel(logging.INFO)
        trading_handler.setFormatter(json_formatter)
        
        # Performance handler
        perf_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / 'performance.log',
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        perf_handler.setLevel(logging.INFO)
        perf_handler.setFormatter(json_formatter)
        
        # Error handler (daily rotation)
        error_handler = logging.handlers.TimedRotatingFileHandler(
            self.log_dir / 'errors.log',
            when='midnight',
            interval=1,
            backupCount=30
        )
        error_handler.setLevel(logging.WARNING)
        error_handler.setFormatter(json_formatter)
        
        # Add handlers to loggers
        self.app_logger.addHandler(console_handler)
        self.app_logger.addHandler(app_handler)
        
        self.trading_logger.addHandler(trading_handler)
        
        self.perf_logger.addHandler(perf_handler)
        
        self.error_logger.addHandler(error_handler)
        self.error_logger.addHandler(console_handler)  # Also log errors to console
        
    def log_trade(self, trade_id: str, symbol: str, action: str, price: float, 
                  quantity: float, strategy: str, **kwargs):
        """Log trading-specific events"""
        extra = {
            'trade_id': trade_id,
            'symbol': symbol,
            'strategy': strategy,
            **kwargs
        }
        
        self.trading_logger.info(
            f"Trade {action.upper()}: {symbol} @ ${price:.2f} x {quantity:.4f}",
            extra=extra
        )
        
    def log_performance(self, metric_name: str, value: float, unit: str = '', **kwargs):
        """Log performance metrics"""
        extra = kwargs
        
        self.perf_logger.info(
            f"Performance: {metric_name} = {value}{unit}",
            extra=extra
        )
        
    def log_error(self, error_code: str, message: str, exception: Optional[Exception] = None, **kwargs):
        """Log errors with structured data"""
        extra = {
            'error_code': error_code,
            **kwargs
        }
        
        self.performance_metrics['error_patterns'][error_code] = \
            self.performance_metrics['error_patterns'].get(error_code, 0) + 1
            
        if exception:
            self.error_logger.error(message, exc_info=True, extra=extra)
        else:
            self.error_logger.error(message, extra=extra)
            
        # Send critical error alert
        if error_code.startswith('CRITICAL'):
            self.performance_metrics['last_critical_error'] = datetime.now()
            self._send_critical_alert(error_code, message)
            
    def log_system_event(self, event_type: str, message: str, **kwargs):
        """Log system events"""
        extra = {
            'event_type': event_type,
            **kwargs
        }
        
        self.app_logger.info(f"System: {message}", extra=extra)
        
    @contextmanager
    def log_execution_time(self, operation_name: str, **kwargs):
        """Context manager to log execution time"""
        start_time = datetime.now()
        
        try:
            yield
        finally:
            execution_time = (datetime.now() - start_time).total_seconds()
            
            extra = {
                'execution_time': execution_time,
                'operation': operation_name,
                **kwargs
            }
            
            self.perf_logger.info(
                f"Execution: {operation_name} completed in {execution_time:.3f}s",
                extra=extra
            )
            
    def _send_critical_alert(self, error_code: str, message: str):
        """Send critical error alert via available channels"""
        try:
            # Try to send Telegram notification
            from ..telegram_bot.notifier import notify_error
            notify_error(f"CRITICAL: {error_code} - {message}", "System")
        except Exception:
            # Fallback: just log to console
            print(f"🚨 CRITICAL ERROR: {error_code} - {message}")
            
    def get_log_statistics(self) -> Dict[str, Any]:
        """Get logging statistics"""
        return {
            'log_counts': self.performance_metrics['log_counts'].copy(),
            'error_patterns': self.performance_metrics['error_patterns'].copy(),
            'last_critical_error': self.performance_metrics['last_critical_error'],
            'log_files_size': self._get_log_files_size()
        }
        
    def _get_log_files_size(self) -> Dict[str, int]:
        """Get size of log files in bytes"""
        sizes = {}
        
        for log_file in self.log_dir.glob('*.log'):
            try:
                sizes[log_file.name] = log_file.stat().st_size
            except OSError:
                sizes[log_file.name] = 0
                
        return sizes
        
    def cleanup_old_logs(self, days_to_keep: int = 30):
        """Clean up old log files"""
        cutoff_time = datetime.now().timestamp() - (days_to_keep * 24 * 3600)
        
        cleaned_files = []
        
        for log_file in self.log_dir.glob('*.log.*'):  # Rotated files
            try:
                if log_file.stat().st_mtime < cutoff_time:
                    log_file.unlink()
                    cleaned_files.append(log_file.name)
            except OSError as e:
                self.log_error('LOG_CLEANUP_ERROR', f"Failed to clean {log_file}: {e}")
                
        if cleaned_files:
            self.log_system_event('LOG_CLEANUP', f"Cleaned {len(cleaned_files)} old log files")
            
        return cleaned_files

# Global logger instance
_enhanced_logger = None

def get_enhanced_logger() -> EnhancedLogger:
    """Get global enhanced logger instance"""
    global _enhanced_logger
    if _enhanced_logger is None:
        _enhanced_logger = EnhancedLogger()
    return _enhanced_logger

# Convenience functions
def log_trade(trade_id: str, symbol: str, action: str, price: float, quantity: float, strategy: str, **kwargs):
    """Log a trade event"""
    get_enhanced_logger().log_trade(trade_id, symbol, action, price, quantity, strategy, **kwargs)
    
def log_performance(metric_name: str, value: float, unit: str = '', **kwargs):
    """Log a performance metric"""
    get_enhanced_logger().log_performance(metric_name, value, unit, **kwargs)
    
def log_error(error_code: str, message: str, exception: Optional[Exception] = None, **kwargs):
    """Log an error"""
    get_enhanced_logger().log_error(error_code, message, exception, **kwargs)
    
def log_system_event(event_type: str, message: str, **kwargs):
    """Log a system event"""
    get_enhanced_logger().log_system_event(event_type, message, **kwargs)
    
def log_execution_time(operation_name: str, **kwargs):
    """Context manager for execution time logging"""
    return get_enhanced_logger().log_execution_time(operation_name, **kwargs)