"""
Startup Manager Widget - View and manage Windows startup applications
"""
import logging
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QScrollArea, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor

from ui.custom_widgets import ModernCard, AnimatedButton
from ui.theme import Colors, Fonts, SCROLLBAR_STYLE, TABLE_STYLE

logger = logging.getLogger(__name__)


class StartupManagerWidget(QWidget):
    """Manage Windows startup applications"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.startup_items = []
        self.init_ui()
        self.query_pending = False
        self.query_failed = False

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
        header = QLabel("Startup Manager")
        header.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_3XL, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
        layout.addWidget(header)

        subtitle = QLabel(
            "Manage applications that launch at startup. "
            "Fewer startup apps improve boot time and save battery."
        )
        subtitle.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_MD))
        subtitle.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Summary card
        self.summary_card = ModernCard()
        summary_layout = QHBoxLayout(self.summary_card)
        summary_layout.setContentsMargins(20, 16, 20, 16)
        summary_layout.setSpacing(24)

        for label_text, key in [("Total", "total"), ("High Impact", "high"), ("Medium", "medium"), ("Low", "low")]:
            col = QVBoxLayout()
            col.setSpacing(2)
            col.setAlignment(Qt.AlignmentFlag.AlignCenter)
            val = QLabel("--")
            val.setFont(QFont(Fonts.FAMILY, 18, QFont.Weight.Bold))
            color = Colors.TEXT_PRIMARY
            if key == "high":
                color = Colors.ERROR
            elif key == "medium":
                color = Colors.WARNING
            elif key == "low":
                color = Colors.SUCCESS
            val.setStyleSheet(f"color: {color}; background: transparent;")
            val.setAlignment(Qt.AlignmentFlag.AlignCenter)
            col.addWidget(val)
            setattr(self, f"stat_{key}", val)

            lbl = QLabel(label_text)
            lbl.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_XS))
            lbl.setStyleSheet(f"color: {Colors.TEXT_MUTED}; background: transparent;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            col.addWidget(lbl)
            summary_layout.addLayout(col)

        summary_layout.addStretch()

        refresh_btn = AnimatedButton("Refresh")
        refresh_btn.setFixedHeight(34)
        refresh_btn.clicked.connect(self.refresh_list)
        summary_layout.addWidget(refresh_btn)

        optimize_btn = AnimatedButton("Review startup suggestions")
        optimize_btn.setFixedHeight(34)
        optimize_btn.clicked.connect(self.optimize_boot)
        summary_layout.addWidget(optimize_btn)
        layout.addWidget(self.summary_card)

        # Startup items table
        table_card = ModernCard()
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(12, 12, 12, 12)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Application", "Location", "Impact", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setStyleSheet(TABLE_STYLE)
        table_layout.addWidget(self.table)
        layout.addWidget(table_card)

        # Tips
        tips_card = ModernCard()
        tips_layout = QVBoxLayout(tips_card)
        tips_layout.setContentsMargins(18, 14, 18, 14)
        tips_layout.setSpacing(6)

        tips_title = QLabel("Recommendations")
        tips_title.setFont(QFont(Fonts.FAMILY, 12, QFont.Weight.DemiBold))
        tips_title.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
        tips_layout.addWidget(tips_title)

        for tip in [
            "Review optional startup apps. Boot time depends on the system and workload.",
            "Messaging apps and cloud sync tools have high background impact",
            "Keep only essential security and driver apps enabled at startup",
        ]:
            tip_lbl = QLabel(f"  • {tip}")
            tip_lbl.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM))
            tip_lbl.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
            tip_lbl.setWordWrap(True)
            tips_layout.addWidget(tip_lbl)
        layout.addWidget(tips_card)

        layout.addStretch()
        content.setLayout(layout)
        scroll.setWidget(content)

        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.setLayout(outer)

    def refresh_list(self):
        if self.query_pending:
            return
        from utils.thread_pool import thread_pool
        self.query_pending = True
        self.stat_total.setText("Loading…")
        thread_pool.run_async(self.query_items, on_result=self.show_items, on_error=self.query_error,
                              on_complete=lambda: setattr(self, "query_pending", False))

    def query_items(self):
        import json
        command = "Get-CimInstance Win32_StartupCommand -ErrorAction Stop | Select-Object Name,Location | ConvertTo-Json"
        result = subprocess.run(["powershell", "-NoProfile", "-Command", command], check=True,
                                capture_output=True, text=True, timeout=10, creationflags=0x08000000)
        data = json.loads(result.stdout) if result.stdout.strip() else []
        return [data] if isinstance(data, dict) else data

    def show_items(self, data):
        self.query_failed = False
        self.startup_items = []
        seen = set()
        for item in data:
            name = item.get("Name") or "Unknown"
            location = item.get("Location") or ""
            identity = (name.casefold(), location.casefold())
            if identity in seen:
                continue
            seen.add(identity)
            self.startup_items.append({"name": name, "publisher": location,
                                       "impact": self._estimate_impact(name, location), "enabled": True})
        self._update_ui()

    def query_error(self, message):
        self.show_items([])
        self.query_failed = True
        self.stat_total.setText("Unavailable")
        self.table.setToolTip(message)

    def _estimate_impact(self, name, location):
        name_lower = name.lower()
        high = ["discord", "steam", "teams", "slack", "skype", "spotify", "onedrive", "dropbox"]
        low = ["security", "defender", "audio", "touchpad", "intel", "nvidia", "realtek"]
        for h in high:
            if h in name_lower:
                return "High"
        for l in low:
            if l in name_lower:
                return "Low"
        return "Medium"

    def _update_ui(self):
        self.table.setRowCount(len(self.startup_items))
        high = med = low = 0

        for i, item in enumerate(self.startup_items):
            self.table.setItem(i, 0, QTableWidgetItem(item["name"]))
            self.table.setItem(i, 1, QTableWidgetItem(item["publisher"]))

            impact_item = QTableWidgetItem(item["impact"])
            impact_colors = {"High": Colors.ERROR, "Medium": Colors.WARNING, "Low": Colors.SUCCESS}
            impact_item.setForeground(QColor(impact_colors.get(item["impact"], Colors.TEXT_SECONDARY)))
            self.table.setItem(i, 2, impact_item)

            status_item = QTableWidgetItem("Enabled" if item["enabled"] else "⏸️ Disabled")
            self.table.setItem(i, 3, status_item)

            if item["impact"] == "High":
                high += 1
            elif item["impact"] == "Medium":
                med += 1
            else:
                low += 1

        self.stat_total.setText(str(len(self.startup_items)))
        self.stat_high.setText(str(high))
        self.stat_medium.setText(str(med))
        self.stat_low.setText(str(low))

    def optimize_boot(self):
        if self.query_pending or self.query_failed:
            QMessageBox.warning(self, "Startup", "Wait for a successful startup query before reviewing items.")
            return
        high_impact = [i for i in self.startup_items if i["impact"] == "High"]
        if not high_impact:
            QMessageBox.information(
                self, "Already Optimized",
                "No high-impact startup items found. "
            )
            return
        names = ", ".join(h["name"] for h in high_impact[:5])
        QMessageBox.information(
            self, "Optimize Boot",
            f"High-impact apps found: {names}\n\n"
            "To disable these:\n"
            "1. Open Task Manager (Ctrl+Shift+Esc)\n"
            "2. Go to the 'Startup' tab\n"
            "3. Right-click → Disable for each app"
        )
