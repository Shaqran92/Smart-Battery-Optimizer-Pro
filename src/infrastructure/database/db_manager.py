# Infrastructure Layer - SQLite Database Models

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    SQLite database manager with connection pooling and migrations.
    Thread-safe implementation for desktop applications.
    """

    def __init__(self, db_path: Path | None = None):
        if db_path is None:
            db_path = Path.home() / ".battery_optimizer" / "battery_data.db"

        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize database
        self._init_database()

    def _init_database(self):
        """Initialize database schema"""
        with self.get_connection() as conn:
            conn.executescript("""
                -- Battery States Table
                CREATE TABLE IF NOT EXISTS battery_states (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    percent INTEGER NOT NULL,
                    is_charging BOOLEAN NOT NULL,
                    power_plugged BOOLEAN NOT NULL,
                    seconds_left INTEGER,
                    voltage REAL,
                    current REAL,
                    temperature REAL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                
                -- Health Metrics Table  
                CREATE TABLE IF NOT EXISTS health_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    design_capacity INTEGER NOT NULL,
                    full_charge_capacity INTEGER NOT NULL,
                    cycle_count INTEGER DEFAULT 0,
                    health_percent REAL NOT NULL,
                    wear_level REAL NOT NULL,
                    manufacture_date DATETIME,
                    first_use_date DATETIME,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                
                -- Optimization Results Table
                CREATE TABLE IF NOT EXISTS optimization_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    success BOOLEAN NOT NULL,
                    actions_performed TEXT,  -- JSON array
                    errors TEXT,  -- JSON array
                    energy_saved_estimate REAL,
                    duration_seconds REAL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                
                -- User Behavior Table (for ML)
                CREATE TABLE IF NOT EXISTS user_behavior (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    hour_of_day INTEGER,
                    day_of_week INTEGER,
                    avg_discharge_rate REAL,
                    avg_session_duration INTEGER,
                    common_apps TEXT,  -- JSON array
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                
                -- ML Predictions Table
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    prediction_type TEXT NOT NULL,
                    predicted_value REAL,
                    confidence REAL,
                    input_data TEXT,  -- JSON
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                
                -- Alerts Table
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    priority TEXT DEFAULT 'normal',
                    acknowledged BOOLEAN DEFAULT FALSE,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                
                -- Indexes for performance
                CREATE INDEX IF NOT EXISTS idx_battery_states_timestamp 
                    ON battery_states(timestamp DESC);
                CREATE INDEX IF NOT EXISTS idx_health_metrics_timestamp 
                    ON health_metrics(timestamp DESC);
                CREATE INDEX IF NOT EXISTS idx_optimization_timestamp 
                    ON optimization_results(timestamp DESC);
            """)

            # Serialize the additive migration across desktop and API processes.
            if not any(
                row[1] == "power_plan"
                for row in conn.execute("PRAGMA table_info(battery_states)")
            ):
                conn.execute("BEGIN IMMEDIATE")
                if not any(
                    row[1] == "power_plan"
                    for row in conn.execute("PRAGMA table_info(battery_states)")
                ):
                    conn.execute(
                        "ALTER TABLE battery_states ADD COLUMN power_plan TEXT"
                    )

            columns = {
                row[1] for row in conn.execute("PRAGMA table_info(battery_states)")
            }
            if "cpu_load" not in columns:
                if not conn.in_transaction:
                    conn.execute("BEGIN IMMEDIATE")
                if not any(
                    row[1] == "cpu_load"
                    for row in conn.execute("PRAGMA table_info(battery_states)")
                ):
                    conn.execute("ALTER TABLE battery_states ADD COLUMN cpu_load REAL")

            logger.info(f"Database initialized at {self.db_path}")

    @contextmanager
    def get_connection(self):
        """Get database connection with context manager"""
        conn = sqlite3.connect(
            self.db_path, detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES
        )
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()

    def execute(self, query: str, params: tuple = ()) -> int:
        """Execute a query and return lastrowid"""
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return cursor.lastrowid

    def fetch_one(self, query: str, params: tuple = ()) -> sqlite3.Row | None:
        """Fetch single row"""
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return cursor.fetchone()

    def fetch_all(self, query: str, params: tuple = ()) -> list[sqlite3.Row]:
        """Fetch all rows"""
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return cursor.fetchall()

    def get_stats(self) -> dict:
        """Get database statistics"""
        stats = {}

        tables = ["battery_states", "health_metrics", "optimization_results", "alerts"]
        for table in tables:
            row = self.fetch_one(f"SELECT COUNT(*) as count FROM {table}")
            stats[table] = row["count"] if row else 0

        # Database file size
        if self.db_path.exists():
            stats["file_size_mb"] = self.db_path.stat().st_size / (1024 * 1024)

        return stats

    def vacuum(self):
        """Optimize database file size"""
        with self.get_connection() as conn:
            conn.execute("VACUUM")
        logger.info("Database vacuumed")
