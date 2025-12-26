import asyncio
import time
import gc
from typing import Dict, Any, Optional, Callable, List
from dataclasses import dataclass
from datetime import datetime, timedelta
import threading
from functools import wraps, lru_cache
import weakref
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np

from ..monitoring.enhanced_logger import get_enhanced_logger, log_performance, log_system_event

@dataclass
class CacheStats:
    """Cache performance statistics"""
    hits: int = 0
    misses: int = 0
    size: int = 0
    hit_ratio: float = 0.0

class PerformanceCache:
    """High-performance caching system with TTL and memory management"""
    
    def __init__(self, max_size: int = 1000, default_ttl: float = 300.0):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: Dict[str, tuple] = {}  # key -> (value, expiry_time, access_count)
        self._lock = threading.RLock()
        self.stats = CacheStats()
        
        # Background cleanup
        self._cleanup_interval = 60.0  # seconds
        self._last_cleanup = time.time()
        
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        with self._lock:
            current_time = time.time()
            
            if key in self._cache:
                value, expiry_time, access_count = self._cache[key]
                
                if current_time < expiry_time:
                    # Update access count and stats
                    self._cache[key] = (value, expiry_time, access_count + 1)
                    self.stats.hits += 1
                    self._update_stats()
                    return value
                else:
                    # Expired
                    del self._cache[key]
                    
            self.stats.misses += 1
            self._update_stats()
            self._maybe_cleanup()
            return None
            
    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """Set value in cache"""
        with self._lock:
            if ttl is None:
                ttl = self.default_ttl
                
            expiry_time = time.time() + ttl
            self._cache[key] = (value, expiry_time, 1)
            
            # Evict if over size limit
            if len(self._cache) > self.max_size:
                self._evict_lru()
                
            self._update_stats()
            
    def _evict_lru(self):
        """Evict least recently used items"""
        if not self._cache:
            return
            
        # Find items with lowest access count
        items_by_access = sorted(
            self._cache.items(),
            key=lambda x: x[1][2]  # Sort by access_count
        )
        
        # Remove 10% of cache
        remove_count = max(1, len(self._cache) // 10)
        for i in range(remove_count):
            if i < len(items_by_access):
                key = items_by_access[i][0]
                del self._cache[key]
                
    def _maybe_cleanup(self):
        """Cleanup expired entries if needed"""
        current_time = time.time()
        if current_time - self._last_cleanup > self._cleanup_interval:
            self._cleanup_expired()
            self._last_cleanup = current_time
            
    def _cleanup_expired(self):
        """Remove expired entries"""
        current_time = time.time()
        expired_keys = [
            key for key, (_, expiry_time, _) in self._cache.items()
            if current_time >= expiry_time
        ]
        
        for key in expired_keys:
            del self._cache[key]
            
    def _update_stats(self):
        """Update cache statistics"""
        self.stats.size = len(self._cache)
        total_requests = self.stats.hits + self.stats.misses
        self.stats.hit_ratio = self.stats.hits / total_requests if total_requests > 0 else 0.0
        
    def clear(self):
        """Clear all cache entries"""
        with self._lock:
            self._cache.clear()
            self.stats = CacheStats()

class MemoryPool:
    """Memory pool for reusing objects to reduce allocation overhead"""
    
    def __init__(self, factory: Callable, max_size: int = 100):
        self.factory = factory
        self.max_size = max_size
        self._pool: List[Any] = []
        self._lock = threading.Lock()
        
    def get(self) -> Any:
        """Get object from pool or create new one"""
        with self._lock:
            if self._pool:
                return self._pool.pop()
            else:
                return self.factory()
                
    def put(self, obj: Any) -> None:
        """Return object to pool"""
        with self._lock:
            if len(self._pool) < self.max_size:
                # Reset object state if it has a reset method
                if hasattr(obj, 'reset'):
                    obj.reset()
                self._pool.append(obj)

class PerformanceOptimizer:
    """Main performance optimization system"""
    
    def __init__(self):
        self.logger = get_enhanced_logger()
        
        # Global caches for different subsystems
        self.caches = {
            'correlation': PerformanceCache(max_size=500, default_ttl=300),  # 5 minutes
            'position_sizing': PerformanceCache(max_size=200, default_ttl=120),  # 2 minutes
            'market_data': PerformanceCache(max_size=1000, default_ttl=60),  # 1 minute
            'technical_indicators': PerformanceCache(max_size=300, default_ttl=180),  # 3 minutes
            'risk_metrics': PerformanceCache(max_size=100, default_ttl=240)  # 4 minutes
        }
        
        # Memory pools
        self.pools = {}
        
        # Thread pool for CPU-intensive tasks
        self.executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="perf_opt")
        
        # Performance monitoring
        self.performance_metrics = {
            'cache_hits': 0,
            'cache_misses': 0,
            'pool_allocations': 0,
            'async_tasks_completed': 0
        }
        
    def cached(self, cache_name: str = 'default', ttl: Optional[float] = None, 
               key_func: Optional[Callable] = None):
        """Decorator for caching function results"""
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = f"{func.__name__}:{hash(str(args) + str(sorted(kwargs.items())))}"
                
                # Get cache
                cache = self.caches.get(cache_name)
                if not cache:
                    cache = PerformanceCache()
                    self.caches[cache_name] = cache
                    
                # Try cache first
                result = cache.get(cache_key)
                if result is not None:
                    self.performance_metrics['cache_hits'] += 1
                    return result
                    
                # Execute function
                result = func(*args, **kwargs)
                
                # Cache result
                cache.set(cache_key, result, ttl)
                self.performance_metrics['cache_misses'] += 1
                
                return result
                
            # Async version
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = f"{func.__name__}:{hash(str(args) + str(sorted(kwargs.items())))}"
                
                # Get cache
                cache = self.caches.get(cache_name)
                if not cache:
                    cache = PerformanceCache()
                    self.caches[cache_name] = cache
                    
                # Try cache first
                result = cache.get(cache_key)
                if result is not None:
                    self.performance_metrics['cache_hits'] += 1
                    return result
                    
                # Execute function
                result = await func(*args, **kwargs)
                
                # Cache result
                cache.set(cache_key, result, ttl)
                self.performance_metrics['cache_misses'] += 1
                
                return result
                
            return async_wrapper if asyncio.iscoroutinefunction(func) else wrapper
        return decorator
        
    def async_task(self, func: Callable):
        """Decorator to run CPU-intensive tasks in thread pool"""
        @wraps(func)
        async def wrapper(*args, **kwargs):
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(self.executor, func, *args, **kwargs)
            self.performance_metrics['async_tasks_completed'] += 1
            return result
        return wrapper
        
    def memory_pooled(self, pool_name: str, factory: Callable, max_size: int = 100):
        """Decorator for using memory pools"""
        def decorator(func):
            # Create pool if it doesn't exist
            if pool_name not in self.pools:
                self.pools[pool_name] = MemoryPool(factory, max_size)
                
            @wraps(func)
            def wrapper(*args, **kwargs):
                pool = self.pools[pool_name]
                obj = pool.get()
                self.performance_metrics['pool_allocations'] += 1
                
                try:
                    return func(obj, *args, **kwargs)
                finally:
                    pool.put(obj)
                    
            return wrapper
        return decorator
        
    def batch_processor(self, batch_size: int = 10, max_wait: float = 1.0):
        """Decorator for batching operations"""
        def decorator(func):
            batch_queue = []
            batch_lock = threading.Lock()
            last_process_time = time.time()
            
            @wraps(func)
            async def wrapper(*args, **kwargs):
                nonlocal last_process_time
                
                with batch_lock:
                    batch_queue.append((args, kwargs))
                    
                    # Process batch if size reached or time limit exceeded
                    current_time = time.time()
                    should_process = (
                        len(batch_queue) >= batch_size or
                        current_time - last_process_time >= max_wait
                    )
                    
                    if should_process:
                        # Copy and clear queue
                        current_batch = batch_queue.copy()
                        batch_queue.clear()
                        last_process_time = current_time
                        
                        # Process batch
                        results = []
                        for batch_args, batch_kwargs in current_batch:
                            result = await func(*batch_args, **batch_kwargs)
                            results.append(result)
                            
                        return results[-1]  # Return result for this call
                    else:
                        # Wait a bit and try again
                        await asyncio.sleep(0.1)
                        return await wrapper(*args, **kwargs)
                        
            return wrapper
        return decorator
        
    def performance_monitor(self, threshold_ms: float = 1000):
        """Decorator to monitor function performance"""
        def decorator(func):
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                start_time = time.perf_counter()
                
                try:
                    result = await func(*args, **kwargs)
                    return result
                finally:
                    execution_time = (time.perf_counter() - start_time) * 1000
                    
                    if execution_time > threshold_ms:
                        log_performance(
                            f'slow_execution.{func.__name__}',
                            execution_time,
                            unit='ms',
                            threshold=threshold_ms
                        )
                        
            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                start_time = time.perf_counter()
                
                try:
                    result = func(*args, **kwargs)
                    return result
                finally:
                    execution_time = (time.perf_counter() - start_time) * 1000
                    
                    if execution_time > threshold_ms:
                        log_performance(
                            f'slow_execution.{func.__name__}',
                            execution_time,
                            unit='ms',
                            threshold=threshold_ms
                        )
                        
            return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
        return decorator
        
    def optimize_correlation_calculation(self, correlation_matrix: np.ndarray) -> np.ndarray:
        """Optimize correlation matrix calculation using vectorization"""
        # Use numpy's optimized correlation calculation
        return np.corrcoef(correlation_matrix)
        
    def optimize_memory_usage(self):
        """Run memory optimization routines"""
        # Force garbage collection
        collected = gc.collect()
        
        # Clear expired cache entries
        for cache_name, cache in self.caches.items():
            cache._cleanup_expired()
            
        log_system_event(
            'MEMORY_OPTIMIZATION',
            f"Collected {collected} objects, optimized {len(self.caches)} caches"
        )
        
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get comprehensive performance statistics"""
        stats = {
            'cache_performance': {},
            'memory_pools': {},
            'general_metrics': self.performance_metrics.copy(),
            'system_info': {
                'thread_pool_size': self.executor._max_workers,
                'active_threads': threading.active_count()
            }
        }
        
        # Cache statistics
        for cache_name, cache in self.caches.items():
            stats['cache_performance'][cache_name] = {
                'hits': cache.stats.hits,
                'misses': cache.stats.misses,
                'hit_ratio': cache.stats.hit_ratio,
                'size': cache.stats.size,
                'max_size': cache.max_size
            }
            
        # Memory pool statistics
        for pool_name, pool in self.pools.items():
            stats['memory_pools'][pool_name] = {
                'available_objects': len(pool._pool),
                'max_size': pool.max_size
            }
            
        return stats
        
    def clear_all_caches(self):
        """Clear all performance caches"""
        for cache in self.caches.values():
            cache.clear()
        log_system_event('PERFORMANCE_CACHES_CLEARED', "All performance caches cleared")
        
    def shutdown(self):
        """Shutdown performance optimizer"""
        self.executor.shutdown(wait=True)
        self.clear_all_caches()

# Global performance optimizer instance
_performance_optimizer = None

def get_performance_optimizer() -> PerformanceOptimizer:
    """Get global performance optimizer instance"""
    global _performance_optimizer
    if _performance_optimizer is None:
        _performance_optimizer = PerformanceOptimizer()
    return _performance_optimizer

# Convenience decorators
def cached(cache_name: str = 'default', ttl: Optional[float] = None, key_func: Optional[Callable] = None):
    """Caching decorator"""
    return get_performance_optimizer().cached(cache_name, ttl, key_func)

def async_task(func: Callable):
    """Async task decorator"""
    return get_performance_optimizer().async_task(func)

def performance_monitor(threshold_ms: float = 1000):
    """Performance monitoring decorator"""
    return get_performance_optimizer().performance_monitor(threshold_ms)

def memory_pooled(pool_name: str, factory: Callable, max_size: int = 100):
    """Memory pooling decorator"""
    return get_performance_optimizer().memory_pooled(pool_name, factory, max_size)

# Optimized implementations for key functions
@cached('correlation', ttl=300)
@performance_monitor(threshold_ms=500)
def optimized_correlation_calculation(price_data: np.ndarray) -> np.ndarray:
    """Optimized correlation calculation with caching"""
    return np.corrcoef(price_data)

@cached('technical_indicators', ttl=180)
@performance_monitor(threshold_ms=200)
def optimized_technical_indicators(prices: np.ndarray, period: int) -> Dict[str, float]:
    """Optimized technical indicator calculation"""
    # Vectorized calculations
    sma = np.mean(prices[-period:])
    std = np.std(prices[-period:])
    rsi = 50.0  # Simplified for example
    
    return {
        'sma': sma,
        'std': std,
        'rsi': rsi
    }

class PerformanceBenchmark:
    """Performance benchmarking utilities"""
    
    @staticmethod
    def time_function(func: Callable, *args, **kwargs) -> tuple:
        """Time function execution and return result and duration"""
        start_time = time.perf_counter()
        result = func(*args, **kwargs)
        duration = (time.perf_counter() - start_time) * 1000
        return result, duration
        
    @staticmethod
    async def time_async_function(func: Callable, *args, **kwargs) -> tuple:
        """Time async function execution"""
        start_time = time.perf_counter()
        result = await func(*args, **kwargs)
        duration = (time.perf_counter() - start_time) * 1000
        return result, duration
        
    @staticmethod
    def benchmark_with_warmup(func: Callable, warmup_runs: int = 5, 
                            benchmark_runs: int = 10, *args, **kwargs) -> Dict[str, float]:
        """Benchmark function with warmup"""
        # Warmup
        for _ in range(warmup_runs):
            func(*args, **kwargs)
            
        # Benchmark
        times = []
        for _ in range(benchmark_runs):
            _, duration = PerformanceBenchmark.time_function(func, *args, **kwargs)
            times.append(duration)
            
        return {
            'mean_ms': np.mean(times),
            'median_ms': np.median(times),
            'std_ms': np.std(times),
            'min_ms': np.min(times),
            'max_ms': np.max(times)
        }