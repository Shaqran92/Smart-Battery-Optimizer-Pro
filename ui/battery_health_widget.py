import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor

from ui.custom_widgets import ModernCard, StatCard, CircularProgress, AnimatedButton
from charts.battery_charts import BatteryHealthChart, BatteryHistoryChart

logger = logging.getLogger(__name__)

class BatteryHealthWidget(QWidget):
    """Battery health monitoring widget"""
    
    def __init__(self, battery_health_manager, parent=None):
        super().__init__(parent)
        self.battery_health_manager = battery_health_manager
        self.init_ui()
        self.update_health_data()
    
    def init_ui(self):
        """Initialize UI"""
        from PyQt6.QtWidgets import QScrollArea
        
        # Create scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background-color: transparent; }
            QScrollBar:vertical {
                border: none;
                background-color: #0b1120;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background-color: #1e293b;
                min-height: 20px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #00b4d8;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                background: none;
                border: none;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
        """)
        
        # Content widget
        content_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # Header
        header = self.create_header()
        main_layout.addWidget(header)
        
        # Health metrics
        metrics = self.create_metrics_section()
        main_layout.addLayout(metrics)
        
        # Charts
        charts = self.create_charts_section()
        main_layout.addWidget(charts)
        
        # Actions
        actions = self.create_actions_section()
        main_layout.addWidget(actions)
        
        main_layout.addStretch()
        content_widget.setLayout(main_layout)
        scroll.setWidget(content_widget)
        
        # Main layout with scroll
        outer_layout = QVBoxLayout()
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll)
        self.setLayout(outer_layout)
    
    def create_header(self):
        """Create header"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(6)
        
        title = QLabel("Battery Health Monitor")
        title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        desc = QLabel("Monitor your battery's health, capacity, and usage history")
        desc.setFont(QFont("Segoe UI", 10))
        desc.setStyleSheet("color: #94a3b8; background: transparent;")
        layout.addWidget(desc)
        
        card.setLayout(layout)
        return card
    
    def create_metrics_section(self):
        """Create health metrics section with consistent card sizing"""
        grid = QGridLayout()
        grid.setSpacing(12)
        
        # Set column stretch for equal width
        for col in range(4):
            grid.setColumnStretch(col, 1)
        
        # Health percentage
        self.health_card = StatCard("❤️", "Battery Health", "100", "%")
        self.health_card.setMinimumHeight(85)
        grid.addWidget(self.health_card, 0, 0)
        
        # Design capacity
        self.design_capacity_card = StatCard("⚡", "Design Capacity", "0", "mWh")
        self.design_capacity_card.setMinimumHeight(85)
        grid.addWidget(self.design_capacity_card, 0, 1)
        
        # Full charge capacity
        self.full_capacity_card = StatCard("🔋", "Full Charge", "0", "mWh")
        self.full_capacity_card.setMinimumHeight(85)
        grid.addWidget(self.full_capacity_card, 0, 2)
        
        # Cycle count
        self.cycle_card = StatCard("🔄", "Firmware cycles", "0", "cycles")
        self.cycle_card.setMinimumHeight(85)
        grid.addWidget(self.cycle_card, 0, 3)
        
        # Wear level
        self.wear_card = StatCard("📉", "Wear Level", "0", "%")
        self.wear_card.setMinimumHeight(85)
        grid.addWidget(self.wear_card, 1, 0)
        
        # Charge rate
        self.charge_rate_card = StatCard("🔌", "Charge Rate", "0", "W")
        self.charge_rate_card.setMinimumHeight(85)
        grid.addWidget(self.charge_rate_card, 1, 1)
        
        # Discharge rate
        self.discharge_rate_card = StatCard("📊", "Estimated discharge", "0", "W")
        self.discharge_rate_card.setMinimumHeight(85)
        grid.addWidget(self.discharge_rate_card, 1, 2)
        
        # Temperature
        self.temp_card = StatCard("🌡️", "Temperature", "N/A", "°C")
        self.temp_card.setMinimumHeight(85)
        grid.addWidget(self.temp_card, 1, 3)
        
        return grid
    
    def create_charts_section(self):
        """Create charts section"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(16)
        
        # Title
        title = QLabel("Battery Analytics")
        title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        # Health chart (pie/donut)
        from charts.battery_charts import BatteryHealthChart
        self.health_chart = BatteryHealthChart()
        self.health_chart.hide()
        layout.addWidget(self.health_chart)
        
        # History chart
        self.history_chart = BatteryHistoryChart()
        layout.addWidget(self.history_chart)
        
        card.setLayout(layout)
        return card
    
    def create_actions_section(self):
        """Create actions section"""
        card = ModernCard()
        layout = QHBoxLayout()
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(12)
        
        # Refresh button
        refresh_btn = AnimatedButton("Refresh Data")
        refresh_btn.clicked.connect(self.refresh_health_data)
        layout.addWidget(refresh_btn)
        
        # Export button
        export_btn = AnimatedButton("Export Report")
        export_btn._color = QColor("#FF9800")
        export_btn._hover_color = QColor("#F57C00")
        export_btn.clicked.connect(self.export_battery_report)
        layout.addWidget(export_btn)
        
        # Calibrate button
        calibrate_btn = AnimatedButton("Calibrate Battery")
        calibrate_btn._color = QColor("#9C27B0")
        calibrate_btn._hover_color = QColor("#7B1FA2")
        calibrate_btn.clicked.connect(self.calibrate_battery)
        layout.addWidget(calibrate_btn)
        
        card.setLayout(layout)
        return card
    
    def update_health_data(self, metrics=None):
        metrics = metrics or {}
        for card, key, unit in (
            (self.health_card, "health_percent", "%"), (self.design_capacity_card, "design_capacity", "mWh"),
            (self.full_capacity_card, "full_charge_capacity", "mWh"), (self.cycle_card, "cycle_count", "cycles"),
            (self.wear_card, "wear_level", "%"), (self.charge_rate_card, "charge_rate", "W"),
            (self.discharge_rate_card, "discharge_rate", "W est."), (self.temp_card, "temperature", "°C")
        ):
            value = metrics.get(key)
            card.setValue(f"{value:g}" if value is not None else "N/A", unit if value is not None else "")
        available = metrics.get("health_percent") is not None
        self.health_chart.setVisible(available)
        if available:
            self.health_chart.update_health(metrics["health_percent"], metrics["design_capacity"], metrics["full_charge_capacity"])
        self.discharge_rate_card.setToolTip("Estimate in watts = full capacity (Wh) × remaining fraction / Windows runtime (hours). Unavailable on AC.")
        if metrics.get("power_plugged"):
            self.discharge_rate_card.setValue("On AC", "")
        self.history_chart.update_chart(self.battery_health_manager.history["records"][-100:])

    def refresh_health_data(self):
        self.window().monitor_battery()

    def export_battery_report(self):
        """Export battery report"""
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        import subprocess
        
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export Battery Report", "battery_report.html", "HTML Files (*.html)"
        )
        
        if filepath:
            from utils.thread_pool import thread_pool
            thread_pool.run_async(subprocess.run, ["powercfg", "/batteryreport", "/output", filepath],
                capture_output=True, text=True, timeout=30, check=True, creationflags=0x08000000,
                on_result=lambda result: QMessageBox.information(self, "Exported", filepath),
                on_error=lambda error: QMessageBox.warning(self, "Export failed", error))

    def calibrate_battery(self):
        """Show battery calibration instructions"""
        from PyQt6.QtWidgets import QMessageBox
        
        msg = QMessageBox(self)
        msg.setWindowTitle("Battery Calibration")
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setText("Battery Calibration Instructions")
        msg.setInformativeText(
            "1. Charge battery to 100%\n"
            "2. Unplug and use until 5%\n"
            "3. Charge back to 100% without interruption\n"
            "4. Repeat every 2-3 months\n\n"
            "This helps recalibrate the battery gauge."
        )
        msg.exec()