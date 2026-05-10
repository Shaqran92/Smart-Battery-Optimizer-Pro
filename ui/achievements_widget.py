"""
Achievements Widget - Gamification with badges, XP, levels, and streaks
"""
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QGridLayout, QProgressBar
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

from ui.custom_widgets import ModernCard
from ui.theme import Colors, Fonts, SCROLLBAR_STYLE

logger = logging.getLogger(__name__)


BADGES = [
    {"id": "first_opt", "name": "First Optimize", "icon": "⚡", "desc": "Run your first optimization"},
    {"id": "power_saver", "name": "Power Saver", "icon": "🔋", "desc": "Use power saver mode for 1 hour"},
    {"id": "night_owl", "name": "Night Owl", "icon": "🦉", "desc": "Use the app after midnight"},
    {"id": "early_bird", "name": "Early Bird", "icon": "🐦", "desc": "Use the app before 6 AM"},
    {"id": "streak_3", "name": "3-Day Streak", "icon": "🔥", "desc": "Use the app 3 days in a row"},
    {"id": "streak_7", "name": "Weekly Warrior", "icon": "🏅", "desc": "Use the app 7 days in a row"},
    {"id": "streak_30", "name": "Monthly Master", "icon": "👑", "desc": "Use the app 30 days in a row"},
    {"id": "health_check", "name": "Health Inspector", "icon": "🩺", "desc": "Run a battery health check"},
    {"id": "profile_5", "name": "Profile Pro", "icon": "👤", "desc": "Create 5 battery profiles"},
    {"id": "ai_user", "name": "AI Explorer", "icon": "🤖", "desc": "View AI Insights page"},
    {"id": "temp_check", "name": "Cool Operator", "icon": "❄️", "desc": "Keep CPU below 50°C for 1 hour"},
    {"id": "reporter", "name": "Reporter", "icon": "📊", "desc": "Generate 3 reports"},
    {"id": "scheduler", "name": "Scheduler", "icon": "📅", "desc": "Schedule 3 tasks"},
    {"id": "full_charge", "name": "Fully Charged", "icon": "🔌", "desc": "Charge to 100%"},
    {"id": "low_survivor", "name": "Low Power Survivor", "icon": "⚠️", "desc": "Survive below 5% battery"},
    {"id": "dark_mode", "name": "Dark Side", "icon": "🌙", "desc": "Enable dark mode"},
    {"id": "all_pages", "name": "Explorer", "icon": "🗺️", "desc": "Visit all pages"},
    {"id": "speedrun", "name": "Speed Optimizer", "icon": "🏎️", "desc": "Optimize in under 10 seconds"},
    {"id": "battery_80", "name": "Sweet Spot", "icon": "🎯", "desc": "Keep battery between 20-80% for a day"},
    {"id": "champion", "name": "Champion", "icon": "🏆", "desc": "Earn all other badges"},
]

LEVELS = [
    (0, "Beginner"), (100, "Novice"), (300, "Intermediate"),
    (600, "Advanced"), (1000, "Expert"), (1500, "Master"),
    (2500, "Guru"), (4000, "Legend"),
]


class BadgeCard(QFrame):
    """A single badge/achievement card"""

    def __init__(self, badge, earned=False, parent=None):
        super().__init__(parent)
        self.setFixedSize(150, 140)
        border = Colors.WARNING if earned else Colors.BORDER
        bg = Colors.BG_CARD if earned else Colors.BG_PRIMARY

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 12px;
            }}
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(10, 12, 10, 10)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon = QLabel(badge["icon"])
        icon.setFont(QFont("Segoe UI Emoji", 28))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(f"background: transparent; color: {'white' if earned else Colors.TEXT_MUTED};")
        layout.addWidget(icon)

        name = QLabel(badge["name"])
        name.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM, QFont.Weight.DemiBold))
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setStyleSheet(
            f"color: {Colors.TEXT_PRIMARY if earned else Colors.TEXT_MUTED}; background: transparent;"
        )
        name.setWordWrap(True)
        layout.addWidget(name)

        desc = QLabel(badge["desc"])
        desc.setFont(QFont(Fonts.FAMILY, 7))
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setStyleSheet(f"color: {Colors.TEXT_MUTED}; background: transparent;")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        self.setLayout(layout)


class AchievementsWidget(QWidget):
    """Gamification page with badges, XP, levels, and streaks"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.data_path = Path.home() / ".battery_optimizer" / "achievements.json"
        self.data = self._load_data()
        self._record_login()
        self.init_ui()

    def _load_data(self):
        default = {
            "xp": 0, "earned": [], "streak": 0,
            "last_login": None, "total_logins": 0,
        }
        try:
            if self.data_path.exists():
                return {**default, **json.loads(self.data_path.read_text())}
        except Exception:
            pass
        return default

    def _save_data(self):
        try:
            self.data_path.parent.mkdir(parents=True, exist_ok=True)
            self.data_path.write_text(json.dumps(self.data, indent=2, default=str))
        except Exception as e:
            logger.error(f"Error saving achievements: {e}")

    def _record_login(self):
        today = datetime.now().date().isoformat()
        last = self.data.get("last_login")
        if last and last == today:
            return
        if last:
            try:
                last_date = datetime.fromisoformat(last).date()
                if (datetime.now().date() - last_date).days == 1:
                    self.data["streak"] = self.data.get("streak", 0) + 1
                elif (datetime.now().date() - last_date).days > 1:
                    self.data["streak"] = 1
            except Exception:
                self.data["streak"] = 1
        else:
            self.data["streak"] = 1

        self.data["last_login"] = today
        self.data["total_logins"] = self.data.get("total_logins", 0) + 1
        self.data["xp"] = self.data.get("xp", 0) + 10

        # Auto-earn streak badges
        streak = self.data["streak"]
        if streak >= 3:
            self.earn_badge("streak_3")
        if streak >= 7:
            self.earn_badge("streak_7")
        if streak >= 30:
            self.earn_badge("streak_30")

        now = datetime.now().hour
        if now >= 0 and now < 5:
            self.earn_badge("night_owl")
        if now >= 4 and now < 6:
            self.earn_badge("early_bird")
        self._save_data()

    def earn_badge(self, badge_id):
        if badge_id not in self.data["earned"]:
            self.data["earned"].append(badge_id)
            self.data["xp"] = self.data.get("xp", 0) + 50
            self._save_data()

    def _get_level(self):
        xp = self.data.get("xp", 0)
        level_name = "Beginner"
        level_idx = 0
        for i, (threshold, name) in enumerate(LEVELS):
            if xp >= threshold:
                level_name = name
                level_idx = i
        next_threshold = LEVELS[level_idx + 1][0] if level_idx + 1 < len(LEVELS) else LEVELS[-1][0]
        current_threshold = LEVELS[level_idx][0]
        return level_name, level_idx + 1, xp, current_threshold, next_threshold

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
        header = QLabel("Achievements")
        header.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_3XL, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
        layout.addWidget(header)

        # Stats card
        stats_card = ModernCard()
        stats_layout = QHBoxLayout(stats_card)
        stats_layout.setContentsMargins(24, 20, 24, 20)
        stats_layout.setSpacing(24)

        level_name, level_num, xp, curr_thresh, next_thresh = self._get_level()

        # Level display
        level_col = QVBoxLayout()
        level_col.setSpacing(4)
        level_label = QLabel(f"Level {level_num}")
        level_label.setFont(QFont(Fonts.FAMILY, 18, QFont.Weight.Bold))
        level_label.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
        level_col.addWidget(level_label)

        level_name_lbl = QLabel(level_name)
        level_name_lbl.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_MD))
        level_name_lbl.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
        level_col.addWidget(level_name_lbl)
        stats_layout.addLayout(level_col)

        # XP progress
        xp_col = QVBoxLayout()
        xp_col.setSpacing(6)
        xp_label = QLabel(f"{xp} XP")
        xp_label.setFont(QFont(Fonts.FAMILY, 13, QFont.Weight.Bold))
        xp_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
        xp_col.addWidget(xp_label)

        xp_bar = QProgressBar()
        xp_bar.setFixedHeight(10)
        progress = int(((xp - curr_thresh) / max(next_thresh - curr_thresh, 1)) * 100)
        xp_bar.setValue(min(progress, 100))
        xp_bar.setTextVisible(False)
        xp_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {Colors.BG_INPUT};
                border: none; border-radius: 5px;
            }}
            QProgressBar::chunk {{
                background-color: {Colors.ACCENT};
                border-radius: 5px;
            }}
        """)
        xp_col.addWidget(xp_bar)

        next_lbl = QLabel(f"{next_thresh - xp} XP to next level")
        next_lbl.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_XS))
        next_lbl.setStyleSheet(f"color: {Colors.TEXT_MUTED}; background: transparent;")
        xp_col.addWidget(next_lbl)
        stats_layout.addLayout(xp_col, 1)

        # Quick stats
        for label, value in [
            ("Stage", f"🔥 {self.data['streak']}d"),
            ("Badges", f"🏆 {len(self.data['earned'])}/{len(BADGES)}"),
            ("Logins", f"📅 {self.data.get('total_logins', 0)}"),
        ]:
            stat_col = QVBoxLayout()
            stat_col.setSpacing(2)
            stat_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
            val = QLabel(value)
            val.setFont(QFont(Fonts.FAMILY, 14, QFont.Weight.Bold))
            val.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
            val.setAlignment(Qt.AlignmentFlag.AlignCenter)
            stat_col.addWidget(val)
            lbl = QLabel(label)
            lbl.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_XS))
            lbl.setStyleSheet(f"color: {Colors.TEXT_MUTED}; background: transparent;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            stat_col.addWidget(lbl)
            stats_layout.addLayout(stat_col)

        layout.addWidget(stats_card)

        # Badges
        earned_label = QLabel("Badges")
        earned_label.setFont(QFont(Fonts.FAMILY, 14, QFont.Weight.DemiBold))
        earned_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
        layout.addWidget(earned_label)

        grid = QGridLayout()
        grid.setSpacing(10)
        earned_set = set(self.data.get("earned", []))
        # Earned first, then locked
        sorted_badges = sorted(BADGES, key=lambda b: b["id"] not in earned_set)
        for i, badge in enumerate(sorted_badges):
            card = BadgeCard(badge, earned=badge["id"] in earned_set)
            grid.addWidget(card, i // 5, i % 5)
        layout.addLayout(grid)

        layout.addStretch()
        content.setLayout(layout)
        scroll.setWidget(content)

        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.setLayout(outer)
