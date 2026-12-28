"""
Temperature Monitor Widget - Live thermal monitoring with safety alerts
"""
import logging
from collections import deque
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QScrollArea
)
from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont,
    QPainterPath
)
import psutil

from ui.custom_widgets import ModernCard
from ui.theme import Colors, Fonts, SCROLLBAR_STYLE

logger = logging.getLogger(__name__)


class TemperatureGauge(QWidget):
    """Animated circular temperature gauge with color zones"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.temperature = 0
        self.max_temp = 100
        self.setMinimumSize(200, 200)

    def set_temperature(self, temp):
        self.temperature = temp
        self.update()

    def _temp_color(self, temp):
        if temp < 35:
            return QColor(Colors.SUCCESS)
        elif temp < 50:
            return QColor(Colors.ACCENT)
        elif temp < 70:
            return QColor(Colors.WARNING)
        elif temp < 85:
            return QColor("#ff6b35")
        else:
            return QColor(Colors.ERROR)

    def _temp_zone(self, temp):
        if temp < 35: return "COOL"
        elif temp < 50: return "NORMAL"
        elif temp < 70: return "WARM"
        elif temp < 85: return "HOT"
        else: return "CRITICAL"

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        size = min(self.width(), self.height())
        cx, cy = self.width() / 2, self.height() / 2
        radius = size * 0.38

        # Background ring
        painter.setPen(QPen(QColor(Colors.BORDER), 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(
            QRectF(cx - radius, cy - radius, radius * 2, radius * 2),
            -225 * 16, 270 * 16
        )

        # Temperature arc
        pct = min(self.temperature / self.max_temp, 1.0)
        arc_angle = int(270 * pct)
        color = self._temp_color(self.temperature)
        painter.setPen(QPen(color, 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(
            QRectF(cx - radius, cy - radius, radius * 2, radius * 2),
            225 * 16, -arc_angle * 16
        )

        # Glow
        glow = QColor(color)
        glow.setAlpha(25)
        painter.setPen(QPen(glow, 18, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(
            QRectF(cx - radius, cy - radius, radius * 2, radius * 2),
            225 * 16, -arc_angle * 16
        )

        # Temperature text
        painter.setPen(color)
        painter.setFont(QFont(Fonts.FAMILY, 28, QFont.Weight.Bold))
        painter.drawText(
            QRectF(cx - radius, cy - 22, radius * 2, 44),
            Qt.AlignmentFlag.AlignCenter, f"{self.temperature:.0f}°C"
        )

        # Zone label
        painter.setFont(QFont(Fonts.FAMILY, 9, QFont.Weight.Bold))
        painter.drawText(
            QRectF(cx - radius, cy + 22, radius * 2, 20),
            Qt.AlignmentFlag.AlignCenter, self._temp_zone(self.temperature)
        )

        painter.end()


class TempHistoryChart(QWidget):
    """Temperature history line chart"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = []
        self.labels = []
        self.setMinimumHeight(150)

    def set_data(self, data, labels):
        self.data = list(data)
        self.labels = list(labels)
        self.update()

    def paintEvent(self, event):
        if not self.data:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        ml, mr, mt, mb = 36, 12, 8, 22
        cw, ch = w - ml - mr, h - mt - mb

        # Grid lines
        painter.setPen(QPen(QColor(Colors.BORDER), 1))
        for i in range(5):
            y = mt + int(ch * i / 4)
            painter.drawLine(ml, y, w - mr, y)
            painter.setPen(QColor(Colors.TEXT_MUTED))
            painter.setFont(QFont(Fonts.FAMILY, 7))
            painter.drawText(2, y + 4, f"{100 - 25 * i}°")
            painter.setPen(QPen(QColor(Colors.BORDER), 1))

        # Zone backgrounds
        for lo, hi, color_hex, alpha in [
            (0, 35, Colors.SUCCESS, 12), (35, 50, Colors.ACCENT, 12),
            (50, 70, Colors.WARNING, 12), (70, 100, Colors.ERROR, 12),
        ]:
            y1 = mt + ch * (1 - hi / 100)
            y2 = mt + ch * (1 - lo / 100)
            c = QColor(color_hex)
            c.setAlpha(alpha)
            painter.fillRect(QRectF(ml, y1, cw, y2 - y1), c)

        # Line
        n = len(self.data)
        if n >= 2:
            points = []
            for i, val in enumerate(self.data):
                x = ml + cw * i / max(n - 1, 1)
                y = mt + ch * (1 - min(max(val, 0), 100) / 100)
                points.append(QPointF(x, y))

            # Fill
            fill_path = QPainterPath()
            fill_path.moveTo(points[0].x(), mt + ch)
            for p in points:
                fill_path.lineTo(p)
            fill_path.lineTo(points[-1].x(), mt + ch)
            fill_path.closeSubpath()

            current_temp = self.data[-1]
            fill_hex = Colors.ACCENT if current_temp < 50 else (Colors.WARNING if current_temp < 70 else Colors.ERROR)
            fc = QColor(fill_hex)
            fc.setAlpha(25)
            painter.setBrush(QBrush(fc))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPath(fill_path)

            line_c = QColor(fill_hex)
            painter.setPen(QPen(line_c, 2))
            for i in range(len(points) - 1):
                painter.drawLine(points[i], points[i + 1])

        # X labels
        if self.labels and n > 1:
            painter.setPen(QColor(Colors.TEXT_MUTED))
            painter.setFont(QFont(Fonts.FAMILY, 7))
            step = max(1, len(self.labels) // 8)
            for i in range(0, len(self.labels), step):
                if i < n:
                    x = ml + cw * i / max(n - 1, 1)
                    painter.drawText(int(x) - 10, h - 4, self.labels[i])

        painter.end()


class TemperatureWidget(QWidget):
    """Dedicated temperature monitoring page"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.temp_history = deque(maxlen=200)
        self.time_labels = deque(maxlen=200)
        self.current_temp = 0
        self.init_ui()


    def init_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet(SCROLLBAR_STYLE)

        content = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header

        subtitle = QLabel("CPU sensor readings · Temperature alone cannot confirm throttling.")
        subtitle.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_MD))
        subtitle.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
        layout.addWidget(subtitle)

        # Top row: Gauge + Stats
        top_row = QHBoxLayout()
        top_row.setSpacing(16)

        gauge_card = ModernCard()
        gauge_layout = QVBoxLayout(gauge_card)
        gauge_layout.setContentsMargins(20, 20, 20, 20)
        gauge_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.gauge = TemperatureGauge()
        self.gauge.hide()
        gauge_layout.addWidget(self.gauge, alignment=Qt.AlignmentFlag.AlignCenter)
        self.gauge_card = gauge_card
        top_row.addWidget(gauge_card)

        stats_card = ModernCard()
        stats_layout = QVBoxLayout(stats_card)
        stats_layout.setContentsMargins(20, 18, 20, 18)
        stats_layout.setSpacing(14)

        stats_title = QLabel("Thermal Statistics")
        stats_title.setFont(QFont(Fonts.FAMILY, 13, QFont.Weight.DemiBold))
        stats_title.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
        stats_layout.addWidget(stats_title)

        self.temp_stats = {}
        for key, label, default in [
            ("current", "Current Temperature", "--"),
            ("avg", "Average (Session)", "--"),
            ("min", "Minimum", "--"),
            ("max", "Maximum", "--"),
            ("throttle", "Thermal Throttling", "Unknown"),
            ("zone", "Current Zone", "--"),
        ]:
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM))
            lbl.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
            row.addWidget(lbl)
            row.addStretch()
            val = QLabel(default)
            val.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM, QFont.Weight.Bold))
            val.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
            row.addWidget(val)
            self.temp_stats[key] = val
            stats_layout.addLayout(row)

        stats_layout.addStretch()
        top_row.addWidget(stats_card)
        layout.addLayout(top_row)

        # History chart
        chart_card = ModernCard()
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(16, 16, 16, 12)

        chart_title = QLabel("Temperature History")
        chart_title.setFont(QFont(Fonts.FAMILY, 13, QFont.Weight.DemiBold))
        chart_title.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
        chart_layout.addWidget(chart_title)

        self.temp_chart = TempHistoryChart()
        self.temp_chart.hide()
        chart_layout.addWidget(self.temp_chart)
        self.chart_card = chart_card
        layout.addWidget(chart_card)

        # Tips card
        tips_card = ModernCard()
        tips_layout = QVBoxLayout(tips_card)
        tips_layout.setContentsMargins(20, 16, 20, 16)

        tips_title = QLabel("Cooling Recommendations")
        tips_title.setFont(QFont(Fonts.FAMILY, 13, QFont.Weight.DemiBold))
        tips_title.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
        tips_layout.addWidget(tips_title)

        self.tips_label = QLabel("Collecting data...")
        self.tips_label.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM))
        self.tips_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
        self.tips_label.setWordWrap(True)
        tips_layout.addWidget(self.tips_label)
        layout.addWidget(tips_card)

        layout.addStretch()
        content.setLayout(layout)
        scroll.setWidget(content)

        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.setLayout(outer)

    def start_updates(self):
        if not hasattr(self, "update_timer"):
            self.update_timer = QTimer(self)
            self.update_timer.timeout.connect(self._update_data)
        from config import config
        self.update_timer.start(max(2,config.get("ui","refresh_interval",default=3))*1000)
        self._update_data()

    def stop_updates(self):
        if hasattr(self, 'update_timer') and self.update_timer.isActive():
            self.update_timer.stop()

    def _get_cpu_temp(self):
        try:
            self.sensor_status = "No supported CPU temperature sensor"
            temps = psutil.sensors_temperatures()
            if temps:
                for name in ['coretemp', 'k10temp', 'zenpower']:
                    if name in temps and temps[name]:
                        return temps[name][0].current
        except AttributeError:
            self.sensor_status = "Temperature interface unsupported"
        except (PermissionError, psutil.AccessDenied):
            self.sensor_status = "Permission denied reading CPU temperature"
        except Exception:
            self.sensor_status = "Sensor query failed. Retrying on the next update."
            logger.exception("CPU sensor query failed")
        return None

    def _update_data(self):
        try:
            if getattr(self, "pending", False):
                return
            from utils.thread_pool import thread_pool
            self.pending = True
            thread_pool.run_async(self._get_cpu_temp, on_result=self.show_temperature,
                                  on_complete=lambda: setattr(self, "pending", False))
        except Exception:
            self.pending = False
            logger.exception("Temperature sampling failed")

    def show_temperature(self, temp):
        try:
            self.gauge_card.setVisible(temp is not None)
            self.chart_card.setVisible(temp is not None)
            self.gauge.setVisible(temp is not None)
            if temp is None:
                self.temp_stats["current"].setText("N/A")
                self.temp_chart.setVisible(False)
                self.temp_stats["zone"].setText("Unknown")
                self.tips_label.setText(getattr(self, "sensor_status", "CPU sensor unavailable"))
                return
            self.temp_chart.setVisible(True)
            self.current_temp = temp
            self.temp_history.append(temp)
            self.time_labels.append(datetime.now().strftime("%H:%M"))

            self.gauge.set_temperature(temp)
            self.temp_chart.set_data(list(self.temp_history), list(self.time_labels))

            hist = list(self.temp_history)
            self.temp_stats["current"].setText(f"{temp:.1f}°C")
            self.temp_stats["current"].setStyleSheet(
                f"color: {self.gauge._temp_color(temp).name()}; background: transparent;"
            )
            if hist:
                self.temp_stats["avg"].setText(f"{sum(hist)/len(hist):.1f}°C")
                self.temp_stats["min"].setText(f"{min(hist):.1f}°C")
                self.temp_stats["max"].setText(f"{max(hist):.1f}°C")

            self.temp_stats["throttle"].setText("Unknown")
            self.temp_stats["zone"].setText(self.gauge._temp_zone(temp))
            self._update_tips(temp)
        except Exception as e:
            logger.error(f"Temperature update error: {e}")

    def _update_tips(self, temp):
        tips = []
        if temp > 85:
            tips += ["High CPU temperature. Throttling is unconfirmed.", "  Close heavy applications immediately."]
        elif temp > 70:
            tips += ["Temperature is elevated.", "  Consider closing resource-intensive apps."]
        elif temp > 50:
            tips.append("Warm but normal under load. Ensure good airflow.")
        else:
            tips.append("Temperature is optimal. Cool temps extend battery life.")
        self.tips_label.setText("\n".join(tips))
