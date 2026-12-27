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
        "desc": "Switches to the Windows Power Saver plan.",
        "color": Colors.SUCCESS,
        "power_cfg": "a1841308-3541-4fab-bc81-f71556f20b4a",
        "impact": "Hardware dependent",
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
        "desc": "Switches to the Windows High performance plan.",
        "color": Colors.ERROR,
        "power_cfg": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
        "impact": "Hardware dependent",
    },
    {
        "name": "Movie Mode (guide)",
        "icon": "🎬",
        "desc": "For video playback, lower brightness with the Optimize tools.",
        "color": "#8b5cf6",
        "power_cfg": None,
        "impact": "Hardware dependent",
    },
    {
        "name": "Gaming Mode",
        "icon": "🎮",
        "desc": "Requests the Windows high performance plan. Hardware limits still apply.",
        "color": Colors.WARNING,
        "power_cfg": None,
        "impact": "Hardware dependent",
    },
    {
        "name": "Sleep Saver",
        "icon": "😴",
        "desc": "Switches to a matching Windows saver plan when available.",
        "color": Colors.TEXT_MUTED,
        "power_cfg": None,
        "impact": "Hardware dependent",
    },
]


class PowerPlanCard(QFrame):
    """Single power plan card"""

    def __init__(self, plan, is_active=False, parent=None):
        super().__init__(parent)
        self.plan = plan
        self.is_active = is_active
        self.setMinimumHeight(132)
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
        icon_lbl.hide()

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
        self.loading = False

    def init_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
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
        cp_icon.hide()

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

        refresh_btn = AnimatedButton("Refresh")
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
            from PyQt6.QtWidgets import QPushButton
            button = QPushButton("Open guide" if "guide" in preset["name"] else "Review plan")
            button.setAccessibleName(button.text() + " " + preset["name"])
            button.clicked.connect(lambda checked, p=preset: self._apply_preset(p))
            card.layout().addWidget(button)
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
        if self.loading:
            return
        from utils.thread_pool import thread_pool
        self.loading = True
        self.current_plan_label.setText("Detecting active plan…")
        self.current_plan_guid.clear()
        def load():
            return subprocess.run(["powercfg", "/list"], check=True, capture_output=True, text=True,
                                  timeout=5, creationflags=0x08000000).stdout
        thread_pool.run_async(load, on_result=self.show_plans, on_error=lambda error: self.show_plans(""),
                              on_complete=lambda: setattr(self, "loading", False))

    def show_plans(self, output):
        self.system_plans = []
        self.active_guid = None
        self.current_plan_label.setText("Power plan unavailable")
        for line in output.splitlines():
            match = re.search(r'([0-9a-fA-F-]{36})\s+\((.+)\)\s*(\*)?', line)
            if match:
                guid, name, active = match.groups()
                self.system_plans.append({"guid": guid, "name": name, "active": bool(active)})
                if active:
                    self.active_guid = guid
                    self.current_plan_label.setText(name)
                    self.current_plan_guid.setText(guid)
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
            from PyQt6.QtWidgets import QPushButton
            button = QPushButton("Review switch")
            button.setAccessibleName("Review switch to " + plan["name"])
            button.clicked.connect(lambda checked, g=plan["guid"]: self._switch_plan(g))
            card.layout().addWidget(button)
            self.system_plans_layout.addWidget(card)

    def _switch_plan(self, guid):
        window = self.window()
        name = next((p["name"] for p in self.system_plans if p["guid"] == guid), guid)
        window.review_settings({"Plan": name}, f"Switch the active Windows plan to {guid}.",
                               lambda: window.run_change(lambda: window.optimizer.activate_plan(guid), self.refresh_plans))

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
