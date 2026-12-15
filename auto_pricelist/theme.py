ORANGE = "#FF8800"
ORANGE_HOVER = "#E67A00"
ORANGE_LIGHT = "#FFF3E5"
BLACK = "#000000"
WHITE = "#FFFFFF"
GREY_BG = "#F0F0F0"
GREY_LINE = "#E3E3E3"
GREY_TEXT = "#6E6E6E"
GREEN = "#2E9E44"
RED = "#D62D20"

FONT_FAMILY = "Segoe UI"

STYLESHEET = f"""
* {{ font-family: "{FONT_FAMILY}"; font-size: 10pt; color: {BLACK}; }}
QMainWindow, #Root {{ background: {GREY_BG}; }}

#Header {{ background: {WHITE}; border-bottom: 3px solid {ORANGE}; }}
#AppTitle {{ font-size: 18pt; font-weight: 700; }}
#AppSubtitle {{ font-size: 11pt; font-weight: 300; color: {GREY_TEXT}; }}

#Card {{ background: {WHITE}; border: 1px solid {GREY_LINE}; border-radius: 6px; }}
#CardTitle {{ font-size: 12pt; font-weight: 700; }}
#CardHint {{ color: {GREY_TEXT}; font-size: 9pt; }}
#FieldLabel {{ font-weight: 600; font-size: 9pt; letter-spacing: 1px; text-transform: uppercase; }}

QLineEdit, QDateEdit {{
    background: {WHITE}; border: 1px solid #C8C8C8; border-radius: 4px;
    padding: 7px 9px; selection-background-color: {ORANGE};
}}
QLineEdit:focus, QDateEdit:focus {{ border: 1px solid {ORANGE}; }}
QLineEdit[invalid="true"] {{ border: 1px solid {RED}; }}
QDateEdit::drop-down {{ border: none; width: 22px; }}

QPushButton {{
    background: {WHITE}; border: 1px solid {BLACK}; border-radius: 4px;
    padding: 7px 16px; font-weight: 600;
}}
QPushButton:hover {{ background: {GREY_BG}; }}
QPushButton:disabled {{ color: #A0A0A0; border-color: #C8C8C8; }}
QPushButton#Primary {{
    background: {ORANGE}; color: {WHITE}; border: none; font-size: 11pt; padding: 11px 20px;
}}
QPushButton#Primary:hover {{ background: {ORANGE_HOVER}; }}
QPushButton#Primary:disabled {{ background: #FFC48A; color: {WHITE}; }}

QProgressBar {{
    background: {GREY_LINE}; border: none; border-radius: 3px; height: 6px; text-align: center;
}}
QProgressBar::chunk {{ background: {ORANGE}; border-radius: 3px; }}

QPlainTextEdit#Log {{
    background: #FAFAFA; border: 1px solid {GREY_LINE}; border-radius: 4px;
    font-family: Consolas, "Cascadia Mono", monospace; font-size: 9pt; color: #333;
}}

QStatusBar {{ background: {WHITE}; border-top: 1px solid {GREY_LINE}; color: {GREY_TEXT}; }}

#Page {{ background: {GREY_BG}; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px 0 2px 2px; }}
QScrollBar::handle:vertical {{ background: #C8C8C8; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {ORANGE}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QTabWidget#MainTabs::pane {{ border: none; background: {GREY_BG}; }}
QTabWidget#MainTabs QTabBar {{ background: {WHITE}; }}
QTabWidget#MainTabs QTabBar::tab {{
    background: {WHITE}; color: {GREY_TEXT}; padding: 10px 26px; margin-left: 12px;
    border: none; border-bottom: 3px solid transparent; font-weight: 600;
}}
QTabWidget#MainTabs QTabBar::tab:selected {{ color: {BLACK}; border-bottom: 3px solid {ORANGE}; }}
QTabWidget#MainTabs QTabBar::tab:hover {{ color: {BLACK}; }}

QRadioButton#ModeOption {{
    background: {WHITE}; border: 1px solid #C8C8C8; border-radius: 6px; padding: 8px 10px;
    font-size: 9pt; spacing: 8px;
}}
QRadioButton#ModeOption:checked {{ border: 2px solid {ORANGE}; background: {ORANGE_LIGHT}; }}
QRadioButton#ModeOption:disabled {{ color: #A0A0A0; }}
QRadioButton#ModeOption::indicator {{ width: 14px; height: 14px; border-radius: 8px; border: 2px solid #A0A0A0; }}
QRadioButton#ModeOption::indicator:checked {{ border: 4px solid {ORANGE}; background: {WHITE}; }}

QComboBox#LangCombo {{
    background: {WHITE}; border: 1px solid #C8C8C8; border-radius: 4px; padding: 4px 8px; min-width: 90px;
}}
QComboBox#LangCombo:focus {{ border: 1px solid {ORANGE}; }}

#Kpi {{ background: {WHITE}; border: 1px solid {GREY_LINE}; border-left: 4px solid {ORANGE}; border-radius: 4px; }}
#KpiValue {{ font-size: 18pt; font-weight: 700; }}
#KpiLabel {{ font-size: 8pt; font-weight: 600; letter-spacing: 1px; color: {GREY_TEXT}; }}
#EmptyState {{ color: {GREY_TEXT}; font-size: 11pt; padding: 60px; }}

QTableView#ResultTable {{
    background: {WHITE}; alternate-background-color: #F7F7F7; border: 1px solid {GREY_LINE};
    gridline-color: transparent; selection-background-color: {ORANGE_LIGHT}; selection-color: {BLACK};
}}
QTableView#ResultTable QHeaderView::section {{
    background: {BLACK}; color: {WHITE}; font-weight: 600; padding: 6px 8px; border: none;
}}
QTableView#ResultTable QTableCornerButton::section {{ background: {BLACK}; border: none; }}
QTableView#ResultTable QHeaderView::section:vertical {{
    background: {WHITE}; color: {GREY_TEXT}; font-weight: 400; border-right: 1px solid {GREY_LINE};
}}

QCalendarWidget QWidget#qt_calendar_navigationbar {{ background: {ORANGE}; }}
QCalendarWidget QToolButton {{ color: {WHITE}; font-weight: 600; background: transparent; }}
QCalendarWidget QAbstractItemView:enabled {{ selection-background-color: {ORANGE}; selection-color: {WHITE}; }}
"""
