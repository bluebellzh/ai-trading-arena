#!/usr/bin/env python3
"""
Test Health Monitoring System

This script tests the health monitoring functionality to ensure
it's working correctly before deployment.
"""

import asyncio
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.monitoring.health_monitor import run_health_checks, get_system_metrics, get_health_summary
from src.monitoring.enhanced_logger import get_enhanced_logger, log_system_event

async def test_health_monitoring():
    """Test health monitoring functionality"""
    print("🔍 Testing Health Monitoring System...")
    
    try:
        # Test 1: Enhanced Logger
        print("\n1. Testing Enhanced Logger...")
        logger = get_enhanced_logger()
        log_system_event('TEST_EVENT', 'Health monitoring system test started')
        print("   ✅ Enhanced logger working")
        
        # Test 2: System Metrics
        print("\n2. Testing System Metrics...")
        metrics = get_system_metrics()
        print(f"   📊 CPU: {metrics.cpu_percent:.1f}%")
        print(f"   💾 Memory: {metrics.memory_percent:.1f}%")
        print(f"   💿 Disk: {metrics.disk_percent:.1f}%")
        print(f"   ⏱️ Uptime: {metrics.uptime_seconds/3600:.1f} hours")
        print(f"   📁 DB Size: {metrics.database_size_mb:.1f} MB")
        print(f"   📝 Log Size: {metrics.log_size_mb:.1f} MB")
        print(f"   💼 Active Trades: {metrics.active_trades}")
        print("   ✅ System metrics working")
        
        # Test 3: Health Checks
        print("\n3. Testing Health Checks...")
        checks = await run_health_checks()
        
        healthy_count = 0
        warning_count = 0
        critical_count = 0
        
        for check in checks:
            if check.status == "healthy":
                healthy_count += 1
                status_icon = "✅"
            elif check.status == "warning":
                warning_count += 1
                status_icon = "⚠️"
            else:
                critical_count += 1
                status_icon = "❌"
                
            print(f"   {status_icon} {check.name}: {check.message}")
            
        print(f"\n   📈 Summary: {healthy_count} healthy, {warning_count} warnings, {critical_count} critical")
        
        # Test 4: Health Summary
        print("\n4. Testing Health Summary...")
        summary = get_health_summary()
        if 'error' in summary:
            print(f"   ❌ Health summary error: {summary['error']}")
        else:
            print(f"   ✅ Health summary generated with {len(summary.get('recent_checks', []))} recent checks")
            
        # Test 5: Integration Test
        print("\n5. Testing Telegram Integration...")
        try:
            from src.telegram_bot.notifier import notify_error
            # Don't actually send notification, just test import
            print("   ✅ Telegram integration available")
        except Exception as e:
            print(f"   ⚠️ Telegram integration not available: {e}")
            
        # Overall result
        print(f"\n🎉 Health Monitoring Test Complete!")
        
        if critical_count > 0:
            print(f"⚠️ Warning: {critical_count} critical issues detected!")
            return False
        else:
            print("✅ All health monitoring components working correctly")
            return True
            
    except Exception as e:
        print(f"❌ Health monitoring test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_health_endpoints():
    """Test health monitoring endpoints"""
    print("\n🌐 Testing Health Endpoints...")
    
    try:
        from src.monitoring.health_endpoints import health_status, detailed_health, system_metrics, health_summary
        
        # Test health status endpoint
        print("   Testing /health endpoint...")
        health_data = await health_status()
        print(f"   ✅ Health status: {health_data['status']}")
        
        # Test detailed health endpoint
        print("   Testing /health/detailed endpoint...")
        detailed_data = await detailed_health()
        print(f"   ✅ Detailed health: {len(detailed_data['checks'])} checks")
        
        # Test metrics endpoint
        print("   Testing /health/metrics endpoint...")
        metrics_data = await system_metrics()
        print(f"   ✅ Metrics: CPU {metrics_data['cpu_percent']:.1f}%")
        
        # Test summary endpoint
        print("   Testing /health/summary endpoint...")
        summary_data = await health_summary()
        print(f"   ✅ Summary generated")
        
        print("   ✅ All health endpoints working")
        return True
        
    except Exception as e:
        print(f"   ❌ Health endpoints test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main test function"""
    print("🚀 Starting Health Monitoring System Tests\n")
    
    # Test core health monitoring
    health_test_passed = await test_health_monitoring()
    
    # Test health endpoints
    endpoints_test_passed = await test_health_endpoints()
    
    # Final result
    print("\n" + "="*50)
    
    if health_test_passed and endpoints_test_passed:
        print("🎉 ALL TESTS PASSED! Health monitoring system is ready.")
        print("\n📚 Next steps:")
        print("   • Run: python start_health_monitor.py --once")
        print("   • Start continuous monitoring: python start_health_monitor.py")
        print("   • Access health dashboard: http://localhost:8000/health")
        return 0
    else:
        print("❌ SOME TESTS FAILED! Please check the issues above.")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Test script failed: {e}")
        sys.exit(1)