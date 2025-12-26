#!/usr/bin/env python3
"""
Health Monitoring Service Launcher

This script starts the health monitoring service for the trading bot.
It can run health checks once or continuously monitor the system.

Usage:
    python start_health_monitor.py                 # Continuous monitoring (60s interval)
    python start_health_monitor.py --interval 30   # Custom interval
    python start_health_monitor.py --once          # One-time health check
    python start_health_monitor.py --verbose       # Verbose output
"""

import asyncio
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.monitoring.health_service import main

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nHealth monitoring stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"Health monitoring failed: {e}")
        sys.exit(1)