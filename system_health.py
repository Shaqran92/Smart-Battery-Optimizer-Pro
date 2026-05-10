"""
System Health Dashboard Module
Provides comprehensive system health monitoring
Displays battery, CPU, memory, storage, and thermal status
"""

import logging
import psutil
from datetime import datetime
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar, QGroupBox, QGridLayout
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QColor

logger = logging.getLogger(__name__)


class HealthIndicator(QWidget):
    """Individual health status indicator"""
    
    def __init__(self, name, icon="", unit=""):
        super().__init__()
        self.name = name
        self.icon = icon
        self.unit = unit
        self.current_value = 0
        self.threshold_warning = 75
        self.threshold_critical = 90
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Name label
        name_label = QLabel(f"{self.icon} {self.name}")
        name_font = name_label.font()
        name_font.setPointSize(10)
        name_font.setBold(True)
        name_label.setFont(name_font)
        layout.addWidget(name_label)
        
        # Value label
        self.value_label = QLabel("0%")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.value_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximum(100)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #ccc;
                border-radius: 5px;
                background-color: #f0f0f0;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 4px;
            }
        """)
        layout.addWidget(self.progress_bar)
        
        self.setLayout(layout)
    
    def set_value(self, value, status="normal"):
        """Set health indicator value"""
        self.current_value = value
        self.value_label.setText(f"{value}{self.unit}")
        self.progress_bar.setValue(int(value))
        
        # Update color based on status
        if status == "critical":
            color = "#FF5252"  # Red
        elif status == "warning":
            color = "#FFA726"  # Orange
        else:
            color = "#4CAF50"  # Green
        
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid #ccc;
                border-radius: 5px;
                background-color: #f0f0f0;
                height: 25px;
            }}
            QProgressBar::chunk {{
                background-color: {color};
                border-radius: 4px;
            }}
        """)


class SystemHealthDashboard(QWidget):
    """System health monitoring dashboard"""
    
    health_changed = pyqtSignal(dict)
    
    def __init__(self):
        super().__init__()
        self.update_timer = None
        self.health_data = {}
        
        self.init_ui()
        self._start_monitoring()
    
    def init_ui(self):
        """Initialize dashboard UI"""
        main_layout = QVBoxLayout()
        
        # Title
        title = QLabel("System Health Status")
        title_font = title.font()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        main_layout.addWidget(title)
        
        # Health Score
        score_layout = QHBoxLayout()
        self.health_score_label = QLabel("Overall Health: Excellent")
        self.health_score_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.health_score_value = QLabel("95/100")
        self.health_score_value.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        self.health_score_value.setStyleSheet("color: #4CAF50;")
        score_layout.addWidget(self.health_score_label)
        score_layout.addStretch()
        score_layout.addWidget(self.health_score_value)
        main_layout.addLayout(score_layout)
        
        # Battery Status Group
        battery_group = QGroupBox("🔋 Battery Status")
        battery_layout = QVBoxLayout()
        
        self.battery_indicator = HealthIndicator("Battery Health", "🔋", "%")
        battery_layout.addWidget(self.battery_indicator)
        
        self.battery_cycle_label = QLabel("Cycles: 250/1000")
        battery_layout.addWidget(self.battery_cycle_label)
        
        battery_group.setLayout(battery_layout)
        main_layout.addWidget(battery_group)
        
        # Performance Metrics Group
        perf_group = QGroupBox("⚡ Performance Metrics")
        perf_layout = QGridLayout()
        
        self.cpu_indicator = HealthIndicator("CPU Usage", "🖥️", "%")
        perf_layout.addWidget(self.cpu_indicator, 0, 0)
        
        self.memory_indicator = HealthIndicator("Memory Usage", "💾", "%")
        perf_layout.addWidget(self.memory_indicator, 0, 1)
        
        self.disk_indicator = HealthIndicator("Storage Usage", "💿", "%")
        perf_layout.addWidget(self.disk_indicator, 1, 0)
        
        self.temp_indicator = HealthIndicator("CPU Temperature", "🌡️", "°C")
        self.temp_indicator.threshold_warning = 80
        self.temp_indicator.threshold_critical = 95
        perf_layout.addWidget(self.temp_indicator, 1, 1)
        
        perf_group.setLayout(perf_layout)
        main_layout.addWidget(perf_group)
        
        # System Status Details
        details_group = QGroupBox("📊 System Details")
        details_layout = QVBoxLayout()
        
        self.uptime_label = QLabel("Uptime: 2 days 14 hours")
        details_layout.addWidget(self.uptime_label)
        
        self.processes_label = QLabel("Processes: 145 / 512 max")
        details_layout.addWidget(self.processes_label)
        
        self.network_label = QLabel("Network: Connected (1000 Mbps)")
        details_layout.addWidget(self.network_label)
        
        details_group.setLayout(details_layout)
        main_layout.addWidget(details_group)
        
        main_layout.addStretch()
        
        self.setLayout(main_layout)
    
    def _start_monitoring(self):
        """Start health monitoring"""
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._update_health)
        self.update_timer.start(2000)  # Update every 2 seconds
        
        # Initial update
        self._update_health()
    
    def _update_health(self):
        """Update all health metrics"""
        try:
            # CPU Usage
            cpu_percent = psutil.cpu_percent(interval=0.5)
            self.health_data["cpu"] = cpu_percent
            status = "critical" if cpu_percent > 90 else "warning" if cpu_percent > 75 else "normal"
            self.cpu_indicator.set_value(cpu_percent, status)
            
            # Memory Usage
            memory = psutil.virtual_memory()
            self.health_data["memory"] = memory.percent
            status = "critical" if memory.percent > 90 else "warning" if memory.percent > 75 else "normal"
            self.memory_indicator.set_value(memory.percent, status)
            
            # Disk Usage
            disk = psutil.disk_usage('/')
            self.health_data["disk"] = disk.percent
            status = "critical" if disk.percent > 90 else "warning" if disk.percent > 75 else "normal"
            self.disk_indicator.set_value(disk.percent, status)
            
            # CPU Temperature (if available)
            try:
                temps = psutil.sensors_temperatures()
                if temps:
                    cpu_temp = list(temps.values())[0][0].current
                    self.health_data["temperature"] = cpu_temp
                    status = "critical" if cpu_temp > 95 else "warning" if cpu_temp > 80 else "normal"
                    self.temp_indicator.set_value(cpu_temp, status)
            except:
                pass
            
            # Battery (placeholder)
            self.health_data["battery"] = 85
            self.battery_indicator.set_value(85, "normal")
            
            # Calculate overall health score
            self._update_health_score()
            
            # Emit signal
            self.health_changed.emit(self.health_data)
            
        except Exception as e:
            logger.error(f"Health monitoring error: {e}")
    
    def _update_health_score(self):
        """Calculate and update overall health score"""
        scores = []
        
        if "cpu" in self.health_data:
            scores.append(100 - self.health_data["cpu"])
        
        if "memory" in self.health_data:
            scores.append(100 - self.health_data["memory"])
        
        if "disk" in self.health_data:
            scores.append(100 - self.health_data["disk"])
        
        if "temperature" in self.health_data:
            temp = self.health_data["temperature"]
            scores.append(max(0, 100 - (temp * 0.5)))
        
        if "battery" in self.health_data:
            scores.append(self.health_data["battery"])
        
        if scores:
            avg_score = sum(scores) / len(scores)
            
            if avg_score >= 85:
                status = "Excellent"
                color = "#4CAF50"
            elif avg_score >= 70:
                status = "Good"
                color = "#8BC34A"
            elif avg_score >= 50:
                status = "Fair"
                color = "#FFA726"
            else:
                status = "Poor"
                color = "#FF5252"
            
            self.health_score_label.setText(f"Overall Health: {status}")
            self.health_score_value.setText(f"{int(avg_score)}/100")
            self.health_score_value.setStyleSheet(f"color: {color};")
    
    def get_health_summary(self):
        """Get health summary as dictionary"""
        return {
            "cpu_percent": self.health_data.get("cpu", 0),
            "memory_percent": self.health_data.get("memory", 0),
            "disk_percent": self.health_data.get("disk", 0),
            "temperature_celsius": self.health_data.get("temperature", 0),
            "battery_percent": self.health_data.get("battery", 100),
        }
    
    def stop_monitoring(self):
        """Stop health monitoring"""
        if self.update_timer:
            self.update_timer.stop()
