"""
Analytics Charts Widget - Custom-painted charts for battery & system data
"""
import logging
from collections import deque
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QScrollArea, QGridLayout
)
from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont,
    QPainterPath, QLinearGradient
)
import psutil

from ui.custom_widgets import ModernCard
from ui.theme import Colors, Fonts, SCROLLBAR_STYLE

logger = logging.getLogger(__name__)


class LineChart(QWidget):
    """Clean line chart with gradient fill"""

    def __init__(self, title="", color=Colors.ACCENT, parent=None):
        super().__init__(parent)
        self.title = title
        self.color = color
        self.data = []
        self.labels = []
        self.setMinimumHeight(160)

    def set_data(self, data, labels=None):
        self.data = list(data)
        self.labels = list(labels) if labels else []
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        ml, mr, mt, mb = 40, 12, 28, 22
        cw, ch = w - ml - mr, h - mt - mb

        # Title
        painter.setPen(QColor(Colors.TEXT_PRIMARY))
        painter.setFont(QFont(Fonts.FAMILY, 10, QFont.Weight.DemiBold))
        painter.drawText(ml, 18, self.title)

        if not self.data or cw <= 0 or ch <= 0:
            painter.end()
            return

        # Grid
        painter.setPen(QPen(QColor(Colors.BORDER), 1))
        for i in range(5):
            y = mt + int(ch * i / 4)
            painter.drawLine(ml, y, w - mr, y)

        # Y-axis labels
        painter.setPen(QColor(Colors.TEXT_MUTED))
        painter.setFont(QFont(Fonts.FAMILY, 7))
        max_val = max(self.data) if max(self.data) > 0 else 100
        for i in range(5):
            y = mt + int(ch * i / 4)
            val = max_val * (1 - i / 4)
            painter.drawText(2, y + 4, f"{val:.0f}")

        # Data points
        n = len(self.data)
        if n < 2:
            painter.end()
            return

        points = []
        for i, val in enumerate(self.data):
            x = ml + cw * i / (n - 1)
            y = mt + ch * (1 - min(val / max_val, 1.0))
            points.append(QPointF(x, y))

        # Gradient fill
        fill_path = QPainterPath()
        fill_path.moveTo(points[0].x(), mt + ch)
        for p in points:
            fill_path.lineTo(p)
        fill_path.lineTo(points[-1].x(), mt + ch)
        fill_path.closeSubpath()

        grad = QLinearGradient(0, mt, 0, mt + ch)
        c = QColor(self.color)
        c.setAlpha(40)
        grad.setColorAt(0, c)
        c.setAlpha(0)
        grad.setColorAt(1, c)
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPath(fill_path)

        # Line
        painter.setPen(QPen(QColor(self.color), 2))
        for i in range(n - 1):
            painter.drawLine(points[i], points[i + 1])

        # X labels
        if self.labels:
            painter.setPen(QColor(Colors.TEXT_MUTED))
            painter.setFont(QFont(Fonts.FAMILY, 7))
            step = max(1, len(self.labels) // 6)
            for i in range(0, len(self.labels), step):
                if i < n:
                    x = ml + cw * i / (n - 1)
                    painter.drawText(int(x) - 10, h - 4, self.labels[i])

        painter.end()


class BarChart(QWidget):
    """Vertical bar chart"""

    def __init__(self, title="", color=Colors.ACCENT, parent=None):
        super().__init__(parent)
        self.title = title
        self.color = color
        self.data = []
        self.bar_labels = []
        self.setMinimumHeight(160)

    def set_data(self, data, labels):
        self.data = list(data)
        self.bar_labels = list(labels)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        ml, mr, mt, mb = 40, 12, 28, 30
        cw, ch = w - ml - mr, h - mt - mb

        # Title
        painter.setPen(QColor(Colors.TEXT_PRIMARY))
        painter.setFont(QFont(Fonts.FAMILY, 10, QFont.Weight.DemiBold))
        painter.drawText(ml, 18, self.title)

        if not self.data or cw <= 0 or ch <= 0:
            painter.end()
            return

        max_val = max(self.data) if max(self.data) > 0 else 100
        n = len(self.data)
        bar_w = min(cw / n * 0.6, 40)
        gap = cw / n

        # Grid
        painter.setPen(QPen(QColor(Colors.BORDER), 1))
        for i in range(5):
            y = mt + int(ch * i / 4)
            painter.drawLine(ml, y, w - mr, y)

        for i, val in enumerate(self.data):
            x = ml + gap * i + (gap - bar_w) / 2
            bar_h = ch * min(val / max_val, 1.0)
            y = mt + ch - bar_h

            # Bar with gradient
            bar_grad = QLinearGradient(x, y, x, mt + ch)
            bar_grad.setColorAt(0, QColor(self.color))
            bc = QColor(self.color)
            bc.setAlpha(100)
            bar_grad.setColorAt(1, bc)
            painter.setBrush(QBrush(bar_grad))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(QRectF(x, y, bar_w, bar_h), 4, 4)

            # Label
            if i < len(self.bar_labels):
                painter.setPen(QColor(Colors.TEXT_MUTED))
                painter.setFont(QFont(Fonts.FAMILY, 7))
                painter.drawText(QRectF(x - 5, mt + ch + 4, bar_w + 10, 20),
                                Qt.AlignmentFlag.AlignCenter, self.bar_labels[i])

        painter.end()


class WeeklyHeatmap(QWidget):
    """Weekly activity heatmap"""

    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self.title = title
        self.data = {}  # {(day, hour): value}
        self.setMinimumHeight(140)

    def set_data(self, data):
        self.data = data
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        ml, mt_offset = 50, 30
        cell_w, cell_h = (self.width() - ml - 10) / 24, 14
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

        # Title
        painter.setPen(QColor(Colors.TEXT_PRIMARY))
        painter.setFont(QFont(Fonts.FAMILY, 10, QFont.Weight.DemiBold))
        painter.drawText(ml, 18, self.title)

        # Hour labels
        painter.setPen(QColor(Colors.TEXT_MUTED))
        painter.setFont(QFont(Fonts.FAMILY, 6))
        for h in range(0, 24, 3):
            x = ml + cell_w * h
            painter.drawText(int(x), mt_offset - 4, f"{h:02d}")

        max_val = max(self.data.values()) if self.data else 1

        for d_idx, day in enumerate(days):
            y = mt_offset + d_idx * (cell_h + 2)
            painter.setPen(QColor(Colors.TEXT_MUTED))
            painter.setFont(QFont(Fonts.FAMILY, 7))
            painter.drawText(4, int(y + cell_h - 2), day)

            for h in range(24):
                x = ml + cell_w * h
                val = self.data.get((d_idx, h), 0)
                intensity = val / max_val if max_val > 0 else 0

                c = QColor(Colors.ACCENT)
                c.setAlpha(int(20 + intensity * 180))
                painter.setBrush(QBrush(c))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(QRectF(x, y, cell_w - 1, cell_h), 2, 2)

        painter.end()


class AnalyticsChartsWidget(QWidget):
    """Dashboard of custom-painted charts"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cpu_history = deque(maxlen=60)
        self.mem_history = deque(maxlen=60)
        self.bat_history = deque(maxlen=60)
        self.time_labels = deque(maxlen=60)
        self.init_ui()
        self.start_updates()

    def init_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(SCROLLBAR_STYLE)

        content = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header
        header = QLabel("Analytics Dashboard")
        header.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_3XL, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
        layout.addWidget(header)

        subtitle = QLabel("Real-time system metrics and usage patterns")
        subtitle.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_MD))
        subtitle.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
        layout.addWidget(subtitle)

        # Charts grid
        grid = QGridLayout()
        grid.setSpacing(14)

        # CPU chart
        cpu_card = ModernCard()
        cpu_layout = QVBoxLayout(cpu_card)
        cpu_layout.setContentsMargins(12, 8, 12, 8)
        self.cpu_chart = LineChart("CPU Usage (%)", Colors.CHART_1)
        cpu_layout.addWidget(self.cpu_chart)
        grid.addWidget(cpu_card, 0, 0)

        # Memory chart
        mem_card = ModernCard()
        mem_layout = QVBoxLayout(mem_card)
        mem_layout.setContentsMargins(12, 8, 12, 8)
        self.mem_chart = LineChart("Memory Usage (%)", Colors.CHART_2)
        mem_layout.addWidget(self.mem_chart)
        grid.addWidget(mem_card, 0, 1)

        # Battery chart
        bat_card = ModernCard()
        bat_layout = QVBoxLayout(bat_card)
        bat_layout.setContentsMargins(12, 8, 12, 8)
        self.bat_chart = LineChart("Battery Level (%)", Colors.CHART_3)
        bat_layout.addWidget(self.bat_chart)
        grid.addWidget(bat_card, 1, 0)

        # Process bar chart
        proc_card = ModernCard()
        proc_layout = QVBoxLayout(proc_card)
        proc_layout.setContentsMargins(12, 8, 12, 8)
        self.proc_chart = BarChart("Top Processes (CPU %)", Colors.CHART_4)
        proc_layout.addWidget(self.proc_chart)
        grid.addWidget(proc_card, 1, 1)

        layout.addLayout(grid)

        # Heatmap
        heat_card = ModernCard()
        heat_layout = QVBoxLayout(heat_card)
        heat_layout.setContentsMargins(12, 8, 12, 8)
        self.heatmap = WeeklyHeatmap("Weekly Usage Pattern")
        heat_layout.addWidget(self.heatmap)
        layout.addWidget(heat_card)

        # Generate demo heatmap data
        import random
        heatmap_data = {}
        for d in range(7):
            for h in range(24):
                if 9 <= h <= 17:
                    heatmap_data[(d, h)] = random.randint(40, 100)
                elif 7 <= h <= 22:
                    heatmap_data[(d, h)] = random.randint(10, 50)
                else:
                    heatmap_data[(d, h)] = random.randint(0, 15)
        self.heatmap.set_data(heatmap_data)

        layout.addStretch()
        content.setLayout(layout)
        scroll.setWidget(content)

        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.setLayout(outer)

    def start_updates(self):
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._collect_data)
        self.update_timer.start(3000)
        self._collect_data()

    def stop_updates(self):
        if hasattr(self, 'update_timer') and self.update_timer.isActive():
            self.update_timer.stop()

    def _collect_data(self):
        try:
            now = datetime.now().strftime("%H:%M")
            self.time_labels.append(now)

            cpu = psutil.cpu_percent()
            mem = psutil.virtual_memory().percent
            self.cpu_history.append(cpu)
            self.mem_history.append(mem)

            bat = psutil.sensors_battery()
            self.bat_history.append(bat.percent if bat else 0)

            labels = list(self.time_labels)
            self.cpu_chart.set_data(list(self.cpu_history), labels)
            self.mem_chart.set_data(list(self.mem_history), labels)
            self.bat_chart.set_data(list(self.bat_history), labels)

            # Top processes
            procs = []
            for p in psutil.process_iter(['name', 'cpu_percent']):
                try:
                    pc = p.info.get('cpu_percent', 0)
                    if pc and pc > 0.5:
                        procs.append((p.info['name'][:12], pc))
                except Exception:
                    pass
            procs.sort(key=lambda x: x[1], reverse=True)
            top = procs[:8]
            if top:
                self.proc_chart.set_data(
                    [p[1] for p in top],
                    [p[0] for p in top]
                )
        except Exception as e:
            logger.error(f"Analytics data collection error: {e}")
