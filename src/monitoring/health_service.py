import asyncio
import signal
from datetime import datetime
from typing import Optional
from pathlib import Path

from .health_monitor import get_health_monitor, run_health_checks
from .enhanced_logger import get_enhanced_logger, log_system_event, log_error

class HealthService:
    """Background service for continuous health monitoring"""
    
    def __init__(self, check_interval: int = 60):
        self.check_interval = check_interval
        self.logger = get_enhanced_logger()
        self.health_monitor = get_health_monitor()
        self.running = False
        self.task: Optional[asyncio.Task] = None
        
    async def start(self):
        """Start the health monitoring service"""
        if self.running:
            log_system_event('HEALTH_SERVICE', "Health service already running")
            return
            
        self.running = True
        log_system_event('HEALTH_SERVICE_START', f"Starting health monitoring service (interval: {self.check_interval}s)")
        
        # Start background monitoring task
        self.task = asyncio.create_task(self._monitoring_loop())
        
        # Setup signal handlers for graceful shutdown
        self._setup_signal_handlers()
        
    async def stop(self):
        """Stop the health monitoring service"""
        if not self.running:
            return
            
        log_system_event('HEALTH_SERVICE_STOP', "Stopping health monitoring service")
        self.running = False
        
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
                
        log_system_event('HEALTH_SERVICE_STOPPED', "Health monitoring service stopped")
        
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        try:
            while self.running:
                try:
                    # Run health checks
                    checks = await run_health_checks()
                    
                    # Log summary
                    critical_count = len([c for c in checks if c.status == "critical"])
                    warning_count = len([c for c in checks if c.status == "warning"])
                    healthy_count = len([c for c in checks if c.status == "healthy"])
                    
                    log_system_event(
                        'HEALTH_CHECK_COMPLETE',
                        f"Health check completed: {healthy_count} healthy, {warning_count} warnings, {critical_count} critical"
                    )
                    
                    # Trigger cleanup if needed
                    await self._perform_maintenance()
                    
                except Exception as e:
                    log_error('HEALTH_SERVICE_ERROR', f"Health monitoring error: {e}", e)
                    
                # Wait for next check
                await asyncio.sleep(self.check_interval)
                
        except asyncio.CancelledError:
            log_system_event('HEALTH_SERVICE_CANCELLED', "Health monitoring loop cancelled")
            raise
        except Exception as e:
            log_error('HEALTH_SERVICE_FATAL', f"Fatal error in health monitoring: {e}", e)
            
    async def _perform_maintenance(self):
        """Perform routine maintenance tasks"""
        try:
            # Clean up old logs (daily)
            current_hour = datetime.now().hour
            if current_hour == 2:  # 2 AM cleanup
                cleaned_files = self.logger.cleanup_old_logs(days_to_keep=30)
                if cleaned_files:
                    log_system_event('MAINTENANCE', f"Cleaned up {len(cleaned_files)} old log files")
                    
        except Exception as e:
            log_error('MAINTENANCE_ERROR', f"Maintenance task failed: {e}", e)
            
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            log_system_event('SIGNAL_RECEIVED', f"Received signal {signum}, initiating shutdown")
            asyncio.create_task(self.stop())
            
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
    def get_status(self) -> dict:
        """Get service status"""
        return {
            'running': self.running,
            'check_interval': self.check_interval,
            'task_done': self.task.done() if self.task else True,
            'uptime_seconds': (datetime.now() - self.health_monitor.start_time).total_seconds()
        }

# CLI entry point for running health service
async def main():
    """Main entry point for health monitoring service"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Health Monitoring Service")
    parser.add_argument(
        "--interval", 
        type=int, 
        default=60, 
        help="Health check interval in seconds (default: 60)"
    )
    parser.add_argument(
        "--once", 
        action="store_true", 
        help="Run health checks once and exit"
    )
    parser.add_argument(
        "--verbose", 
        action="store_true", 
        help="Enable verbose output"
    )
    
    args = parser.parse_args()
    
    if args.once:
        # Run health checks once
        log_system_event('HEALTH_CHECK_ONCE', "Running one-time health check")
        checks = await run_health_checks()
        
        print(f"\n=== Health Check Results ({datetime.now()}) ===")
        for check in checks:
            status_icon = "✅" if check.status == "healthy" else "⚠️" if check.status == "warning" else "❌"
            print(f"{status_icon} {check.name}: {check.message}")
            
        critical_count = len([c for c in checks if c.status == "critical"])
        if critical_count > 0:
            print(f"\n🚨 {critical_count} critical issues found!")
            exit(1)
        else:
            print(f"\n✅ System healthy ({len(checks)} checks passed)")
            exit(0)
    else:
        # Run continuous monitoring
        service = HealthService(check_interval=args.interval)
        
        try:
            await service.start()
            
            print(f"Health monitoring service started (interval: {args.interval}s)")
            print("Press Ctrl+C to stop...")
            
            # Keep the service running
            while service.running:
                await asyncio.sleep(1)
                
        except KeyboardInterrupt:
            print("\nShutdown requested...")
        finally:
            await service.stop()
            print("Health monitoring service stopped")

if __name__ == "__main__":
    asyncio.run(main())