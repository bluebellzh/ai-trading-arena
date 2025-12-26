import os
import shutil
import sqlite3
import gzip
import tarfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import json
import asyncio
from concurrent.futures import ThreadPoolExecutor

from .enhanced_logger import get_enhanced_logger, log_system_event, log_error, log_performance

class BackupManager:
    """Automated backup system for database, logs, and configuration"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.logger = get_enhanced_logger()
        
        # Default configuration
        self.config = {
            'backup_dir': 'backups',
            'database_path': 'data/trading_bot.db',
            'logs_dir': 'logs',
            'config_files': ['config.py', '.env', 'CLAUDE.md'],
            'retention_days': {
                'daily': 7,
                'weekly': 4,
                'monthly': 12
            },
            'compression': True,
            'backup_schedule': {
                'database_hours': [0, 6, 12, 18],  # Every 6 hours
                'logs_hours': [1],  # Daily at 1 AM
                'full_hours': [2]  # Full backup daily at 2 AM
            },
            'max_backup_size_mb': 1000  # Maximum total backup size
        }
        
        # Override with provided config
        if config:
            self.config.update(config)
            
        # Ensure backup directory exists
        self.backup_dir = Path(self.config['backup_dir'])
        self.backup_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        (self.backup_dir / 'database').mkdir(exist_ok=True)
        (self.backup_dir / 'logs').mkdir(exist_ok=True)
        (self.backup_dir / 'full').mkdir(exist_ok=True)
        
        self.executor = ThreadPoolExecutor(max_workers=2)
        
    async def create_database_backup(self, include_metadata: bool = True) -> Optional[Path]:
        """Create database backup with optional metadata"""
        try:
            db_path = Path(self.config['database_path'])
            if not db_path.exists():
                log_error('BACKUP_DB_NOT_FOUND', f"Database not found: {db_path}")
                return None
                
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"trading_bot_{timestamp}.db"
            
            if self.config['compression']:
                backup_filename += '.gz'
                
            backup_path = self.backup_dir / 'database' / backup_filename
            
            # Perform backup in thread pool to avoid blocking
            backup_path = await asyncio.get_event_loop().run_in_executor(
                self.executor, 
                self._backup_database_sync, 
                db_path, 
                backup_path, 
                include_metadata
            )
            
            if backup_path:
                file_size_mb = backup_path.stat().st_size / (1024 * 1024)
                log_system_event(
                    'DATABASE_BACKUP_CREATED', 
                    f"Database backup created: {backup_path.name} ({file_size_mb:.1f} MB)"
                )
                log_performance('backup.database_size_mb', file_size_mb)
                
            return backup_path
            
        except Exception as e:
            log_error('DATABASE_BACKUP_ERROR', f"Database backup failed: {e}", e)
            return None
            
    def _backup_database_sync(self, db_path: Path, backup_path: Path, include_metadata: bool) -> Optional[Path]:
        """Synchronous database backup operation"""
        try:
            # Create a consistent backup using SQLite backup API
            source_conn = sqlite3.connect(str(db_path))
            
            if self.config['compression']:
                # Create temporary file for backup, then compress
                temp_backup = backup_path.with_suffix('')
                backup_conn = sqlite3.connect(str(temp_backup))
                source_conn.backup(backup_conn)
                backup_conn.close()
                
                # Compress the backup
                with open(temp_backup, 'rb') as f_in:
                    with gzip.open(backup_path, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                        
                # Remove temporary file
                temp_backup.unlink()
            else:
                backup_conn = sqlite3.connect(str(backup_path))
                source_conn.backup(backup_conn)
                backup_conn.close()
                
            source_conn.close()
            
            # Add metadata if requested
            if include_metadata:
                self._add_backup_metadata(backup_path)
                
            return backup_path
            
        except Exception as e:
            log_error('DATABASE_BACKUP_SYNC_ERROR', f"Sync database backup failed: {e}", e)
            return None
            
    async def create_logs_backup(self) -> Optional[Path]:
        """Create compressed archive of log files"""
        try:
            logs_dir = Path(self.config['logs_dir'])
            if not logs_dir.exists() or not any(logs_dir.glob('*.log')):
                log_system_event('BACKUP_NO_LOGS', "No log files found to backup")
                return None
                
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"logs_{timestamp}.tar.gz"
            backup_path = self.backup_dir / 'logs' / backup_filename
            
            # Create logs backup in thread pool
            backup_path = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                self._backup_logs_sync,
                logs_dir,
                backup_path
            )
            
            if backup_path:
                file_size_mb = backup_path.stat().st_size / (1024 * 1024)
                log_system_event(
                    'LOGS_BACKUP_CREATED',
                    f"Logs backup created: {backup_path.name} ({file_size_mb:.1f} MB)"
                )
                log_performance('backup.logs_size_mb', file_size_mb)
                
            return backup_path
            
        except Exception as e:
            log_error('LOGS_BACKUP_ERROR', f"Logs backup failed: {e}", e)
            return None
            
    def _backup_logs_sync(self, logs_dir: Path, backup_path: Path) -> Optional[Path]:
        """Synchronous logs backup operation"""
        try:
            with tarfile.open(backup_path, 'w:gz') as tar:
                for log_file in logs_dir.glob('*.log*'):
                    tar.add(log_file, arcname=log_file.name)
                    
            return backup_path
            
        except Exception as e:
            log_error('LOGS_BACKUP_SYNC_ERROR', f"Sync logs backup failed: {e}", e)
            return None
            
    async def create_full_backup(self) -> Optional[Path]:
        """Create full system backup including database, logs, and config"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"full_backup_{timestamp}.tar.gz"
            backup_path = self.backup_dir / 'full' / backup_filename
            
            # Create full backup in thread pool
            backup_path = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                self._create_full_backup_sync,
                backup_path
            )
            
            if backup_path:
                file_size_mb = backup_path.stat().st_size / (1024 * 1024)
                log_system_event(
                    'FULL_BACKUP_CREATED',
                    f"Full backup created: {backup_path.name} ({file_size_mb:.1f} MB)"
                )
                log_performance('backup.full_size_mb', file_size_mb)
                
            return backup_path
            
        except Exception as e:
            log_error('FULL_BACKUP_ERROR', f"Full backup failed: {e}", e)
            return None
            
    def _create_full_backup_sync(self, backup_path: Path) -> Optional[Path]:
        """Synchronous full backup operation"""
        try:
            with tarfile.open(backup_path, 'w:gz') as tar:
                # Add database
                db_path = Path(self.config['database_path'])
                if db_path.exists():
                    tar.add(db_path, arcname=f"data/{db_path.name}")
                    
                # Add logs
                logs_dir = Path(self.config['logs_dir'])
                if logs_dir.exists():
                    for log_file in logs_dir.glob('*.log'):
                        tar.add(log_file, arcname=f"logs/{log_file.name}")
                        
                # Add config files
                for config_file in self.config['config_files']:
                    config_path = Path(config_file)
                    if config_path.exists():
                        tar.add(config_path, arcname=config_file)
                        
                # Add backup metadata
                metadata = self._generate_backup_metadata()
                metadata_path = Path('backup_metadata.json')
                with open(metadata_path, 'w') as f:
                    json.dump(metadata, f, indent=2, default=str)
                tar.add(metadata_path, arcname='backup_metadata.json')
                metadata_path.unlink()  # Clean up temp file
                
            return backup_path
            
        except Exception as e:
            log_error('FULL_BACKUP_SYNC_ERROR', f"Sync full backup failed: {e}", e)
            return None
            
    def _add_backup_metadata(self, backup_path: Path):
        """Add metadata file alongside backup"""
        try:
            metadata = self._generate_backup_metadata()
            metadata_path = backup_path.with_suffix('.json')
            
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2, default=str)
                
        except Exception as e:
            log_error('BACKUP_METADATA_ERROR', f"Failed to create backup metadata: {e}", e)
            
    def _generate_backup_metadata(self) -> Dict[str, Any]:
        """Generate backup metadata"""
        try:
            db_path = Path(self.config['database_path'])
            
            metadata = {
                'backup_time': datetime.now().isoformat(),
                'backup_type': 'automated',
                'database_size_bytes': db_path.stat().st_size if db_path.exists() else 0,
                'configuration': self.config.copy()
            }
            
            # Add database statistics if available
            if db_path.exists():
                try:
                    conn = sqlite3.connect(str(db_path))
                    cursor = conn.cursor()
                    
                    # Get table counts
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    tables = cursor.fetchall()
                    
                    table_stats = {}
                    for (table_name,) in tables:
                        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                        count = cursor.fetchone()[0]
                        table_stats[table_name] = count
                        
                    metadata['database_stats'] = table_stats
                    conn.close()
                    
                except Exception:
                    pass  # Continue without database stats
                    
            return metadata
            
        except Exception as e:
            log_error('METADATA_GENERATION_ERROR', f"Failed to generate metadata: {e}", e)
            return {'backup_time': datetime.now().isoformat(), 'error': str(e)}
            
    async def cleanup_old_backups(self) -> Dict[str, int]:
        """Clean up old backups based on retention policy"""
        try:
            cleanup_stats = {'database': 0, 'logs': 0, 'full': 0}
            
            # Clean database backups
            cleanup_stats['database'] = await self._cleanup_backup_type(
                'database', 
                self.config['retention_days']['daily']
            )
            
            # Clean log backups
            cleanup_stats['logs'] = await self._cleanup_backup_type(
                'logs', 
                self.config['retention_days']['daily']
            )
            
            # Clean full backups
            cleanup_stats['full'] = await self._cleanup_backup_type(
                'full', 
                self.config['retention_days']['weekly']
            )
            
            # Check total backup size and clean if needed
            await self._enforce_size_limit()
            
            total_cleaned = sum(cleanup_stats.values())
            if total_cleaned > 0:
                log_system_event(
                    'BACKUP_CLEANUP',
                    f"Cleaned {total_cleaned} old backups: {cleanup_stats}"
                )
                
            return cleanup_stats
            
        except Exception as e:
            log_error('BACKUP_CLEANUP_ERROR', f"Backup cleanup failed: {e}", e)
            return {'error': str(e)}
            
    async def _cleanup_backup_type(self, backup_type: str, retention_days: int) -> int:
        """Clean up specific type of backups"""
        try:
            backup_subdir = self.backup_dir / backup_type
            if not backup_subdir.exists():
                return 0
                
            cutoff_time = datetime.now() - timedelta(days=retention_days)
            cleaned_count = 0
            
            for backup_file in backup_subdir.iterdir():
                if backup_file.is_file():
                    file_time = datetime.fromtimestamp(backup_file.stat().st_mtime)
                    if file_time < cutoff_time:
                        backup_file.unlink()
                        cleaned_count += 1
                        
                        # Also remove metadata file if exists
                        metadata_file = backup_file.with_suffix('.json')
                        if metadata_file.exists():
                            metadata_file.unlink()
                            
            return cleaned_count
            
        except Exception as e:
            log_error('BACKUP_TYPE_CLEANUP_ERROR', f"Failed to cleanup {backup_type} backups: {e}", e)
            return 0
            
    async def _enforce_size_limit(self):
        """Enforce maximum backup size limit"""
        try:
            total_size = 0
            all_backups = []
            
            # Collect all backup files with their sizes and timestamps
            for backup_type in ['database', 'logs', 'full']:
                backup_subdir = self.backup_dir / backup_type
                if backup_subdir.exists():
                    for backup_file in backup_subdir.iterdir():
                        if backup_file.is_file() and not backup_file.suffix == '.json':
                            stat = backup_file.stat()
                            total_size += stat.st_size
                            all_backups.append({
                                'path': backup_file,
                                'size': stat.st_size,
                                'mtime': stat.st_mtime
                            })
                            
            total_size_mb = total_size / (1024 * 1024)
            max_size_mb = self.config['max_backup_size_mb']
            
            if total_size_mb > max_size_mb:
                # Sort by modification time (oldest first)
                all_backups.sort(key=lambda x: x['mtime'])
                
                removed_count = 0
                removed_size = 0
                
                # Remove oldest backups until under limit
                for backup in all_backups:
                    if total_size_mb - (removed_size / (1024 * 1024)) <= max_size_mb:
                        break
                        
                    backup['path'].unlink()
                    removed_size += backup['size']
                    removed_count += 1
                    
                    # Also remove metadata file if exists
                    metadata_file = backup['path'].with_suffix('.json')
                    if metadata_file.exists():
                        metadata_file.unlink()
                        
                if removed_count > 0:
                    log_system_event(
                        'BACKUP_SIZE_ENFORCEMENT',
                        f"Removed {removed_count} old backups ({removed_size/(1024*1024):.1f} MB) to enforce size limit"
                    )
                    
        except Exception as e:
            log_error('BACKUP_SIZE_LIMIT_ERROR', f"Failed to enforce backup size limit: {e}", e)
            
    def get_backup_status(self) -> Dict[str, Any]:
        """Get backup system status and statistics"""
        try:
            status = {
                'backup_directory': str(self.backup_dir),
                'configuration': self.config,
                'statistics': {}
            }
            
            # Collect statistics for each backup type
            for backup_type in ['database', 'logs', 'full']:
                backup_subdir = self.backup_dir / backup_type
                if backup_subdir.exists():
                    files = list(backup_subdir.glob('*'))
                    backup_files = [f for f in files if not f.suffix == '.json']
                    
                    if backup_files:
                        total_size = sum(f.stat().st_size for f in backup_files)
                        latest_backup = max(backup_files, key=lambda f: f.stat().st_mtime)
                        latest_time = datetime.fromtimestamp(latest_backup.stat().st_mtime)
                        
                        status['statistics'][backup_type] = {
                            'count': len(backup_files),
                            'total_size_mb': total_size / (1024 * 1024),
                            'latest_backup': latest_backup.name,
                            'latest_time': latest_time.isoformat(),
                            'age_hours': (datetime.now() - latest_time).total_seconds() / 3600
                        }
                    else:
                        status['statistics'][backup_type] = {
                            'count': 0,
                            'total_size_mb': 0,
                            'latest_backup': None,
                            'latest_time': None,
                            'age_hours': None
                        }
                        
            # Calculate total statistics
            total_backups = sum(stats['count'] for stats in status['statistics'].values())
            total_size_mb = sum(stats['total_size_mb'] for stats in status['statistics'].values())
            
            status['total_backups'] = total_backups
            status['total_size_mb'] = total_size_mb
            status['size_limit_mb'] = self.config['max_backup_size_mb']
            status['size_utilization_percent'] = (total_size_mb / self.config['max_backup_size_mb']) * 100
            
            return status
            
        except Exception as e:
            log_error('BACKUP_STATUS_ERROR', f"Failed to get backup status: {e}", e)
            return {'error': str(e)}
            
    async def restore_database(self, backup_file: str) -> bool:
        """Restore database from backup"""
        try:
            backup_path = self.backup_dir / 'database' / backup_file
            if not backup_path.exists():
                # Try full backup directory
                backup_path = self.backup_dir / 'full' / backup_file
                if not backup_path.exists():
                    log_error('RESTORE_FILE_NOT_FOUND', f"Backup file not found: {backup_file}")
                    return False
                    
            db_path = Path(self.config['database_path'])
            
            # Create backup of current database
            if db_path.exists():
                backup_current = db_path.with_suffix(f'.backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db')
                shutil.copy2(db_path, backup_current)
                log_system_event('DATABASE_CURRENT_BACKED_UP', f"Current database backed up to {backup_current}")
                
            # Restore from backup
            if backup_path.suffix == '.gz':
                # Decompress and restore
                with gzip.open(backup_path, 'rb') as f_in:
                    with open(db_path, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
            else:
                # Direct copy
                shutil.copy2(backup_path, db_path)
                
            log_system_event('DATABASE_RESTORED', f"Database restored from {backup_file}")
            return True
            
        except Exception as e:
            log_error('DATABASE_RESTORE_ERROR', f"Database restore failed: {e}", e)
            return False

# Global backup manager instance
_backup_manager = None

def get_backup_manager() -> BackupManager:
    """Get global backup manager instance"""
    global _backup_manager
    if _backup_manager is None:
        _backup_manager = BackupManager()
    return _backup_manager

# Convenience functions
async def create_database_backup() -> Optional[Path]:
    """Create database backup"""
    return await get_backup_manager().create_database_backup()

async def create_logs_backup() -> Optional[Path]:
    """Create logs backup"""
    return await get_backup_manager().create_logs_backup()

async def create_full_backup() -> Optional[Path]:
    """Create full system backup"""
    return await get_backup_manager().create_full_backup()

async def cleanup_old_backups() -> Dict[str, int]:
    """Clean up old backups"""
    return await get_backup_manager().cleanup_old_backups()

def get_backup_status() -> Dict[str, Any]:
    """Get backup system status"""
    return get_backup_manager().get_backup_status()