"""
Notification Center Widget - In-app notification feed with filtering
"""
import logging
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QPushButton, QComboBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor

from ui.custom_widgets import ModernCard, AnimatedButton
from ui.theme import Colors, Fonts, SCROLLBAR_STYLE, COMBOBOX_STYLE

logger = logging.getLogger(__name__)


class NotificationItem(QFrame):
    """Single notification card"""

    def __init__(self, title, message, category="info", timestamp=None, read=False, parent=None):
        super().__init__(parent)
        self.is_read = read
        self.category = category
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self._apply_style()

        layout = QHBoxLayout()
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)

        # Category icon
        icons = {
            "low_battery": "🔋", "full_charge": "🔌", "optimization": "⚡",
            "anomaly": "⚠️", "achievement": "🏆", "info": "ℹ️",
            "warning": "🟡", "critical": "🔴", "tip": "💡",
        }
        icon = QLabel(icons.get(category, "ℹ️"))
        icon.setFont(QFont("Segoe UI Emoji", 18))
        icon.setFixedWidth(30)
        icon.setStyleSheet("background: transparent;")
        layout.addWidget(icon)

        # Content
        text_col = QVBoxLayout()
        text_col.setSpacing(3)

        title_label = QLabel(title)
        title_label.setFont(QFont(Fonts.FAMILY, 11, QFont.Weight.DemiBold))
        title_label.setStyleSheet(
            f"color: {Colors.TEXT_PRIMARY if not read else Colors.TEXT_MUTED}; background: transparent;"
        )
        text_col.addWidget(title_label)

        msg_label = QLabel(message)
        msg_label.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM))
        msg_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
        msg_label.setWordWrap(True)
        text_col.addWidget(msg_label)

        ts = timestamp or datetime.now().strftime("%H:%M")
        time_label = QLabel(ts)
        time_label.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_XS))
        time_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; background: transparent;")
        text_col.addWidget(time_label)

        layout.addLayout(text_col, 1)

        # Unread dot
        if not read:
            dot = QLabel("●")
            dot.setFont(QFont(Fonts.FAMILY, 10))
            dot.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
            dot.setFixedWidth(18)
            layout.addWidget(dot)

        self.setLayout(layout)

    def _apply_style(self):
        bg = Colors.BG_CARD if not self.is_read else Colors.BG_PRIMARY
        border = Colors.BORDER if not self.is_read else "#131b2a"
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 12px;
            }}
            QFrame:hover {{ border: 1px solid {Colors.BORDER_LIGHT}; }}
        """)


class NotificationCenterWidget(QWidget):
    """In-app notification center with filtering and history"""

    unread_count_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.notifications = []
        self.filter_type = "all"
        self.init_ui()
        self._add_welcome_notifications()

    def init_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(SCROLLBAR_STYLE)

        self.content = QWidget()
        self.main_layout = QVBoxLayout()
        self.main_layout.setContentsMargins(24, 24, 24, 24)
        self.main_layout.setSpacing(14)

        # Header
        header_row = QHBoxLayout()
        header = QLabel("Notifications")
        header.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_3XL, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
        header_row.addWidget(header)
        header_row.addStretch()

        self.unread_label = QLabel("0 unread")
        self.unread_label.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM))
        self.unread_label.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
        header_row.addWidget(self.unread_label)
        self.main_layout.addLayout(header_row)

        # Filter + actions row
        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)

        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["All", "Low Battery", "Optimization", "Anomaly",
                                    "Achievement", "Info", "Warning"])
        self.filter_combo.setFixedHeight(34)
        self.filter_combo.setStyleSheet(COMBOBOX_STYLE)
        self.filter_combo.currentTextChanged.connect(self._on_filter_changed)
        actions_row.addWidget(self.filter_combo)

        mark_read_btn = AnimatedButton("✓ Mark All Read")
        mark_read_btn.setFixedHeight(34)
        mark_read_btn.clicked.connect(self.mark_all_read)
        actions_row.addWidget(mark_read_btn)

        clear_btn = AnimatedButton("Clear All")
        clear_btn.setFixedHeight(34)
        clear_btn.clicked.connect(self.clear_all)
        actions_row.addWidget(clear_btn)

        actions_row.addStretch()
        self.main_layout.addLayout(actions_row)

        # Notification list container
        self.list_layout = QVBoxLayout()
        self.list_layout.setSpacing(8)
        self.main_layout.addLayout(self.list_layout)

        # Empty state
        self.empty_label = QLabel("No notifications yet")
        self.empty_label.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_XL))
        self.empty_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; background: transparent;")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_layout.addWidget(self.empty_label)

        self.main_layout.addStretch()
        self.content.setLayout(self.main_layout)
        scroll.setWidget(self.content)

        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.setLayout(outer)

    def _add_welcome_notifications(self):
        self.add_notification(
            "Welcome to Smart Battery Optimizer!",
            "Your AI-powered battery manager is ready. Explore all features from the sidebar.",
            "info"
        )
        self.add_notification(
            "Pro Tip",
            "Keep your battery between 20-80% for maximum longevity.",
            "tip"
        )

    def add_notification(self, title, message, category="info", timestamp=None):
        ts = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M")
        notif = {
            "title": title, "message": message, "category": category,
            "timestamp": ts, "read": False,
        }
        self.notifications.insert(0, notif)
        if len(self.notifications) > 100:
            self.notifications = self.notifications[:100]
        self._rebuild_list()

    def _rebuild_list(self):
        while self.list_layout.count():
            child = self.list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        filter_map = {
            "All": "all", "Low Battery": "low_battery", "Optimization": "optimization",
            "Anomaly": "anomaly", "Achievement": "achievement", "Info": "info",
            "Warning": "warning",
        }
        current_filter = filter_map.get(self.filter_combo.currentText(), "all")

        shown = 0
        for notif in self.notifications:
            if current_filter != "all" and notif["category"] != current_filter:
                continue
            item = NotificationItem(
                notif["title"], notif["message"],
                notif["category"], notif["timestamp"], notif["read"]
            )
            self.list_layout.addWidget(item)
            shown += 1

        self.empty_label.setVisible(shown == 0)
        unread = sum(1 for n in self.notifications if not n["read"])
        self.unread_label.setText(f"{unread} unread")
        self.unread_count_changed.emit(unread)

    def mark_all_read(self):
        for n in self.notifications:
            n["read"] = True
        self._rebuild_list()

    def clear_all(self):
        self.notifications.clear()
        self._rebuild_list()

    def _on_filter_changed(self, text):
        self._rebuild_list()

    def get_unread_count(self):
        return sum(1 for n in self.notifications if not n["read"])
