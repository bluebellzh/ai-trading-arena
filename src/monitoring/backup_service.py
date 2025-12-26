import asyncio
import signal
from datetime import datetime, time
from typing import Optional

from .backup_manager import get_backup_manager
from .enhanced_logger import get_enhanced_logger, log_system_event, log_error

class BackupService:
    """Automated backup service with scheduled operations"""
    
    def __init__(self):
        self.logger = get_enhanced_logger()
        self.backup_manager = get_backup_manager()
        self.running = False
        self.task: Optional[asyncio.Task] = None
        
    async def start(self):
        """Start the backup service"""
        if self.running:
            log_system_event('BACKUP_SERVICE', "Backup service already running")
            return
            
        self.running = True
        log_system_event('BACKUP_SERVICE_START', "Starting automated backup service")
        
        # Start background backup task
        self.task = asyncio.create_task(self._backup_loop())
        
        # Setup signal handlers for graceful shutdown
        self._setup_signal_handlers()
        
    async def stop(self):
        """Stop the backup service"""
        if not self.running:
            return
            
        log_system_event('BACKUP_SERVICE_STOP', "Stopping backup service")
        self.running = False
        
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
                
        log_system_event('BACKUP_SERVICE_STOPPED', "Backup service stopped")
        
    async def _backup_loop(self):
        """Main backup scheduling loop"""
        try:
            last_database_backup = None
            last_logs_backup = None
            last_full_backup = None
            last_cleanup = None
            
            while self.running:
                try:
                    current_time = datetime.now()
                    current_hour = current_time.hour
                    
                    # Database backup (every 6 hours)
                    if (current_hour in self.backup_manager.config['backup_schedule']['database_hours'] and
                        (last_database_backup is None or 
                         (current_time - last_database_backup).total_seconds() > 3600)):
                        
                        log_system_event('SCHEDULED_DATABASE_BACKUP', "Starting scheduled database backup")
                        backup_path = await self.backup_manager.create_database_backup()
                        if backup_path:
                            last_database_backup = current_time
                            
                    # Logs backup (daily)
                    if (current_hour in self.backup_manager.config['backup_schedule']['logs_hours'] and
                        (last_logs_backup is None or 
                         (current_time - last_logs_backup).total_seconds() > 20 * 3600)):  # 20+ hours
                        
                        log_system_event('SCHEDULED_LOGS_BACKUP', "Starting scheduled logs backup")
                        backup_path = await self.backup_manager.create_logs_backup()
                        if backup_path:
                            last_logs_backup = current_time
                            
                    # Full backup (daily)
                    if (current_hour in self.backup_manager.config['backup_schedule']['full_hours'] and
                        (last_full_backup is None or 
                         (current_time - last_full_backup).total_seconds() > 20 * 3600)):  # 20+ hours
                        
                        log_system_event('SCHEDULED_FULL_BACKUP', "Starting scheduled full backup")
                        backup_path = await self.backup_manager.create_full_backup()
                        if backup_path:
                            last_full_backup = current_time
                            
                    # Cleanup old backups (daily)
                    if (current_hour == 3 and  # 3 AM cleanup
                        (last_cleanup is None or 
                         (current_time - last_cleanup).total_seconds() > 20 * 3600)):  # 20+ hours
                        
                        log_system_event('SCHEDULED_CLEANUP', "Starting scheduled backup cleanup")
                        cleanup_stats = await self.backup_manager.cleanup_old_backups()
                        if 'error' not in cleanup_stats:
                            last_cleanup = current_time
                            
                except Exception as e:
                    log_error('BACKUP_LOOP_ERROR', f"Backup loop error: {e}", e)
                    
                # Wait 1 hour before next check
                await asyncio.sleep(3600)  # Check every hour
                
        except asyncio.CancelledError:
            log_system_event('BACKUP_SERVICE_CANCELLED', "Backup service loop cancelled")
            raise
        except Exception as e:
            log_error('BACKUP_SERVICE_FATAL', f"Fatal error in backup service: {e}", e)
            
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            log_system_event('BACKUP_SIGNAL_RECEIVED', f"Received signal {signum}, initiating shutdown")
            asyncio.create_task(self.stop())
            
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
    def get_status(self) -> dict:
        """Get backup service status"""
        return {
            'running': self.running,
            'task_done': self.task.done() if self.task else True,
            'backup_manager_status': self.backup_manager.get_backup_status()
        }

# CLI entry point for backup service
async def main():
    """Main entry point for backup service"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Automated Backup Service")
    parser.add_argument(
        "--database", 
        action="store_true", 
        help="Create database backup and exit"
    )
    parser.add_argument(
        "--logs", 
        action="store_true", 
        help="Create logs backup and exit"
    )
    parser.add_argument(
        "--full", 
        action="store_true", 
        help="Create full backup and exit"
    )
    parser.add_argument(
        "--cleanup", 
        action="store_true", 
        help="Clean up old backups and exit"
    )
    parser.add_argument(
        "--status", 
        action="store_true", 
        help="Show backup status and exit"
    )
    parser.add_argument(
        "--restore", 
        type=str, 
        help="Restore database from backup file"
    )
    parser.add_argument(
        "--service", 
        action="store_true", 
        help="Run as continuous backup service"
    )
    
    args = parser.parse_args()
    
    backup_manager = get_backup_manager()
    
    # One-time operations
    if args.database:
        print("Creating database backup...")
        backup_path = await backup_manager.create_database_backup()
        if backup_path:
            print(f"✅ Database backup created: {backup_path}")
        else:
            print("❌ Database backup failed")
            exit(1)
        return
        
    if args.logs:
        print("Creating logs backup...")
        backup_path = await backup_manager.create_logs_backup()
        if backup_path:
            print(f"✅ Logs backup created: {backup_path}")
        else:
            print("❌ Logs backup failed")
            exit(1)
        return
        
    if args.full:
        print("Creating full backup...")
        backup_path = await backup_manager.create_full_backup()
        if backup_path:
            print(f"✅ Full backup created: {backup_path}")
        else:
            print("❌ Full backup failed")
            exit(1)
        return
        
    if args.cleanup:
        print("Cleaning up old backups...")
        cleanup_stats = await backup_manager.cleanup_old_backups()
        if 'error' in cleanup_stats:
            print(f"❌ Cleanup failed: {cleanup_stats['error']}")
            exit(1)
        else:
            total_cleaned = sum(cleanup_stats.values())
            print(f"✅ Cleaned up {total_cleaned} old backups: {cleanup_stats}")
        return
        
    if args.status:
        print("Backup system status:")
        status = backup_manager.get_backup_status()
        
        print(f"\n📁 Backup Directory: {status['backup_directory']}")
        print(f"💾 Total Backups: {status['total_backups']}")
        print(f"📊 Total Size: {status['total_size_mb']:.1f} MB")
        print(f"🎯 Size Limit: {status['size_limit_mb']} MB ({status['size_utilization_percent']:.1f}% used)")
        
        for backup_type, stats in status['statistics'].items():
            print(f"\n{backup_type.upper()} Backups:")
            print(f"  Count: {stats['count']}")
            print(f"  Size: {stats['total_size_mb']:.1f} MB")
            if stats['latest_backup']:
                print(f"  Latest: {stats['latest_backup']} ({stats['age_hours']:.1f}h ago)")
            else:
                print(f"  Latest: None")
        return
        
    if args.restore:
        print(f"Restoring database from {args.restore}...")
        success = await backup_manager.restore_database(args.restore)
        if success:
            print("✅ Database restored successfully")
        else:
            print("❌ Database restore failed")
            exit(1)
        return
        
    if args.service:
        # Run as continuous service
        service = BackupService()
        
        try:
            await service.start()
            
            print("Backup service started")
            print("Press Ctrl+C to stop...")
            
            # Keep the service running
            while service.running:
                await asyncio.sleep(1)
                
        except KeyboardInterrupt:
            print("\nShutdown requested...")
        finally:
            await service.stop()
            print("Backup service stopped")
    else:
        parser.print_help()

if __name__ == "__main__":
    asyncio.run(main())