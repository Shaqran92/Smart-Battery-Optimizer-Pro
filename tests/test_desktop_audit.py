import csv
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import cpu_sampling
from change_review import describe, restore


def test_machine_cpu_and_idle():
    assert cpu_sampling.cpu_share(155.7, 8) == 19.46
    assert cpu_sampling.cpu_share(940, 8) == 100
    assert cpu_sampling.cpu_share(-1, 8) == 0
    assert cpu_sampling.cpu_share(None, 8) is None
    assert cpu_sampling.idle(0, None)
    assert cpu_sampling.idle(999, "System Idle Process")


def test_sample_skips_counter_reset_and_reused_pid(monkeypatch):
    before = {
        (1, 1): (2, "reset", None),
        (2, 1): (1, "old", None),
        (3, 1): (1, "ok", None),
    }
    after = {
        (1, 1): (1, "reset", None),
        (2, 2): (4, "new", None),
        (3, 1): (2, "ok", None),
    }
    monkeypatch.setattr(cpu_sampling, "snapshot", Mock(side_effect=[before, after]))
    monkeypatch.setattr(
        cpu_sampling,
        "time",
        SimpleNamespace(sleep=Mock(), monotonic=Mock(side_effect=[1, 2])),
    )
    monkeypatch.setattr(cpu_sampling.psutil, "cpu_count", Mock(return_value=4))
    _total, rows = cpu_sampling.sample()
    assert [(r["pid"], r["cpu_percent"]) for r in rows] == [(3, 25)]


def test_preview_and_partial_restore():
    optimizer = Mock()
    optimizer.activate_plan.return_value = True
    optimizer.set_volume_level.return_value = False
    saved = {"Plan": "balanced", "Volume": 12}
    assert "cannot restore" in describe({}, {"Volume": 10})
    assert not restore(optimizer, saved)
    assert saved == {"Volume": 12}


def test_profile_validation_rename_and_removal(qtbot):
    from profiles import BatteryProfile
    from ui.profiles_widget import CreateProfileDialog, ProfilesWidget

    manager = BatteryProfile()
    page = ProfilesWidget(manager)
    qtbot.addWidget(page)
    dialog = CreateProfileDialog(page)
    dialog.name_input.setText("  ")
    dialog.desc_input.setText("Preserve this")
    dialog.accept()
    assert dialog.error_label.text()
    assert dialog.desc_input.text() == "Preserve this"
    dialog.name_input.setText("Audit Test")
    dialog.accept()
    assert BatteryProfile().get_profile("audit_test")["name"] == "Audit Test"
    dialog.edit_id = "audit_test"
    dialog.name_input.setText("Office Work")
    dialog.accept()
    assert BatteryProfile().get_profile("audit_test")["name"] == "Office Work"
    assert manager.delete_custom_profile("audit_test")
    assert "audit_test" not in BatteryProfile().get_all_profiles()


def test_health_reports_and_csv(qtbot, monkeypatch, tmp_path):
    from PyQt6.QtWidgets import QFileDialog, QMessageBox

    from ui.reports_widget import ReportsWidget

    widget = ReportsWidget()
    qtbot.addWidget(widget)
    widget.metrics = {
        "timestamp": "2026-12-26T12:00:00",
        "percent": 88,
        "power_plugged": True,
        "secsleft": 3600,
        "cycle_count": 1479,
        "health_percent": 74.9,
        "full_charge_capacity": 33700,
        "design_capacity": 45000,
    }
    widget.generate_health_report()
    preview = widget.preview_text.toPlainText()
    for value in ("74.9%", "1479", "33700 mWh", "45000 mWh", "Saved to"):
        assert value in preview
    assert "Time Remaining" not in preview
    path = tmp_path / "data.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(path), ""))
    monkeypatch.setattr(QMessageBox, "information", Mock())
    widget.export_csv()
    with path.open(encoding="utf-8-sig") as stream:
        rows = dict(csv.reader(stream))
    assert rows["battery_timestamp"] == widget.metrics["timestamp"]
    assert rows["battery_cycle_count"] == "1479"


def test_unknown_temperature(qtbot):
    from ui.temperature_widget import TemperatureWidget

    widget = TemperatureWidget()
    qtbot.addWidget(widget)
    widget.show_temperature(90)
    widget.show_temperature(None)
    assert widget.temp_stats["throttle"].text() == "Unknown"
    assert widget.temp_stats["zone"].text() == "Unknown"


def test_scheduler_skips_missed_occurrences():
    from scheduler import next_run

    now = datetime(2026, 12, 21, 10)
    task = {"time": "09:00", "weekdays": [0]}
    assert next_run(task, now) == datetime(2026, 12, 28, 9)
    assert next_run({**task, "enabled": False}, now) is None


def test_optimization_starts_unchecked(qtbot):
    from ui.optimization_widget import OptimizationWidget

    widget = OptimizationWidget()
    qtbot.addWidget(widget)
    assert not any(
        value.toggle.isChecked()
        for key, value in vars(widget).items()
        if key.startswith("opt_")
    )


def test_plan_specific_rollback():
    from change_review import capture

    optimizer = Mock()
    optimizer.active_plan.return_value = "original"
    optimizer.power_indices.return_value = (100, 90)
    targets = {"Plan": "Balanced", "Processor limit on battery": 55}
    saved = capture(optimizer, targets)
    scheme = "381b4222-f694-41f0-9685-ff5bb260df2e"
    assert saved["Processor limit on battery"] == (scheme, 90)
    assert "90% → 55%" in describe(saved, targets)
    assert restore(optimizer, saved)
    optimizer.set_dc_limit.assert_called_once_with(
        "SUB_PROCESSOR", "PROCTHROTTLEMAX", 90, scheme
    )


def test_power_setting_readback(monkeypatch):
    from optimizer import BatteryOptimizer

    run = Mock(
        return_value=SimpleNamespace(stdout="minimum: 0x00\nAC: 0x64\nDC: 0x32\n")
    )
    monkeypatch.setattr("subprocess.run", run)
    assert BatteryOptimizer.set_dc_limit("group", "setting", 50)
    assert not BatteryOptimizer.set_dc_limit("group", "setting", 51)


def test_cancel_preview_never_applies(monkeypatch):
    from PyQt6.QtWidgets import QMessageBox

    from ui.main_window import BatteryOptimizerMainWindow

    window = Mock(busy=False, closing=False, saved_settings={"Volume": 42})
    apply = Mock()
    question = Mock(return_value=QMessageBox.StandardButton.Cancel)
    monkeypatch.setattr(QMessageBox, "question", question)
    monkeypatch.setattr("ui.main_window.QTimer.singleShot", Mock())
    monkeypatch.setattr(
        "ui.main_window.thread_pool.run_async",
        lambda *args, **kwargs: kwargs["on_result"]({"Volume": 42}),
    )
    BatteryOptimizerMainWindow.review_settings(window, {"Volume": 5}, "", apply)
    assert "42% → 5%" in question.call_args.args[2]
    apply.assert_not_called()
    assert not window.busy
    assert window.saved_settings == {"Volume": 42}


def test_stale_sample_uses_last_success():
    from ui.main_window import BatteryOptimizerMainWindow

    window = Mock(sampling=False, metrics={}, last_good=datetime(2025, 1, 1, 11, 15))
    window.battery_health.sample_error = "Battery access denied"
    BatteryOptimizerMainWindow.update_freshness(window)
    message = window.sample_status.setText.call_args.args[0]
    assert "Stale" in message
    assert "11:15" in message
    assert "access denied" in message


def test_changed_process_cannot_be_terminated(monkeypatch):
    from process_manager import ProcessManager

    process = Mock()
    process.create_time.return_value = 2
    process.name.return_value = "editor.exe"
    monkeypatch.setattr("psutil.Process", Mock(return_value=process))
    assert not ProcessManager().terminate_process(9999, expected=(1, "editor.exe"))
    process.terminate.assert_not_called()
