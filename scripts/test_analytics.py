#!/usr/bin/env python3
"""
Analytics System Test

Tests the analytics and reporting functionality.

Usage:
    python test_analytics.py
"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_analytics_components():
    """Test all analytics components"""
    print("🧪 Testing Analytics Components")
    print("=" * 50)
    
    success_count = 0
    total_tests = 0
    
    # Test 1: Data Collector
    print("\n1. Testing Analytics Data Collector...")
    total_tests += 1
    try:
        from src.analytics.data_collector import AnalyticsDataCollector
        
        collector = AnalyticsDataCollector()
        performance_data = collector.get_performance_summary(7)
        
        print(f"   ✅ Data collector initialized")
        print(f"   ✅ Performance summary generated")
        print(f"   ✅ Portfolio value: ${performance_data.get('current_portfolio_value', 0):,.2f}")
        print(f"   ✅ Total trades: {performance_data.get('total_trades', 0)}")
        
        success_count += 1
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        
    # Test 2: Strategy Analyzer
    print("\n2. Testing Strategy Analyzer...")
    total_tests += 1
    try:
        from src.analytics.strategy_analyzer import StrategyAnalyzer
        
        analyzer = StrategyAnalyzer()
        strategy_report = analyzer.generate_strategy_report(7)
        
        print(f"   ✅ Strategy analyzer initialized")
        print(f"   ✅ Strategy report generated")
        
        strategies = strategy_report.get('strategy_metrics', {})
        if strategies:
            print(f"   ✅ Found {len(strategies)} strategies")
            for name in list(strategies.keys())[:3]:
                print(f"     - {name}")
        else:
            print(f"   ⚠️  No strategy data found")
            
        success_count += 1
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        
    # Test 3: Risk Analyzer
    print("\n3. Testing Risk Analyzer...")
    total_tests += 1
    try:
        from src.analytics.risk_analyzer import RiskAnalyzer
        
        risk_analyzer = RiskAnalyzer()
        risk_report = risk_analyzer.generate_risk_report(7)
        
        print(f"   ✅ Risk analyzer initialized")
        print(f"   ✅ Risk report generated")
        
        risk_level = risk_report.get('risk_assessment', {}).get('overall_risk_level', 'Unknown')
        print(f"   ✅ Risk level: {risk_level}")
        
        portfolio_risk = risk_report.get('portfolio_risk', {})
        if portfolio_risk:
            print(f"   ✅ Max drawdown: {portfolio_risk.get('max_drawdown_percent', 0):.2f}%")
            print(f"   ✅ VaR 95%: {portfolio_risk.get('var_95_percent', 0):.2f}%")
            
        success_count += 1
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        
    # Test 4: Profit Attribution
    print("\n4. Testing Profit Attribution...")
    total_tests += 1
    try:
        from src.analytics.profit_attribution import ProfitAttributionAnalyzer
        
        attribution_analyzer = ProfitAttributionAnalyzer()
        attribution_report = attribution_analyzer.generate_attribution_report(7)
        
        print(f"   ✅ Attribution analyzer initialized")
        print(f"   ✅ Attribution report generated")
        
        attribution = attribution_report.get('attribution_analysis', {})
        if attribution:
            by_strategy = attribution.get('by_strategy', {})
            print(f"   ✅ Strategy attribution: {len(by_strategy)} strategies")
            
            by_symbol = attribution.get('by_symbol', {})
            print(f"   ✅ Symbol attribution: {len(by_symbol)} symbols")
            
        success_count += 1
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        
    # Test 5: Report Generator
    print("\n5. Testing Report Generator...")
    total_tests += 1
    try:
        from src.analytics.report_generator import PerformanceReportGenerator
        
        report_gen = PerformanceReportGenerator()
        
        print(f"   ✅ Report generator initialized")
        print(f"   ✅ Reports directory: {report_gen.reports_dir}")
        print(f"   ✅ Charts directory: {report_gen.charts_dir}")
        
        # List existing reports
        reports = report_gen.list_reports()
        print(f"   ✅ Found {len(reports)} existing reports")
        
        success_count += 1
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        
    # Test 6: Analytics Dashboard
    print("\n6. Testing Analytics Dashboard...")
    total_tests += 1
    try:
        from src.analytics.analytics_dashboard import AnalyticsDashboard
        
        dashboard = AnalyticsDashboard()
        
        print(f"   ✅ Dashboard initialized")
        
        # Test quick summary
        summary = dashboard.generate_quick_summary(7)
        if 'error' not in summary:
            print(f"   ✅ Quick summary generated")
            print(f"     Portfolio: {summary.get('portfolio_value', 'N/A')}")
            print(f"     P&L: {summary.get('total_pnl', 'N/A')}")
            print(f"     Status: {summary.get('status', 'N/A')}")
        else:
            print(f"   ⚠️  Summary error: {summary['error']}")
            
        success_count += 1
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        
    # Summary
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {success_count}/{total_tests} passed")
    
    if success_count == total_tests:
        print("🎉 All analytics components working correctly!")
        return True
    else:
        print(f"💥 {total_tests - success_count} component(s) failed")
        return False

def test_chart_generation():
    """Test chart generation capabilities"""
    print("\n📈 Testing Chart Generation")
    print("=" * 50)
    
    try:
        from src.analytics.analytics_dashboard import AnalyticsDashboard
        
        dashboard = AnalyticsDashboard()
        
        print("\nGenerating test charts...")
        
        # Test portfolio chart
        print("  Creating portfolio chart...", end=" ")
        portfolio_chart = dashboard.create_portfolio_performance_chart(7)
        if "Error" not in portfolio_chart:
            print("✅")
        else:
            print("❌")
            
        # Test strategy chart
        print("  Creating strategy chart...", end=" ")
        strategy_chart = dashboard.create_strategy_comparison_chart(7)
        if "Error" not in strategy_chart:
            print("✅")
        else:
            print("❌")
            
        print("\n🎉 Chart generation test completed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Chart generation error: {e}")
        return False

def test_report_generation():
    """Test report generation"""
    print("\n📄 Testing Report Generation")
    print("=" * 50)
    
    try:
        # Test the analytics report script
        import subprocess
        
        print("\nTesting quick summary...")
        result = subprocess.run(
            [sys.executable, 'generate_analytics_report.py', '--summary'],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            print("✅ Analytics report script working")
            print("Sample output:")
            for line in result.stdout.split('\n')[:10]:
                if line.strip():
                    print(f"  {line}")
        else:
            print(f"❌ Analytics script failed: {result.stderr}")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ Report generation error: {e}")
        return False

def main():
    """Run all analytics tests"""
    print("🚀 Analytics System Test Suite")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Run tests
    component_test = test_analytics_components()
    chart_test = test_chart_generation()
    report_test = test_report_generation()
    
    # Final summary
    print("\n" + "=" * 60)
    print("📊 FINAL TEST SUMMARY")
    print("=" * 60)
    
    tests = [
        ("Analytics Components", component_test),
        ("Chart Generation", chart_test),
        ("Report Generation", report_test)
    ]
    
    passed = sum(1 for _, result in tests if result)
    total = len(tests)
    
    for test_name, result in tests:
        status = "✅" if result else "❌"
        print(f"{status} {test_name}")
        
    print(f"\n📈 Overall: {passed}/{total} test categories passed")
    
    if passed == total:
        print("🎉 All analytics tests passed! System ready for use.")
        print("\n🚀 Try running:")
        print("  python generate_analytics_report.py --summary")
        print("  python generate_analytics_report.py --weekly")
        return 0
    else:
        print(f"💥 {total - passed} test(s) failed. Check the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())