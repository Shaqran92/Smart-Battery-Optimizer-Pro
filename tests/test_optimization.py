"""
Unit tests for Smart Battery Optimizer v4.0
"""

import sys
from pathlib import Path

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))


# Test Performance Optimizer
def test_memory_manager():
    """Test memory manager"""
    from performance_optimizer import memory_manager

    stats = memory_manager.get_memory_stats()
    assert 0 <= stats["system_used_percent"] <= 100
    memory_manager.cache_set("expired", 1, ttl=-1)
    memory_manager.optimize_memory()
    assert memory_manager.cache_get("expired") is None


def test_cpu_optimizer():
    from setup_config import detect_machine_spec

    assert detect_machine_spec() in {"ultra_low", "low", "balanced", "high", "medium"}


def test_adaptive_interval():
    from performance_optimizer import AdaptiveInterval

    interval = AdaptiveInterval()
    interval.adjust(0)
    assert interval.get_optimal_interval() == 0.5
    interval.adjust(1)
    assert interval.get_optimal_interval() == 5


def test_performance_monitor():
    from performance_optimizer import PerformanceMonitor

    monitor = PerformanceMonitor()
    monitor.start()
    assert monitor.is_running()
    assert monitor.track_time("sample")(lambda: 3)() == 3
    assert monitor.get_metrics()["sample"] >= 0
    monitor.stop()
    assert not monitor.is_running()


def test_memory_cache():
    """Test in-memory cache"""
    from advanced_caching import Cache

    cache = Cache()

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
    from utils.cache import battery_cache

    state = {"percent": 80, "is_charging": True}
    battery_cache.set("current", state)
    assert battery_cache.get("current") == state


def test_process_cache():
    from advanced_caching import cache_factory

    cache = cache_factory.get_cache("process")
    processes = {"user": [{"pid": 1, "name": "test.exe"}]}
    cache.set("snapshot", processes)
    assert cache.get("snapshot") == processes


def test_cache_factory():
    from advanced_caching import cache_factory

    assert cache_factory.get_cache("battery") is cache_factory.get_cache("battery")
    assert cache_factory.get_cache("battery") is not cache_factory.get_cache("process")


def test_energy_report():
    from analytics_ml import MLAnalytics

    score = MLAnalytics().calculate_energy_score({"health_percent": 85})
    assert 0 <= score["total_score"] <= 100


def test_usage_pattern():
    from analytics_ml import MLAnalytics

    analytics = MLAnalytics()
    analytics.add_sample({"battery_percent": 88})
    assert (
        sum(entry["sample_count"] for entry in analytics.get_usage_heatmap().values())
        == 1
    )


def test_battery_health_analytics():
    from src.infrastructure.ml import SimpleMLPredictor

    prediction = SimpleMLPredictor().predict_health_degradation(85.5, 100, {})
    assert prediction["health_status"] == "Good"
    assert prediction["risk_factors"]


def test_power_profile():
    from profiles import BatteryProfile

    manager = BatteryProfile()
    manager.create_custom_profile("test", "Test profile", {"brightness": 50})
    assert BatteryProfile().get_profile("test")["settings"]["brightness"] == 50


def test_power_profile_manager():
    from profiles import BatteryProfile

    manager = BatteryProfile()
    assert {
        "balanced",
        "ultra_power_saver",
        "maximum_performance",
    } <= manager.get_all_profiles().keys()
    assert manager.get_profile("balanced")["name"] == "Balanced"
    assert manager.get_profile("missing") is None


def test_battery_health(monkeypatch):
    from types import SimpleNamespace

    from battery_health import BatteryHealth

    monkeypatch.setattr(
        "psutil.sensors_battery",
        lambda: SimpleNamespace(percent=73, power_plugged=False, secsleft=300),
    )
    health = BatteryHealth()
    health.record_battery_state()
    assert health.get_health_metrics()["current_percent"] == 73
    assert health.repository.get_latest_state().percent == 73


def test_process_manager():
    """Test process manager"""
    from process_manager import ProcessManager

    manager = ProcessManager()

    # Get all processes
    processes = manager.get_all_processes()

    assert "user" in processes
    assert "background" in processes
    assert "system" in processes

    # Filter processes
    all_procs = processes["user"] + processes["background"] + processes["system"]
    filtered = manager.filter_processes(all_procs, filter_text="python")
    assert isinstance(filtered, list)


# Integration Tests
@pytest.mark.integration
def test_full_battery_monitoring():
    """Integration test for battery monitoring"""
    from unittest.mock import patch

    from src.application.services.battery_monitor_service import BatteryMonitorService
    from src.domain.entities import BatteryState
    from src.infrastructure.database import SQLiteBatteryRepository
    from src.infrastructure.database.db_manager import DatabaseManager

    repository = SQLiteBatteryRepository(DatabaseManager())
    monitor = BatteryMonitorService(repository)
    sample = BatteryState(42, False, False)
    monitor.subscribe(lambda state: monitor._stop_event.set())
    with patch.object(monitor, "_read_battery_state", return_value=sample):
        monitor.start()
        assert monitor._stop_event.wait(3)
        monitor.stop()
    assert repository.get_latest_state().percent == 42


@pytest.mark.integration
def test_full_optimization_flow(monkeypatch):
    from optimizer import BatteryOptimizer

    optimizer = BatteryOptimizer()
    monkeypatch.setattr(optimizer, "optimize_memory", lambda: True)
    assert optimizer.run_full_optimization({"optimize_memory": True})
    assert optimizer.optimization_results["actions"] == {"optimize_memory": True}


@pytest.mark.performance
def test_caching_performance():
    from unittest.mock import Mock

    from advanced_caching import cached

    compute = Mock(return_value=123)

    @cached("test")
    def load():
        return compute()

    for _ in range(100):
        assert load() == 123
    compute.assert_called_once()


@pytest.mark.performance
def test_process_enumeration_performance():
    from unittest.mock import patch

    from process_manager import ProcessManager

    manager = ProcessManager()
    with patch("psutil.process_iter", return_value=[]) as enumerate_processes:
        manager.get_all_processes(force_refresh=True)
        manager.get_all_processes()
        enumerate_processes.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
