import asyncio
import time
import psutil
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from pathlib import Path
from dataclasses import dataclass
import json
from contextlib import asynccontextmanager

from .enhanced_logger import get_enhanced_logger, log_system_event, log_error, log_performance

@dataclass
class HealthCheck:
    name: str
    status: str  # healthy, warning, critical
    message: str
    value: Optional[float] = None
    threshold: Optional[float] = None
    timestamp: Optional[datetime] = None

@dataclass
class SystemMetrics:
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_connections: int
    uptime_seconds: float
    database_size_mb: float
    log_size_mb: float
    active_trades: int
    last_trade_time: Optional[datetime]

class HealthMonitor:
    """System health monitoring with configurable checks and alerting"""
    
    def __init__(self, config_path: str = "config.py"):
        self.config_path = config_path
        self.logger = get_enhanced_logger()
        self.start_time = datetime.now()
        
        # Health check configuration
        self.checks_config = {
            'cpu_threshold': 80.0,
            'memory_threshold': 85.0,
            'disk_threshold': 90.0,
            'database_max_size_mb': 500.0,
            'log_max_size_mb': 100.0,
            'max_trade_age_hours': 6,
            'check_interval_seconds': 60,
            'critical_alert_cooldown_minutes': 30
        }
        
        self.last_critical_alert = {}
        self.health_history = []
        
    async def run_health_checks(self) -> List[HealthCheck]:
        """Run all health checks and return results"""
        checks = []
        
        try:
            # System resource checks
            checks.extend(await self._check_system_resources())
            
            # Database health checks
            checks.extend(await self._check_database_health())
            
            # Trading system checks
            checks.extend(await self._check_trading_system())
            
            # Log system checks
            checks.extend(await self._check_log_system())
            
            # Overall system health
            checks.append(await self._check_overall_health())
            
        except Exception as e:
            log_error('HEALTH_CHECK_ERROR', f"Health check failed: {e}", e)
            checks.append(HealthCheck(
                name="health_monitor",
                status="critical",
                message=f"Health monitoring system error: {e}",
                timestamp=datetime.now()
            ))
            
        # Store health check results
        await self._store_health_results(checks)
        
        # Send alerts for critical issues
        await self._process_alerts(checks)
        
        return checks
        
    async def _check_system_resources(self) -> List[HealthCheck]:
        """Check CPU, memory, disk usage"""
        checks = []
        
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_status = "healthy"
            if cpu_percent > self.checks_config['cpu_threshold']:
                cpu_status = "warning" if cpu_percent < 95 else "critical"
                
            checks.append(HealthCheck(
                name="cpu_usage",
                status=cpu_status,
                message=f"CPU usage: {cpu_percent:.1f}%",
                value=cpu_percent,
                threshold=self.checks_config['cpu_threshold'],
                timestamp=datetime.now()
            ))
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_status = "healthy"
            if memory.percent > self.checks_config['memory_threshold']:
                memory_status = "warning" if memory.percent < 95 else "critical"
                
            checks.append(HealthCheck(
                name="memory_usage",
                status=memory_status,
                message=f"Memory usage: {memory.percent:.1f}%",
                value=memory.percent,
                threshold=self.checks_config['memory_threshold'],
                timestamp=datetime.now()
            ))
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            disk_status = "healthy"
            if disk_percent > self.checks_config['disk_threshold']:
                disk_status = "warning" if disk_percent < 98 else "critical"
                
            checks.append(HealthCheck(
                name="disk_usage",
                status=disk_status,
                message=f"Disk usage: {disk_percent:.1f}%",
                value=disk_percent,
                threshold=self.checks_config['disk_threshold'],
                timestamp=datetime.now()
            ))
            
        except Exception as e:
            log_error('RESOURCE_CHECK_ERROR', f"Resource check failed: {e}", e)
            checks.append(HealthCheck(
                name="system_resources",
                status="critical",
                message=f"Unable to check system resources: {e}",
                timestamp=datetime.now()
            ))
            
        return checks
        
    async def _check_database_health(self) -> List[HealthCheck]:
        """Check database connectivity and size"""
        checks = []
        
        try:
            db_path = Path("data/trading_bot.db")
            
            if not db_path.exists():
                checks.append(HealthCheck(
                    name="database_exists",
                    status="critical",
                    message="Database file not found",
                    timestamp=datetime.now()
                ))
                return checks
            
            # Check database size
            db_size_mb = db_path.stat().st_size / (1024 * 1024)
            db_status = "healthy"
            if db_size_mb > self.checks_config['database_max_size_mb']:
                db_status = "warning"
                
            checks.append(HealthCheck(
                name="database_size",
                status=db_status,
                message=f"Database size: {db_size_mb:.1f} MB",
                value=db_size_mb,
                threshold=self.checks_config['database_max_size_mb'],
                timestamp=datetime.now()
            ))
            
            # Check database connectivity
            try:
                conn = sqlite3.connect(str(db_path), timeout=5)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM paper_trades LIMIT 1")
                conn.close()
                
                checks.append(HealthCheck(
                    name="database_connectivity",
                    status="healthy",
                    message="Database connection successful",
                    timestamp=datetime.now()
                ))
                
            except Exception as e:
                checks.append(HealthCheck(
                    name="database_connectivity",
                    status="critical",
                    message=f"Database connection failed: {e}",
                    timestamp=datetime.now()
                ))
                
        except Exception as e:
            log_error('DATABASE_CHECK_ERROR', f"Database check failed: {e}", e)
            checks.append(HealthCheck(
                name="database_health",
                status="critical",
                message=f"Database health check failed: {e}",
                timestamp=datetime.now()
            ))
            
        return checks
        
    async def _check_trading_system(self) -> List[HealthCheck]:
        """Check trading system health"""
        checks = []
        
        try:
            db_path = Path("data/trading_bot.db")
            if not db_path.exists():
                return checks
                
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            
            # Check recent trading activity
            cursor.execute("""
                SELECT COUNT(*), MAX(created_at) 
                FROM paper_trades 
                WHERE created_at > datetime('now', '-6 hours')
            """)
            recent_trades, last_trade_str = cursor.fetchone()
            
            if last_trade_str:
                last_trade = datetime.fromisoformat(last_trade_str.replace('Z', '+00:00'))
                hours_since_trade = (datetime.now() - last_trade.replace(tzinfo=None)).total_seconds() / 3600
            else:
                hours_since_trade = 999
                
            trade_status = "healthy"
            trade_message = f"Recent trades: {recent_trades}, Last trade: {hours_since_trade:.1f}h ago"
            
            if hours_since_trade > self.checks_config['max_trade_age_hours']:
                trade_status = "warning"
                if hours_since_trade > 24:
                    trade_status = "critical"
                    
            checks.append(HealthCheck(
                name="trading_activity",
                status=trade_status,
                message=trade_message,
                value=hours_since_trade,
                threshold=self.checks_config['max_trade_age_hours'],
                timestamp=datetime.now()
            ))
            
            # Check open positions
            cursor.execute("SELECT COUNT(*) FROM paper_trades WHERE status = 'open'")
            open_positions = cursor.fetchone()[0]
            
            position_status = "healthy"
            if open_positions > 10:
                position_status = "warning"
            elif open_positions > 20:
                position_status = "critical"
                
            checks.append(HealthCheck(
                name="open_positions",
                status=position_status,
                message=f"Open positions: {open_positions}",
                value=float(open_positions),
                timestamp=datetime.now()
            ))
            
            conn.close()
            
        except Exception as e:
            log_error('TRADING_CHECK_ERROR', f"Trading system check failed: {e}", e)
            checks.append(HealthCheck(
                name="trading_system",
                status="critical",
                message=f"Trading system check failed: {e}",
                timestamp=datetime.now()
            ))
            
        return checks
        
    async def _check_log_system(self) -> List[HealthCheck]:
        """Check log system health"""
        checks = []
        
        try:
            logs_dir = Path("logs")
            if not logs_dir.exists():
                checks.append(HealthCheck(
                    name="log_directory",
                    status="warning",
                    message="Logs directory not found",
                    timestamp=datetime.now()
                ))
                return checks
            
            # Check total log size
            total_size = sum(f.stat().st_size for f in logs_dir.glob("*.log"))
            total_size_mb = total_size / (1024 * 1024)
            
            log_status = "healthy"
            if total_size_mb > self.checks_config['log_max_size_mb']:
                log_status = "warning"
                
            checks.append(HealthCheck(
                name="log_size",
                status=log_status,
                message=f"Total log size: {total_size_mb:.1f} MB",
                value=total_size_mb,
                threshold=self.checks_config['log_max_size_mb'],
                timestamp=datetime.now()
            ))
            
            # Check recent log activity
            recent_logs = list(logs_dir.glob("*.log"))
            if recent_logs:
                latest_log = max(recent_logs, key=lambda f: f.stat().st_mtime)
                last_modified = datetime.fromtimestamp(latest_log.stat().st_mtime)
                age_minutes = (datetime.now() - last_modified).total_seconds() / 60
                
                log_activity_status = "healthy"
                if age_minutes > 30:
                    log_activity_status = "warning"
                    
                checks.append(HealthCheck(
                    name="log_activity",
                    status=log_activity_status,
                    message=f"Latest log updated {age_minutes:.1f} minutes ago",
                    value=age_minutes,
                    timestamp=datetime.now()
                ))
            
        except Exception as e:
            log_error('LOG_CHECK_ERROR', f"Log system check failed: {e}", e)
            checks.append(HealthCheck(
                name="log_system",
                status="critical",
                message=f"Log system check failed: {e}",
                timestamp=datetime.now()
            ))
            
        return checks
        
    async def _check_overall_health(self) -> HealthCheck:
        """Determine overall system health"""
        uptime = (datetime.now() - self.start_time).total_seconds()
        
        return HealthCheck(
            name="system_uptime",
            status="healthy",
            message=f"System uptime: {uptime/3600:.1f} hours",
            value=uptime,
            timestamp=datetime.now()
        )
        
    async def _store_health_results(self, checks: List[HealthCheck]):
        """Store health check results for trending"""
        try:
            # Keep last 1000 health check results
            self.health_history.append({
                'timestamp': datetime.now().isoformat(),
                'checks': [
                    {
                        'name': check.name,
                        'status': check.status,
                        'message': check.message,
                        'value': check.value,
                        'threshold': check.threshold
                    }
                    for check in checks
                ]
            })
            
            # Trim history
            if len(self.health_history) > 1000:
                self.health_history = self.health_history[-1000:]
                
            # Log performance metrics
            for check in checks:
                if check.value is not None:
                    log_performance(
                        f"health.{check.name}",
                        check.value,
                        status=check.status
                    )
                    
        except Exception as e:
            log_error('HEALTH_STORAGE_ERROR', f"Failed to store health results: {e}", e)
            
    async def _process_alerts(self, checks: List[HealthCheck]):
        """Process alerts for critical health issues"""
        try:
            critical_checks = [c for c in checks if c.status == "critical"]
            warning_checks = [c for c in checks if c.status == "warning"]
            
            for check in critical_checks:
                await self._send_alert(check, "critical")
                
            # Send summary alert for multiple warnings
            if len(warning_checks) >= 3:
                summary_check = HealthCheck(
                    name="multiple_warnings",
                    status="warning",
                    message=f"{len(warning_checks)} system warnings detected",
                    timestamp=datetime.now()
                )
                await self._send_alert(summary_check, "warning")
                
        except Exception as e:
            log_error('ALERT_PROCESSING_ERROR', f"Alert processing failed: {e}", e)
            
    async def _send_alert(self, check: HealthCheck, severity: str):
        """Send alert via available channels"""
        try:
            # Check cooldown
            alert_key = f"{check.name}_{severity}"
            now = datetime.now()
            
            if alert_key in self.last_critical_alert:
                time_since_last = (now - self.last_critical_alert[alert_key]).total_seconds() / 60
                if time_since_last < self.checks_config['critical_alert_cooldown_minutes']:
                    return
                    
            # Send alert
            try:
                from ..telegram_bot.notifier import notify_error
                notify_error(
                    f"🚨 {severity.upper()}: {check.message}",
                    f"Health Monitor"
                )
            except Exception:
                # Fallback to console
                print(f"🚨 HEALTH ALERT [{severity.upper()}]: {check.name} - {check.message}")
                
            # Update cooldown
            self.last_critical_alert[alert_key] = now
            
            log_system_event('HEALTH_ALERT', f"{severity}: {check.name} - {check.message}")
            
        except Exception as e:
            log_error('ALERT_SEND_ERROR', f"Failed to send alert: {e}", e)
            
    def get_current_metrics(self) -> SystemMetrics:
        """Get current system metrics"""
        try:
            # System metrics
            cpu_percent = psutil.cpu_percent()
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            connections = len(psutil.net_connections())
            uptime = (datetime.now() - self.start_time).total_seconds()
            
            # Database metrics
            db_path = Path("data/trading_bot.db")
            db_size_mb = db_path.stat().st_size / (1024 * 1024) if db_path.exists() else 0
            
            # Log metrics
            logs_dir = Path("logs")
            log_size_mb = 0
            if logs_dir.exists():
                log_size_mb = sum(f.stat().st_size for f in logs_dir.glob("*.log")) / (1024 * 1024)
            
            # Trading metrics
            active_trades = 0
            last_trade_time = None
            
            if db_path.exists():
                try:
                    conn = sqlite3.connect(str(db_path))
                    cursor = conn.cursor()
                    cursor.execute("SELECT COUNT(*) FROM paper_trades WHERE status = 'open'")
                    active_trades = cursor.fetchone()[0]
                    
                    cursor.execute("SELECT MAX(created_at) FROM paper_trades")
                    last_trade_str = cursor.fetchone()[0]
                    if last_trade_str:
                        last_trade_time = datetime.fromisoformat(last_trade_str.replace('Z', '+00:00'))
                    conn.close()
                except Exception:
                    pass
            
            return SystemMetrics(
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                disk_percent=(disk.used / disk.total) * 100,
                network_connections=connections,
                uptime_seconds=uptime,
                database_size_mb=db_size_mb,
                log_size_mb=log_size_mb,
                active_trades=active_trades,
                last_trade_time=last_trade_time
            )
            
        except Exception as e:
            log_error('METRICS_ERROR', f"Failed to get system metrics: {e}", e)
            return SystemMetrics(0, 0, 0, 0, 0, 0, 0, 0, None)
            
    def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary including recent checks"""
        try:
            recent_history = self.health_history[-10:] if self.health_history else []
            current_metrics = self.get_current_metrics()
            
            return {
                'current_metrics': {
                    'cpu_percent': current_metrics.cpu_percent,
                    'memory_percent': current_metrics.memory_percent,
                    'disk_percent': current_metrics.disk_percent,
                    'uptime_hours': current_metrics.uptime_seconds / 3600,
                    'database_size_mb': current_metrics.database_size_mb,
                    'log_size_mb': current_metrics.log_size_mb,
                    'active_trades': current_metrics.active_trades
                },
                'recent_checks': recent_history,
                'configuration': self.checks_config,
                'last_check': self.health_history[-1] if self.health_history else None
            }
            
        except Exception as e:
            log_error('HEALTH_SUMMARY_ERROR', f"Failed to generate health summary: {e}", e)
            return {'error': str(e)}

# Global health monitor instance
_health_monitor = None

def get_health_monitor() -> HealthMonitor:
    """Get global health monitor instance"""
    global _health_monitor
    if _health_monitor is None:
        _health_monitor = HealthMonitor()
    return _health_monitor

async def run_health_checks() -> List[HealthCheck]:
    """Run health checks using global monitor"""
    return await get_health_monitor().run_health_checks()

def get_system_metrics() -> SystemMetrics:
    """Get current system metrics"""
    return get_health_monitor().get_current_metrics()

def get_health_summary() -> Dict[str, Any]:
    """Get health summary"""
    return get_health_monitor().get_health_summary()