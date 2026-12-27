from contextlib import closing
from datetime import datetime, timedelta
from sqlite3 import connect

from src.infrastructure.database import DatabaseManager, SQLiteBatteryRepository
from src.insights import summarize


def test_upgrade_forecast_and_health(tmp_path):
    path = tmp_path / "battery_data.db"
    with closing(connect(path)) as conn, conn:
        conn.execute(
            "CREATE TABLE battery_states (id INTEGER PRIMARY KEY, timestamp TEXT, percent INTEGER, is_charging INTEGER, power_plugged INTEGER, seconds_left INTEGER)"
        )
        conn.execute("INSERT INTO battery_states VALUES(1,'2025-01-01',80,1,1,NULL)")
    db = DatabaseManager(path)
    repo = SQLiteBatteryRepository(db)
    assert repo.get_states_count() == 1
    start = datetime(2026, 1, 1)
    for i in range(16):
        repo.save_record(
            {
                "timestamp": (start + timedelta(minutes=i * 5)).isoformat(),
                "percent": 100 - i - max(i - 12, 0),
                "power_plugged": False,
                "power_plan": "Balanced",
            }
        )
    for day, health in [(0, 94), (31, 92)]:
        db.execute(
            "INSERT INTO health_metrics(design_capacity,full_charge_capacity,health_percent,wear_level,timestamp) VALUES(100,?,?,?,?)",
            (health, health, 100 - health, (start + timedelta(days=day)).isoformat()),
        )
    result = summarize(DatabaseManager(path))
    assert result["forecast_points_per_hour"] == 12
    assert result["mean_absolute_error"] == 12
    assert result["evaluations"] == 1
    comparisons = result["recent_intervals"]
    assert [item["forecast"] for item in comparisons] == [None, None, None, None, 12]
    assert comparisons[-1]["observed"] == 24
    assert result["plans"]["Balanced"]["points_per_hour"] == 14.4
    assert result["health_change_points"] == -2


def test_discontinuities(tmp_path):
    repo = SQLiteBatteryRepository(DatabaseManager(tmp_path / "db"))
    for minute in [0, 5, 10, 15, 20, 25, 45, 50, 55, 60]:
        repo.save_record(
            {
                "timestamp": (
                    datetime(2026, 1, 1) + timedelta(minutes=minute)
                ).isoformat(),
                "percent": 90 - minute,
                "power_plugged": minute == 10,
                "power_plan": "A" if minute < 55 else "B",
            }
        )
    assert summarize(repo.db)["windows"] == 0
    assert summarize(repo.db)["forecast_points_per_hour"] is None
