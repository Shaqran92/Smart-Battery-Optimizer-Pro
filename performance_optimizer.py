# Performance Optimizer Module
# Provides lightweight performance monitoring utilities

import logging
from functools import wraps
from typing import Callable, Any

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """Monitors application performance metrics"""
    
    def __init__(self):
        self._metrics = {}
        self._running = False
    
    def start(self):
        """Start performance monitoring"""
        self._running = True
    
    def stop(self):
        """Stop performance monitoring"""
        self._running = False
    
    def is_running(self) -> bool:
        """Check if monitoring is running"""
        return self._running
    
    def track_time(self, func_name: str):
        """Decorator to track function execution time"""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                import time
                start = time.perf_counter()
                result = func(*args, **kwargs)
                elapsed = time.perf_counter() - start
                self._metrics[func_name] = elapsed
                return result
            return wrapper
        return decorator
    
    def get_metrics(self) -> dict:
        return self._metrics.copy()


class AdaptiveInterval:
    """Manages adaptive update intervals based on system load"""
    
    def __init__(self, min_interval: int = 500, max_interval: int = 5000):
        self.min_interval = min_interval
        self.max_interval = max_interval
        self.current_interval = min_interval
    
    def get_interval(self) -> int:
        """Get current interval in milliseconds"""
        return self.current_interval
    
    def get_optimal_interval(self) -> float:
        """Get optimal update interval in seconds"""
        return self.current_interval / 1000.0
    
    def adjust(self, load_factor: float):
        """Adjust interval based on load (0.0 to 1.0)"""
        range_size = self.max_interval - self.min_interval
        self.current_interval = int(self.min_interval + (range_size * load_factor))


class MemoryManager:
    """Simple memory management utilities"""
    
    def __init__(self):
        self._cache = {}
    
    def cache_set(self, key: str, value: Any, ttl: int = 60):
        """Store value in cache"""
        import time
        self._cache[key] = {
            "value": value,
            "expires": time.time() + ttl
        }
    
    def cache_get(self, key: str) -> Any:
        """Get value from cache"""
        import time
        if key in self._cache:
            if time.time() < self._cache[key]["expires"]:
                return self._cache[key]["value"]
            del self._cache[key]
        return None
    
    def clear_expired(self):
        """Clear expired cache entries"""
        import time
        now = time.time()
        expired = [k for k, v in self._cache.items() if now >= v["expires"]]
        for key in expired:
            del self._cache[key]
    
    def get_memory_stats(self) -> dict:
        """Get memory usage statistics"""
        import psutil
        try:
            mem = psutil.virtual_memory()
            return {
                "cache_entries": len(self._cache),
                "system_used_percent": mem.percent,
                "system_available_mb": mem.available / (1024 * 1024)
            }
        except:
            return {"cache_entries": len(self._cache), "status": "unknown"}
    
    def should_optimize(self) -> bool:
        """Check if memory optimization is needed"""
        import psutil
        try:
            mem = psutil.virtual_memory()
            # Optimize if memory usage is above 85%
            return mem.percent > 85
        except:
            return False
    
    def optimize_memory(self):
        """Perform memory optimization"""
        import gc
        # Clear expired cache entries
        self.clear_expired()
        # Force garbage collection
        gc.collect()


# Module-level instances for convenience
performance_monitor = PerformanceMonitor()
adaptive_interval = AdaptiveInterval()
memory_manager = MemoryManager()
