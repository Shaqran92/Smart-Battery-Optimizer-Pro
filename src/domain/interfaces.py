# Domain Layer - Repository Interfaces (Ports)

from abc import ABC, abstractmethod
from datetime import datetime

from .entities.battery_entities import BatteryState, HealthMetrics, OptimizationResult


class BatteryRepository(ABC):
    """
    Abstract repository interface for battery data persistence.
    Follows the Repository pattern from DDD.
    """

    @abstractmethod
    def save_state(self, state: BatteryState) -> None:
        """Save battery state"""

    @abstractmethod
    def get_latest_state(self) -> BatteryState | None:
        """Get most recent battery state"""

    @abstractmethod
    def get_states_in_range(
        self, start: datetime, end: datetime, limit: int = 1000
    ) -> list[BatteryState]:
        """Get battery states within time range"""

    @abstractmethod
    def get_states_count(self) -> int:
        """Get total number of stored states"""

    @abstractmethod
    def cleanup_old_states(self, days: int = 30) -> int:
        """Remove states older than specified days, return count deleted"""


class HealthRepository(ABC):
    """
    Abstract repository interface for health metrics persistence.
    """

    @abstractmethod
    def save_metrics(self, metrics: HealthMetrics) -> None:
        """Save health metrics"""

    @abstractmethod
    def get_latest_metrics(self) -> HealthMetrics | None:
        """Get most recent health metrics"""

    @abstractmethod
    def get_metrics_history(self, limit: int = 100) -> list[HealthMetrics]:
        """Get health metrics history"""


class OptimizationRepository(ABC):
    """
    Abstract repository interface for optimization results.
    """

    @abstractmethod
    def save_result(self, result: OptimizationResult) -> None:
        """Save optimization result"""

    @abstractmethod
    def get_results_history(self, limit: int = 50) -> list[OptimizationResult]:
        """Get optimization history"""


class MLPredictor(ABC):
    """
    Abstract interface for ML-based predictions.
    """

    @abstractmethod
    def predict_health_degradation(
        self, current_health: float, cycle_count: int, usage_pattern: dict
    ) -> dict:
        """
        Predict future health degradation.
        Returns: {"months_to_80": int, "months_to_50": int, "confidence": float}
        """

    @abstractmethod
    def detect_anomaly(self, state: BatteryState) -> str | None:
        """
        Detect battery anomalies.
        Returns anomaly type string or None if normal.
        """

    @abstractmethod
    def predict_time_remaining(
        self, current_state: BatteryState, recent_states: list[BatteryState]
    ) -> int | None:
        """
        Predict time remaining in seconds based on usage pattern.
        """


class NotificationGateway(ABC):
    """
    Abstract interface for notification delivery.
    """

    @abstractmethod
    def send_notification(
        self, title: str, message: str, priority: str = "normal"
    ) -> bool:
        """Send a notification to the user"""

    @abstractmethod
    def send_alert(self, alert_type: str, message: str) -> bool:
        """Send a critical alert"""
