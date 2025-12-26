#!/usr/bin/env python3
"""
Quick Test Runner - Fast development testing

Runs essential tests quickly for development workflow.

Usage:
    python quick_test.py                 # Run all quick tests
    python quick_test.py --unit          # Unit tests only
    python quick_test.py --integration   # Integration tests only
    python quick_test.py --telegram      # Telegram bot test only
"""

import os
import sys
import time
import argparse
import subprocess
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def run_quick_test(test_name: str, test_path: str, timeout: int = 30) -> bool:
    """Run a single test quickly"""
    print(f"🧪 {test_name}...", end=" ")
    
    try:
        result = subprocess.run(
            [sys.executable, test_path],
            cwd=project_root,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        if result.returncode == 0:
            print("✅")
            return True
        else:
            print("❌")
            if result.stderr:
                print(f"   Error: {result.stderr.split(chr(10))[0][:80]}...")
            return False
            
    except subprocess.TimeoutExpired:
        print("⏰")
        return False
    except Exception as e:
        print(f"💥 {e}")
        return False

def main():
    """Run quick tests"""
    parser = argparse.ArgumentParser(description='Quick test runner')
    parser.add_argument('--unit', action='store_true', help='Unit tests only')
    parser.add_argument('--integration', action='store_true', help='Integration tests only')
    parser.add_argument('--telegram', action='store_true', help='Telegram test only')
    
    args = parser.parse_args()
    
    print("🚀 Quick Test Suite")
    print("=" * 40)
    
    start_time = time.time()
    tests_run = 0
    tests_passed = 0
    
    # Define quick tests
    quick_tests = []
    
    if not args.integration and not args.telegram:
        # Unit tests (default)
        quick_tests.extend([
            ("QQE Strategy", "tests/unit/test_qqe_simple.py"),
            ("Ensemble Strategy", "tests/unit/test_ensemble.py"),
            ("Trailing Stops", "tests/unit/test_trailing_stops.py"),
        ])
    
    if args.integration or not (args.unit or args.telegram):
        # Integration tests
        quick_tests.extend([
            ("Data Collection", "tests/integration/test_collection.py"),
            ("Social Sentiment", "tests/integration/test_social_sentiment.py"),
        ])
    
    if args.telegram or not (args.unit or args.integration):
        # Telegram test
        quick_tests.append(("Telegram Bot", "tests/integration/test_telegram_bot.py"))
    
    # Run tests
    for test_name, test_path in quick_tests:
        if Path(test_path).exists():
            tests_run += 1
            if run_quick_test(test_name, test_path):
                tests_passed += 1
        else:
            print(f"⚠️  {test_name}: Test file not found")
    
    # Summary
    duration = time.time() - start_time
    print("\n" + "=" * 40)
    print(f"📊 Results: {tests_passed}/{tests_run} passed ({duration:.1f}s)")
    
    if tests_passed == tests_run:
        print("🎉 All quick tests passed!")
        sys.exit(0)
    else:
        print(f"💥 {tests_run - tests_passed} test(s) failed")
        sys.exit(1)

if __name__ == "__main__":
    main()