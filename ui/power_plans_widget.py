"""
Power Plans Manager Widget - Windows power plan management with custom presets
"""
import logging
import subprocess
import re
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QMessageBox, QGridLayout
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor

from ui.custom_widgets import ModernCard, AnimatedButton
from ui.theme import Colors, Fonts, SCROLLBAR_STYLE

logger = logging.getLogger(__name__)


QUICK_PRESETS = [
    {
        "name": "Max Battery",
        "icon": "🔋",
        "desc": "Maximum power saving. Reduces performance for longest battery life.",
        "color": Colors.SUCCESS,
        "power_cfg": "a1841308-3541-4fab-bc81-f71556f20b4a",
        "impact": "+40% battery",
    },
    {
        "name": "Balanced",
        "icon": "⚖️",
        "desc": "Automatically balances performance with energy consumption.",
        "color": Colors.ACCENT,
        "power_cfg": "381b4222-f694-41f0-9685-ff5bb260df2e",
        "impact": "Default",
    },
    {
        "name": "Max Performance",
        "icon": "🚀",
        "desc": "Full system performance. Highest power consumption.",
        "color": Colors.ERROR,
        "power_cfg": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
        "impact": "-30% battery",
    },
    {
        "name": "Movie Mode",
        "icon": "🎬",
        "desc": "Optimized for video playback. Dims screen slightly.",
        "color": "#8b5cf6",
        "power_cfg": None,
        "impact": "+25% battery",
    },
    {
        "name": "Gaming Mode",
        "icon": "🎮",
        "desc": "Maximum GPU and CPU performance. No throttling.",
        "color": Colors.WARNING,
        "power_cfg": None,
        "impact": "-40% battery",
    },
    {
        "name": "Sleep Saver",
        "icon": "😴",
        "desc": "Minimal background activity. Best for idle periods.",
        "color": Colors.TEXT_MUTED,
        "power_cfg": None,
        "impact": "+50% battery",
    },
]


class PowerPlanCard(QFrame):
    """Single power plan card"""

    def __init__(self, plan, is_active=False, parent=None):
        super().__init__(parent)
        self.plan = plan
        self.is_active = is_active
        self.setFixedHeight(100)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        color = plan.get("color", Colors.ACCENT)
        c = QColor(color)
        border_color = color if is_active else Colors.BORDER
        bg = f"rgba({c.red()}, {c.green()}, {c.blue()}, 0.06)" if is_active else Colors.BG_CARD

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: {'2px' if is_active else '1px'} solid {border_color};
                border-radius: 12px;
            }}
            QFrame:hover {{ border-color: {color}; }}
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(5)

        title_row = QHBoxLayout()
        icon_lbl = QLabel(plan.get("icon", "⚡"))
        icon_lbl.setFont(QFont("Segoe UI Emoji", 16))
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        title_row.addWidget(icon_lbl)

        name = QLabel(plan["name"])
        name.setFont(QFont(Fonts.FAMILY, 12, QFont.Weight.DemiBold))
        name.setStyleSheet(f"color: {color}; background: transparent; border: none;")
        title_row.addWidget(name)
        title_row.addStretch()

        if is_active:
            badge = QLabel("● ACTIVE")
            badge.setFont(QFont(Fonts.FAMILY, 8, QFont.Weight.Bold))
            badge.setStyleSheet(f"color: {color}; background: transparent; border: none;")
            title_row.addWidget(badge)

        impact = QLabel(plan.get("impact", ""))
        impact.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_XS))
        impact.setStyleSheet(f"color: {Colors.TEXT_MUTED}; background: transparent; border: none;")
        title_row.addWidget(impact)
        layout.addLayout(title_row)

        desc = QLabel(plan["desc"])
        desc.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM))
        desc.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent; border: none;")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        self.setLayout(layout)


class PowerPlansWidget(QWidget):
    """Windows power plan management"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.system_plans = []
        self.active_guid = None
        self.init_ui()
        QTimer.singleShot(300, self.refresh_plans)

    def init_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(SCROLLBAR_STYLE)

        self.content = QWidget()
        self.main_layout = QVBoxLayout()
        self.main_layout.setContentsMargins(24, 24, 24, 24)
        self.main_layout.setSpacing(16)

        # Header
        header = QLabel("Power Plans Manager")
        header.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_3XL, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
        self.main_layout.addWidget(header)

        subtitle = QLabel("Switch between Windows power plans and quick presets")
        subtitle.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_MD))
        subtitle.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
        self.main_layout.addWidget(subtitle)

        # Current plan indicator
        self.current_plan_card = ModernCard()
        cp_layout = QHBoxLayout(self.current_plan_card)
        cp_layout.setContentsMargins(20, 16, 20, 16)

        cp_icon = QLabel("⚡")
        cp_icon.setFont(QFont("Segoe UI Emoji", 22))
        cp_icon.setStyleSheet("background: transparent;")
        cp_layout.addWidget(cp_icon)

        cp_info = QVBoxLayout()
        cp_info.setSpacing(2)
        self.current_plan_label = QLabel("Detecting active plan...")
        self.current_plan_label.setFont(QFont(Fonts.FAMILY, 14, QFont.Weight.Bold))
        self.current_plan_label.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
        cp_info.addWidget(self.current_plan_label)

        self.current_plan_guid = QLabel("")
        self.current_plan_guid.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_XS))
        self.current_plan_guid.setStyleSheet(f"color: {Colors.TEXT_MUTED}; background: transparent;")
        cp_info.addWidget(self.current_plan_guid)
        cp_layout.addLayout(cp_info, 1)

        refresh_btn = AnimatedButton("🔄 Refresh")
        refresh_btn.setFixedHeight(34)
        refresh_btn.clicked.connect(self.refresh_plans)
        cp_layout.addWidget(refresh_btn)
        self.main_layout.addWidget(self.current_plan_card)

        # Quick presets
        presets_label = QLabel("Quick Presets")
        presets_label.setFont(QFont(Fonts.FAMILY, 14, QFont.Weight.DemiBold))
        presets_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
        self.main_layout.addWidget(presets_label)

        grid = QGridLayout()
        grid.setSpacing(12)
        for i, preset in enumerate(QUICK_PRESETS):
            card = PowerPlanCard(preset, is_active=False)
            card.mousePressEvent = lambda e, p=preset: self._apply_preset(p)
            grid.addWidget(card, i // 2, i % 2)
        self.main_layout.addLayout(grid)

        # System plans
        sys_label = QLabel("System Power Plans")
        sys_label.setFont(QFont(Fonts.FAMILY, 14, QFont.Weight.DemiBold))
        sys_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
        self.main_layout.addWidget(sys_label)

        self.system_plans_layout = QVBoxLayout()
        self.system_plans_layout.setSpacing(8)
        self.main_layout.addLayout(self.system_plans_layout)

        self.main_layout.addStretch()
        self.content.setLayout(self.main_layout)
        scroll.setWidget(self.content)

        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.setLayout(outer)

    def refresh_plans(self):
        self.system_plans = []
        self.active_guid = None
        try:
            result = subprocess.run(
                ["powercfg", "/list"], capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    match = re.search(r'GUID:\s*(\S+)\s+\((.+?)\)(\s*\*)?', line)
                    if match:
                        guid, name, is_active = match.group(1), match.group(2), bool(match.group(3))
                        self.system_plans.append({"guid": guid, "name": name, "active": is_active})
                        if is_active:
                            self.active_guid = guid
                            self.current_plan_label.setText(name)
                            self.current_plan_guid.setText(f"GUID: {guid}")
        except Exception as e:
            logger.error(f"Error querying power plans: {e}")
            self.current_plan_label.setText("Unable to detect (run as admin)")
        self._rebuild_system_plans()

    def _rebuild_system_plans(self):
        while self.system_plans_layout.count():
            child = self.system_plans_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        for plan in self.system_plans:
            card = PowerPlanCard(
                {"name": plan['name'], "icon": "🖥️", "desc": f"GUID: {plan['guid']}",
                 "color": Colors.ACCENT if plan["active"] else Colors.TEXT_MUTED, "impact": ""},
                is_active=plan["active"]
            )
            card.mousePressEvent = lambda e, g=plan["guid"]: self._switch_plan(g)
            self.system_plans_layout.addWidget(card)

    def _switch_plan(self, guid):
        try:
            result = subprocess.run(
                ["powercfg", "/setactive", guid], capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                self.refresh_plans()
                QMessageBox.information(self, "Power Plan", "Power plan switched successfully!")
            else:
                QMessageBox.warning(self, "Error", f"Failed. Run as administrator.\n{result.stderr}")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to switch plan: {e}")

    def _apply_preset(self, preset):
        if preset.get("power_cfg"):
            self._switch_plan(preset["power_cfg"])
        else:
            name_lower = preset["name"].lower()
            for sp in self.system_plans:
                if ("battery" in name_lower or "sleep" in name_lower) and "saver" in sp["name"].lower():
                    self._switch_plan(sp["guid"])
                    return
                if ("performance" in name_lower or "gaming" in name_lower) and "performance" in sp["name"].lower():
                    self._switch_plan(sp["guid"])
                    return
            QMessageBox.information(
                self, preset["name"],
                f"{preset['desc']}\n\nEstimated impact: {preset.get('impact', 'N/A')}"
            )
