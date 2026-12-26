from src.diagnostics import environment_report
from src.version import VERSION


def test_diagnostics_allowlist():
    report = environment_report(None)
    assert report["version"] == VERSION
    assert report["history_samples"] is None
    assert set(report) == {"version", "os", "release", "python", "history_samples"}


def test_keyboard_toggle(qtbot):
    from PyQt6.QtCore import Qt

    from ui.custom_widgets import ToggleSwitch

    control = ToggleSwitch()
    qtbot.addWidget(control)
    assert control.focusPolicy() == Qt.FocusPolicy.StrongFocus
    qtbot.keyClick(control, Qt.Key.Key_Space)
    assert control.isChecked()
    qtbot.keyClick(control, Qt.Key.Key_Space)
    assert not control.isChecked()


def test_settings_recovery(qtbot, tmp_path, monkeypatch):
    from config import Config
    from ui import settings_dialog as ui

    settings = Config(tmp_path)
    settings.set("battery", "low_threshold", value=18)
    settings.set("battery", "low_threshold", value=19)
    monkeypatch.setattr(ui, "config", settings)
    monkeypatch.setattr(
        ui.QMessageBox, "question", lambda *args: ui.QMessageBox.StandardButton.Yes
    )
    monkeypatch.setattr(ui.QMessageBox, "information", lambda *args: None)
    dialog = ui.SettingsDialog()
    qtbot.addWidget(dialog)
    dialog.restore_previous()
    assert Config(tmp_path).get("battery", "low_threshold") == 18


def test_report_preview(qtbot, tmp_path, monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace

    from src.infrastructure.database import DatabaseManager, SQLiteBatteryRepository
    from ui.reports_widget import ReportsWidget

    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    widget = ReportsWidget()
    qtbot.addWidget(widget)
    widget.battery_health = SimpleNamespace(
        repository=SQLiteBatteryRepository(DatabaseManager())
    )
    widget.show_trends()
    assert "Forecast needs four intervals" in widget.preview_text.toPlainText()
