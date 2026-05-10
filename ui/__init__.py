"""
UI package for Smart Battery Optimizer Pro
"""

from .main_window import BatteryOptimizerMainWindow
from .dashboard_widget import DashboardWidget
from .optimization_widget import OptimizationWidget
from .battery_health_widget import BatteryHealthWidget
from .profiles_widget import ProfilesWidget
from .system_monitor import SystemMonitorUI
from .settings_dialog import SettingsDialog
from .scheduler_widget import SchedulerWidget

__all__ = [
    'BatteryOptimizerMainWindow',
    'DashboardWidget',
    'OptimizationWidget',
    'BatteryHealthWidget',
    'ProfilesWidget',
    'SystemMonitorUI',
    'SettingsDialog',
    'SchedulerWidget'
]