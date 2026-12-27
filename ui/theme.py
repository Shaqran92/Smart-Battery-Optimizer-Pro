"""
Theme Module - Centralized design tokens and reusable stylesheet fragments.
All colors, fonts, spacings, and shared styles live here for consistency.
"""


# ── Color Palette ────────────────────────────────────────────────────────────
class Colors:
    # Base
    BG_PRIMARY = "#0b1120"       # Main background, deepened
    BG_SECONDARY = "#111827"     # Sidebar / panels
    BG_CARD = "#151e2d"          # Card backgrounds
    BG_CARD_HOVER = "#1a2435"    # Card hover state
    BG_INPUT = "#0d1526"         # Input fields / text areas
    BG_ELEVATED = "#1c2539"      # Elevated surfaces (popups, dropdowns)

    # Borders
    BORDER = "#1e293b"           # Default border
    BORDER_LIGHT = "#253248"     # Slightly brighter border
    BORDER_ACTIVE = "#00b4d8"    # Active / focused border

    # Accent
    ACCENT = "#00b4d8"           # Primary accent (modern cyan)
    ACCENT_LIGHT = "#48cae4"     # Lighter accent for hover
    ACCENT_GLOW = "rgba(0, 180, 216, 0.15)"  # Glow / selection bg
    ACCENT_GLOW_STRONG = "rgba(0, 180, 216, 0.25)"

    # Text
    TEXT_PRIMARY = "#e2e8f0"     # Primary text (slightly warm white)
    TEXT_SECONDARY = "#94a3b8"   # Secondary text
    TEXT_MUTED = "#a5b6cc"       # Muted / disabled text
    TEXT_ACCENT = "#00b4d8"      # Accent-colored text

    # Status
    SUCCESS = "#22c55e"
    WARNING = "#f59e0b"
    ERROR = "#ef4444"
    INFO = "#3b82f6"

    # Chart palette
    CHART_1 = "#00b4d8"
    CHART_2 = "#22c55e"
    CHART_3 = "#f59e0b"
    CHART_4 = "#8b5cf6"
    CHART_5 = "#ef4444"
    CHART_6 = "#06b6d4"


class Fonts:
    FAMILY = "Segoe UI"
    MONO = "Cascadia Code, Consolas, monospace"
    SIZE_XS = 8
    SIZE_SM = 9
    SIZE_MD = 10
    SIZE_LG = 12
    SIZE_XL = 14
    SIZE_2XL = 18
    SIZE_3XL = 24


class Spacing:
    XS = 4
    SM = 8
    MD = 12
    LG = 16
    XL = 20
    XXL = 24


# ── Reusable Stylesheet Fragments ────────────────────────────────────────────

SCROLLBAR_STYLE = f"""
    QScrollArea {{ border: none; background: transparent; }}
    QScrollBar:vertical {{
        border: none;
        background-color: {Colors.BG_PRIMARY};
        width: 6px;
        margin: 4px 2px;
        border-radius: 3px;
    }}
    QScrollBar::handle:vertical {{
        background-color: {Colors.BORDER};
        min-height: 30px;
        border-radius: 3px;
    }}
    QScrollBar::handle:vertical:hover {{
        background-color: {Colors.ACCENT};
    }}
    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical,
    QScrollBar::sub-page:vertical {{ background: none; }}
"""

CARD_STYLE = f"""
    ModernCard {{
        background-color: {Colors.BG_CARD};
        border-radius: 14px;
        border: 1px solid {Colors.BORDER};
    }}
    ModernCard:hover {{
        border: 1px solid {Colors.BORDER_LIGHT};
    }}
"""

TABLE_STYLE = f"""
    QTableWidget {{
        background-color: {Colors.BG_CARD};
        border: none;
        border-radius: 10px;
        gridline-color: {Colors.BORDER};
        color: {Colors.TEXT_PRIMARY};
        font-family: '{Fonts.FAMILY}';
        font-size: {Fonts.SIZE_MD}px;
        selection-background-color: {Colors.ACCENT_GLOW};
    }}
    QTableWidget::item {{
        padding: 8px 12px;
        border-bottom: 1px solid {Colors.BORDER};
    }}
    QTableWidget::item:selected {{
        background-color: {Colors.ACCENT_GLOW};
        color: {Colors.TEXT_PRIMARY};
    }}
    QHeaderView::section {{
        background-color: {Colors.BG_SECONDARY};
        color: {Colors.TEXT_SECONDARY};
        padding: 10px 12px;
        border: none;
        border-bottom: 2px solid {Colors.ACCENT};
        font-weight: 600;
        font-family: '{Fonts.FAMILY}';
        font-size: {Fonts.SIZE_SM}px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }}
"""

COMBOBOX_STYLE = f"""
    QComboBox {{
        background-color: {Colors.BG_INPUT};
        color: {Colors.TEXT_PRIMARY};
        border: 1px solid {Colors.BORDER};
        border-radius: 8px;
        padding: 6px 14px;
        font-family: '{Fonts.FAMILY}';
        font-size: {Fonts.SIZE_MD}px;
        min-height: 20px;
    }}
    QComboBox:hover {{ border: 1px solid {Colors.ACCENT}; }}
    QComboBox:focus {{ border: 1px solid {Colors.ACCENT}; }}
    QComboBox::drop-down {{ border: none; width: 28px; }}
    QComboBox::down-arrow {{ image: none; border: none; }}
    QComboBox QAbstractItemView {{
        background-color: {Colors.BG_ELEVATED};
        color: {Colors.TEXT_PRIMARY};
        border: 1px solid {Colors.BORDER};
        border-radius: 6px;
        selection-background-color: {Colors.ACCENT_GLOW};
        padding: 4px;
        outline: none;
    }}
"""

INPUT_STYLE = f"""
    QTextEdit, QPlainTextEdit {{
        background-color: {Colors.BG_INPUT};
        color: {Colors.TEXT_SECONDARY};
        border: 1px solid {Colors.BORDER};
        border-radius: 10px;
        padding: 12px;
        font-family: {Fonts.MONO};
        font-size: {Fonts.SIZE_MD}px;
        selection-background-color: {Colors.ACCENT_GLOW};
    }}
    QTextEdit:focus, QPlainTextEdit:focus {{
        border: 1px solid {Colors.ACCENT};
    }}
"""

TOOLTIP_STYLE = f"""
    QToolTip {{
        background-color: {Colors.BG_ELEVATED};
        color: {Colors.TEXT_PRIMARY};
        border: 1px solid {Colors.BORDER};
        border-radius: 6px;
        padding: 6px 10px;
        font-family: '{Fonts.FAMILY}';
        font-size: {Fonts.SIZE_SM}px;
    }}
"""

# ── Helper Functions ─────────────────────────────────────────────────────────

def page_header_style():
    """Standard page header label style"""
    return f"color: {Colors.TEXT_PRIMARY}; background: transparent;"

def section_title_style():
    """Section title within a page"""
    return f"color: {Colors.ACCENT}; background: transparent;"

def subtitle_style():
    """Page subtitle / description text style"""
    return f"color: {Colors.TEXT_SECONDARY}; background: transparent;"

def muted_style():
    """Muted / helper text style"""
    return f"color: {Colors.TEXT_MUTED}; background: transparent;"

def status_color(status):
    """Get color for a status string"""
    return {
        "pass": Colors.SUCCESS,
        "success": Colors.SUCCESS,
        "warning": Colors.WARNING,
        "warn": Colors.WARNING,
        "fail": Colors.ERROR,
        "error": Colors.ERROR,
        "info": Colors.INFO,
        "critical": Colors.ERROR,
    }.get(status.lower(), Colors.TEXT_SECONDARY)
