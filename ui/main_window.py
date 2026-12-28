from datetime import datetime
from utils.thread_pool import thread_pool
from ui.battery_timeline_widget import TimelineEvent
import sys
from time import perf_counter
from collections import deque
import logging
from src.version import VERSION
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QSystemTrayIcon, QMenu, QMessageBox, QMenuBar, QStatusBar, QLabel, QFrame
)
from PyQt6.QtCore import QTimer, Qt, pyqtSignal, QThread
from PyQt6.QtGui import QAction, QIcon, QFont
import psutil

from optimizer import BatteryOptimizer
from battery_health import BatteryHealth
from profiles import BatteryProfile
from notifications import NotificationManager
from scheduler import TaskScheduler
from config import config
from admin_utils import check_admin_for_feature

from ui.dashboard_widget import DashboardWidget
from ui.optimization_widget import OptimizationWidget
from ui.battery_health_widget import BatteryHealthWidget
from ui.profiles_widget import ProfilesWidget
from ui.system_monitor import SystemMonitorUI
from ui.settings_dialog import SettingsDialog
from ui.custom_widgets import AnimatedButton, LoadingSpinner
from ui.animations import FadeAnimation
from ui.ai_insights_widget import AIInsightsWidget
from ui.power_monitor_widget import PowerMonitorWidget
from ui.battery_timeline_widget import BatteryTimelineWidget
from ui.system_properties_dialog import SystemPropertiesDialog
from ui.analytics_charts_widget import AnalyticsChartsWidget
from ui.startup_manager_widget import StartupManagerWidget
from ui.achievements_widget import AchievementsWidget
from ui.notification_center_widget import NotificationCenterWidget
from ui.reports_widget import ReportsWidget
from ui.temperature_widget import TemperatureWidget
from ui.power_plans_widget import PowerPlansWidget
from ui.diagnostics_widget import DiagnosticsWidget

logger = logging.getLogger(__name__)

class OptimizerThread(QThread):
    """Thread for running optimization"""
    
    def __init__(self, optimizer, options):
        super().__init__()
        self.optimizer = optimizer
        self.options = options
    
    def run(self):
        """Run optimization"""
        try:
            self.optimizer.run_full_optimization(self.options)
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"Optimization thread error: {e}")
            self.optimizer.error_occurred.emit(f"Optimization failed: {str(e)}")

class ModernSidebar(QWidget):
    """Modern sidebar navigation"""
    
    page_changed = pyqtSignal(int)
    
    # Theme colors
    THEMES = {
        "light": {
            "bg": "white",
            "border": "#e0e0e0",
            "text": "#666666",
            "hover": "#E3F2FD",
            "active_bg": "#2196F3",
            "active_text": "white",
            "title": "#2196F3"
        },
        "dark": {
            "bg": "#2d2d2d",
            "border": "#3d3d3d",
            "text": "#b0b0b0",
            "hover": "#3d3d3d",
            "active_bg": "#0d7377",
            "active_text": "#14ffec",
            "title": "#14ffec"
        },
        "intel_dark": {
            "bg": "#0b1120",
            "border": "#151e2d",
            "text": "#64748b",
            "hover": "rgba(0, 180, 216, 0.08)",
            "active_bg": "rgba(0, 180, 216, 0.12)",
            "active_text": "#00b4d8",
            "active_border": "#00b4d8",
            "title": "#e2e8f0",
            "section": "#9faec4",
        }
    }
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_index = 0
        self.buttons = []
        self.current_theme = "light"
        self.title_label = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize sleek sidebar UI"""
        outer_layout = QVBoxLayout()
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)
        
        # ── Header ──────────────────────────────
        header_widget = QWidget()
        header_widget.setFixedHeight(60)
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(16, 12, 16, 12)
        header_layout.setSpacing(10)
        
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        self.title_label = QLabel("Battery Pro")
        self.title_label.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        title_col.addWidget(self.title_label)
        version_label = QLabel(f"v{VERSION}")
        version_label.setFont(QFont("Segoe UI", 8))
        version_label.setStyleSheet("color: #9faec4; background: transparent;")
        title_col.addWidget(version_label)
        header_layout.addLayout(title_col)
        header_layout.addStretch()
        
        header_widget.setLayout(header_layout)
        outer_layout.addWidget(header_widget)
        
        # ── Separator ───────────────────────────
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #1e293b; border: none;")
        outer_layout.addWidget(sep)
        
        # ── Scrollable navigation ───────────────
        from PyQt6.QtWidgets import QScrollArea
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollBar:vertical {
                border: none; background-color: transparent; width: 4px;
                margin: 2px 1px; border-radius: 2px;
            }
            QScrollBar::handle:vertical {
                background-color: #1e293b; min-height: 20px; border-radius: 2px;
            }
            QScrollBar::handle:vertical:hover { background-color: #00b4d8; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
        """)
        
        nav_widget = QWidget()
        nav_layout = QVBoxLayout()
        nav_layout.setContentsMargins(0, 8, 0, 8)
        nav_layout.setSpacing(1)
        
        # Navigation buttons - grouped sections
        sections = [
            ("MONITOR", [("Overview",0),("Power monitor",6),("Temperature",13)]),
            ("BATTERY", [("Battery studio",16),("AI insights",5),("Analytics",8),("Battery health",2)]),
            ("CONTROLS", [("Optimize",1),("Power plans",14),("Profiles",3),("Scheduler",4),("Startup apps",9)]),
            ("ACTIVITY", [("Timeline",7),("Notifications",11),("Reports",12),("Diagnostics",15),("Achievements",10)]),
        ]

        
        for i, (section_name, items) in enumerate(sections):
            if i > 0:
                # Spacer before section
                nav_layout.addSpacing(6)
            # Section label
            section_label = QLabel(f"  {section_name}")
            section_label.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            section_label.setFixedHeight(22)
            section_label.setStyleSheet(
                "color: #9faec4; background: transparent; padding-left: 16px;"
                "letter-spacing: 1.5px;"
            )
            nav_layout.addWidget(section_label)
            for text, index in items:
                btn = self.create_nav_button(text, index)
                self.buttons.append(btn)
                nav_layout.addWidget(btn)
        
        nav_layout.addStretch()
        nav_widget.setLayout(nav_layout)
        self.nav_scroll=scroll
        scroll.setWidget(nav_widget)
        outer_layout.addWidget(scroll, 1)
        
        # ── Footer separator ────────────────────
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setFixedHeight(1)
        sep2.setStyleSheet("background-color: #1e293b; border: none;")
        outer_layout.addWidget(sep2)
        
        # ── Settings button ─────────────────────
        settings_btn = self.create_nav_button("Settings", -1)
        outer_layout.addWidget(settings_btn)
        outer_layout.addSpacing(8)
        
        self.setLayout(outer_layout)
        self.setFixedWidth(188)
        
        # Apply theme
        self.apply_theme("intel_dark")
    
    def create_nav_button(self, text, index):
        """Create compact navigation button"""
        from PyQt6.QtWidgets import QPushButton
        btn = QPushButton(text)
        btn.setAccessibleName(text)
        btn.setObjectName("NavButton")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumHeight(32)
        btn.index = index

        def on_click(event):
            if index >= 0:
                self.set_active(index)
            self.page_changed.emit(index)
        
        btn.clicked.connect(on_click)
        return btn
    
    def set_active(self, index):
        """Set active navigation item with Intel-style left border indicator"""
        self.current_index = index
        theme = self.THEMES[self.current_theme]
        for btn in self.buttons:
            active = btn.index == index
            if active:
                self.nav_scroll.ensureWidgetVisible(btn,0,6)
            btn.setAccessibleDescription("Current page" if active else "")
            color = theme["active_text"] if active else theme["text"]
            bg = theme["active_bg"] if active else "transparent"
            btn.setStyleSheet(f"""
                QPushButton {{ text-align:left; padding-left:16px; background:{bg}; color:{color};
                               border:0; border-radius:7px; border-left:3px solid {"#59dfe1" if active else "transparent"}; font-size:14px; font-weight:{700 if active else 400}; }}
                QPushButton:hover {{ background:{theme['hover']}; }}
                QPushButton:focus {{ border:2px solid #8adfff; }}
            """)

    def apply_theme(self, theme_name):
        """Apply theme to sidebar"""
        if theme_name not in self.THEMES:
            theme_name = "intel_dark"
        
        self.current_theme = theme_name
        theme = self.THEMES[theme_name]
        
        self.setStyleSheet(f"""
            ModernSidebar {{
                background-color: {theme['bg']};
                border-right: 1px solid {theme['border']};
            }}
        """)
        
        if self.title_label:
            self.title_label.setStyleSheet(f"color: {theme['title']}; background: transparent;")
        
        self.set_active(self.current_index)

class BatteryOptimizerMainWindow(QMainWindow):
    """Modern main window with PyQt6"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Battery Optimizer Pro")
        area = self.screen().availableGeometry()
        self.resize(min(1400, area.width()), min(900, area.height() - 40))
        self.move(area.center() - self.rect().center())
        
        # Initialize components
        self.optimizer = BatteryOptimizer()
        self.battery_health = self.optimizer.battery_health
        from history_writer import HistoryWriter
        self.writer = HistoryWriter(self.battery_health, self)
        self.profile_manager = self.optimizer.profile_manager
        self.metrics = {}
        self.last_plugged = None
        self.sampling = False
        from operations import Journal, monitoring_only
        self.journal = Journal()
        self.readonly = monitoring_only()
        self.recording_change = False
        self.trial = None
        self.trial_timer = QTimer(self)
        self.trial_timer.timeout.connect(self.check_trial)
        self.saved_settings = dict(self.journal.entries[-1]["remaining"]) if self.journal.entries else {}
        self.busy = False
        self.closing = False
        self.notification_manager = None  # Set after tray icon
        self.scheduler = TaskScheduler()
        
        # Connect optimizer signals
        self.optimizer.optimization_started.connect(self.on_optimization_started)
        self.optimizer.optimization_progress.connect(self.on_optimization_progress)
        self.optimizer.optimization_complete.connect(self.on_optimization_complete)
        self.optimizer.error_occurred.connect(self.on_error)
        
        # Connect scheduler
        self.scheduler.task_triggered.connect(self.on_scheduled_task)
        
        # State
        self.last_battery_percent = None
        self.system_monitor_window = None
        self.optimization_thread = None
        
        self.scheduled_queue = []
        self.exit_deadline = 0
        
        # Setup UI
        self.init_ui()
        self.init_menu_bar()
        self.init_system_tray()
        self.notification_manager.notification_sent.connect(self.notification_center_widget.add_notification)
        self.notification_manager.notification_sent.connect(self.record_alert)
        
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0b1120;
            }
            QAbstractButton:focus, QComboBox:focus, QLineEdit:focus, QSpinBox:focus {
                border: 2px solid #86dbff;
            }
            QStatusBar {
                background-color: #0b1120;
                border-top: 1px solid #1e293b;
                color: #a5b6cc;
                font-family: 'Segoe UI';
                font-size: 13px;
                padding: 4px 12px;
            }
            QMenuBar {
                background-color: #0b1120;
                border-bottom: 1px solid #1e293b;
                padding: 4px 8px;
                font-family: 'Segoe UI';
                font-size: 13px;
                color: #e2e8f0;
            }
            QMenuBar::item {
                background: transparent;
                padding: 6px 14px;
                border-radius: 6px;
                color: #94a3b8;
            }
            QMenuBar::item:selected {
                background-color: rgba(0, 180, 216, 0.1);
                color: #00b4d8;
            }
            QMenu {
                background-color: #151e2d;
                border: 1px solid #1e293b;
                border-radius: 8px;
                padding: 6px;
                font-family: 'Segoe UI';
            }
            QMenu::item {
                padding: 8px 28px 8px 18px;
                border-radius: 6px;
                color: #e2e8f0;
            }
            QMenu::item:selected {
                background-color: rgba(0, 180, 216, 0.12);
                color: #00b4d8;
            }
            QMenu::separator {
                height: 1px;
                background-color: #1e293b;
                margin: 4px 10px;
            }
            QToolTip {
                background-color: #1c2539;
                color: #e2e8f0;
                border: 1px solid #1e293b;
                border-radius: 6px;
                padding: 6px 10px;
                font-family: 'Segoe UI';
                font-size: 13px;
            }
        """)
        
        # Start monitoring
        from ui.updates import ReleaseMonitor
        self.updates = ReleaseMonitor(self)
        self.start_monitoring()
        
        # Apply theme
        self.apply_saved_theme()
    
    def init_ui(self):
        """Initialize the main UI"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        self.sidebar = ModernSidebar()
        self.sidebar.page_changed.connect(self.change_page)
        main_layout.addWidget(self.sidebar)
        
        # Content area
        content_widget = QWidget()
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # Stacked widget for pages
        self.stacked_widget = QStackedWidget()
        
        # Create pages
        self.dashboard_widget = DashboardWidget()
        self.dashboard_widget.window_health = self.battery_health
        self.dashboard_widget.optimize_clicked.connect(self.show_optimization_page)
        self.dashboard_widget.system_monitor_clicked.connect(self.open_system_monitor)
        self.dashboard_widget.settings_clicked.connect(self.open_settings)
        self.dashboard_widget.report_clicked.connect(self.export_battery_report)
        
        self.optimization_widget = OptimizationWidget()
        self.optimization_widget.optimize_requested.connect(self.start_optimization)
        self.optimization_widget.stop_requested.connect(self.stop_optimization)
        self.optimization_widget.individual_action.connect(self.handle_individual_action)
        
        self.battery_health_widget = BatteryHealthWidget(self.battery_health)
        
        self.profiles_widget = ProfilesWidget(self.profile_manager)
        self.profiles_widget.profile_activated.connect(self.apply_profile)
        
        # Scheduler widget
        from ui.scheduler_widget import SchedulerWidget
        self.scheduler_widget = SchedulerWidget(self.scheduler)
        
        # AI Insights widget with ML predictor
        self.ai_insights_widget = AIInsightsWidget()
        self.ai_insights_widget.refresh_requested.connect(self.refresh_ai_insights)
        
        # Power Monitor widget
        self.power_monitor_widget = PowerMonitorWidget()
        
        # Battery Timeline widget
        self.battery_timeline_widget = BatteryTimelineWidget()
        self.battery_timeline_widget.set_battery_health(self.battery_health)
        
        # New feature widgets
        self.analytics_charts_widget = AnalyticsChartsWidget()
        self.startup_manager_widget = StartupManagerWidget()
        self.achievements_widget = AchievementsWidget()
        self.notification_center_widget = NotificationCenterWidget()
        self.reports_widget = ReportsWidget()
        self.temperature_widget = TemperatureWidget()
        self.power_plans_widget = PowerPlansWidget()
        self.diagnostics_widget = DiagnosticsWidget()
        
        # Add pages (indices: 0=Dashboard, 1=Optimize, 2=Battery Health,
        #   3=Profiles, 4=Scheduler, 5=AI Insights, 6=Power Monitor, 7=Timeline,
        #   8=Analytics, 9=Startup Mgr, 10=Achievements, 11=Notifications,
        #   12=Reports, 13=Temperature, 14=Power Plans, 15=Diagnostics)
        self.stacked_widget.addWidget(self.dashboard_widget)       # 0
        self.stacked_widget.addWidget(self.optimization_widget)    # 1
        self.stacked_widget.addWidget(self.battery_health_widget)  # 2
        self.stacked_widget.addWidget(self.profiles_widget)        # 3
        self.stacked_widget.addWidget(self.scheduler_widget)       # 4
        self.stacked_widget.addWidget(self.ai_insights_widget)     # 5
        self.stacked_widget.addWidget(self.power_monitor_widget)   # 6
        self.stacked_widget.addWidget(self.battery_timeline_widget) # 7
        self.stacked_widget.addWidget(self.analytics_charts_widget) # 8
        self.stacked_widget.addWidget(self.startup_manager_widget)  # 9
        self.stacked_widget.addWidget(self.achievements_widget)     # 10
        self.stacked_widget.addWidget(self.notification_center_widget) # 11
        self.stacked_widget.addWidget(self.reports_widget)          # 12
        self.stacked_widget.addWidget(self.temperature_widget)      # 13
        self.stacked_widget.addWidget(self.power_plans_widget)      # 14
        self.stacked_widget.addWidget(self.diagnostics_widget)      # 15
        
        from ui.studio import Studio, toolbar
        self.studio=Studio(self)
        self.stacked_widget.addWidget(self.studio)
        content_layout.addWidget(toolbar(self))
        content_layout.addWidget(self.stacked_widget)
        content_widget.setLayout(content_layout)
        
        main_layout.addWidget(content_widget, 1)
        
        central_widget.setLayout(main_layout)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.sample_status = QLabel("Waiting for Windows battery data")
        self.status_bar.addPermanentWidget(self.sample_status)
        refresh = QAction("Refresh battery", self)
        refresh.setShortcut("F5")
        refresh.triggered.connect(self.monitor_battery)
        self.refresh_action = refresh
        self.timings = deque(maxlen=120)
        self.last_good = None
        self.freshness_timer = QTimer(self)
        self.freshness_timer.timeout.connect(self.update_freshness)
        self.freshness_timer.start(1000)
        self.page_refresh = QTimer(self)
        self.page_refresh.timeout.connect(self.refresh_visible_page)
        
        # Set initial page
        self.sidebar.set_active(0)
    
    def init_menu_bar(self):
        """Initialize menu bar"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("File")
        
        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(self.open_settings)
        settings_action.setShortcut("Ctrl+,")
        file_menu.addAction(settings_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close_application)
        exit_action.setShortcut("Ctrl+Q")
        file_menu.addAction(exit_action)
        
        # Tools menu
        tools_menu = menubar.addMenu("Tools")
        
        monitor_action = QAction("System Monitor", self)
        monitor_action.triggered.connect(self.open_system_monitor)
        monitor_action.setShortcut("Ctrl+M")
        tools_menu.addAction(monitor_action)
        
        optimize_action = QAction("Quick Optimize", self)
        optimize_action.triggered.connect(self.show_optimization_page)
        optimize_action.setShortcut("Ctrl+O")
        tools_menu.addAction(optimize_action)
        
        tools_menu.addSeparator()
        
        export_action = QAction("Export Battery Report", self)
        export_action.triggered.connect(self.export_battery_report)
        tools_menu.addAction(export_action)
        
        # View menu
        view_menu = menubar.addMenu("View")
        
        dashboard_action = QAction("Dashboard", self)
        dashboard_action.triggered.connect(lambda: self.change_page(0))
        dashboard_action.setShortcut("Ctrl+1")
        view_menu.addAction(dashboard_action)
        
        optimization_action = QAction("Optimization", self)
        optimization_action.triggered.connect(lambda: self.change_page(1))
        optimization_action.setShortcut("Ctrl+2")
        view_menu.addAction(optimization_action)
        
        battery_action = QAction("Battery Health", self)
        battery_action.triggered.connect(lambda: self.change_page(2))
        battery_action.setShortcut("Ctrl+3")
        view_menu.addAction(battery_action)
        
        profiles_action = QAction("Profiles", self)
        profiles_action.triggered.connect(lambda: self.change_page(3))
        profiles_action.setShortcut("Ctrl+4")
        view_menu.addAction(profiles_action)
        
        # Help menu
        help_menu = menubar.addMenu("Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
        docs_action = QAction("Documentation", self)
        docs_action.triggered.connect(lambda: self.open_project_page("#readme"))
        help_menu.addAction(docs_action)
        view_menu.addAction(self.refresh_action)
        refresh_insights = QAction("Refresh insights", self)
        refresh_insights.triggered.connect(self.refresh_ai_insights)
        view_menu.addAction(refresh_insights)
        
        help_menu.addSeparator()
        
        manual_check = QAction("Check for updates",self)
        manual_check.triggered.connect(lambda:self.updates.request(True))
        help_menu.addAction(manual_check)
        check_updates_action = QAction("View releases on GitHub", self)
        check_updates_action.triggered.connect(lambda: self.open_project_page("/releases/latest"))
        help_menu.addAction(check_updates_action)
        
        # Properties menu
        tools_menu.addSeparator()
        
        system_info_action = QAction("System Information", self)
        system_info_action.triggered.connect(self.show_system_properties)
        system_info_action.setShortcut("Ctrl+I")
        tools_menu.addAction(system_info_action)
    
    def open_project_page(self, suffix):
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        url = "https://github.com/Shaqran92/Smart-Battery-Optimizer-Pro" + suffix
        if not QDesktopServices.openUrl(QUrl(url)):
            QMessageBox.information(self, "Open in browser", url)

    def init_system_tray(self):
        """Initialize system tray"""
        self.tray_icon = QSystemTrayIcon(self)
        
        # Try to set icon
        try:
            self.tray_icon.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_ComputerIcon))
        except:
            pass
        
        # Tray menu
        tray_menu = QMenu()
        
        show_action = QAction("Show", self)
        show_action.triggered.connect(self.show_window)
        tray_menu.addAction(show_action)
        
        optimize_action = QAction("Optimize Now", self)
        optimize_action.triggered.connect(self.show_optimization_page)
        tray_menu.addAction(optimize_action)
        
        tray_menu.addSeparator()
        
        # Battery status in tray
        self.tray_battery_action = QAction("Battery: --", self)
        self.tray_battery_action.setEnabled(False)
        tray_menu.addAction(self.tray_battery_action)
        
        tray_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close_application)
        tray_menu.addAction(exit_action)
        
        for label, callback in (("Analytics", lambda: self.change_page(8)), ("Settings", self.open_settings), ("About", self.show_about)):
            tray_menu.addAction(label).triggered.connect(callback)
        profiles = tray_menu.addMenu("Profiles")
        for key, profile in self.profile_manager.get_all_profiles().items():
            profiles.addAction(profile["name"]).triggered.connect(lambda checked, name=key: self.apply_profile(name))
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
        
        # Initialize notification manager
        self.notification_manager = NotificationManager(self.tray_icon)
        
        # Tray icon click
        self.tray_icon.activated.connect(self.on_tray_activated)
    
    def start_monitoring(self):
        """Start monitoring timers"""
        # Battery monitoring
        self.battery_timer = QTimer()
        self.battery_timer.timeout.connect(self.monitor_battery)
        self.on_settings_changed()
        self.monitor_battery()

    def update_freshness(self):
        if self.sampling:
            self.sample_status.setText("Reading Windows battery…")
        elif self.last_good:
            age = max(0, int((datetime.now() - self.last_good).total_seconds()))
            stale = not self.metrics or age > self.battery_timer.interval() / 1000 + 15
            prefix = ("Stale · " + (getattr(self.battery_health, "sample_error", None) or "") + " ") if stale else ""
            self.sample_status.setText(f"{prefix}Windows battery · {self.last_good:%H:%M:%S} · {age}s ago · F5")
        else:
            self.sample_status.setText(getattr(self.battery_health, "sample_error", None) or "No battery reading · Retry F5")

        if isinstance(self.writer.failures, int) and (self.writer.failures or self.writer.dropped):
            self.sample_status.setText(self.sample_status.text() + f" · Storage pending {len(self.writer.queue)} · Dropped {self.writer.dropped}")

    def monitor_battery(self):
        if self.sampling or self.closing:
            return
        self.sampling = True
        generation = self.battery_health.generation
        self.update_freshness()
        def collect():
            started = perf_counter()
            data = self.battery_health.get_battery_info()
            if data:
                try:
                    data["power_plan"] = self.optimizer.active_plan()
                except Exception:
                    logger.debug("Plan unavailable", exc_info=True)
            return data, (perf_counter() - started) * 1000

        def render(result):
            if self.closing:
                return
            if generation != self.battery_health.generation:
                return
            data, collection_ms = result
            started = perf_counter()
            self.receive_sample(data)
            updated = perf_counter()
            def displayed():
                self.timings.append((collection_ms, (updated - started) * 1000, (perf_counter() - updated) * 1000))
            QTimer.singleShot(0, displayed)

        thread_pool.run_async(collect, on_result=render, on_error=self.on_error, on_complete=self.sample_finished)

    def sample_finished(self):
        self.sampling = False
        self.update_freshness()

    def receive_sample(self, info):
        if self.closing:
            return
        self.metrics = self.battery_health.get_health_metrics(info) if info else {}
        if info:
            import time
            self.last_good = datetime.fromisoformat(info["timestamp"])
            self.last_sample = dict(info)
            self.sample_status.setToolTip(f"Last successful reading: {info['percent']}% at {self.last_good:%Y-%m-%d %H:%M:%S}")
            cpu_load = psutil.cpu_percent()
            self.writer.submit(dict(info,cpu_load=cpu_load))
        self.battery_health_widget.update_health_data(self.metrics)
        self.dashboard_widget.metrics = self.metrics
        if self.dashboard_widget.isVisible():
            self.dashboard_widget.update_dashboard()
        self.analytics_charts_widget.record_battery(info)
        self.power_monitor_widget.battery_info = info
        if not info:
            self.dashboard_widget.ai_grade_label.setText("—")
            self.dashboard_widget.ai_score_label.setText("Unavailable")
            self.dashboard_widget.update_ml_time("Battery unavailable")
            self.ai_insights_widget.update_trend([])
            self.ai_insights_widget.update_prediction({})
            self.ai_insights_widget.update_score({})
            self.tray_battery_action.setText("Battery unavailable")
            self.last_battery_percent = self.last_plugged = None
            return
        from analytics_ml import get_ml_analytics
        percent, plugged = info["percent"], info["power_plugged"]
        get_ml_analytics().add_sample({"battery_percent": percent, "is_charging": plugged,
            "cpu_percent": cpu_load, "temperature": 0,
            "discharge_rate": self.metrics.get("discharge_rate") or 0})
        self.tray_battery_action.setText(f"{'Plugged in' if plugged else 'Battery'}: {percent}%")
        if self.last_plugged != plugged:
            self.add_event("charge", "Plugged in" if plugged else "On battery", f"{percent}%")
        previous = self.last_battery_percent
        low = config.get("battery", "low_threshold")
        high = config.get("battery", "charge_limit_threshold") if config.get("battery", "charge_limit_enabled") else config.get("battery", "high_threshold")
        notify = config.get("ui", "show_notifications")
        if not plugged and percent <= low and (previous is None or previous > low or self.last_plugged):
            if notify and config.get("ui", "notify_low"):
                self.notification_manager.notify_low_battery(percent)
            if config.get("optimization", "auto_optimize_on_low_battery"):
                self.start_optimization({"optimize_memory": True, "enable_battery_saver": True})
        if plugged and notify:
            if config.get("ui", "notify_full") and percent >= 100 and (previous != 100 or not self.last_plugged):
                self.notification_manager.notify_full_battery()
            elif percent >= high and (previous is None or previous < high or not self.last_plugged) and (
                    config.get("battery", "charge_limit_enabled") or config.get("battery", "enable_smart_charging")):
                self.notification_manager.send_notification("Charge reminder", f"Battery reached {percent}%")
        self.last_battery_percent, self.last_plugged = percent, plugged
        if self.stacked_widget.currentIndex() in (0, 5) and self.isVisible():
            self.refresh_ai_insights()

    def record_alert(self, title, body):
        if self.closing:
            return
        self.add_event("health", title, body)
        if config.get("ui", "notify_sound"):
            from PyQt6.QtWidgets import QApplication
            QApplication.beep()
        if self.battery_health.repository:
            thread_pool.run_async(self.battery_health.repository.db.execute,
                                  "INSERT INTO alerts (alert_type, message, timestamp) VALUES (?, ?, ?)",
                                  (title, body, datetime.now().isoformat()))

    def add_event(self, kind, title, message):
        self.battery_timeline_widget.add_event(TimelineEvent(datetime.now(), kind, title, message))

    def clear_history(self):
        self.writer.clear()
        self.reports_widget.preview_text.clear()
        self.studio.workloads.clear()
        self.studio.costs.clear()
        self.studio.reset()
        if self.studio.isVisible():
            self.studio.refresh()
        self.battery_health_widget.history_chart.update_chart([])
        self.analytics_charts_widget.heatmap.set_data({})
        self.analytics_charts_widget.bat_history.clear()
        self.analytics_charts_widget.bat_times.clear()
        self.analytics_charts_widget.last_battery = None
        self.analytics_charts_widget.bat_chart.set_data([], [])
        self.ai_insights_widget.reset_history()
        self.ai_insights_widget.update_trend([])
        self.analytics_charts_widget.samples.setRowCount(0)
        self.ai_insights_widget.update_heatmap({})
        self.ai_insights_widget.update_accuracy({"completed_predictions": 0, "rating": "Collecting data"})
        from analytics_ml import get_ml_analytics
        get_ml_analytics().clear()
        self.battery_timeline_widget.set_events([])

    def change_page(self, index):
        """Change page with smart resource management"""
        if index == -1:  # Settings
            self.open_settings()
            return
        
        if 0 <= index < self.stacked_widget.count():
            # Pause updates on all widgets to save resources
            self._pause_widget_updates()
            
            # Switch to new page
            self.stacked_widget.setCurrentIndex(index)
            self.sidebar.set_active(index)
            
            # Resume updates only on the active widget
            self._resume_active_widget(index)
    
    def refresh_visible_page(self):
        if not self.isVisible() or self.isMinimized() or self.closing:
            return
        index=self.stacked_widget.currentIndex()
        if index==16 and self.studio.tabs.currentIndex() in (0,1,2,6):
            self.studio.refresh(background=True)
        elif index==14:
            self.power_plans_widget.refresh_plans()
        elif index==9:
            self.startup_manager_widget.refresh_list()
        elif index==5:
            self.refresh_ai_insights()
        elif index==8 and not self.analytics_charts_widget.pause.isChecked():
            self.refresh_heatmap()

    def refresh_heatmap(self):
        if self.battery_health.repository and not getattr(self,"heatmap_pending",False):
            self.heatmap_pending=True
            generation = self.battery_health.generation
            thread_pool.run_async(self.battery_health.repository.weekly_heatmap, datetime.now(),
                on_result=lambda rows:self.analytics_charts_widget.heatmap.set_data(rows) if generation==self.battery_health.generation and not self.closing else None,
                on_complete=lambda:setattr(self,"heatmap_pending",False))

    def _pause_widget_updates(self):
        """Pause updates on all widgets for performance"""
        self.page_refresh.stop()
        self.dashboard_widget.hardware_timer.stop()
        # Pause dashboard timer
        if hasattr(self, 'dashboard_widget') and hasattr(self.dashboard_widget, 'update_timer'):
            if self.dashboard_widget.update_timer.isActive():
                self.dashboard_widget.update_timer.stop()
        
        # Pause battery health timer
        if hasattr(self, 'battery_health_widget') and hasattr(self.battery_health_widget, 'update_timer'):
            if self.battery_health_widget.update_timer.isActive():
                self.battery_health_widget.update_timer.stop()
        
        # Pause power monitor updates
        if hasattr(self, 'power_monitor_widget'):
            self.power_monitor_widget.stop_updates()

        # Pause analytics charts updates
        if hasattr(self, 'analytics_charts_widget'):
            self.analytics_charts_widget.stop_updates()

        # Pause temperature updates
        if hasattr(self, 'temperature_widget'):
            self.temperature_widget.stop_updates()
    
    def _resume_active_widget(self, index):
        """Resume updates on the active widget"""
        if index in (5,8,9,14,16):
            self.page_refresh.start({5:15000,8:60000,9:60000,14:30000,16:30000}[index])
        if index == 0 and hasattr(self, 'dashboard_widget'):
            if hasattr(self.dashboard_widget, 'update_timer'):
                self.dashboard_widget.hardware_timer.start(30000)
                self.dashboard_widget.refresh_hardware()
                self.dashboard_widget.update_timer.start(config.get("ui", "refresh_interval") * 1000)
                if hasattr(self.dashboard_widget, 'update_dashboard'):
                    self.dashboard_widget.update_dashboard()
        elif index == 2 and hasattr(self, 'battery_health_widget'):
            if hasattr(self.battery_health_widget, 'update_timer'):
                self.battery_health_widget.update_timer.start(10000)
        elif index == 4:
            self.scheduler_widget.load_tasks()
        elif index == 5 and hasattr(self, 'ai_insights_widget'):
            if hasattr(self.ai_insights_widget, 'refresh_timer'):
                self.ai_insights_widget.refresh_timer.start(60000)
            self.refresh_ai_insights()
        elif index == 6 and hasattr(self, 'power_monitor_widget'):
            self.power_monitor_widget.start_updates()
            self.power_monitor_widget.refresh_processes()
        elif index == 8 and hasattr(self, 'analytics_charts_widget'):
            self.analytics_charts_widget.start_updates()
            self.refresh_heatmap()
        elif index == 16:
            self.studio.refresh()
        elif index == 9:
            self.startup_manager_widget.refresh_list()
        elif index == 14:
            self.power_plans_widget.refresh_plans()
        elif index == 13 and hasattr(self, 'temperature_widget'):
            self.temperature_widget.start_updates()
    
    def show_optimization_page(self):
        """Show optimization page"""
        self.change_page(1)
    
    def refresh_ai_insights(self):
        """Refresh AI insights with ML predictions using real battery data"""
        try:
            from src.infrastructure.ml.health_predictor import SimpleMLPredictor, EnergyScoreCalculator
            from src.domain.entities import BatteryState, HealthMetrics
            from analytics_ml import get_ml_analytics
            from datetime import datetime
            
            if self.stacked_widget.currentIndex() == 5:
                self.ai_insights_widget.load_history(self.battery_health.repository)
            
            metrics = self.metrics
            if not metrics:
                self.status_bar.showMessage("Battery data unavailable", 3000)
                return
            predictor = SimpleMLPredictor()
            ml_analytics = get_ml_analytics()
            health = metrics.get("health_percent")
            cycles = metrics.get("cycle_count")
            percent = metrics["percent"]
            plugged = metrics["power_plugged"]
            prediction = {}
            score = {}
            if health is not None and cycles is not None:
                levels = ml_analytics.recent_levels()
                mean_charge = sum(levels) / len(levels) if levels else percent
                prediction = predictor.predict_health_degradation(health, cycles, {"avg_charge_level": mean_charge})
                health_metrics = HealthMetrics(metrics["design_capacity"], metrics["full_charge_capacity"],
                                               cycles, health, metrics["wear_level"])
                score = EnergyScoreCalculator().calculate_score(health_metrics, {"avg_charge_level": mean_charge})
                prediction["monthly_degradation"] = prediction["yearly_degradation_rate"] / 12
            self.ai_insights_widget.update_prediction(prediction)
            self.ai_insights_widget.update_score(score)
            state = BatteryState(int(percent), metrics["is_charging"], plugged, metrics.get("secsleft"))
            anomaly = predictor.detect_anomaly(state)
            self.ai_insights_widget.update_anomalies([anomaly] if anomaly else [])
            trend = None if plugged else ml_analytics.predict_battery_trend(hours_ahead=1)
            self.ai_insights_widget.update_trend(ml_analytics.recent_levels(), trend)
            self.ai_insights_widget.update_heatmap(ml_analytics.get_usage_heatmap())
            self.ai_insights_widget.update_accuracy(ml_analytics.get_prediction_accuracy())

            if self.stacked_widget.currentIndex() == 5 and not getattr(self, "ai_pending", False):
                self.ai_pending = True
                def read_after_paint():
                    if self.closing or self.stacked_widget.currentIndex()!=5:
                        self.ai_pending=False
                        return
                    thread_pool.run_async(PowerMonitorWidget.read_processes, on_complete=lambda: setattr(self, "ai_pending", False),
                                          on_result=lambda rows: self.ai_insights_widget.update_power_apps(rows[:5]))
                QTimer.singleShot(120,read_after_paint)
            if score:
                self.dashboard_widget.update_ai_badge(score["grade"], score["score"])
            else:
                self.dashboard_widget.ai_grade_label.setText("—")
                self.dashboard_widget.ai_score_label.setText("Insufficient data")
            self.dashboard_widget.update_smart_tip(ml_analytics.get_smart_tip())
            life = ml_analytics.predict_battery_life(percent, metrics.get("discharge_rate"),
                full_capacity_mwh=metrics.get("full_charge_capacity"), plugged=plugged)
            hours = life["hours_remaining"]
            remaining = "Plugged in" if plugged else "Runtime unavailable"
            if hours is not None:
                remaining = f"{int(hours)}h {int(hours * 60) % 60}m estimated"
            self.dashboard_widget.update_ml_time(remaining)
            if self.stacked_widget.currentIndex() == 5:
                self.status_bar.showMessage("Insights refreshed", 1800)

        except Exception as e:
            logger.error(f"Failed to refresh AI insights: {e}")
            import traceback
            traceback.print_exc()
            self.status_bar.showMessage(f"AI refresh error: {str(e)[:50]}", 5000)
    
    def blocked(self):
        if self.readonly:
            self.status_bar.showMessage("Monitoring only · System changes are disabled", 6000)
        return self.readonly

    def finish_review(self, status):
        if self.recording_change:
            self.recording_change = False
            try:
                self.journal.finish(status,self.saved_settings)
            except OSError as err:
                self.on_error(str(err))
            if self.studio.isVisible():
                self.studio.populate()

    def start_trial(self, guid):
        from time import time
        original=self.saved_settings.get("Plan")
        if not original or original.lower()==guid.lower():
            self.finish_review("Skipped")
            self.status_bar.showMessage("Trial requires a different, readable active plan",6000)
            return

        def started():
            self.trial=(original,guid,time()+900)
            self.trial_timer.start(5000)
            self.power_plans_widget.refresh_plans()
            try:
                self.journal.finish("15-minute trial · restore manually after restart",self.saved_settings)
            except OSError as error:
                self.on_error(str(error))
            self.status_bar.showMessage("Plan trial active · Restore early from Battery studio",15000)
        self.run_change(lambda:self.optimizer.activate_plan(guid),started)

    def check_trial(self):
        from time import time
        if not self.trial or self.busy or self.closing or time()<self.trial[2]:
            return
        original,target,_=self.trial
        self.trial_timer.stop()
        self.trial=None
        self.recording_change=True
        def revert():
            if self.optimizer.active_plan().lower()!=target.lower():
                return False
            if self.optimizer.activate_plan(original):
                self.saved_settings.clear()
                return True
            return False
        self.run_change(revert,self.power_plans_widget.refresh_plans)

    def review_settings(self, targets, details, proceed):
        if getattr(self, "readonly", False) is True and self.blocked():
            return
        if getattr(self, "trial", None) and isinstance(self.trial,tuple):
            self.status_bar.showMessage("Restore the active trial in Battery studio before another change",6000)
            return
        from change_review import capture, describe
        if self.busy or self.closing:
            return
        self.busy = True
        self.status_bar.showMessage("Reading current settings…")

        def finish():
            self.busy = False
            self.status_bar.clearMessage()
            QTimer.singleShot(0, self.dispatch_next)

        def ready(before):
            if self.closing:
                finish()
                return
            message = describe(before, targets) + "\n" + details
            message += "\n\nRestore covers the most recently reviewed settings, including after restart. A new review replaces that restore point. Deleted files and terminated work cannot be undone."
            answer = QMessageBox.question(self, "Apply these changes?", message,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel)
            finish()
            if answer == QMessageBox.StandardButton.Yes and not self.closing:
                snapshot = {k:v for k,v in before.items() if v is not None}
                try:
                    self.journal.begin(snapshot, targets)
                except OSError as err:
                    self.on_error(str(err))
                    return
                self.saved_settings = snapshot
                self.recording_change = True
                self.optimizer.brightness_policy = snapshot.get("Display policy")
                proceed()

        def failed(error):
            finish()
            self.on_error(error)

        thread_pool.run_async(capture, self.optimizer, targets, on_result=ready, on_error=failed)

    def start_optimization(self, options, reviewed=False):
        if getattr(self, "readonly", False) is True and self.blocked():
            return
        if self.busy or self.closing or (self.optimization_thread and self.optimization_thread.isRunning()):
            self.status_bar.showMessage("Another operation is running", 3000)
            return
        if not reviewed and any(options.get(key) for key in ("clear_temp", "kill_background", "terminate_stopped")) and not check_admin_for_feature("Optimization", self):
            return
        if not reviewed:
            targets = {}
            if options.get("enable_battery_saver"):
                targets["Plan"] = "Windows Power Saver"
            if options.get("reduce_brightness"):
                targets["Brightness"] = options.get("brightness_level", 50)
            if options.get("reduce_volume"):
                targets["Volume"] = options.get("volume_level", 30)
            if targets:
                detail = "Brightness may also change AC and battery plan values." if "Brightness" in targets else ""
                if options.get("optimize_memory"):
                    detail += "\nTrim this app’s working set above the configured threshold."
                if any(options.get(k) for k in ("clear_temp", "terminate_stopped", "kill_background")):
                    detail += "\nYou will select files or processes before anything runs."
                self.review_settings(targets, detail, lambda: self.start_optimization(options, True))
                return
        self.busy = True
        options = dict(options)
        options["selected"] = {}
        review = [k for k in ("clear_temp", "terminate_stopped", "kill_background") if options.get(k)]
        if not review:
            self.begin_selected(options, {})
            return

        def collect():
            return {k: list(self.optimizer.cleanup_candidates() if k == "clear_temp"
                            else self.optimizer.process_candidates(k == "terminate_stopped")) for k in review}

        def failed(error):
            self.busy = False
            self.finish_review("Interrupted")
            self.on_error(error)
            self.dispatch_next()

        self.status_bar.showMessage("Finding eligible items for review…")
        thread_pool.run_async(collect, on_result=lambda items: self.begin_selected(options, items), on_error=failed)

    def begin_selected(self, options, items):
        if self.closing:
            self.busy = False
            return
        try:
            for key, candidates in items.items():
                if not candidates:
                    options[key] = False
                    self.status_bar.showMessage("No eligible items for " + key.replace("_", " "), 4000)
                    continue
                selected = self.review_candidates(key, candidates)
                if not selected:
                    self.busy = False
                    self.on_optimization_complete({"status": "cancelled"})
                    self.dispatch_next()
                    return
                options["selected"][key] = selected
            if self.closing:
                self.busy = False
                return
            self.optimization_thread = OptimizerThread(self.optimizer, options)
            self.optimization_thread.finished.connect(self.dispatch_next)
            self.optimization_thread.start()
        except Exception as error:
            self.busy = False
            self.on_error(str(error))

    def review_candidates(self, key, candidates):
        from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QListWidget, QListWidgetItem
        dialog = QDialog(self)
        dialog.setWindowTitle("Review " + key.replace("_", " "))
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Select files to permanently delete." if key == "clear_temp"
                               else "Select processes to terminate. Unsaved work may be lost."))
        listing = QListWidget()
        layout.addWidget(listing)
        for item in candidates:
            text = f"{item[0]} ({item[1]:,} bytes)" if key == "clear_temp" else f"{item[2]} (PID {item[0]})"
            row = QListWidgetItem(text, listing)
            row.setCheckState(Qt.CheckState.Unchecked)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.resize(610, 400)
        if not dialog.exec():
            return []
        return [item for i, item in enumerate(candidates) if listing.item(i).checkState() == Qt.CheckState.Checked]

    def stop_optimization(self):
        """Stop optimization"""
        self.optimizer.stop_optimization()
    
    def on_optimization_started(self):
        """Handle optimization started"""
        self.status_bar.showMessage("Optimization in progress...")
        self.optimization_widget.on_optimization_started()
    
    def on_optimization_progress(self, message, progress):
        """Handle optimization progress"""
        self.status_bar.showMessage(f"Optimizing: {message}")
        self.optimization_widget.on_optimization_progress(message, progress)
    
    def on_optimization_complete(self, results):
        """Handle optimization complete"""
        self.busy = False
        if self.closing:
            return
        status = results["status"].title()
        self.finish_review(status)
        self.status_bar.showMessage(f"Optimization: {status}", 5000)
        self.optimization_widget.on_optimization_complete(results)
        self.add_event("optimize", "Optimization", status)
        if config.get("ui", "show_notifications") and config.get("ui", "notify_optimization"):
            self.notification_manager.send_notification("Optimization", status)
        if self.battery_health.repository and "duration_seconds" in results:
            from src.domain.entities import OptimizationResult
            from src.infrastructure.database import SQLiteOptimizationRepository
            repository = SQLiteOptimizationRepository(self.battery_health.repository.db)
            entry = OptimizationResult(results["success"], [key for key, ok in results["actions"].items() if ok],
                                       results["errors"], duration_seconds=results["duration_seconds"])
            thread_pool.run_async(repository.save_result, entry)
        self.dashboard_widget.refresh_hardware()

    def on_error(self, error_message):
        """Handle error"""
        logger.error(error_message)
        QMessageBox.warning(self, "Error", error_message)
        self.status_bar.showMessage("Error occurred", 5000)
    
    def handle_individual_action(self, action):
        if getattr(self, "readonly", False) is True and self.blocked():
            return
        """Handle individual optimization action"""
        if action == "restore_settings":
            from change_review import restore
            if not self.saved_settings:
                self.status_bar.showMessage("No captured settings to restore", 5000)
                return
            message = "\n".join(f"{k}: {v}" for k, v in self.saved_settings.items())
            if QMessageBox.question(self, "Restore captured settings?", message) == QMessageBox.StandardButton.Yes:
                if self.busy:
                    return
                self.recording_change = True
                self.optimizer.brightness_policy = None
                self.trial_timer.stop()
                self.trial = None
                def recover():
                    success = restore(self.optimizer,self.saved_settings)
                    return success
                self.run_change(recover,
                                lambda: self.status_bar.showMessage("Captured settings restored", 5000))
        elif action == "restore_plan":
            self.run_change(self.optimizer.restore_plan,
                            lambda: self.status_bar.showMessage("Previous power plan restored", 5000))
        elif action == "brightness":
            self.adjust_brightness()
        elif action == "volume":
            self.adjust_volume()
        elif action == "memory":
            self.optimize_memory()
        elif action == "temp":
            self.clear_temp_files()
        elif action == "startup":
            self.manage_startup()
        elif action == "kill_apps":
            self.kill_background_apps()
        elif action == "cpu_throttle":
            self.configure_cpu_throttling()
        elif action == "network":
            self.optimize_network()
    
    def adjust_brightness(self):
        """Adjust brightness"""
        from PyQt6.QtWidgets import QInputDialog
        
        value, ok = QInputDialog.getInt(
            self, "Adjust Brightness", 
            "Enter brightness level (10-100):", 
            50, 10, 100
        )
        
        if ok:
            self.start_optimization({"reduce_brightness": True, "brightness_level": value})

    def adjust_volume(self):
        """Adjust volume"""
        from PyQt6.QtWidgets import QInputDialog
        
        value, ok = QInputDialog.getInt(
            self, "Adjust Volume",
            "Enter volume level (0-100):",
            50, 0, 100
        )
        
        if ok:
            self.start_optimization({"reduce_volume": True, "volume_level": value})

    def optimize_memory(self):
        self.start_optimization({"optimize_memory": True})

    def clear_temp_files(self):
        self.start_optimization({"clear_temp": True})

    def manage_startup(self):
        if getattr(self, "readonly", False) is True and self.blocked():
            return
        if check_admin_for_feature("Startup management", self):
            def confirm(name, value):
                return QMessageBox.question(self, "Disable startup item", f"Remove {name} from startup?\n{value}",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes
            count = self.optimizer.disable_startup_items(confirm)
            QMessageBox.information(self, "Startup", f"Disabled {count} selected items")

    def kill_background_apps(self):
        self.start_optimization({"kill_background": True})

    def run_change(self, action, on_success):
        if getattr(self, "readonly", False) is True and self.blocked():
            return
        if self.busy or self.closing:
            self.status_bar.showMessage("Operation already running", 4000)
            return
        self.busy = True
        def done(success):
            self.finish_review(("Applied" if self.saved_settings else "Restored") if success else "Incomplete")
            if success:
                on_success()
                self.dashboard_widget.refresh_hardware()
            else:
                self.on_error("The operation could not be completed. Some settings may have changed.")
        def finished():
            self.busy = False
            self.dispatch_next()
        def failed(message):
            self.finish_review("Interrupted")
            self.on_error(message)
        thread_pool.run_async(action, on_result=done, on_error=failed, on_complete=finished)

    def configure_cpu_throttling(self):
        if getattr(self, "readonly", False) is True and self.blocked():
            return
        """Configure CPU throttling for power saving"""
        from PyQt6.QtWidgets import QInputDialog
        
        value, ok = QInputDialog.getInt(
            self, "CPU Throttling",
            "Enter maximum processor state on battery (30-100):",
            80, 30, 100
        )
        
        if ok and check_admin_for_feature("CPU Throttling", self):
            self.review_dc_setting("Processor limit on battery", value, "Lower limits can reduce performance.")

    def optimize_network(self):
        self.review_dc_setting("Wi-Fi saving mode", 3, "Mode 3 requests maximum Wi-Fi power saving on battery. Network latency may increase.")

    def review_dc_setting(self, name, target, detail):
        from change_review import DC_SETTINGS
        def apply():
            saved = self.saved_settings.get(name)
            if not saved:
                self.on_error("Windows could not read the current setting. No change was made.")
                return
            self.run_change(lambda: self.optimizer.set_dc_limit(*DC_SETTINGS[name], target, saved[0]),
                            lambda: self.status_bar.showMessage(f"{name} verified", 5000))
        self.review_settings({name: target}, detail, apply)

    def apply_profile(self, profile_id):
        if getattr(self, "readonly", False) is True and self.blocked():
            return
        profile = self.profile_manager.get_profile(profile_id)
        if not profile:
            self.on_error("Unknown profile")
            return
        def applied():
            from copy import deepcopy
            candidate = deepcopy(config.config)
            candidate["profiles"]["current"] = profile_id
            settings = profile["settings"]
            for level in ("low", "high"):
                candidate["battery"][level + "_threshold"] = settings.get(level + "_battery_threshold",
                                                                          candidate["battery"][level + "_threshold"])
            try:
                config.save_config(candidate)
            except (ValueError, OSError) as error:
                self.on_error(f"Profile settings changed but could not be saved: {error}")
                return
            self.on_settings_changed()
            self.add_event("optimize", "Profile applied", profile["name"])
            self.status_bar.showMessage(f"Applied {profile['name']}", 5000)
            if settings.get("auto_terminate"):
                QTimer.singleShot(0, self.kill_background_apps)
        settings = profile["settings"]
        plan = ("High performance" if profile_id == "maximum_performance" else
                "Power Saver" if settings.get("enable_battery_saver") else "Balanced")
        targets = {"Plan": plan, "Brightness": settings.get("brightness", 70)}
        if "cpu_limit" in settings:
            targets["Processor limit on battery"] = settings["cpu_limit"]
        details = (f"Low alert: {config.get('battery', 'low_threshold')}% → {settings.get('low_battery_threshold', 'unchanged')}%\n"
                   f"High alert: {config.get('battery', 'high_threshold')}% → {settings.get('high_battery_threshold', 'unchanged')}%\n"
                   "Use Settings to restore alert thresholds. Brightness may change AC and battery display policy."
                   + ("\nReview background apps after applying." if settings.get("auto_terminate") else ""))
        self.review_settings(targets, details,
                             lambda: self.run_change(lambda: self.optimizer.apply_profile(profile_id), applied))

    def on_scheduled_task(self, task_name, task_data):
        self.scheduled_queue.append((task_name, task_data))
        self.dispatch_next()

    def dispatch_next(self):
        if self.busy or self.closing or not self.scheduled_queue:
            return
        if self.optimization_thread and self.optimization_thread.isRunning():
            return
        task_name, task_data = self.scheduled_queue.pop(0)
        QTimer.singleShot(0, self.dispatch_next)
        kind = task_data["type"]
        if self.readonly and kind!="battery_check":
            self.add_event("system","Schedule skipped · monitoring only",task_name)
            return
        self.add_event("system", "Scheduled task triggered", task_name)
        self.scheduler_widget.load_tasks()
        if kind == "profile":
            self.apply_profile(task_data["options"].get("profile"))
        elif kind == "battery_check":
            self.monitor_battery()
        elif kind == "temp_cleanup":
            self.clear_temp_files()
        elif kind == "memory_cleanup":
            self.optimize_memory()
        elif kind in ("optimization", "optimize"):
            self.start_optimization(task_data.get("options") or {"optimize_memory": True, "enable_battery_saver": True})

    def open_system_monitor(self):
        """Open system monitor"""
        if self.system_monitor_window is None or not self.system_monitor_window.isVisible():
            self.system_monitor_window = SystemMonitorUI()
        
        self.system_monitor_window.show()
        self.system_monitor_window.raise_()
        self.system_monitor_window.activateWindow()
    
    def open_settings(self):
        """Open settings dialog"""
        dialog = SettingsDialog(self)
        dialog.theme_changed.connect(self.on_theme_changed)
        dialog.settings_changed.connect(self.on_settings_changed)
        dialog.exec()
    
    def on_theme_changed(self, theme):
        """Handle theme change"""
        from themes.theme_manager import ThemeManager
        theme_manager = ThemeManager()
        
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app:
            theme_manager.apply_theme(app, theme)
        
        # Also update sidebar theme
        self.sidebar.apply_theme(theme)
    
    def on_settings_changed(self):
        """Handle settings change"""
        logger.info("Settings changed, reloading...")
        self.updates.configure()
        self.battery_timer.setInterval(config.get("battery", "check_interval") * 1000)
        self.battery_timer.start()
        interval = config.get("ui", "refresh_interval")
        self.dashboard_widget.update_timer.setInterval(interval * 1000)
        for widget in (self.analytics_charts_widget,self.temperature_widget,self.power_monitor_widget):
            timer = getattr(widget, "update_timer", None) or getattr(widget, "_update_timer", None)
            if timer and timer.isActive():
                timer.setInterval(max(2,interval)*1000)
        self.on_theme_changed(config.get("ui", "theme"))
        self.profile_manager.current_profile = config.get("profiles", "current")
        self.profile_manager.custom_profiles = config.get("profiles", "custom_profiles")
        self.profiles_widget.clear_profiles()
        self.profiles_widget.load_profiles()
        self.scheduler.tasks = config.get("scheduler", "tasks")
        self.scheduler_widget.load_tasks()
        self.scheduler_widget.scheduler_toggle.setChecked(config.get("scheduler", "enabled"))
        self.optimization_widget.brightness_slider.setValue(config.get("optimization", "brightness_level"))
        self.optimization_widget.volume_slider.setValue(config.get("optimization", "volume_level"))
        self.optimization_widget.memory_spin.setValue(config.get("optimization", "memory_threshold"))
        self.optimization_widget.opt_terminate_stopped.toggle.setChecked(False)
        # Reload settings
        self.optimizer.low_battery_threshold = config.get("battery", "low_threshold", default=20)
        self.optimizer.high_battery_threshold = config.get("battery", "high_threshold", default=80)
    
    def apply_saved_theme(self):
        """Apply the configured theme"""
        from themes.theme_manager import ThemeManager
        theme = config.get("ui", "theme")
        theme_manager = ThemeManager()
        
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app:
            theme_manager.apply_theme(app, theme)
        
        # Also update sidebar theme
        self.sidebar.apply_theme(theme)
        
        # Force dark title bar on this window
        theme_manager.force_dark_title_bar(self)
    
    def export_battery_report(self):
        """Export battery report"""
        from PyQt6.QtWidgets import QFileDialog
        
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Export Battery Report",
            "battery_report.json",
            "JSON Files (*.json)"
        )
        
        if filepath:
            if self.battery_health.export_report(filepath):
                QMessageBox.information(self, "Success", f"Report exported to {filepath}")
            else:
                QMessageBox.warning(self, "Error", "Failed to export report")
    
    def show_about(self):
        QMessageBox.about(self,"About Battery Pro",
            f"Smart Battery Optimizer Pro · {VERSION}\nWindows battery monitoring, reports and reviewed power settings.\nReadings and preferences are stored in your Windows profile.")

    def hideEvent(self, event):
        self._pause_widget_updates()
        super().hideEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        self._pause_widget_updates()
        self._resume_active_widget(self.stacked_widget.currentIndex())
        QTimer.singleShot(0, self.dashboard_widget.refresh_hardware)

    def show_window(self):
        """Show main window"""
        self.show()
        self.raise_()
        self.activateWindow()
    
    def on_tray_activated(self, reason):
        """Handle tray icon activation"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            if self.isVisible():
                self.hide()
            else:
                self.show_window()
    
    def closeEvent(self, event):
        if self.closing:
            event.accept()
            return
        """Handle close event"""
        if config.get("ui", "minimize_to_tray", default=True):
            event.ignore()
            self.hide()
            if self.notification_manager:
                self.notification_manager.send_notification(
                    "Battery Optimizer",
                    "Application minimized to system tray"
                )
        else:
            event.ignore()
            self.close_application()
    
    def close_application(self):
        """Close application"""
        reply = QMessageBox.question(
            self, "Confirm Exit",
            ("A plan trial is active. Exiting stops automatic restore. Reopen Battery studio to restore manually." if self.trial else "Are you sure you want to exit?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.busy and not (self.optimization_thread and self.optimization_thread.isRunning()):
                self.status_bar.showMessage("Finish the current operation before exiting",5000)
                return
            self.closing = True
            self.exit_deadline = perf_counter()+8
            self._pause_widget_updates()
            self.studio.clock.stop()
            self.battery_timer.stop()
            self.scheduler.timer.stop()
            if self.optimization_thread and self.optimization_thread.isRunning():
                self.stop_optimization()
            self.flush_exit()

    def flush_exit(self):
        from PyQt6.QtCore import QThreadPool
        from PyQt6.QtWidgets import QApplication
        diagnostic = getattr(self.diagnostics_widget,"worker",None)
        pending = (self.writer.queue or self.writer.running or
                   (self.optimization_thread and self.optimization_thread.isRunning()) or
                   (diagnostic and diagnostic.isRunning()) or
                   QThreadPool.globalInstance().activeThreadCount())
        if pending:
            if perf_counter()<self.exit_deadline:
                self.status_bar.showMessage("Finishing background work…")
                QTimer.singleShot(100,self.flush_exit)
                return
            if self.writer.failures and self.writer.queue and not self.writer.running:
                reply=QMessageBox.question(self,"Unsaved readings",
                    f"Unable to save {len(self.writer.queue)} readings. Exit and discard these unsaved readings?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if reply==QMessageBox.StandardButton.Yes and not self.writer.running:
                    self.writer.retry.stop()
                    self.writer.queue.clear()
                    self.flush_exit()
                    return
            self.closing=False
            self.battery_timer.start()
            if self.scheduler.enabled:
                self.scheduler.timer.start(15000)
            self._resume_active_widget(self.stacked_widget.currentIndex())
            self.show_window()
            QMessageBox.warning(self,"Exit postponed","Background work is still pending. Check storage and retry after it finishes.")
            return
        self.tray_icon.hide()
        if self.system_monitor_window:
            self.system_monitor_window.close()
        QApplication.quit()

    def show_system_properties(self):
        """Show system properties dialog"""
        dialog = SystemPropertiesDialog(self)
        dialog.exec()