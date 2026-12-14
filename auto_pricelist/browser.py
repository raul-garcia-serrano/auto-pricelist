"""Edge controlled through the Chrome DevTools Protocol (Playwright connect_over_cdp).

The app launches (or re-uses, if already open) an Edge window with a dedicated profile and a
remote-debugging port. The user signs in to Salesforce once in that window; the profile keeps it.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.request
import winreg
from pathlib import Path

CDP_PORT = 9229
PROFILE_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Auto-Pricelist" / "EdgeProfile"


def edge_executable() -> str:
    for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(root, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe") as k:
                return winreg.QueryValue(k, None)
        except OSError:
            continue
    raise RuntimeError("Microsoft Edge no está instalado.")


def cdp_available(port: int = CDP_PORT) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=1) as r:
            return "webSocketDebuggerUrl" in json.load(r)
    except Exception:
        return False


def ensure_edge(start_url: str, port: int = CDP_PORT, timeout: float = 20) -> None:
    if cdp_available(port):
        return
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([edge_executable(), f"--remote-debugging-port={port}",
                      f"--user-data-dir={PROFILE_DIR}", "--no-first-run",
                      "--no-default-browser-check", start_url])
    end = time.time() + timeout
    while time.time() < end:
        if cdp_available(port):
            return
        time.sleep(0.5)
    raise RuntimeError("No se pudo iniciar Microsoft Edge con depuración remota.")
