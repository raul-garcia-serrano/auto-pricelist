"""Regenerate the README screenshots (docs/img) from the demo mode, with fictitious data only.

    .\\.venv\\Scripts\\python tools\\readme_screenshots.py

Uses a temporary settings file (the user's preferences in the registry are not touched) and needs Excel for the
price list image.
"""
from __future__ import annotations

import sys
import tempfile
import time
from dataclasses import replace
from datetime import date
from pathlib import Path, PureWindowsPath

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QApplication, QMessageBox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from auto_pricelist import app as A  # noqa: E402
from auto_pricelist import pipeline as P  # noqa: E402
from auto_pricelist import theme  # noqa: E402
from auto_pricelist.config import MODE_CONSUMPTION  # noqa: E402
from auto_pricelist.i18n import tr  # noqa: E402

# Never touch the user's real preferences (registry): the window gets a throw-away INI file instead
_INI = Path(tempfile.mkdtemp()) / "settings.ini"
A.QSettings = lambda *args: QSettings(str(_INI), QSettings.IniFormat)

OUT = Path(__file__).resolve().parents[1] / "docs" / "img"
CUSTOMER, NAME = "1000123", "Demo Customer S.L."
FAKE_DIR = r"C:\Users\usuario\Documents\Tarifas"
D_FROM, D_TO = date(2026, 1, 1), date(2026, 12, 31)


def pump(qa: QApplication, n: int = 20) -> None:
    for _ in range(n):
        qa.processEvents()
        time.sleep(0.02)


def window(qa: QApplication, lang: str, theme_name: str) -> A.MainWindow:
    theme.apply(qa, theme_name)
    w = A.MainWindow()
    w.lang_combo.setCurrentIndex(0 if lang == "es" else 1)
    w.theme_combo.setCurrentIndex(1 if theme_name == theme.DARK else 0)
    w.customer.setText(CUSTOMER)
    w.date_from.setDate(D_FROM)
    w.date_to.setDate(D_TO)
    w.output_dir.setText(FAKE_DIR)
    w.mode_consumption.setChecked(True)
    w.resize(1120, 776)
    w.show()
    pump(qa)
    return w


def fake_progress(w: A.MainWindow, lang: str, running: int) -> None:
    t = lambda key, **kw: tr(lang, key, **kw)  # noqa: E731
    for i, row in enumerate(w.rows):
        row.set_state("done" if i < running else "running" if i == running else "pending")
    w.progress.setValue(running)
    w.run_btn.setText(t("running"))
    w.run_btn.setEnabled(False)
    mode = t("mode_consumption").lower()
    for line in [
        t("log_job", customer=CUSTOMER, d_from=f"{D_FROM:%d.%m.%Y}", d_to=f"{D_TO:%d.%m.%Y}", mode=mode, out=FAKE_DIR),
        t("log_sap_connected", system="PRD", client="100", user="USUARIO"),
        t("log_vl06"),
        t("log_exported", name=f"SAP_VL06_{CUSTOMER}.xlsx"),
        t("log_subitems", lines=24, cats="ZM1U", refs=11, kept=1),
        t("log_summary", refs=58, units=412),
        t("log_zmm03", n=58),
        t("log_zmm03_done", n=58, total=58),
        t("log_sf_open"),
        t("log_sf_account", name=NAME),
        t("log_sf_quote"),
        t("log_iq_wait"),
    ]:
        w._append_log(line)


def demo_result(w: A.MainWindow, lang: str) -> Path:
    ctx = P.JobContext(P.JobParams(CUSTOMER, D_FROM, D_TO, Path(tempfile.mkdtemp()), lang, MODE_CONSUMPTION),
                       print, lambda *a: True, lambda *a: None)
    P._demo_result(ctx)
    result = ctx.data["result"]
    fake = PureWindowsPath(FAKE_DIR, f"{tr(lang, 'doc_prefix')}_{CUSTOMER}_{D_FROM:%Y%m%d}-{D_TO:%Y%m%d}",
                           result.path.name)
    w.result = replace(result, path=fake, customer_name=NAME)
    w._refresh_results()
    w.tabs.setCurrentIndex(1)
    return result.path


def error_dialog(w: A.MainWindow, lang: str, qa: QApplication) -> None:
    t = lambda key, **kw: tr(lang, key, **kw)  # noqa: E731
    text = t("err_text", step=t("step_iq_import"), err="IQ did not show the 'Import material list' window.")
    text += "\n\n" + t("err_manual_intro") + "\n" + t("manual_iq_import", n=58)
    box = QMessageBox(QMessageBox.Warning, t("err_title"), text, parent=w)
    box.addButton(t("btn_retry"), QMessageBox.AcceptRole)
    box.addButton(t("btn_manual"), QMessageBox.YesRole)
    box.addButton(t("confirm_cancel"), QMessageBox.RejectRole)
    box.setWindowModality(Qt.NonModal)
    box.show()
    pump(qa)
    box.grab().save(str(OUT / "05-recuperacion.png"))
    box.close()


def excel_image(xlsx: Path, target: Path) -> None:
    import win32com.client
    from PIL import ImageGrab

    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    try:
        wb = excel.Workbooks.Open(str(xlsx))
        ws = wb.Worksheets(1)
        ws.Range(ws.PageSetup.PrintArea).CopyPicture(1, 2)  # xlScreen, xlBitmap (includes the logo)
        time.sleep(1)
        ImageGrab.grabclipboard().save(target)
        wb.Close(False)
    finally:
        excel.Quit()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    qa = QApplication(sys.argv)
    qa.setStyle("Fusion")

    w = window(qa, "es", theme.LIGHT)
    fake_progress(w, "es", running=4)
    pump(qa)
    w.grab().save(str(OUT / "01-proceso.png"))
    xlsx = demo_result(w, "es")
    pump(qa)
    w.grab().save(str(OUT / "02-resultados.png"))
    w.tabs.setCurrentIndex(0)
    w.tour.start()
    w.tour.index = 3  # «Tipo de tarifa»
    w.tour._show_step()
    pump(qa)
    w.grab().save(str(OUT / "03-guia.png"))
    w.tour.finish()
    error_dialog(w, "es", qa)
    excel_image(xlsx, OUT / "06-tarifa-excel.png")
    w.close()

    w = window(qa, "en", theme.DARK)
    demo_result(w, "en")
    w.tabs.setCurrentIndex(0)
    fake_progress(w, "en", running=6)
    pump(qa)
    w.grab().save(str(OUT / "04-modo-oscuro-en.png"))
    w.close()
    print(f"Screenshots saved in {OUT}")


if __name__ == "__main__":
    main()
