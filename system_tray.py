"""
System Tray Integration Module
Provides system tray icon with quick-access menu and battery status
Optimized for low-spec machines with minimal resource usage
"""

import sys
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QApplication, QMessageBox
from PyQt6.QtGui import QIcon, QColor, QPixmap, QPainter, QFont
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
import logging

logger = logging.getLogger(__name__)


class SystemTrayManager(QObject):
    """Manage system tray icon and quick-access menu"""
    
    # Signals
    show_requested = pyqtSignal()
    hide_requested = pyqtSignal()
    exit_requested = pyqtSignal()
    profile_changed = pyqtSignal(str)  # profile_name
    
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.tray_icon = None
        self.tray_menu = None
        self.battery_label = None
        self.profile_actions = {}
        self._battery_percent = 100
        self._battery_status = "AC Power"
        self._current_profile = "Balanced"
        
        self.init_tray()
    
    def init_tray(self):
        """Initialize system tray icon"""
        try:
            # Create tray icon
            self.tray_icon = QSystemTrayIcon()
            self.tray_icon.setVisible(True)
            
            # Create tray menu
            self.tray_menu = QMenu()
            self.tray_icon.setContextMenu(self.tray_menu)
            
            # Connect tray icon click
            self.tray_icon.activated.connect(self._on_tray_activated)
            
            # Build menu
            self._build_menu()
            
            # Set initial icon
            self.update_tray_icon(100, "AC Power")
            
            logger.info("System tray initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize system tray: {e}")
    
    def _build_menu(self):
        """Build system tray context menu"""
        self.tray_menu.clear()
        self.profile_actions.clear()
        
        # Battery Status (non-clickable label)
        self.battery_label = self.tray_menu.addAction(f"Battery: {self._battery_percent}% - {self._battery_status}")
        self.battery_label.setEnabled(False)
        
        self.tray_menu.addSeparator()
        
        # Power Profiles submenu
        profiles_menu = self.tray_menu.addMenu("Power Profiles")
        
        profiles = [
            ("Ultra Power Saver", "ultra"),
            ("Balanced", "balanced"),
            ("Gaming", "gaming"),
            ("Office", "office")
        ]
        
        for name, key in profiles:
            action = profiles_menu.addAction(name)
            action.triggered.connect(lambda checked, k=key, n=name: self._on_profile_selected(n, k))
            self.profile_actions[key] = action
        
        self.tray_menu.addSeparator()
        
        # Quick Actions
        analytics_action = self.tray_menu.addAction("View Analytics")
        analytics_action.triggered.connect(self._on_analytics_clicked)
        
        optimizer_action = self.tray_menu.addAction("Optimize Now")
        optimizer_action.triggered.connect(self._on_optimize_clicked)
        
        self.tray_menu.addSeparator()
        
        # Show/Hide
        show_action = self.tray_menu.addAction("Show Application")
        show_action.triggered.connect(self._on_show_clicked)
        
        self.tray_menu.addSeparator()
        
        # Settings
        settings_action = self.tray_menu.addAction("Settings")
        settings_action.triggered.connect(self._on_settings_clicked)
        
        # About
        about_action = self.tray_menu.addAction("About")
        about_action.triggered.connect(self._on_about_clicked)
        
        self.tray_menu.addSeparator()
        
        # Exit
        exit_action = self.tray_menu.addAction("Exit")
        exit_action.triggered.connect(self._on_exit_clicked)
    
    def _on_tray_activated(self, reason):
        """Handle tray icon activation (single click on Windows usually activates context menu)"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            # Double-click: toggle window
            if self.main_window.isVisible():
                self.hide_requested.emit()
            else:
                self.show_requested.emit()
    
    def _on_profile_selected(self, profile_name, profile_key):
        """Handle profile selection from tray menu"""
        self._current_profile = profile_name
        self.profile_changed.emit(profile_name)
        self._show_notification(f"{profile_name} Profile Activated",
                               f"Switched to {profile_name} profile")
    
    def _on_analytics_clicked(self):
        """Show analytics"""
        self.show_requested.emit()
        # Signal main window to open analytics tab
        if hasattr(self.main_window, 'show_analytics'):
            self.main_window.show_analytics()
    
    def _on_optimize_clicked(self):
        """Trigger immediate optimization"""
        if hasattr(self.main_window, 'optimize_now'):
            self.main_window.optimize_now()
        self._show_notification("Optimization Started",
                               "System optimization in progress...")
    
    def _on_show_clicked(self):
        """Show main window"""
        self.show_requested.emit()
    
    def _on_settings_clicked(self):
        """Open settings"""
        self.show_requested.emit()
        if hasattr(self.main_window, 'show_settings'):
            self.main_window.show_settings()
    
    def _on_about_clicked(self):
        """Show about dialog"""
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle("About Smart Battery Optimizer Pro")
        from src.version import VERSION
        msg.setText(f"Smart Battery Optimizer Pro v{VERSION}")
        msg.setInformativeText(
            "Advanced battery management for Windows machines\n\n"
            "Features:\n"
            "• Intelligent power profiling\n"
            "• Real-time battery analytics\n"
            "• System optimization\n"
            "• Performance monitoring\n\n"
            "© 2024 Battery Optimizer"
        )
        msg.exec()
    
    def _on_exit_clicked(self):
        """Exit application"""
        reply = QMessageBox.question(
            self.main_window,
            "Exit Application",
            "Are you sure you want to exit Smart Battery Optimizer?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.exit_requested.emit()
    
    def update_tray_icon(self, battery_percent, battery_status):
        """Update tray icon with current battery status"""
        self._battery_percent = battery_percent
        self._battery_status = battery_status
        
        # Create icon with battery indicator
        pixmap = self._create_battery_icon(battery_percent)
        icon = QIcon(pixmap)
        self.tray_icon.setIcon(icon)
        
        # Update tooltip
        tooltip = f"Smart Battery Optimizer\nBattery: {battery_percent}% - {battery_status}\nProfile: {self._current_profile}"
        self.tray_icon.setToolTip(tooltip)
        
        # Update menu label if menu exists
        if self.battery_label:
            self.battery_label.setText(f"Battery: {battery_percent}% - {battery_status}")
    
    def _create_battery_icon(self, battery_percent):
        """Create a battery icon pixmap with percentage indicator"""
        size = 64
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Background circle
        painter.setBrush(QColor(33, 150, 243))  # Blue
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(0, 0, size, size)
        
        # Determine color based on battery percentage
        if battery_percent <= 20:
            color = QColor(244, 67, 54)  # Red
        elif battery_percent <= 50:
            color = QColor(255, 152, 0)  # Orange
        else:
            color = QColor(76, 175, 80)  # Green
        
        painter.setBrush(color)
        painter.drawEllipse(0, 0, size, size)
        
        # Draw battery percentage text
        painter.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        painter.setPen(Qt.GlobalColor.white)
        painter.drawText(0, 0, size, size, Qt.AlignmentFlag.AlignCenter, f"{battery_percent}%")
        
        painter.end()
        return pixmap
    
    def _show_notification(self, title, message):
        """Show system tray notification"""
        if self.tray_icon:
            self.tray_icon.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 5000)
    
    def show_battery_notification(self, message, icon_type="information"):
        """Show battery-related notification"""
        icon_map = {
            "information": QSystemTrayIcon.MessageIcon.Information,
            "warning": QSystemTrayIcon.MessageIcon.Warning,
            "critical": QSystemTrayIcon.MessageIcon.Critical
        }
        
        if self.tray_icon:
            self.tray_icon.showMessage("Battery Optimizer", message, 
                                      icon_map.get(icon_type, QSystemTrayIcon.MessageIcon.Information), 
                                      5000)
    
    def set_current_profile(self, profile_name):
        """Set current profile (update UI without triggering changed signal)"""
        self._current_profile = profile_name
        if self.battery_label:
            # Tooltip will update on next battery update
            pass
    
    def enable_tray(self, enabled=True):
        """Enable or disable system tray"""
        if self.tray_icon:
            self.tray_icon.setVisible(enabled)
    
    def cleanup(self):
        """Cleanup tray resources"""
        if self.tray_icon:
            self.tray_icon.hide()


# Create global instance
_tray_manager = None


def get_tray_manager():
    """Get global tray manager instance"""
    return _tray_manager


def init_tray_manager(main_window):
    """Initialize global tray manager"""
    global _tray_manager
    _tray_manager = SystemTrayManager(main_window)
    return _tray_manager
