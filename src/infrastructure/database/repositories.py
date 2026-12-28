# Infrastructure Layer - SQLite Repository Implementation

import json
import logging
from datetime import datetime

from src.domain.entities import BatteryState, HealthMetrics, OptimizationResult
from src.domain.interfaces import (
    BatteryRepository,
    HealthRepository,
    OptimizationRepository,
)
from src.insights import local_time

from .db_manager import DatabaseManager

logger = logging.getLogger(__name__)


class SQLiteBatteryRepository(BatteryRepository):
    """
    SQLite implementation of BatteryRepository.
    Handles persistence of battery state data.
    """

    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def import_history(self, path):
        with self.db.get_connection() as conn:
            if conn.execute("PRAGMA user_version").fetchone()[0] >= 1:
                return
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("PRAGMA user_version").fetchone()[0] >= 1:
                return
            if path.exists():
                legacy = json.loads(path.read_text(encoding="utf-8-sig"))
                for record in legacy["records"]:
                    self.save_record(record, conn)
            conn.execute("PRAGMA user_version = 1")

    def save_record(self, record, connection=None):
        percent = record["percent"]
        if not 0 <= percent <= 100:
            raise ValueError("Invalid battery percentage")
        plugged = bool(record["power_plugged"])
        timestamp = local_time(record["timestamp"]).isoformat()
        writer = connection or self.db
        writer.execute(
            "INSERT INTO battery_states (percent,is_charging,power_plugged,seconds_left,timestamp,power_plan,cpu_load) VALUES (?,?,?,?,?,?,?)",
            (
                percent,
                plugged and percent < 100,
                plugged,
                record.get("secsleft"),
                timestamp,
                record.get("power_plan"),
                record.get("cpu_load"),
            ),
        )

    def recent_records(self):
        rows = self.db.fetch_all(
            "SELECT * FROM battery_states ORDER BY timestamp DESC, id DESC LIMIT 500"
        )
        return [
            {
                "percent": row["percent"],
                "power_plugged": bool(row["power_plugged"]),
                "secsleft": row["seconds_left"],
                "power_plan": row["power_plan"],
                "timestamp": row["timestamp"],
            }
            for row in reversed(rows)
        ]

    def weekly_summary(self, now):
        from datetime import timedelta

        rows = self.db.fetch_all(
            """SELECT substr(timestamp,1,10) AS day, count(*) AS samples,
                      min(percent) AS minimum, max(percent) AS maximum, round(avg(percent),1) AS average
               FROM battery_states WHERE timestamp BETWEEN ? AND ? GROUP BY day ORDER BY day""",
            (
                (now - timedelta(days=6))
                .replace(hour=0, minute=0, second=0, microsecond=0)
                .isoformat(),
                now.isoformat(),
            ),
        )
        return [dict(row) for row in rows]

    def weekly_heatmap(self, now):
        from datetime import timedelta

        rows = self.db.fetch_all(
            """SELECT strftime('%w',timestamp) AS weekday, strftime('%H',timestamp) AS hour,
                      avg(percent) AS average FROM battery_states
               WHERE timestamp BETWEEN ? AND ? GROUP BY weekday, hour""",
            (
                (now - timedelta(days=6))
                .replace(hour=0, minute=0, second=0, microsecond=0)
                .isoformat(),
                now.isoformat(),
            ),
        )
        return {
            ((int(row["weekday"]) + 6) % 7, int(row["hour"])): round(row["average"])
            for row in rows
        }

    def save_state(self, state: BatteryState) -> None:
        """Save battery state to database"""
        self.db.execute(
            """
            INSERT INTO battery_states 
            (percent, is_charging, power_plugged, seconds_left, voltage, current, temperature, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                state.percent,
                state.is_charging,
                state.power_plugged,
                state.seconds_left,
                state.voltage,
                state.current,
                state.temperature,
                state.timestamp.isoformat(),
            ),
        )

    def get_latest_state(self) -> BatteryState | None:
        """Get most recent battery state"""
        row = self.db.fetch_one(
            "SELECT * FROM battery_states ORDER BY timestamp DESC LIMIT 1"
        )
        return self._row_to_state(row) if row else None

    def get_states_in_range(
        self, start: datetime, end: datetime, limit: int = 1000
    ) -> list[BatteryState]:
        """Get battery states within time range"""
        rows = self.db.fetch_all(
            """
            SELECT * FROM battery_states 
            WHERE timestamp BETWEEN ? AND ?
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (start.isoformat(), end.isoformat(), limit),
        )
        return [self._row_to_state(row) for row in rows]

    def get_states_count(self) -> int:
        """Get total number of stored states"""
        row = self.db.fetch_one("SELECT COUNT(*) as count FROM battery_states")
        return row["count"] if row else 0

    def cleanup_old_states(self, days: int = 30) -> int:
        """Remove states older than specified days"""
        from datetime import timedelta

        cutoff = (datetime.now() - timedelta(days=days)).isoformat()

        with self.db.get_connection() as conn:
            return conn.execute(
                "DELETE FROM battery_states WHERE timestamp < ?", (cutoff,)
            ).rowcount

    def _row_to_state(self, row) -> BatteryState:
        """Convert database row to BatteryState entity"""
        return BatteryState(
            percent=row["percent"],
            is_charging=bool(row["is_charging"]),
            power_plugged=bool(row["power_plugged"]),
            seconds_left=row["seconds_left"],
            voltage=row["voltage"],
            current=row["current"],
            temperature=row["temperature"],
            timestamp=(
                datetime.fromisoformat(row["timestamp"])
                if row["timestamp"]
                else datetime.now()
            ),
        )


class SQLiteHealthRepository(HealthRepository):
    """
    SQLite implementation of HealthRepository.
    """

    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def save_metrics(self, metrics: HealthMetrics) -> None:
        """Save health metrics to database"""
        self.db.execute(
            """
            INSERT INTO health_metrics 
            (design_capacity, full_charge_capacity, cycle_count, health_percent, 
             wear_level, manufacture_date, first_use_date, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                metrics.design_capacity,
                metrics.full_charge_capacity,
                metrics.cycle_count,
                metrics.health_percent,
                metrics.wear_level,
                (
                    metrics.manufacture_date.isoformat()
                    if metrics.manufacture_date
                    else None
                ),
                metrics.first_use_date.isoformat() if metrics.first_use_date else None,
                metrics.timestamp.isoformat(),
            ),
        )

    def get_latest_metrics(self) -> HealthMetrics | None:
        """Get most recent health metrics"""
        row = self.db.fetch_one(
            "SELECT * FROM health_metrics ORDER BY timestamp DESC LIMIT 1"
        )
        return self._row_to_metrics(row) if row else None

    def get_metrics_history(self, limit: int = 100) -> list[HealthMetrics]:
        """Get health metrics history"""
        rows = self.db.fetch_all(
            "SELECT * FROM health_metrics ORDER BY timestamp DESC LIMIT ?", (limit,)
        )
        return [self._row_to_metrics(row) for row in rows]

    def _row_to_metrics(self, row) -> HealthMetrics:
        """Convert database row to HealthMetrics entity"""
        return HealthMetrics(
            design_capacity=row["design_capacity"],
            full_charge_capacity=row["full_charge_capacity"],
            cycle_count=row["cycle_count"],
            health_percent=row["health_percent"],
            wear_level=row["wear_level"],
            manufacture_date=(
                datetime.fromisoformat(row["manufacture_date"])
                if row["manufacture_date"]
                else None
            ),
            first_use_date=(
                datetime.fromisoformat(row["first_use_date"])
                if row["first_use_date"]
                else None
            ),
            timestamp=(
                datetime.fromisoformat(row["timestamp"])
                if row["timestamp"]
                else datetime.now()
            ),
        )


class SQLiteOptimizationRepository(OptimizationRepository):
    """
    SQLite implementation of OptimizationRepository.
    """

    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def save_result(self, result: OptimizationResult) -> None:
        """Save optimization result to database"""
        self.db.execute(
            """
            INSERT INTO optimization_results 
            (success, actions_performed, errors, energy_saved_estimate, duration_seconds, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                result.success,
                json.dumps(result.actions_performed),
                json.dumps(result.errors),
                result.energy_saved_estimate,
                result.duration_seconds,
                result.timestamp.isoformat(),
            ),
        )

    def get_results_history(self, limit: int = 50) -> list[OptimizationResult]:
        """Get optimization history"""
        rows = self.db.fetch_all(
            "SELECT * FROM optimization_results ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        )
        return [self._row_to_result(row) for row in rows]

    def _row_to_result(self, row) -> OptimizationResult:
        """Convert database row to OptimizationResult entity"""
        return OptimizationResult(
            success=bool(row["success"]),
            actions_performed=(
                json.loads(row["actions_performed"]) if row["actions_performed"] else []
            ),
            errors=json.loads(row["errors"]) if row["errors"] else [],
            energy_saved_estimate=row["energy_saved_estimate"],
            duration_seconds=row["duration_seconds"],
            timestamp=(
                datetime.fromisoformat(row["timestamp"])
                if row["timestamp"]
                else datetime.now()
            ),
        )
