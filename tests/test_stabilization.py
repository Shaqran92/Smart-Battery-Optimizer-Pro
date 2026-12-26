from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


def test_config_transaction(tmp_path, monkeypatch):
    from config import Config

    settings = Config(tmp_path)
    settings.set("battery", "low_threshold", value=37)
    settings.reset_to_defaults()
    assert Config(tmp_path).get("battery", "low_threshold") == 20
    previous = settings.config_file.read_bytes()
    with pytest.raises(ValueError):
        settings.save_config({"battery": {"low_threshold": 99}})
    monkeypatch.setattr("os.replace", Mock(side_effect=OSError("disk failure")))
    with pytest.raises(OSError):
        settings.set("battery", "low_threshold", value=32)
    assert previous == settings.config_file.read_bytes()
    assert settings.get("battery", "low_threshold") == 20


def test_history_migration_and_clear(tmp_path):
    import json

    from battery_health import BatteryHealth

    folder = tmp_path / ".battery_optimizer"
    folder.mkdir(exist_ok=True)
    sample = {
        "timestamp": datetime.now().isoformat(),
        "percent": 55,
        "power_plugged": False,
        "secsleft": 123,
    }
    (folder / "battery_history.json").write_text(json.dumps({"records": [sample]}))
    health = BatteryHealth()
    assert BatteryHealth().repository.get_states_count() == 1
    health.record_battery_state(dict(sample, power_plugged=True))
    assert health.repository.weekly_summary(datetime.now())[0]["samples"] == 2
    health.clear_history()
    assert not BatteryHealth().history["records"]


def test_real_measurements_only():
    from analytics_ml import MLAnalytics
    from battery_health import BatteryHealth

    health = BatteryHealth()
    health.get_cpu_temperature = Mock(return_value=90)
    info = {
        "percent": 50,
        "power_plugged": False,
        "secsleft": 9000,
        "full_charge_capacity": 50000,
    }
    metrics = health.get_health_metrics(info)
    assert metrics["temperature"] is None and metrics["health_percent"] is None
    assert metrics["discharge_rate"] == 10
    analytics = MLAnalytics()
    assert (
        analytics.predict_battery_life(50, 10, full_capacity_mwh=50000)[
            "hours_remaining"
        ]
        == 2.5
    )
    assert (
        analytics.predict_battery_life(50, 10, plugged=True)["hours_remaining"] is None
    )
    assert analytics.get_prediction_accuracy()["completed_predictions"] == 0
    analytics._prediction_history.append(
        {"target_time": datetime.now(), "predicted_value": 52, "actual_value": None}
    )
    analytics.add_sample({"battery_percent": 50})
    assert analytics.get_prediction_accuracy()["avg_error"] == 2


def test_optimizer_outcomes(monkeypatch):
    from optimizer import BatteryOptimizer

    optimizer = BatteryOptimizer()
    volume = Mock(return_value=True)
    monkeypatch.setattr(optimizer, "set_volume_level", volume)
    monkeypatch.setattr(optimizer, "reduce_screen_brightness", lambda level: False)
    assert not optimizer.run_full_optimization(
        {"reduce_brightness": True, "reduce_volume": False}
    )
    volume.assert_not_called()
    assert optimizer.optimization_results["status"] == "failed"
    assert not optimizer.run_full_optimization(
        {"reduce_brightness": True, "reduce_volume": True}
    )
    assert optimizer.optimization_results["status"] == "partial"
    optimizer.optimization_started.connect(optimizer.stop_optimization)
    assert not optimizer.run_full_optimization({"reduce_volume": True})
    assert optimizer.optimization_results["status"] == "cancelled"
    volume.assert_called_once()


def test_api_contract():
    from fastapi.testclient import TestClient

    from src.presentation.api.main import app, get_battery_service

    app.dependency_overrides[get_battery_service] = lambda: {
        "psutil": SimpleNamespace(sensors_battery=lambda: None)
    }
    try:
        with TestClient(app) as client:
            assert client.get("/api/v1/battery/status").status_code == 404
            assert client.post("/api/v1/optimize", json={}).status_code == 501
            for endpoint in ("energy-score", "battery/health", "alerts", "history"):
                assert client.get("/api/v1/" + endpoint).status_code == 503

            def predict(cycles):
                return client.post(
                    "/api/v1/predictions/health",
                    json={
                        "current_health": 95,
                        "cycle_count": 100,
                        "cycles_per_month": cycles,
                    },
                ).json()

            assert (
                predict(1)["months_to_80_percent"]
                > predict(100)["months_to_80_percent"]
            )
            assert predict(10)["months_to_50_percent"] > 0
    finally:
        app.dependency_overrides.clear()


def test_scheduler_once(qapp):
    from config import config
    from scheduler import TaskScheduler

    scheduler = TaskScheduler()
    scheduler.start()
    scheduler.add_task("sample", "battery_check", datetime.now().strftime("%H:%M"))
    fired = []
    scheduler.task_triggered.connect(lambda _, task: fired.append(task["id"]))
    scheduler.check_tasks()
    scheduler.check_tasks()
    assert len(fired) == 1 and config.get("scheduler", "enabled")
    scheduler.stop()
    assert not config.get("scheduler", "enabled")


def test_desktop(qtbot, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox

    from ui.main_window import BatteryOptimizerMainWindow

    monkeypatch.setattr("psutil.sensors_battery", lambda: None)
    monkeypatch.setattr(
        "subprocess.run",
        Mock(return_value=SimpleNamespace(returncode=1, stdout="", stderr="")),
    )
    monkeypatch.setattr("ui.main_window.check_admin_for_feature", lambda *args: False)
    monkeypatch.setattr(QMessageBox, "warning", Mock())
    window = BatteryOptimizerMainWindow()
    qtbot.addWidget(window)
    window.show()
    qtbot.waitUntil(lambda: not window.sampling)
    window.receive_sample(
        {
            "timestamp": datetime.now().isoformat(),
            "percent": 60,
            "power_plugged": False,
            "secsleft": 3600,
            "health_percent": 90,
            "full_charge_capacity": 45000,
            "design_capacity": 50000,
            "cycle_count": 60,
        }
    )
    for index in range(16):
        window.change_page(index)
        assert window.stacked_widget.currentIndex() == index
    from config import config
    from ui.settings_dialog import SettingsDialog

    monkeypatch.setattr(QMessageBox, "information", Mock())
    dialog = SettingsDialog(window)
    dialog.low_threshold_spin.setValue(35)
    dialog.notif_low_battery_toggle.setChecked(True)
    dialog.save_settings()
    assert config.get("battery", "low_threshold") == 35
    notify = Mock()
    monkeypatch.setattr(window.notification_manager, "notify_low_battery", notify)
    sample = {
        "timestamp": datetime.now().isoformat(),
        "percent": 34,
        "power_plugged": False,
        "secsleft": 3000,
    }
    window.receive_sample(sample)
    window.receive_sample(sample)
    notify.assert_called_once_with(34)
    window.optimization_widget.opt_clear_temp.toggle.setChecked(True)
    window.optimization_widget.start_optimization()
    assert window.optimization_widget.optimize_btn.isEnabled()
    assert not window.optimization_widget.is_optimizing
    monkeypatch.setattr(window.optimizer, "optimize_memory", lambda: True)
    window.on_scheduled_task("Memory", {"type": "memory_cleanup"})
    qtbot.waitUntil(lambda: not window.busy)
    assert window.optimizer.optimization_results["status"] == "completed"
    window.change_page(6)
    assert window.power_monitor_widget._update_timer.isActive()
    window.change_page(5)
    assert "Insights refreshed" in window.status_bar.currentMessage()
    window.clear_history()
    assert window.battery_health_widget.history_chart.series.count() == 0
    window.hide()
    window.tray_icon.hide()
    window.battery_timer.stop()
    qtbot.waitUntil(lambda: not window.dashboard_widget.hardware_pending)
    from PyQt6.QtCore import QThreadPool

    assert QThreadPool.globalInstance().waitForDone(10000)
    qtbot.wait(10)


def test_cleanup_only_reviewed_unchanged_files(tmp_path):
    import os
    import time

    from optimizer import BatteryOptimizer

    root = tmp_path / "AppData/Local/Temp"
    root.mkdir(parents=True)
    stale, changed, unselected, recent = [
        root / f"{name}.tmp" for name in ("stale", "changed", "other", "new")
    ]
    for file in (stale, changed, unselected, recent):
        file.write_bytes(b"original")
        if file != recent:
            os.utime(file, (time.time() - 800000,) * 2)
    optimizer = BatteryOptimizer()
    candidates = list(optimizer.cleanup_candidates())
    assert len(candidates) == 3
    selected = [item for item in candidates if item[0] != str(unselected)]
    changed.write_bytes(b"updated content")
    assert optimizer.clear_temp_files(selected) == (1, 8)
    assert (
        not stale.exists()
        and changed.exists()
        and unselected.exists()
        and recent.exists()
    )


def test_protected_processes_and_plan_restore(monkeypatch):
    from optimizer import BatteryOptimizer
    from process_manager import can_terminate

    assert not can_terminate(21, "CODE.EXE")
    assert not can_terminate(21, "System")
    assert not can_terminate(4, "app.exe")
    optimizer = BatteryOptimizer()
    monkeypatch.setattr(
        optimizer,
        "active_plan",
        Mock(side_effect=["previous", "next", "next", "previous"]),
    )
    run = Mock()
    monkeypatch.setattr("subprocess.run", run)
    assert optimizer.activate_plan("next")
    assert optimizer.restore_plan()
    assert run.call_args.args[0][-1] == "previous"


def test_real_api_history(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from battery_health import BatteryHealth
    from src.presentation.api.main import app

    monkeypatch.setenv("BATTERY_DATA_DIR", str(tmp_path / ".battery_optimizer"))
    health = BatteryHealth()
    health.record_battery_state(
        {
            "timestamp": datetime.now().isoformat(),
            "percent": 60,
            "power_plugged": True,
            "design_capacity": 50000,
            "full_charge_capacity": 45000,
            "health_percent": 90,
            "cycle_count": 50,
        }
    )
    with TestClient(app) as client:
        assert client.get("/api/v1/insights").json()["windows"] == 0
        assert client.get("/api/v1/history").json()["record_count"] == 1
        assert client.get("/api/v1/battery/health").json()["health_percent"] == 90
        assert client.get("/api/v1/alerts").json() == []
        assert client.get("/api/v1/history?days=-1").status_code == 422


def test_scheduler_same_minute_and_restart(qapp):
    from scheduler import TaskScheduler

    scheduler = TaskScheduler()
    fired = []
    scheduler.task_triggered.connect(lambda name, task: fired.append(task["id"]))
    for kind in ("battery_check", "memory_cleanup"):
        scheduler.add_task("Same label", kind, datetime.now().strftime("%H:%M"))
    scheduler.check_tasks()
    assert len(set(fired)) == 2
    restarted = TaskScheduler()
    restarted.task_triggered.connect(lambda name, task: fired.append(task["id"]))
    restarted.check_tasks()
    assert len(fired) == 2
    restarted.remove_task(fired[0])
    assert [task["id"] for task in restarted.tasks] == [fired[1]]


def test_legacy_history_transaction(tmp_path):
    import json

    from src.infrastructure.database import DatabaseManager, SQLiteBatteryRepository

    repository = SQLiteBatteryRepository(DatabaseManager())
    legacy = tmp_path / "history.json"
    record = {
        "timestamp": datetime.now().isoformat(),
        "percent": 25,
        "power_plugged": False,
    }
    legacy.write_text(json.dumps({"records": [record, dict(record, percent=105)]}))
    with pytest.raises(ValueError):
        repository.import_history(legacy)
    assert repository.get_states_count() == 0
    legacy.write_text(json.dumps({"records": [record]}))
    repository.import_history(legacy)
    assert repository.get_states_count() == 1
