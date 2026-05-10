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

import logging
from PyQt6.QtWidgets import QApplication, QMessageBox, QSplashScreen, QWidget, QVBoxLayout, QLabel, QProgressBar
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty, QRect
from PyQt6.QtGui import QPixmap, QPainter, QColor, QFont, QLinearGradient, QPen, QBrush, QIcon

# Import configurations
from logger_config import logger_config, logger
from config import config
from admin_utils import is_admin, request_admin_with_dialog, run_as_admin
from ui.main_window import BatteryOptimizerMainWindow
from themes.theme_manager import ThemeManager

# Import performance optimization modules
from performance_optimizer import performance_monitor, adaptive_interval, memory_manager
from advanced_caching import cache_factory

# Import new improvement modules
from system_tray import init_tray_manager
from auto_update import AutoUpdateManager
from keyboard_shortcuts import KeyboardShortcutsManager
from analytics_ml import get_ml_analytics
from system_health import SystemHealthDashboard

class AnimatedSplashScreen(QWidget):
    """Premium animated splash screen with particles and glassmorphism"""
    
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(650, 500)
        
        # Set rounded corners mask
        from PyQt6.QtGui import QRegion, QPainterPath
        path = QPainterPath()
        path.addRoundedRect(0, 0, 650, 500, 24, 24)
        region = QRegion(path.toFillPolygon().toPolygon())
        self.setMask(region)
        
        # Center on screen
        screen = QApplication.primaryScreen().geometry()
        self.move((screen.width() - 650) // 2, (screen.height() - 500) // 2)
        
        # Animation properties
        self._opacity = 0.0
        self._progress = 0
        self._gradient_offset = 0.0
        self._pulse = 1.0
        self._rotate = 0.0
        self._current_icon = "⚡"
        self._particles = []
        
        # Generate particles for background effect
        import random
        for _ in range(20):
            self._particles.append({
                'x': random.randint(0, 650),
                'y': random.randint(0, 500),
                'size': random.randint(2, 6),
                'speed': random.uniform(0.3, 1.2),
                'alpha': random.randint(30, 100)
            })
        
        # Loading states
        self.load_stages = [
            ("Initializing core systems...", 10, "🔐"),
            ("Loading configuration...", 25, "⚙️"),
            ("Applying visual theme...", 40, "🎨"),
            ("Initializing components...", 55, "🔧"),
            ("Starting battery monitor...", 70, "🔋"),
            ("Loading AI engine...", 85, "🤖"),
            ("Almost ready...", 95, "🚀"),
            ("Welcome!", 100, "✨"),
        ]
        self.current_stage = 0
        
        self.init_ui()
        self.start_animations()
    
    def init_ui(self):
        """Initialize splash UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setLayout(layout)
        
        self.status_label = QLabel("Initializing...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("color: white; font-size: 12px; background: transparent;")
    
    def start_animations(self):
        """Start all animations"""
        # Fade in
        self.fade_anim = QPropertyAnimation(self, b"opacity")
        self.fade_anim.setDuration(1000)
        self.fade_anim.setStartValue(0.0)
        self.fade_anim.setEndValue(1.0)
        self.fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade_anim.start()
        
        # Pulse animation
        self.pulse_timer = QTimer()
        self.pulse_timer.timeout.connect(self.update_pulse)
        self.pulse_timer.start(60)
        
        # Rotation animation
        self.rotate_timer = QTimer()
        self.rotate_timer.timeout.connect(self.update_rotate)
        self.rotate_timer.start(30)
        
        # Gradient animation
        self.gradient_timer = QTimer()
        self.gradient_timer.timeout.connect(self.update_gradient)
        self.gradient_timer.start(40)
        
        # Particle animation
        self.particle_timer = QTimer()
        self.particle_timer.timeout.connect(self.update_particles)
        self.particle_timer.start(50)
        
        # Auto-progress
        self.progress_timer = QTimer()
        self.progress_timer.timeout.connect(self.update_stage)
        self.progress_timer.start(200)
    
    def update_pulse(self):
        import math
        self._pulse = 1.0 + 0.06 * math.sin(self._gradient_offset / 8)
        self.update()
    
    def update_rotate(self):
        self._rotate = (self._rotate + 4) % 360
        self.update()
    
    def update_gradient(self):
        self._gradient_offset = (self._gradient_offset + 1) % 360
        self.update()
    
    def update_particles(self):
        for p in self._particles:
            p['y'] -= p['speed']
            if p['y'] < -10:
                import random
                p['y'] = 510
                p['x'] = random.randint(0, 650)
        self.update()
    
    def update_stage(self):
        if self.current_stage < len(self.load_stages):
            message, progress, icon = self.load_stages[self.current_stage]
            self.set_progress(progress, message, icon)
            self.current_stage += 1
    
    @pyqtProperty(float)
    def opacity(self):
        return self._opacity
    
    @opacity.setter
    def opacity(self, value):
        self._opacity = value
        self.setWindowOpacity(value)
    
    def set_progress(self, value, message="", icon=""):
        self._progress = value
        if message:
            self.status_label.setText(message)
        if icon:
            self._current_icon = icon
        self.update()
    
    def paintEvent(self, event):
        """Custom paint with premium design"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        
        width, height = self.width(), self.height()
        import math
        
        # Dark elegant gradient background
        gradient = QLinearGradient(0, 0, width, height)
        offset = math.sin(self._gradient_offset * 0.015) * 0.1
        gradient.setColorAt(0.0, QColor("#0f0c29"))  # Deep navy
        gradient.setColorAt(0.4 + offset, QColor("#302b63"))  # Purple
        gradient.setColorAt(0.7, QColor("#24243e"))  # Dark purple
        gradient.setColorAt(1.0, QColor("#0f0c29"))  # Deep navy
        
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, width, height, 24, 24)
        
        # Draw floating particles
        for p in self._particles:
            painter.setBrush(QColor(255, 255, 255, p['alpha']))
            painter.drawEllipse(int(p['x']), int(p['y']), p['size'], p['size'])
        
        # Glowing orbs in background
        for i, (ox, oy, osize, ocolor) in enumerate([
            (100, 120, 200, QColor(99, 102, 241, 40)),
            (width - 150, height - 180, 180, QColor(168, 85, 247, 35)),
            (width // 2, 80, 150, QColor(59, 130, 246, 30))
        ]):
            orb_gradient = QLinearGradient(ox - osize//2, oy - osize//2, ox + osize//2, oy + osize//2)
            orb_gradient.setColorAt(0, ocolor)
            orb_gradient.setColorAt(1, QColor(0, 0, 0, 0))
            painter.setBrush(QBrush(orb_gradient))
            painter.drawEllipse(ox - osize//2, oy - osize//2, osize, osize)
        
        # Main content card with glassmorphism
        card_x, card_y = 50, 70
        card_w, card_h = width - 100, 200
        painter.setBrush(QColor(255, 255, 255, 15))
        painter.setPen(QPen(QColor(255, 255, 255, 50), 1.5))
        painter.drawRoundedRect(card_x, card_y, card_w, card_h, 20, 20)
        
        # Battery icon with glow effect
        painter.save()
        painter.translate(width // 2, card_y + 75)
        scale = self._pulse
        painter.scale(scale, scale)
        
        # Glow behind icon
        glow_color = QColor(99, 102, 241, 80)
        for r in range(3):
            painter.setBrush(QColor(glow_color.red(), glow_color.green(), glow_color.blue(), 30 - r * 10))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(-35 - r*5, -35 - r*5, 70 + r*10, 70 + r*10)
        
        painter.setPen(QColor("white"))
        painter.setFont(QFont("Segoe UI Emoji", 48))
        painter.drawText(QRect(-35, -35, 70, 70), Qt.AlignmentFlag.AlignCenter, "⚡")
        painter.restore()
        
        # App title with gradient text effect
        painter.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        title_gradient = QLinearGradient(width//2 - 150, 0, width//2 + 150, 0)
        title_gradient.setColorAt(0, QColor("#60a5fa"))
        title_gradient.setColorAt(0.5, QColor("#a78bfa"))
        title_gradient.setColorAt(1, QColor("#f472b6"))
        painter.setPen(QPen(QBrush(title_gradient), 0))
        painter.drawText(QRect(0, card_y + 125, width, 40), Qt.AlignmentFlag.AlignCenter,
                        "Smart Battery Optimizer")
        
        # Subtitle
        painter.setFont(QFont("Segoe UI", 12))
        painter.setPen(QColor(255, 255, 255, 160))
        painter.drawText(QRect(0, card_y + 165, width, 25), Qt.AlignmentFlag.AlignCenter,
                        "Pro Edition  •  AI-Powered  •  v4.5")
        
        # Current stage icon (animated, top right)
        if hasattr(self, '_current_icon'):
            painter.save()
            painter.translate(width - 60, 50)
            icon_pulse = 1.0 + 0.1 * math.sin(self._gradient_offset / 5)
            painter.scale(icon_pulse, icon_pulse)
            painter.setFont(QFont("Segoe UI Emoji", 32))
            painter.setPen(QColor("white"))
            painter.drawText(QRect(-25, -25, 50, 50), Qt.AlignmentFlag.AlignCenter, self._current_icon)
            painter.restore()
        
        # Progress section with modern card
        progress_y = height - 160
        painter.setBrush(QColor(255, 255, 255, 12))
        painter.setPen(QPen(QColor(255, 255, 255, 35), 1))
        painter.drawRoundedRect(50, progress_y, width - 100, 120, 16, 16)
        
        # Progress bar background
        bar_y = progress_y + 35
        bar_margin = 70
        bar_width = width - 2 * bar_margin
        bar_height = 14
        
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 20))
        painter.drawRoundedRect(bar_margin, bar_y, bar_width, bar_height, 7, 7)
        
        # Progress bar fill with animated gradient
        if self._progress > 0:
            fill_width = int(bar_width * self._progress / 100)
            progress_grad = QLinearGradient(bar_margin, 0, bar_margin + bar_width, 0)
            progress_grad.setColorAt(0, QColor("#06b6d4"))  # Cyan
            progress_grad.setColorAt(0.5, QColor("#8b5cf6"))  # Purple
            progress_grad.setColorAt(1, QColor("#ec4899"))  # Pink
            painter.setBrush(QBrush(progress_grad))
            painter.drawRoundedRect(bar_margin, bar_y, fill_width, bar_height, 7, 7)
            
            # Glow on progress bar
            painter.setBrush(QColor(255, 255, 255, 40))
            painter.drawRoundedRect(bar_margin, bar_y, fill_width, bar_height // 2, 4, 4)
        
        # Percentage text
        painter.setPen(QColor("white"))
        painter.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        painter.drawText(QRect(0, bar_y + 22, width, 25), Qt.AlignmentFlag.AlignCenter,
                        f"{self._progress}%")
        
        # Status message
        painter.setFont(QFont("Segoe UI", 11))
        painter.setPen(QColor(255, 255, 255, 180))
        painter.drawText(QRect(0, bar_y + 48, width, 20), Qt.AlignmentFlag.AlignCenter,
                        self.status_label.text())
        
        # Footer
        painter.setFont(QFont("Segoe UI", 9))
        painter.setPen(QColor(255, 255, 255, 100))
        painter.drawText(QRect(0, height - 30, width, 20), Qt.AlignmentFlag.AlignCenter,
                        "© 2026 Battery Optimizer Pro • Powered by AI")
    
    def fade_out(self, callback):
        """Fade out with callback"""
        self.pulse_timer.stop()
        self.rotate_timer.stop()
        self.gradient_timer.stop()
        self.particle_timer.stop()
        self.progress_timer.stop()
        
        self.fade_out_anim = QPropertyAnimation(self, b"opacity")
        self.fade_out_anim.setDuration(800)
        self.fade_out_anim.setStartValue(1.0)
        self.fade_out_anim.setEndValue(0.0)
        self.fade_out_anim.setEasingCurve(QEasingCurve.Type.InCubic)
        self.fade_out_anim.finished.connect(callback)
        self.fade_out_anim.start()

class SplashScreen(QSplashScreen):
    """Fallback simple splash screen"""
    
    def __init__(self):
        pixmap = QPixmap(500, 300)
        pixmap.fill(QColor("#2196F3"))
        super().__init__(pixmap)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
    
    def show_message(self, message):
        self.showMessage(message, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom, QColor("white"))

def main():
    """Main application entry point - Optimized for low-spec machines"""
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("Smart Battery Optimizer Pro")
    app.setOrganizationName("BatteryOptimizer")
    app.setApplicationVersion("4.5")
    
    # Set application icon
    icon_path = resource_path("app_icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    
    # Start performance monitoring
    performance_monitor.start()
    logger.info("Performance monitoring started")
    
    # Show animated splash screen
    splash = AnimatedSplashScreen()
    splash.show()
    app.processEvents()
    
    # Progress tracking
    splash.set_progress(10, "Checking administrator privileges...")
    app.processEvents()
    
    if not is_admin():
        logger.warning("Application not running as administrator")
        splash.hide()
        
        if request_admin_with_dialog():
            run_as_admin()
            sys.exit(0)
        
        # User declined admin - just continue with limited functionality
        logger.info("Continuing without administrator privileges")
        splash.show()
    
    splash.set_progress(20, "Optimizing memory...")
    app.processEvents()
    
    # Optimize memory if needed
    if memory_manager.should_optimize():
        memory_manager.optimize_memory()
    
    splash.set_progress(30, "Loading configuration...")
    app.processEvents()
    
    try:
        # Apply theme
        splash.set_progress(50, "Applying theme...")
        app.processEvents()
        
        theme_manager = ThemeManager()
        # Always use intel_dark theme regardless of saved config
        theme = "intel_dark"
        # Update saved config to intel_dark so it stays consistent
        config.set("ui", "theme", value="intel_dark")
        theme_manager.apply_theme(app, theme)
        
        # Create main window
        splash.set_progress(70, "Initializing components...")
        app.processEvents()
        
        window = BatteryOptimizerMainWindow()
        
        # Force dark title bar on the main window
        theme_manager.force_dark_title_bar(window)
        
        splash.set_progress(75, "Initializing system tray...")
        app.processEvents()
        
        # Initialize system tray
        tray_manager = init_tray_manager(window)
        tray_manager.show_requested.connect(window.show)
        tray_manager.hide_requested.connect(window.hide)
        tray_manager.exit_requested.connect(app.quit)
        logger.info("System tray initialized")
        
        splash.set_progress(80, "Setting up keyboard shortcuts...")
        app.processEvents()
        
        # Initialize keyboard shortcuts
        shortcuts = KeyboardShortcutsManager(window)
        shortcuts.show_requested.connect(window.show)
        shortcuts.minimize_requested.connect(window.hide)
        logger.info("Keyboard shortcuts initialized (Alt+B=Show, Alt+M=Minimize, Alt+A=Analytics, Alt+S=Settings, Alt+O=Optimize)")
        
        splash.set_progress(85, "Starting auto-update checker...")
        app.processEvents()
        
        # Initialize auto-update system
        auto_updater = AutoUpdateManager(window)
        logger.info("Auto-update system initialized")
        
        splash.set_progress(90, "Starting application...")
        app.processEvents()
        
        # Finalize loading
        splash.set_progress(100, "Ready!")
        app.processEvents()
        
        # Smooth transition to main window
        def show_main_window():
            splash.hide()
            if config.get("ui", "start_minimized", default=False):
                window.hide()
            else:
                window.show()
        
        def fade_and_show():
            splash.fade_out(show_main_window)
        
        # Show window after brief delay
        QTimer.singleShot(600, fade_and_show)
        
        logger.info("Application started successfully - v4.0 (Optimized + Improvements)")
        logger.info(f"Memory Manager: {memory_manager.get_memory_stats()}")
        logger.info(f"Adaptive Interval: {adaptive_interval.get_optimal_interval()}s")
        logger.info("New Features: System Tray, Auto-Update, Keyboard Shortcuts, ML Analytics")
        
        # Run application
        sys.exit(app.exec())
        
    except Exception as e:
        logger.critical(f"Fatal error: {e}", exc_info=True)
        splash.hide()
        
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
        tray_manager.cleanup()
        auto_updater.cleanup()
        logger.info("Application shutdown complete")

if __name__ == "__main__":
    main()