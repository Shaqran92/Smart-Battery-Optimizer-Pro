# Power Monitor Widget
# Real-time power consumption monitoring with per-process impact analysis

import logging
import psutil
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout,
    QScrollArea, QSizePolicy, QProgressBar, QPushButton
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QPainter, QPen, QBrush, QColor, QLinearGradient

logger = logging.getLogger(__name__)


class PowerGraphWidget(QWidget):
    """Live power usage graph (last 60 data points)"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._values = []
        self.setMinimumHeight(120)
    
    def add_value(self, value):
        self._values.append(value)
        if len(self._values) > 60:
            self._values = self._values[-60:]
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w = self.width() - 10
        h = self.height() - 10
        
        # Background
        painter.setBrush(QBrush(QColor("#0b1120")))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, self.width(), self.height(), 8, 8)
        
        if len(self._values) < 2:
            painter.setPen(QPen(QColor("#94a3b8")))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Collecting power data...")
            painter.end()
            return
        
        max_val = 100
        min_val = 0
        val_range = max_val - min_val
        
        # Grid lines
        painter.setPen(QPen(QColor("#1e293b"), 1))
        for i in range(1, 4):
            y = int(5 + (i / 4) * h)
            painter.drawLine(5, y, 5 + w, y)
        
        # Filled area
        points = []
        for i, v in enumerate(self._values):
            x = 5 + int(i / max(1, len(self._values) - 1) * w)
            y = 5 + int((1 - (v - min_val) / max(val_range, 1)) * h)
            points.append((x, y))
        
        if points:
            from PyQt6.QtGui import QPolygonF
            from PyQt6.QtCore import QPointF
            
            gradient = QLinearGradient(0, 5, 0, 5 + h)
            gradient.setColorAt(0, QColor(0, 200, 255, 50))
            gradient.setColorAt(1, QColor(0, 200, 255, 5))
            painter.setBrush(QBrush(gradient))
            painter.setPen(Qt.PenStyle.NoPen)
            
            polygon = [QPointF(p[0], p[1]) for p in points]
            polygon.append(QPointF(points[-1][0], 5 + h))
            polygon.append(QPointF(points[0][0], 5 + h))
            painter.drawPolygon(QPolygonF(polygon))
            
            # Line
            pen = QPen(QColor("#00b4d8"), 2)
            painter.setPen(pen)
            for i in range(1, len(points)):
                painter.drawLine(points[i-1][0], points[i-1][1], points[i][0], points[i][1])
            
            # Current value label
            last = points[-1]
            painter.setPen(QPen(QColor("#00b4d8")))
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            painter.drawText(int(last[0] - 30), int(last[1] - 15), 60, 14,
                           Qt.AlignmentFlag.AlignCenter, f"{self._values[-1]:.1f}%")
        
        painter.end()


class ProcessRow(QFrame):
    """Single process row in the power monitor"""
    def __init__(self, name, cpu, category, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QFrame {
                background: #151e2d;
                border-radius: 8px;
                padding: 4px;
                border: 1px solid #1e293b;
            }
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        
        # Category icon
        cat_icons = {
            "Browser": "🌐", "IDE": "💻", "Game": "🎮", 
            "Media": "🎵", "System": "⚙️", "Communication": "💬",
            "Other": "📄"
        }
        icon = QLabel(cat_icons.get(category, "📄"))
        icon.setFixedWidth(24)
        icon.setStyleSheet("background: transparent; border: none;")
        icon.hide()
        
        # Process name
        name_label = QLabel(name[:30])
        name_label.setFont(QFont("Segoe UI", 10))
        name_label.setStyleSheet("color: #ffffff; background: transparent; border: none;")
        layout.addWidget(name_label, 1)
        
        # Category badge
        cat_label = QLabel(category)
        cat_label.setFont(QFont("Segoe UI", 8))
        cat_label.setStyleSheet("""
            color: #94a3b8; background: #1e293b;
            padding: 2px 8px; border-radius: 4px;
        """)
        layout.addWidget(cat_label)
        
        # CPU bar
        bar = QProgressBar()
        bar.setRange(0, 1000)
        bar.setValue(round(cpu * 10))
        bar.setFixedWidth(100)
        bar.setFixedHeight(12)
        bar.setTextVisible(False)
        
        if cpu > 50:
            bar_color = "#F44336"
        elif cpu > 20:
            bar_color = "#FF9800"
        else:
            bar_color = "#4CAF50"
        
        bar.setStyleSheet(f"""
            QProgressBar {{ border: none; border-radius: 6px; background: #1e293b; }}
            QProgressBar::chunk {{ border-radius: 6px; background: {bar_color}; }}
        """)
        layout.addWidget(bar)
        
        # CPU text
        cpu_label = QLabel(f"{cpu:.1f}%")
        cpu_label.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        cpu_label.setStyleSheet(f"color: {bar_color}; background: transparent; border: none;")
        cpu_label.setFixedWidth(50)
        cpu_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(cpu_label)


class PowerMonitorWidget(QWidget):
    """Real-time power consumption monitoring widget"""
    
    APP_CATEGORIES = {
        "chrome": "Browser", "firefox": "Browser", "edge": "Browser", "opera": "Browser",
        "brave": "Browser", "safari": "Browser", "vivaldi": "Browser",
        "code": "IDE", "pycharm": "IDE", "idea": "IDE", "visual studio": "IDE",
        "rider": "IDE", "webstorm": "IDE", "sublime": "IDE", "atom": "IDE",
        "notepad++": "IDE", "eclipse": "IDE",
        "discord": "Communication", "slack": "Communication", "teams": "Communication",
        "zoom": "Communication", "telegram": "Communication", "skype": "Communication",
        "spotify": "Media", "vlc": "Media", "itunes": "Media", "foobar": "Media",
        "steam": "Game", "epic": "Game", "origin": "Game",
        "explorer": "System", "taskmgr": "System", "svchost": "System",
        "system": "System", "csrss": "System", "dwm": "System",
        "runtime": "System", "conhost": "System", "wininit": "System"
    }
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._power_data = []
        self._update_timer = None
        self.init_ui()
    
    def init_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical { width: 10px; background: #0b1120; }
            QScrollBar::handle:vertical { background: #1e293b; border-radius: 5px; min-height: 30px; }
            QScrollBar::handle:vertical:hover { background: #00b4d8; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
        """)
        
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        header = QLabel("Power Monitor")
        header.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        header.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(header)
        
        # Stats row
        stats_row = QHBoxLayout()
        stats_row.setSpacing(16)
        
        self.cpu_stat = self._create_stat_card("CPU Load", "--", "#00b4d8")
        stats_row.addWidget(self.cpu_stat[0])
        
        self.drain_stat = self._create_stat_card("Est. drain", "--", "#FF9800")
        stats_row.addWidget(self.drain_stat[0])
        
        self.est_time = self._create_stat_card("Est. Remaining", "--", "#4CAF50")
        stats_row.addWidget(self.est_time[0])
        
        self.process_count = self._create_stat_card("Active processes", "--", "#9C27B0")
        stats_row.addWidget(self.process_count[0])
        
        layout.addLayout(stats_row)
        
        # Power graph
        graph_card = QFrame()
        graph_card.setStyleSheet("""
            QFrame {
                background: #151e2d; border: 1px solid #1e293b;
                border-radius: 16px;
            }
        """)
        graph_layout = QVBoxLayout(graph_card)
        graph_layout.setContentsMargins(16, 12, 16, 12)
        
        graph_title = QLabel("CPU usage · 0–100% · last 60 samples")
        graph_title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        graph_title.setStyleSheet("color: #00b4d8; background: transparent; border: none;")
        graph_layout.addWidget(graph_title)
        
        self.power_graph = PowerGraphWidget()
        graph_layout.addWidget(self.power_graph)
        layout.addWidget(graph_card)
        self.sample_label = QLabel("Waiting for a Windows CPU sample")
        self.sample_label.setWordWrap(True)
        layout.addWidget(self.sample_label)
        
        # Process list title
        proc_header = QHBoxLayout()
        proc_title = QLabel("Process CPU usage")
        proc_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        proc_title.setStyleSheet("color: #00b4d8; background: transparent;")
        proc_header.addWidget(proc_title)
        proc_header.addStretch()
        
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setFont(QFont("Segoe UI", 10))
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.clicked.connect(self.refresh_processes)
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background: #1e293b; color: #00b4d8;
                border: 1px solid #00b4d8; border-radius: 8px;
                padding: 8px 16px;
            }
            QPushButton:hover { background: #00b4d8; color: #0b1120; }
        """)
        proc_header.addWidget(self.refresh_btn)
        layout.addLayout(proc_header)
        
        # Process list container
        self.process_container = QVBoxLayout()
        self.process_container.setSpacing(4)
        layout.addLayout(self.process_container)
        
        layout.addStretch()
        scroll.setWidget(content)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)
        
        # The page controller requests the first sample on activation.
    
    def _create_stat_card(self, title, value, color):
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a2332, stop:1 #151e2d);
                border: 1px solid #1e293b; border-radius: 12px;
            }}
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 9))
        title_label.setStyleSheet("color: #94a3b8; background: transparent; border: none;")
        layout.addWidget(title_label)
        
        value_label = QLabel(value)
        value_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        value_label.setStyleSheet(f"color: {color}; background: transparent; border: none;")
        layout.addWidget(value_label)
        
        return card, value_label
    
    def _categorize_process(self, name):
        name_lower = name.lower()
        for key, cat in self.APP_CATEGORIES.items():
            if key in name_lower:
                return cat
        return "Other"
    
    def refresh_processes(self):
        if getattr(self, "_pending", False):
            return
        from cpu_sampling import shared_sample as sample
        from utils.thread_pool import thread_pool
        self._pending = True
        self.refresh_btn.setText("Sampling…")
        self.refresh_btn.setEnabled(False)
        thread_pool.run_async(sample, on_result=lambda result: self.show_processes(result[1], result[0]),
                              on_error=lambda error: self.sample_label.setText(f"Stale · {error} · Retry with Refresh"),
                              on_complete=self.finish_refresh)

    def finish_refresh(self):
        self._pending = False
        self.refresh_btn.setText("Refresh")
        self.refresh_btn.setEnabled(True)

    @staticmethod
    def read_processes():
        from cpu_sampling import shared_sample as sample
        return sample()[1]

    def show_processes(self, processes, total=None):
        if not self.isVisible():
            return
        try:
            # Clear existing
            while self.process_container.count():
                item = self.process_container.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            for proc in processes[:15]:
                category = self._categorize_process(proc['name'])
                row = ProcessRow(proc['name'], proc['cpu_percent'], category)
                self.process_container.addWidget(row)
            
            # Update stats
            from datetime import datetime
            cpu = total if total is not None else psutil.cpu_percent()
            self.sample_label.setText(f"Windows · {datetime.now():%H:%M:%S} · CPU % of all logical processors · top 15 active processes, idle excluded")
            if not processes:
                self.process_container.addWidget(QLabel("No active processes measured in this interval."))
            self.cpu_stat[1].setText(f"{cpu:.1f}%")
            self.process_count[1].setText(str(len(processes)))
            
            # Add to graph
            self.power_graph.add_value(cpu)
            
            # Battery stats
            from types import SimpleNamespace
            info = getattr(self, "battery_info", None)
            battery = SimpleNamespace(**info) if info else None
            self.drain_stat[1].setText("Unavailable")
            self.est_time[1].setText("Unavailable")
            if battery:
                if not battery.power_plugged and battery.secsleft and battery.secsleft > 0:
                    h, m = divmod(battery.secsleft, 3600)
                    mins = (m % 3600) // 60
                    self.est_time[1].setText(f"{int(h)}h {int(mins)}m")
                elif battery.power_plugged:
                    self.est_time[1].setText("Plugged In")
                else:
                    self.est_time[1].setText("Calculating...")
                
                # Estimate drain rate
                if not battery.power_plugged and battery.secsleft and battery.secsleft > 0:
                    drain = battery.percent / (battery.secsleft / 3600) if battery.secsleft > 0 else 0
                    self.drain_stat[1].setText(f"~{drain:.1f}%/hr")
                elif battery.power_plugged:
                    self.drain_stat[1].setText("Plugged in")
                else:
                    self.drain_stat[1].setText("--")
            
        except Exception as e:
            logger.error(f"Process refresh error: {e}")
    
    def start_updates(self):
        """Start periodic updates"""
        if not self._update_timer:
            self._update_timer = QTimer(self)
            self._update_timer.timeout.connect(self.refresh_processes)
        from config import config
        self._update_timer.start(max(2, config.get("ui", "refresh_interval")) * 1000)
    
    def stop_updates(self):
        """Stop periodic updates"""
        if self._update_timer:
            self._update_timer.stop()
