"""SAP GUI Scripting: connection and VL06 outbound-delivery extraction."""
from __future__ import annotations

import time
import winreg
from datetime import date
from pathlib import Path

import pythoncom
import win32com.client

from auto_pricelist.config import SALES_ORG
from auto_pricelist.excelutil import close_workbook

XLSX_FORMAT_KEY = "31"  # "Excel - Office Open XML Format (XLSX)"
SCRIPTING_SECURITY_KEY = r"Software\SAP\SAPGUI Front\SAP Frontend Server\Security"


class SapError(RuntimeError):
    pass


def disable_script_warnings() -> bool:
    """Turn off SAP GUI's "A script is trying to attach…" popups for the current user.

    Returns True if a value was changed (SAP GUI may need a restart to pick it up).
    """
    changed = False
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, SCRIPTING_SECURITY_KEY, 0,
                            winreg.KEY_READ | winreg.KEY_WRITE) as key:
        for name in ("WarnOnAttach", "WarnOnConnection"):
            try:
                current, _ = winreg.QueryValueEx(key, name)
            except OSError:
                current = None
            if current != 0:
                winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, 0)
                changed = True
    return changed


def connect():
    """Return the first idle session of the SAP GUI already opened by the user."""
    pythoncom.CoInitialize()
    try:
        engine = win32com.client.GetObject("SAPGUI").GetScriptingEngine
    except Exception as exc:
        raise SapError("SAP GUI no está abierto o el scripting está deshabilitado.") from exc
    for ci in range(engine.Children.Count):
        conn = engine.Children(ci)
        for si in range(conn.Children.Count):
            session = conn.Children(si)
            if not session.Busy:
                return session
    raise SapError("No hay ninguna sesión SAP disponible (abra e inicie sesión en SAP GUI).")


def _fmt(d: date) -> str:
    return d.strftime("%d.%m.%Y")


def _open_transaction(session, tcode: str, expected_id: str, attempts: int = 3) -> None:
    """Open a transaction from any screen and wait until `expected_id` exists (closes leftover popups)."""
    for _ in range(attempts):
        for _ in range(3):  # leftover modal windows (wnd[1], wnd[2]…) block navigation
            if session.ActiveWindow.Id.endswith("wnd[0]"):
                break
            session.ActiveWindow.sendVKey(12)  # Cancel (F12)
        okcd = session.findById("wnd[0]/tbar[0]/okcd")
        okcd.text = f"/n{tcode}"
        session.findById("wnd[0]").sendVKey(0)
        for _ in range(20):
            if session.findById(expected_id, False) is not None:
                return
            time.sleep(0.5)
    raise SapError(f"No se pudo abrir {tcode} en SAP (pantalla actual: {session.ActiveWindow.Text}).")


def extract_deliveries(session, customer: str, date_from: date, date_to: date, target: Path) -> Path:
    """VL06 > List Outbound Deliveries > Item View > Spreadsheet (XLSX)."""
    _open_transaction(session, "VL06", "wnd[0]/usr/btnBUTTON6")
    session.findById("wnd[0]/usr/btnBUTTON6").press()  # List Outbound Deliveries

    usr = "wnd[0]/usr/"
    session.findById(usr + "ctxtIT_VKORG-LOW").text = SALES_ORG
    session.findById(usr + "ctxtIT_WADAT-LOW").text = _fmt(date_from)
    session.findById(usr + "ctxtIT_WADAT-HIGH").text = _fmt(date_to)
    session.findById(usr + "ctxtIT_KUNAG-LOW").text = customer
    session.findById("wnd[0]").sendVKey(8)  # Execute

    if session.ActiveWindow.Text != "List of Outbound Deliveries":
        msg = session.findById("wnd[0]/sbar").Text or "Sin resultados."
        raise SapError(f"VL06 no devolvió entregas: {msg}")

    session.findById("wnd[0]/tbar[1]/btn[18]").press()  # Item View
    session.findById("wnd[0]/tbar[1]/btn[43]").press()  # Spreadsheet...
    # The format popup is skipped if the user ticked "Always Use Selected Format".
    if session.findById("wnd[1]/usr/radRB_OTHERS", False) is not None:
        session.findById("wnd[1]/usr/radRB_OTHERS").select()
        session.findById("wnd[1]/usr/cmbG_LISTBOX").key = XLSX_FORMAT_KEY
        session.findById("wnd[1]/tbar[0]/btn[0]").press()

    target.parent.mkdir(parents=True, exist_ok=True)
    session.findById("wnd[1]/usr/ctxtDY_PATH").text = str(target.parent)
    session.findById("wnd[1]/usr/ctxtDY_FILENAME").text = target.name
    session.findById("wnd[1]/tbar[0]/btn[11]").press()  # Replace (works for new files too)

    for _ in range(60):
        if target.exists() and target.stat().st_size > 0:
            break
        time.sleep(0.5)
    else:
        raise SapError(f"SAP no generó el fichero {target}")
    # SAP opens the export in Excel automatically. Match by name: in OneDrive folders
    # Excel reports a SharePoint URL as FullName.
    close_workbook(target, match_name_only=True)
    session.StartTransaction("SESSION_MANAGER")
    return target
