#!/usr/bin/env python3
import sys
import subprocess
import webbrowser
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

print("🚀 Starting Trading Bot Web Dashboard...")
print("=" * 50)
print()
print("Dashboard will be available at: http://localhost:8000")
print("Press Ctrl+C to stop the server")
print()

# Start the FastAPI server
try:
    # Open browser after a short delay
    def open_browser():
        time.sleep(2)
        webbrowser.open('http://localhost:8000')
    
    import threading
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Run the server
    subprocess.run([
        sys.executable, "-m", "uvicorn", 
        "src.web_dashboard.app:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload"
    ])
except KeyboardInterrupt:
    print("\n\nDashboard stopped.")