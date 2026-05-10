import logging
from collections import deque
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtCore import Qt, QTimer, QDateTime
from PyQt6.QtCharts import QChart, QChartView, QLineSeries, QValueAxis, QDateTimeAxis
from PyQt6.QtGui import QPen, QColor, QPainter
import psutil

logger = logging.getLogger(__name__)

class SystemResourceChart(QWidget):
    """Real-time system resource chart"""
    
    def __init__(self, parent=None, max_points=60):
        super().__init__(parent)
        self.max_points = max_points
        
        # Data storage
        self.cpu_data = deque(maxlen=max_points)
        self.ram_data = deque(maxlen=max_points)
        self.timestamps = deque(maxlen=max_points)
        
        self.init_ui()
        
        # Update timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_data)
        self.timer.start(1000)  # Update every second
    
    def init_ui(self):
        """Initialize the chart UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create chart
        self.chart = QChart()
        self.chart.setTitle("System Resources")
        self.chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        
        # Create series
        self.cpu_series = QLineSeries()
        self.cpu_series.setName("CPU %")
        pen = QPen(QColor("#2196F3"))
        pen.setWidth(2)
        self.cpu_series.setPen(pen)
        
        self.ram_series = QLineSeries()
        self.ram_series.setName("RAM %")
        pen = QPen(QColor("#F44336"))
        pen.setWidth(2)
        self.ram_series.setPen(pen)
        
        # Add series to chart
        self.chart.addSeries(self.cpu_series)
        self.chart.addSeries(self.ram_series)
        
        # Create axes
        self.axis_x = QValueAxis()
        self.axis_x.setRange(0, self.max_points)
        self.axis_x.setLabelFormat("%d")
        self.axis_x.setTitleText("Time (seconds ago)")
        
        self.axis_y = QValueAxis()
        self.axis_y.setRange(0, 100)
        self.axis_y.setLabelFormat("%d%%")
        self.axis_y.setTitleText("Usage")
        
        self.chart.addAxis(self.axis_x, Qt.AlignmentFlag.AlignBottom)
        self.chart.addAxis(self.axis_y, Qt.AlignmentFlag.AlignLeft)
        
        self.cpu_series.attachAxis(self.axis_x)
        self.cpu_series.attachAxis(self.axis_y)
        self.ram_series.attachAxis(self.axis_x)
        self.ram_series.attachAxis(self.axis_y)
        
        # Create chart view
        self.chart_view = QChartView(self.chart)
        self.chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        layout.addWidget(self.chart_view)
        self.setLayout(layout)
    
    def update_data(self):
        """Update chart with new data"""
        try:
            # Get current values
            cpu = psutil.cpu_percent(interval=0)
            ram = psutil.virtual_memory().percent
            
            # Add to data
            self.cpu_data.append(cpu)
            self.ram_data.append(ram)
            
            # Update series
            self.cpu_series.clear()
            self.ram_series.clear()
            
            for i, (cpu_val, ram_val) in enumerate(zip(self.cpu_data, self.ram_data)):
                x = self.max_points - len(self.cpu_data) + i
                self.cpu_series.append(x, cpu_val)
                self.ram_series.append(x, ram_val)
            
        except Exception as e:
            logger.error(f"Failed to update chart: {e}")