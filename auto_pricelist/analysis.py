"""Consumption analysis of the VL06 export: summary (pivot) sorted by quantity."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from auto_pricelist import theme
from auto_pricelist.config import MODE_UNIT
from auto_pricelist.i18n import tr

MATERIAL_COL = "Material"
QTY_COL = "Actual delivery qty"
ITEM_CATEGORY_COL = "Item category"
CUSTOMER_NAME_COL = "Name of sold-to party"

# Language-independent column names used internally
REF = "ref"
UNITS = "units"


def load_export(export_file: Path) -> pd.DataFrame:
    df = pd.read_excel(export_file)
    missing = {MATERIAL_COL, QTY_COL} - set(df.columns)
    if missing:
        raise ValueError(f"SAP export lacks columns: {', '.join(sorted(missing))}")
    return df


def customer_name(df: pd.DataFrame) -> str:
    if CUSTOMER_NAME_COL in df.columns and df[CUSTOMER_NAME_COL].notna().any():
        return str(df[CUSTOMER_NAME_COL].dropna().iloc[0]).strip()
    return ""


def subitem_mask(df: pd.DataFrame, categories: set[str] | frozenset[str]) -> pd.Series:
    """True for the delivery lines whose item category is one of `categories`."""
    if ITEM_CATEGORY_COL not in df.columns:
        return pd.Series(False, index=df.index)
    return df[ITEM_CATEGORY_COL].astype(str).str.strip().str.upper().isin({c.upper() for c in categories})


def summarize(df: pd.DataFrame, excluded_item_categories: set[str] | frozenset[str] | None = None) -> pd.DataFrame:
    """Units per material, sorted by units desc (ties: reference asc). Columns: ref, units.

    Lines whose item category is in `excluded_item_categories` are dropped line by line, so a material keeps
    only the units of its other lines (e.g. spare parts sold separately)."""
    if excluded_item_categories and ITEM_CATEGORY_COL in df.columns:
        df = df[~subitem_mask(df, excluded_item_categories)]
    summary = (df.groupby(MATERIAL_COL, as_index=False)[QTY_COL].sum()
                 .rename(columns={MATERIAL_COL: REF, QTY_COL: UNITS}))
    summary[REF] = summary[REF].astype(str).str.strip()
    summary[UNITS] = summary[UNITS].astype(int)
    return summary.sort_values([UNITS, REF], ascending=[False, True]).reset_index(drop=True)


def iq_import_text(summary: pd.DataFrame, mode: str) -> str:
    """Clipboard text for IQ «Import material list»: quantity<TAB>reference per line, no header."""
    if mode == MODE_UNIT:
        rows = sorted(summary[REF], key=str.upper)
        return "\r\n".join(f"1\t{r}" for r in rows)
    return "\r\n".join(f"{int(u)}\t{r}" for r, u in summary[[REF, UNITS]].itertuples(index=False))


def write_consumption_workbook(raw: pd.DataFrame, summary: pd.DataFrame, target: Path, lang: str) -> Path:
    """Workbook with the summary (pivot) and the raw delivery items."""
    localized = summary[[UNITS, REF]].rename(columns={
        UNITS: tr(lang, "consumption_units"), REF: tr(lang, "consumption_ref")})
    with pd.ExcelWriter(target, engine="openpyxl") as xw:
        localized.to_excel(xw, sheet_name=tr(lang, "consumption_sheet_summary"), index=False)
        raw.to_excel(xw, sheet_name=tr(lang, "consumption_sheet_data"), index=False)

    wb = load_workbook(target)
    header_fill = PatternFill("solid", fgColor=theme.ORANGE.lstrip("#"))
    for ws in wb.worksheets:
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = header_fill
            cell.alignment = Alignment(vertical="center")
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for idx, col in enumerate(ws.iter_cols(min_row=1, max_row=min(ws.max_row, 200)), start=1):
            width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            ws.column_dimensions[get_column_letter(idx)].width = min(max(width + 2, 10), 45)
        for row in ws.iter_rows(min_row=2):
            for c in row:
                if c.is_date:
                    c.number_format = "DD.MM.YYYY"
    wb.save(target)
    return target
