import sys
import os
import multiprocessing

# CRITICAL: Must be called immediately for frozen executables
# Prevents console windows from spawning when subprocess/multiprocessing is used
if getattr(sys, 'frozen', False):
    multiprocessing.freeze_support()

# ---- Crash handler for frozen (console=False) builds ----
# Writes unhandled exceptions to a file so crashes are diagnosable
def _crash_handler(exc_type, exc_value, exc_tb):
    import traceback
    from pathlib import Path
    crash_file = Path.home() / ".battery_optimizer" / "crash_log.txt"
    crash_file.parent.mkdir(parents=True, exist_ok=True)
    with open(crash_file, "a", encoding="utf-8") as f:
        f.write(f"\n{'='*60}\n")
        f.write(f"Crash at {__import__('datetime').datetime.now()}\n")
        traceback.print_exception(exc_type, exc_value, exc_tb, file=f)
    sys.__excepthook__(exc_type, exc_value, exc_tb)

sys.excepthook = _crash_handler


def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller bundle"""
    if getattr(sys, 'frozen', False):
        # Running as a PyInstaller bundle
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

from src.version import VERSION
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QIcon

# Import configurations
from logger_config import logger
from config import config

from ui.main_window import BatteryOptimizerMainWindow
from themes.theme_manager import ThemeManager

# Import performance optimization modules
from performance_optimizer import performance_monitor, adaptive_interval, memory_manager
from advanced_caching import cache_factory

# Import new improvement modules
from keyboard_shortcuts import KeyboardShortcutsManager

def main():
    """Main application entry point - Optimized for low-spec machines"""
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("Smart Battery Optimizer Pro")
    app.setOrganizationName("BatteryOptimizer")
    app.setApplicationVersion(VERSION)
    
    # Set application icon
    icon_path = resource_path("app_icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    
    if "--smoke-test" in sys.argv:
        window = BatteryOptimizerMainWindow()
        window.tray_icon.hide()
        from PyQt6.QtCore import QThreadPool
        QThreadPool.globalInstance().waitForDone()
        return

    # Each user profile owns one scheduler and one sampling pipeline.
    from pathlib import Path
    from PyQt6.QtCore import QLockFile
    home = Path.home() / ".battery_optimizer"
    home.mkdir(parents=True, exist_ok=True)
    owner = QLockFile(str(home / "desktop.lock"))
    owner.setStaleLockTime(0)
    request = home / "activate.request"
    if not owner.tryLock(0):
        if owner.error() == QLockFile.LockError.LockFailedError:
            request.touch()
            return
        QMessageBox.warning(None, "Unable to start", "Cannot lock the application data folder.")
        return
    # Start performance monitoring
    performance_monitor.start()
    logger.info("Performance monitoring started")
    
    # Monitoring runs without requesting elevation.
    # Optimize memory if needed
    if memory_manager.should_optimize():
        memory_manager.optimize_memory()
    
    try:
        # Apply theme
        theme_manager = ThemeManager()
        theme = config.get("ui", "theme")
        theme_manager.apply_theme(app, theme)
        
        # Create main window
        window = BatteryOptimizerMainWindow()
        
        def activate_requested():
            if not window.closing and request.exists():
                request.unlink(missing_ok=True)
                window.show_window()
        activation = QTimer(window)
        activation.timeout.connect(activate_requested)
        activation.start(1200)
        # Force dark title bar on the main window
        theme_manager.force_dark_title_bar(window)
        
        # Initialize keyboard shortcuts
        shortcuts = KeyboardShortcutsManager(window)
        shortcuts.show_requested.connect(window.show)
        shortcuts.minimize_requested.connect(window.hide)
        logger.info("Keyboard shortcuts initialized (Alt+B=Show, Alt+M=Minimize, Alt+A=Analytics, Alt+S=Settings, Alt+O=Optimize)")
        
        shortcuts.analytics_requested.connect(lambda: window.change_page(8))
        shortcuts.settings_requested.connect(window.open_settings)
        shortcuts.optimize_requested.connect(window.show_optimization_page)
        shortcuts.profile_changed.connect(window.apply_profile)

        if not config.get("ui", "start_minimized", default=False) or not window.tray_icon.isSystemTrayAvailable():
            window.show()
        else:
            window.hide()

        logger.info("Application started successfully - v%s", VERSION)
        logger.info(f"Memory Manager: {memory_manager.get_memory_stats()}")
        logger.info(f"Adaptive Interval: {adaptive_interval.get_optimal_interval()}s")
        logger.info("New Features: System Tray, Keyboard Shortcuts, ML Analytics")
        
        # Run application
        sys.exit(app.exec())
        
    except Exception as e:
        logger.critical(f"Fatal error: {e}", exc_info=True)
        
        # Stop performance monitoring
        performance_monitor.stop()
        
        QMessageBox.critical(
            None,
            "Fatal Error",
            f"An unexpected error occurred:\n\n{str(e)}\n\nPlease check the log file for details."
        )
        sys.exit(1)
    finally:
        # Cleanup
        performance_monitor.stop()
        cache_factory.clear_all()

        logger.info("Application shutdown complete")
        owner.unlock()

if __name__ == "__main__":
    main()