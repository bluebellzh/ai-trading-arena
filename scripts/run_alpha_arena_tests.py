#!/usr/bin/env python3
"""
Run all Alpha Arena tests
"""

import sys
import subprocess
from pathlib import Path


def run_test(test_file, description):
    """Run a single test file"""
    print(f"\n{'='*70}")
    print(f"Running: {description}")
    print(f"{'='*70}")

    try:
        result = subprocess.run(
            [sys.executable, str(test_file)],
            capture_output=False,
            text=True,
            cwd=Path(__file__).parent
        )

        if result.returncode == 0:
            print(f"✅ {description}: PASSED")
            return True
        else:
            print(f"❌ {description}: FAILED")
            return False

    except Exception as e:
        print(f"❌ {description}: ERROR - {e}")
        return False


def main():
    print("\n" + "="*70)
    print(" "*20 + "ALPHA ARENA TEST SUITE")
    print("="*70)

    test_dir = Path(__file__).parent / "src" / "alpha_arena" / "tests"

    tests = [
        (test_dir / "test_ai_agent.py", "AI Agent Base Class Tests"),
        (test_dir / "test_database.py", "Database Operations Tests"),
        (test_dir / "test_dashboard.py", "Dashboard API Tests"),
        (test_dir / "test_market_feed.py", "Market Data Feed Tests (requires internet)"),
    ]

    results = []

    for test_file, description in tests:
        if not test_file.exists():
            print(f"⚠️  Test file not found: {test_file}")
            results.append(False)
            continue

        success = run_test(test_file, description)
        results.append(success)

    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    passed = sum(results)
    total = len(results)

    for i, (test_file, description) in enumerate(tests):
        status = "✅ PASS" if results[i] else "❌ FAIL"
        print(f"{status}  {description}")

    print(f"\nResults: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All tests passed!")
        print("="*70)
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        print("="*70)
        return 1


if __name__ == "__main__":
    sys.exit(main())
