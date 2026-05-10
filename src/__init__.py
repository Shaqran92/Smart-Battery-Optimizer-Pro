# Smart Battery Optimizer Pro - Industry Edition
# src package

__version__ = "3.0.0"
__author__ = "Battery Optimizer Team"

from .domain import (
    BatteryState,
    HealthMetrics,
    OptimizationResult,
    EnergyScore
)
from .application import BatteryMonitorService
from .infrastructure import (
    DatabaseManager,
    SQLiteBatteryRepository,
    SimpleMLPredictor
)

__all__ = [
    # Domain
    "BatteryState",
    "HealthMetrics",
    "OptimizationResult",
    "EnergyScore",
    # Application
    "BatteryMonitorService",
    # Infrastructure
    "DatabaseManager",
    "SQLiteBatteryRepository",
    "SimpleMLPredictor"
]
