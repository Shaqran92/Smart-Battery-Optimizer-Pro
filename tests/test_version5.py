from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest

from battery_health import BatteryHealth
from config import Config
from operations import Journal, atomic_text
from src.session_report import build_report, sessions


def reading(i=0, plan="Balanced"):
    return {
        "timestamp": (
            datetime.now() - timedelta(hours=6) + timedelta(minutes=i * 5)
        ).isoformat(),
        "percent": 90 - i % 4,
        "power_plan": plan,
        "cpu_load": 15,
        "power_plugged": False,
    }


def test_config_conflict(tmp_path):
    first, other = Config(tmp_path), Config(tmp_path)
    first.set("battery", "low_threshold", value=17)
    with pytest.raises(OSError):
        other.set("battery", "high_threshold", value=86)
    other.set("battery", "high_threshold", value=86)
    assert Config(tmp_path).get("battery", "low_threshold") == 17


def test_scheduler_competing_claims(qapp, monkeypatch):
    from config import config
    from scheduler import TaskScheduler

    a = TaskScheduler()
    a.add_task("Check", "battery_check", datetime.now().strftime("%H:%M"))
    b = TaskScheduler()
    claimed = []
    for scheduler in (a, b):
        scheduler.task_triggered.connect(lambda name, task: claimed.append(name))
        scheduler.check_tasks()
    assert claimed == ["Check"]
    monkeypatch.setattr(config, "set", Mock(side_effect=OSError))
    with pytest.raises(OSError):
        a.toggle_task(a.tasks[0]["id"], False)
    assert a.tasks[0]["enabled"]


def test_lock_retry(qtbot, qapp):
    from history_writer import HistoryWriter

    h = BatteryHealth()
    writer = HistoryWriter(h, qapp)
    with h.repository.db.get_connection() as c:
        c.execute("BEGIN IMMEDIATE")
        writer.submit(reading())
        qtbot.waitUntil(lambda: writer.failures > 0, timeout=5000)
        assert not h.history["records"]
    qtbot.waitUntil(lambda: not writer.queue, timeout=5000)
    assert h.repository.get_states_count() == 1
    writer.clear()
    h.record_battery_state(reading(), 0)
    assert h.repository.get_states_count() == 0


def test_atomic_sample_rollback():
    h = BatteryHealth()
    with pytest.raises(KeyError):
        h.record_battery_state(dict(reading(), health_percent=90))
    assert h.repository.get_states_count() == 0


def test_session_boundaries_and_comparison():
    h = BatteryHealth()
    rows = [reading(i, "Plan A" if i < 12 else "Plan B") for i in range(24)]
    for r in rows:
        h.record_battery_state(r)
    data = build_report(h.repository.db)
    assert len(data["sessions"]) == 6
    assert len(data["plans"]) == 2
    assert all(r["comparable"] and r["rate"] == 12 for r in data["plans"])
    rows[1]["timestamp"] = "invalid"
    rows[6]["power_plugged"] = True
    runs, invalid = sessions(rows)
    assert invalid == 1 and len(runs) == 4


def test_review_persists(tmp_path, monkeypatch):
    from change_review import restore

    j = Journal()
    saved = {"Display policy": ["scheme", 80, 55], "Volume": 21}
    j.begin(saved, {"Volume": 50})
    restored = Journal().entries[-1]["remaining"]
    opt = Mock()
    opt.set_volume_level.return_value = False
    assert not restore(opt, restored)
    opt.set_display_policy.assert_called_once_with("scheme", 80, 55)
    assert restored == {"Volume": 21}
    j.finish("Incomplete", restored)
    assert Journal().entries[-1]["remaining"] == restored
    old = j.file.read_bytes()
    monkeypatch.setattr("operations.os.replace", Mock(side_effect=PermissionError))
    with pytest.raises(PermissionError):
        atomic_text(j.file, "bad")
    assert j.file.read_bytes() == old


def test_real_chart_timestamps(qtbot):
    from ui.analytics_charts_widget import AnalyticsChartsWidget

    w = AnalyticsChartsWidget()
    qtbot.addWidget(w)
    first = reading()
    w.record_battery(first)
    w.record_battery(first)
    assert w.bat_chart.data == [90]
    w.record_battery(None)
    assert w.bat_chart.data == [90, None]
    assert "No reading" in w.bat_chart.describe(1)
    w.pause.click()
    w.record_battery(reading(2))
    assert w.bat_chart.data == [90, None]


def test_v5_routes(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from src.presentation.api.main import app

    monkeypatch.setenv("BATTERY_DATA_DIR", str(tmp_path / ".battery_optimizer"))
    h = BatteryHealth()
    with TestClient(app) as c:
        assert c.get("/ready").status_code == 503
        for i in range(4):
            h.record_battery_state(
                dict(
                    reading(i),
                    health_percent=90,
                    design_capacity=50000,
                    full_charge_capacity=45000,
                    cycle_count=11,
                )
            )
        assert c.get("/ready").status_code == 200
        assert c.get("/api/v1/energy-score").status_code == 200
        assert c.get("/api/v1/sessions").json()["sessions"][0]["rate"] == 12
        assert c.get("/api/v1/sessions?days=366").status_code == 422


def test_read_only(monkeypatch):
    from operations import monitoring_only
    from ui.main_window import BatteryOptimizerMainWindow

    monkeypatch.setenv("SBOP_MONITOR_ONLY", "1")
    window = Mock(readonly=monitoring_only())
    window.blocked.return_value = True
    BatteryOptimizerMainWindow.start_optimization(window, {"clear_temp": True})
    window.begin_selected.assert_not_called()
    window.blocked.assert_called_once()


@pytest.mark.parametrize("current", ["new", "manual"])
def test_trial_guards_external_switch(current):
    from ui.main_window import BatteryOptimizerMainWindow

    window = Mock(
        trial=("old", "new", 0),
        busy=False,
        closing=False,
        saved_settings={"Plan": "old"},
    )
    window.optimizer.active_plan.return_value = current
    window.run_change.side_effect = lambda action, callback: action()
    BatteryOptimizerMainWindow.check_trial(window)
    assert window.trial is None
    if current == "new":
        window.optimizer.activate_plan.assert_called_once_with("old")
        assert not window.saved_settings
    else:
        window.optimizer.activate_plan.assert_not_called()
        assert window.saved_settings


def test_studio(qtbot):
    from ui.studio import Studio

    h = BatteryHealth()
    for i in range(24):
        h.record_battery_state(reading(i))
    owner = Mock(battery_health=h, readonly=False, saved_settings={}, journal=Journal())
    w = Studio(owner)
    qtbot.addWidget(w)
    w.show()
    w.refresh()
    qtbot.waitUntil(lambda: w.data is not None)
    assert w.table.rowCount() == 6
    assert w.table.columnCount() == 8
    assert w.data["sessions"][-1]["absolute_error"] == 0
    for index in range(7):
        w.tabs.setCurrentIndex(index)
        assert w.table.columnCount() > 0
    w.tabs.setCurrentIndex(4)
    w.cost()
    assert w.clock.isActive()
    w.hide()
    assert not w.clock.isActive()


def test_one_step_does_not_predict():
    from analytics_ml import MLAnalytics

    model = MLAnalytics()
    for i in range(6):
        model._history.append(
            {
                "timestamp": datetime.now() - timedelta(minutes=5 - i),
                "is_charging": False,
                "battery_percent": 80 - int(i == 5),
            }
        )
    assert model.predict_battery_trend() is None


def test_mixed_history():
    from src.insights import discharge_windows

    data = [reading(i) for i in range(4)]
    data[-1]["timestamp"] = (
        datetime.fromisoformat(data[-1]["timestamp"]).astimezone().isoformat()
    )
    assert len(list(discharge_windows(data))) == 1
    data[2]["timestamp"] = "invalid"
    assert not list(discharge_windows(data))


def test_legacy_elevation_denied(monkeypatch):
    import admin_utils

    shell = Mock()
    shell.shell32.ShellExecuteW.return_value = 5
    monkeypatch.setattr(admin_utils, "is_admin", lambda: False)
    monkeypatch.setattr(admin_utils.ctypes, "windll", shell, raising=False)
    assert admin_utils.run_as_admin() is False


def test_chart_pan(qtbot):
    from PyQt6.QtCore import Qt

    from ui.analytics_charts_widget import LineChart

    w = LineChart()
    qtbot.addWidget(w)
    w.set_data(range(30))
    w.windowed(20, 5)
    assert w.data == list(range(20, 25))
    qtbot.keyClick(w, Qt.Key.Key_Home)
    assert len(w.data) == 30


def test_exit_never_launches_tray_alert():
    from ui.main_window import BatteryOptimizerMainWindow

    window = Mock(closing=True)
    event = Mock()
    BatteryOptimizerMainWindow.closeEvent(window, event)
    event.accept.assert_called_once()
    window.notification_manager.send_notification.assert_not_called()
    BatteryOptimizerMainWindow.record_alert(window, "Exiting", "")
    window.add_event.assert_not_called()
