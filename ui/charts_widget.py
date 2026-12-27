"""
Charts Widget - Comprehensive analytics visualization
Battery health history, CPU/RAM trends, and discharge rate charts
"""
import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, 
    QScrollArea, QSizePolicy, QComboBox
)
from PyQt6.QtCore import Qt, QTimer, QDateTime
from PyQt6.QtGui import QFont, QPainter, QColor, QPen, QLinearGradient
from PyQt6.QtCharts import (
    QChart, QChartView, QLineSeries, QAreaSeries, QBarSeries, QBarSet,
    QValueAxis, QDateTimeAxis, QBarCategoryAxis, QPieSeries
)
from datetime import datetime, timedelta
import psutil
from collections import deque

from ui.custom_widgets import ModernCard
from battery_health import BatteryHealth

logger = logging.getLogger(__name__)


class ChartsWidget(QWidget):
    """Analytics charts widget with multiple visualizations"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.battery_health = BatteryHealth()
        
        # Data buffers for real-time charts
        self.cpu_history = deque(maxlen=60)  # 60 data points
        self.ram_history = deque(maxlen=60)
        self.battery_history = deque(maxlen=60)
        self.timestamps = deque(maxlen=60)
        
        self.init_ui()
        self.start_updates()
        
    def init_ui(self):
        """Initialize the charts UI"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical { width: 10px; background: #0b1120; }
            QScrollBar::handle:vertical { background: #1e293b; border-radius: 5px; min-height: 30px; }
            QScrollBar::handle:vertical:hover { background: #00b4d8; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
        """)
        
        content = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(20)
        
        # Header
        header = self.create_header()
        layout.addWidget(header)
        
        # Battery Health Over Time Chart
        battery_chart = self.create_battery_chart()
        layout.addWidget(battery_chart)
        
        # System Usage Charts (CPU & RAM side by side)
        usage_row = QHBoxLayout()
        usage_row.setSpacing(16)
        
        cpu_chart = self.create_cpu_chart()
        usage_row.addWidget(cpu_chart)
        
        ram_chart = self.create_ram_chart()
        usage_row.addWidget(ram_chart)
        
        layout.addLayout(usage_row)
        
        # Discharge Rate Chart
        discharge_chart = self.create_discharge_chart()
        layout.addWidget(discharge_chart)
        
        # Daily Usage Pattern
        pattern_chart = self.create_usage_pattern_chart()
        layout.addWidget(pattern_chart)
        
        layout.addStretch()
        content.setLayout(layout)
        scroll.setWidget(content)
        
        outer_layout = QVBoxLayout()
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll)
        self.setLayout(outer_layout)
        
    def create_header(self):
        """Create header section"""
        header = QFrame()
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        title = QLabel("Analytics & Charts")
        title.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        layout.addStretch()
        
        # Time range selector
        self.time_range = QComboBox()
        self.time_range.addItems(["Last Hour", "Last 24 Hours", "Last Week", "Last Month"])
        self.time_range.setStyleSheet("""
            QComboBox {
                background: #151e2d;
                color: #ffffff;
                border: 1px solid #1e293b;
                border-radius: 8px;
                padding: 8px 16px;
                min-width: 120px;
            }
            QComboBox:hover { border-color: #00b4d8; }
            QComboBox::drop-down { border: none; }
            QComboBox QAbstractItemView {
                background: #151e2d;
                color: #ffffff;
                selection-background-color: #00b4d8;
            }
        """)
        layout.addWidget(self.time_range)
        
        header.setLayout(layout)
        return header
        
    def create_battery_chart(self):
        """Create battery level history chart"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("Battery Level History")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        # Create chart
        self.battery_chart = QChart()
        self.battery_chart.setTheme(QChart.ChartTheme.ChartThemeDark)
        self.battery_chart.setBackgroundBrush(QColor("#151e2d"))
        self.battery_chart.setMargins(Qt.Orientations())
        self.battery_chart.legend().hide()
        self.battery_chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        
        # Create series
        self.battery_series = QLineSeries()
        pen = QPen(QColor("#00b4d8"))
        pen.setWidth(3)
        self.battery_series.setPen(pen)
        
        # Create area series for fill effect
        self.battery_area = QAreaSeries(self.battery_series)
        gradient = QLinearGradient(0, 0, 0, 1)
        gradient.setCoordinateMode(QLinearGradient.CoordinateMode.ObjectBoundingMode)
        gradient.setColorAt(0.0, QColor(0, 200, 255, 100))
        gradient.setColorAt(1.0, QColor(0, 200, 255, 20))
        self.battery_area.setBrush(gradient)
        self.battery_area.setPen(QPen(Qt.PenStyle.NoPen))
        
        self.battery_chart.addSeries(self.battery_area)
        self.battery_chart.addSeries(self.battery_series)
        
        # Axes
        axis_x = QDateTimeAxis()
        axis_x.setFormat("hh:mm")
        axis_x.setLabelsColor(QColor("#94a3b8"))
        axis_x.setGridLineColor(QColor("#1e293b"))
        self.battery_chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        self.battery_series.attachAxis(axis_x)
        self.battery_area.attachAxis(axis_x)
        
        axis_y = QValueAxis()
        axis_y.setRange(0, 100)
        axis_y.setLabelFormat("%d%%")
        axis_y.setLabelsColor(QColor("#94a3b8"))
        axis_y.setGridLineColor(QColor("#1e293b"))
        self.battery_chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        self.battery_series.attachAxis(axis_y)
        self.battery_area.attachAxis(axis_y)
        
        chart_view = QChartView(self.battery_chart)
        chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        chart_view.setMinimumHeight(200)
        chart_view.setStyleSheet("background: transparent;")
        layout.addWidget(chart_view)
        
        card.setLayout(layout)
        return card
        
    def create_cpu_chart(self):
        """Create CPU usage chart"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("CPU Usage")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        self.cpu_chart = QChart()
        self.cpu_chart.setTheme(QChart.ChartTheme.ChartThemeDark)
        self.cpu_chart.setBackgroundBrush(QColor("#151e2d"))
        self.cpu_chart.legend().hide()
        self.cpu_chart.setAnimationOptions(QChart.AnimationOption.NoAnimation)
        
        self.cpu_series = QLineSeries()
        pen = QPen(QColor("#4CAF50"))
        pen.setWidth(2)
        self.cpu_series.setPen(pen)
        self.cpu_chart.addSeries(self.cpu_series)
        
        axis_x = QValueAxis()
        axis_x.setRange(0, 60)
        axis_x.setLabelsVisible(False)
        axis_x.setGridLineColor(QColor("#1e293b"))
        self.cpu_chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        self.cpu_series.attachAxis(axis_x)
        
        axis_y = QValueAxis()
        axis_y.setRange(0, 100)
        axis_y.setLabelFormat("%d%%")
        axis_y.setLabelsColor(QColor("#94a3b8"))
        axis_y.setGridLineColor(QColor("#1e293b"))
        self.cpu_chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        self.cpu_series.attachAxis(axis_y)
        
        chart_view = QChartView(self.cpu_chart)
        chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        chart_view.setMinimumHeight(150)
        chart_view.setStyleSheet("background: transparent;")
        layout.addWidget(chart_view)
        
        # Current value label
        self.cpu_label = QLabel("0%")
        self.cpu_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        self.cpu_label.setStyleSheet("color: #4CAF50; background: transparent;")
        self.cpu_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.cpu_label)
        
        card.setLayout(layout)
        return card
        
    def create_ram_chart(self):
        """Create RAM usage chart"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("RAM Usage")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        self.ram_chart = QChart()
        self.ram_chart.setTheme(QChart.ChartTheme.ChartThemeDark)
        self.ram_chart.setBackgroundBrush(QColor("#151e2d"))
        self.ram_chart.legend().hide()
        self.ram_chart.setAnimationOptions(QChart.AnimationOption.NoAnimation)
        
        self.ram_series = QLineSeries()
        pen = QPen(QColor("#FF9800"))
        pen.setWidth(2)
        self.ram_series.setPen(pen)
        self.ram_chart.addSeries(self.ram_series)
        
        axis_x = QValueAxis()
        axis_x.setRange(0, 60)
        axis_x.setLabelsVisible(False)
        axis_x.setGridLineColor(QColor("#1e293b"))
        self.ram_chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        self.ram_series.attachAxis(axis_x)
        
        axis_y = QValueAxis()
        axis_y.setRange(0, 100)
        axis_y.setLabelFormat("%d%%")
        axis_y.setLabelsColor(QColor("#94a3b8"))
        axis_y.setGridLineColor(QColor("#1e293b"))
        self.ram_chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        self.ram_series.attachAxis(axis_y)
        
        chart_view = QChartView(self.ram_chart)
        chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        chart_view.setMinimumHeight(150)
        chart_view.setStyleSheet("background: transparent;")
        layout.addWidget(chart_view)
        
        # Current value label
        self.ram_label = QLabel("0%")
        self.ram_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        self.ram_label.setStyleSheet("color: #FF9800; background: transparent;")
        self.ram_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.ram_label)
        
        card.setLayout(layout)
        return card
        
    def create_discharge_chart(self):
        """Create discharge rate visualization"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("Discharge Rate")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        self.discharge_chart = QChart()
        self.discharge_chart.setTheme(QChart.ChartTheme.ChartThemeDark)
        self.discharge_chart.setBackgroundBrush(QColor("#151e2d"))
        self.discharge_chart.legend().hide()
        
        self.discharge_series = QLineSeries()
        pen = QPen(QColor("#F44336"))
        pen.setWidth(2)
        self.discharge_series.setPen(pen)
        self.discharge_chart.addSeries(self.discharge_series)
        
        axis_x = QValueAxis()
        axis_x.setRange(0, 60)
        axis_x.setLabelsVisible(False)
        axis_x.setGridLineColor(QColor("#1e293b"))
        self.discharge_chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        self.discharge_series.attachAxis(axis_x)
        
        axis_y = QValueAxis()
        axis_y.setRange(0, 30)
        axis_y.setLabelFormat("%.1f W")
        axis_y.setLabelsColor(QColor("#94a3b8"))
        axis_y.setGridLineColor(QColor("#1e293b"))
        self.discharge_chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        self.discharge_series.attachAxis(axis_y)
        
        chart_view = QChartView(self.discharge_chart)
        chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        chart_view.setMinimumHeight(150)
        chart_view.setStyleSheet("background: transparent;")
        layout.addWidget(chart_view)
        
        # Current discharge rate
        self.discharge_label = QLabel("0.0 W")
        self.discharge_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        self.discharge_label.setStyleSheet("color: #F44336; background: transparent;")
        self.discharge_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.discharge_label)
        
        card.setLayout(layout)
        return card
        
    def create_usage_pattern_chart(self):
        """Create daily usage pattern bar chart"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("Daily Usage Pattern")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        self.pattern_chart = QChart()
        self.pattern_chart.setTheme(QChart.ChartTheme.ChartThemeDark)
        self.pattern_chart.setBackgroundBrush(QColor("#151e2d"))
        self.pattern_chart.legend().hide()
        
        # Create bar series with hour data
        bar_set = QBarSet("Usage")
        bar_set.setColor(QColor("#00b4d8"))
        bar_set.setBorderColor(QColor("#0099cc"))
        
        # Placeholder data - hours of the day
        for i in range(24):
            # Simulate usage pattern (higher during day, lower at night)
            if 6 <= i <= 22:
                bar_set.append(50 + (i % 12) * 4)
            else:
                bar_set.append(20 + i * 2)
                
        bar_series = QBarSeries()
        bar_series.append(bar_set)
        self.pattern_chart.addSeries(bar_series)
        
        # Category axis for hours
        categories = [f"{i:02d}" for i in range(24)]
        axis_x = QBarCategoryAxis()
        axis_x.append(categories)
        axis_x.setLabelsColor(QColor("#94a3b8"))
        axis_x.setGridLineColor(QColor("#1e293b"))
        self.pattern_chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        bar_series.attachAxis(axis_x)
        
        axis_y = QValueAxis()
        axis_y.setRange(0, 100)
        axis_y.setLabelFormat("%d%%")
        axis_y.setLabelsColor(QColor("#94a3b8"))
        axis_y.setGridLineColor(QColor("#1e293b"))
        self.pattern_chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        bar_series.attachAxis(axis_y)
        
        chart_view = QChartView(self.pattern_chart)
        chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        chart_view.setMinimumHeight(180)
        chart_view.setStyleSheet("background: transparent;")
        layout.addWidget(chart_view)
        
        card.setLayout(layout)
        return card
        
    def start_updates(self):
        """Start periodic chart updates"""
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.update_charts)
        self.update_timer.start(2000)  # Update every 2 seconds
        
        # Initial update
        self.update_charts()
        
    def update_charts(self):
        """Update all charts with latest data"""
        try:
            # Get current values
            cpu_percent = psutil.cpu_percent()
            ram_percent = psutil.virtual_memory().percent
            battery = psutil.sensors_battery()
            battery_percent = battery.percent if battery else 0
            
            # Get battery metrics for discharge rate
            metrics = self.battery_health.get_health_metrics()
            discharge_rate = metrics.get("discharge_rate", 0) if metrics else 0
            
            # Store in history
            now = datetime.now()
            self.timestamps.append(now)
            self.cpu_history.append(cpu_percent)
            self.ram_history.append(ram_percent)
            self.battery_history.append(battery_percent)
            
            # Update CPU chart
            self.cpu_series.clear()
            for i, val in enumerate(self.cpu_history):
                self.cpu_series.append(i, val)
            self.cpu_label.setText(f"{cpu_percent:.0f}%")
            
            # Update RAM chart
            self.ram_series.clear()
            for i, val in enumerate(self.ram_history):
                self.ram_series.append(i, val)
            self.ram_label.setText(f"{ram_percent:.0f}%")
            
            # Update battery chart
            self.battery_series.clear()
            if self.timestamps:
                for i, (ts, val) in enumerate(zip(self.timestamps, self.battery_history)):
                    qdt = QDateTime(ts)
                    self.battery_series.append(qdt.toMSecsSinceEpoch(), val)
                    
                # Update axis range
                axes = self.battery_chart.axes(Qt.Orientation.Horizontal)
                if axes:
                    first_time = QDateTime(list(self.timestamps)[0])
                    last_time = QDateTime(list(self.timestamps)[-1])
                    axes[0].setRange(first_time, last_time)
            
            # Update discharge chart
            self.discharge_series.append(len(self.discharge_series), discharge_rate)
            if len(self.discharge_series) > 60:
                self.discharge_series.remove(0)
            self.discharge_label.setText(f"{discharge_rate:.1f} W")
            
        except Exception as e:
            logger.error(f"Failed to update charts: {e}")
