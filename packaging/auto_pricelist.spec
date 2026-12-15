# PyInstaller spec â€“ build with packaging\build.ps1 (one-folder app: dist\Auto-Pricelist\Auto-Pricelist.exe)
import os
from pathlib import Path

import playwright

ROOT = Path(SPECPATH).parent
PLAYWRIGHT_DRIVER = Path(playwright.__file__).parent / "driver"

a = Analysis(
    [str(ROOT / "packaging" / "entry.py")],
    pathex=[str(ROOT)],
    datas=[
        (str(ROOT / "auto_pricelist" / "assets"), "auto_pricelist/assets"),
        # Playwright drives the user's Edge through its bundled Node.js driver (no browsers are downloaded)
        (str(PLAYWRIGHT_DRIVER), "playwright/driver"),
    ],
    hiddenimports=["win32timezone", "comtypes.stream", "pywinauto.controls.uia_controls"],
    excludes=["tkinter", "matplotlib", "IPython", "pytest",
              "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.Qt3DCore",
              "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtMultimedia"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Auto-Pricelist",
    icon=str(ROOT / "auto_pricelist" / "assets" / "app-icon.ico"),
    version=os.environ["AP_VERSION_FILE"],
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Auto-Pricelist", upx=False)
