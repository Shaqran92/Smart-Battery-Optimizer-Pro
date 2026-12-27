from datetime import datetime, timedelta

from PyQt6.QtCore import Qt

from analytics_ml import MLAnalytics
from ui.analytics_charts_widget import AnalyticsChartsWidget


def test_interruptions_break_forecasts():
    engine = MLAnalytics()
    now = datetime.now()
    for i in range(6):
        engine._history.append(
            {
                "timestamp": now - timedelta(minutes=25 - 5 * i),
                "battery_percent": 80 - i,
                "is_charging": False,
            }
        )
    forecast = engine.predict_battery_trend()
    assert round(forecast.forecast_value) == 63
    engine._history[-1]["battery_percent"] = 85
    assert engine.predict_battery_trend() is None
    engine._history[-1]["battery_percent"] = 75
    engine._history[-2]["timestamp"] -= timedelta(minutes=14)
    assert engine.predict_battery_trend() is None


def test_range_pause_and_cursor(qtbot):
    widget = AnalyticsChartsWidget()
    qtbot.addWidget(widget)
    widget.cpu_history.extend(range(30))
    widget.time_labels.extend(str(i) for i in range(30))
    widget.range_selector.setCurrentIndex(2)
    assert widget.cpu_chart.data == list(range(20, 30))
    qtbot.keyClick(widget.cpu_chart, Qt.Key.Key_Left)
    assert widget.cpu_chart.cursor == 8
    widget.pause.click()
    widget.start_updates()
    assert not hasattr(widget, "update_timer") or not widget.update_timer.isActive()
    widget.cpu_chart.set_data([])
    assert widget.cpu_chart.cursor is None


def test_cleared_history_ignores_late_query(qtbot, monkeypatch):
    from unittest.mock import Mock

    from ui.ai_insights_widget import AIInsightsWidget

    worker = Mock()
    from utils.thread_pool import thread_pool

    monkeypatch.setattr(thread_pool, "run_async", worker)
    widget = AIInsightsWidget()
    qtbot.addWidget(widget)
    widget.load_history(Mock())
    widget.reset_history()
    worker.call_args.kwargs["on_result"]({})
    assert widget.comparison.isHidden()
    assert not widget.comparison.data
