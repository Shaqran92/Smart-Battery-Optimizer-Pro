"""
Global Keyboard Shortcuts Module
Provides system-wide hotkey support for quick access to features
"""

import logging
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QMainWindow
from PyQt6.QtCore import Qt, pyqtSignal, QObject

logger = logging.getLogger(__name__)


class KeyboardShortcutsManager(QObject):
    """Manage application keyboard shortcuts"""
    
    # Signals for shortcuts
    show_requested = pyqtSignal()
    minimize_requested = pyqtSignal()
    analytics_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    optimize_requested = pyqtSignal()
    profile_changed = pyqtSignal(str)  # profile name
    
    # Default shortcuts
    DEFAULT_SHORTCUTS = {
        "show": "Alt+B",          # Alt+B for Battery
        "minimize": "Alt+M",      # Alt+M for Minimize
        "analytics": "Alt+A",     # Alt+A for Analytics
        "settings": "Alt+S",      # Alt+S for Settings
        "optimize": "Alt+O",      # Alt+O for Optimize
        "profile_ultra": "Alt+1",  # Alt+1 for Ultra Power Saver
        "profile_balanced": "Alt+2",  # Alt+2 for Balanced
        "profile_gaming": "Alt+3",   # Alt+3 for Gaming
        "profile_office": "Alt+4",   # Alt+4 for Office
    }
    
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.shortcuts = {}
        self._init_shortcuts()
    
    def _init_shortcuts(self):
        """Initialize all keyboard shortcuts"""
        try:
            # Show application
            shortcut = QShortcut(QKeySequence(self.DEFAULT_SHORTCUTS["show"]), self.main_window)
            shortcut.activated.connect(self.show_requested.emit)
            self.shortcuts["show"] = shortcut
            logger.info(f"Show shortcut: {self.DEFAULT_SHORTCUTS['show']}")
            
            # Minimize application
            shortcut = QShortcut(QKeySequence(self.DEFAULT_SHORTCUTS["minimize"]), self.main_window)
            shortcut.activated.connect(self.minimize_requested.emit)
            self.shortcuts["minimize"] = shortcut
            logger.info(f"Minimize shortcut: {self.DEFAULT_SHORTCUTS['minimize']}")
            
            # Show analytics
            shortcut = QShortcut(QKeySequence(self.DEFAULT_SHORTCUTS["analytics"]), self.main_window)
            shortcut.activated.connect(self.analytics_requested.emit)
            self.shortcuts["analytics"] = shortcut
            logger.info(f"Analytics shortcut: {self.DEFAULT_SHORTCUTS['analytics']}")
            
            # Open settings
            shortcut = QShortcut(QKeySequence(self.DEFAULT_SHORTCUTS["settings"]), self.main_window)
            shortcut.activated.connect(self.settings_requested.emit)
            self.shortcuts["settings"] = shortcut
            logger.info(f"Settings shortcut: {self.DEFAULT_SHORTCUTS['settings']}")
            
            # Optimize now
            shortcut = QShortcut(QKeySequence(self.DEFAULT_SHORTCUTS["optimize"]), self.main_window)
            shortcut.activated.connect(self.optimize_requested.emit)
            self.shortcuts["optimize"] = shortcut
            logger.info(f"Optimize shortcut: {self.DEFAULT_SHORTCUTS['optimize']}")
            
            # Profile shortcuts
            profiles = [
                ("profile_ultra", "Ultra Power Saver", "ultra_power_saver"),
                ("profile_balanced", "Balanced", "balanced"),
                ("profile_gaming", "Gaming", "maximum_performance"),
                ("profile_office", "Office", "power_saver"),
            ]
            
            for key, _, name in profiles:
                shortcut = QShortcut(QKeySequence(self.DEFAULT_SHORTCUTS[key]), self.main_window)
                shortcut.activated.connect(lambda n=name: self.profile_changed.emit(n))
                self.shortcuts[key] = shortcut
                logger.info(f"{name} profile shortcut: {self.DEFAULT_SHORTCUTS[key]}")
            
        except Exception as e:
            logger.error(f"Failed to initialize shortcuts: {e}")
    
    def get_shortcut_text(self, action):
        """Get human-readable shortcut text for UI display"""
        return self.DEFAULT_SHORTCUTS.get(action, "")
    
    def get_all_shortcuts(self):
        """Get all shortcuts for help/reference"""
        return {
            "Show Application": self.DEFAULT_SHORTCUTS["show"],
            "Minimize Application": self.DEFAULT_SHORTCUTS["minimize"],
            "View Analytics": self.DEFAULT_SHORTCUTS["analytics"],
            "Open Settings": self.DEFAULT_SHORTCUTS["settings"],
            "Optimize Now": self.DEFAULT_SHORTCUTS["optimize"],
            "Ultra Power Saver Profile": self.DEFAULT_SHORTCUTS["profile_ultra"],
            "Balanced Profile": self.DEFAULT_SHORTCUTS["profile_balanced"],
            "Gaming Profile": self.DEFAULT_SHORTCUTS["profile_gaming"],
            "Office Profile": self.DEFAULT_SHORTCUTS["profile_office"],
        }


def create_shortcuts_help_text():
    """Create help text for keyboard shortcuts"""
    manager = KeyboardShortcutsManager(None)
    shortcuts = manager.get_all_shortcuts()
    
    help_text = "<h3>Keyboard Shortcuts</h3>"
    help_text += "<table border='1' cellpadding='5'>"
    help_text += "<tr><th>Action</th><th>Shortcut</th></tr>"
    
    for action, shortcut in shortcuts.items():
        help_text += f"<tr><td>{action}</td><td><b>{shortcut}</b></td></tr>"
    
    help_text += "</table>"
    
    return help_text
