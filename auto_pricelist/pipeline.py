"""Job pipeline: SAP → analysis → Salesforce → IQ → final price list."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable

import pandas as pd

from auto_pricelist.config import MODE_CONSUMPTION, MODE_UNIT
from auto_pricelist.i18n import tr


@dataclass
class JobParams:
    customer: str
    date_from: date
    date_to: date
    output_dir: Path
    lang: str = "es"
    mode: str = MODE_UNIT
    review_prices: bool = False


@dataclass
class JobResult:
    pricelist: pd.DataFrame
    path: Path
    customer: str
    customer_name: str
    mode: str


@dataclass
class JobContext:
    params: JobParams
    log: Callable[[str], None]
    confirm: Callable[[str, str], bool]
    choose: Callable[[str, str, list[str]], "str | None"]
    data: dict = field(default_factory=dict)

    def t(self, key: str, **kwargs) -> str:
        return tr(self.params.lang, key, **kwargs)


class Cancelled(Exception):
    pass


@dataclass(frozen=True)
class Step:
    key: str
    run: Callable[[JobContext], None]


# ---------- folders ----------
def job_dir(ctx: JobContext) -> Path:
    if "job_dir" not in ctx.data:
        p = ctx.params
        name = f"{ctx.t('doc_prefix')}_{p.customer}_{p.date_from:%Y%m%d}-{p.date_to:%Y%m%d}"
        ctx.data["job_dir"] = p.output_dir / name
        ctx.data["job_dir"].mkdir(parents=True, exist_ok=True)
    return ctx.data["job_dir"]


def aux_dir(ctx: JobContext) -> Path:
    path = job_dir(ctx) / ctx.t("doc_aux_folder")
    path.mkdir(parents=True, exist_ok=True)
    return path


# ---------- steps ----------
def sap_connect(ctx: JobContext) -> None:
    from auto_pricelist import sap
    try:
        if sap.disable_script_warnings():
            ctx.log(ctx.t("log_sap_warn_off"))
    except OSError as exc:
        ctx.log(ctx.t("log_sap_warn_fail", err=exc))
    session = sap.connect()
    info = session.Info
    ctx.data["sap_session"] = session
    ctx.log(ctx.t("log_sap_connected", system=info.SystemName, client=info.Client, user=info.User))


def sap_extract(ctx: JobContext) -> None:
    from auto_pricelist import sap
    p = ctx.params
    target = aux_dir(ctx) / f"SAP_VL06_{p.customer}.xlsx"
    ctx.log(ctx.t("log_vl06"))
    ctx.data["sap_export"] = sap.extract_deliveries(ctx.data["sap_session"], p.customer,
                                                     p.date_from, p.date_to, target)
    ctx.log(ctx.t("log_exported", name=target.name))


def analyze(ctx: JobContext) -> None:
    from auto_pricelist import analysis
    p = ctx.params
    raw = analysis.load_export(ctx.data["sap_export"])
    summary = analysis.summarize(raw)
    if summary.empty:
        raise RuntimeError(ctx.t("err_no_deliveries"))
    aux = aux_dir(ctx)
    summary_file = aux / f"{ctx.t('consumption_sheet_summary')}_{p.customer}.xlsx"
    try:
        analysis.write_consumption_workbook(raw, summary, summary_file, p.lang)
    except PermissionError:
        ctx.log(ctx.t("log_file_skipped", name=summary_file.name))
    import_text = analysis.iq_import_text(summary, p.mode)
    (aux / f"IQ_import_{p.customer}.txt").write_text(import_text, encoding="utf-8", newline="")
    ctx.data.update(summary=summary, import_text=import_text, customer_name=analysis.customer_name(raw))
    ctx.log(ctx.t("log_summary", refs=len(summary), units=int(summary[analysis.UNITS].sum())))


def _sf_texts(ctx: JobContext) -> dict[str, str]:
    return {
        "no_account": ctx.t("err_no_account", customer=ctx.params.customer),
        "account_title": ctx.t("choose_account_title"), "account_text": ctx.t("choose_account_text"),
        "pa_title": ctx.t("choose_pa_title"), "pa_text": ctx.t("choose_pa_text"),
        "oem_title": ctx.t("choose_oem_title"), "oem_text": ctx.t("choose_oem_text"),
        "cancelled": ctx.t("cancelled"),
    }


def sf_quote(ctx: JobContext) -> None:
    from auto_pricelist import iq
    from auto_pricelist.salesforce import Salesforce
    ctx.log(ctx.t("log_sf_open"))
    sf = Salesforce()
    sf.on_login = lambda: ctx.log(ctx.t("log_sf_login"))
    ctx.data["salesforce"] = sf
    texts = _sf_texts(ctx)
    name = sf.open_account(ctx.params.customer, ctx.choose, texts)
    ctx.log(ctx.t("log_sf_account", name=name))
    sf.create_direct_quote(ctx.params.customer, ctx.choose, texts)
    ctx.log(ctx.t("log_sf_quote"))
    ctx.data["iq_pids_before"] = iq.iq_pids()
    sf.open_iq()
    sf.close()
    ctx.data.pop("salesforce", None)


def iq_import(ctx: JobContext) -> None:
    from auto_pricelist.iq import IQ
    ctx.log(ctx.t("log_iq_wait"))
    app = ctx.data.get("iq") or IQ.wait_for_new(ctx.data["iq_pids_before"])
    ctx.data["iq"] = app
    app.open_tab("Basic info")
    name = app.customer_name() or ctx.data.get("customer_name", "")
    app.set_quote_name(f"PriceList {name} {date.today():%d.%m.%Y}")
    ctx.log(ctx.t("log_iq_config"))
    app.add_general_configuration()
    ctx.log(ctx.t("log_iq_import", n=len(ctx.data["summary"])))
    app.import_material_list(
        ctx.data["import_text"], ctx.log,
        on_yes_all=lambda text: ctx.log(ctx.t("log_iq_yes_all", text=text)),
        manual_hint=lambda: ctx.log(ctx.t("log_iq_manual")))
    ctx.log(ctx.t("log_iq_imported"))


def confirm_prices(ctx: JobContext) -> None:
    ctx.log(ctx.t("log_iq_calc"))
    app = ctx.data["iq"]
    app.open_calculation()
    if not ctx.params.review_prices:
        ctx.log(ctx.t("log_export_current"))
        return
    app.bring_to_front()  # leave IQ › Calculation visible so the user can review/modify prices
    ctx.log(ctx.t("log_review_wait"))
    if not ctx.confirm(ctx.t("confirm_title"), ctx.t("confirm_text")):
        raise Cancelled(ctx.t("cancelled"))


def iq_export(ctx: JobContext) -> None:
    from auto_pricelist.pricelist import read_iq_export
    app = ctx.data["iq"]
    target = aux_dir(ctx) / f"IQ_{ctx.params.customer}.xlsx"
    app.export_prices(target)
    _, items = read_iq_export(target)
    if items.empty or not items["pos"].str.startswith("1.1.").all():
        raise RuntimeError("IQ export: unexpected positions (import was not placed under B&R-Product 1.1).")
    ctx.data["iq_export"] = target
    ctx.log(ctx.t("log_iq_exported", name=target.name))
    app.save_and_close()
    ctx.data.pop("iq", None)
    ctx.log(ctx.t("log_iq_saved"))


def pricelist(ctx: JobContext) -> None:
    from auto_pricelist import analysis
    from auto_pricelist.pricelist import (PricelistInfo, build_pricelist, pricelist_filename,
                                          read_iq_export, write_pricelist)
    p = ctx.params
    meta, items = read_iq_export(ctx.data["iq_export"])
    summary = ctx.data["summary"]
    units = dict(zip(summary[analysis.REF], summary[analysis.UNITS]))
    df = build_pricelist(items, units, p.mode)
    info = PricelistInfo(p.customer, ctx.data.get("customer_name") or meta.get("Company", ""),
                         p.date_from, p.date_to, meta.get("Currency", "EUR"))
    target = job_dir(ctx) / pricelist_filename(info, p.lang)
    try:
        write_pricelist(df, info, p.mode, p.lang, target)
    except PermissionError:
        raise RuntimeError(ctx.t("err_file_locked", name=target.name))
    ctx.data["result"] = JobResult(df, target, p.customer, info.customer_name, p.mode)
    ctx.log(ctx.t("log_pricelist", name=target.name, n=len(df)))


STEPS: list[Step] = [
    Step("sap_connect", sap_connect),
    Step("sap_extract", sap_extract),
    Step("analyze", analyze),
    Step("sf_quote", sf_quote),
    Step("iq_import", iq_import),
    Step("confirm_prices", confirm_prices),
    Step("iq_export", iq_export),
    Step("pricelist", pricelist),
]


def cleanup(ctx: JobContext) -> None:
    sf = ctx.data.pop("salesforce", None)
    if sf:
        sf.close()


def step_index(key: str) -> int:
    return [s.key for s in STEPS].index(key)


def prepare_resume(ctx: JobContext, start: int) -> None:
    """Debug mode: rebuild the context needed to start at step `start`, reusing the job folder files."""
    if start <= 0:
        return
    p = ctx.params
    ctx.log(ctx.t("log_resume", step=ctx.t("step_" + STEPS[start].key), folder=job_dir(ctx)))
    if start == step_index("sap_extract"):
        sap_connect(ctx)
        return

    def need(path: Path) -> Path:
        if not path.exists():
            raise RuntimeError(ctx.t("err_resume_missing", name=path))
        return path

    ctx.data["sap_export"] = need(aux_dir(ctx) / f"SAP_VL06_{p.customer}.xlsx")
    if start > step_index("analyze"):
        analyze(ctx)
    if step_index("iq_import") <= start <= step_index("iq_export"):
        from auto_pricelist.iq import IQ
        ctx.data["iq"] = IQ.attach_existing()
    if start > step_index("iq_export"):
        ctx.data["iq_export"] = need(aux_dir(ctx) / f"IQ_{p.customer}.xlsx")


# ---------- demo ----------
def demo_steps() -> list[Step]:
    def make(key: str) -> Step:
        def run(ctx: JobContext) -> None:
            ctx.log(f"[demo] {ctx.t('step_' + key)}…")
            if (key == "confirm_prices" and ctx.params.review_prices
                    and not ctx.confirm(ctx.t("confirm_title"), ctx.t("confirm_text"))):
                raise Cancelled(ctx.t("cancelled"))
            if key == "pricelist":
                _demo_result(ctx)
            time.sleep(0.6)
        return Step(key, run)
    return [make(s.key) for s in STEPS]


def _demo_result(ctx: JobContext) -> None:
    from auto_pricelist.pricelist import (PricelistInfo, build_pricelist, pricelist_filename,
                                          write_pricelist)
    p = ctx.params
    items = pd.DataFrame({
        "ref": ["X20TB12", "X20BM11", "8BAC0120.001-2", "X20PS9400", "5AP1120.156B-000", "0TB103.91"],
        "desc": ["X20 standard terminal block 12x", "X20 Bus Module with Power Bus connection",
                 "ACPmulti EnDat 2.2 Interface", "X20 BC supply, 24 V, bus supply",
                 "AP1120 TFT C HD 15.6in T", "Connector 24V 5.08 3p clamp"],
        "price": [3.57, 5.71, 57.65, 33.25, 690.88, 3.30],
    })
    units = {"X20TB12": 70, "X20BM11": 60, "8BAC0120.001-2": 21, "X20PS9400": 11,
             "5AP1120.156B-000": 5, "0TB103.91": 6}
    df = build_pricelist(items, units, p.mode)
    info = PricelistInfo(p.customer, "Demo Customer S.L.", p.date_from, p.date_to)
    target = job_dir(ctx) / pricelist_filename(info, p.lang)
    write_pricelist(df, info, p.mode, p.lang, target)
    ctx.data["result"] = JobResult(df, target, p.customer, info.customer_name, p.mode)


__all__ = ["JobParams", "JobContext", "JobResult", "Step", "STEPS", "Cancelled", "cleanup", "demo_steps",
           "prepare_resume", "MODE_UNIT", "MODE_CONSUMPTION"]
