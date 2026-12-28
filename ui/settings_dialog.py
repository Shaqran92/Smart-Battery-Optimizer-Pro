import logging
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget, QLabel,
    QPushButton, QSpinBox, QCheckBox, QComboBox, QGroupBox, QFormLayout,
    QListWidget, QMessageBox, QLineEdit, QTimeEdit, QScrollArea
)
from PyQt6.QtCore import Qt, QTime, pyqtSignal
from PyQt6.QtGui import QFont, QColor

from config import config
from profiles import BatteryProfile
from ui.custom_widgets import ModernCard, AnimatedButton, ToggleSwitch

logger = logging.getLogger(__name__)

class SettingsDialog(QDialog):
    """Modern settings dialog with PyQt6"""
    
    settings_changed = pyqtSignal()
    theme_changed = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumSize(620, 470)
        self.resize(820, min(740, self.screen().availableGeometry().height() - 50))
        self.setModal(True)
        
        # Apply Intel Dark Theme styling
        self.setStyleSheet("""
            QDialog {
                background-color: #0b1120;
            }
            QLabel {
                color: #ffffff;
                background: transparent;
            }
            QGroupBox {
                color: #00b4d8;
                font-weight: bold;
                border: 1px solid #1e293b;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 10px;
                background-color: #151e2d;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px;
            }
            QSpinBox, QLineEdit, QTimeEdit {
                background-color: #151e2d;
                border: 1px solid #1e293b;
                border-radius: 6px;
                padding: 8px 12px;
                color: #ffffff;
                min-height: 20px;
            }
            QSpinBox:focus, QLineEdit:focus, QTimeEdit:focus {
                border-color: #00b4d8;
            }
            QComboBox {
                background-color: #151e2d;
                border: 1px solid #1e293b;
                border-radius: 6px;
                padding: 8px 12px;
                color: #ffffff;
                min-height: 20px;
            }
            QComboBox::drop-down {
                border: none;
                padding-right: 10px;
            }
            QComboBox QAbstractItemView {
                background-color: #151e2d;
                color: #ffffff;
                selection-background-color: #00b4d8;
                selection-color: #0b1120;
            }
            QCheckBox {
                color: #ffffff;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 1px solid #1e293b;
                background-color: #151e2d;
            }
            QCheckBox::indicator:checked {
                background-color: #00b4d8;
                border-color: #00b4d8;
            }
            QListWidget {
                background-color: #151e2d;
                border: 1px solid #1e293b;
                border-radius: 6px;
                color: #ffffff;
            }
            QListWidget::item {
                padding: 8px;
            }
            QListWidget::item:selected {
                background-color: #00b4d8;
                color: #0b1120;
            }
            QTabWidget::pane {
                border: 1px solid #1e293b;
                background: #151e2d;
                border-radius: 8px;
            }
            QTabBar::tab {
                background: #0b1120;
                color: #94a3b8;
                padding: 10px 18px;
                margin-right: 2px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background: #151e2d;
                color: #00b4d8;
                border-bottom: 2px solid #00b4d8;
            }
            QTabBar::tab:hover:!selected {
                color: #ffffff;
            }
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: #151e2d;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #00b4d8;
                min-height: 20px;
                border-radius: 5px;
            }
        """)
        
        self.profile_manager = BatteryProfile()
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Title
        title = QLabel("Settings")
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        # Tab widget
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        
        # Add tabs
        self.tabs.addTab(self.create_general_tab(), "General")
        self.tabs.addTab(self.create_battery_tab(), "Battery")
        self.tabs.addTab(self.create_optimization_tab(), "Optimization")
        self.tabs.addTab(self.create_processes_tab(), "Processes")
        self.tabs.addTab(self.create_notifications_tab(), "Notifications")
        self.tabs.addTab(self.create_advanced_tab(), "Advanced")
        
        layout.addWidget(self.tabs)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.reset_button = AnimatedButton("Reset to Defaults")
        self.reset_button._color = QColor("#FF9800")
        self.reset_button._hover_color = QColor("#F57C00")
        self.reset_button.clicked.connect(self.reset_to_defaults)
        button_layout.addWidget(self.reset_button)
        
        button_layout.addStretch()
        
        self.save_button = AnimatedButton("Save")
        self.save_button.clicked.connect(self.save_settings)
        button_layout.addWidget(self.save_button)
        
        self.cancel_button = AnimatedButton("Cancel")
        self.cancel_button._color = QColor("#757575")
        self.cancel_button._hover_color = QColor("#616161")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)
    
    def create_general_tab(self):
        """Create general settings tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # UI Settings
        ui_group = ModernCard()
        ui_layout = QFormLayout()
        ui_layout.setContentsMargins(20, 20, 20, 20)
        ui_layout.setSpacing(15)
        
        title = QLabel("User Interface")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        ui_layout.addRow(title)
        
        self.start_minimized_toggle = ToggleSwitch()
        self.start_minimized_toggle.setAccessibleName("Start minimized")
        ui_layout.addRow("Start Minimized:", self.start_minimized_toggle)
        
        self.minimize_to_tray_toggle = ToggleSwitch()
        self.minimize_to_tray_toggle.setAccessibleName("Minimize to tray")
        ui_layout.addRow("Minimize to Tray:", self.minimize_to_tray_toggle)
        
        self.show_notifications_toggle = ToggleSwitch()
        self.show_notifications_toggle.setAccessibleName("Show notifications")
        ui_layout.addRow("Show Notifications:", self.show_notifications_toggle)
        
        self.refresh_interval_spin = QSpinBox()
        self.refresh_interval_spin.setRange(1, 60)
        self.refresh_interval_spin.setSuffix(" seconds")
        ui_layout.addRow("Live data interval:", self.refresh_interval_spin)
        self.release_checks=QCheckBox("Check GitHub every 6 hours")
        self.release_checks.setToolTip("Check for stable releases in the background. Downloads require your confirmation.")
        ui_layout.addRow("Software updates:",self.release_checks)
        
        ui_group.setLayout(ui_layout)
        layout.addWidget(ui_group)
        
        # Logging Settings
        log_group = ModernCard()
        log_layout = QFormLayout()
        log_layout.setContentsMargins(20, 20, 20, 20)
        log_layout.setSpacing(15)
        
        log_title = QLabel("Logging")
        log_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        log_title.setStyleSheet("color: #00b4d8; background: transparent;")
        log_layout.addRow(log_title)
        
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
        log_layout.addRow("Log Level:", self.log_level_combo)
        
        self.max_log_size_spin = QSpinBox()
        self.max_log_size_spin.setRange(1, 100)
        self.max_log_size_spin.setSuffix(" MB")
        log_layout.addRow("Max Log Size:", self.max_log_size_spin)
        
        self.log_backup_count_spin = QSpinBox()
        self.log_backup_count_spin.setRange(1, 20)
        log_layout.addRow("Log Backup Count:", self.log_backup_count_spin)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_battery_tab(self):
        """Create battery settings tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Battery Thresholds
        threshold_group = ModernCard()
        threshold_layout = QFormLayout()
        threshold_layout.setContentsMargins(20, 20, 20, 20)
        threshold_layout.setSpacing(15)
        
        title = QLabel("Battery Thresholds")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        threshold_layout.addRow(title)
        
        self.low_threshold_spin = QSpinBox()
        self.low_threshold_spin.setRange(5, 50)
        self.low_threshold_spin.setSuffix("%")
        threshold_layout.addRow("Low Battery Threshold:", self.low_threshold_spin)
        
        self.high_threshold_spin = QSpinBox()
        self.high_threshold_spin.setRange(50, 100)
        self.high_threshold_spin.setSuffix("%")
        threshold_layout.addRow("High Battery Threshold:", self.high_threshold_spin)
        
        self.check_interval_spin = QSpinBox()
        self.check_interval_spin.setRange(10, 300)
        self.check_interval_spin.setSuffix(" seconds")
        threshold_layout.addRow("Battery sample interval:", self.check_interval_spin)
        
        threshold_group.setLayout(threshold_layout)
        layout.addWidget(threshold_group)
        
        # Smart Features
        smart_group = ModernCard()
        smart_layout = QFormLayout()
        smart_layout.setContentsMargins(20, 20, 20, 20)
        smart_layout.setSpacing(15)
        
        smart_title = QLabel("Smart Features")
        smart_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        smart_title.setStyleSheet("color: #00b4d8; background: transparent;")
        smart_layout.addRow(smart_title)
        
        self.smart_charging_toggle = ToggleSwitch()
        self.smart_charging_toggle.setAccessibleName("Smart charging")
        smart_layout.addRow("High charge reminders:", self.smart_charging_toggle)
        
        self.auto_optimize_toggle = ToggleSwitch()
        self.auto_optimize_toggle.setAccessibleName("Auto optimize")
        smart_layout.addRow("On low battery, trim memory and switch to Power Saver:", self.auto_optimize_toggle)
        
        smart_group.setLayout(smart_layout)
        layout.addWidget(smart_group)
        
        # Charge Reminder Feature
        charge_limit_group = ModernCard()
        charge_limit_layout = QFormLayout()
        charge_limit_layout.setContentsMargins(20, 20, 20, 20)
        charge_limit_layout.setSpacing(15)
        
        charge_title = QLabel("Charge Reminder")
        charge_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        charge_title.setStyleSheet("color: #00b4d8; background: transparent;")
        charge_limit_layout.addRow(charge_title)
        
        charge_desc = QLabel("Shows a notification at the chosen level. Charging continues under hardware control.")
        charge_desc.setStyleSheet("color: #94a3b8; background: transparent;")
        charge_desc.setWordWrap(True)
        charge_limit_layout.addRow(charge_desc)
        
        self.charge_limit_toggle = ToggleSwitch()
        self.charge_limit_toggle.setAccessibleName("Charge reminder")
        charge_limit_layout.addRow("Enable Charge Reminder:", self.charge_limit_toggle)
        
        self.charge_limit_spin = QSpinBox()
        self.charge_limit_spin.setRange(60, 100)
        self.charge_limit_spin.setSuffix("%")
        self.charge_limit_spin.setToolTip("Battery will notify you when this level is reached")
        charge_limit_layout.addRow("Charge Reminder Threshold:", self.charge_limit_spin)
        
        charge_limit_group.setLayout(charge_limit_layout)
        layout.addWidget(charge_limit_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_optimization_tab(self):
        """Create optimization settings tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        opt_group = ModernCard()
        opt_layout = QFormLayout()
        opt_layout.setContentsMargins(20, 20, 20, 20)
        opt_layout.setSpacing(15)
        
        title = QLabel("Optimization Settings")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        opt_layout.addRow(title)
        
        self.brightness_spin = QSpinBox()
        self.brightness_spin.setRange(10, 100)
        self.brightness_spin.setSuffix("%")
        opt_layout.addRow("Default Brightness Level:", self.brightness_spin)
        
        self.volume_spin = QSpinBox()
        self.volume_spin.setRange(0, 100)
        self.volume_spin.setSuffix("%")
        opt_layout.addRow("Default Volume Level:", self.volume_spin)
        
        self.memory_threshold_spin = QSpinBox()
        self.memory_threshold_spin.setRange(100, 1000)
        self.memory_threshold_spin.setSuffix(" MB")
        opt_layout.addRow("Memory Threshold:", self.memory_threshold_spin)
        
        opt_group.setLayout(opt_layout)
        layout.addWidget(opt_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_processes_tab(self):
        """Create processes settings tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Excluded processes
        excluded_group = ModernCard()
        excluded_layout = QVBoxLayout()
        excluded_layout.setContentsMargins(20, 20, 20, 20)
        excluded_layout.setSpacing(15)
        
        title = QLabel("Excluded Processes")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        excluded_layout.addWidget(title)
        
        desc = QLabel("These processes will never be terminated during optimization:")
        desc.setStyleSheet("color: #94a3b8; background: transparent;")
        excluded_layout.addWidget(desc)
        
        self.excluded_list = QListWidget()
        self.excluded_list.setMinimumHeight(150)
        excluded_layout.addWidget(self.excluded_list)
        
        btn_layout = QHBoxLayout()
        add_btn = AnimatedButton("Add")
        add_btn.clicked.connect(lambda: self.add_process_to_list(self.excluded_list))
        remove_btn = AnimatedButton("Remove")
        remove_btn._color = QColor("#F44336")
        remove_btn._hover_color = QColor("#D32F2F")
        remove_btn.clicked.connect(lambda: self.remove_process_from_list(self.excluded_list))
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(remove_btn)
        btn_layout.addStretch()
        excluded_layout.addLayout(btn_layout)
        
        excluded_group.setLayout(excluded_layout)
        layout.addWidget(excluded_group)
        
        # Auto terminate
        auto_group = ModernCard()
        auto_layout = QFormLayout()
        auto_layout.setContentsMargins(20, 20, 20, 20)
        
        auto_title = QLabel("Automatic Actions")
        auto_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        auto_title.setStyleSheet("color: #00b4d8; background: transparent;")
        auto_layout.addRow(auto_title)
        
        self.auto_terminate_toggle = ToggleSwitch()
        self.auto_terminate_toggle.setAccessibleName("Auto terminate")
        auto_layout.addRow("Review stopped processes during optimization:", self.auto_terminate_toggle)
        
        auto_group.setLayout(auto_layout)
        layout.addWidget(auto_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_notifications_tab(self):
        """Create notifications settings tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        notif_group = ModernCard()
        notif_layout = QFormLayout()
        notif_layout.setContentsMargins(20, 20, 20, 20)
        notif_layout.setSpacing(15)
        
        title = QLabel("Notification Settings")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        notif_layout.addRow(title)
        
        self.notif_low_battery_toggle = ToggleSwitch()
        self.notif_low_battery_toggle.setAccessibleName("Notif low battery")
        self.notif_low_battery_toggle.setChecked(True)
        notif_layout.addRow("Low Battery Alert:", self.notif_low_battery_toggle)
        
        self.notif_full_battery_toggle = ToggleSwitch()
        self.notif_full_battery_toggle.setAccessibleName("Notif full battery")
        self.notif_full_battery_toggle.setChecked(True)
        notif_layout.addRow("Full Battery Alert:", self.notif_full_battery_toggle)
        
        self.notif_optimization_toggle = ToggleSwitch()
        self.notif_optimization_toggle.setAccessibleName("Notif optimization")
        self.notif_optimization_toggle.setChecked(True)
        notif_layout.addRow("Optimization Complete:", self.notif_optimization_toggle)
        
        self.notif_sound_toggle = ToggleSwitch()
        self.notif_sound_toggle.setAccessibleName("Notif sound")
        notif_layout.addRow("Sound Alerts:", self.notif_sound_toggle)
        
        notif_group.setLayout(notif_layout)
        layout.addWidget(notif_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_appearance_tab(self):
        """Create appearance tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        appearance_group = ModernCard()
        appearance_layout = QFormLayout()
        appearance_layout.setContentsMargins(20, 20, 20, 20)
        appearance_layout.setSpacing(15)
        
        # Theme selection removed - using light theme only
        # This reduces complexity and improves performance on low-spec machines
        
        appearance_group.setLayout(appearance_layout)
        layout.addWidget(appearance_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def create_advanced_tab(self):
        """Create advanced settings tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        advanced_group = ModernCard()
        advanced_layout = QVBoxLayout()
        advanced_layout.setContentsMargins(20, 20, 20, 20)
        advanced_layout.setSpacing(15)
        
        title = QLabel("Advanced Settings")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        advanced_layout.addWidget(title)
        
        warning = QLabel("Caution: Changing these settings may affect system stability")
        warning.setStyleSheet("color: #FF9800; font-weight: bold; background: transparent;")
        advanced_layout.addWidget(warning)
        
        # Export/Import config
        config_layout = QHBoxLayout()
        export_btn = AnimatedButton("Export Config")
        export_btn.clicked.connect(self.export_config)
        import_btn = AnimatedButton("Import Config")
        import_btn.clicked.connect(self.import_config)
        config_layout.addWidget(export_btn)
        config_layout.addWidget(import_btn)
        restore = AnimatedButton("Restore previous settings")
        restore.clicked.connect(self.restore_previous)
        config_layout.addWidget(restore)
        config_layout.addStretch()
        advanced_layout.addLayout(config_layout)
        
        # Clear data
        clear_layout = QHBoxLayout()
        clear_logs_btn = AnimatedButton("Clear Logs")
        clear_logs_btn._color = QColor("#F44336")
        clear_logs_btn._hover_color = QColor("#D32F2F")
        clear_logs_btn.clicked.connect(self.clear_logs)
        clear_history_btn = AnimatedButton("Clear History")
        clear_history_btn._color = QColor("#F44336")
        clear_history_btn._hover_color = QColor("#D32F2F")
        clear_history_btn.clicked.connect(self.clear_history)
        clear_layout.addWidget(clear_logs_btn)
        clear_layout.addWidget(clear_history_btn)
        clear_layout.addStretch()
        advanced_layout.addLayout(clear_layout)
        
        advanced_group.setLayout(advanced_layout)
        layout.addWidget(advanced_group)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def add_process_to_list(self, list_widget):
        """Add process to list"""
        from PyQt6.QtWidgets import QInputDialog
        
        text, ok = QInputDialog.getText(
            self, 
            "Add Process", 
            "Enter process name (e.g., chrome.exe):"
        )
        if ok and text:
            list_widget.addItem(text)
    
    def remove_process_from_list(self, list_widget):
        """Remove process from list"""
        current_item = list_widget.currentItem()
        if current_item:
            list_widget.takeItem(list_widget.row(current_item))
    
    def load_settings(self):
        """Load settings from config"""
        # General
        self.start_minimized_toggle.setChecked(config.get("ui", "start_minimized", default=False))
        self.minimize_to_tray_toggle.setChecked(config.get("ui", "minimize_to_tray", default=True))
        self.notif_sound_toggle.setChecked(config.get("ui", "notify_sound"))
        self.notif_low_battery_toggle.setChecked(config.get("ui", "notify_low"))
        self.notif_full_battery_toggle.setChecked(config.get("ui", "notify_full"))
        self.notif_optimization_toggle.setChecked(config.get("ui", "notify_optimization"))
        self.show_notifications_toggle.setChecked(config.get("ui", "show_notifications", default=True))
        self.refresh_interval_spin.setValue(config.get("ui", "refresh_interval", default=3))
        self.release_checks.setChecked(config.get("ui","release_checks",default=True))
        
        # Logging
        self.log_level_combo.setCurrentText(config.get("logging", "level", default="INFO"))
        self.max_log_size_spin.setValue(config.get("logging", "max_file_size", default=10485760) // (1024 * 1024))
        self.log_backup_count_spin.setValue(config.get("logging", "backup_count", default=5))
        
        # Battery
        self.low_threshold_spin.setValue(config.get("battery", "low_threshold", default=20))
        self.high_threshold_spin.setValue(config.get("battery", "high_threshold", default=80))
        self.check_interval_spin.setValue(config.get("battery", "check_interval", default=60))
        self.smart_charging_toggle.setChecked(config.get("battery", "enable_smart_charging", default=True))
        self.auto_optimize_toggle.setChecked(config.get("optimization", "auto_optimize_on_low_battery", default=True))
        self.charge_limit_toggle.setChecked(config.get("battery", "charge_limit_enabled", default=False))
        self.charge_limit_spin.setValue(config.get("battery", "charge_limit_threshold", default=80))
        
        # Optimization
        self.brightness_spin.setValue(config.get("optimization", "brightness_level", default=30))
        self.volume_spin.setValue(config.get("optimization", "volume_level", default=30))
        self.memory_threshold_spin.setValue(config.get("optimization", "memory_threshold", default=300))
        
        # Processes
        excluded = config.get("processes", "excluded", default=[])
        self.excluded_list.clear()
        self.excluded_list.addItems(excluded)
        self.auto_terminate_toggle.setChecked(config.get("processes", "auto_terminate_stopped", default=False))
        
        # Appearance - Light theme only (removed dark mode option)
    
    def save_settings(self):
        """Save settings to config"""
        from copy import deepcopy
        candidate = deepcopy(config.config)
        # General
        candidate["ui"]["start_minimized"] = self.start_minimized_toggle.isChecked()
        candidate["ui"]["minimize_to_tray"] = self.minimize_to_tray_toggle.isChecked()
        candidate["ui"]["notify_sound"] = self.notif_sound_toggle.isChecked()
        candidate["ui"]["notify_low"] = self.notif_low_battery_toggle.isChecked()
        candidate["ui"]["notify_full"] = self.notif_full_battery_toggle.isChecked()
        candidate["ui"]["notify_optimization"] = self.notif_optimization_toggle.isChecked()
        candidate["ui"]["show_notifications"] = self.show_notifications_toggle.isChecked()
        candidate["ui"]["refresh_interval"] = self.refresh_interval_spin.value()
        candidate["ui"]["release_checks"] = self.release_checks.isChecked()
        
        # Logging
        candidate["logging"]["level"] = self.log_level_combo.currentText()
        candidate["logging"]["max_file_size"] = self.max_log_size_spin.value() * 1024 * 1024
        candidate["logging"]["backup_count"] = self.log_backup_count_spin.value()
        
        # Battery
        candidate["battery"]["low_threshold"] = self.low_threshold_spin.value()
        candidate["battery"]["high_threshold"] = self.high_threshold_spin.value()
        candidate["battery"]["check_interval"] = self.check_interval_spin.value()
        candidate["battery"]["enable_smart_charging"] = self.smart_charging_toggle.isChecked()
        candidate["optimization"]["auto_optimize_on_low_battery"] = self.auto_optimize_toggle.isChecked()
        candidate["battery"]["charge_limit_enabled"] = self.charge_limit_toggle.isChecked()
        candidate["battery"]["charge_limit_threshold"] = self.charge_limit_spin.value()
        
        # Optimization
        candidate["optimization"]["brightness_level"] = self.brightness_spin.value()
        candidate["optimization"]["volume_level"] = self.volume_spin.value()
        candidate["optimization"]["memory_threshold"] = self.memory_threshold_spin.value()
        
        # Processes
        excluded = [self.excluded_list.item(i).text() for i in range(self.excluded_list.count())]
        candidate["processes"]["excluded"] = excluded
        candidate["processes"]["auto_terminate_stopped"] = self.auto_terminate_toggle.isChecked()

        try:
            config.save_config(candidate)
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "Settings not saved", str(error))
            return
        self.settings_changed.emit()
        self.accept()
        
        QMessageBox.information(self, "Settings Saved", "Settings have been saved successfully!")
    
    def reset_to_defaults(self):
        """Reset all settings to defaults"""
        reply = QMessageBox.question(
            self,
            "Reset Settings",
            "Are you sure you want to reset all settings to defaults?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                config.reset_to_defaults()
            except OSError as error:
                QMessageBox.warning(self, "Reset failed", str(error))
                return
            self.settings_changed.emit()
            self.load_settings()
            QMessageBox.information(self, "Reset Complete", "Settings have been reset to defaults!")
    
    def export_config(self):
        """Export configuration to file"""
        from PyQt6.QtWidgets import QFileDialog
        import json
        
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Export Configuration",
            "battery_optimizer_config.json",
            "JSON Files (*.json)"
        )
        
        if filepath:
            try:
                with open(filepath, 'w') as f:
                    json.dump(config.config, f, indent=4)
                QMessageBox.information(self, "Success", f"Configuration exported to {filepath}")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to export: {str(e)}")
    
    def restore_previous(self):
        backup = config.backup_dir / "previous.json"
        if not backup.is_file():
            QMessageBox.information(self, "Settings", "No previous settings are available.")
            return
        if QMessageBox.question(self, "Restore settings", "Replace current settings with the previous save?") == QMessageBox.StandardButton.Yes:
            self.load_configuration_file(backup)

    def import_config(self):
        """Import configuration from file"""
        from PyQt6.QtWidgets import QFileDialog
        import json
        
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Import Configuration",
            "",
            "JSON Files (*.json)"
        )
        
        if filepath:
            self.load_configuration_file(filepath)

    def load_configuration_file(self, filepath):
        import json
        try:
            with open(filepath, encoding="utf-8-sig") as f:
                imported_config = json.load(f)
            config.save_config(imported_config)
            self.settings_changed.emit()
            self.load_settings()
            QMessageBox.information(self, "Success", "Configuration imported successfully!")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to import: {str(e)}")

    def clear_logs(self):
        """Clear log files"""
        from pathlib import Path
        import os
        
        reply = QMessageBox.question(
            self,
            "Clear Logs",
            "Are you sure you want to delete all log files?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                log_dir = Path.home() / ".battery_optimizer" / "logs"
                count = 0
                if log_dir.exists():
                    for log_file in log_dir.glob("*.log*"):
                        log_file.unlink()
                        count += 1
                QMessageBox.information(self, "Success", f"Deleted {count} log files")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to clear logs: {str(e)}")
    
    def clear_history(self):
        """Clear battery history"""
        from pathlib import Path
        
        reply = QMessageBox.question(
            self,
            "Clear History",
            "Are you sure you want to delete battery history data?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.parent().clear_history()
                QMessageBox.information(self, "Success", "Battery history cleared!")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to clear history: {str(e)}")