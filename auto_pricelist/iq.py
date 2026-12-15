"""CAMOS/IQ desktop automation (MFC application) with pywinauto.

Robustness rules (see ESPECIFICACIONES.md): every action is done first with window messages
(no mouse, works even if another window has the focus) and verified afterwards; a real click on the
element found at run time is only used as a fallback. Never fixed coordinates.
"""
from __future__ import annotations

import ctypes
import re
import shutil
import tempfile
import time
from pathlib import Path
from typing import Callable

import win32clipboard
import win32con
import win32gui
import win32process

from auto_pricelist.excelutil import close_workbook

PROCESS_NAME = "camosWinClient.exe"
MAIN_TITLE = "Offer"

TABS = ["Basic info", "Configuration", "Calculation", "Page View"]
MAIN_TAB_ID = 14        # SysTabControl32 with the 4 main tabs
TREE_ID = 363           # configuration tree (Configuration tab)
GRID_ID = 42            # calculation table (Calculation tab)
MENUBAR_ID = 8          # custom menu bar (File, View, Extras, ?)
SCI_CLEARALL = 2004
SCI_GETLENGTH = 2006
STN_CLICKED = 0
TCM_GETCURSEL = 0x130B
TCM_SETCURFOCUS = 0x1330
MN_GETHMENU = 0x01E1
MN_SELECTITEM = 0x01E5
MN_BUTTONDOWN = 0x01ED
MN_BUTTONUP = 0x01EF
DPI_PER_MONITOR_AWARE_V2 = -4

# Popup menus identified by layout: (item count, separator positions) -> index of the item we need
MENU_NODE_BR_PRODUCT = ((17, (1, 5, 8, 10, 15)), 7)     # … Load device, Import material list …
MENU_CALC_TABLE = ((2, ()), 1)                          # Maintain volume pricing, Export to Excel
MENU_FILE = ((6, (1, 4)), 2)                            # Save, —, Save and Close, Close, —, Exit

IMPORT_DIALOG = "Import material list"
YES_ALL = re.compile(r"^\s*(yes|ok|ja)\s*\(\s*(all|alle)\s*\)", re.I)   # IQ shows «OK (all)»
YES_ALL_TITLE = re.compile(r"not permitted to be sold", re.I)
FILL_ALL_FIELDS = "Please fill in all fields"
MISSING_FIELDS = "Please fill following fields"


class IQError(RuntimeError):
    pass


def _menu_signature(menu_hwnd: int) -> tuple[int, tuple[int, ...]]:
    """(item count, separator positions) of an open popup menu. IQ menus are owner-drawn (no readable
    text) and their command IDs change every time a menu is built, so items are identified by layout."""
    user32 = ctypes.windll.user32
    user32.GetMenuState.restype = ctypes.c_uint
    hmenu = win32gui.SendMessage(menu_hwnd, MN_GETHMENU, 0, 0)
    count = user32.GetMenuItemCount(hmenu)
    seps = tuple(i for i in range(count) if user32.GetMenuState(hmenu, i, 0x400) & win32con.MF_SEPARATOR)
    return count, seps


def _choose_popup_index(menu_hwnd: int, index: int) -> None:
    """Select the item at `index` of an open popup menu (#32768) with menu messages (no mouse)."""
    win32gui.SendMessage(menu_hwnd, MN_SELECTITEM, index, 0)
    win32gui.SendMessage(menu_hwnd, MN_BUTTONDOWN, index, 0)
    win32gui.SendMessage(menu_hwnd, MN_BUTTONUP, index, 0)


def copy_recent_export(target: Path, since: float = 0, timeout: float = 120) -> Path:
    """Copy IQ's newest «Export to Excel» file (%TEMP%\\Prices_*.xlsx, created after `since`) to `target`
    and close it in Excel. Used by the automatic export and after a manual export by the user."""
    temp = Path(tempfile.gettempdir())
    end = time.time() + timeout
    source = None
    while time.time() < end and source is None:
        fresh = [p for p in temp.glob("Prices_*.xlsx") if p.stat().st_mtime >= since]
        source = max(fresh, key=lambda p: p.stat().st_mtime) if fresh else None
        if source is None:
            time.sleep(0.5)
    if source is None:
        raise IQError("No IQ price export (Prices_*.xlsx) was found. Use «Export to Excel» in IQ › Calculation.")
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
    for hwnd in _visible_windows(pid):
        try:
            result.append(Desktop(backend=backend).window(handle=hwnd).wrapper_object())
        except Exception:
            continue  # window closed meanwhile
    return result


def _visible_windows(pid: int) -> list[int]:
    hwnds: list[int] = []

    def collect(hwnd, _):
        try:
            if win32gui.IsWindowVisible(hwnd) and win32process.GetWindowThreadProcessId(hwnd)[1] == pid:
                hwnds.append(hwnd)
        except Exception:
            pass
        return True

    win32gui.EnumWindows(collect, None)
    return hwnds


def _edit_text(hwnd: int) -> str:
    """Content of an edit control of another process (GetWindowText would return its caption)."""
    length = ctypes.windll.user32.SendMessageW(hwnd, win32con.WM_GETTEXTLENGTH, 0, 0)
    buffer = ctypes.create_unicode_buffer(length + 1)
    ctypes.windll.user32.SendMessageW(hwnd, win32con.WM_GETTEXT, length + 1, buffer)
    return buffer.value


def _children(hwnd: int) -> list[int]:
    kids: list[int] = []
    try:
        win32gui.EnumChildWindows(hwnd, lambda h, _: kids.append(h) or True, None)
    except Exception:
        pass
    return kids


def _describe(hwnd: int) -> tuple[str, list[str], dict[str, int]]:
    """(title, static texts, {button text: hwnd}) using only WM_GETTEXT (safe across 32/64 bit)."""
    try:
        title = win32gui.GetWindowText(hwnd)
        texts, buttons = [], {}
        for h in _children(hwnd):
            cls, text = win32gui.GetClassName(h), win32gui.GetWindowText(h).strip()
            if cls == "Static" and text:
                texts.append(text)
            elif cls == "Button" and text and win32gui.IsWindowVisible(h):
                buttons[text] = h
        return title, texts, buttons
    except Exception:
        return "", [], {}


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
        # Same DPI behaviour in the app (Qt is per-monitor aware) and in test scripts: rectangles used by real
        # clicks and the cursor then share physical pixels on every monitor, whatever its scaling.
        ctypes.windll.user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(DPI_PER_MONITOR_AWARE_V2))
        self.pid = pid
        self.hwnd = main_hwnd
        self.quote_name = ""

    # ---------- discovery ----------
    @classmethod
    def attach_existing(cls) -> "IQ":
        """Use an IQ offer window that is already open (debug mode: resume from an IQ step)."""
        for pid in iq_pids():
            for w in _windows_of(pid):
                if MAIN_TITLE in w.window_text():
                    return cls(pid, w.handle)
        raise IQError("No IQ offer window is open.")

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

    def bring_to_front(self) -> bool:
        """Restore and activate the IQ window. Returns True if it really is the foreground window."""
        if win32gui.IsIconic(self.hwnd):
            win32gui.ShowWindow(self.hwnd, win32con.SW_RESTORE)
        for _ in range(3):
            try:
                self._win32().set_focus()  # uses AttachThreadInput, works when another app has focus
            except Exception:
                pass
            time.sleep(0.3)
            if win32gui.GetForegroundWindow() == self.hwnd:
                return True
        return False

    def _find(self, visible: bool = True, class_name: str | None = None, control_id: int | None = None):
        try:
            found = self._win32().descendants(class_name=class_name) if class_name else self._win32().descendants()
        except Exception:
            return []
        if control_id is not None:  # pywinauto ignores control_id in descendants(): filter here
            found = [c for c in found if c.control_id() == control_id]
        return [c for c in found if c.is_visible()] if visible else found

    def _control(self, control_id: int, class_name: str = "AfxWnd140u", visible: bool = True):
        hits = self._find(visible, class_name=class_name, control_id=control_id)
        if not hits:
            raise IQError(f"IQ control {control_id} not found.")
        return hits[0]

    def _wait_control(self, control_id: int, timeout: float = 60):
        end = time.time() + timeout
        while time.time() < end:
            try:
                return self._control(control_id)
            except IQError:
                time.sleep(0.5)
        raise IQError(f"IQ control {control_id} not visible.")

    def _wait_until(self, condition: Callable[[], bool], timeout: float) -> bool:
        end = time.time() + timeout
        while time.time() < end:
            try:
                if condition():
                    return True
            except Exception:
                pass
            time.sleep(0.4)
        return False

    def _has_text(self, text: str) -> bool:
        return any(c.window_text().strip() == text for c in self._find(class_name="Static"))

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
        """Type the quote name with the real keyboard (validated exception: IQ ignores WM_SETTEXT/SetFocus
        changes and then refuses to save with 'Please fill following fields: Quote')."""
        from pywinauto import Desktop

        hwnd = self._edits_right_of("Quote:")[0].handle
        edit = Desktop(backend="win32").window(handle=hwnd)
        escaped = re.sub(r"([+^%~(){}\[\]])", r"{\1}", name)
        for _ in range(2):
            self.wait_idle(timeout=180)  # IQ queues keystrokes while it is still loading the offer
            if not self.bring_to_front():
                raise IQError("IQ could not be brought to the front. Do not use the mouse/keyboard during the "
                              "IQ steps.")
            edit.click_input()
            time.sleep(0.3)
            edit.type_keys("^a{DEL}", pause=0.03)
            edit.type_keys(escaped, with_spaces=True, pause=0.01)
            edit.type_keys("{TAB}")
            # The field has no practical length limit (EM_GETLIMITTEXT = 30000); just give IQ time to process.
            if self._wait_until(lambda: _edit_text(hwnd) == name, 15):
                self.wait_idle()
                self.quote_name = name
                return
        raise IQError(f"IQ did not accept the quote name (field shows '{_edit_text(hwnd)}').")

    # ---------- navigation ----------
    # IQ is a 32-bit process and this app is 64-bit: never use pywinauto common-control helpers that pass
    # structures through remote memory (tab.texts(), get_tab_rect()…). They crashed IQ (ACCESS_VIOLATION in
    # COMCTL32). Only messages without pointers (TCM_SETCURFOCUS, TCM_GETCURSEL, WM_COMMAND…) are safe.
    def _main_tab_hwnd(self) -> int:
        tabs = self._find(class_name="SysTabControl32", control_id=MAIN_TAB_ID)
        if not tabs:
            raise IQError("IQ tab control not found.")
        return tabs[0].handle

    def _tab_shown(self, name: str) -> bool:
        if name == "Configuration":
            return bool(self._find(class_name="AfxWnd140u", control_id=TREE_ID))
        if name == "Calculation":
            return bool(self._find(class_name="AfxWnd140u", control_id=GRID_ID))
        if name == "Basic info":
            return self._has_text("Quote:")
        return win32gui.SendMessage(self._main_tab_hwnd(), TCM_GETCURSEL, 0, 0) == TABS.index(name)

    def open_tab(self, name: str, timeout: float = 20) -> None:
        """Switch tab by message first (no mouse); fall back to a real click on the tab header."""
        if self._tab_shown(name):
            return
        index = TABS.index(name)
        attempts = [lambda: win32gui.SendMessage(self._main_tab_hwnd(), TCM_SETCURFOCUS, index, 0),
                    lambda: self._click_tab_header(name),
                    lambda: self._click_tab_header(name)]
        for attempt in attempts:
            try:
                attempt()
            except Exception:
                pass
            if self._wait_until(lambda: self._tab_shown(name), timeout):
                self.wait_idle()
                return
        raise IQError(f"IQ did not switch to tab '{name}'.")

    def _click_tab_header(self, name: str) -> None:
        self.bring_to_front()
        items = [i for i in self._uia().descendants(control_type="TabItem") if i.window_text().strip() == name]
        if items:
            items[0].click_input()

    def _activate_link(self, text: str, done: Callable[[], bool], timeout: float = 30) -> None:
        """Activate a catalogue entry (Static control): notification message first, real click as fallback."""
        if not self._wait_until(lambda: any(c.window_text().strip() == text for c in self._find(class_name="Static")),
                                timeout):
            raise IQError(f"IQ element '{text}' not found.")

        def link():
            return [c for c in self._find(class_name="Static") if c.window_text().strip() == text][-1]

        def notify():
            c = link()
            parent = win32gui.GetParent(c.handle)
            win32gui.PostMessage(parent, win32con.WM_COMMAND, (STN_CLICKED << 16) | c.control_id(), c.handle)

        def post_click():
            c = link()
            lparam = (5 << 16) | 5
            win32gui.PostMessage(c.handle, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lparam)
            win32gui.PostMessage(c.handle, win32con.WM_LBUTTONUP, 0, lparam)

        def real_click():
            self.bring_to_front()
            link().click_input()

        for attempt in (notify, post_click, real_click, real_click):
            try:
                attempt()
            except Exception:
                pass
            if self._wait_until(done, 8):
                self.wait_idle()
                return
        raise IQError(f"IQ did not react to '{text}'.")

    def add_general_configuration(self) -> None:
        self.open_tab("Configuration")
        self._activate_link("Industry solution", lambda: self._has_text("General configuration"))
        self._activate_link("General configuration", lambda: self._has_text("Choose configuration title:"))

    # ---------- popup menus ----------
    # IQ menus: command IDs change every time a menu is built and item texts are owner-drawn (not readable).
    # Validated approach: post the mouse click that opens the menu as a *window message* (no real mouse,
    # works with IQ in background), check the menu layout, and select the item by position.
    TREE_HEADER_PX, TREE_ROW_PX, TREE_NAME_X_PX = 20, 20, 120   # at 100 % scaling
    BR_PRODUCT_ROW = 2          # fresh offer: Offer / Industry solution / B&R-Product
    FILE_MENU_POINT = (20, 14)  # «File» in the custom menu bar (client coordinates at 100 %)

    def _scale(self, hwnd: int) -> float:
        return (ctypes.windll.user32.GetDpiForWindow(hwnd) or 96) / 96

    def _close_menu(self) -> None:
        menu = win32gui.FindWindow("#32768", None)
        if menu:
            win32gui.PostMessage(menu, win32con.WM_KEYDOWN, win32con.VK_ESCAPE, 0)
        win32gui.PostMessage(self.hwnd, win32con.WM_CANCELMODE, 0, 0)
        time.sleep(0.3)

    def _popup_select(self, hwnd: int, points: list[tuple[int, int]], spec, right: bool = True) -> bool:
        """Open a popup by posting a click at each candidate point until the expected menu shows up."""
        (signature, index) = spec
        down, up, flag = ((win32con.WM_RBUTTONDOWN, win32con.WM_RBUTTONUP, win32con.MK_RBUTTON) if right else
                          (win32con.WM_LBUTTONDOWN, win32con.WM_LBUTTONUP, win32con.MK_LBUTTON))
        for x, y in points:
            self._close_menu()
            lparam = (int(y) << 16) | int(x)
            win32gui.PostMessage(hwnd, down, flag, lparam)
            win32gui.PostMessage(hwnd, up, 0, lparam)
            if not self._wait_until(lambda: win32gui.FindWindow("#32768", None), 4):
                continue
            menu = win32gui.FindWindow("#32768", None)
            if _menu_signature(menu) == signature:
                _choose_popup_index(menu, index)
                return True
        self._close_menu()
        return False

    # ---------- import ----------
    def _open_import_dialog(self):
        tree = self._wait_control(TREE_ID)
        s = self._scale(tree.handle)
        row = self.TREE_ROW_PX * s
        center = self.TREE_HEADER_PX * s + row * (self.BR_PRODUCT_ROW + 0.5)
        x = self.TREE_NAME_X_PX * s
        points = [(x, center + dy) for dy in (0, -row / 3, row / 3, -row * 2 / 3, row * 2 / 3)]
        for _ in range(2):
            # leave the in-place quantity editor IQ opens on the new node
            win32gui.PostMessage(tree.handle, win32con.WM_KEYDOWN, win32con.VK_ESCAPE, 0)
            win32gui.PostMessage(tree.handle, win32con.WM_KEYUP, win32con.VK_ESCAPE, 0)
            time.sleep(0.3)
            if self._popup_select(tree.handle, points, MENU_NODE_BR_PRODUCT):
                dialog = self._find_window(IMPORT_DIALOG, timeout=15)
                if dialog is not None:
                    return dialog
        raise IQError("IQ window 'Import material list' did not appear.")

    def _submit_import_dialog(self, dialog, text: str) -> None:
        """Paste the list and press OK with *real* keyboard/mouse input on the elements found at run time.

        Validated exception to the message-only rule: IQ rejects the list ('Please fill in all fields!') unless
        the paste is a real Ctrl+V and OK a real click (posted paste / BM_CLICK / SetFocus variants all failed).
        """
        from pywinauto import Desktop

        children = _children(dialog.handle)
        sci = next(h for h in children if win32gui.GetClassName(h) == "Scintilla")
        ok = next(h for h in children if win32gui.GetClassName(h) == "Button" and win32gui.GetWindowText(h) == "OK")
        win32gui.SendMessage(sci, SCI_CLEARALL, 0, 0)
        dlg = Desktop(backend="win32").window(handle=dialog.handle)
        for _ in range(3):
            try:
                dlg.set_focus()
            except Exception:
                pass
            time.sleep(0.4)
            if win32gui.GetForegroundWindow() == dialog.handle:
                break
        else:
            raise IQError("The IQ import dialog could not be brought to the front. Do not use the mouse/keyboard "
                          "during the IQ steps and try again.")
        editor = Desktop(backend="win32").window(handle=sci)
        editor.click_input()
        time.sleep(0.3)
        editor.type_keys("^v")
        time.sleep(0.8)
        expected = len(text.replace("\r\n", "\n"))  # Scintilla stores LF line ends
        if win32gui.SendMessage(sci, SCI_GETLENGTH, 0, 0) < expected * 0.9:
            raise IQError("The material list could not be pasted into IQ.")
        Desktop(backend="win32").window(handle=ok).click_input()

    def import_material_list(self, text: str, log: Callable[[str], None],
                             on_yes_all: Callable[[str], None], manual_hint: Callable[[], None],
                             timeout: float = 900) -> None:
        """Run «Import material list» on the B&R-Product node just created."""
        _set_clipboard(text)
        dialog = self._open_import_dialog()
        self._submit_import_dialog(dialog, text)

        hinted, retried = False, False
        first_seen: dict[int, float] = {}
        end = time.time() + timeout
        while time.time() < end:
            time.sleep(1)
            windows = _visible_windows(self.pid)
            dialog_open = any(win32gui.GetWindowText(h) == IMPORT_DIALOG for h in windows)
            extra = [h for h in windows if h != self.hwnd and win32gui.GetWindowText(h) != IMPORT_DIALOG]
            for h in extra:
                title, texts, buttons = _describe(h)
                if YES_ALL_TITLE.search(title) or any(YES_ALL.search(b) for b in buttons):
                    button = next(b for b in buttons if YES_ALL.search(b))
                    win32gui.PostMessage(buttons[button], win32con.BM_CLICK, 0, 0)
                    on_yes_all(texts[-1] if texts else title)
                    continue
                if FILL_ALL_FIELDS in " ".join(texts) and "OK" in buttons:
                    win32gui.PostMessage(buttons["OK"], win32con.BM_CLICK, 0, 0)
                    if retried:
                        raise IQError("IQ did not accept the material list ('Please fill in all fields!').")
                    retried = True
                    time.sleep(1)
                    dialog = self._find_window(IMPORT_DIALOG, timeout=5)
                    if dialog is not None:
                        self._submit_import_dialog(dialog, text)
                    continue
                # IQ shows short-lived info boxes during the import; only answer the ones that stay open
                first_seen.setdefault(h, time.time())
                if list(buttons) == ["OK"] and time.time() - first_seen[h] > 8:
                    log(f"IQ: {' '.join(texts) or title} → OK")
                    win32gui.PostMessage(buttons["OK"], win32con.BM_CLICK, 0, 0)
                elif buttons and time.time() - first_seen[h] > 15 and not hinted:
                    manual_hint()
                    hinted = True
            if not extra and not dialog_open and _responsive(self.hwnd):
                self.wait_idle()
                return
        raise IQError("IQ import did not finish in time.")

    def _find_window(self, title: str, timeout: float):
        end = time.time() + timeout
        while time.time() < end:
            for w in _windows_of(self.pid):
                if w.window_text() == title:
                    return w
            time.sleep(0.3)
        return None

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
        started = time.time() - 1
        self.open_tab("Calculation")
        grid = self._wait_control(GRID_ID, timeout=300)
        r = grid.rectangle()
        s = self._scale(grid.handle)
        # any data cell opens the table menu; try a few points in the upper part of the table
        points = [(r.width() // 3, int(y * s)) for y in (80, 110, 140, 60)]
        if not self._popup_select(grid.handle, points, MENU_CALC_TABLE):
            raise IQError("IQ calculation table menu (Export to Excel) did not open.")
        return copy_recent_export(target, since=started, timeout=timeout)

    def save_and_close(self, timeout: float = 240, retry: bool = True) -> None:
        bar = self._control(MENUBAR_ID)
        s = self._scale(bar.handle)
        x, y = self.FILE_MENU_POINT
        if not self._popup_select(bar.handle, [(x * s, y * s), (x * s + 8, y * s)], MENU_FILE, right=False):
            raise IQError("IQ File menu (Save and Close) did not open.")
        end = time.time() + timeout
        while time.time() < end:
            if self.pid not in iq_pids():
                return
            missing = [h for h in _visible_windows(self.pid) if win32gui.GetWindowText(h).startswith(MISSING_FIELDS)]
            if missing:
                for h in missing:
                    win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)
                time.sleep(1)
                if retry and self.quote_name:
                    self.open_tab("Basic info")
                    self.set_quote_name(self.quote_name)
                    return self.save_and_close(timeout, retry=False)
                raise IQError("IQ cannot save the quote: mandatory fields are empty (see 'Please fill following "
                              "fields' in IQ).")
            time.sleep(1)
        raise IQError("IQ did not close after saving.")
