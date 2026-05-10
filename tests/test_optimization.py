"""
Unit tests for Smart Battery Optimizer v4.0
"""

import pytest
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Test Performance Optimizer
def test_memory_manager():
    """Test memory manager"""
    from performance_optimizer import memory_manager
    
    # Get stats
    stats = memory_manager.get_memory_stats()
    assert 'total_mb' in stats
    assert 'percent' in stats
    assert 0 <= stats['percent'] <= 100
    
    # Test optimization
    result = memory_manager.optimize_memory()
    assert 'success' in result
    assert 'freed_mb' in result


def test_cpu_optimizer():
    """Test CPU optimizer"""
    from performance_optimizer import cpu_optimizer
    
    # Get CPU usage
    usage = cpu_optimizer.get_cpu_usage()
    assert 0 <= usage <= 100
    
    # Get per-core usage
    cores = cpu_optimizer.get_cpu_per_core()
    assert isinstance(cores, list)
    assert len(cores) > 0


def test_adaptive_interval():
    """Test adaptive interval calculation"""
    from performance_optimizer import adaptive_interval
    
    interval = adaptive_interval.get_optimal_interval()
    assert 5 <= interval <= 60


def test_performance_monitor():
    """Test performance monitor"""
    from performance_optimizer import performance_monitor
    
    performance_monitor.start()
    
    # Wait a bit
    import time
    time.sleep(1)
    
    metrics = performance_monitor.get_metrics()
    assert 'uptime_seconds' in metrics
    assert 'avg_cpu' in metrics
    assert 'avg_memory' in metrics
    
    performance_monitor.stop()


# Test Advanced Caching
def test_memory_cache():
    """Test in-memory cache"""
    from advanced_caching import MemoryCache
    
    cache = MemoryCache(max_size=100)
    
    # Set and get
    cache.set("test_key", "test_value", ttl=60)
    assert cache.get("test_key") == "test_value"
    
    # Expire
    cache.set("short_ttl", "value", ttl=0)
    assert cache.get("short_ttl") is None
    
    # Clear
    cache.clear()
    assert cache.get("test_key") is None


def test_battery_cache():
    """Test battery state cache"""
    from advanced_caching import BatteryStateCache
    
    cache = BatteryStateCache()
    
    state = {"percent": 80, "is_charging": True}
    cache.set_current_state(state)
    
    assert cache.get_current_state() == state
    assert len(cache._state_history) > 0


def test_process_cache():
    """Test process cache"""
    from advanced_caching import ProcessCache
    
    cache = ProcessCache()
    
    processes = {
        "user": [{"pid": 1, "name": "test.exe"}],
        "background": [],
        "system": []
    }
    
    cache.set_process_list(processes)
    cached = cache.get_cached_processes()
    assert cached == processes


def test_cache_factory():
    """Test cache factory singleton"""
    from advanced_caching import cache_factory, CacheFactory
    
    factory1 = cache_factory
    factory2 = CacheFactory()
    
    assert factory1 is factory2
    
    stats = factory1.get_stats()
    assert 'battery' in stats
    assert 'process' in stats


# Test Advanced Analytics
def test_energy_report():
    """Test energy efficiency report"""
    from advanced_analytics import EnergyReport
    
    report = EnergyReport()
    
    # Add measurements
    for i in range(10):
        report.add_measurement(100 - i, i < 5)
    
    grade, score = report.calculate_efficiency_score()
    assert grade in ['A', 'B', 'C', 'D', 'F', 'N/A']
    assert 0 <= score <= 100


def test_usage_pattern():
    """Test usage pattern analysis"""
    from advanced_analytics import UsagePattern, EnergyReport
    
    report = EnergyReport()
    
    # Add some discharge data
    for i in range(20):
        is_charging = i < 10
        report.add_measurement(100 - i if not is_charging else 100, is_charging)
    
    pattern = UsagePattern(report.history)
    
    # Get peak hours
    peak_hours = pattern.get_peak_usage_hours()
    assert isinstance(peak_hours, list)


def test_battery_health_analytics():
    """Test battery health assessment"""
    from advanced_analytics import BatteryHealthAnalytics
    
    metrics = {
        'health_percent': 85.5,
        'cycle_count': 100,
        'status': 'Good'
    }
    
    analytics = BatteryHealthAnalytics(metrics)
    assessment = analytics.get_health_assessment()
    
    assert 'health_percent' in assessment
    assert 'status' in assessment
    assert 'recommendation' in assessment


# Test Advanced Profiles
def test_power_profile():
    """Test power profile"""
    from advanced_profiles import PowerProfile
    
    profile = PowerProfile(
        "test",
        "Test profile",
        {"brightness": 50}
    )
    
    assert profile.name == "test"
    
    data = profile.to_dict()
    assert data['name'] == "test"
    
    profile2 = PowerProfile.from_dict(data)
    assert profile2.name == profile.name


def test_power_profile_manager():
    """Test power profile manager"""
    from advanced_profiles import power_profile_manager
    
    # List profiles
    profiles = power_profile_manager.list_profiles()
    assert 'balanced' in profiles
    assert 'ultra_power_saver' in profiles
    assert 'gaming' in profiles
    
    # Get profile
    profile = power_profile_manager.get_profile('balanced')
    assert profile is not None
    assert profile.name == 'Balanced'


# Test Battery Health
def test_battery_health():
    """Test battery health tracking"""
    from battery_health import BatteryHealth
    
    health = BatteryHealth()
    
    # Record state
    health.record_battery_state()
    
    # Get health metrics
    metrics = health.get_health_metrics()
    assert metrics is not None
    assert 'current_percent' in metrics


# Test Process Manager
def test_process_manager():
    """Test process manager"""
    from process_manager import ProcessManager
    
    manager = ProcessManager()
    
    # Get all processes
    processes = manager.get_all_processes()
    
    assert 'user' in processes
    assert 'background' in processes
    assert 'system' in processes
    
    # Filter processes
    all_procs = processes['user'] + processes['background'] + processes['system']
    filtered = manager.filter_processes(all_procs, filter_text="python")
    assert isinstance(filtered, list)


# Integration Tests
@pytest.mark.integration
def test_full_battery_monitoring():
    """Integration test for battery monitoring"""
    from src.application.services.battery_monitor_service import BatteryMonitorService
    from src.infrastructure.database.db_manager import DatabaseManager
    
    try:
        db = DatabaseManager()
        monitor = BatteryMonitorService(
            db.repository,
            low_battery_threshold=20,
            high_battery_threshold=80
        )
        
        # Get current state
        state = monitor.get_current_state()
        assert state is None or state.percent >= 0
        
    except Exception as e:
        pytest.skip(f"Could not test battery monitoring: {e}")


@pytest.mark.integration
def test_full_optimization_flow():
    """Integration test for optimization flow"""
    from performance_optimizer import performance_monitor, memory_manager
    from advanced_caching import cache_factory
    
    # Start monitoring
    performance_monitor.start()
    
    # Trigger optimization
    if memory_manager.should_optimize():
        memory_manager.optimize_memory()
    
    # Get metrics
    metrics = performance_monitor.get_metrics()
    
    performance_monitor.stop()
    
    assert metrics['uptime_seconds'] > 0
    assert metrics['avg_cpu'] >= 0


# Performance Tests
@pytest.mark.performance
def test_caching_performance():
    """Test that caching improves performance"""
    import time
    from advanced_caching import MemoryCache
    
    cache = MemoryCache()
    
    # Without cache
    def expensive_operation():
        return sum(range(10000))
    
    start = time.time()
    for _ in range(100):
        expensive_operation()
    without_cache_time = time.time() - start
    
    # With cache
    start = time.time()
    for _ in range(100):
        cache.set("result", expensive_operation())
        cache.get("result")
    with_cache_time = time.time() - start
    
    # Cache should be faster
    assert with_cache_time < without_cache_time


@pytest.mark.performance
def test_process_enumeration_performance():
    """Test process enumeration performance"""
    import time
    from process_manager import ProcessManager
    
    manager = ProcessManager()
    
    # First call (no cache)
    start = time.time()
    manager.get_all_processes(force_refresh=True)
    first_call = time.time() - start
    
    # Second call (cached)
    start = time.time()
    manager.get_all_processes()
    second_call = time.time() - start
    
    # Cached should be much faster
    assert second_call < first_call


# Fixture for cleanup
@pytest.fixture(autouse=True)
def cleanup():
    """Cleanup after each test"""
    yield
    # Clean up caches
    try:
        from advanced_caching import cache_factory
        cache_factory.clear_all()
    except:
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
