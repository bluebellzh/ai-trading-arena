import os
import json
import yaml
import time
from pathlib import Path
from typing import Dict, Any, Optional, Callable, List
from threading import Thread, Event
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from dataclasses import dataclass, field
from datetime import datetime

from .enhanced_logger import get_enhanced_logger, log_system_event, log_error

@dataclass
class ConfigChangeEvent:
    """Configuration change event"""
    config_file: str
    change_type: str  # 'modified', 'created', 'deleted'
    timestamp: datetime
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None
    section: Optional[str] = None

class ConfigFileHandler(FileSystemEventHandler):
    """File system event handler for configuration files"""
    
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.logger = get_enhanced_logger()
        
    def on_modified(self, event):
        if not event.is_directory:
            file_path = Path(event.src_path)
            if file_path.suffix in ['.py', '.yaml', '.yml', '.json', '.env']:
                self.logger.log_system_event(
                    'CONFIG_FILE_MODIFIED',
                    f"Configuration file modified: {file_path.name}"
                )
                self.config_manager._handle_file_change(str(file_path), 'modified')

class ConfigManager:
    """Hot-reloadable configuration management system"""
    
    def __init__(self, config_files: Optional[List[str]] = None):
        self.logger = get_enhanced_logger()
        self.config_files = config_files or [
            'config.py',
            '.env',
            'trading_config.yaml',
            'strategy_config.yaml'
        ]
        
        # Configuration cache
        self._config_cache: Dict[str, Any] = {}
        self._file_timestamps: Dict[str, float] = {}
        
        # Change tracking
        self._change_callbacks: List[Callable[[ConfigChangeEvent], None]] = []
        self._change_history: List[ConfigChangeEvent] = []
        
        # File watching
        self._observer: Optional[Observer] = None
        self._stop_event = Event()
        self._watch_thread: Optional[Thread] = None
        
        # Default configuration
        self._default_config = {
            'trading': {
                'max_positions': 5,
                'position_size_percent': 10.0,
                'stop_loss_percent': 1.2,
                'take_profit_percent': 2.5,
                'trailing_stop_enabled': True,
                'risk_per_trade': 0.02
            },
            'strategies': {
                'qqe': {
                    'enabled': True,
                    'weight': 0.4,
                    'rsi_period': 14,
                    'smoothing_factor': 5
                },
                'momentum': {
                    'enabled': True,
                    'weight': 0.3,
                    'lookback_period': 20
                },
                'social_sentiment': {
                    'enabled': True,
                    'weight': 0.3,
                    'min_confidence': 0.6
                }
            },
            'notifications': {
                'telegram': {
                    'enabled': True,
                    'trade_alerts': True,
                    'daily_summary': True,
                    'error_alerts': True
                },
                'email': {
                    'enabled': False,
                    'daily_reports': True
                }
            },
            'monitoring': {
                'health_check_interval': 60,
                'backup_enabled': True,
                'log_level': 'INFO',
                'performance_tracking': True
            }
        }
        
        # Load initial configuration
        self._load_all_configs()
        
    def start_watching(self):
        """Start watching configuration files for changes"""
        if self._observer is not None:
            log_system_event('CONFIG_WATCH_ALREADY_RUNNING', "Configuration watching already running")
            return
            
        self._observer = Observer()
        handler = ConfigFileHandler(self)
        
        # Watch current directory for config files
        self._observer.schedule(handler, ".", recursive=False)
        
        # Watch specific config directories if they exist
        config_dirs = ['config', 'configs', 'settings']
        for config_dir in config_dirs:
            if Path(config_dir).exists():
                self._observer.schedule(handler, config_dir, recursive=True)
                
        self._observer.start()
        log_system_event('CONFIG_WATCH_STARTED', "Configuration file watching started")
        
    def stop_watching(self):
        """Stop watching configuration files"""
        if self._observer:
            self._observer.stop()
            self._observer.join()
            self._observer = None
            log_system_event('CONFIG_WATCH_STOPPED', "Configuration file watching stopped")
            
    def _load_all_configs(self):
        """Load all configuration files"""
        for config_file in self.config_files:
            try:
                self._load_config_file(config_file)
            except Exception as e:
                log_error('CONFIG_LOAD_ERROR', f"Failed to load {config_file}: {e}", e)
                
    def _load_config_file(self, file_path: str):
        """Load a specific configuration file"""
        config_path = Path(file_path)
        
        if not config_path.exists():
            log_system_event('CONFIG_FILE_NOT_FOUND', f"Config file not found: {file_path}")
            return
            
        try:
            file_stat = config_path.stat()
            current_timestamp = file_stat.st_mtime
            
            # Check if file has been modified
            if (file_path in self._file_timestamps and 
                self._file_timestamps[file_path] == current_timestamp):
                return  # No changes
                
            old_config = self._config_cache.get(file_path, {}).copy()
            
            # Load based on file extension
            if file_path.endswith('.py'):
                new_config = self._load_python_config(config_path)
            elif file_path.endswith(('.yaml', '.yml')):
                new_config = self._load_yaml_config(config_path)
            elif file_path.endswith('.json'):
                new_config = self._load_json_config(config_path)
            elif file_path.endswith('.env'):
                new_config = self._load_env_config(config_path)
            else:
                log_error('CONFIG_UNSUPPORTED_FORMAT', f"Unsupported config format: {file_path}")
                return
                
            # Update cache and timestamp
            self._config_cache[file_path] = new_config
            self._file_timestamps[file_path] = current_timestamp
            
            # Create change event
            change_event = ConfigChangeEvent(
                config_file=file_path,
                change_type='modified',
                timestamp=datetime.now(),
                old_value=old_config,
                new_value=new_config
            )
            
            # Notify callbacks
            self._notify_change_callbacks(change_event)
            
            # Store in history
            self._change_history.append(change_event)
            if len(self._change_history) > 100:  # Keep last 100 changes
                self._change_history.pop(0)
                
            log_system_event('CONFIG_RELOADED', f"Configuration reloaded: {file_path}")
            
        except Exception as e:
            log_error('CONFIG_RELOAD_ERROR', f"Failed to reload {file_path}: {e}", e)
            
    def _load_python_config(self, config_path: Path) -> Dict[str, Any]:
        """Load Python configuration file"""
        import importlib.util
        import sys
        
        spec = importlib.util.spec_from_file_location("config", config_path)
        config_module = importlib.util.module_from_spec(spec)
        
        # Remove from sys.modules to force reload
        module_name = config_path.stem
        if module_name in sys.modules:
            del sys.modules[module_name]
            
        spec.loader.exec_module(config_module)
        
        # Extract configuration variables
        config = {}
        for attr_name in dir(config_module):
            if not attr_name.startswith('_'):
                attr_value = getattr(config_module, attr_name)
                if not callable(attr_value):
                    config[attr_name] = attr_value
                    
        return config
        
    def _load_yaml_config(self, config_path: Path) -> Dict[str, Any]:
        """Load YAML configuration file"""
        with open(config_path, 'r') as f:
            return yaml.safe_load(f) or {}
            
    def _load_json_config(self, config_path: Path) -> Dict[str, Any]:
        """Load JSON configuration file"""
        with open(config_path, 'r') as f:
            return json.load(f)
            
    def _load_env_config(self, config_path: Path) -> Dict[str, Any]:
        """Load .env configuration file"""
        config = {}
        with open(config_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    if '=' in line:
                        key, value = line.split('=', 1)
                        config[key.strip()] = value.strip().strip('"\'')
        return config
        
    def _handle_file_change(self, file_path: str, change_type: str):
        """Handle file system change event"""
        if file_path in self.config_files:
            # Add small delay to ensure file write is complete
            time.sleep(0.1)
            self._load_config_file(file_path)
            
    def _notify_change_callbacks(self, change_event: ConfigChangeEvent):
        """Notify all change callbacks"""
        for callback in self._change_callbacks:
            try:
                callback(change_event)
            except Exception as e:
                log_error('CONFIG_CALLBACK_ERROR', f"Config change callback failed: {e}", e)
                
    def register_change_callback(self, callback: Callable[[ConfigChangeEvent], None]):
        """Register a callback for configuration changes"""
        self._change_callbacks.append(callback)
        log_system_event('CONFIG_CALLBACK_REGISTERED', f"Config change callback registered")
        
    def unregister_change_callback(self, callback: Callable[[ConfigChangeEvent], None]):
        """Unregister a configuration change callback"""
        if callback in self._change_callbacks:
            self._change_callbacks.remove(callback)
            log_system_event('CONFIG_CALLBACK_UNREGISTERED', f"Config change callback unregistered")
            
    def get_config(self, file_path: Optional[str] = None, section: Optional[str] = None) -> Any:
        """Get configuration value"""
        if file_path:
            config = self._config_cache.get(file_path, {})
        else:
            # Merge all configurations
            config = {}
            for file_config in self._config_cache.values():
                if isinstance(file_config, dict):
                    config.update(file_config)
                    
        if section:
            return config.get(section, {})
        return config
        
    def get_value(self, key: str, default: Any = None, file_path: Optional[str] = None) -> Any:
        """Get a specific configuration value with dot notation support"""
        config = self.get_config(file_path)
        
        # Support dot notation (e.g., "trading.max_positions")
        keys = key.split('.')
        value = config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                # Try default config
                default_value = self._default_config
                for dk in keys:
                    if isinstance(default_value, dict) and dk in default_value:
                        default_value = default_value[dk]
                    else:
                        return default
                return default_value
                
        return value
        
    def set_value(self, key: str, value: Any, file_path: str = 'runtime_config.json'):
        """Set a configuration value (persisted to file)"""
        try:
            # Update in-memory cache
            if file_path not in self._config_cache:
                self._config_cache[file_path] = {}
                
            config = self._config_cache[file_path]
            
            # Support dot notation
            keys = key.split('.')
            current = config
            
            for k in keys[:-1]:
                if k not in current:
                    current[k] = {}
                current = current[k]
                
            old_value = current.get(keys[-1])
            current[keys[-1]] = value
            
            # Persist to file
            config_path = Path(file_path)
            if file_path.endswith('.json'):
                with open(config_path, 'w') as f:
                    json.dump(config, f, indent=2)
            elif file_path.endswith(('.yaml', '.yml')):
                with open(config_path, 'w') as f:
                    yaml.dump(config, f, default_flow_style=False)
                    
            # Create change event
            change_event = ConfigChangeEvent(
                config_file=file_path,
                change_type='modified',
                timestamp=datetime.now(),
                old_value=old_value,
                new_value=value,
                section=key
            )
            
            self._notify_change_callbacks(change_event)
            self._change_history.append(change_event)
            
            log_system_event('CONFIG_VALUE_SET', f"Config value set: {key} = {value}")
            
        except Exception as e:
            log_error('CONFIG_SET_ERROR', f"Failed to set config value {key}: {e}", e)
            
    def reload_all(self):
        """Force reload all configuration files"""
        log_system_event('CONFIG_FORCE_RELOAD', "Force reloading all configuration files")
        self._file_timestamps.clear()  # Clear timestamps to force reload
        self._load_all_configs()
        
    def get_change_history(self, limit: int = 50) -> List[ConfigChangeEvent]:
        """Get recent configuration changes"""
        return self._change_history[-limit:]
        
    def get_status(self) -> Dict[str, Any]:
        """Get configuration manager status"""
        return {
            'watching': self._observer is not None,
            'config_files': list(self.config_files),
            'loaded_files': list(self._config_cache.keys()),
            'last_changes': len(self._change_history),
            'callbacks_registered': len(self._change_callbacks),
            'file_timestamps': self._file_timestamps.copy()
        }
        
    def validate_config(self) -> Dict[str, List[str]]:
        """Validate current configuration"""
        errors = {}
        warnings = {}
        
        try:
            # Validate trading configuration
            trading_config = self.get_value('trading', {})
            
            if not isinstance(trading_config.get('max_positions'), (int, float)) or trading_config.get('max_positions', 0) <= 0:
                errors.setdefault('trading', []).append("max_positions must be a positive number")
                
            if not isinstance(trading_config.get('position_size_percent'), (int, float)) or not (0 < trading_config.get('position_size_percent', 0) <= 100):
                errors.setdefault('trading', []).append("position_size_percent must be between 0 and 100")
                
            # Validate strategy configuration
            strategies_config = self.get_value('strategies', {})
            total_weight = sum(s.get('weight', 0) for s in strategies_config.values() if isinstance(s, dict))
            
            if abs(total_weight - 1.0) > 0.01:
                warnings.setdefault('strategies', []).append(f"Strategy weights sum to {total_weight:.3f}, should be 1.0")
                
            # Validate notification configuration
            notifications_config = self.get_value('notifications', {})
            telegram_config = notifications_config.get('telegram', {})
            
            if telegram_config.get('enabled') and not self.get_value('TELEGRAM_BOT_TOKEN'):
                errors.setdefault('notifications', []).append("Telegram enabled but TELEGRAM_BOT_TOKEN not set")
                
        except Exception as e:
            errors['validation'] = [f"Validation failed: {e}"]
            
        return {'errors': errors, 'warnings': warnings}

# Global configuration manager instance
_config_manager = None

def get_config_manager() -> ConfigManager:
    """Get global configuration manager instance"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager

# Convenience functions
def get_config(section: Optional[str] = None, file_path: Optional[str] = None) -> Any:
    """Get configuration section or full config"""
    return get_config_manager().get_config(file_path, section)

def get_config_value(key: str, default: Any = None) -> Any:
    """Get a specific configuration value"""
    return get_config_manager().get_value(key, default)

def set_config_value(key: str, value: Any, file_path: str = 'runtime_config.json'):
    """Set a configuration value"""
    get_config_manager().set_value(key, value, file_path)

def register_config_change_callback(callback: Callable[[ConfigChangeEvent], None]):
    """Register callback for configuration changes"""
    get_config_manager().register_change_callback(callback)

def start_config_watching():
    """Start watching configuration files for changes"""
    get_config_manager().start_watching()

def stop_config_watching():
    """Stop watching configuration files"""
    get_config_manager().stop_watching()

def reload_config():
    """Force reload all configuration"""
    get_config_manager().reload_all()