"""Job pipeline: SAP → analysis → Salesforce → IQ → final price list."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable

import pandas as pd

from auto_pricelist.config import MODE_CONSUMPTION, MODE_UNIT
from auto_pricelist.i18n import DEFAULT_LANG, tr


@dataclass
class JobParams:
    customer: str
    date_from: date
    date_to: date
    output_dir: Path
    lang: str = DEFAULT_LANG
    mode: str = MODE_UNIT
    review_prices: bool = False
    lead_times: bool = True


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

    def sub(self, key: str, action: Callable[[], None]) -> None:
        """Run a recoverable action once. If it fails, the user can retry it or do it by hand and continue;
        actions already done are skipped when the step is run again."""
        done = self.data.setdefault("done", set())
        if key in done:
            return
        self.data["current"] = key
        action()
        done.add(key)
        self.data.pop("current", None)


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
    target = _sap_export_path(ctx)

    def extract():
        ctx.log(ctx.t("log_vl06"))
        sap.extract_deliveries(ctx.data["sap_session"], p.customer, p.date_from, p.date_to, target)
        ctx.log(ctx.t("log_exported", name=target.name))

    ctx.sub("sap_extract", extract)
    ctx.data["sap_export"] = target


def _sap_export_path(ctx: JobContext) -> Path:
    return aux_dir(ctx) / f"SAP_VL06_{ctx.params.customer}.xlsx"


def analyze(ctx: JobContext) -> None:
    from auto_pricelist import analysis
    from auto_pricelist.config import SUBITEM_CATEGORIES
    p = ctx.params
    raw = analysis.load_export(ctx.data["sap_export"])
    sub = analysis.subitem_mask(raw, SUBITEM_CATEGORIES)
    summary = analysis.summarize(raw, SUBITEM_CATEGORIES)
    if sub.any():
        sub_refs = set(raw.loc[sub, analysis.MATERIAL_COL].astype(str).str.strip())
        kept = sub_refs & set(summary[analysis.REF])
        ctx.log(ctx.t("log_subitems", lines=int(sub.sum()), cats=", ".join(sorted(SUBITEM_CATEGORIES)),
                      refs=len(sub_refs - kept), kept=len(kept)))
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


def _leadtime_path(ctx: JobContext) -> Path:
    return aux_dir(ctx) / f"SAP_ZMM03_{ctx.params.customer}.xlsx"


def _write_lead_times(ctx: JobContext, refs: list[str], lead: dict[str, int]) -> None:
    from auto_pricelist.pricelist import WORKING_DAYS_PER_WEEK
    days = [lead.get(r) for r in refs]
    df = pd.DataFrame({ctx.t("col_ref"): refs, ctx.t("col_lead_days"): pd.array(days, dtype="Int64"),
                       ctx.t("col_lead_weeks"): [None if d is None else round(d / WORKING_DAYS_PER_WEEK, 1)
                                                 for d in days]})
    target = _leadtime_path(ctx)
    try:
        df.to_excel(target, index=False)
    except PermissionError:
        ctx.log(ctx.t("log_file_skipped", name=target.name))


def _read_lead_times(path: Path) -> dict[str, int]:
    df = pd.read_excel(path)
    df = df[pd.to_numeric(df.iloc[:, 1], errors="coerce").notna()]
    return {str(r).strip(): int(d) for r, d in zip(df.iloc[:, 0], df.iloc[:, 1])}


def sap_leadtime(ctx: JobContext) -> None:
    from auto_pricelist import analysis, sap
    if not ctx.params.lead_times:
        ctx.log(ctx.t("log_zmm03_skipped"))
        return

    def query():
        refs = list(ctx.data["summary"][analysis.REF])
        ctx.log(ctx.t("log_zmm03", n=len(refs)))
        session = ctx.data.get("sap_session") or sap.connect()
        lead = sap.lead_times(session, refs)
        ctx.data["lead_times"] = lead
        _write_lead_times(ctx, refs, lead)
        missing = [r for r in refs if r not in lead]
        ctx.log(ctx.t("log_zmm03_done", n=len(lead), total=len(refs)))
        if missing:
            ctx.log(ctx.t("log_zmm03_missing", refs=", ".join(missing)))

    ctx.sub("sap_leadtime", query)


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

    def salesforce() -> Salesforce:
        if "salesforce" not in ctx.data:
            ctx.log(ctx.t("log_sf_open"))
            sf = Salesforce()
            sf.on_login = lambda: ctx.log(ctx.t("log_sf_login"))
            ctx.data["salesforce"] = sf
        return ctx.data["salesforce"]

    def create_quote():
        texts = _sf_texts(ctx)
        sf = salesforce()
        name = sf.open_account(ctx.params.customer, ctx.choose, texts)
        ctx.log(ctx.t("log_sf_account", name=name))
        sf.create_direct_quote(ctx.params.customer, ctx.choose, texts)
        ctx.log(ctx.t("log_sf_quote"))

    def open_iq():
        ctx.data["iq_pids_before"] = iq.iq_pids()
        salesforce().open_iq()

    ctx.data.setdefault("iq_pids_before", iq.iq_pids())
    ctx.sub("sf_quote", create_quote)
    ctx.sub("sf_open_iq", open_iq)
    sf = ctx.data.pop("salesforce", None)
    if sf:
        sf.close()


def _iq(ctx: JobContext):
    """IQ window of this job; re-attaches if IQ was restarted or opened by hand."""
    from auto_pricelist.iq import IQ, iq_pids
    app = ctx.data.get("iq")
    if app is None or app.pid not in iq_pids():
        app = IQ.attach_existing()
        ctx.data["iq"] = app
    return app


def iq_import(ctx: JobContext) -> None:
    from auto_pricelist.iq import IQ

    def attach():
        ctx.log(ctx.t("log_iq_wait"))
        if "iq" not in ctx.data:
            ctx.data["iq"] = IQ.wait_for_new(ctx.data.get("iq_pids_before", set()))

    def quote_name():
        app = _iq(ctx)
        app.open_tab("Basic info")
        name = app.customer_name() or ctx.data.get("customer_name", "")
        ctx.data["quote_name"] = f"PriceList {name} {date.today():%d.%m.%Y}"
        app.set_quote_name(ctx.data["quote_name"])

    def configuration():
        ctx.log(ctx.t("log_iq_config"))
        _iq(ctx).add_general_configuration()

    def import_list():
        ctx.log(ctx.t("log_iq_import", n=len(ctx.data["summary"])))
        _iq(ctx).import_material_list(
            ctx.data["import_text"], ctx.log,
            on_yes_all=lambda text: ctx.log(ctx.t("log_iq_yes_all", text=text)),
            manual_hint=lambda: ctx.log(ctx.t("log_iq_manual")))
        ctx.log(ctx.t("log_iq_imported"))

    ctx.sub("iq_attach", attach)
    ctx.sub("iq_name", quote_name)
    ctx.sub("iq_config", configuration)
    ctx.sub("iq_import_list", import_list)


def confirm_prices(ctx: JobContext) -> None:
    def calculate():
        ctx.log(ctx.t("log_iq_calc"))
        _iq(ctx).open_calculation()

    ctx.sub("iq_calc", calculate)
    if not ctx.params.review_prices:
        ctx.log(ctx.t("log_export_current"))
        return
    _iq(ctx).bring_to_front()  # leave IQ › Calculation visible so the user can review/modify prices
    ctx.log(ctx.t("log_review_wait"))
    if not ctx.confirm(ctx.t("confirm_title"), ctx.t("confirm_text")):
        raise Cancelled(ctx.t("cancelled"))


def _iq_export_path(ctx: JobContext) -> Path:
    return aux_dir(ctx) / f"IQ_{ctx.params.customer}.xlsx"


def iq_export(ctx: JobContext) -> None:
    from auto_pricelist.pricelist import read_iq_export
    target = _iq_export_path(ctx)

    def export():
        _iq(ctx).export_prices(target)
        _, items = read_iq_export(target)
        if items.empty or not items["pos"].str.startswith("1.1.").all():
            raise RuntimeError(ctx.t("err_iq_positions"))
        ctx.log(ctx.t("log_iq_exported", name=target.name))

    def save():
        _iq(ctx).save_and_close()
        ctx.data.pop("iq", None)
        ctx.log(ctx.t("log_iq_saved"))

    ctx.sub("iq_export_file", export)
    ctx.data["iq_export"] = target
    ctx.sub("iq_save", save)


def pricelist(ctx: JobContext) -> None:
    from auto_pricelist import analysis
    from auto_pricelist.pricelist import (PricelistInfo, build_pricelist, pricelist_filename,
                                          read_iq_export, write_pricelist)
    p = ctx.params
    meta, items = read_iq_export(ctx.data["iq_export"])
    summary = ctx.data["summary"]
    units = dict(zip(summary[analysis.REF], summary[analysis.UNITS]))
    df = build_pricelist(items, units, p.mode,
                         lead_times=ctx.data.get("lead_times", {}) if p.lead_times else None)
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
    Step("sap_leadtime", sap_leadtime),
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


# ---------- recovery: manual completion of a failed action ----------
def _finish_sap_extract(ctx: JobContext) -> None:
    path = _sap_export_path(ctx)
    if not path.exists():
        raise RuntimeError(ctx.t("err_manual_file", name=path))
    ctx.data["sap_export"] = path


def _finish_iq_attach(ctx: JobContext) -> None:
    from auto_pricelist.iq import IQ
    ctx.data["iq"] = IQ.attach_existing()


def _finish_iq_export(ctx: JobContext) -> None:
    from auto_pricelist.iq import copy_recent_export
    target = _iq_export_path(ctx)
    if not target.exists():
        copy_recent_export(target, since=ctx.data.get("step_started", 0))
    ctx.log(ctx.t("log_iq_exported", name=target.name))


def _prepare_import_hint(ctx: JobContext) -> None:
    from auto_pricelist.iq import _set_clipboard
    _set_clipboard(ctx.data["import_text"])


def _finish_leadtime(ctx: JobContext) -> None:
    """Continue without SAP: use the ZMM03 file if the user saved one, otherwise leave the lead times empty."""
    path = _leadtime_path(ctx)
    ctx.data["lead_times"] = _read_lead_times(path) if path.exists() else {}


# action key -> (hint key, hint kwargs, function run before showing the hint, function run after «done by hand»)
MANUAL = {
    "sap_extract": ("manual_sap_extract", lambda c: {"path": _sap_export_path(c)}, None, _finish_sap_extract),
    "sap_leadtime": ("manual_sap_leadtime", lambda c: {"path": _leadtime_path(c)}, None, _finish_leadtime),
    "sf_quote": ("manual_sf_quote", lambda c: {}, None, None),
    "sf_open_iq": ("manual_sf_open_iq", lambda c: {}, None, None),
    "iq_attach": ("manual_iq_attach", lambda c: {}, None, _finish_iq_attach),
    "iq_name": ("manual_iq_name", lambda c: {"name": c.data.get("quote_name", "")}, None, None),
    "iq_config": ("manual_iq_config", lambda c: {}, None, None),
    "iq_import_list": ("manual_iq_import", lambda c: {"n": len(c.data.get("summary", []))},
                       _prepare_import_hint, None),
    "iq_calc": ("manual_iq_calc", lambda c: {}, None, None),
    "iq_export_file": ("manual_iq_export", lambda c: {}, None, _finish_iq_export),
    "iq_save": ("manual_iq_save", lambda c: {}, None, lambda c: c.data.pop("iq", None)),
}
# «Done by hand» for these actions also covers the next one
MANUAL_ALSO = {"sf_quote": ("sf_open_iq",)}


def manual_hint(ctx: JobContext) -> str | None:
    """Instructions to complete the failed action by hand, or None if it cannot be done manually."""
    key = ctx.data.get("current")
    if key not in MANUAL:
        return None
    hint_key, kwargs, prepare, _ = MANUAL[key]
    if prepare:
        try:
            prepare(ctx)
        except Exception:
            pass
    return ctx.t(hint_key, **kwargs(ctx))


def mark_manual(ctx: JobContext) -> None:
    """The user completed the failed action by hand: check/collect its result and mark it as done."""
    key = ctx.data.get("current")
    if key not in MANUAL:
        return
    finish = MANUAL[key][3]
    if finish:
        finish(ctx)
    done = ctx.data.setdefault("done", set())
    done.add(key)
    done.update(MANUAL_ALSO.get(key, ()))
    ctx.data.pop("current", None)
    ctx.log(ctx.t("log_manual_done", action=ctx.t(f"action_{key}")))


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
    if start > step_index("sap_leadtime") and p.lead_times:
        lead_file = _leadtime_path(ctx)
        ctx.data["lead_times"] = _read_lead_times(lead_file) if lead_file.exists() else {}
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
    df = build_pricelist(items, units, p.mode, lead_times={"X20TB12": 5, "X20BM11": 15, "8BAC0120.001-2": 30,
                                                           "X20PS9400": 12, "5AP1120.156B-000": 45}
                         if p.lead_times else None)
    info = PricelistInfo(p.customer, "Demo Customer S.L.", p.date_from, p.date_to)
    target = job_dir(ctx) / pricelist_filename(info, p.lang)
    write_pricelist(df, info, p.mode, p.lang, target)
    ctx.data["result"] = JobResult(df, target, p.customer, info.customer_name, p.mode)


__all__ = ["JobParams", "JobContext", "JobResult", "Step", "STEPS", "Cancelled", "cleanup", "demo_steps",
           "prepare_resume", "manual_hint", "mark_manual", "MODE_UNIT", "MODE_CONSUMPTION"]
