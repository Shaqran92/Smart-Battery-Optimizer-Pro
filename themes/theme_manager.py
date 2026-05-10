import logging
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

class ThemeManager:
    """Manage application themes for PyQt6"""
    
    def __init__(self):
        self.current_theme = "intel_dark"
        if getattr(sys, 'frozen', False):
            self.themes_dir = Path(sys._MEIPASS) / "themes"
        else:
            self.themes_dir = Path(__file__).parent
    
    def get_theme_stylesheet(self, theme_name):
        """Get theme stylesheet"""
        theme_file = self.themes_dir / f"modern_{theme_name}.qss"
        
        if theme_file.exists():
            try:
                with open(theme_file, 'r', encoding='utf-8') as f:
                    return f.read()
            except Exception as e:
                logger.error(f"Failed to load theme {theme_name}: {e}")
        
        # Built-in themes
        if theme_name == "dark":
            return self.get_dark_theme()
        elif theme_name == "intel_dark":
            return self.get_intel_dark_theme()
        else:
            return self.get_light_theme()
    
    def set_dark_palette(self, app):
        """Force a dark QPalette so the OS light theme never leaks through unstyled widgets"""
        from PyQt6.QtGui import QPalette, QColor
        from PyQt6.QtCore import Qt
        
        palette = QPalette()
        
        # Window / general backgrounds
        palette.setColor(QPalette.ColorRole.Window, QColor("#0b1120"))
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#e2e8f0"))
        palette.setColor(QPalette.ColorRole.Base, QColor("#111827"))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#151e2d"))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#1c2539"))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#e2e8f0"))
        
        # Text
        palette.setColor(QPalette.ColorRole.Text, QColor("#e2e8f0"))
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#64748b"))
        palette.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
        
        # Buttons
        palette.setColor(QPalette.ColorRole.Button, QColor("#151e2d"))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e2e8f0"))
        
        # Highlights
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#00b4d8"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#000000"))
        
        # Links
        palette.setColor(QPalette.ColorRole.Link, QColor("#00b4d8"))
        palette.setColor(QPalette.ColorRole.LinkVisited, QColor("#48cae4"))
        
        # Disabled state
        palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor("#64748b"))
        palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor("#64748b"))
        palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#64748b"))
        
        app.setPalette(palette)
    
    @staticmethod
    def force_dark_title_bar(window):
        """Force dark title bar on Windows 10/11 using DWM API"""
        try:
            import ctypes
            import sys
            if sys.platform != 'win32':
                return
            
            hwnd = int(window.winId())
            DWMWA_USE_IMMERSIVE_DARK_MODE = 20
            value = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd,
                DWMWA_USE_IMMERSIVE_DARK_MODE,
                ctypes.byref(value),
                ctypes.sizeof(value)
            )
        except Exception as e:
            logger.debug(f"Could not set dark title bar: {e}")
    
    def apply_theme(self, app, theme_name):
        """Apply theme to application"""
        try:
            # Force Fusion style so our palette/QSS is fully respected
            # (native Windows style can override our dark colors)
            app.setStyle("Fusion")
            
            # For dark themes, set a dark palette to prevent OS light colors leaking
            if theme_name in ("dark", "intel_dark"):
                self.set_dark_palette(app)
            
            stylesheet = self.get_theme_stylesheet(theme_name)
            app.setStyleSheet(stylesheet)
            self.current_theme = theme_name
            
            # Force dark title bar on all existing top-level windows
            if theme_name in ("dark", "intel_dark"):
                for widget in app.topLevelWidgets():
                    if widget.isWindow():
                        self.force_dark_title_bar(widget)
            
            logger.info(f"Applied {theme_name} theme")
            return True
        except Exception as e:
            logger.error(f"Failed to apply theme: {e}")
            return False
    
    def get_light_theme(self):
        """Get light theme stylesheet with modern glassmorphism design"""
        return """
        QMainWindow, QDialog {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, 
                       stop:0 #f8fbff, stop:1 #f0f4f8);
        }
        
        QWidget {
            font-family: "Segoe UI", Arial, sans-serif;
            font-size: 10pt;
        }
        
        ModernCard, QFrame#ModernCard {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                       stop:0 rgba(255,255,255,0.98), stop:1 rgba(255,255,255,0.92));
            border-radius: 14px;
            border: 1px solid rgba(25, 118, 210, 0.08);
        }
        
        ModernCard:hover {
            border: 1px solid rgba(25, 118, 210, 0.15);
        }
        
        QLabel {
            color: #333333;
            background-color: transparent;
        }
        
        QTabWidget::pane {
            border: none;
            background-color: transparent;
        }
        
        QTabBar::tab {
            background-color: rgba(0, 0, 0, 0.04);
            color: #666666;
            padding: 12px 24px;
            margin-right: 4px;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
            font-weight: 600;
            border: 1px solid rgba(0, 0, 0, 0.08);
        }
        
        QTabBar::tab:selected {
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                       stop:0 rgba(25, 118, 210, 0.1), stop:1 rgba(255,255,255,1));
            color: #1565C0;
            border-bottom: 2px solid #1565C0;
        }
        
        QTabBar::tab:hover {
            background-color: rgba(25, 118, 210, 0.06);
        }
        
        QLineEdit, QSpinBox, QComboBox {
            padding: 8px 12px;
            border: 2px solid rgba(0, 0, 0, 0.08);
            border-radius: 8px;
            background-color: rgba(255, 255, 255, 0.9);
            color: #333333;
        }
        
        QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
            border-color: #1976D2;
            background-color: white;
        }
        
        QListWidget {
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            background-color: white;
            padding: 5px;
        }
        
        QListWidget::item {
            padding: 8px;
            border-radius: 4px;
        }
        
        QListWidget::item:selected {
            background-color: #E3F2FD;
            color: #1976D2;
        }
        
        QScrollBar:vertical {
            background-color: #f5f5f5;
            width: 12px;
            border-radius: 6px;
        }
        
        QScrollBar::handle:vertical {
            background-color: #bdbdbd;
            border-radius: 6px;
            min-height: 20px;
        }
        
        QScrollBar::handle:vertical:hover {
            background-color: #9e9e9e;
        }
        """
    
    def get_dark_theme(self):
        """Get dark theme stylesheet"""
        return """
        QMainWindow, QDialog {
            background-color: #1e1e1e;
        }
        
        QWidget {
            font-family: "Segoe UI", Arial, sans-serif;
            font-size: 10pt;
            color: #e0e0e0;
        }
        
        ModernCard, QFrame#ModernCard {
            background-color: #2d2d2d;
            border-radius: 12px;
            border: 1px solid #3d3d3d;
        }
        
        QLabel {
            color: #e0e0e0;
            background-color: transparent;
        }
        
        QTabWidget::pane {
            border: none;
            background-color: transparent;
        }
        
        QTabBar::tab {
            background-color: #2d2d2d;
            color: #999999;
            padding: 12px 24px;
            margin-right: 4px;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
            font-weight: bold;
        }
        
        QTabBar::tab:selected {
            background-color: #3d3d3d;
            color: #14ffec;
        }
        
        QTabBar::tab:hover {
            background-color: #353535;
        }
        
        QLineEdit, QSpinBox, QComboBox {
            padding: 8px 12px;
            border: 2px solid #3d3d3d;
            border-radius: 6px;
            background-color: #1e1e1e;
            color: #e0e0e0;
        }
        
        QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
            border-color: #0d7377;
        }
        
        QListWidget {
            border: 2px solid #3d3d3d;
            border-radius: 8px;
            background-color: #2d2d2d;
            padding: 5px;
        }
        
        QListWidget::item {
            padding: 8px;
            border-radius: 4px;
            color: #e0e0e0;
        }
        
        QListWidget::item:selected {
            background-color: #0d7377;
            color: white;
        }
        
        QScrollBar:vertical {
            background-color: #1e1e1e;
            width: 12px;
            border-radius: 6px;
        }
        
        QScrollBar::handle:vertical {
            background-color: #3d3d3d;
            border-radius: 6px;
            min-height: 20px;
        }
        
        QScrollBar::handle:vertical:hover {
            background-color: #0d7377;
        }
        
        QStatusBar {
            background-color: #1e1e1e;
            color: #14ffec;
        }
        """
    
    def get_intel_dark_theme(self):
        """Intel Graphics Software-inspired dark theme with cyan accents"""
        return """
        /* Main Window Background */
        QMainWindow, QDialog {
            background-color: #0f1724;
        }
        
        /* Global Widget Styling */
        QWidget {
            font-family: "Segoe UI", Arial, sans-serif;
            font-size: 10pt;
            color: #ffffff;
            background-color: transparent;
        }
        
        /* Cards with subtle borders */
        ModernCard, QFrame#ModernCard, GlassCard {
            background-color: #151c28;
            border-radius: 12px;
            border: 1px solid #1e2a3a;
        }
        
        ModernCard:hover, QFrame#ModernCard:hover {
            border: 1px solid #00c8ff;
        }
        
        /* Labels */
        QLabel {
            color: #ffffff;
            background-color: transparent;
        }
        
        /* Tab Widget */
        QTabWidget::pane {
            border: none;
            background-color: transparent;
        }
        
        QTabBar::tab {
            background-color: #151c28;
            color: #8899a6;
            padding: 12px 24px;
            margin-right: 4px;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
            font-weight: 500;
            border: 1px solid #1e2a3a;
            border-bottom: none;
        }
        
        QTabBar::tab:selected {
            background-color: #1a2332;
            color: #00c8ff;
            border-bottom: 2px solid #00c8ff;
        }
        
        QTabBar::tab:hover:!selected {
            background-color: #1a2332;
            color: #ffffff;
        }
        
        /* Input Fields */
        QLineEdit, QSpinBox, QDoubleSpinBox {
            padding: 10px 14px;
            border: 1px solid #1e2a3a;
            border-radius: 8px;
            background-color: #0f1724;
            color: #ffffff;
            selection-background-color: #00c8ff;
            selection-color: #000000;
        }
        
        QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
            border: 1px solid #00c8ff;
        }
        
        /* Combo Box */
        QComboBox {
            padding: 10px 14px;
            border: 1px solid #1e2a3a;
            border-radius: 8px;
            background-color: #151c28;
            color: #ffffff;
            min-width: 120px;
        }
        
        QComboBox:hover, QComboBox:focus {
            border: 1px solid #00c8ff;
        }
        
        QComboBox::drop-down {
            border: none;
            width: 30px;
        }
        
        QComboBox::down-arrow {
            image: none;
            border-left: 5px solid transparent;
            border-right: 5px solid transparent;
            border-top: 6px solid #00c8ff;
            margin-right: 10px;
        }
        
        QComboBox QAbstractItemView {
            background-color: #151c28;
            border: 1px solid #1e2a3a;
            border-radius: 8px;
            padding: 4px;
            selection-background-color: #00c8ff;
            selection-color: #000000;
        }
        
        /* List Widget */
        QListWidget {
            border: 1px solid #1e2a3a;
            border-radius: 8px;
            background-color: #151c28;
            padding: 5px;
            outline: none;
        }
        
        QListWidget::item {
            padding: 10px 12px;
            border-radius: 6px;
            color: #ffffff;
            margin: 2px 0;
        }
        
        QListWidget::item:selected {
            background-color: rgba(0, 200, 255, 0.2);
            color: #00c8ff;
            border-left: 3px solid #00c8ff;
        }
        
        QListWidget::item:hover:!selected {
            background-color: rgba(255, 255, 255, 0.05);
        }
        
        /* Push Button */
        QPushButton {
            padding: 10px 20px;
            border: 1px solid #00c8ff;
            border-radius: 8px;
            background-color: transparent;
            color: #00c8ff;
            font-weight: 600;
        }
        
        QPushButton:hover {
            background-color: rgba(0, 200, 255, 0.15);
        }
        
        QPushButton:pressed {
            background-color: rgba(0, 200, 255, 0.25);
        }
        
        QPushButton:disabled {
            border-color: #3a4a5a;
            color: #3a4a5a;
        }
        
        /* Primary Button Style */
        QPushButton#primaryButton, AnimatedButton {
            background-color: #00c8ff;
            color: #000000;
            border: none;
        }
        
        QPushButton#primaryButton:hover {
            background-color: #33d4ff;
        }
        
        /* Check Box */
        QCheckBox {
            spacing: 10px;
            color: #ffffff;
        }
        
        QCheckBox::indicator {
            width: 20px;
            height: 20px;
            border-radius: 4px;
            border: 2px solid #3a4a5a;
            background-color: #0f1724;
        }
        
        QCheckBox::indicator:checked {
            background-color: #00c8ff;
            border-color: #00c8ff;
        }
        
        QCheckBox::indicator:hover {
            border-color: #00c8ff;
        }
        
        /* Radio Button */
        QRadioButton {
            spacing: 10px;
            color: #ffffff;
        }
        
        QRadioButton::indicator {
            width: 20px;
            height: 20px;
            border-radius: 10px;
            border: 2px solid #3a4a5a;
            background-color: #0f1724;
        }
        
        QRadioButton::indicator:checked {
            background-color: #00c8ff;
            border-color: #00c8ff;
        }
        
        /* Slider */
        QSlider::groove:horizontal {
            height: 6px;
            background-color: #1e2a3a;
            border-radius: 3px;
        }
        
        QSlider::handle:horizontal {
            width: 18px;
            height: 18px;
            margin: -6px 0;
            background-color: #00c8ff;
            border-radius: 9px;
        }
        
        QSlider::handle:horizontal:hover {
            background-color: #33d4ff;
        }
        
        QSlider::sub-page:horizontal {
            background-color: #00c8ff;
            border-radius: 3px;
        }
        
        /* Progress Bar */
        QProgressBar {
            border: none;
            border-radius: 4px;
            background-color: #1e2a3a;
            height: 8px;
            text-align: center;
        }
        
        QProgressBar::chunk {
            background-color: #00c8ff;
            border-radius: 4px;
        }
        
        /* Scroll Bars */
        QScrollBar:vertical {
            background-color: #0f1724;
            width: 10px;
            border-radius: 5px;
            margin: 0;
        }
        
        QScrollBar::handle:vertical {
            background-color: #2a3a4a;
            border-radius: 5px;
            min-height: 30px;
        }
        
        QScrollBar::handle:vertical:hover {
            background-color: #00c8ff;
        }
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            height: 0;
        }
        
        QScrollBar:horizontal {
            background-color: #0f1724;
            height: 10px;
            border-radius: 5px;
        }
        
        QScrollBar::handle:horizontal {
            background-color: #2a3a4a;
            border-radius: 5px;
            min-width: 30px;
        }
        
        QScrollBar::handle:horizontal:hover {
            background-color: #00c8ff;
        }
        
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
            width: 0;
        }
        
        /* Menu Bar */
        QMenuBar {
            background-color: #0f1724;
            border-bottom: 1px solid #1e2a3a;
            padding: 4px 8px;
            color: #ffffff;
        }
        
        QMenuBar::item {
            background: transparent;
            padding: 8px 14px;
            border-radius: 6px;
            color: #8899a6;
        }
        
        QMenuBar::item:selected, QMenuBar::item:pressed {
            background-color: #1a2332;
            color: #00c8ff;
        }
        
        /* Menus */
        QMenu {
            background-color: #151c28;
            border: 1px solid #1e2a3a;
            border-radius: 8px;
            padding: 6px;
        }
        
        QMenu::item {
            padding: 10px 30px 10px 20px;
            border-radius: 6px;
            color: #ffffff;
        }
        
        QMenu::item:selected {
            background-color: rgba(0, 200, 255, 0.15);
            color: #00c8ff;
        }
        
        QMenu::separator {
            height: 1px;
            background-color: #1e2a3a;
            margin: 6px 10px;
        }
        
        /* Status Bar */
        QStatusBar {
            background-color: #0f1724;
            border-top: 1px solid #1e2a3a;
            color: #8899a6;
            padding: 6px 12px;
        }
        
        QStatusBar::item {
            border: none;
        }
        
        /* Tool Tips */
        QToolTip {
            background-color: #151c28;
            color: #ffffff;
            border: 1px solid #00c8ff;
            border-radius: 6px;
            padding: 8px 12px;
        }
        
        /* Group Box */
        QGroupBox {
            font-weight: 600;
            border: 1px solid #1e2a3a;
            border-radius: 8px;
            margin-top: 12px;
            padding-top: 12px;
            color: #00c8ff;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 12px;
            padding: 0 8px;
            color: #00c8ff;
        }
        
        /* Spin Box Buttons */
        QSpinBox::up-button, QDoubleSpinBox::up-button,
        QSpinBox::down-button, QDoubleSpinBox::down-button {
            background-color: #1e2a3a;
            border: none;
            width: 20px;
        }
        
        QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
        QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {
            background-color: #00c8ff;
        }
        
        /* Text Edit / Plain Text Edit */
        QTextEdit, QPlainTextEdit {
            background-color: #0f1724;
            border: 1px solid #1e2a3a;
            border-radius: 8px;
            color: #ffffff;
            padding: 8px;
        }
        
        QTextEdit:focus, QPlainTextEdit:focus {
            border-color: #00c8ff;
        }
        
        /* Header View (Table Headers) */
        QHeaderView::section {
            background-color: #1a2332;
            color: #8899a6;
            padding: 10px;
            border: none;
            border-bottom: 1px solid #1e2a3a;
            font-weight: 600;
        }
        
        /* Table Widget */
        QTableWidget, QTableView {
            background-color: #151c28;
            border: 1px solid #1e2a3a;
            border-radius: 8px;
            gridline-color: #1e2a3a;
        }
        
        QTableWidget::item, QTableView::item {
            padding: 8px;
            color: #ffffff;
        }
        
        QTableWidget::item:selected, QTableView::item:selected {
            background-color: rgba(0, 200, 255, 0.2);
            color: #00c8ff;
        }
        
        /* Message Box / Dialogs */
        QMessageBox {
            background-color: #0f1724;
        }
        
        QMessageBox QLabel {
            color: #ffffff;
            font-size: 11pt;
            min-width: 300px;
        }
        
        QMessageBox QPushButton {
            min-width: 90px;
            min-height: 32px;
            padding: 8px 20px;
            border: 1px solid #00c8ff;
            border-radius: 6px;
            background-color: transparent;
            color: #00c8ff;
            font-weight: 600;
        }
        
        QMessageBox QPushButton:hover {
            background-color: rgba(0, 200, 255, 0.15);
        }
        
        QMessageBox QPushButton:default {
            background-color: #00c8ff;
            color: #0f1724;
            border: none;
        }
        
        QMessageBox QPushButton:default:hover {
            background-color: #33d4ff;
        }
        
        /* Dialog Button Box */
        QDialogButtonBox QPushButton {
            min-width: 90px;
            min-height: 32px;
            padding: 8px 20px;
            border: 1px solid #00c8ff;
            border-radius: 6px;
            background-color: transparent;
            color: #00c8ff;
            font-weight: 600;
        }
        
        QDialogButtonBox QPushButton:hover {
            background-color: rgba(0, 200, 255, 0.15);
        }
        
        /* Time Edit */
        QTimeEdit, QDateEdit, QDateTimeEdit {
            padding: 10px 14px;
            border: 1px solid #1e2a3a;
            border-radius: 8px;
            background-color: #0f1724;
            color: #ffffff;
        }
        
        QTimeEdit:focus, QDateEdit:focus, QDateTimeEdit:focus {
            border: 1px solid #00c8ff;
        }
        
        QTimeEdit::up-button, QDateEdit::up-button, QDateTimeEdit::up-button,
        QTimeEdit::down-button, QDateEdit::down-button, QDateTimeEdit::down-button {
            background-color: #1e2a3a;
            border: none;
            width: 20px;
        }
        
        QTimeEdit::up-button:hover, QDateEdit::up-button:hover,
        QTimeEdit::down-button:hover, QDateEdit::down-button:hover {
            background-color: #00c8ff;
        }
        
        /* File Dialog */
        QFileDialog {
            background-color: #0f1724;
        }
        
        QFileDialog QLabel {
            color: #ffffff;
        }
        
        QFileDialog QTreeView, QFileDialog QListView {
            background-color: #151c28;
            border: 1px solid #1e2a3a;
            color: #ffffff;
            selection-background-color: rgba(0, 200, 255, 0.2);
            selection-color: #00c8ff;
        }
        
        /* Splitter */
        QSplitter::handle {
            background-color: #1e2a3a;
        }
        
        QSplitter::handle:hover {
            background-color: #00c8ff;
        }
        
        /* Frame */
        QFrame[frameShape="4"], QFrame[frameShape="5"] {
            color: #1e2a3a;
        }
        
        /* Form Layout Labels */
        QFormLayout QLabel {
            color: #8899a6;
        }
        """