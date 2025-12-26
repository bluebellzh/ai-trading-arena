#!/usr/bin/env python3
"""
Risk Management and Advanced Features Test Suite

This script tests all the new Phase 3 features including:
- Dynamic position sizing with Kelly Criterion
- Portfolio heatmap generation
- Correlation analysis
- Max drawdown protection
- Multi-timeframe analysis
- Configuration hot-reload
- Error monitoring
"""

import asyncio
import sys
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import test modules
from src.risk_management.position_sizer import get_position_sizer, calculate_position_size
from src.risk_management.portfolio_heatmap import generate_portfolio_heatmap, generate_risk_summary_table
from src.risk_management.correlation_analyzer import analyze_portfolio_correlations
from src.risk_management.drawdown_protection import evaluate_protection_status
from src.strategies.multi_timeframe_analyzer import analyze_multi_timeframe, TimeFrame
from src.monitoring.config_manager import get_config_manager, get_config_value, set_config_value
from src.monitoring.error_monitor import get_error_monitor, capture_error, error_handler
from src.monitoring.enhanced_logger import get_enhanced_logger, log_system_event

class RiskManagementTester:
    """Comprehensive test suite for risk management features"""
    
    def __init__(self):
        self.logger = get_enhanced_logger()
        self.test_results = {}
        self.errors = []
        
    async def run_all_tests(self):
        """Run comprehensive test suite"""
        print("🚀 Starting Risk Management Test Suite\n")
        
        # Test categories
        test_categories = [
            ("Position Sizing", self.test_position_sizing),
            ("Portfolio Heatmap", self.test_portfolio_heatmap),
            ("Correlation Analysis", self.test_correlation_analysis),
            ("Drawdown Protection", self.test_drawdown_protection),
            ("Multi-Timeframe Analysis", self.test_multi_timeframe_analysis),
            ("Configuration Management", self.test_config_management),
            ("Error Monitoring", self.test_error_monitoring),
            ("Integration Tests", self.test_integration)
        ]
        
        for category_name, test_func in test_categories:
            print(f"📊 Testing {category_name}...")
            try:
                result = await test_func()
                self.test_results[category_name] = result
                status = "✅ PASSED" if result['passed'] else "❌ FAILED"
                print(f"   {status} - {result.get('message', 'No message')}\n")
            except Exception as e:
                self.test_results[category_name] = {'passed': False, 'error': str(e)}
                self.errors.append(f"{category_name}: {e}")
                print(f"   ❌ ERROR - {e}\n")
                
        # Print summary
        self.print_test_summary()
        
        return len(self.errors) == 0
        
    async def test_position_sizing(self):
        """Test dynamic position sizing with Kelly Criterion"""
        try:
            # Test basic position sizing
            recommendation = calculate_position_size(
                symbol="BTC/USDT",
                signal_confidence=0.8,
                portfolio_value=10000.0,
                current_positions={"ETH/USDT": 0.1}
            )
            
            # Validate recommendation structure
            required_fields = ['symbol', 'recommended_size_percent', 'kelly_fraction', 'confidence_score', 'risk_level']
            for field in required_fields:
                if not hasattr(recommendation, field):
                    return {'passed': False, 'message': f"Missing field: {field}"}
                    
            # Test position size constraints
            if not (0.01 <= recommendation.recommended_size_percent <= 0.25):
                return {'passed': False, 'message': f"Position size out of bounds: {recommendation.recommended_size_percent}"}
                
            # Test portfolio risk summary
            position_sizer = get_position_sizer()
            risk_summary = position_sizer.get_portfolio_risk_summary(
                portfolio_value=10000.0,
                current_positions={"BTC/USDT": 0.15, "ETH/USDT": 0.10}
            )
            
            if 'total_risk_percent' not in risk_summary:
                return {'passed': False, 'message': "Risk summary missing total_risk_percent"}
                
            print(f"   📈 Position Size: {recommendation.recommended_size_percent*100:.1f}%")
            print(f"   🎯 Kelly Fraction: {recommendation.kelly_fraction:.3f}")
            print(f"   📊 Portfolio Risk: {risk_summary['total_risk_percent']:.1f}%")
            
            return {'passed': True, 'message': 'Position sizing system working correctly'}
            
        except Exception as e:
            return {'passed': False, 'error': str(e)}
            
    async def test_portfolio_heatmap(self):
        """Test portfolio heatmap generation"""
        try:
            current_positions = {
                "BTC/USDT": 0.15,
                "ETH/USDT": 0.12,
                "ADA/USDT": 0.08,
                "DOT/USDT": 0.10
            }
            portfolio_value = 10000.0
            
            # Generate heatmap
            heatmap_path = generate_portfolio_heatmap(current_positions, portfolio_value)
            
            if not heatmap_path:
                return {'passed': False, 'message': "Heatmap generation failed"}
                
            # Check if file was created
            heatmap_file = Path(heatmap_path)
            if not heatmap_file.exists():
                return {'passed': False, 'message': f"Heatmap file not created: {heatmap_path}"}
                
            # Generate risk summary table
            risk_table = generate_risk_summary_table(current_positions, portfolio_value)
            
            if risk_table.empty:
                return {'passed': False, 'message': "Risk summary table is empty"}
                
            expected_columns = ['Symbol', 'Position Size (%)', 'Risk Level']
            missing_columns = [col for col in expected_columns if col not in risk_table.columns]
            if missing_columns:
                return {'passed': False, 'message': f"Missing columns: {missing_columns}"}
                
            print(f"   📊 Heatmap saved: {heatmap_path}")
            print(f"   📋 Risk table rows: {len(risk_table)}")
            
            return {'passed': True, 'message': 'Portfolio heatmap system working correctly'}
            
        except Exception as e:
            return {'passed': False, 'error': str(e)}
            
    async def test_correlation_analysis(self):
        """Test correlation analysis system"""
        try:
            current_positions = {
                "BTC/USDT": 0.20,
                "ETH/USDT": 0.15,
                "ADA/USDT": 0.10,
                "DOT/USDT": 0.08
            }
            portfolio_value = 10000.0
            
            # Run correlation analysis
            analysis = await analyze_portfolio_correlations(current_positions, portfolio_value)
            
            if 'status' in analysis and analysis['status'] == 'error':
                return {'passed': False, 'message': f"Analysis error: {analysis.get('message', 'Unknown error')}"}
                
            # Check required fields
            required_fields = ['correlation_matrix', 'diversification_metrics', 'recommendations']
            for field in required_fields:
                if field not in analysis:
                    return {'passed': False, 'message': f"Missing analysis field: {field}"}
                    
            # Validate correlation matrix
            corr_matrix = analysis['correlation_matrix']
            if 'matrix' not in corr_matrix or 'symbols' not in corr_matrix:
                return {'passed': False, 'message': "Invalid correlation matrix structure"}
                
            # Check diversification metrics
            div_metrics = analysis['diversification_metrics']
            required_metrics = ['diversification_ratio', 'effective_positions', 'concentration_index']
            for metric in required_metrics:
                if metric not in div_metrics:
                    return {'passed': False, 'message': f"Missing diversification metric: {metric}"}
                    
            print(f"   🔗 Max Correlation: {corr_matrix['max_correlation']:.3f}")
            print(f"   📈 Diversification Ratio: {div_metrics['diversification_ratio']:.3f}")
            print(f"   💼 Effective Positions: {div_metrics['effective_positions']:.1f}")
            print(f"   ⚠️ Alerts: {len(analysis.get('alerts', []))}")
            
            return {'passed': True, 'message': 'Correlation analysis system working correctly'}
            
        except Exception as e:
            return {'passed': False, 'error': str(e)}
            
    async def test_drawdown_protection(self):
        """Test max drawdown protection system"""
        try:
            current_positions = {
                "BTC/USDT": 0.15,
                "ETH/USDT": 0.10
            }
            
            # Test normal conditions
            protection_status = evaluate_protection_status(
                current_portfolio_value=10000.0,
                current_positions=current_positions,
                market_data={'volatility': 0.3, 'avg_correlation': 0.6}
            )
            
            # Check required fields
            required_fields = ['protection_level', 'drawdown_metrics', 'recommendations']
            for field in required_fields:
                if field not in protection_status:
                    return {'passed': False, 'message': f"Missing protection field: {field}"}
                    
            # Test high drawdown scenario
            high_drawdown_status = evaluate_protection_status(
                current_portfolio_value=8000.0,  # 20% drawdown
                current_positions=current_positions,
                market_data={'volatility': 0.8, 'avg_correlation': 0.9}
            )
            
            # Should trigger protection
            if high_drawdown_status['protection_level'] == 'none':
                return {'passed': False, 'message': "Protection not triggered for high drawdown"}
                
            print(f"   🛡️ Normal Protection: {protection_status['protection_level']}")
            print(f"   🚨 High Risk Protection: {high_drawdown_status['protection_level']}")
            print(f"   📉 Drawdown: {protection_status['drawdown_metrics']['current_drawdown']*100:.1f}%")
            
            return {'passed': True, 'message': 'Drawdown protection system working correctly'}
            
        except Exception as e:
            return {'passed': False, 'error': str(e)}
            
    async def test_multi_timeframe_analysis(self):
        """Test multi-timeframe analysis system"""
        try:
            # Test with Bitcoin
            analysis = await analyze_multi_timeframe(
                symbol="BTC/USDT",
                timeframes=[TimeFrame.M15, TimeFrame.H1, TimeFrame.H4]
            )
            
            # Check required fields
            required_fields = ['symbol', 'overall_signal', 'overall_confidence', 'trend_alignment', 'recommendation']
            for field in required_fields:
                if not hasattr(analysis, field):
                    return {'passed': False, 'message': f"Missing analysis field: {field}"}
                    
            # Validate signal values
            if analysis.overall_signal not in ['buy', 'sell', 'neutral']:
                return {'passed': False, 'message': f"Invalid signal: {analysis.overall_signal}"}
                
            if not (0.0 <= analysis.overall_confidence <= 1.0):
                return {'passed': False, 'message': f"Invalid confidence: {analysis.overall_confidence}"}
                
            if not (0.0 <= analysis.trend_alignment <= 1.0):
                return {'passed': False, 'message': f"Invalid trend alignment: {analysis.trend_alignment}"}
                
            print(f"   📊 Overall Signal: {analysis.overall_signal}")
            print(f"   🎯 Confidence: {analysis.overall_confidence:.3f}")
            print(f"   📈 Trend Alignment: {analysis.trend_alignment:.3f}")
            print(f"   ⚖️ Risk Level: {analysis.risk_level}")
            print(f"   📝 Recommendation: {analysis.recommendation}")
            
            return {'passed': True, 'message': 'Multi-timeframe analysis working correctly'}
            
        except Exception as e:
            return {'passed': False, 'error': str(e)}
            
    async def test_config_management(self):
        """Test configuration hot-reload system"""
        try:
            config_manager = get_config_manager()
            
            # Test getting default config values
            max_positions = get_config_value('trading.max_positions', 5)
            if not isinstance(max_positions, (int, float)):
                return {'passed': False, 'message': "Invalid config value type"}
                
            # Test setting config values
            set_config_value('test.value', 42)
            retrieved_value = get_config_value('test.value')
            if retrieved_value != 42:
                return {'passed': False, 'message': f"Config set/get failed: expected 42, got {retrieved_value}"}
                
            # Test config validation
            validation_result = config_manager.validate_config()
            if 'errors' not in validation_result or 'warnings' not in validation_result:
                return {'passed': False, 'message': "Config validation missing error/warnings structure"}
                
            # Test config status
            status = config_manager.get_status()
            required_status_fields = ['config_files', 'loaded_files', 'callbacks_registered']
            for field in required_status_fields:
                if field not in status:
                    return {'passed': False, 'message': f"Missing status field: {field}"}
                    
            print(f"   ⚙️ Config Files: {len(status['config_files'])}")
            print(f"   📁 Loaded Files: {len(status['loaded_files'])}")
            print(f"   🔄 Callbacks: {status['callbacks_registered']}")
            
            return {'passed': True, 'message': 'Configuration management working correctly'}
            
        except Exception as e:
            return {'passed': False, 'error': str(e)}
            
    async def test_error_monitoring(self):
        """Test error monitoring and alerting system"""
        try:
            error_monitor = get_error_monitor()
            
            # Test error capture
            test_exception = ValueError("Test error for monitoring")
            error_code = capture_error(
                test_exception, 
                context={'test': True, 'module': 'test_suite'},
                error_code='TEST_ERROR'
            )
            
            if not error_code:
                return {'passed': False, 'message': "Error capture returned empty code"}
                
            # Test error decorator
            @error_handler(error_code='DECORATOR_TEST', severity='warning')
            def test_function_with_error():
                raise RuntimeError("Decorator test error")
                
            try:
                test_function_with_error()
            except RuntimeError:
                pass  # Expected
                
            # Test error summary
            error_summary = error_monitor.get_error_summary(hours=1)
            required_summary_fields = ['total_errors', 'by_type', 'by_severity']
            for field in required_summary_fields:
                if field not in error_summary:
                    return {'passed': False, 'message': f"Missing error summary field: {field}"}
                    
            # Test error trends
            error_trends = error_monitor.get_error_trends(days=1)
            if 'total_errors' not in error_trends:
                return {'passed': False, 'message': "Error trends missing total_errors"}
                
            print(f"   🚨 Total Errors: {error_summary['total_errors']}")
            print(f"   📊 Error Types: {len(error_summary['by_type'])}")
            print(f"   ⚠️ Recent Errors: {len(error_summary.get('recent_errors', []))}")
            
            return {'passed': True, 'message': 'Error monitoring system working correctly'}
            
        except Exception as e:
            return {'passed': False, 'error': str(e)}
            
    async def test_integration(self):
        """Test integration between different systems"""
        try:
            # Test full trading workflow integration
            portfolio_value = 10000.0
            current_positions = {"BTC/USDT": 0.10, "ETH/USDT": 0.08}
            
            # 1. Multi-timeframe analysis
            mtf_analysis = await analyze_multi_timeframe("ADA/USDT", [TimeFrame.H1, TimeFrame.H4])
            
            # 2. Position sizing based on analysis
            position_recommendation = calculate_position_size(
                symbol="ADA/USDT",
                signal_confidence=mtf_analysis.overall_confidence,
                portfolio_value=portfolio_value,
                current_positions=current_positions
            )
            
            # 3. Correlation analysis with new position
            new_positions = current_positions.copy()
            new_positions["ADA/USDT"] = position_recommendation.recommended_size_percent
            
            correlation_analysis = await analyze_portfolio_correlations(new_positions, portfolio_value)
            
            # 4. Drawdown protection check
            protection_status = evaluate_protection_status(
                current_portfolio_value=portfolio_value,
                current_positions=new_positions
            )
            
            # 5. Generate portfolio heatmap
            heatmap_path = generate_portfolio_heatmap(new_positions, portfolio_value)
            
            # Validate integration results
            if not all([
                mtf_analysis.symbol == "ADA/USDT",
                position_recommendation.symbol == "ADA/USDT",
                'correlation_matrix' in correlation_analysis,
                'protection_level' in protection_status,
                heatmap_path and Path(heatmap_path).exists()
            ]):
                return {'passed': False, 'message': "Integration test validation failed"}
                
            print(f"   🎯 MTF Signal: {mtf_analysis.overall_signal} (confidence: {mtf_analysis.overall_confidence:.3f})")
            print(f"   💰 Position Size: {position_recommendation.recommended_size_percent*100:.1f}%")
            print(f"   🔗 Portfolio Correlation: {correlation_analysis['correlation_matrix']['avg_correlation']:.3f}")
            print(f"   🛡️ Protection Level: {protection_status['protection_level']}")
            print(f"   📊 Heatmap Generated: {Path(heatmap_path).name}")
            
            return {'passed': True, 'message': 'System integration working correctly'}
            
        except Exception as e:
            return {'passed': False, 'error': str(e)}
            
    def print_test_summary(self):
        """Print comprehensive test summary"""
        print("="*50)
        print("🎯 RISK MANAGEMENT TEST SUMMARY")
        print("="*50)
        
        passed_tests = sum(1 for result in self.test_results.values() if result.get('passed', False))
        total_tests = len(self.test_results)
        
        print(f"✅ Tests Passed: {passed_tests}/{total_tests}")
        
        if self.errors:
            print(f"❌ Errors Found: {len(self.errors)}")
            for error in self.errors:
                print(f"   • {error}")
        else:
            print("✅ No Errors Found")
            
        print("\n📊 Test Results:")
        for category, result in self.test_results.items():
            status = "✅ PASS" if result.get('passed', False) else "❌ FAIL"
            message = result.get('message', result.get('error', 'No details'))
            print(f"   {status} {category}: {message}")
            
        print("\n🚀 Risk Management System Status:")
        if passed_tests == total_tests:
            print("✅ ALL SYSTEMS OPERATIONAL")
            print("   • Position sizing with Kelly Criterion: ACTIVE")
            print("   • Portfolio risk visualization: ACTIVE") 
            print("   • Correlation analysis: ACTIVE")
            print("   • Drawdown protection: ACTIVE")
            print("   • Multi-timeframe analysis: ACTIVE")
            print("   • Configuration hot-reload: ACTIVE")
            print("   • Error monitoring: ACTIVE")
            print("\n🎉 Phase 3 Advanced Trading Features Ready!")
        else:
            print("⚠️ SOME ISSUES DETECTED - Review failed tests above")
            
        print("="*50)

async def main():
    """Main test runner"""
    print("🔧 Risk Management & Advanced Features Test Suite")
    print("Testing Phase 3 implementation...\n")
    
    tester = RiskManagementTester()
    
    try:
        success = await tester.run_all_tests()
        
        if success:
            print("\n🎉 ALL TESTS PASSED!")
            print("Risk management system is ready for production use.")
            return 0
        else:
            print("\n❌ SOME TESTS FAILED!")
            print("Please review the errors above and fix issues before deployment.")
            return 1
            
    except KeyboardInterrupt:
        print("\n⏹️ Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)