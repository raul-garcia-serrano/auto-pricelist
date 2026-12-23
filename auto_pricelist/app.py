from __future__ import annotations

import sys
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

import pandas as pd
from PySide6.QtCore import (QAbstractTableModel, QDate, QDir, QModelIndex, QSettings, QSortFilterProxyModel,
                            QStandardPaths, Qt, QThread, QTimer, QUrl, Signal)
from PySide6.QtGui import QDesktopServices, QIcon, QRegularExpressionValidator
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QButtonGroup, QComboBox, QDateEdit, QFileDialog, QFrame, QGridLayout,
    QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QRadioButton, QScrollArea, QSizePolicy, QStackedWidget, QTableView, QTabWidget,
    QVBoxLayout,
    QWidget,
)

from auto_pricelist import APP_NAME, APP_ORG, APP_VERSION, theme
from auto_pricelist.config import MODE_CONSUMPTION, MODE_UNIT
from auto_pricelist.i18n import DEFAULT_LANG, LANGUAGES, tr
from auto_pricelist.pipeline import (STEPS, Cancelled, JobContext, JobParams, JobResult, Step, cleanup,
                                     demo_steps, manual_hint, mark_manual, prepare_resume)
from auto_pricelist.pricelist import DESC, LEAD_DAYS, LEAD_WEEKS, PRICE, REF, TOTAL, UNITS
from auto_pricelist.tour import Tour, TourStep
from auto_pricelist.resources import asset_path

LOGO_RATIO = 186.72 / 130.29
APP_USER_MODEL_ID = "BR.AutoPricelist"


# ---------------------------------------------------------------- widgets
class StepRow(QWidget):
    STATUS_TEXT = {"pending": None, "running": "st_running", "done": "st_done", "error": "st_error",
                   "todo": "st_todo"}

    def __init__(self, index: int, key: str):
        super().__init__()
        self.index, self.key, self.state, self.lang = index, key, "pending", DEFAULT_LANG
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 3, 0, 3)
        lay.setSpacing(12)
        self.badge = QLabel(str(index), alignment=Qt.AlignCenter)
        self.badge.setFixedSize(26, 26)
        self.title = QLabel()
        self.status = QLabel(objectName="CardHint")
        lay.addWidget(self.badge)
        lay.addWidget(self.title, 1)
        lay.addWidget(self.status)
        self.set_state("pending")

    def retranslate(self, lang: str) -> None:
        self.lang = lang
        self.title.setText(tr(lang, f"step_{self.key}"))
        self.set_state(self.state)

    def set_state(self, state: str) -> None:
        self.state = state
        bg, fg, border = theme.step_badge_colors(state)
        text_key = self.STATUS_TEXT[state]
        self.badge.setText("✓" if state == "done" else ("!" if state == "error" else str(self.index)))
        self.badge.setStyleSheet(f"background:{bg}; color:{fg}; border:2px solid {border}; border-radius:13px;"
                                 "font-weight:700; font-size:9pt;")
        self.title.setStyleSheet("font-weight:600;" if state == "running" else "")
        self.status.setText(tr(self.lang, text_key) if text_key else "")


class ModeOption(QRadioButton):
    """Radio button rendered as a selectable card with a hint line."""

    def __init__(self):
        super().__init__()
        self.setObjectName("ModeOption")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(54)


class PricelistModel(QAbstractTableModel):
    def __init__(self):
        super().__init__()
        self.df = pd.DataFrame()
        self.headers: list[str] = []
        self.keys: list[str] = []

    def set_data(self, df: pd.DataFrame, lang: str) -> None:
        self.beginResetModel()
        self.df = df.reset_index(drop=True)
        labels = {REF: "col_ref", DESC: "col_desc", UNITS: "col_units", PRICE: "col_price", TOTAL: "col_total",
                  LEAD_DAYS: "col_lead_days", LEAD_WEEKS: "col_lead_weeks"}
        self.keys = list(df.columns)
        # Long lead time headers on two lines so they don't squeeze the description column
        self.headers = [tr(lang, labels[k]).replace(" (", "\n(") if k in (LEAD_DAYS, LEAD_WEEKS)
                        else tr(lang, labels[k]) for k in self.keys]
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.df)

    def columnCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.keys)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid():
            return None
        key = self.keys[index.column()]
        value = self.df.iat[index.row(), index.column()]
        lead = key in (LEAD_DAYS, LEAD_WEEKS)
        if role == Qt.DisplayRole:
            if key in (PRICE, TOTAL):
                return f"{value:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")
            if lead:
                return "" if pd.isna(value) else f"{value:g}".replace(".", ",")
            return str(value)
        if role == Qt.UserRole:
            return (-1 if pd.isna(value) else float(value)) if lead else value
        if role == Qt.TextAlignmentRole:
            return int((Qt.AlignRight if key in (UNITS, PRICE, TOTAL) or lead else Qt.AlignLeft) | Qt.AlignVCenter)
        if role == Qt.FontRole and key == REF:
            from PySide6.QtGui import QFont
            f = QFont()
            f.setBold(True)
            return f
        return None

    def headerData(self, section: int, orientation, role: int = Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.headers[section]
        if role == Qt.DisplayRole and orientation == Qt.Vertical:
            return str(section + 1)
        return None


class KpiCard(QFrame):
    def __init__(self):
        super().__init__(objectName="Kpi")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 12, 18, 12)
        lay.setSpacing(2)
        self.value = QLabel(objectName="KpiValue")
        self.label = QLabel(objectName="KpiLabel")
        lay.addWidget(self.value)
        lay.addWidget(self.label)

    def set(self, label: str, value: str) -> None:
        self.label.setText(label.upper())
        self.value.setText(value)


# ---------------------------------------------------------------- worker
class Worker(QThread):
    step_changed = Signal(int, str)
    log = Signal(str)
    confirm_request = Signal(str, str)
    choose_request = Signal(str, str, list)
    error_request = Signal(str, str, str)
    finished_job = Signal(bool, str, object)

    def __init__(self, params: JobParams, steps: list[Step], start: int = 0):
        super().__init__()
        self.params, self.steps, self.start_index = params, steps, start
        self._answer = None
        self._answered = threading.Event()

    def answer(self, value) -> None:
        self._answer = value
        self._answered.set()

    def _ask(self, signal, *args):
        self._answered.clear()
        signal.emit(*args)
        self._answered.wait()
        return self._answer

    def run(self) -> None:
        import pythoncom
        pythoncom.CoInitialize()
        ctx = JobContext(self.params, self.log.emit,
                         lambda title, text: bool(self._ask(self.confirm_request, title, text)),
                         lambda title, text, options: self._ask(self.choose_request, title, text, options))
        try:
            if self.start_index:
                try:
                    prepare_resume(ctx, self.start_index)
                except Exception as exc:
                    self.log.emit(traceback.format_exc())
                    self.step_changed.emit(self.start_index, "error")
                    self.finished_job.emit(False, str(exc), None)
                    return
            i = self.start_index
            for j in range(i):
                self.step_changed.emit(j, "done")
            while i < len(self.steps):
                step = self.steps[i]
                self.step_changed.emit(i, "running")
                ctx.data.pop("current", None)
                ctx.data["step_started"] = time.time()
                try:
                    step.run(ctx)
                except Cancelled as exc:
                    self.step_changed.emit(i, "error")
                    self.finished_job.emit(False, str(exc), None)
                    return
                except Exception as exc:
                    self.step_changed.emit(i, "error")
                    self.log.emit(traceback.format_exc())
                    step_name = tr(self.params.lang, f"step_{step.key}")
                    hint = manual_hint(ctx)
                    decision = self._ask(self.error_request, step_name, str(exc), hint or "")
                    if decision == "retry":
                        self.log.emit(tr(self.params.lang, "log_retry", step=step_name))
                        continue
                    if decision == "manual" and hint:
                        try:
                            mark_manual(ctx)
                        except Exception as finish_exc:
                            self.log.emit(str(finish_exc))
                        continue  # run the step again: completed actions are skipped
                    self.finished_job.emit(False, tr(self.params.lang, "finished_error", step=step_name, err=exc),
                                           None)
                    return
                self.step_changed.emit(i, "done")
                i += 1
            self.finished_job.emit(True, tr(self.params.lang, "finished_ok"), ctx.data.get("result"))
        finally:
            cleanup(ctx)


# ---------------------------------------------------------------- main window
class MainWindow(QMainWindow):
    def __init__(self, demo: bool = False, dev: bool = False):
        super().__init__()
        self.demo = demo
        self.dev = dev
        self.log_path: Path | None = None
        self.worker: Worker | None = None
        self.result: JobResult | None = None
        self.settings = QSettings(APP_ORG, APP_NAME)
        self.lang = self.settings.value("language", DEFAULT_LANG, str)
        if self.lang not in LANGUAGES:
            self.lang = DEFAULT_LANG

        self.setWindowTitle(f"{APP_NAME} · B&R")
        self.setWindowIcon(QIcon(asset_path("app-icon.ico")))
        self.setMinimumSize(1060, 640)
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1120, screen.width() - 40), min(860, screen.height() - 40))

        root = QWidget(objectName="Root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._build_header())

        self.tabs = QTabWidget(objectName="MainTabs")
        self.tabs.setDocumentMode(True)
        self.tabs.addTab(self._build_process_page(), "")
        self.tabs.addTab(self._build_results_page(), "")
        outer.addWidget(self.tabs, 1)
        self.setCentralWidget(root)

        self.retranslate()
        self.tour = Tour(self, self._tour_steps(), lambda: self.lang, self._tour_closed)

    # ---------- guided tour ----------
    def _tour_steps(self) -> list[TourStep]:
        def form(*widgets: QWidget):
            def before():
                self.tabs.setCurrentIndex(0)
                self.form_scroll.ensureWidgetVisible(widgets[-1], 0, 40)
                self.form_scroll.ensureWidgetVisible(widgets[0], 0, 40)
            return before

        on_process = lambda: self.tabs.setCurrentIndex(0)  # noqa: E731
        return [
            TourStep("welcome", lambda: [], on_process),
            TourStep("customer", lambda: [self.lbl_customer, self.customer], form(self.lbl_customer, self.customer)),
            TourStep("period", lambda: [self.lbl_period, self.date_from, self.date_to],
                     form(self.lbl_period, self.date_to)),
            TourStep("mode", lambda: [self.lbl_mode, self.mode_unit, self.mode_consumption],
                     form(self.lbl_mode, self.mode_consumption)),
            TourStep("review", lambda: [self.lbl_review, self.review_no, self.review_yes],
                     form(self.lbl_review, self.review_yes)),
            TourStep("leadtime", lambda: [self.lbl_leadtime, self.leadtime_yes, self.leadtime_no],
                     form(self.lbl_leadtime, self.leadtime_no)),
            TourStep("output", lambda: [self.lbl_output, self.output_dir, self.browse_btn],
                     form(self.lbl_output, self.browse_btn)),
            TourStep("run", lambda: [self.run_btn], form(self.run_btn)),
            TourStep("progress", lambda: self.rows + [self.progress], on_process),
            TourStep("recovery", lambda: [self.lbl_log, self.log], on_process),
            TourStep("results", lambda: [self.res_card], lambda: self.tabs.setCurrentIndex(1)),
            TourStep("settings", lambda: [self.help_btn, self.theme_combo, self.lang_combo], on_process),
        ]

    def show_tour(self) -> None:
        self.tour.start()

    def _tour_closed(self) -> None:
        self.tabs.setCurrentIndex(0)
        self.settings.setValue("tour_seen", True)

    # ---------- construction ----------
    def _build_header(self) -> QWidget:
        header = QFrame(objectName="Header")
        header.setFixedHeight(96)
        lay = QHBoxLayout(header)
        lay.setContentsMargins(28, 12, 28, 12)
        lay.setSpacing(20)
        self.logo = QSvgWidget()
        self.logo.load(theme.logo_svg(asset_path("logo-bnr.svg")))
        self.logo.setFixedSize(int(64 * LOGO_RATIO), 64)
        lay.addWidget(self.logo)
        sep = QFrame(objectName="HeaderSep")
        sep.setFixedSize(1, 48)
        lay.addWidget(sep)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        titles.addStretch()
        titles.addWidget(QLabel("Auto-Pricelist", objectName="AppTitle"))
        self.subtitle = QLabel(objectName="AppSubtitle")
        titles.addWidget(self.subtitle)
        titles.addStretch()
        lay.addLayout(titles, 1)

        self.lang_label = QLabel(objectName="CardHint")
        self.lang_combo = QComboBox(objectName="LangCombo")
        for code, name in LANGUAGES.items():
            self.lang_combo.addItem(name, code)
        self.lang_combo.setCurrentIndex(list(LANGUAGES).index(self.lang))
        self.lang_combo.currentIndexChanged.connect(self._on_language)
        self.theme_label = QLabel(objectName="CardHint")
        self.theme_combo = QComboBox(objectName="LangCombo")
        for code in (theme.LIGHT, theme.DARK):
            self.theme_combo.addItem("", code)
        self.theme_combo.setCurrentIndex(1 if theme.current.name == theme.DARK else 0)
        self.theme_combo.currentIndexChanged.connect(self._on_theme)
        right = QVBoxLayout()
        right.setSpacing(4)
        right.addStretch()
        row = QHBoxLayout()
        self.help_btn = QPushButton(objectName="HelpButton")
        self.help_btn.setCursor(Qt.PointingHandCursor)
        self.help_btn.clicked.connect(self.show_tour)
        row.addWidget(self.help_btn)
        row.addSpacing(12)
        row.addWidget(self.theme_label)
        row.addWidget(self.theme_combo)
        row.addSpacing(12)
        row.addWidget(self.lang_label)
        row.addWidget(self.lang_combo)
        right.addLayout(row)
        ver = QLabel(f"v{APP_VERSION}", objectName="CardHint", alignment=Qt.AlignRight)
        right.addWidget(ver)
        right.addStretch()
        lay.addLayout(right)
        return header

    def _card(self) -> tuple[QFrame, QVBoxLayout, QLabel, QLabel]:
        card = QFrame(objectName="Card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(24, 20, 24, 24)
        lay.setSpacing(6)
        head = QHBoxLayout()
        accent = QFrame(objectName="CardAccent")
        accent.setFixedSize(4, 20)
        title = QLabel(objectName="CardTitle")
        head.addWidget(accent)
        head.addWidget(title, 1)
        lay.addLayout(head)
        hint = QLabel(objectName="CardHint", wordWrap=True)
        lay.addWidget(hint)
        lay.addSpacing(10)
        return card, lay, title, hint

    def _build_process_page(self) -> QWidget:
        page = QWidget(objectName="Page")
        body = QHBoxLayout(page)
        body.setContentsMargins(24, 20, 24, 20)
        body.setSpacing(20)
        self.form_scroll = self._scrollable(self._build_form_card())
        body.addWidget(self.form_scroll, 5)
        body.addWidget(self._build_progress_card(), 4)
        return page

    @staticmethod
    def _scrollable(widget: QWidget) -> QScrollArea:
        """Scroll the form instead of clipping it on small/scaled screens (e.g. laptop at 125 %)."""
        area = QScrollArea(widgetResizable=True, frameShape=QFrame.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        area.viewport().setAutoFillBackground(False)
        widget.setAttribute(Qt.WA_StyledBackground, True)
        area.setWidget(widget)
        area.setMinimumWidth(540)
        return area

    def _build_form_card(self) -> QWidget:
        card, lay, self.form_title, self.form_hint = self._card()

        # Customer and period on one row so the whole form fits without scrolling
        top = QGridLayout()
        top.setHorizontalSpacing(12)
        top.setVerticalSpacing(4)
        self.lbl_customer = QLabel(objectName="FieldLabel")
        self.customer = QLineEdit()
        self.customer.setValidator(QRegularExpressionValidator(r"[A-Za-z0-9]{1,10}"))
        self.customer.setText(self.settings.value("last_customer", "", str))
        self.lbl_period = QLabel(objectName="FieldLabel")
        today = QDate.currentDate()
        self.date_from = self._date_edit(today.addYears(-1))
        self.date_to = self._date_edit(today)
        top.addWidget(self.lbl_customer, 0, 0)
        top.addWidget(self.lbl_period, 0, 1, 1, 2)
        top.addWidget(self.customer, 1, 0)
        top.addWidget(self.date_from, 1, 1)
        top.addWidget(self.date_to, 1, 2)
        for col, stretch in enumerate((4, 3, 3)):
            top.setColumnStretch(col, stretch)
        lay.addLayout(top)
        lay.addSpacing(6)

        self.lbl_mode = QLabel(objectName="FieldLabel")
        lay.addWidget(self.lbl_mode)
        modes = QHBoxLayout()
        modes.setSpacing(10)
        self.mode_group = QButtonGroup(self)
        self.mode_unit, self.mode_consumption = ModeOption(), ModeOption()
        for btn, mode in ((self.mode_unit, MODE_UNIT), (self.mode_consumption, MODE_CONSUMPTION)):
            btn.setProperty("mode", mode)
            self.mode_group.addButton(btn)
            modes.addWidget(btn, 1)
        (self.mode_consumption if self.settings.value("mode", MODE_UNIT, str) == MODE_CONSUMPTION
         else self.mode_unit).setChecked(True)
        lay.addLayout(modes)
        lay.addSpacing(6)

        self.lbl_review = QLabel(objectName="FieldLabel")
        lay.addWidget(self.lbl_review)
        reviews = QHBoxLayout()
        reviews.setSpacing(10)
        self.review_group = QButtonGroup(self)
        self.review_no, self.review_yes = ModeOption(), ModeOption()
        for btn, value in ((self.review_no, False), (self.review_yes, True)):
            btn.setProperty("review", value)
            self.review_group.addButton(btn)
            reviews.addWidget(btn, 1)
        (self.review_yes if self.settings.value("review_prices", False, bool) else self.review_no).setChecked(True)
        lay.addLayout(reviews)
        lay.addSpacing(6)

        self.lbl_leadtime = QLabel(objectName="FieldLabel")
        lay.addWidget(self.lbl_leadtime)
        leads = QHBoxLayout()
        leads.setSpacing(10)
        self.leadtime_group = QButtonGroup(self)
        self.leadtime_yes, self.leadtime_no = ModeOption(), ModeOption()
        for btn, value in ((self.leadtime_yes, True), (self.leadtime_no, False)):
            btn.setProperty("leadtime", value)
            self.leadtime_group.addButton(btn)
            leads.addWidget(btn, 1)
        (self.leadtime_yes if self.settings.value("lead_times", True, bool) else self.leadtime_no).setChecked(True)
        lay.addLayout(leads)
        lay.addSpacing(6)

        self.lbl_output = QLabel(objectName="FieldLabel")
        lay.addWidget(self.lbl_output)
        row = QHBoxLayout()
        default_dir = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        self.output_dir = QLineEdit(QDir.toNativeSeparators(self.settings.value("last_output_dir", default_dir, str)))
        self.browse_btn = QPushButton()
        self.browse_btn.clicked.connect(self._browse)
        row.addWidget(self.output_dir, 1)
        row.addWidget(self.browse_btn)
        lay.addLayout(row)

        lay.addStretch()
        lay.addSpacing(10)
        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self.lbl_start = QLabel(objectName="FieldLabel")
        self.start_combo = QComboBox(objectName="LangCombo")
        for i in range(len(STEPS)):
            self.start_combo.addItem("", i)
        if self.dev:
            dev_box = QVBoxLayout()
            dev_box.setSpacing(2)
            dev_box.addWidget(self.lbl_start)
            dev_box.addWidget(self.start_combo)
            buttons.addLayout(dev_box, 1)
        else:
            self.lbl_start.hide()
            self.start_combo.hide()
        self.open_btn = QPushButton()
        self.open_btn.clicked.connect(self._open_output)
        self.open_btn.setMinimumHeight(44)
        buttons.addWidget(self.open_btn)
        self.run_btn = QPushButton(objectName="Primary")
        self.run_btn.setCursor(Qt.PointingHandCursor)
        self.run_btn.clicked.connect(self._start)
        buttons.addWidget(self.run_btn, 1)
        buttons.setAlignment(self.open_btn, Qt.AlignBottom)
        buttons.setAlignment(self.run_btn, Qt.AlignBottom)
        lay.addLayout(buttons)
        return card

    def _date_edit(self, value: QDate) -> QDateEdit:
        d = QDateEdit(value)
        d.setCalendarPopup(True)
        d.setDisplayFormat("dd.MM.yyyy")
        return d

    def _build_progress_card(self) -> QWidget:
        card, lay, self.progress_title, self.progress_hint = self._card()
        self.rows = [StepRow(i, s.key) for i, s in enumerate(STEPS, start=1)]
        for r in self.rows:
            lay.addWidget(r)
        lay.addSpacing(6)
        self.progress = QProgressBar(maximum=len(STEPS), textVisible=False)
        self.progress.setFixedHeight(6)
        lay.addWidget(self.progress)
        lay.addSpacing(6)
        self.lbl_log = QLabel(objectName="FieldLabel")
        lay.addWidget(self.lbl_log)
        self.log = QPlainTextEdit(objectName="Log", readOnly=True)
        self.log.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        lay.addWidget(self.log, 1)
        return card

    def _build_results_page(self) -> QWidget:
        page = QWidget(objectName="Page")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(24, 20, 24, 20)
        card, lay, self.res_title, self.res_hint = self._card()
        self.res_card = card
        outer.addWidget(card)

        self.res_stack = QStackedWidget()
        self.res_empty = QLabel(objectName="EmptyState", alignment=Qt.AlignCenter, wordWrap=True)
        self.res_stack.addWidget(self.res_empty)

        content = QWidget()
        c = QVBoxLayout(content)
        c.setContentsMargins(0, 0, 0, 0)
        c.setSpacing(12)
        kpis = QHBoxLayout()
        kpis.setSpacing(12)
        self.kpi_items, self.kpi_units, self.kpi_total = KpiCard(), KpiCard(), KpiCard()
        for k in (self.kpi_items, self.kpi_units, self.kpi_total):
            kpis.addWidget(k, 1)
        c.addLayout(kpis)

        tools = QHBoxLayout()
        self.search = QLineEdit(objectName="Search")
        self.search.textChanged.connect(self._filter)
        self.res_open_xlsx = QPushButton(objectName="Primary")
        self.res_open_xlsx.setCursor(Qt.PointingHandCursor)
        self.res_open_xlsx.clicked.connect(self._open_result)
        self.res_open_dir = QPushButton()
        self.res_open_dir.clicked.connect(self._open_result_dir)
        tools.addWidget(self.search, 1)
        tools.addWidget(self.res_open_dir)
        tools.addWidget(self.res_open_xlsx)
        c.addLayout(tools)

        self.model = PricelistModel()
        self.proxy = QSortFilterProxyModel(filterCaseSensitivity=Qt.CaseInsensitive, filterKeyColumn=-1)
        self.proxy.setSortRole(Qt.UserRole)
        self.proxy.setSourceModel(self.model)
        self.table = QTableView(objectName="ResultTable")
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setDefaultSectionSize(28)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setHighlightSections(False)
        c.addWidget(self.table, 1)
        self.res_file = QLabel(objectName="CardHint")
        c.addWidget(self.res_file)
        self.res_stack.addWidget(content)
        lay.addWidget(self.res_stack, 1)
        return page

    # ---------- i18n ----------
    def t(self, key: str, **kw) -> str:
        return tr(self.lang, key, **kw)

    def _on_theme(self) -> None:
        name = self.theme_combo.currentData()
        self.settings.setValue("theme", name)
        theme.apply(QApplication.instance(), name)
        self.logo.load(theme.logo_svg(asset_path("logo-bnr.svg")))
        for r in self.rows:
            r.set_state(r.state)

    def _on_language(self) -> None:
        self.lang = self.lang_combo.currentData()
        self.settings.setValue("language", self.lang)
        self.retranslate()

    def retranslate(self) -> None:
        t = self.t
        self.subtitle.setText(t("app_subtitle"))
        self.lang_label.setText(t("language"))
        self.theme_label.setText(t("theme"))
        self.theme_combo.setItemText(0, t("theme_light"))
        self.theme_combo.setItemText(1, t("theme_dark"))
        self.tabs.setTabText(0, t("tab_process"))
        self.tabs.setTabText(1, t("tab_results"))
        self.form_title.setText(t("card_form"))
        self.form_hint.setText(t("card_form_hint"))
        self.lbl_customer.setText(t("customer").upper())
        self.customer.setPlaceholderText(t("customer_ph"))
        self.lbl_period.setText(t("period").upper())
        self.date_from.setToolTip(t("from"))
        self.date_to.setToolTip(t("to"))
        self.lbl_mode.setText(t("mode").upper())
        self.mode_unit.setText(f"{t('mode_unit')}\n{t('mode_unit_hint')}")
        self.mode_consumption.setText(f"{t('mode_consumption')}\n{t('mode_consumption_hint')}")
        self.lbl_review.setText(t("review").upper())
        self.review_no.setText(f"{t('review_no')}\n{t('review_no_hint')}")
        self.review_yes.setText(f"{t('review_yes')}\n{t('review_yes_hint')}")
        self.lbl_leadtime.setText(t("leadtime").upper())
        self.leadtime_yes.setText(f"{t('leadtime_yes')}\n{t('leadtime_yes_hint')}")
        self.leadtime_no.setText(f"{t('leadtime_no')}\n{t('leadtime_no_hint')}")
        self.help_btn.setText(t("help"))
        self.help_btn.setToolTip(t("help_tip"))
        self.lbl_output.setText(t("output_dir").upper())
        self.browse_btn.setText(t("browse"))
        busy = bool(self.worker and self.worker.isRunning())
        self.run_btn.setText(t("running") if busy else t("run"))
        self.open_btn.setText(t("open_folder"))
        self.progress_title.setText(t("card_progress"))
        self.progress_hint.setText(t("card_progress_hint"))
        self.lbl_log.setText(t("log").upper())
        for r in self.rows:
            r.retranslate(self.lang)
        self.lbl_start.setText(t("dev_start").upper())
        for i, s in enumerate(STEPS):
            self.start_combo.setItemText(i, f"{i + 1}. {t('step_' + s.key)}")
        self.res_title.setText(t("tab_results"))
        self.res_empty.setText(t("res_empty"))
        self.search.setPlaceholderText(t("res_search"))
        self.res_open_xlsx.setText(t("res_open"))
        self.res_open_dir.setText(t("open_folder"))
        self._refresh_results()
        if hasattr(self, "tour"):
            self.tour.refresh()
        if not busy:
            self.statusBar().showMessage(t("demo") if self.demo else (t("dev_mode") if self.dev else t("ready")))

    # ---------- results ----------
    def _refresh_results(self) -> None:
        r = self.result
        if r is None:
            self.res_hint.setText("")
            self.res_stack.setCurrentIndex(0)
            return
        t = self.t
        consumption = r.mode == MODE_CONSUMPTION
        self.res_hint.setText(f"{r.customer_name} · {r.customer} · "
                              f"{t('mode_consumption') if consumption else t('mode_unit')}")
        self.model.set_data(r.pricelist, self.lang)
        self.table.horizontalHeader().setSortIndicator(-1, Qt.AscendingOrder)
        self.proxy.sort(-1)  # keep the price list order (alphabetical / by revenue)
        self.kpi_items.set(t("res_items"), f"{len(r.pricelist)}")
        self.kpi_units.setVisible(consumption)
        self.kpi_total.setVisible(consumption)
        if consumption:
            self.kpi_units.set(t("res_units"), f"{int(r.pricelist[UNITS].sum()):,}".replace(",", "."))
            total = f"{r.pricelist[TOTAL].sum():,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")
            self.kpi_total.set(t("res_total"), total)
        self.res_file.setText(f"{t('res_file')}: {QDir.toNativeSeparators(str(r.path))}")
        header = self.table.horizontalHeader()
        for i, key in enumerate(self.model.keys):
            header.setSectionResizeMode(i, QHeaderView.Stretch if key == DESC else QHeaderView.ResizeToContents)
        self.res_stack.setCurrentIndex(1)

    def _filter(self, text: str) -> None:
        self.proxy.setFilterFixedString(text)

    def _open_result(self) -> None:
        if self.result:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.result.path)))

    def _open_result_dir(self) -> None:
        if self.result:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.result.path.parent)))

    # ---------- actions ----------
    def _browse(self) -> None:
        d = QFileDialog.getExistingDirectory(self, self.t("output_dir"), self.output_dir.text())
        if d:
            self.output_dir.setText(QDir.toNativeSeparators(d))

    def _open_output(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.output_dir.text()))

    def _append_log(self, text: str) -> None:
        line = f"{datetime.now():%H:%M:%S}  {text}"
        self.log.appendPlainText(line)
        if self.log_path:
            try:
                with self.log_path.open("a", encoding="utf-8") as f:
                    f.write(line + "\n")
            except OSError:
                pass

    def _new_log_file(self, customer: str) -> None:
        folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)) / "logs"
        try:
            folder.mkdir(parents=True, exist_ok=True)
            self.log_path = folder / f"{datetime.now():%Y%m%d_%H%M%S}_{customer}.log"
        except OSError:
            self.log_path = None

    def _mode(self) -> str:
        return self.mode_group.checkedButton().property("mode")

    def _validate(self) -> JobParams | None:
        errors = []
        customer = self.customer.text().strip()
        if not customer:
            errors.append(self.t("err_customer"))
        d_from, d_to = self.date_from.date().toPython(), self.date_to.date().toPython()
        if d_from > d_to:
            errors.append(self.t("err_dates"))
        out_text = self.output_dir.text().strip()
        out = Path(out_text)
        if not out_text:
            errors.append(self.t("err_folder"))
        else:
            try:
                out.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                errors.append(self.t("err_folder_use", err=exc))
        if errors:
            QMessageBox.warning(self, APP_NAME, "\n".join(errors))
            return None
        return JobParams(customer, d_from, d_to, out, self.lang, self._mode(),
                         bool(self.review_group.checkedButton().property("review")),
                         bool(self.leadtime_group.checkedButton().property("leadtime")))

    def _start(self) -> None:
        params = self._validate()
        if not params:
            return
        self.settings.setValue("last_customer", params.customer)
        self.settings.setValue("last_output_dir", str(params.output_dir))
        self.settings.setValue("mode", params.mode)
        self.settings.setValue("review_prices", params.review_prices)
        self.settings.setValue("lead_times", params.lead_times)

        for r in self.rows:
            r.set_state("pending")
        self.progress.setValue(0)
        self.log.clear()
        self._new_log_file(params.customer)
        if self.log_path:
            self._append_log(self.t("log_file", path=self.log_path))
        mode_name = self.t("mode_consumption" if params.mode == MODE_CONSUMPTION else "mode_unit")
        self._append_log(self.t("log_job", customer=params.customer, d_from=f"{params.date_from:%d.%m.%Y}",
                                d_to=f"{params.date_to:%d.%m.%Y}", mode=mode_name.lower(), out=params.output_dir))

        start = self.start_combo.currentData() if self.dev else 0
        self.worker = Worker(params, demo_steps() if self.demo else STEPS, start)
        self.worker.step_changed.connect(self._on_step)
        self.worker.log.connect(self._append_log)
        self.worker.confirm_request.connect(self._on_confirm)
        self.worker.choose_request.connect(self._on_choose)
        self.worker.error_request.connect(self._on_error)
        self.worker.finished_job.connect(self._on_finished)
        self._set_busy(True)
        self.worker.start()

    def _on_step(self, index: int, state: str) -> None:
        self.rows[index].set_state(state)
        if state == "done":
            self.progress.setValue(index + 1)
        text_key = StepRow.STATUS_TEXT[state]
        status = self.t(text_key) if text_key else ""
        self.statusBar().showMessage(f"{self.t('step_' + STEPS[index].key)}: {status}")

    def _bring_to_front(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _on_confirm(self, title: str, text: str) -> None:
        # Price review: IQ › Calculation is in front; show a small always-on-top box without raising the
        # main window so the user can work in IQ and press «Continue» when done.
        box = QMessageBox(QMessageBox.Information, title, text)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        box.setWindowIcon(self.windowIcon())
        ok = box.addButton(self.t("confirm_ok"), QMessageBox.AcceptRole)
        box.addButton(self.t("confirm_cancel"), QMessageBox.RejectRole)
        box.setDefaultButton(ok)
        box.exec()
        self.worker.answer(box.clickedButton() is ok)

    def _on_error(self, step: str, error: str, hint: str) -> None:
        """A step failed: let the user retry, finish the action by hand and continue, or cancel.
        Always on top without raising the main window, so SAP/Salesforce/IQ stay usable behind it."""
        text = self.t("err_text", step=step, err=error)
        if hint:
            text += "\n\n" + self.t("err_manual_intro") + "\n" + hint
        box = QMessageBox(QMessageBox.Warning, self.t("err_title"), text)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        box.setWindowIcon(self.windowIcon())
        retry = box.addButton(self.t("btn_retry"), QMessageBox.AcceptRole)
        manual = box.addButton(self.t("btn_manual"), QMessageBox.YesRole) if hint else None
        box.addButton(self.t("confirm_cancel"), QMessageBox.RejectRole)
        box.setDefaultButton(retry)
        box.exec()
        clicked = box.clickedButton()
        self.worker.answer("retry" if clicked is retry else "manual" if manual and clicked is manual else "cancel")

    def _on_choose(self, title: str, text: str, options: list) -> None:
        self._bring_to_front()
        dlg = QInputDialog(self)
        dlg.setWindowTitle(title)
        dlg.setLabelText(text)
        dlg.setComboBoxItems(options)
        dlg.setOkButtonText(self.t("choose_ok"))
        dlg.setCancelButtonText(self.t("confirm_cancel"))
        dlg.resize(560, dlg.height())
        self.worker.answer(dlg.textValue() if dlg.exec() else None)

    def _on_finished(self, ok: bool, message: str, result) -> None:
        self._set_busy(False)
        self._append_log(message)
        self.statusBar().showMessage(message)
        if ok and result is not None:
            self.result = result
            self._refresh_results()
            self.tabs.setCurrentIndex(1)
        self._bring_to_front()
        (QMessageBox.information if ok else QMessageBox.warning)(self, APP_NAME, message)

    def _set_busy(self, busy: bool) -> None:
        for w in (self.run_btn, self.customer, self.date_from, self.date_to, self.output_dir, self.browse_btn,
                  self.mode_unit, self.mode_consumption, self.review_no, self.review_yes, self.lang_combo,
                  self.start_combo):
            w.setEnabled(not busy)
        self.run_btn.setText(self.t("running") if busy else self.t("run"))

    def closeEvent(self, event) -> None:
        if self.worker and self.worker.isRunning():
            if QMessageBox.question(self, APP_NAME, self.t("busy_exit")) != QMessageBox.Yes:
                event.ignore()
                return
        super().closeEvent(event)


def main() -> int:
    if "--selftest" in sys.argv:
        return _selftest()
    # Own taskbar identity: otherwise Windows groups the window under pythonw.exe and shows the Python icon.
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(asset_path("app-icon.ico")))
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_ORG)
    app.setStyle("Fusion")
    theme.apply(app, QSettings(APP_ORG, APP_NAME).value("theme", theme.LIGHT, str))
    win = MainWindow(demo="--demo" in sys.argv, dev="--dev" in sys.argv)

    def report_unexpected(exc_type, exc, tb):
        # Without a console (pythonw) unexpected UI errors would be invisible: log and show them.
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        try:
            win._append_log(text)
        except Exception:
            pass
        QMessageBox.critical(win, APP_NAME, f"{exc_type.__name__}: {exc}")

    sys.excepthook = report_unexpected
    win.show()
    _set_taskbar_identity(int(win.winId()))
    if "--tour" in sys.argv or not win.settings.value("tour_seen", False, bool):
        QTimer.singleShot(500, win.show_tour)  # first run: guide new users automatically
    return app.exec()


def _selftest() -> int:
    """Build check of the packaged app: import every module and write both price list types to %TEMP%.
    Catches dependencies missing from the bundle (e.g. Pillow, needed by openpyxl for the logo)."""
    import tempfile
    from datetime import date

    log = Path(tempfile.gettempdir()) / "autopricelist_selftest.log"
    try:
        import auto_pricelist.analysis  # noqa: F401
        import auto_pricelist.iq  # noqa: F401
        import auto_pricelist.salesforce  # noqa: F401
        import auto_pricelist.sap  # noqa: F401
        from auto_pricelist.pricelist import PricelistInfo, build_pricelist, write_pricelist

        app = QApplication(sys.argv)  # noqa: F841 – needed to render the logo
        items = pd.DataFrame({"ref": ["X20BM11", "X20TB12"], "desc": ["Bus module", "Terminal block"],
                              "price": [5.71, 3.57]})
        info = PricelistInfo("000000", "Selftest", date.today(), date.today())
        for mode in (MODE_UNIT, MODE_CONSUMPTION):
            target = Path(tempfile.gettempdir()) / f"autopricelist_selftest_{mode}.xlsx"
            write_pricelist(build_pricelist(items, {"X20BM11": 3, "X20TB12": 7}, mode, lead_times={"X20BM11": 12}),
                            info, mode, "es", target)
            target.unlink()
        log.write_text("OK", encoding="utf-8")
        return 0
    except Exception:
        log.write_text(traceback.format_exc(), encoding="utf-8")
        return 1


def _set_taskbar_identity(hwnd: int) -> None:
    """Give the taskbar button our icon. Windows 11 ignores the window icon for an explicit AppUserModelID
    without a shortcut and shows a generic one, unless the window declares its relaunch icon.

    Plain ctypes on purpose: pywin32's propsys.SHGetPropertyStoreForWindow crashed the process
    (access violation, not catchable) on Python 3.14.
    """
    import ctypes
    import uuid
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                    ("Data4", ctypes.c_ubyte * 8)]

        @classmethod
        def of(cls, text: str) -> "GUID":
            return cls.from_buffer_copy(uuid.UUID(text).bytes_le)

    class PROPERTYKEY(ctypes.Structure):
        _fields_ = [("fmtid", GUID), ("pid", wintypes.DWORD)]

    class PROPVARIANT(ctypes.Structure):
        _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                    ("r3", ctypes.c_ushort), ("pwszVal", ctypes.c_wchar_p), ("pad", ctypes.c_void_p)]

    VT_LPWSTR = 31
    fmtid = GUID.of("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3")  # PKEY_AppUserModel_*
    if getattr(sys, "frozen", False):  # installed .exe: relaunch itself, icon embedded in the exe
        command, icon = f'"{sys.executable}"', f"{sys.executable},0"
    else:
        command = f'"{Path(sys.executable).with_name("pythonw.exe")}" -m auto_pricelist'
        icon = f"{Path(asset_path('app-icon.ico')).resolve()},0"
    values = [(5, APP_USER_MODEL_ID),                                            # ID
              (2, command),                                                      # RelaunchCommand
              (4, APP_NAME),                                                     # RelaunchDisplayNameResource
              (3, icon)]                                                         # RelaunchIconResource
    try:
        store = ctypes.c_void_p()
        iid = GUID.of("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")  # IID_IPropertyStore
        shell32 = ctypes.windll.shell32
        shell32.SHGetPropertyStoreForWindow.argtypes = [wintypes.HWND, ctypes.POINTER(GUID),
                                                        ctypes.POINTER(ctypes.c_void_p)]
        if shell32.SHGetPropertyStoreForWindow(hwnd, ctypes.byref(iid), ctypes.byref(store)) != 0 or not store:
            return
        vtable = ctypes.cast(ctypes.cast(store, ctypes.POINTER(ctypes.c_void_p))[0],
                             ctypes.POINTER(ctypes.c_void_p))
        set_value = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, ctypes.POINTER(PROPERTYKEY),
                                       ctypes.POINTER(PROPVARIANT))(vtable[6])
        commit = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p)(vtable[7])
        release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtable[2])
        try:
            for pid, text in values:
                key = PROPERTYKEY(fmtid, pid)
                value = PROPVARIANT(vt=VT_LPWSTR, pwszVal=text)
                set_value(store, ctypes.byref(key), ctypes.byref(value))
            commit(store)
        finally:
            release(store)
    except Exception:
        pass  # cosmetic only
