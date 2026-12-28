"""
Analytics Charts Widget - Custom-painted charts for battery & system data
"""

import logging
import math
from collections import deque
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QGridLayout,
)
from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF
from PyQt6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QBrush,
    QFont,
    QPainterPath,
    QLinearGradient,
)
import psutil

from ui.custom_widgets import ModernCard
from ui.theme import Colors, Fonts, SCROLLBAR_STYLE, TABLE_STYLE

logger = logging.getLogger(__name__)


class LineChart(QWidget):
    """Percent series or observed/forecast rates with a shared zero baseline."""

    def __init__(self, title="", color=Colors.ACCENT, parent=None, rates=False):
        super().__init__(parent)
        self.title, self.color, self.rates = title, color, rates
        self.data, self.labels, self.forecasts = [], [], []
        self.cursor = None
        self.source = ([], [], [])
        self.offset = 0
        self.setToolTip("Ctrl + wheel to zoom · Shift + wheel to pan · Home to reset")
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(title)
        self.setMinimumSize(245, 190)
        if rates:
            self.setFixedHeight(200)

    def set_data(self, data, labels=None, forecasts=None):
        self.source = list(data), list(labels or []), list(forecasts or [])
        self.windowed(0, len(data))

    def windowed(self, start, size):
        self.offset = max(0, min(start, len(self.source[0]) - size))
        self.data, self.labels, self.forecasts = [
            items[self.offset : self.offset + size] for items in self.source
        ]
        self.cursor = None
        self.setAccessibleDescription(
            " | ".join(self.describe(i) for i in range(len(self.data))) or "No data"
        )
        self.update()

    def describe(self, i):
        label = self.labels[i] if i < len(self.labels) else str(i + 1)
        value = self.data[i]
        if value is None:
            return f"{label}   No reading"
        unit = " pts/h" if self.rates else "%"
        detail = f"{label}   {value:.1f}{unit}"
        if i < len(self.forecasts) and self.forecasts[i] is not None:
            detail += f"   forecast {self.forecasts[i]:.1f}"
        return detail

    def mouseMoveEvent(self, event):
        if self.data:
            ratio = (event.position().x() - 46) / max(1, self.width() - 62)
            self.cursor = round(max(0, min(1, ratio)) * (len(self.data) - 1))
            self.update()

    def leaveEvent(self, event):
        self.cursor = None
        self.update()

    def wheelEvent(self, event):
        mods = event.modifiers()
        direction = 1 if event.angleDelta().y() > 0 else -1
        n = len(self.data)
        total = len(self.source[0])
        if total and mods & Qt.KeyboardModifier.ControlModifier:
            size = min(total, max(3, round(n * (0.65 if direction > 0 else 1.5))))
            center = self.cursor if self.cursor is not None else n // 2
            self.windowed(self.offset + center - size // 2, size)
        elif total and mods & Qt.KeyboardModifier.ShiftModifier:
            self.windowed(self.offset - direction * max(1, n // 4), n)
        else:
            event.ignore()
            return
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Home:
            self.windowed(0, len(self.source[0]))
            return
        if self.data and event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            i = len(self.data) - 1 if self.cursor is None else self.cursor
            self.cursor = min(
                len(self.data) - 1,
                max(0, i + (1 if event.key() == Qt.Key.Key_Right else -1)),
            )
            self.update()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        painter.setPen(QColor(Colors.TEXT_PRIMARY))
        painter.setFont(QFont(Fonts.FAMILY, 10, QFont.Weight.DemiBold))
        painter.drawText(10, 18, self.title)
        if self.hasFocus():
            painter.drawRect(self.rect().adjusted(1, 1, -2, -2))
        if not self.data:
            painter.setPen(QColor(Colors.TEXT_MUTED))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                (
                    "Waiting for unplugged history"
                    if self.rates
                    else "Waiting for a sample"
                ),
            )
            painter.end()
            return
        i = self.cursor if self.cursor is not None else len(self.data) - 1
        painter.setFont(QFont(Fonts.FAMILY, 9))
        painter.setPen(QColor(self.color))
        painter.drawText(10, 39, self.describe(i))
        maximum = 100
        if self.rates:
            peak = max(self.data + [v for v in self.forecasts if v is not None])
            maximum = max(4, 4 * math.ceil(peak / 4))
        left, top, right, bottom = 46, 54, w - 16, h - 26
        for tick in range(5):
            y = round(bottom - tick * (bottom - top) / 4)
            painter.setPen(QColor(Colors.BORDER))
            painter.drawLine(left, y, right, y)
            painter.setPen(QColor(Colors.TEXT_MUTED))
            painter.drawText(
                4, y + 4, f"{maximum * tick / 4:.0f}" + ("" if self.rates else "%")
            )

        def point(index, value):
            return QPointF(
                left + (right - left) * index / max(1, len(self.data) - 1),
                bottom - (bottom - top) * value / maximum,
            )

        points = [point(j, v if v is not None else 0) for j, v in enumerate(self.data)]
        if len(points) > 1:
            path = QPainterPath()
            for j, pos in enumerate(points):
                if self.data[j] is None:
                    continue
                if j == 0 or self.data[j - 1] is None:
                    path.moveTo(pos)
                else:
                    path.lineTo(pos)
                painter.setPen(QPen(QColor(self.color), 2))
                painter.drawEllipse(pos, 1, 1)
            area = QPainterPath(path)
            area.lineTo(right, bottom)
            area.lineTo(left, bottom)
            gradient = QLinearGradient(0, top, 0, bottom)
            shade = QColor(self.color)
            shade.setAlpha(85)
            gradient.setColorAt(0, shade)
            shade.setAlpha(5)
            gradient.setColorAt(1, shade)
            if None not in self.data:
                painter.fillPath(area, QBrush(gradient))
            painter.setPen(QPen(QColor(self.color), 2))
            painter.drawPath(path)
        previous = None
        for j, forecast in enumerate(self.forecasts):
            if forecast is None:
                previous = None
                continue
            pos = point(j, forecast)
            painter.setPen(QPen(QColor("#ffbf69"), 2, Qt.PenStyle.DashLine))
            if previous is not None:
                painter.drawLine(previous, pos)
            painter.drawEllipse(pos, 2, 2)
            previous = pos
        painter.setPen(QPen(QColor("#94a3b8"), 1, Qt.PenStyle.DotLine))
        painter.drawLine(points[i], QPointF(points[i].x(), bottom))
        painter.setBrush(QColor(self.color))
        painter.setPen(QColor("#ffffff"))
        if self.data[i] is not None:
            painter.drawEllipse(points[i], 4, 4)
        painter.setPen(QColor(Colors.TEXT_MUTED))
        if self.labels:
            for j in sorted({0, (len(points) - 1) // 2, len(points) - 1}):
                if j < len(self.labels):
                    painter.drawText(
                        min(w - 76, int(points[j].x()) - 25), h - 5, self.labels[j]
                    )
        painter.end()


class BarChart(QWidget):
    """Horizontal bars keep long process names readable."""

    def __init__(self, title="", color=Colors.ACCENT, parent=None):
        super().__init__(parent)
        self.title, self.color = title, color
        self.data, self.bar_labels = [], []
        self.setAccessibleName(title)
        self.setMinimumSize(230, 220)

    def set_data(self, data, labels):
        self.data, self.bar_labels = list(data), list(labels)
        self.setAccessibleDescription(
            ", ".join(f"{name} {v:.2f}%" for name, v in zip(labels, data))
        )
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setFont(QFont(Fonts.FAMILY, 10, QFont.Weight.DemiBold))
        painter.setPen(QColor(Colors.TEXT_PRIMARY))
        painter.drawText(10, 18, self.title)
        painter.setFont(QFont(Fonts.FAMILY, 9))
        if not self.data:
            painter.drawText(
                self.rect(), Qt.AlignmentFlag.AlignCenter, "No active processes sampled"
            )
        left = int(self.width() * 0.4)
        width = self.width() - left - 64
        peak = max(1, math.ceil(max(self.data, default=0)))
        painter.setPen(QColor(Colors.TEXT_MUTED))
        painter.drawText(10, 36, f"Active processes · scale 0–{peak}% of machine")
        for i, (name, value) in enumerate(zip(self.bar_labels, self.data)):
            y = 47 + i * 21
            painter.setPen(QColor(Colors.TEXT_PRIMARY))
            painter.drawText(
                9,
                y + 10,
                painter.fontMetrics().elidedText(
                    name, Qt.TextElideMode.ElideMiddle, left - 14
                ),
            )
            painter.drawText(left + width + 7, y + 10, f"{value:.1f}%")
            painter.fillRect(left, y + 2, width, 8, QColor(Colors.BORDER))
            painter.fillRect(
                QRectF(left, y + 2, width * value / peak, 8), QColor(self.color)
            )
        painter.end()


class WeeklyHeatmap(QWidget):
    """Weekly activity heatmap"""

    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self.title = title
        self.data = {}  # {(day, hour): value}
        self.setMinimumHeight(170)

    def set_data(self, data):
        self.data = data
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        ml, mt_offset = 50, 48
        cell_w, cell_h = (self.width() - ml - 10) / 24, 14
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

        # Title
        painter.setPen(QColor(Colors.TEXT_PRIMARY))
        painter.setFont(QFont(Fonts.FAMILY, 10, QFont.Weight.DemiBold))
        painter.drawText(ml, 18, self.title)

        if not self.data:
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "No recorded battery readings this week",
            )
            painter.end()
            return
        # Hour labels
        painter.setPen(QColor(Colors.TEXT_MUTED))
        painter.setFont(QFont(Fonts.FAMILY, 8))
        for h in range(0, 24, 3):
            x = ml + cell_w * h
            painter.drawText(int(x), mt_offset - 4, f"{h:02d}")

        max_val = 100

        for d_idx, day in enumerate(days):
            y = mt_offset + d_idx * (cell_h + 2)
            painter.setPen(QColor(Colors.TEXT_MUTED))
            painter.setFont(QFont(Fonts.FAMILY, 9))
            painter.drawText(4, int(y + cell_h - 2), day)

            for h in range(24):
                x = ml + cell_w * h
                val = self.data.get((d_idx, h), 0)
                intensity = val / max_val if max_val > 0 else 0

                c = QColor(Colors.ACCENT)
                c.setAlpha(int(45 + intensity * 210) if (d_idx, h) in self.data else 0)
                if (d_idx, h) not in self.data:
                    c = QColor(Colors.BORDER)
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
        self.bat_times = deque(maxlen=60)
        self.last_battery = None
        self.time_labels = deque(maxlen=60)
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

        subtitle = QLabel(
            "Battery uses sensor timestamps. Pause to zoom with Ctrl + wheel or pan with Shift + wheel."
        )
        subtitle.setWordWrap(True)
        subtitle.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_MD))
        subtitle.setStyleSheet(
            f"color: {Colors.TEXT_SECONDARY}; background: transparent;"
        )
        layout.addWidget(subtitle)

        from PyQt6.QtWidgets import QComboBox, QPushButton

        controls = QHBoxLayout()
        self.range_selector = QComboBox()
        self.range_selector.setAccessibleName("Chart range")
        for count in (60, 30, 10):
            self.range_selector.addItem(f"Last {count} samples", count)
        self.range_selector.currentIndexChanged.connect(self.redraw)
        controls.addWidget(self.range_selector)
        self.pause = QPushButton("Pause graphs")
        self.pause.setCheckable(True)
        self.pause.toggled.connect(self.toggle_pause)
        controls.addWidget(self.pause)
        export = QPushButton("Save CSV")
        export.clicked.connect(self.export_samples)
        controls.addWidget(export)
        controls.addStretch()
        self.last_sample = QLabel("Waiting for data")
        controls.addWidget(self.last_sample)
        for control in (self.range_selector, self.pause):
            control.setMinimumHeight(34)
        layout.addLayout(controls)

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
        self.heatmap = WeeklyHeatmap("7-day battery · gray = no data · cyan = 0–100%")
        heat_layout.addWidget(self.heatmap)
        layout.addWidget(heat_card)

        from PyQt6.QtWidgets import QTableWidget

        self.samples = QTableWidget(0, 4)
        self.samples.setStyleSheet(TABLE_STYLE)
        self.samples.setAccessibleName("Recent measurements")
        self.samples.setHorizontalHeaderLabels(
            ["Local time", "CPU %", "RAM %", "Battery %"]
        )
        self.samples.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.samples.setMinimumHeight(160)
        self.samples.setColumnWidth(3, 180)
        layout.addWidget(self.samples)
        self.heatmap.set_data({})
        layout.addStretch()
        content.setLayout(layout)
        scroll.setWidget(content)

        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.setLayout(outer)

    def record_battery(self, info):
        now = datetime.fromisoformat(info["timestamp"]) if info else datetime.now()
        if self.last_battery == now or (
            not info and (not self.bat_history or self.bat_history[-1] is None)
        ):
            return
        if (
            info
            and self.last_battery
            and (now - self.last_battery).total_seconds() > 600
            and self.bat_history
            and self.bat_history[-1] is not None
        ):
            self.bat_history.append(None)
            self.bat_times.append("Gap")
        self.last_battery = now
        self.bat_times.append(now.strftime("%H:%M:%S"))
        self.bat_history.append(info["percent"] if info else None)
        if not self.pause.isChecked():
            self.redraw()

    def export_samples(self):
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        import io, csv
        from operations import atomic_text

        name, _ = QFileDialog.getSaveFileName(
            self, "Chart data", "samples.csv", "CSV (*.csv)"
        )
        if not name:
            return
        buf = io.StringIO(newline="")
        out = csv.writer(buf)
        out.writerow(["series", "local_time", "percent"])
        for chart in (self.cpu_chart, self.mem_chart, self.bat_chart):
            out.writerows((chart.title, t, v) for t, v in zip(chart.labels, chart.data))
        try:
            atomic_text(name, buf.getvalue(), "utf-8-sig")
        except OSError as error:
            QMessageBox.warning(self, "Export failed", str(error))

    def redraw(self):
        count = self.range_selector.currentData()
        for chart, series in (
            (self.cpu_chart, self.cpu_history),
            (self.mem_chart, self.mem_history),
            (self.bat_chart, self.bat_history),
        ):
            values = list(series)[-count:]
            chart.set_data(
                values,
                (
                    list(
                        self.bat_times if chart is self.bat_chart else self.time_labels
                    )[-len(values) :]
                    if values
                    else []
                ),
            )

    def toggle_pause(self, paused):
        self.pause.setText("Resume graphs" if paused else "Pause graphs")
        if paused:
            self.stop_updates()
        else:
            self.start_updates()

    def start_updates(self):
        if self.pause.isChecked():
            return
        if not hasattr(self, "update_timer"):
            self.update_timer = QTimer(self)
            self.update_timer.timeout.connect(self._collect_data)
        from config import config
        self.update_timer.start(max(2,config.get("ui","refresh_interval",default=3))*1000)
        self._collect_data()

    def stop_updates(self):
        if hasattr(self, "update_timer") and self.update_timer.isActive():
            self.update_timer.stop()

    def _collect_data(self):
        try:
            self.time_labels.append(datetime.now().strftime("%H:%M:%S"))

            cpu = psutil.cpu_percent()
            mem = psutil.virtual_memory().percent
            self.cpu_history.append(cpu)
            self.mem_history.append(mem)

            percent = self.bat_history[-1] if self.bat_history else None
            if percent is not None:
                percent = f"{percent}% at {self.bat_times[-1]}"

            from PyQt6.QtWidgets import QTableWidgetItem

            self.samples.insertRow(0)
            for col, value in enumerate(
                (datetime.now().strftime("%H:%M:%S"), cpu, mem, percent)
            ):
                self.samples.setItem(
                    0,
                    col,
                    QTableWidgetItem(
                        str(value) if value is not None else "Unavailable"
                    ),
                )
            if self.samples.rowCount() > 60:
                self.samples.removeRow(60)
            self.last_sample.setText(f"Updated {self.time_labels[-1]} · local time")
            self.redraw()

            if not getattr(self, "pending", False):
                from utils.thread_pool import thread_pool
                from ui.power_monitor_widget import PowerMonitorWidget

                self.pending = True

                def read_after_paint():
                    if not self.isVisible() or self.pause.isChecked():
                        self.pending = False
                        return
                    thread_pool.run_async(
                        PowerMonitorWidget.read_processes,
                        on_result=self.show_processes,
                        on_complete=lambda: setattr(self, "pending", False),
                    )

                QTimer.singleShot(120, read_after_paint)
        except Exception as e:
            logger.error(f"Analytics data collection error: {e}")

    def show_processes(self, processes):
        if self.pause.isChecked():
            return
        top = processes[:8]
        self.proc_chart.set_data(
            [p["cpu_percent"] for p in top], [p["name"] for p in top]
        )
