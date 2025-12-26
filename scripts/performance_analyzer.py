#!/usr/bin/env python3
"""
Performance Impact Analysis for Phase 3 Features

This script analyzes the performance impact of all new Phase 3 features
and provides optimization recommendations.
"""

import asyncio
import time
import psutil
import sys
import gc
import tracemalloc
import cProfile
import io
import pstats
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Tuple
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import numpy as np

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

@dataclass
class PerformanceMetrics:
    """Performance metrics for a feature"""
    feature_name: str
    execution_time_ms: float
    memory_usage_mb: float
    cpu_usage_percent: float
    memory_peak_mb: float
    operations_per_second: float
    cache_hit_ratio: float = 0.0
    error_rate: float = 0.0

@dataclass
class SystemBenchmark:
    """System-wide performance benchmark"""
    timestamp: datetime
    total_memory_usage_mb: float
    cpu_utilization_percent: float
    feature_metrics: Dict[str, PerformanceMetrics]
    bottlenecks: List[str]
    recommendations: List[str]

class PerformanceAnalyzer:
    """Comprehensive performance analysis for Phase 3 features"""
    
    def __init__(self):
        self.baseline_memory = psutil.virtual_memory().used / (1024 * 1024)
        self.baseline_cpu = psutil.cpu_percent()
        self.benchmarks: List[SystemBenchmark] = []
        
    async def analyze_all_features(self) -> SystemBenchmark:
        """Analyze performance of all Phase 3 features"""
        print("🔍 Starting Comprehensive Performance Analysis\n")
        
        # Start memory tracking
        tracemalloc.start()
        start_memory = psutil.virtual_memory().used / (1024 * 1024)
        
        feature_metrics = {}
        
        # Test each Phase 3 feature
        performance_tests = [
            ("Position Sizing", self._test_position_sizing_performance),
            ("Portfolio Heatmap", self._test_heatmap_performance),
            ("Correlation Analysis", self._test_correlation_performance),
            ("Drawdown Protection", self._test_drawdown_performance),
            ("Multi-Timeframe Analysis", self._test_multiframe_performance),
            ("Config Management", self._test_config_performance),
            ("Error Monitoring", self._test_error_monitoring_performance),
            ("System Integration", self._test_integration_performance)
        ]
        
        for feature_name, test_func in performance_tests:
            print(f"📊 Testing {feature_name} Performance...")
            
            try:
                metrics = await self._measure_feature_performance(feature_name, test_func)
                feature_metrics[feature_name] = metrics
                
                # Print immediate results
                self._print_feature_results(metrics)
                
            except Exception as e:
                print(f"   ❌ Error testing {feature_name}: {e}")
                feature_metrics[feature_name] = PerformanceMetrics(
                    feature_name=feature_name,
                    execution_time_ms=0,
                    memory_usage_mb=0,
                    cpu_usage_percent=0,
                    memory_peak_mb=0,
                    operations_per_second=0,
                    error_rate=1.0
                )
                
        # Analyze bottlenecks and generate recommendations
        bottlenecks = self._identify_bottlenecks(feature_metrics)
        recommendations = self._generate_optimization_recommendations(feature_metrics, bottlenecks)
        
        # Final system metrics
        end_memory = psutil.virtual_memory().used / (1024 * 1024)
        cpu_usage = psutil.cpu_percent(interval=1)
        
        benchmark = SystemBenchmark(
            timestamp=datetime.now(),
            total_memory_usage_mb=end_memory - start_memory,
            cpu_utilization_percent=cpu_usage,
            feature_metrics=feature_metrics,
            bottlenecks=bottlenecks,
            recommendations=recommendations
        )
        
        self.benchmarks.append(benchmark)
        tracemalloc.stop()
        
        return benchmark
        
    async def _measure_feature_performance(self, feature_name: str, test_func) -> PerformanceMetrics:
        """Measure performance metrics for a specific feature"""
        # Garbage collect before measurement
        gc.collect()
        
        # Start measuring
        start_memory = psutil.virtual_memory().used / (1024 * 1024)
        start_cpu = psutil.cpu_percent()
        start_time = time.perf_counter()
        
        # Track memory peak
        tracemalloc.start()
        
        try:
            # Run the test multiple times for accurate measurement
            iterations = 10
            for i in range(iterations):
                await test_func()
                
            # Calculate metrics
            end_time = time.perf_counter()
            end_memory = psutil.virtual_memory().used / (1024 * 1024)
            end_cpu = psutil.cpu_percent()
            
            # Get peak memory
            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            
            execution_time_ms = ((end_time - start_time) / iterations) * 1000
            memory_usage_mb = end_memory - start_memory
            cpu_usage = max(0, end_cpu - start_cpu)
            memory_peak_mb = peak / (1024 * 1024)
            ops_per_second = 1000 / execution_time_ms if execution_time_ms > 0 else 0
            
            return PerformanceMetrics(
                feature_name=feature_name,
                execution_time_ms=execution_time_ms,
                memory_usage_mb=memory_usage_mb,
                cpu_usage_percent=cpu_usage,
                memory_peak_mb=memory_peak_mb,
                operations_per_second=ops_per_second
            )
            
        except Exception as e:
            tracemalloc.stop()
            return PerformanceMetrics(
                feature_name=feature_name,
                execution_time_ms=0,
                memory_usage_mb=0,
                cpu_usage_percent=0,
                memory_peak_mb=0,
                operations_per_second=0,
                error_rate=1.0
            )
            
    async def _test_position_sizing_performance(self):
        """Test position sizing performance"""
        from src.risk_management.position_sizer import calculate_position_size
        
        # Test with various scenarios
        scenarios = [
            ("BTC/USDT", 0.8, 10000.0, {"ETH/USDT": 0.1}),
            ("ETH/USDT", 0.6, 15000.0, {"BTC/USDT": 0.15, "ADA/USDT": 0.08}),
            ("ADA/USDT", 0.9, 8000.0, {"BTC/USDT": 0.12, "ETH/USDT": 0.10, "DOT/USDT": 0.06})
        ]
        
        for symbol, confidence, portfolio_value, positions in scenarios:
            recommendation = calculate_position_size(symbol, confidence, portfolio_value, positions)
            
    async def _test_heatmap_performance(self):
        """Test portfolio heatmap generation performance"""
        from src.risk_management.portfolio_heatmap import generate_portfolio_heatmap, generate_risk_summary_table
        
        positions = {
            "BTC/USDT": 0.15,
            "ETH/USDT": 0.12,
            "ADA/USDT": 0.08,
            "DOT/USDT": 0.10,
            "MATIC/USDT": 0.06
        }
        
        # Test heatmap generation
        heatmap_path = generate_portfolio_heatmap(positions, 10000.0)
        
        # Test risk summary table
        risk_table = generate_risk_summary_table(positions, 10000.0)
        
    async def _test_correlation_performance(self):
        """Test correlation analysis performance"""
        from src.risk_management.correlation_analyzer import analyze_portfolio_correlations
        
        positions = {
            "BTC/USDT": 0.20,
            "ETH/USDT": 0.15,
            "ADA/USDT": 0.10,
            "DOT/USDT": 0.08
        }
        
        analysis = await analyze_portfolio_correlations(positions, 10000.0)
        
    async def _test_drawdown_performance(self):
        """Test drawdown protection performance"""
        from src.risk_management.drawdown_protection import evaluate_protection_status
        
        # Test various scenarios
        scenarios = [
            (10000.0, {"BTC/USDT": 0.15}, None),
            (8500.0, {"BTC/USDT": 0.15, "ETH/USDT": 0.10}, {"volatility": 0.8}),
            (7000.0, {"BTC/USDT": 0.20}, {"volatility": 1.2, "avg_correlation": 0.9})
        ]
        
        for portfolio_value, positions, market_data in scenarios:
            status = evaluate_protection_status(portfolio_value, positions, market_data)
            
    async def _test_multiframe_performance(self):
        """Test multi-timeframe analysis performance"""
        from src.strategies.multi_timeframe_analyzer import analyze_multi_timeframe, TimeFrame
        
        symbols = ["BTC/USDT", "ETH/USDT"]
        timeframes = [TimeFrame.M15, TimeFrame.H1, TimeFrame.H4]
        
        for symbol in symbols:
            analysis = await analyze_multi_timeframe(symbol, timeframes)
            
    async def _test_config_performance(self):
        """Test configuration management performance"""
        from src.monitoring.config_manager import get_config_value, set_config_value, get_config_manager
        
        config_manager = get_config_manager()
        
        # Test config operations
        for i in range(10):
            set_config_value(f'test.performance.key_{i}', i * 10)
            value = get_config_value(f'test.performance.key_{i}')
            
        # Test config validation
        validation = config_manager.validate_config()
        
        # Test status retrieval
        status = config_manager.get_status()
        
    async def _test_error_monitoring_performance(self):
        """Test error monitoring performance"""
        from src.monitoring.error_monitor import get_error_monitor, capture_error
        
        error_monitor = get_error_monitor()
        
        # Test error capture
        for i in range(5):
            test_exception = ValueError(f"Performance test error {i}")
            capture_error(test_exception, context={'test': True, 'iteration': i})
            
        # Test error summary generation
        summary = error_monitor.get_error_summary(hours=1)
        trends = error_monitor.get_error_trends(days=1)
        
    async def _test_integration_performance(self):
        """Test full integration performance"""
        # Simulate a complete trading workflow
        from src.strategies.multi_timeframe_analyzer import analyze_multi_timeframe, TimeFrame
        from src.risk_management.position_sizer import calculate_position_size
        from src.risk_management.correlation_analyzer import analyze_portfolio_correlations
        from src.risk_management.drawdown_protection import evaluate_protection_status
        
        # 1. Multi-timeframe analysis
        mtf_analysis = await analyze_multi_timeframe("BTC/USDT", [TimeFrame.H1, TimeFrame.H4])
        
        # 2. Position sizing
        position_rec = calculate_position_size(
            "BTC/USDT", mtf_analysis.overall_confidence, 10000.0, {"ETH/USDT": 0.10}
        )
        
        # 3. Correlation analysis
        new_positions = {"ETH/USDT": 0.10, "BTC/USDT": position_rec.recommended_size_percent}
        correlation_analysis = await analyze_portfolio_correlations(new_positions, 10000.0)
        
        # 4. Drawdown protection
        protection_status = evaluate_protection_status(10000.0, new_positions)
        
    def _print_feature_results(self, metrics: PerformanceMetrics):
        """Print performance results for a feature"""
        print(f"   ⏱️  Execution Time: {metrics.execution_time_ms:.2f}ms")
        print(f"   🧠 Memory Usage: {metrics.memory_usage_mb:.2f}MB")
        print(f"   💾 Peak Memory: {metrics.memory_peak_mb:.2f}MB")
        print(f"   🖥️  CPU Usage: {metrics.cpu_usage_percent:.1f}%")
        print(f"   🚀 Ops/Second: {metrics.operations_per_second:.1f}")
        
        # Performance rating
        if metrics.execution_time_ms < 100:
            rating = "🟢 EXCELLENT"
        elif metrics.execution_time_ms < 500:
            rating = "🟡 GOOD"
        elif metrics.execution_time_ms < 2000:
            rating = "🟠 ACCEPTABLE"
        else:
            rating = "🔴 NEEDS OPTIMIZATION"
            
        print(f"   📊 Rating: {rating}\n")
        
    def _identify_bottlenecks(self, feature_metrics: Dict[str, PerformanceMetrics]) -> List[str]:
        """Identify performance bottlenecks"""
        bottlenecks = []
        
        for feature_name, metrics in feature_metrics.items():
            if metrics.execution_time_ms > 2000:
                bottlenecks.append(f"{feature_name}: Slow execution ({metrics.execution_time_ms:.0f}ms)")
                
            if metrics.memory_usage_mb > 100:
                bottlenecks.append(f"{feature_name}: High memory usage ({metrics.memory_usage_mb:.1f}MB)")
                
            if metrics.cpu_usage_percent > 50:
                bottlenecks.append(f"{feature_name}: High CPU usage ({metrics.cpu_usage_percent:.1f}%)")
                
            if metrics.error_rate > 0:
                bottlenecks.append(f"{feature_name}: Error rate {metrics.error_rate*100:.1f}%")
                
        return bottlenecks
        
    def _generate_optimization_recommendations(self, 
                                             feature_metrics: Dict[str, PerformanceMetrics],
                                             bottlenecks: List[str]) -> List[str]:
        """Generate optimization recommendations"""
        recommendations = []
        
        # Analyze overall performance patterns
        avg_execution_time = np.mean([m.execution_time_ms for m in feature_metrics.values()])
        total_memory = sum(m.memory_usage_mb for m in feature_metrics.values())
        
        if avg_execution_time > 1000:
            recommendations.append("Consider implementing async/await for long-running operations")
            recommendations.append("Add caching for frequently accessed data")
            
        if total_memory > 200:
            recommendations.append("Implement memory pooling for large objects")
            recommendations.append("Add garbage collection optimization")
            
        # Feature-specific recommendations
        for feature_name, metrics in feature_metrics.items():
            if "Correlation Analysis" in feature_name and metrics.execution_time_ms > 1000:
                recommendations.append("Optimize correlation calculation with numpy vectorization")
                recommendations.append("Implement correlation result caching")
                
            if "Heatmap" in feature_name and metrics.execution_time_ms > 2000:
                recommendations.append("Use plotly streaming for large datasets")
                recommendations.append("Implement chart generation background tasks")
                
            if "Multi-Timeframe" in feature_name and metrics.execution_time_ms > 3000:
                recommendations.append("Increase parallel processing workers")
                recommendations.append("Implement timeframe data caching")
                
        # System-wide recommendations
        if len(bottlenecks) > 3:
            recommendations.append("Consider implementing feature-level circuit breakers")
            recommendations.append("Add performance monitoring dashboards")
            
        return recommendations
        
    def generate_performance_report(self, benchmark: SystemBenchmark) -> str:
        """Generate comprehensive performance report"""
        report = []
        report.append("="*60)
        report.append("🚀 PHASE 3 PERFORMANCE ANALYSIS REPORT")
        report.append("="*60)
        report.append(f"📅 Analysis Time: {benchmark.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"💾 Total Memory Impact: {benchmark.total_memory_usage_mb:.2f}MB")
        report.append(f"🖥️  CPU Utilization: {benchmark.cpu_utilization_percent:.1f}%")
        report.append("")
        
        # Feature breakdown
        report.append("📊 FEATURE PERFORMANCE BREAKDOWN:")
        report.append("-" * 40)
        
        # Sort by execution time
        sorted_features = sorted(
            benchmark.feature_metrics.items(),
            key=lambda x: x[1].execution_time_ms,
            reverse=True
        )
        
        for feature_name, metrics in sorted_features:
            report.append(f"\n🔧 {feature_name}:")
            report.append(f"   ⏱️  Time: {metrics.execution_time_ms:.2f}ms")
            report.append(f"   🧠 Memory: {metrics.memory_usage_mb:.2f}MB")
            report.append(f"   💾 Peak: {metrics.memory_peak_mb:.2f}MB")
            report.append(f"   🖥️  CPU: {metrics.cpu_usage_percent:.1f}%")
            report.append(f"   🚀 Ops/sec: {metrics.operations_per_second:.1f}")
            
        # Bottlenecks
        if benchmark.bottlenecks:
            report.append(f"\n⚠️  IDENTIFIED BOTTLENECKS:")
            for bottleneck in benchmark.bottlenecks:
                report.append(f"   • {bottleneck}")
        else:
            report.append(f"\n✅ NO MAJOR BOTTLENECKS DETECTED")
            
        # Recommendations
        if benchmark.recommendations:
            report.append(f"\n💡 OPTIMIZATION RECOMMENDATIONS:")
            for i, rec in enumerate(benchmark.recommendations, 1):
                report.append(f"   {i}. {rec}")
        else:
            report.append(f"\n🎯 PERFORMANCE IS OPTIMAL")
            
        # Performance summary
        report.append(f"\n📈 PERFORMANCE SUMMARY:")
        report.append("-" * 30)
        
        fast_features = sum(1 for m in benchmark.feature_metrics.values() if m.execution_time_ms < 500)
        total_features = len(benchmark.feature_metrics)
        
        report.append(f"Fast Features: {fast_features}/{total_features} ({fast_features/total_features*100:.1f}%)")
        
        if benchmark.total_memory_usage_mb < 50:
            memory_rating = "🟢 EXCELLENT"
        elif benchmark.total_memory_usage_mb < 100:
            memory_rating = "🟡 GOOD"
        else:
            memory_rating = "🟠 MONITOR"
            
        report.append(f"Memory Rating: {memory_rating}")
        
        if benchmark.cpu_utilization_percent < 20:
            cpu_rating = "🟢 EXCELLENT"
        elif benchmark.cpu_utilization_percent < 50:
            cpu_rating = "🟡 GOOD"
        else:
            cpu_rating = "🟠 HIGH"
            
        report.append(f"CPU Rating: {cpu_rating}")
        
        # Final verdict
        report.append(f"\n🎯 FINAL VERDICT:")
        if len(benchmark.bottlenecks) == 0 and benchmark.total_memory_usage_mb < 100:
            verdict = "✅ PRODUCTION READY - Excellent performance across all features"
        elif len(benchmark.bottlenecks) < 3:
            verdict = "🟡 GOOD - Minor optimizations recommended"
        else:
            verdict = "🟠 NEEDS OPTIMIZATION - Address bottlenecks before heavy production use"
            
        report.append(f"   {verdict}")
        
        report.append("="*60)
        
        return "\n".join(report)
        
    async def benchmark_vs_baseline(self) -> Dict[str, Any]:
        """Compare current performance against baseline"""
        print("📊 Running Baseline Comparison...")
        
        # Simple baseline operations
        baseline_start = time.perf_counter()
        
        # Simulate basic trading operations without Phase 3 features
        for i in range(100):
            # Simple calculations that would have been done before
            portfolio_value = 10000.0
            position_size = 0.1  # Fixed 10%
            risk_amount = portfolio_value * position_size * 0.02  # 2% risk
            
        baseline_time = (time.perf_counter() - baseline_start) * 1000
        
        # Current system with Phase 3 features
        current_start = time.perf_counter()
        
        # Run optimized position sizing
        from src.risk_management.position_sizer import calculate_position_size
        
        for i in range(10):  # Fewer iterations as it's more complex
            recommendation = calculate_position_size(
                "BTC/USDT", 0.8, 10000.0, {"ETH/USDT": 0.1}
            )
            
        current_time = (time.perf_counter() - current_start) * 10  # Normalize to 100 iterations
        
        performance_ratio = current_time / baseline_time
        
        return {
            'baseline_time_ms': baseline_time,
            'current_time_ms': current_time,
            'performance_ratio': performance_ratio,
            'improvement_factor': 1 / performance_ratio if performance_ratio > 1 else performance_ratio,
            'verdict': 'Optimized' if performance_ratio < 2 else 'Needs attention'
        }

async def main():
    """Main performance analysis"""
    analyzer = PerformanceAnalyzer()
    
    print("🔍 Phase 3 Performance Impact Analysis")
    print("Analyzing all new features for performance bottlenecks...\n")
    
    try:
        # Run comprehensive analysis
        benchmark = await analyzer.analyze_all_features()
        
        # Generate and display report
        report = analyzer.generate_performance_report(benchmark)
        print(report)
        
        # Save report to file
        report_path = Path('performance_analysis_report.txt')
        with open(report_path, 'w') as f:
            f.write(report)
        print(f"\n📄 Full report saved to: {report_path}")
        
        # Baseline comparison
        print("\n🔄 Running Baseline Comparison...")
        baseline_comparison = await analyzer.benchmark_vs_baseline()
        
        print(f"📊 Performance vs Baseline:")
        print(f"   Baseline: {baseline_comparison['baseline_time_ms']:.2f}ms")
        print(f"   Current: {baseline_comparison['current_time_ms']:.2f}ms")
        print(f"   Ratio: {baseline_comparison['performance_ratio']:.2f}x")
        print(f"   Verdict: {baseline_comparison['verdict']}")
        
        # Final recommendations
        if len(benchmark.bottlenecks) == 0:
            print(f"\n🎉 EXCELLENT! Phase 3 features are performance-optimized")
            print("System is ready for Phase 4 ML features")
            return 0
        else:
            print(f"\n⚠️  Found {len(benchmark.bottlenecks)} performance issues")
            print("Consider optimizations before adding Phase 4 features")
            return 1
            
    except Exception as e:
        print(f"💥 Performance analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)