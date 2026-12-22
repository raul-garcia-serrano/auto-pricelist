"""Light / dark themes of the interface. Excel documents always use the fixed brand colours below."""
from __future__ import annotations

from dataclasses import dataclass

# Brand colours (also used by the generated Excel files – independent of the UI theme)
ORANGE = "#FF8800"
ORANGE_HOVER = "#E67A00"
BLACK = "#000000"
WHITE = "#FFFFFF"
GREY_TEXT = "#6E6E6E"
RED = "#D62D20"

FONT_FAMILY = "Segoe UI"

LIGHT, DARK = "light", "dark"


@dataclass(frozen=True)
class Palette:
    name: str
    window: str        # page background
    surface: str       # cards, header, dialogs
    input: str         # line edits, combos, cards (mode options)
    text: str          # main text (high contrast on surface/input)
    muted: str         # secondary text (≥ 4.5:1 on surface)
    line: str          # separators and card borders
    border: str        # input borders
    accent_soft: str   # selected option background
    zebra: str         # alternate table rows
    log_bg: str
    table_head: str    # results table header background (text is always white)
    disabled: str
    logo_text: str     # colour for the black parts of the B&R logo


PALETTES = {
    LIGHT: Palette(LIGHT, window="#F0F0F0", surface="#FFFFFF", input="#FFFFFF", text="#000000", muted="#5F5F5F",
                   line="#E3E3E3", border="#C8C8C8", accent_soft="#FFF3E5", zebra="#F7F7F7", log_bg="#FAFAFA",
                   table_head="#000000", disabled="#A0A0A0", logo_text="#000000"),
    DARK: Palette(DARK, window="#161616", surface="#212121", input="#2B2B2B", text="#F2F2F2", muted="#B4B4B4",
                  line="#3A3A3A", border="#555555", accent_soft="#3D2A12", zebra="#282828", log_bg="#1A1A1A",
                  table_head="#000000", disabled="#7A7A7A", logo_text="#FFFFFF"),
}

current: Palette = PALETTES[LIGHT]


def _arrow_icon(colour: str) -> str:
    """Small down-arrow SVG in the theme colour (written to %TEMP%; Qt stylesheets need a file path)."""
    import os
    import tempfile

    path = os.path.join(tempfile.gettempdir(), f"autopricelist_arrow_{colour.lstrip('#')}.svg")
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="6" viewBox="0 0 10 6">'
                    f'<path d="M0 0 L5 6 L10 0 Z" fill="{colour}"/></svg>')
    return path.replace("\\", "/")


def stylesheet(p: Palette) -> str:
    return f"""
* {{ font-family: "{FONT_FAMILY}"; font-size: 10pt; color: {p.text}; }}
QMainWindow, #Root, #Page {{ background: {p.window}; }}
QDialog, QMessageBox, QInputDialog {{ background: {p.surface}; }}
QMessageBox QLabel, QInputDialog QLabel {{ color: {p.text}; background: transparent; }}
QToolTip {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.border}; }}

#Header {{ background: {p.surface}; border-bottom: 3px solid {ORANGE}; }}
#HeaderSep {{ background: {p.line}; }}
#AppTitle {{ font-size: 18pt; font-weight: 700; }}
#AppSubtitle {{ font-size: 11pt; font-weight: 300; color: {p.muted}; }}

#Card {{ background: {p.surface}; border: 1px solid {p.line}; border-radius: 6px; }}
#CardAccent {{ background: {ORANGE}; border-radius: 2px; }}
#CardTitle {{ font-size: 12pt; font-weight: 700; }}
#CardHint {{ color: {p.muted}; font-size: 9pt; }}
#FieldLabel {{ font-weight: 600; font-size: 9pt; letter-spacing: 1px; }}

QLineEdit, QDateEdit, QComboBox {{
    background: {p.input}; color: {p.text}; border: 1px solid {p.border}; border-radius: 4px;
    padding: 7px 9px; selection-background-color: {ORANGE}; selection-color: {WHITE};
}}
QLineEdit:focus, QDateEdit:focus, QComboBox:focus {{ border: 1px solid {ORANGE}; }}
QLineEdit:disabled, QDateEdit:disabled, QComboBox:disabled {{ color: {p.disabled}; }}
QDateEdit::drop-down, QComboBox::drop-down {{ border: none; width: 22px; }}
QDateEdit::down-arrow, QComboBox::down-arrow {{ image: url("{_arrow_icon(p.muted)}"); width: 10px; height: 6px; }}
QComboBox QAbstractItemView {{
    background: {p.input}; color: {p.text}; border: 1px solid {p.border};
    selection-background-color: {ORANGE}; selection-color: {WHITE}; outline: none;
}}
QComboBox#LangCombo {{ padding: 4px 8px; min-width: 90px; }}

QPushButton {{
    background: {p.input}; color: {p.text}; border: 1px solid {p.text}; border-radius: 4px;
    padding: 7px 16px; font-weight: 600; min-width: 80px;
}}
QPushButton:hover {{ background: {p.accent_soft}; border-color: {ORANGE}; }}
QPushButton:default {{ border: 2px solid {ORANGE}; }}
QPushButton:disabled {{ color: {p.disabled}; border-color: {p.border}; }}
QPushButton#Primary {{
    background: {ORANGE}; color: {WHITE}; border: none; font-size: 11pt; padding: 11px 20px;
}}
QPushButton#Primary:hover {{ background: {ORANGE_HOVER}; }}
QPushButton#Primary:disabled {{ background: {p.accent_soft}; color: {p.disabled}; }}

QProgressBar {{ background: {p.line}; border: none; border-radius: 3px; height: 6px; }}
QProgressBar::chunk {{ background: {ORANGE}; border-radius: 3px; }}

QPlainTextEdit#Log {{
    background: {p.log_bg}; color: {p.text}; border: 1px solid {p.line}; border-radius: 4px;
    font-family: Consolas, "Cascadia Mono", monospace; font-size: 9pt;
}}

QStatusBar {{ background: {p.surface}; border-top: 1px solid {p.line}; color: {p.muted}; }}
QStatusBar QLabel {{ color: {p.muted}; }}

QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px 0 2px 2px; }}
QScrollBar::handle:vertical {{ background: {p.border}; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {ORANGE}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}

QTabWidget#MainTabs::pane {{ border: none; background: {p.window}; }}
QTabWidget#MainTabs QTabBar {{ background: {p.surface}; }}
QTabWidget#MainTabs QTabBar::tab {{
    background: {p.surface}; color: {p.muted}; padding: 10px 26px; margin-left: 12px;
    border: none; border-bottom: 3px solid transparent; font-weight: 600;
}}
QTabWidget#MainTabs QTabBar::tab:selected {{ color: {p.text}; border-bottom: 3px solid {ORANGE}; }}
QTabWidget#MainTabs QTabBar::tab:hover {{ color: {p.text}; }}

QRadioButton#ModeOption {{
    background: {p.input}; color: {p.text}; border: 1px solid {p.border}; border-radius: 6px;
    padding: 8px 10px; font-size: 9pt; spacing: 8px;
}}
QRadioButton#ModeOption:checked {{ border: 2px solid {ORANGE}; background: {p.accent_soft}; }}
QRadioButton#ModeOption:disabled {{ color: {p.disabled}; }}
QRadioButton#ModeOption::indicator {{
    width: 14px; height: 14px; border-radius: 8px; border: 2px solid {p.muted}; background: {p.input};
}}
QRadioButton#ModeOption::indicator:checked {{ border: 4px solid {ORANGE}; background: {p.input}; }}

#Kpi {{ background: {p.surface}; border: 1px solid {p.line}; border-left: 4px solid {ORANGE}; border-radius: 4px; }}
#KpiValue {{ font-size: 18pt; font-weight: 700; }}
#KpiLabel {{ font-size: 8pt; font-weight: 600; letter-spacing: 1px; color: {p.muted}; }}
#EmptyState {{ color: {p.muted}; font-size: 11pt; padding: 60px; }}

QTableView#ResultTable {{
    background: {p.surface}; color: {p.text}; alternate-background-color: {p.zebra};
    border: 1px solid {p.line}; gridline-color: transparent;
    selection-background-color: {p.accent_soft}; selection-color: {p.text};
}}
QTableView#ResultTable QHeaderView::section {{
    background: {p.table_head}; color: {WHITE}; font-weight: 600; padding: 6px 8px; border: none;
}}
QTableView#ResultTable QTableCornerButton::section {{ background: {p.table_head}; border: none; }}

QCalendarWidget QWidget {{ alternate-background-color: {p.zebra}; }}
QCalendarWidget QWidget#qt_calendar_navigationbar {{ background: {ORANGE}; }}
QCalendarWidget QToolButton {{ color: {WHITE}; font-weight: 600; background: transparent; }}
QCalendarWidget QMenu {{ background: {p.input}; color: {p.text}; }}
QCalendarWidget QSpinBox {{ background: {p.input}; color: {p.text}; }}
QCalendarWidget QAbstractItemView:enabled {{
    background: {p.input}; color: {p.text};
    selection-background-color: {ORANGE}; selection-color: {WHITE};
}}
QCalendarWidget QAbstractItemView:disabled {{ color: {p.disabled}; }}

QPushButton#HelpButton {{ min-width: 0; padding: 4px 12px; border-radius: 13px; border: 1px solid {ORANGE}; }}
#TourBubble {{
    background: {p.surface}; border: 1px solid {p.line}; border-top: 4px solid {ORANGE}; border-radius: 8px;
}}
#TourBubble QLabel {{ background: transparent; }}
#TourCounter {{ color: {ORANGE}; font-size: 8pt; font-weight: 700; letter-spacing: 1px; }}
#TourTitle {{ color: {p.text}; font-size: 13pt; font-weight: 700; }}
#TourText {{ color: {p.text}; font-size: 10pt; }}
#TourDots {{ color: {ORANGE}; font-size: 7pt; letter-spacing: 2px; }}
QPushButton#TourSkip {{ background: transparent; border: none; color: {p.muted}; min-width: 0; padding: 7px 4px; }}
QPushButton#TourSkip:hover {{ color: {p.text}; text-decoration: underline; }}
QPushButton#TourNext {{ background: {ORANGE}; color: {WHITE}; border: none; }}
QPushButton#TourNext:hover {{ background: {ORANGE_HOVER}; }}
"""


def step_badge_colors(state: str) -> tuple[str, str, str]:
    """(background, text, border) of the progress step badges for the current theme."""
    p = current
    return {
        "pending": (p.input, p.muted, p.border),
        "running": (ORANGE, WHITE, ORANGE),
        "done": (p.text, p.surface, p.text),
        "error": (RED, WHITE, RED),
        "todo": (p.input, ORANGE, ORANGE),
    }[state]


def apply(app, name: str) -> Palette:
    """Apply palette + stylesheet to the whole application (dialogs and message boxes included)."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QPalette

    global current
    current = PALETTES.get(name, PALETTES[LIGHT])
    p = current
    pal = QPalette()
    roles = {
        QPalette.Window: p.surface, QPalette.WindowText: p.text, QPalette.Base: p.input,
        QPalette.AlternateBase: p.zebra, QPalette.Text: p.text, QPalette.Button: p.input,
        QPalette.ButtonText: p.text, QPalette.ToolTipBase: p.surface, QPalette.ToolTipText: p.text,
        QPalette.PlaceholderText: p.muted, QPalette.Highlight: ORANGE, QPalette.HighlightedText: WHITE,
        QPalette.Link: ORANGE, QPalette.BrightText: WHITE,
    }
    for role, colour in roles.items():
        pal.setColor(role, QColor(colour))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        pal.setColor(QPalette.Disabled, role, QColor(p.disabled))
    app.setPalette(pal)
    try:  # Qt ≥ 6.8: also the native title bars of windows and dialogs
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark if p.name == DARK else Qt.ColorScheme.Light)
    except AttributeError:
        pass
    app.setStyleSheet(stylesheet(p))
    return p


def logo_svg(path: str) -> bytes:
    """B&R logo with its black parts recoloured for the current theme (orange stays orange)."""
    with open(path, "rb") as f:
        data = f.read()
    if current.logo_text.upper() != "#000000":
        data = data.replace(b"<svg ", f'<svg fill="{current.logo_text}" '.encode(), 1)
    return data
