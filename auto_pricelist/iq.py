"""CAMOS/IQ desktop automation (MFC application) with pywinauto.

Robustness rules (see ESPECIFICACIONES.md): menu commands are sent by their command ID with
WM_COMMAND to the control that owns the menu; text fields are located by their label; only tabs and
catalogue links are clicked, always on the element found at run time (never fixed coordinates).
"""
from __future__ import annotations

import re
import shutil
import tempfile
import time
from pathlib import Path
from typing import Callable

import win32clipboard
import win32con
import win32gui

from auto_pricelist.excelutil import close_workbook

PROCESS_NAME = "camosWinClient.exe"
MAIN_TITLE = "Offer"

TREE_ID = 363           # configuration tree (Configuration tab)
GRID_ID = 42            # calculation table (Calculation tab)
MENUBAR_ID = 8          # custom menu bar (File, View, Extras, ?)
CMD_IMPORT_MATERIAL_LIST = 16465
CMD_EXPORT_TO_EXCEL = 16489
CMD_SAVE_AND_CLOSE = 16393
SCI_PASTE = 2179
SCI_GETLENGTH = 2006

IMPORT_DIALOG = "Import material list"
YES_ALL = re.compile(r"yes.*all", re.I)


class IQError(RuntimeError):
    pass


def iq_pids() -> set[int]:
    import psutil
    return {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == PROCESS_NAME.lower()}


def _responsive(hwnd: int, timeout_ms: int = 1000) -> bool:
    try:
        win32gui.SendMessageTimeout(hwnd, win32con.WM_NULL, 0, 0, win32con.SMTO_ABORTIFHUNG, timeout_ms)
        return True
    except Exception:
        return False


def _windows_of(pid: int, backend: str = "win32"):
    from pywinauto import Desktop
    result = []
    for w in Desktop(backend=backend).windows():
        try:
            if w.process_id() == pid and w.is_visible():
                result.append(w)
        except Exception:
            continue
    return result


def _set_clipboard(text: str) -> None:
    for _ in range(10):
        try:
            win32clipboard.OpenClipboard()
            break
        except Exception:
            time.sleep(0.2)
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardText(text, win32clipboard.CF_UNICODETEXT)
    finally:
        win32clipboard.CloseClipboard()


class IQ:
    def __init__(self, pid: int, main_hwnd: int):
        self.pid = pid
        self.hwnd = main_hwnd

    # ---------- discovery ----------
    @classmethod
    def wait_for_new(cls, existing_pids: set[int], timeout: float = 180) -> "IQ":
        end = time.time() + timeout
        while time.time() < end:
            for pid in iq_pids() - existing_pids:
                for w in _windows_of(pid):
                    if MAIN_TITLE in w.window_text():
                        iq = cls(pid, w.handle)
                        iq.wait_idle(timeout=max(10, end - time.time()))
                        return iq
            time.sleep(1)
        raise IQError("IQ (camosWinClient) did not open in time. Check the VPN / B&R network connection.")

    def _win32(self):
        from pywinauto import Desktop
        return Desktop(backend="win32").window(handle=self.hwnd)

    def _uia(self):
        from pywinauto import Desktop
        return Desktop(backend="uia").window(handle=self.hwnd)

    def wait_idle(self, timeout: float = 120, settle: float = 1.5) -> None:
        """Wait until IQ's UI thread answers messages again (IQ blocks while calculating)."""
        end = time.time() + timeout
        stable_since = None
        while time.time() < end:
            if _responsive(self.hwnd):
                stable_since = stable_since or time.time()
                if time.time() - stable_since >= settle:
                    return
            else:
                stable_since = None
            time.sleep(0.3)
        raise IQError("IQ is not responding.")

    def bring_to_front(self) -> None:
        if win32gui.IsIconic(self.hwnd):
            win32gui.ShowWindow(self.hwnd, win32con.SW_RESTORE)
        self._uia().set_focus()

    def _control(self, control_id: int, class_name: str = "AfxWnd140u", visible: bool = True):
        for c in self._win32().descendants():
            if c.control_id() == control_id and c.class_name() == class_name and (c.is_visible() or not visible):
                return c
        raise IQError(f"IQ control {control_id} not found.")

    def _wait_control(self, control_id: int, timeout: float = 60):
        end = time.time() + timeout
        while time.time() < end:
            try:
                return self._control(control_id)
            except IQError:
                time.sleep(0.5)
        raise IQError(f"IQ control {control_id} not visible.")

    def _command(self, target_hwnd: int, command_id: int) -> None:
        win32gui.PostMessage(target_hwnd, win32con.WM_COMMAND, command_id, 0)

    # ---------- Basic info ----------
    def _edits_right_of(self, label: str):
        win = self._uia()
        labels = [t for t in win.descendants(control_type="Text") if t.window_text().strip() == label]
        if not labels:
            raise IQError(f"IQ field '{label}' not found.")
        lr = labels[0].rectangle()
        edits = [e for e in win.descendants(control_type="Edit")
                 if abs(e.rectangle().mid_point().y - lr.mid_point().y) < 8 and e.rectangle().left >= lr.left]
        return sorted(edits, key=lambda e: e.rectangle().left)

    def customer_name(self) -> str:
        edits = self._edits_right_of("Price agreement:")
        return edits[1].get_value().strip() if len(edits) > 1 else ""

    def set_quote_name(self, name: str) -> None:
        self._edits_right_of("Quote:")[0].set_edit_text(name)

    # ---------- navigation ----------
    def open_tab(self, name: str) -> None:
        self.bring_to_front()
        win = self._uia()
        tabs = [t for t in win.descendants(control_type="Tab") if t.element_info.class_name == "SysTabControl32"]
        items = [i for i in tabs[0].children(control_type="TabItem") if i.window_text().strip() == name]
        if not items:
            raise IQError(f"IQ tab '{name}' not found.")
        items[0].click_input()  # select() changes the header only; IQ needs a real click
        time.sleep(0.5)
        self.wait_idle()

    def _click_text(self, text: str, timeout: float = 30) -> None:
        end = time.time() + timeout
        while time.time() < end:
            hits = [c for c in self._uia().descendants(control_type="Text") if c.window_text().strip() == text]
            if hits:
                self.bring_to_front()
                hits[-1].click_input()
                time.sleep(0.5)
                self.wait_idle()
                return
            time.sleep(0.5)
        raise IQError(f"IQ element '{text}' not found.")

    def add_general_configuration(self) -> None:
        self.open_tab("Configuration")
        self._click_text("Industry solution")
        self._click_text("General configuration")
        end = time.time() + 30
        while time.time() < end:
            if any(t.window_text().strip() == "Choose configuration title:"
                   for t in self._uia().descendants(control_type="Text")):
                return
            time.sleep(0.5)
        raise IQError("IQ did not create the 'B&R-Product' configuration.")

    # ---------- import ----------
    def import_material_list(self, text: str, log: Callable[[str], None],
                             on_yes_all: Callable[[str], None], manual_hint: Callable[[], None],
                             timeout: float = 900) -> None:
        """Run «Import material list» on the selected node (the B&R-Product just created)."""
        _set_clipboard(text)
        tree = self._wait_control(TREE_ID)
        self._command(tree.handle, CMD_IMPORT_MATERIAL_LIST)

        dialog = self._wait_window(IMPORT_DIALOG, timeout=30)
        sci = next(c for c in dialog.descendants() if c.class_name() == "Scintilla")
        win32gui.SendMessage(sci.handle, SCI_PASTE, 0, 0)
        if win32gui.SendMessage(sci.handle, SCI_GETLENGTH, 0, 0) == 0:
            raise IQError("The material list could not be pasted into IQ.")
        ok = next(c for c in dialog.descendants() if c.class_name() == "Button" and c.window_text() == "OK")
        ok.click()

        hinted = False
        end = time.time() + timeout
        while time.time() < end:
            time.sleep(1)
            windows = _windows_of(self.pid)
            extra = [w for w in windows if w.handle != self.hwnd and w.window_text() != IMPORT_DIALOG]
            for w in extra:
                if self._press_yes_all(w):
                    on_yes_all(w.window_text())
                elif not hinted:
                    manual_hint()
                    hinted = True
            if not extra and not any(w.window_text() == IMPORT_DIALOG for w in windows) and _responsive(self.hwnd):
                self.wait_idle()
                return
        raise IQError("IQ import did not finish in time.")

    @staticmethod
    def _press_yes_all(window) -> bool:
        try:
            for c in window.descendants():
                if YES_ALL.search(c.window_text() or "") and c.class_name() == "Button":
                    c.click()
                    return True
            from pywinauto import Desktop
            uia = Desktop(backend="uia").window(handle=window.handle)
            for b in uia.descendants(control_type="Button"):
                if YES_ALL.search(b.window_text() or ""):
                    b.invoke()
                    return True
        except Exception:
            pass
        return False

    def _wait_window(self, title: str, timeout: float):
        end = time.time() + timeout
        while time.time() < end:
            for w in _windows_of(self.pid):
                if w.window_text() == title:
                    return w
            time.sleep(0.3)
        raise IQError(f"IQ window '{title}' did not appear.")

    # ---------- calculation / export ----------
    def open_calculation(self) -> None:
        self.open_tab("Calculation")
        self._wait_control(GRID_ID, timeout=300)
        self.wait_idle(timeout=600)

    def export_prices(self, target: Path, timeout: float = 120) -> Path:
        temp = Path(tempfile.gettempdir())
        started = time.time() - 1
        grid = self._wait_control(GRID_ID)
        self._command(grid.handle, CMD_EXPORT_TO_EXCEL)
        end = time.time() + timeout
        source = None
        while time.time() < end and source is None:
            fresh = [p for p in temp.glob("Prices_*.xlsx") if p.stat().st_mtime >= started]
            source = max(fresh, key=lambda p: p.stat().st_mtime) if fresh else None
            time.sleep(0.5)
        if source is None:
            raise IQError("IQ did not export the price table.")
        last_size = -1
        while time.time() < end:
            size = source.stat().st_size
            if size > 0 and size == last_size:
                break
            last_size = size
            time.sleep(0.7)
        shutil.copy2(source, target)
        close_workbook(source, timeout=20, match_name_only=True)
        return target

    def save_and_close(self, timeout: float = 180) -> None:
        bar = self._control(MENUBAR_ID)
        self._command(bar.handle, CMD_SAVE_AND_CLOSE)
        end = time.time() + timeout
        while time.time() < end:
            if self.pid not in iq_pids():
                return
            time.sleep(1)
        raise IQError("IQ did not close after saving.")
