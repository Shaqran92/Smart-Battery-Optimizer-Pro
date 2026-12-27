# Battery Timeline Widget
# Visual timeline of battery events, health changes, and optimization history

import logging
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPainter, QPen, QBrush, QColor, QLinearGradient

logger = logging.getLogger(__name__)


class TimelineEvent:
    """Represents a single timeline event"""
    def __init__(self, timestamp, event_type, title, description, severity="info"):
        self.timestamp = timestamp
        self.event_type = event_type  # charge, health, optimize, anomaly, milestone
        self.title = title
        self.description = description
        self.severity = severity  # info, success, warning, error


class TimelineWidget(QWidget):
    """Visual timeline rendering widget"""
    
    EVENT_COLORS = {
        "charge": "#2196F3",
        "health": "#4CAF50",
        "optimize": "#00b4d8",
        "anomaly": "#F44336",
        "milestone": "#9C27B0",
        "system": "#FF9800"
    }
    
    SEVERITY_ICONS = {
        "info": "ℹ️",
        "success": "✅",
        "warning": "⚠️",
        "error": "❌"
    }
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._events = []
        self.setMinimumHeight(200)
    
    def set_events(self, events):
        self._events = sorted(events, key=lambda e: e.timestamp, reverse=True)
        self.setMinimumHeight(max(200, len(self._events) * 80 + 40))
        self.update()
    
    def paintEvent(self, event):
        if not self._events:
            painter = QPainter(self)
            painter.setPen(QPen(QColor("#94a3b8")))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, 
                           "Timeline events will appear as the app collects data")
            painter.end()
            return
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        line_x = 104
        item_x = 122
        y = 20
        
        for evt in self._events:
            color = QColor(self.EVENT_COLORS.get(evt.event_type, "#94a3b8"))
            icon = self.SEVERITY_ICONS.get(evt.severity, "ℹ️")
            
            # Timeline line
            painter.setPen(QPen(QColor("#1e293b"), 2))
            painter.drawLine(line_x, y, line_x, y + 70)
            
            # Node dot
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(line_x - 6, y + 8, 12, 12)
            
            # Inner dot
            painter.setBrush(QBrush(QColor("#0b1120")))
            painter.drawEllipse(line_x - 3, y + 11, 6, 6)
            
            # Timestamp
            painter.setPen(QPen(QColor("#94a3b8")))
            painter.setFont(QFont("Segoe UI", 8))
            time_str = evt.timestamp.strftime("%Y-%m-%d\n%H:%M")
            painter.drawText(5, y + 5, 94, 45, Qt.AlignmentFlag.AlignRight, time_str)
            
            # Event card background
            card_w = self.width() - item_x - 20
            painter.setBrush(QBrush(QColor("#1a2332")))
            painter.setPen(QPen(color, 1))
            painter.drawRoundedRect(item_x, y, int(card_w), 60, 8, 8)
            
            # Left accent bar
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(item_x, y, 4, 60, 2, 2)
            
            # Title
            painter.setPen(QPen(QColor("#ffffff")))
            painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            painter.drawText(item_x + 12, y + 5, int(card_w - 24), 20, 
                           Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                           f"{icon} {evt.title}")
            
            # Description
            painter.setPen(QPen(QColor("#94a3b8")))
            painter.setFont(QFont("Segoe UI", 9))
            painter.drawText(item_x + 12, y + 28, int(card_w - 24), 25,
                           Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                           evt.description[:80])
            
            y += 75
        
        painter.end()


class BatteryTimelineWidget(QWidget):
    """Battery event timeline page"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._events = []
        self._battery_health = None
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
        header = QLabel("Battery Timeline")
        header.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        header.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(header)
        from PyQt6.QtWidgets import QComboBox
        layout.addWidget(QLabel("Last 500 session events · power events include AC connections and disconnections, not battery cycles."))
        self.filter = QComboBox()
        self.filter.setAccessibleName("Event type")
        self.filter.addItem("All events", "")
        for kind in TimelineWidget.EVENT_COLORS:
            self.filter.addItem(kind.title(), kind)
        self.filter.currentIndexChanged.connect(lambda: self.set_events(self._events))
        layout.addWidget(self.filter)
        
        # Stats summary
        stats_row = QHBoxLayout()
        stats_row.setSpacing(16)
        
        self.total_events = self._stat_card("Total Events", "0", "#00b4d8")
        stats_row.addWidget(self.total_events[0])
        
        self.charge_events = self._stat_card("Power events", "0", "#2196F3")
        stats_row.addWidget(self.charge_events[0])
        
        self.anomaly_events = self._stat_card("Anomalies", "0", "#F44336")
        stats_row.addWidget(self.anomaly_events[0])
        
        self.optimizations = self._stat_card("Optimizations", "0", "#4CAF50")
        stats_row.addWidget(self.optimizations[0])
        
        layout.addLayout(stats_row)
        
        # Timeline
        timeline_card = QFrame()
        timeline_card.setStyleSheet("""
            QFrame {
                background: #151e2d; border: 1px solid #1e293b;
                border-radius: 16px;
            }
        """)
        t_layout = QVBoxLayout(timeline_card)
        t_layout.setContentsMargins(16, 16, 16, 16)
        
        t_header = QLabel("Event History")
        t_header.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        t_header.setStyleSheet("color: #00b4d8; background: transparent; border: none;")
        t_layout.addWidget(t_header)
        
        self.timeline = TimelineWidget()
        t_layout.addWidget(self.timeline)
        
        layout.addWidget(timeline_card)
        layout.addStretch()
        
        scroll.setWidget(content)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)
        
        # Generate initial events from system state
        self._generate_initial_events()
    
    def _stat_card(self, title, value, color):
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
        
        t = QLabel(title)
        t.setFont(QFont("Segoe UI", 9))
        t.setStyleSheet("color: #94a3b8; background: transparent; border: none;")
        layout.addWidget(t)
        
        v = QLabel(value)
        v.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        v.setStyleSheet(f"color: {color}; background: transparent; border: none;")
        layout.addWidget(v)
        
        return card, v
    
    def _generate_initial_events(self):
        """Generate initial timeline events from current system state"""
        import psutil
        now = datetime.now()
        events = []
        
        # App start event
        events.append(TimelineEvent(
            now, "system", "App Started",
            "Smart Battery Optimizer Pro launched", "info"
        ))
        
        # Battery status event
        try:
            battery = psutil.sensors_battery()
            if battery:
                status = "Charging" if battery.power_plugged else "On Battery"
                events.append(TimelineEvent(
                    now, "charge", f"Battery: {battery.percent}%",
                    f"Status: {status}", "info"
                ))
                
                if battery.percent < 20:
                    events.append(TimelineEvent(
                        now, "anomaly", "Low Battery Warning",
                        f"Battery at {battery.percent}% — charge soon", "warning"
                    ))
                elif battery.percent > 95 and battery.power_plugged:
                    events.append(TimelineEvent(
                        now, "health", "Overcharge Warning",
                        "Battery >95% while plugged in — consider unplugging", "warning"
                    ))
        except Exception:
            pass
        
        self.set_events(events)
    
    def set_events(self, events):
        """Set timeline events and update UI"""
        self._events = events
        kind = self.filter.currentData()
        events = [e for e in events if not kind or e.event_type == kind]
        self.timeline.set_events(events)
        
        # Update stats
        self.total_events[1].setText(str(len(events)))
        self.charge_events[1].setText(str(sum(1 for e in events if e.event_type == "charge")))
        self.anomaly_events[1].setText(str(sum(1 for e in events if e.event_type == "anomaly")))
        self.optimizations[1].setText(str(sum(1 for e in events if e.event_type == "optimize")))
    
    def add_event(self, event):
        """Add a single event to the timeline"""
        self._events.append(event)
        self.set_events(self._events[-500:])
    
    def set_battery_health(self, battery_health):
        """Set battery health reference for event generation"""
        self._battery_health = battery_health
