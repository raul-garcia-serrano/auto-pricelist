"""Final customer price list built from the IQ "Export to Excel" file (sensitive data removed)."""
from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.page import PageMargins

from auto_pricelist import theme
from auto_pricelist.config import MODE_CONSUMPTION
from auto_pricelist.i18n import tr
from auto_pricelist.resources import asset_path

IQ_POS = "Pos"
IQ_MATERIAL = "Material-No."
IQ_TEXT = "Short text"
IQ_SP = "SP"  # header in the export is "SP\n [€]"

# Language-independent column names of the price list DataFrame
REF, DESC, UNITS, PRICE, TOTAL = "ref", "desc", "units", "price", "total"
LEAD_DAYS, LEAD_WEEKS = "lead_days", "lead_weeks"
WORKING_DAYS_PER_WEEK = 5


@dataclass
class PricelistInfo:
    customer: str
    customer_name: str
    date_from: date
    date_to: date
    currency: str = "EUR"


def read_iq_export(path: Path) -> tuple[dict[str, str], pd.DataFrame]:
    """Return (metadata, items[pos, ref, desc, price]) from the IQ calculation export."""
    raw = pd.read_excel(path, header=None, dtype=object)
    header_row = next(i for i, row in raw.iterrows()
                      if any(str(v).strip() == IQ_MATERIAL for v in row.values))
    meta = {str(raw.iat[i, 0]).strip(): str(raw.iat[i, 1]).strip()
            for i in range(header_row) if pd.notna(raw.iat[i, 0]) and pd.notna(raw.iat[i, 1])}

    headers = [str(h).split("\n")[0].strip() if pd.notna(h) else "" for h in raw.iloc[header_row]]
    headers[0] = headers[0] or IQ_POS
    table = raw.iloc[header_row + 1:].copy()
    table.columns = headers
    table = table[table[IQ_MATERIAL].notna() & table[IQ_SP].notna()]
    items = pd.DataFrame({
        "pos": table[headers[0]].astype(str).str.strip(),
        REF: table[IQ_MATERIAL].astype(str).str.strip(),
        DESC: table[IQ_TEXT].fillna("").astype(str).str.strip(),
        PRICE: pd.to_numeric(table[IQ_SP], errors="coerce"),
    }).dropna(subset=[PRICE]).reset_index(drop=True)
    return meta, items


def build_pricelist(items: pd.DataFrame, units_by_ref: dict[str, int], mode: str,
                    exclude_zero_prices: bool = True, lead_times: dict[str, int] | None = None) -> pd.DataFrame:
    """Price list rows. With `lead_times` (working days per reference, from SAP ZMM03) two columns are added:
    lead time in working days and in weeks (references without lead time are left empty)."""
    df = items[[REF, DESC, PRICE]].drop_duplicates(subset=[REF]).copy()
    if exclude_zero_prices:
        df = df[df[PRICE] > 0]
    if mode == MODE_CONSUMPTION:
        df[UNITS] = df[REF].map(units_by_ref).fillna(0).astype(int)
        df[TOTAL] = (df[UNITS] * df[PRICE]).round(2)
        df = df.sort_values([TOTAL, REF], ascending=[False, True])[[REF, DESC, UNITS, PRICE, TOTAL]]
    else:
        df = df.sort_values(REF, key=lambda s: s.str.upper())
    if lead_times is not None:
        by_ref = {str(k).strip().upper(): v for k, v in lead_times.items()}
        days = pd.to_numeric(df[REF].str.strip().str.upper().map(by_ref), errors="coerce")
        df[LEAD_DAYS] = days.astype("Int64")
        df[LEAD_WEEKS] = (days / WORKING_DAYS_PER_WEEK).round(1)
    return df.reset_index(drop=True)


def safe_filename(text: str) -> str:
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", text)
    return re.sub(r"\s+", " ", text).strip(" .")


def pricelist_filename(info: PricelistInfo, lang: str) -> str:
    parts = [tr(lang, "doc_prefix"), info.customer_name, info.customer]
    return safe_filename(" ".join(p for p in parts if p)) + ".xlsx"


def _logo_png(target: Path, height_px: int = 90) -> Path:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    _ = QGuiApplication.instance() or QGuiApplication([])
    renderer = QSvgRenderer(asset_path("logo-bnr.svg"))
    size = renderer.defaultSize()
    width = round(size.width() * height_px / size.height())
    img = QImage(width, height_px, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    painter = QPainter(img)
    renderer.render(painter)
    painter.end()
    img.save(str(target))
    return target


def write_pricelist(df: pd.DataFrame, info: PricelistInfo, mode: str, lang: str, target: Path) -> Path:
    consumption = mode == MODE_CONSUMPTION
    columns = [(REF, "col_ref", 24), (DESC, "col_desc", 52)]
    if consumption:
        columns += [(UNITS, "col_units", 12), (PRICE, "col_price", 22), (TOTAL, "col_total", 20)]
    else:
        columns += [(PRICE, "col_price", 20)]
    lead = LEAD_DAYS in df.columns
    if lead:
        columns += [(LEAD_DAYS, "col_lead_days", 22), (LEAD_WEEKS, "col_lead_weeks", 20)]
    letters = [chr(ord("B") + i) for i in range(len(columns))]
    first, last_col = letters[0], letters[-1]
    numeric = {UNITS, PRICE, TOTAL, LEAD_DAYS, LEAD_WEEKS}
    money = '#,##0.00 "€"'

    wb = Workbook()
    ws = wb.active
    ws.title = tr(lang, "doc_sheet")
    ws.sheet_view.showGridLines = False

    orange = theme.ORANGE.lstrip("#")
    grey = theme.GREY_TEXT.lstrip("#")
    black_fill = PatternFill("solid", fgColor="000000")
    zebra = PatternFill("solid", fgColor="F7F7F7")
    thin = Side(style="thin", color="E3E3E3")
    font = "Segoe UI"

    ws.column_dimensions["A"].width = 2
    for letter, (_, _, width) in zip(letters, columns):
        ws.column_dimensions[letter].width = width

    # Header block: logo, title, customer data
    logo_file = Path(tempfile.gettempdir()) / f"autopricelist_logo_{os.getpid()}.png"
    _logo_png(logo_file)
    logo = XLImage(str(logo_file))
    logo.width, logo.height = round(logo.width * 0.7), round(logo.height * 0.7)
    ws.add_image(logo, "B2")
    for r, h in {1: 10, 2: 30, 3: 20, 4: 16, 5: 16, 6: 10}.items():
        ws.row_dimensions[r].height = h

    title_col = letters[1]
    ws[f"{title_col}2"] = tr(lang, "doc_title_consumption" if consumption else "doc_title")
    ws[f"{title_col}2"].font = Font(name=font, size=18, bold=True)
    ws[f"{title_col}3"] = info.customer_name
    ws[f"{title_col}3"].font = Font(name=font, size=12, color=grey)

    details = [f"{tr(lang, 'doc_customer')}: {info.customer}",
               f"{tr(lang, 'doc_date')}: {date.today():%d.%m.%Y}",
               f"{tr(lang, 'doc_currency')}: {info.currency}"]
    if consumption:
        details.append(f"{tr(lang, 'doc_period')}: {info.date_from:%d.%m.%Y} – {info.date_to:%d.%m.%Y}")
    for i, text in enumerate(details, start=2):
        c = ws[f"{last_col}{i}"]
        c.value = text
        c.font = Font(name=font, size=10)
        c.alignment = Alignment(horizontal="right")

    bar_row = 7
    for letter in letters:
        ws[f"{letter}{bar_row}"].fill = PatternFill("solid", fgColor=orange)
    ws.row_dimensions[bar_row].height = 4

    # Table
    header_row = 9
    for letter, (key, label, _) in zip(letters, columns):
        c = ws[f"{letter}{header_row}"]
        c.value = tr(lang, label)
        c.font = Font(name=font, bold=True, color="FFFFFF")
        c.fill = black_fill
        c.alignment = Alignment(vertical="center", indent=1, wrap_text=True,
                                horizontal="right" if key in numeric else "left")
    ws.row_dimensions[header_row].height = 44 if lead else 24

    for i, row in enumerate(df.to_dict("records"), start=header_row + 1):
        for letter, (key, _, _) in zip(letters, columns):
            c = ws[f"{letter}{i}"]
            value = row[key]
            if key in numeric and pd.isna(value):
                value = None
            elif key in (PRICE, TOTAL, LEAD_WEEKS):
                value = float(value)
            elif key in (UNITS, LEAD_DAYS):
                value = int(value)
            c.value = value
            c.font = Font(name=font, size=10, bold=(key == REF))
            c.border = Border(bottom=thin)
            c.alignment = Alignment(vertical="center", indent=1,
                                    horizontal="right" if key in numeric else "left")
            if key in (PRICE, TOTAL):
                c.number_format = money
            if (i - header_row) % 2 == 0:
                c.fill = zebra

    last = header_row + len(df)
    next_row = last + 1
    if consumption:
        total_letter = letters[[k for k, _, _ in columns].index(TOTAL)]
        label = ws[f"{first}{next_row}"]
        label.value = tr(lang, "row_total")
        total = ws[f"{total_letter}{next_row}"]
        total.value = f"=SUM({total_letter}{header_row + 1}:{total_letter}{last})"
        total.number_format = money
        for letter in letters:
            c = ws[f"{letter}{next_row}"]
            c.font = Font(name=font, size=11, bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor=orange)
            c.alignment = Alignment(vertical="center", indent=1,
                                    horizontal="right" if letter == total_letter else "left")
        ws.row_dimensions[next_row].height = 22
        next_row += 1

    note_row = next_row + 1
    notes = [tr(lang, "doc_note")] + ([tr(lang, "doc_note_consumption")] if consumption else [])
    if lead:
        notes.append(tr(lang, "doc_note_leadtime"))
    for offset, note in enumerate(notes):
        c = ws[f"{first}{note_row + offset}"]
        c.value = note
        c.font = Font(name=font, size=8, italic=True, color=grey)
    end_row = note_row + len(notes) - 1

    ws.freeze_panes = f"{first}{header_row + 1}"
    ws.auto_filter.ref = f"{first}{header_row}:{last_col}{last}"
    ws.print_title_rows = f"{header_row}:{header_row}"
    ws.print_area = f"A1:{last_col}{end_row}"
    ws.page_setup.orientation = "landscape" if consumption else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins = PageMargins(left=0.4, right=0.4, top=0.5, bottom=0.6)
    ws.oddFooter.center.text = f"&8{tr(lang, 'doc_page')}"
    ws.oddFooter.right.text = "&8B&&R Industrial Automation"

    try:
        wb.save(target)
    finally:
        logo_file.unlink(missing_ok=True)
    return target
