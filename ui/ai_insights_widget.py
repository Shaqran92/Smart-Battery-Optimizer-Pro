# UI Widget - AI Dashboard (Enhanced)
# Redesigned with advanced analytics cards, trend visualization,
# usage heatmap, power hungry apps, and prediction accuracy

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QFrame, QProgressBar, QGridLayout, QPushButton,
    QScrollArea, QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QPainter, QPen, QBrush, QLinearGradient

import logging

logger = logging.getLogger(__name__)


class MiniBarChart(QWidget):
    """Small horizontal bar chart for score components"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = []  # [(label, value, max_value, color)]
        self.setMinimumHeight(100)
    
    def set_data(self, data):
        self._data = data
        self.update()
    
    def paintEvent(self, event):
        if not self._data:
            painter = QPainter(self)
            painter.setPen(QColor("#b9c9dc"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Not enough samples for a score")
            painter.end()
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w = self.width()
        bar_height = 16
        spacing = 8
        label_width = 80
        y = 5
        
        for label, value, max_val, color in self._data:
            # Label
            painter.setPen(QPen(QColor("#94a3b8")))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(0, y, label_width, bar_height, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)
            
            # Background bar
            bar_x = label_width + 5
            bar_w = w - bar_x - 45
            painter.setBrush(QBrush(QColor("#1e293b")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(bar_x, y + 2, int(bar_w), bar_height - 4, 4, 4)
            
            # Filled bar
            fill_w = int((value / max(max_val, 1)) * bar_w)
            gradient = QLinearGradient(bar_x, 0, bar_x + fill_w, 0)
            gradient.setColorAt(0, QColor(color))
            gradient.setColorAt(1, QColor(color).darker(120))
            painter.setBrush(QBrush(gradient))
            painter.drawRoundedRect(bar_x, y + 2, fill_w, bar_height - 4, 4, 4)
            
            # Value text
            painter.setPen(QPen(QColor("#ffffff")))
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.drawText(int(bar_x + bar_w + 5), y, 40, bar_height, 
                           Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, 
                           f"{value:.0f}/{max_val:.0f}")
            
            y += bar_height + spacing
        
        self.setMinimumHeight(y + 5)
        painter.end()


class HeatmapWidget(QWidget):
    """24-hour usage intensity heatmap"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = {}  # hour -> intensity (0-100)
        self.setMinimumHeight(80)
        self.setToolTip("24-hour usage intensity heatmap")
    
    def set_data(self, heatmap_data):
        self._data = heatmap_data
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w = self.width()
        h = self.height()
        cell_w = max(1, (w - 40) // 24)
        cell_h = 30
        start_x = 20
        start_y = 20
        
        # Title
        painter.setPen(QPen(QColor("#94a3b8")))
        painter.setFont(QFont("Segoe UI", 7))
        
        for hour in range(24):
            x = start_x + hour * cell_w
            intensity = 0
            if hour in self._data:
                intensity = self._data[hour].get("intensity", 0)
            
            # Color based on intensity
            if intensity < 20:
                color = QColor("#1a2332")
            elif intensity < 40:
                color = QColor("#1e3a5f")
            elif intensity < 60:
                color = QColor("#0077b6")
            elif intensity < 80:
                color = QColor("#00b4d8")
            else:
                color = QColor("#00b4d8")
            
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(int(x), start_y, max(1, cell_w - 2), cell_h, 3, 3)
            
            # Hour labels (every 3 hours)
            if hour % 3 == 0:
                painter.setPen(QPen(QColor("#94a3b8")))
                painter.setFont(QFont("Segoe UI", 7))
                label = f"{hour:02d}"
                painter.drawText(int(x - 2), start_y + cell_h + 2, cell_w + 4, 14,
                               Qt.AlignmentFlag.AlignCenter, label)
        
        painter.end()


class SparklineWidget(QWidget):
    """Mini sparkline chart showing battery trend"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._values = []
        self._trend_line = None  # (slope, intercept) for trend overlay
        self.setMinimumHeight(60)
    
    def set_values(self, values, trend=None):
        self._values = values[-50:]  # Last 50 points
        self._trend_line = trend
        self.update()
    
    def paintEvent(self, event):
        if len(self._values) < 2:
            painter = QPainter(self)
            painter.setPen(QPen(QColor("#94a3b8")))
            painter.setFont(QFont("Segoe UI", 9))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Collecting data...")
            painter.end()
            return
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w = self.width() - 10
        h = self.height() - 10
        x_offset = 5
        y_offset = 5
        
        min_val = max(0, min(self._values) - 5)
        max_val = min(100, max(self._values) + 5)
        val_range = max(max_val - min_val, 1)
        
        # Draw filled area under line
        points = []
        for i, v in enumerate(self._values):
            x = x_offset + int(i / max(1, len(self._values) - 1) * w)
            y = y_offset + int((1 - (v - min_val) / val_range) * h)
            points.append((x, y))
        
        # Fill area
        if points:
            gradient = QLinearGradient(0, y_offset, 0, y_offset + h)
            gradient.setColorAt(0, QColor(0, 200, 255, 60))
            gradient.setColorAt(1, QColor(0, 200, 255, 5))
            painter.setBrush(QBrush(gradient))
            painter.setPen(Qt.PenStyle.NoPen)
            
            from PyQt6.QtGui import QPolygonF
            from PyQt6.QtCore import QPointF
            polygon_points = [QPointF(p[0], p[1]) for p in points]
            polygon_points.append(QPointF(points[-1][0], y_offset + h))
            polygon_points.append(QPointF(points[0][0], y_offset + h))
            painter.drawPolygon(QPolygonF(polygon_points))
        
        # Draw line
        pen = QPen(QColor("#00b4d8"), 2)
        painter.setPen(pen)
        for i in range(1, len(points)):
            painter.drawLine(points[i-1][0], points[i-1][1], points[i][0], points[i][1])
        
        # Draw current value dot
        if points:
            last = points[-1]
            painter.setBrush(QBrush(QColor("#00b4d8")))
            painter.drawEllipse(last[0] - 3, last[1] - 3, 6, 6)
        
        # Draw trend line if available
        if self._trend_line and len(points) > 1:
            slope, last_val = self._trend_line
            y1 = y_offset + int((1 - (last_val - slope * len(self._values) - min_val) / val_range) * h)
            y2 = y_offset + int((1 - (last_val - min_val) / val_range) * h)
            pen = QPen(QColor("#FF9800"), 1, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawLine(x_offset, max(y_offset, min(y_offset + h, y1)), 
                           x_offset + w, max(y_offset, min(y_offset + h, y2)))
        
        painter.end()


class AIInsightsWidget(QWidget):
    """AI-powered insights dashboard with advanced analytics.
    Displays health predictions, anomaly alerts, energy scores,
    trend charts, usage heatmaps, and prediction accuracy."""
    
    refresh_requested = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._health_prediction = {}
        self._energy_score = {}
        self._anomalies = []
        self._heatmap_data = {}
        self._trend_data = []
        self._power_apps = []
        self._prediction_accuracy = {}
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI components with modern styling"""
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
        
        # Header with refresh button
        header_layout = QHBoxLayout()
        header = QLabel("AI Insights")
        header.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        header.setStyleSheet("color: #00b4d8; background: transparent;")
        header_layout.addWidget(header)
        header_layout.addStretch()
        
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setFont(QFont("Segoe UI", 10))
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00b4d8, stop:1 #0099cc);
                color: #0b1120; border: none; border-radius: 8px;
                padding: 10px 20px; font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00d4ff, stop:1 #00b8e6);
            }
            QPushButton:pressed { background: #0099cc; }
        """)
        header_layout.addWidget(self.refresh_btn)
        layout.addLayout(header_layout)
        
        from ui.analytics_charts_widget import LineChart
        history, summary = self._create_card("Discharge outlook", "", "#6de1ee")
        self.outlook = QLabel("Reading local battery history…")
        self.outlook.setWordWrap(True)
        self.outlook.setStyleSheet("font-size:16px; font-weight:600; color:#e2e8f0; border:none; background:transparent;")
        summary.addWidget(self.outlook)
        self.comparison = LineChart("Observed drain  /  dashed amber forecast · percentage points per hour",
                                    "#51d6e8", rates=True)
        self.comparison.hide()
        summary.addWidget(self.comparison)
        self.explanation = QLabel()
        self.explanation.setWordWrap(True)
        self.explanation.setStyleSheet("color:#bcc9dc; border:none; background:transparent; font-size:13px;")
        summary.addWidget(self.explanation)
        layout.addWidget(history)
        self.history_revision = 0
        self.history_pending = False

        # Row 1: Health Prediction + Energy Score
        row1 = QHBoxLayout()
        row1.setSpacing(16)
        self.health_card = self._create_prediction_card()
        row1.addWidget(self.health_card)
        self.score_card = self._create_score_card()
        row1.addWidget(self.score_card)
        layout.addLayout(row1)
        
        # Row 2: Battery Trend + Usage Heatmap
        row2 = QHBoxLayout()
        row2.setSpacing(16)
        self.trend_card = self._create_trend_card()
        row2.addWidget(self.trend_card)
        self.heatmap_card = self._create_heatmap_card()
        row2.addWidget(self.heatmap_card)
        layout.addLayout(row2)
        
        # Row 3: Anomaly Detection + One-hour forecast error
        row3 = QHBoxLayout()
        row3.setSpacing(16)
        self.anomaly_card = self._create_anomaly_card()
        row3.addWidget(self.anomaly_card)
        self.accuracy_card = self._create_accuracy_card()
        row3.addWidget(self.accuracy_card)
        layout.addLayout(row3)
        
        # Row 4: Highest CPU usage · % of machine + Risk Factors
        row4 = QHBoxLayout()
        row4.setSpacing(16)
        self.power_apps_card = self._create_power_apps_card()
        row4.addWidget(self.power_apps_card)
        self.risk_card = self._create_risk_card()
        row4.addWidget(self.risk_card)
        layout.addLayout(row4)
        
        # Full Width: Recommendations
        self.recommendations_card = self._create_recommendations_card()
        layout.addWidget(self.recommendations_card)
        
        layout.addStretch()
        scroll.setWidget(content)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)
    
    def _create_card(self, title: str, icon: str, color: str) -> tuple:
        """Create a themed card frame"""
        card = QFrame()
        card.setFrameShape(QFrame.Shape.NoFrame)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        card.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1a2332, stop:1 #151e2d);
                border: 1px solid #1e293b;
                border-radius: 16px;
                padding: 0px;
            }}
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)
        
        # Card header
        header = QLabel(title)
        header.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {color}; background: transparent; border: none;")
        layout.addWidget(header)
        
        return card, layout
    
    def _create_prediction_card(self) -> QFrame:
        """Create health prediction card"""
        card, layout = self._create_card("Wear estimate · 1 cycle/day", "🔮", "#00b4d8")
        
        # Status badge
        self.health_status = QLabel("Analyzing...")
        self.health_status.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.health_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.health_status.setStyleSheet("""
            background: rgba(0, 200, 255, 0.1); color: #00b4d8;
            padding: 8px 16px; border-radius: 20px; border: none;
        """)
        layout.addWidget(self.health_status)
        
        # Metrics grid
        metrics = QGridLayout()
        metrics.setSpacing(10)
        
        self.lifespan_value = self._metric_label("--")
        metrics.addWidget(self._metric_title("Est. Lifespan"), 0, 0)
        metrics.addWidget(self.lifespan_value, 1, 0)
        
        self.time_to_80 = self._metric_label("--")
        metrics.addWidget(self._metric_title("Time to 80%"), 0, 1)
        metrics.addWidget(self.time_to_80, 1, 1)
        
        self.confidence_label = self._metric_label("--")
        metrics.addWidget(self._metric_title("Model basis"), 0, 2)
        metrics.addWidget(self.confidence_label, 1, 2)
        
        self.wear_rate = self._metric_label("--")
        metrics.addWidget(self._metric_title("Wear Rate"), 0, 3)
        metrics.addWidget(self.wear_rate, 1, 3)
        
        layout.addLayout(metrics)
        return card
    
    def _create_score_card(self) -> QFrame:
        """Create energy score card with component breakdown"""
        card, layout = self._create_card("Estimated energy score", "⚡", "#4CAF50")
        
        # Grade + score row
        grade_row = QHBoxLayout()
        self.grade_label = QLabel("--")
        self.grade_label.setFont(QFont("Segoe UI", 36, QFont.Weight.Bold))
        self.grade_label.setStyleSheet("color: #4CAF50; background: transparent; border: none;")
        self.grade_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        grade_row.addWidget(self.grade_label)
        
        score_col = QVBoxLayout()
        self.score_percent = QLabel("0%")
        self.score_percent.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        self.score_percent.setStyleSheet("color: #ffffff; background: transparent; border: none;")
        score_col.addWidget(self.score_percent)
        
        self.score_summary = QLabel("Loading...")
        self.score_summary.setFont(QFont("Segoe UI", 9))
        self.score_summary.setStyleSheet("color: #94a3b8; background: transparent; border: none;")
        self.score_summary.setWordWrap(True)
        score_col.addWidget(self.score_summary)
        grade_row.addLayout(score_col)
        layout.addLayout(grade_row)
        
        # Component breakdown bars
        self.score_bars = MiniBarChart()
        layout.addWidget(self.score_bars)
        
        return card
    
    def _create_trend_card(self) -> QFrame:
        """Create battery trend sparkline card"""
        card, layout = self._create_card("Battery Trend", "📊", "#2196F3")
        
        # Trend info row
        info_row = QHBoxLayout()
        self.trend_direction = QLabel("→ Stable")
        self.trend_direction.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.trend_direction.setStyleSheet("color: #2196F3; background: transparent; border: none;")
        info_row.addWidget(self.trend_direction)
        info_row.addStretch()
        self.trend_forecast = QLabel("Forecast: --")
        self.trend_forecast.setWordWrap(True)
        self.trend_forecast.setFont(QFont("Segoe UI", 10))
        self.trend_forecast.setStyleSheet("color: #94a3b8; background: transparent; border: none;")
        info_row.addWidget(self.trend_forecast)
        layout.addLayout(info_row)
        
        # Sparkline chart
        self.sparkline = SparklineWidget()
        self.sparkline.setMinimumHeight(80)
        layout.addWidget(self.sparkline)
        
        return card
    
    def _create_heatmap_card(self) -> QFrame:
        """Create 24-hour usage heatmap card"""
        card, layout = self._create_card("Usage Heatmap (24h)", "🔥", "#FF9800")
        
        self.heatmap_widget = HeatmapWidget()
        self.heatmap_widget.setMinimumHeight(70)
        layout.addWidget(self.heatmap_widget)
        
        # Legend
        legend = QHBoxLayout()
        for label, color in [("Low", "#1a2332"), ("", "#1e3a5f"), ("Med", "#0077b6"), ("", "#00b4d8"), ("High", "#00b4d8")]:
            box = QLabel("  ")
            box.setFixedSize(16, 12)
            box.setStyleSheet(f"background: {color}; border-radius: 3px; border: none;")
            legend.addWidget(box)
            if label:
                lbl = QLabel(label)
                lbl.setFont(QFont("Segoe UI", 7))
                lbl.setStyleSheet("color: #94a3b8; background: transparent; border: none;")
                legend.addWidget(lbl)
        legend.addStretch()
        layout.addLayout(legend)
        
        return card
    
    def _create_anomaly_card(self) -> QFrame:
        """Create anomaly detection card with severity"""
        card, layout = self._create_card("Anomaly Detection", "🛡️", "#F44336")
        
        self.anomaly_status = QLabel("System Normal")
        self.anomaly_status.setFont(QFont("Segoe UI", 11))
        self.anomaly_status.setWordWrap(True)
        self.anomaly_status.setStyleSheet("""
            background: rgba(76, 175, 80, 0.15); color: #4CAF50;
            padding: 12px 16px; border-radius: 10px;
            border: 1px solid rgba(76, 175, 80, 0.3);
        """)
        layout.addWidget(self.anomaly_status)
        
        self.anomaly_health = QLabel("")
        self.anomaly_health.setFont(QFont("Segoe UI", 9))
        self.anomaly_health.setStyleSheet("color: #94a3b8; background: transparent; border: none;")
        layout.addWidget(self.anomaly_health)
        
        layout.addStretch()
        return card
    
    def _create_accuracy_card(self) -> QFrame:
        """Create prediction accuracy card"""
        card, layout = self._create_card("One-hour forecast error", "📈", "#9C27B0")
        
        acc_row = QHBoxLayout()
        self.accuracy_value = QLabel("--")
        self.accuracy_value.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        self.accuracy_value.setStyleSheet("color: #9C27B0; background: transparent; border: none;")
        acc_row.addWidget(self.accuracy_value)
        
        acc_info = QVBoxLayout()
        self.accuracy_rating = QLabel("Collecting data...")
        self.accuracy_rating.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.accuracy_rating.setStyleSheet("color: #ffffff; background: transparent; border: none;")
        acc_info.addWidget(self.accuracy_rating)
        
        self.accuracy_detail = QLabel("")
        self.accuracy_detail.setFont(QFont("Segoe UI", 9))
        self.accuracy_detail.setStyleSheet("color: #94a3b8; background: transparent; border: none;")
        self.accuracy_detail.setWordWrap(True)
        acc_info.addWidget(self.accuracy_detail)
        acc_row.addLayout(acc_info)
        layout.addLayout(acc_row)
        
        # Accuracy progress bar
        self.accuracy_bar = QProgressBar()
        self.accuracy_bar.hide()
        self.accuracy_bar.setRange(0, 100)
        self.accuracy_bar.setValue(0)
        self.accuracy_bar.setFixedHeight(8)
        self.accuracy_bar.setTextVisible(False)
        self.accuracy_bar.setStyleSheet("""
            QProgressBar { border: none; border-radius: 4px; background: #1e293b; }
            QProgressBar::chunk { border-radius: 4px; background: #9C27B0; }
        """)
        layout.addWidget(self.accuracy_bar)
        
        layout.addStretch()
        return card
    
    def _create_power_apps_card(self) -> QFrame:
        """Create power hungry apps card"""
        card, layout = self._create_card("Highest CPU usage · % of machine", "⚡", "#E91E63")
        
        self.power_apps_list = QLabel("No data yet — monitoring in progress")
        self.power_apps_list.setFont(QFont("Segoe UI", 10))
        self.power_apps_list.setWordWrap(True)
        self.power_apps_list.setStyleSheet("""
            background: rgba(233, 30, 99, 0.08); color: #E91E63;
            padding: 12px; border-radius: 8px; border: none;
        """)
        layout.addWidget(self.power_apps_list)
        
        layout.addStretch()
        return card
    
    def _create_risk_card(self) -> QFrame:
        """Create risk factors card"""
        card, layout = self._create_card("Risk Factors", "📊", "#2196F3")
        
        self.risk_list = QLabel("No risk factors identified")
        self.risk_list.setFont(QFont("Segoe UI", 10))
        self.risk_list.setStyleSheet("""
            background: rgba(0, 200, 255, 0.08); color: #00b4d8;
            padding: 12px; border-radius: 8px; border: none;
        """)
        self.risk_list.setWordWrap(True)
        layout.addWidget(self.risk_list)
        
        layout.addStretch()
        return card
    
    def _create_recommendations_card(self) -> QFrame:
        """Create recommendations card"""
        card, layout = self._create_card("AI Recommendations", "💡", "#00BCD4")
        
        self.recommendations_list = QLabel("Loading recommendations...")
        self.recommendations_list.setFont(QFont("Segoe UI", 11))
        self.recommendations_list.setStyleSheet("""
            background: rgba(0, 200, 255, 0.08); color: #00b4d8;
            padding: 15px; border-radius: 10px; line-height: 1.6; border: none;
        """)
        self.recommendations_list.setWordWrap(True)
        layout.addWidget(self.recommendations_list)
        
        return card
    
    def _metric_title(self, text):
        lbl = QLabel(text)
        lbl.setFont(QFont("Segoe UI", 8))
        lbl.setStyleSheet("color: #94a3b8; background: transparent; border: none;")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return lbl
    
    def _metric_label(self, text):
        lbl = QLabel(text)
        lbl.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        lbl.setStyleSheet("color: #ffffff; background: transparent; border: none;")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return lbl
    
    # === Update Methods ===
    
    def load_history(self, repository):
        from src.insights import summarize
        from utils.thread_pool import thread_pool
        if not repository:
            self.reset_history("Battery history unavailable")
            return
        if self.history_pending:
            return
        revision = self.history_revision
        self.history_pending = True

        def ready(data):
            if revision != self.history_revision:
                return
            self.history_pending = False
            self.show_outlook(data)

        def failed(error):
            if revision == self.history_revision:
                self.reset_history("History query failed. Select Refresh to retry.")
                logger.warning("History query failed: %s", error)

        thread_pool.run_async(summarize, repository.db, on_result=ready, on_error=failed)

    def reset_history(self, message="Waiting for new battery readings"):
        self.history_revision += 1
        self.history_pending = False
        self.outlook.setText(message)
        self.explanation.clear()
        self.comparison.set_data([])
        self.comparison.hide()
        self.comparison.parentWidget().setMinimumHeight(155)

    def show_outlook(self, data):
        count = data["windows"]
        rate = data["forecast_points_per_hour"]
        error = data["mean_absolute_error"]
        rows = data["recent_intervals"]
        self.comparison.setVisible(bool(rows))
        self.comparison.parentWidget().setMinimumHeight(370 if rows else 155)
        self.comparison.set_data([r["observed"] for r in rows],
                                 [f"#{i}" for i in range(count - len(rows) + 1, count + 1)],
                                 [r["forecast"] for r in rows])
        if rate is None:
            self.outlook.setText(f"Learning your usage · {count} of 4 discharge intervals")
            self.explanation.setText("Each interval needs at least 15 minutes unplugged on the same plan. "
                                     "Gaps over 10 minutes or rising charge restart the interval.")
            return
        self.outlook.setText(f"Typical drain   {rate:.1f} points/h     ·     {count} intervals recorded")
        detail = f"Median of the last {len(rows)} intervals. "
        if error is not None:
            detail += f"Mean absolute error {error:.1f} points/h across {data['evaluations']} later intervals. "
        else:
            detail += "The next interval will test the first forecast. "
        latest = rows[-1]
        if latest["forecast"] is not None:
            change = latest["observed"] - latest["forecast"]
            if abs(change) >= max(2, latest["forecast"] * .25):
                detail += (f"Latest drain was {abs(change):.1f} points/h "
                           + ("above forecast. Check Power Monitor and display brightness." if change > 0
                              else "below forecast. Compare similar workloads before switching plans."))
            else:
                detail += "Last interval was within 2 points/h or 25% of forecast."
        self.explanation.setText(detail)

    def update_prediction(self, prediction: dict):
        """Update health prediction display"""
        self._health_prediction = prediction
        if not prediction:
            for label in (self.lifespan_value, self.time_to_80, self.confidence_label, self.wear_rate, self.health_status):
                label.setText("N/A")
            self.risk_list.setText("Measured capacity and cycle count required.")
            return
        
        lifespan = prediction.get("estimated_lifespan_years", 0)
        self.lifespan_value.setText(f"{lifespan:.1f} yrs")
        
        months_to_80 = prediction.get("months_to_80", 0)
        self.time_to_80.setText(f"{months_to_80:.0f} mo" if months_to_80 > 0 else "Below 80%")
        
        confidence = prediction.get("confidence", 0)
        self.confidence_label.setText("Heuristic only")
        
        wear_rate = prediction.get("monthly_degradation", 0)
        self.wear_rate.setText(f"{wear_rate:.2f}%/mo" if wear_rate is not None else "--")
        
        status = prediction.get("health_status", "Unknown")
        status_colors = {
            "Excellent": ("#4CAF50", "rgba(76, 175, 80, 0.1)"),
            "Good": ("#8BC34A", "rgba(139, 195, 74, 0.1)"),
            "Fair": ("#FF9800", "rgba(255, 152, 0, 0.1)"),
            "Poor": ("#F44336", "rgba(244, 67, 54, 0.1)"),
            "Critical - Replace Battery": ("#D32F2F", "rgba(211, 47, 47, 0.15)")
        }
        color, bg = status_colors.get(status, ("#666", "rgba(0,0,0,0.05)"))
        self.health_status.setText(status)
        self.health_status.setStyleSheet(f"""
            background: {bg}; color: {color};
            padding: 8px 16px; border-radius: 20px; font-weight: bold; border: none;
        """)
        
        # Risk factors
        risks = prediction.get("risk_factors", [])
        if risks and risks[0] != "No major risk factors detected":
            self.risk_list.setText("⚠️ " + "\n⚠️ ".join(risks))
            self.risk_list.setStyleSheet("""
                background: rgba(255, 152, 0, 0.1); color: #FF9800;
                padding: 12px; border-radius: 8px; border: none;
            """)
        else:
            self.risk_list.setText("No major risk factors detected")
            self.risk_list.setStyleSheet("""
                background: rgba(76, 175, 80, 0.1); color: #4CAF50;
                padding: 12px; border-radius: 8px; border: none;
            """)
    
    def update_score(self, score: dict):
        """Update energy score with component breakdown"""
        self._energy_score = score
        if not score:
            self.grade_label.setText("—")
            self.score_percent.setText("N/A")
            self.score_bars.set_data([])
            self.score_summary.setText("Insufficient battery measurements")
            self.recommendations_list.clear()
            return
        
        grade = score.get("grade", "--")
        score_value = score.get("score", 0)
        
        self.grade_label.setText(grade)
        self.score_percent.setText(f"{score_value}%")
        
        grade_colors = {
            "A+": "#00C853", "A": "#4CAF50", "A-": "#7CB342",
            "B+": "#8BC34A", "B": "#9CCC65", "B-": "#C0CA33",
            "C+": "#FFEB3B", "C": "#FFC107", "C-": "#FFB300",
            "D": "#FF9800", "F": "#F44336"
        }
        color = grade_colors.get(grade, "#999")
        self.grade_label.setStyleSheet(f"color: {color}; background: transparent; border: none;")
        
        summary = score.get("summary", "")
        if summary:
            self.score_summary.setText(summary)
        
        # Component breakdown bars
        components = score.get("components", score.get("breakdown", {}))
        if isinstance(components, dict):
            bar_data = []
            component_colors = {
                "health": "#4CAF50", "battery_health": "#4CAF50",
                "discharge": "#2196F3", "discharge_efficiency": "#2196F3",
                "charge_level": "#FF9800", "charge_behavior": "#FF9800",
                "temperature": "#F44336",
                "cycles": "#9C27B0", "idle_drain": "#E91E63",
                "deep_discharge": "#FF5722", "overcharges": "#FF9800"
            }
            for key, val in components.items():
                if isinstance(val, dict):
                    bar_data.append((
                        key.replace("_", " ").title()[:12],
                        val.get("score", 0),
                        val.get("max", 30),
                        component_colors.get(key, "#00b4d8")
                    ))
                elif isinstance(val, (int, float)):
                    bar_data.append((key.replace("_", " ").title()[:12], val, 100, component_colors.get(key, "#00b4d8")))
            if bar_data:
                self.score_bars.set_data(bar_data)
        
        # Recommendations
        recs = score.get("recommendations", [])
        if recs:
            self.recommendations_list.setText("\n".join(recs))
        else:
            self.recommendations_list.setText("Excellent battery management! Keep up the good habits.")
    
    def update_anomalies(self, anomalies):
        """Update anomaly card with severity-colored alerts"""
        if isinstance(anomalies, list) and anomalies:
            # Could be list of strings or list of dicts
            if isinstance(anomalies[0], dict):
                texts = [a.get("message", str(a)) for a in anomalies]
                severity = max((a.get("severity", "low") for a in anomalies), 
                             key=lambda s: ["none", "low", "medium", "high", "critical"].index(s) 
                             if s in ["none", "low", "medium", "high", "critical"] else 0)
            else:
                texts = [str(a) for a in anomalies]
                severity = "medium"
            
            self.anomaly_status.setText("\n".join(texts))
            
            severity_styles = {
                "low": ("rgba(255, 235, 59, 0.1)", "#F9A825", "rgba(255, 235, 59, 0.3)"),
                "medium": ("rgba(255, 152, 0, 0.1)", "#FF9800", "rgba(255, 152, 0, 0.3)"),
                "high": ("rgba(244, 67, 54, 0.1)", "#F44336", "rgba(244, 67, 54, 0.3)"),
                "critical": ("rgba(211, 47, 47, 0.15)", "#D32F2F", "rgba(211, 47, 47, 0.4)")
            }
            bg, fg, border = severity_styles.get(severity, severity_styles["medium"])
            self.anomaly_status.setStyleSheet(f"""
                background: {bg}; color: {fg};
                padding: 12px 16px; border-radius: 10px;
                border: 1px solid {border}; font-weight: bold;
            """)
            self.anomaly_health.setText(f"Severity: {severity.upper()}")
        else:
            self.anomaly_status.setText("System Normal — No anomalies detected")
            self.anomaly_status.setStyleSheet("""
                background: rgba(76, 175, 80, 0.15); color: #4CAF50;
                padding: 12px 16px; border-radius: 10px;
                border: 1px solid rgba(76, 175, 80, 0.3);
            """)
            self.anomaly_health.setText("Available sensors only")
    
    def update_trend(self, battery_values: list, trend_prediction=None):
        """Update trend sparkline and info"""
        self._trend_data = battery_values
        
        self.sparkline.set_values(battery_values)
        
        if trend_prediction:
            direction_map = {
                "rapid_drain": ("⬇️ Rapid Drain", "#F44336"),
                "down": ("↘️ Draining", "#FF9800"),
                "slow_drain": ("↘ Slow Drain", "#FFC107"),
                "stable": ("→ Stable", "#4CAF50"),
                "slow_charge": ("↗ Charging", "#8BC34A"),
                "up": ("↗️ Charging", "#2196F3"),
                "rapid_charge": ("⬆️ Fast Charge", "#00b4d8")
            }
            text, color = direction_map.get(trend_prediction.direction, ("→ Stable", "#4CAF50"))
            self.trend_direction.setText(text)
            self.trend_direction.setStyleSheet(f"color: {color}; background: transparent; border: none;")
            self.trend_forecast.setText(
                f"In 1 hour: {trend_prediction.forecast_value:.0f}% "
                "(heuristic estimate)"
            )
        else:
            self.trend_direction.setText("No live forecast")
            self.trend_direction.setStyleSheet("color: #94a3b8; background: transparent; border: none;")
            self.trend_forecast.setText("Needs 5+ unplugged readings over 5 min")
            self.trend_forecast.setWordWrap(True)
    
    def update_heatmap(self, heatmap_data: dict):
        """Update usage heatmap"""
        self._heatmap_data = heatmap_data
        self.heatmap_widget.set_data(heatmap_data)
    
    def update_power_apps(self, apps: list):
        """Update power hungry apps list"""
        self._power_apps = apps
        if apps:
            lines = []
            medals = [f"{n}." for n in range(1, 6)]
            for i, app in enumerate(apps[:5]):
                name = app.get("name", "Unknown")
                cpu = app.get("cpu_percent", 0)
                medal = medals[i] if i < len(medals) else f"  {i+1}."
                lines.append(f"{medal} {name[:25]:25s}  CPU: {cpu:.1f}%")
            self.power_apps_list.setText("\n".join(lines))
            self.power_apps_list.setStyleSheet("""
                background: rgba(233, 30, 99, 0.08); color: #E0E0E0;
                padding: 12px; border-radius: 8px; font-family: 'Consolas';
                font-size: 11px; border: none;
            """)
        else:
            self.power_apps_list.setText("Monitoring processes... Data will appear shortly.")
            self.power_apps_list.setStyleSheet("""
                background: rgba(233, 30, 99, 0.08); color: #94a3b8;
                padding: 12px; border-radius: 8px; border: none;
            """)
    
    def update_accuracy(self, accuracy_data: dict):
        """Update prediction accuracy card"""
        self._prediction_accuracy = accuracy_data
        if not accuracy_data:
            return
        
        completed = accuracy_data.get("completed_predictions", 0)
        self.accuracy_bar.hide()
        self.accuracy_value.setText(f"{accuracy_data['avg_error']:.1f}" if completed else "—")
        self.accuracy_rating.setText("Points off on average" if completed else "Awaiting outcomes")
        self.accuracy_detail.setText(
            f"{completed} evaluated · largest error {accuracy_data.get('max_error', 0):.1f} points"
            if completed else "Compares predictions with readings an hour later. Only uninterrupted discharge counts."
        )

    def refresh_data(self):
        """Refresh AI insights data"""
        self.refresh_requested.emit()
