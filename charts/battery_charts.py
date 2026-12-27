import logging
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtCharts import QChart, QChartView, QLineSeries, QValueAxis, QDateTimeAxis
from PyQt6.QtGui import QPen, QColor, QPainter, QLinearGradient
from PyQt6.QtCore import Qt, QDateTime
from datetime import datetime

logger = logging.getLogger(__name__)

class BatteryHistoryChart(QWidget):
    """Battery history chart"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create chart
        self.chart = QChart()
        self.chart.setTheme(QChart.ChartTheme.ChartThemeDark)
        self.chart.setBackgroundBrush(QColor("#151e2d"))
        self.chart.setPlotAreaBackgroundBrush(QColor("#101b2a"))
        self.chart.setPlotAreaBackgroundVisible(True)
        self.chart.setTitle("Battery Level History")
        self.chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        
        # Create series
        self.series = QLineSeries()
        self.series.setName("Battery %")
        
        # Style - Intel cyan
        pen = QPen(QColor("#00c8ff"))
        pen.setWidth(3)
        self.series.setPen(pen)
        
        self.chart.addSeries(self.series)
        
        # Create axes
        self.axis_x = QDateTimeAxis()
        self.axis_x.setFormat("dd MMM hh:mm")
        self.axis_x.setTickCount(4)
        self.axis_x.setTitleText("Time")
        
        self.axis_y = QValueAxis()
        self.axis_y.setRange(0, 100)
        self.axis_y.setLabelFormat("%d%%")
        self.axis_y.setTitleText("Battery Level")
        
        self.chart.addAxis(self.axis_x, Qt.AlignmentFlag.AlignBottom)
        self.chart.addAxis(self.axis_y, Qt.AlignmentFlag.AlignLeft)
        
        self.series.attachAxis(self.axis_x)
        self.series.attachAxis(self.axis_y)
        
        # Chart view
        self.chart_view = QChartView(self.chart)
        self.chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        layout.addWidget(self.chart_view)
        self.setLayout(layout)
    
    def update_chart(self, history_data):
        """Update chart with battery history"""
        try:
            self.series.clear()
            self.chart.setTitle("Battery level · last 100 samples" if len(history_data) >= 2 else "Waiting for two battery samples")
            if not history_data:
                return
            
            for record in history_data:
                timestamp = record.get("timestamp")
                percent = record.get("percent", 0)
                
                if timestamp:
                    dt = datetime.fromisoformat(timestamp)
                    qdt = QDateTime(dt)
                    self.series.append(qdt.toMSecsSinceEpoch(), percent)
            
            # Update X axis range
            if len(history_data) > 1:
                first_time = datetime.fromisoformat(history_data[0]["timestamp"])
                last_time = datetime.fromisoformat(history_data[-1]["timestamp"])
                
                self.axis_x.setRange(QDateTime(first_time), QDateTime(last_time))
            
        except Exception as e:
            logger.error(f"Failed to update battery chart: {e}")

class BatteryHealthChart(QWidget):
    """Battery health gauge chart with pie visualization"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.health_percent = 100
        self.wear_level = 0
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI"""
        from PyQt6.QtCharts import QPieSeries, QPieSlice
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create chart
        self.chart = QChart()
        self.chart.setTheme(QChart.ChartTheme.ChartThemeDark)
        self.chart.setBackgroundBrush(QColor("#151e2d"))
        self.chart.setPlotAreaBackgroundBrush(QColor("#101b2a"))
        self.chart.setPlotAreaBackgroundVisible(True)
        self.chart.setTitle("Battery Health Overview")
        self.chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        self.chart.legend().setVisible(True)
        self.chart.legend().setAlignment(Qt.AlignmentFlag.AlignBottom)
        
        # Create pie series
        self.series = QPieSeries()
        
        # Health slice (cyan)
        self.health_slice = QPieSlice("Healthy", 100)
        self.health_slice.setColor(QColor("#00c8ff"))
        self.health_slice.setBorderColor(QColor("#0099cc"))
        self.health_slice.setBorderWidth(2)
        
        # Wear slice (red)
        self.wear_slice = QPieSlice("Wear", 0)
        self.wear_slice.setColor(QColor("#F44336"))
        self.wear_slice.setBorderColor(QColor("#D32F2F"))
        self.wear_slice.setBorderWidth(2)
        
        self.series.append(self.health_slice)
        self.series.append(self.wear_slice)
        
        # Make it a donut chart
        self.series.setHoleSize(0.4)
        
        self.chart.addSeries(self.series)
        
        # Chart view
        self.chart_view = QChartView(self.chart)
        self.chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.chart_view.setMinimumHeight(250)
        
        layout.addWidget(self.chart_view)
        self.setLayout(layout)
    
    def update_health(self, health_percent, design_capacity=0, full_capacity=0):
        """Update chart with health data"""
        try:
            self.health_percent = max(0, min(100, health_percent))
            self.wear_level = 100 - self.health_percent
            
            # Update slices
            self.health_slice.setValue(self.health_percent)
            self.health_slice.setLabel(f"Healthy: {self.health_percent:.1f}%")
            
            self.wear_slice.setValue(self.wear_level)
            self.wear_slice.setLabel(f"Wear: {self.wear_level:.1f}%")
            
            # Color based on health
            if self.health_percent >= 80:
                self.health_slice.setColor(QColor("#00c8ff"))  # Intel cyan
            elif self.health_percent >= 50:
                self.health_slice.setColor(QColor("#FF9800"))  # Orange
            else:
                self.health_slice.setColor(QColor("#F44336"))  # Red
            
            # Update title with capacity info
            if design_capacity > 0 and full_capacity > 0:
                self.chart.setTitle(
                    f"Battery Health: {self.health_percent:.1f}%\n"
                    f"({full_capacity} / {design_capacity} mWh)"
                )
            else:
                self.chart.setTitle(f"Battery Health: {self.health_percent:.1f}%")
                
        except Exception as e:
            logger.error(f"Failed to update health chart: {e}")