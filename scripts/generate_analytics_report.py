#!/usr/bin/env python3
"""
Analytics Report Generator

Generates comprehensive performance analytics and reports.

Usage:
    python generate_analytics_report.py                    # Generate weekly report
    python generate_analytics_report.py --daily            # Generate daily report
    python generate_analytics_report.py --weekly           # Generate weekly report
    python generate_analytics_report.py --monthly          # Generate monthly report
    python generate_analytics_report.py --days 14          # Custom period
    python generate_analytics_report.py --charts-only      # Generate charts only
    python generate_analytics_report.py --summary          # Quick summary
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.analytics.analytics_dashboard import AnalyticsDashboard
from src.analytics.report_generator import PerformanceReportGenerator

def main():
    parser = argparse.ArgumentParser(description='Generate performance analytics and reports')
    parser.add_argument('--daily', action='store_true', help='Generate daily report')
    parser.add_argument('--weekly', action='store_true', help='Generate weekly report (default)')
    parser.add_argument('--monthly', action='store_true', help='Generate monthly report')
    parser.add_argument('--days', type=int, help='Custom number of days to analyze')
    parser.add_argument('--charts-only', action='store_true', help='Generate charts only')
    parser.add_argument('--summary', action='store_true', help='Quick summary only')
    parser.add_argument('--output-dir', default='reports', help='Output directory for reports')
    
    args = parser.parse_args()
    
    # Initialize analytics components
    dashboard = AnalyticsDashboard()
    report_generator = PerformanceReportGenerator()
    
    print("🚀 Starting Analytics Report Generation")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    try:
        if args.summary:
            # Quick summary
            print("📊 Generating Quick Summary...")
            days = args.days or 7
            summary = dashboard.generate_quick_summary(days)
            
            print(f"\n📈 Performance Summary ({summary['period']})")
            print(f"Portfolio Value: {summary['portfolio_value']}")
            print(f"Total P&L: {summary['total_pnl']}")
            print(f"Return: {summary['return_percent']}")
            print(f"Win Rate: {summary['win_rate']}")
            print(f"Total Trades: {summary['total_trades']}")
            print(f"Status: {summary['status']}")
            
        elif args.charts_only:
            # Generate charts only
            print("📊 Generating Performance Charts...")
            days = args.days or 7
            
            print("  Creating portfolio performance chart...")
            portfolio_chart = dashboard.create_portfolio_performance_chart(days)
            print(f"  ✅ Portfolio chart: {portfolio_chart}")
            
            print("  Creating strategy comparison chart...")
            strategy_chart = dashboard.create_strategy_comparison_chart(days)
            print(f"  ✅ Strategy chart: {strategy_chart}")
            
            print("  Creating risk analysis chart...")
            risk_chart = dashboard.create_risk_analysis_chart(days)
            print(f"  ✅ Risk chart: {risk_chart}")
            
            print("  Creating profit attribution chart...")
            attribution_chart = dashboard.create_profit_attribution_chart(days)
            print(f"  ✅ Attribution chart: {attribution_chart}")
            
        else:
            # Determine report type and period
            if args.daily:
                print("📅 Generating Daily Report...")
                report_path = report_generator.generate_daily_report()
                print(f"✅ Daily report generated: {report_path}")
                
            elif args.monthly:
                print("📅 Generating Monthly Report...")
                days = args.days or 30
                report_path = report_generator.generate_monthly_report(days)
                print(f"✅ Monthly report generated: {report_path}")
                
            else:  # Weekly (default)
                print("📅 Generating Weekly Report...")
                days = args.days or 7
                report_path = report_generator.generate_weekly_report(days)
                print(f"✅ Weekly report generated: {report_path}")
                
            # Also generate comprehensive analysis
            print("\n🔍 Generating Comprehensive Analysis...")
            days = args.days or (1 if args.daily else 7 if not args.monthly else 30)
            analysis = dashboard.generate_comprehensive_analysis(days)
            
            if 'error' not in analysis:
                print("\n📊 Key Insights:")
                for insight in analysis.get('insights', [])[:5]:
                    print(f"  • {insight}")
                    
                print("\n💡 Recommendations:")
                for rec in analysis.get('recommendations', [])[:3]:
                    print(f"  • {rec}")
                    
                print(f"\n📈 Charts generated: {len(analysis.get('charts', {}))} files")
            else:
                print(f"❌ Error in analysis: {analysis['error']}")
                
        print("\n🎉 Analytics generation completed!")
        
        # List available reports
        reports = report_generator.list_reports()
        if reports:
            print(f"\n📋 Available Reports ({len(reports)} files):")
            for report in reports[:5]:  # Show last 5 reports
                print(f"  • {report['filename']} - {report['created']} ({report['size']})")
                
    except Exception as e:
        print(f"❌ Error generating analytics: {e}")
        import traceback
        traceback.print_exc()
        return 1
        
    return 0

if __name__ == "__main__":
    sys.exit(main())