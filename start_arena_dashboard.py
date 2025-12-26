#!/usr/bin/env python3
"""
Start Alpha Arena Dashboard Server

Run this in a separate terminal while the competition is running.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from src.alpha_arena.dashboard.arena_app import app


if __name__ == "__main__":
    print("\n" + "="*60)
    print("  🎮 Starting Alpha Arena Dashboard")
    print("="*60)
    print("\n📊 Dashboard URL: http://localhost:8001")
    print("🔌 WebSocket: ws://localhost:8001/ws")
    print("\nPress Ctrl+C to stop\n")

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )
