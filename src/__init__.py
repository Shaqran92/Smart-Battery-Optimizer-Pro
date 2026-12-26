# Smart Battery Optimizer Pro - Industry Edition
# src package

__version__ = "3.0.0"
__author__ = "Battery Optimizer Team"

from .application import BatteryMonitorService
from .domain import BatteryState, EnergyScore, HealthMetrics, OptimizationResult
from .infrastructure import DatabaseManager, SimpleMLPredictor, SQLiteBatteryRepository

__all__ = [
    # Application
    "BatteryMonitorService",
    # Domain
    "BatteryState",
    # Infrastructure
    "DatabaseManager",
    "EnergyScore",
    "HealthMetrics",
    "OptimizationResult",
    "SQLiteBatteryRepository",
    "SimpleMLPredictor",
]
