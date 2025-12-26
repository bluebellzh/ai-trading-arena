#!/usr/bin/env python3
"""
Comprehensive Test Runner for Trading Bot

Runs all tests in organized categories with proper reporting.

Usage:
    python run_tests.py                  # Run all tests
    python run_tests.py --unit           # Run only unit tests
    python run_tests.py --integration    # Run only integration tests
    python run_tests.py --performance    # Run only performance tests
    python run_tests.py --quick          # Run quick tests only
    python run_tests.py --verbose        # Verbose output
"""

import os
import sys
import time
import argparse
import subprocess
from pathlib import Path
from typing import List, Dict, Tuple

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

class TestRunner:
    """Comprehensive test runner for the trading bot"""
    
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.results = []
        self.start_time = time.time()
        
    def run_test(self, test_file: Path, timeout: int = 120) -> Tuple[bool, str, float]:
        """Run a single test file and return results"""
        print(f"\n🧪 Running: {test_file.name}")
        
        start_time = time.time()
        try:
            result = subprocess.run(
                [sys.executable, str(test_file)],
                cwd=project_root,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            duration = time.time() - start_time
            
            if result.returncode == 0:
                print(f"   ✅ PASSED ({duration:.1f}s)")
                if self.verbose and result.stdout:
                    print(f"   📝 Output: {result.stdout[:200]}...")
                return True, result.stdout, duration
            else:
                print(f"   ❌ FAILED ({duration:.1f}s)")
                if result.stderr:
                    print(f"   🚨 Error: {result.stderr[:200]}...")
                return False, result.stderr, duration
                
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            print(f"   ⏰ TIMEOUT after {timeout}s")
            return False, f"Test timed out after {timeout}s", duration
        except Exception as e:
            duration = time.time() - start_time
            print(f"   💥 ERROR: {e}")
            return False, str(e), duration
            
    def run_test_category(self, category: str, test_files: List[Path], timeout: int = 120) -> Dict:
        """Run all tests in a category"""
        print(f"\n{'='*60}")
        print(f"🎯 Running {category.upper()} Tests")
        print(f"{'='*60}")
        
        category_results = {
            'category': category,
            'total': len(test_files),
            'passed': 0,
            'failed': 0,
            'errors': [],
            'duration': 0
        }
        
        category_start = time.time()
        
        for test_file in test_files:
            success, output, duration = self.run_test(test_file, timeout)
            
            if success:
                category_results['passed'] += 1
            else:
                category_results['failed'] += 1
                category_results['errors'].append({
                    'test': test_file.name,
                    'error': output
                })
                
        category_results['duration'] = time.time() - category_start
        
        # Summary for category
        print(f"\n📊 {category.upper()} Summary:")
        print(f"   Total: {category_results['total']}")
        print(f"   Passed: {category_results['passed']} ✅")
        print(f"   Failed: {category_results['failed']} ❌")
        print(f"   Duration: {category_results['duration']:.1f}s")
        
        self.results.append(category_results)
        return category_results
        
    def run_all_tests(self, categories: List[str] = None, quick: bool = False):
        """Run all specified test categories"""
        print("🚀 Starting Trading Bot Test Suite")
        print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Define test categories and their files
        test_categories = {
            'unit': {
                'files': list(Path('tests/unit').glob('test_*.py')),
                'timeout': 60,
                'description': 'Fast unit tests for individual components'
            },
            'integration': {
                'files': list(Path('tests/integration').glob('test_*.py')),
                'timeout': 180,
                'description': 'Integration tests with external services'
            },
            'performance': {
                'files': list(Path('tests/performance').glob('test_*.py')),
                'timeout': 300,
                'description': 'Performance and strategy backtesting'
            }
        }
        
        # Filter categories if specified
        if categories:
            test_categories = {k: v for k, v in test_categories.items() if k in categories}
            
        # Skip performance tests in quick mode
        if quick and 'performance' in test_categories:
            del test_categories['performance']
            
        # Run each category
        for category, config in test_categories.items():
            if not config['files']:
                print(f"\n⚠️  No {category} tests found")
                continue
                
            print(f"\n📋 {config['description']}")
            self.run_test_category(category, config['files'], config['timeout'])
            
    def print_final_summary(self):
        """Print comprehensive test summary"""
        total_duration = time.time() - self.start_time
        
        print(f"\n{'='*60}")
        print("🏁 FINAL TEST SUMMARY")
        print(f"{'='*60}")
        
        total_tests = sum(r['total'] for r in self.results)
        total_passed = sum(r['passed'] for r in self.results)
        total_failed = sum(r['failed'] for r in self.results)
        
        print(f"\n📊 Overall Results:")
        print(f"   Total Tests: {total_tests}")
        print(f"   Passed: {total_passed} ✅ ({total_passed/total_tests*100:.1f}%)")
        print(f"   Failed: {total_failed} ❌ ({total_failed/total_tests*100:.1f}%)")
        print(f"   Duration: {total_duration:.1f}s")
        
        # Category breakdown
        print(f"\n📋 By Category:")
        for result in self.results:
            status = "✅" if result['failed'] == 0 else "❌"
            print(f"   {result['category'].upper()}: {result['passed']}/{result['total']} {status}")
            
        # Show failures
        if total_failed > 0:
            print(f"\n🚨 Failed Tests:")
            for result in self.results:
                for error in result['errors']:
                    print(f"   ❌ {error['test']}")
                    if self.verbose:
                        print(f"      Error: {error['error'][:100]}...")
                        
        # Environment info
        print(f"\n🔧 Environment:")
        print(f"   Python: {sys.version.split()[0]}")
        print(f"   Platform: {sys.platform}")
        print(f"   Working Dir: {os.getcwd()}")
        
        # Exit code
        exit_code = 0 if total_failed == 0 else 1
        
        if exit_code == 0:
            print(f"\n🎉 All tests passed! 🎉")
        else:
            print(f"\n💥 {total_failed} test(s) failed")
            
        return exit_code

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Run trading bot tests')
    parser.add_argument('--unit', action='store_true', help='Run only unit tests')
    parser.add_argument('--integration', action='store_true', help='Run only integration tests')
    parser.add_argument('--performance', action='store_true', help='Run only performance tests')
    parser.add_argument('--quick', action='store_true', help='Run quick tests only (skip performance)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    # Determine which categories to run
    categories = []
    if args.unit:
        categories.append('unit')
    if args.integration:
        categories.append('integration')
    if args.performance:
        categories.append('performance')
        
    # If no specific categories, run all
    if not categories:
        categories = ['unit', 'integration', 'performance']
        
    # Create and run test runner
    runner = TestRunner(verbose=args.verbose)
    runner.run_all_tests(categories=categories, quick=args.quick)
    exit_code = runner.print_final_summary()
    
    sys.exit(exit_code)

if __name__ == "__main__":
    main()