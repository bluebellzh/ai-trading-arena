#!/usr/bin/env python3
"""
Backup Service Launcher

This script manages the automated backup system for the trading bot.
It can create one-time backups or run as a continuous service.

Usage:
    python start_backup_service.py --service          # Continuous backup service
    python start_backup_service.py --database         # One-time database backup
    python start_backup_service.py --logs             # One-time logs backup
    python start_backup_service.py --full             # One-time full backup
    python start_backup_service.py --cleanup          # Clean up old backups
    python start_backup_service.py --status           # Show backup status
    python start_backup_service.py --restore FILE     # Restore from backup
"""

import asyncio
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.monitoring.backup_service import main

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBackup service stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"Backup service failed: {e}")
        sys.exit(1)