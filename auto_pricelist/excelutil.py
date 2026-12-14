"""Helpers for workbooks that other applications (SAP, IQ) open automatically in Excel."""
from __future__ import annotations

import time
from pathlib import Path

import win32com.client


def close_workbook(path: Path, timeout: float = 15, match_name_only: bool = False) -> bool:
    """Close the workbook `path` if Excel has it open; quit Excel if nothing else is open."""
    end = time.time() + timeout
    while time.time() < end:
        try:
            excel = win32com.client.GetActiveObject("Excel.Application")
            for wb in excel.Workbooks:
                same = (Path(wb.Name).name.lower() == path.name.lower()) if match_name_only else \
                       (str(wb.FullName).lower() == str(path).lower())
                if same:
                    wb.Close(SaveChanges=False)
                    if excel.Workbooks.Count == 0:
                        excel.Quit()
                    return True
        except Exception:
            pass
        time.sleep(0.5)
    return False
