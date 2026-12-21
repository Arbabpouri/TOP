"""Self-contained HTML5/CSS3 print-to-PDF report and `fpdf2` executive summary exporter."""

from __future__ import annotations

import base64
import contextlib
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

from fpdf import FPDF

from core.domain import CalculationResults, Project, ScheduleTable, UnitScale
from core.engine import (
    compute_depreciation_and_capex,
    compute_operations,
    find_switching_value,
    resolve_all_drivers,
    run_1d_sweep,
    run_financial_engine,
    run_scenarios,
)
from core.export.svg_charts import (
    BreakdownEntry,
    SpiderSeries,
    SVGTheme,
    render_breakeven_svg,
    render_cashflow_payback_svg,
    render_cost_breakdown_svg,
    render_spider_svg,
)
from i18n.manager import (
    CalendarType,
    Language,
    format_number,
    format_period_year,
    to_persian_digits,
)

_SCALE_DIVISORS: dict[UnitScale, float] = {
    "ones": 1.0,
    "thousands": 1_000.0,
    "millions": 1_000_000.0,
    "billions": 1_000_000_000.0,
}
_RATIO_ROW_KEYS = frozenset({"dscr", "current_ratio", "debt_to_equity"})
_PERCENT_ROW_KEYS = frozenset({"roe", "bep_utilization"})
_ORDERED_SCHEDULE_IDS: tuple[str, ...] = (
    "total_investment",
    "operating_costs",
    "sales",
    "working_capital",
    "financing",
    "income_statement",
    "cash_flow_planning",
    "dcf_total_investment",
    "dcf_equity",
    "balance_sheet",
    "ratios_break_even",
    "economic_analysis",
)
_BUNDLED_FONT = Path(__file__).with_name("Vazirmatn-Regular.ttf")
_ASSETS_FONT = Path(__file__).resolve().parents[3] / "assets" / "fonts" / "Vazirmatn-Regular.ttf"
_BUNDLED_LOGO_DIR = Path(__file__).with_name("_brand")
_ASSETS_LOGO_DIR = Path(__file__).resolve().parents[3] / "assets" / "logo"
_VAR_LABELS_FA: dict[str, str] = {
    "price": "قیمت فروش",
    "volume": "حجم فروش",
    "capex": "سرمایه‌گذاری (CapEx)",
    "opex": "هزینه‌های عملیاتی",
    "discount_rate": "نرخ تنزیل",
}
_SCEN_FALLBACK_FA: dict[str, str] = {
    "base": "پایه",
    "optimistic": "خوش‌بینانه",
    "pessimistic": "بدبینانه",
    "high_inflation": "تورم بالا",
}


def _resolve_logo_path(filename: str) -> Path | None:
    """Return the path to a brand logo PNG (preferring bundled `_brand` for WASM)."""
    for directory in (_BUNDLED_LOGO_DIR, _ASSETS_LOGO_DIR):
        logo_path = directory / filename
        if logo_path.is_file():
            return logo_path
    return None


@lru_cache(maxsize=4)
def _embedded_logo_data_uri(filename: str) -> str:
    """Return an inline base64 PNG data URI for a brand logo asset if available."""
    logo_path = _resolve_logo_path(filename)
    if logo_path is not None:
        b64 = base64.b64encode(logo_path.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    return ""


def _resolve_font_path() -> Path | None:
    if _BUNDLED_FONT.is_file():
        return _BUNDLED_FONT
    if _ASSETS_FONT.is_file():
        return _ASSETS_FONT
    return None


@lru_cache(maxsize=1)
def _embedded_font_face_css() -> str:
    """Return an inline `@font-face` rule for offline HTML viewing when TTF exists."""
    font_path = _resolve_font_path()
    if font_path is None:
        return ""
    b64 = base64.b64encode(font_path.read_bytes()).decode("ascii")
    return (
        "@font-face {\n"
        "  font-family: 'Vazirmatn';\n"
        f"  src: url(data:font/ttf;base64,{b64}) format('truetype');\n"
        "  font-weight: 100 900;\n"
        "  font-style: normal;\n"
        "  font-display: swap;\n"
        "}\n"
    )


def _pdf_safe_text(text: str, *, allow_unicode: bool) -> str:
    """Sanitize text when falling back to core PDF fonts (`Helvetica`, Latin-1 only)."""
    if allow_unicode:
        return text
    normalized = text.replace("\u2014", "-").replace("\u2013", "-").replace("\u00b7", "|")
    return normalized.encode("latin-1", errors="replace").decode("latin-1")


def _fmt_num(
    val: float,
    *,
    decimals: int = 2,
    persian_digits: bool = False,
    accounting_negative: bool = True,
) -> str:
    return format_number(
        val,
        decimals=decimals,
        persian_digits=persian_digits,
        accounting_negative=accounting_negative,
    )


def _fmt_cell(row_key: str, value: float, *, unit_scale: UnitScale, persian_digits: bool) -> str:
    if row_key in _PERCENT_ROW_KEYS:
        return f"{_fmt_num(value * 100.0, decimals=1, persian_digits=persian_digits)}%"
    if row_key in _RATIO_ROW_KEYS:
        return f"{_fmt_num(value, decimals=2, persian_digits=persian_digits)}x"
    scaled = value / _SCALE_DIVISORS[unit_scale]
    dec = 0 if unit_scale == "ones" else 2
    return _fmt_num(scaled, decimals=dec, persian_digits=persian_digits)


def _render_schedule_html(
    schedule: ScheduleTable,
    *,
    project: Project,
    language: Language,
    calendar: CalendarType,
    persian_digits: bool,
) -> str:
    is_fa = language == "fa"
    hdrs: list[str] = []
    for idx, code in enumerate(schedule.period_headers):
        disp_code = to_persian_digits(code) if persian_digits else code
        if idx < project.horizon.total_periods:
            yr = format_period_year(
                project.horizon.start_year + idx,
                calendar=calendar,
                persian_digits=persian_digits,
            )
            hdrs.append(f"{disp_code}<br/><small>{escape(yr)}</small>")
        else:
            hdrs.append(escape(disp_code))

    item_col = "شرح ردیف" if is_fa else "Line Item"
    tot_col = "جمع / مانده" if is_fa else "Total / Ending"
    th_cells = "".join(f"<th>{h}</th>" for h in hdrs)

    body_rows: list[str] = []
    for r in schedule.rows:
        cls = "total-row" if r.is_total else ("section-row" if r.is_section_header else "")
        pad_px = 8 + r.indent_level * 14
        pad_prop = "padding-right" if is_fa else "padding-left"
        lbl_style = f"{pad_prop}:{pad_px}px"
        lbl_html = f'<td class="lbl" style="{lbl_style}">{escape(r.label.get(language))}</td>'
        val_cells: list[str] = []
        for idx in range(len(schedule.period_headers)):
            if r.is_section_header and not r.values:
                val_cells.append("<td></td>")
                continue
            v = r.values[idx] if idx < len(r.values) else 0.0
            neg_cls = ' class="neg"' if v < -1e-9 else ""
            txt = _fmt_cell(r.key, v, unit_scale=project.unit_scale, persian_digits=persian_digits)
            val_cells.append(f"<td{neg_cls}>{escape(txt)}</td>")

        if r.total is None:
            tot_html = "<td></td>"
        else:
            t_neg = ' class="neg"' if r.total < -1e-9 else ""
            t_txt = _fmt_cell(
                r.key, r.total, unit_scale=project.unit_scale, persian_digits=persian_digits
            )
            tot_html = f"<td{t_neg}><strong>{escape(t_txt)}</strong></td>"

        body_rows.append(f'<tr class="{cls}">{lbl_html}{"".join(val_cells)}{tot_html}</tr>')

    th_first = f'<th class="lbl">{item_col}</th>'
    th_last = f"<th>{tot_col}</th>"
    n_data_cols = len(schedule.period_headers) + 1
    lbl_pct = 24.0 if n_data_cols <= 14 else (20.0 if n_data_cols <= 20 else 18.0)
    col_pct = (100.0 - lbl_pct) / max(1, n_data_cols)
    density_cls = "sched-lg" if n_data_cols >= 16 else ("sched-md" if n_data_cols >= 10 else "")
    colgroup = (
        f'<colgroup><col style="width:{lbl_pct:.2f}%"/>'
        + "".join(f'<col style="width:{col_pct:.2f}%"/>' for _ in range(n_data_cols))
        + "</colgroup>"
    )
    return (
        f'<section class="schedule-block">'
        f"<h3>{escape(schedule.title.get(language))}</h3>"
        f'<div class="table-wrap">'
        f'<table class="sched-table {density_cls}">{colgroup}'
        f"<thead><tr>{th_first}{th_cells}{th_last}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody></table>"
        f"</div></section>"
    )


def _embedded_charts_html(
    project: Project,
    results: CalculationResults,
    *,
    language: Language,
    calendar: CalendarType,
    persian_digits: bool,
) -> Sequence[str]:
    is_fa = language == "fa"
    divisor = _SCALE_DIVISORS[project.unit_scale]
    theme = SVGTheme()

    deltas = (-0.30, -0.20, -0.10, 0.0, 0.10, 0.20, 0.30)
    var_names = {
        "price": "قیمت فروش" if is_fa else "Sales Price",
        "volume": "حجم فروش" if is_fa else "Sales Volume",
        "capex": "سرمایه‌گذاری (CapEx)" if is_fa else "Total CapEx",
        "opex": "هزینه‌های عملیاتی" if is_fa else "Operating Costs",
        "discount_rate": "نرخ تنزیل" if is_fa else "Discount Rate",
    }
    spider_series = [
        SpiderSeries(
            key=var,
            label=lbl,
            deltas=deltas,
            values=[pt.npv_total_investment / divisor for pt in run_1d_sweep(project, var, deltas)],
        )
        for var, lbl in var_names.items()
    ]
    spider_svg = render_spider_svg(
        spider_series,
        title="نمودار حساسیت عنکبوتی" if is_fa else "Spider Sensitivity Diagram (-30%..+30%)",
        x_label="تغییر نسبی (٪)" if is_fa else "Relative Parameter Change",
        y_label=f"NPV ({project.currency.reference_currency})",
        theme=theme,
        persian_digits=persian_digits,
        rtl=is_fa,
    )

    # Break-even metrics
    resolved = resolve_all_drivers(project)
    dep = compute_depreciation_and_capex(project, resolved.capex, resolved.escalation_factors)
    ops = compute_operations(project, resolved)
    n_c = project.horizon.construction_periods
    fixed_samples: list[float] = []
    var_samples: list[float] = []
    rev_samples: list[float] = []
    for idx in range(n_c, project.horizon.total_periods):
        u_t = project.horizon.capacity_utilization[idx - n_c]
        if u_t > 1e-9:
            fixed_samples.append((ops.fixed_opex[idx] + dep.total_depreciation[idx]) / divisor)
            var_samples.append((ops.variable_opex[idx] / u_t) / divisor)
            rev_samples.append((ops.total_revenue[idx] / u_t) / divisor)

    bep_svg = render_breakeven_svg(
        sum(fixed_samples) / len(fixed_samples) if fixed_samples else 0.0,
        sum(var_samples) / len(var_samples) if var_samples else 0.0,
        sum(rev_samples) / len(rev_samples) if rev_samples else 0.0,
        results.kpis.break_even_utilization_avg,
        title="تحلیل نقطه سربه‌سر" if is_fa else "Break-Even Utilization Chart",
        x_label="بهره‌برداری ظرفیت (٪)" if is_fa else "Capacity Utilization (%)",
        y_label=project.currency.reference_currency,
        revenue_label="درآمد فروش" if is_fa else "Sales Revenue",
        total_cost_label="هزینه کل" if is_fa else "Total Cost",
        fixed_cost_label="هزینه ثابت" if is_fa else "Fixed Cost",
        theme=theme,
        persian_digits=persian_digits,
    )

    dcf_sched = results.schedules["dcf_total_investment"]
    row_map = {r.key: r.values for r in dcf_sched.rows}
    annual_cf = [v / divisor for v in row_map.get("net_cash_flow", [])]
    cum_undisc: list[float] = []
    acc = 0.0
    for v in annual_cf:
        acc += v
        cum_undisc.append(acc)
    cum_disc = [v / divisor for v in row_map.get("cum_discounted_cf", [])]
    p_labels = [
        f"{c} ({format_period_year(project.horizon.start_year + i, calendar=calendar, persian_digits=persian_digits)})"  # noqa: E501
        for i, c in enumerate(dcf_sched.period_headers)
    ]
    payback_title = (
        "منحنی جریان نقدی و بازگشت سرمایه" if is_fa else "Cash Flow & Cumulative Payback Curve"
    )
    payback_svg = render_cashflow_payback_svg(
        p_labels,
        annual_cf,
        cum_undisc,
        cum_disc,
        title=payback_title,
        y_label=project.currency.reference_currency,
        annual_label="جریان نقد دوره" if is_fa else "Net CF",
        cum_label="تجمعی تنزیل‌نشده" if is_fa else "Cumulative",
        disc_cum_label="تجمعی تنزیل‌شده" if is_fa else "Discounted Cum.",
        theme=theme,
        persian_digits=persian_digits,
    )

    cap_entries = sorted(
        (
            BreakdownEntry(i.label.get(language), sum(resolved.capex.get(i.id, [])) / divisor)
            for i in project.capex
            if i.enabled
        ),
        key=lambda e: e.value,
        reverse=True,
    )
    n_p = max(1, project.horizon.production_periods)
    opx_entries = sorted(
        (
            BreakdownEntry(
                i.label.get(language),
                (sum(resolved.opex.get(i.id, [])[n_c:]) / n_p) / divisor,
            )
            for i in project.opex
            if i.enabled
        ),
        key=lambda e: e.value,
        reverse=True,
    )
    breakdown_svg = render_cost_breakdown_svg(
        cap_entries,
        opx_entries,
        title="ساختار هزینه‌های CapEx و OpEx" if is_fa else "CapEx & OpEx Cost Structure Breakdown",
        capex_title="سرمایه‌گذاری ثابت (CapEx)" if is_fa else "Fixed Investment (CapEx)",
        opex_title="میانگین هزینه عملیاتی سالانه" if is_fa else "Avg Annual OpEx",
        theme=theme,
        persian_digits=persian_digits,
    )
    return (spider_svg, bep_svg, payback_svg, breakdown_svg)


def generate_html_report(
    project: Project,
    results: CalculationResults | None = None,
    *,
    language: Language = "en",
    calendar: CalendarType = "gregorian",
    persian_digits: bool = False,
) -> str:
    """Generate a self-contained printable HTML5/CSS3 UNIDO feasibility report."""
    res = results or run_financial_engine(project, include_economic=True)
    is_fa = language == "fa"
    divisor = _SCALE_DIVISORS[project.unit_scale]
    ccy = project.currency.reference_currency
    kpis = res.kpis

    dir_attr = "rtl" if is_fa else "ltr"
    title = project.name.get(language)
    subtitle = project.description.get(language)

    def _pct_out(val: float | None, ok: bool) -> str:
        if not ok or val is None:
            return "ندارد" if is_fa else "N/A"
        return f"{_fmt_num(val * 100.0, decimals=2, persian_digits=persian_digits)}%"

    npv_txt = (
        f"{_fmt_num(kpis.npv_total_investment / divisor, persian_digits=persian_digits)} {ccy}"
    )
    irr_txt = _pct_out(kpis.irr_total_investment.value, kpis.irr_total_investment.converged)
    eq_irr_txt = _pct_out(kpis.irr_equity.value, kpis.irr_equity.converged)
    na_lbl = "ندارد" if is_fa else "N/A"
    yrs_lbl = "سال" if is_fa else "yrs"
    dyn_pb_txt = (
        f"{_fmt_num(kpis.dynamic_payback_periods, decimals=1, persian_digits=persian_digits)} "
        f"{yrs_lbl}"
        if kpis.dynamic_payback_periods is not None
        else na_lbl
    )
    bep_txt = (
        f"{_fmt_num(kpis.break_even_utilization_avg * 100.0, decimals=1, persian_digits=persian_digits)}%"  # noqa: E501
        if kpis.break_even_utilization_avg is not None
        else na_lbl
    )
    dscr_txt = (
        f"{_fmt_num(kpis.min_dscr, decimals=2, persian_digits=persian_digits)}x"
        if kpis.min_dscr is not None
        else na_lbl
    )
    enpv_txt = (
        f"{_fmt_num((kpis.economic_npv or 0.0) / divisor, persian_digits=persian_digits)} {ccy}"
    )
    bal_txt = (
        ("تراز ✓" if res.balance_verified else "نامتوازن ✗")
        if is_fa
        else ("Balanced ✓" if res.balance_verified else "Imbalanced ✗")
    )
    kpi_cards = [
        ("NPV کل سرمایه‌گذاری" if is_fa else "NPV (Total Inv.)", npv_txt),
        ("IRR کل سرمایه‌گذاری" if is_fa else "IRR (Total Inv.)", irr_txt),
        ("IRR سهامداران" if is_fa else "Equity IRR", eq_irr_txt),
        ("بازگشت سرمایه پویا" if is_fa else "Dynamic Payback", dyn_pb_txt),
        ("میانگین نقطه سربه‌سر" if is_fa else "Avg Break-Even", bep_txt),
        ("حداقل DSCR" if is_fa else "Min DSCR", dscr_txt),
        ("NPV اقتصادی (ENPV)" if is_fa else "Economic NPV (ENPV)", enpv_txt),
        ("کنترل ترازنامه" if is_fa else "Balance Sheet", bal_txt),
    ]
    kpi_html = "".join(
        f'<div class="kpi-card"><div class="kpi-lbl">{escape(lbl)}</div>'
        f'<div class="kpi-val">{escape(val)}</div></div>'
        for lbl, val in kpi_cards
    )

    # Switching values & scenarios summary
    sw_rows: list[str] = []
    for var in ("price", "volume", "capex", "opex"):
        sw = find_switching_value(project, var)
        delta_txt = (
            f"{_fmt_num(sw.delta * 100.0, decimals=1, persian_digits=persian_digits)}%"
            if sw.converged and sw.delta is not None
            else ("بدون ریشه" if is_fa else "No root")
        )
        var_lbl = _VAR_LABELS_FA.get(var, var) if is_fa else var.replace("_", " ").title()
        sw_rows.append(
            f'<tr><td class="lbl">{escape(var_lbl)}</td><td>{escape(delta_txt)}</td></tr>'
        )

    scen_results = run_scenarios(project)
    scen_names = {s.id: s.name.get(language) for s in project.scenarios}
    scen_rows_html = "".join(
        f'<tr><td class="lbl">'
        f"{escape(_SCEN_FALLBACK_FA.get(sid, sid) if is_fa and scen_names.get(sid, sid) == sid else scen_names.get(sid, sid))}</td>"  # noqa: E501
        f"<td>{escape(_fmt_num(sr.kpis.npv_total_investment / divisor, persian_digits=persian_digits))}</td>"  # noqa: E501
        f"<td>{escape(_pct_out(sr.kpis.irr_total_investment.value, sr.kpis.irr_total_investment.converged))}</td>"  # noqa: E501
        f"<td>{escape(_pct_out(sr.kpis.irr_equity.value, sr.kpis.irr_equity.converged))}</td></tr>"
        for sid, sr in scen_results.items()
    )

    svgs = _embedded_charts_html(
        project,
        res,
        language=language,
        calendar=calendar,
        persian_digits=persian_digits,
    )
    charts_html = "".join(f'<div class="chart-card">{svg}</div>' for svg in svgs)

    schedules_html = "".join(
        _render_schedule_html(
            res.schedules[sid],
            project=project,
            language=language,
            calendar=calendar,
            persian_digits=persian_digits,
        )
        for sid in _ORDERED_SCHEDULE_IDS
        if sid in res.schedules
    )

    print_btn_label = "چاپ / ذخیره PDF" if is_fa else "Print / Save PDF"
    charts_heading = "نمودارهای تحلیلی و ریسک" if is_fa else "Analytical & Sensitivity Charts"
    risk_heading = (
        "مقادیر آستانه و مقایسه سناریوها" if is_fa else "Switching Values & Scenario Analysis"
    )
    sched_heading = (
        "جداول مالی و اقتصادی استاندارد یونیدو"
        if is_fa
        else "UNIDO COMFAR III Financial & Economic Schedules"
    )
    meta_summary = (
        f"{ccy} · {project.unit_scale} · "
        f"{project.horizon.construction_periods}C+{project.horizon.production_periods}P · "
        f"{res.price_basis}"
    )
    var_col_lbl = "متغیر" if is_fa else "Variable"
    thresh_col_lbl = "نقطه آستانه (NPV=0)" if is_fa else "Switching Value (NPV=0 Δ)"
    scen_col_lbl = "سناریو" if is_fa else "Scenario"
    eq_irr_col_lbl = "IRR سهامداران" if is_fa else "Equity IRR"
    logo_file = "top_wordmark_light.png" if is_fa else "top_mark.png"
    logo_uri = _embedded_logo_data_uri(logo_file)
    logo_height = "74px" if is_fa else "52px"
    logo_html = (
        f'<img class="cover-logo" src="{logo_uri}" alt="TOP" style="height:{logo_height};" />'
        if logo_uri
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="{language}" dir="{dir_attr}">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{escape(title)} — UNIDO COMFAR III Report</title>
<style>
  {_embedded_font_face_css()}
  @page {{ size: A4 landscape; margin: 10mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: 'Vazirmatn', system-ui, -apple-system, 'Segoe UI', sans-serif;
    margin: 0; padding: 20px; color: #0C1C3C; background: #F6F5F0;
    font-variant-numeric: tabular-nums; line-height: 1.45;
  }}
  .container {{
    width: 100%; max-width: 1180px; margin: 0 auto; background: #FFFFFF;
    padding: 24px; border-radius: 10px; border: 1px solid #DDD7C9;
  }}
  .cover-header {{
    display: flex; justify-content: space-between; align-items: center; gap: 16px;
    border-bottom: 3px solid #D4930A; padding-bottom: 14px; margin-bottom: 18px;
  }}
  .brand-header-group {{
    display: flex; align-items: center; gap: 14px;
  }}
  .cover-logo {{ width: auto; object-fit: contain; flex-shrink: 0; }}
  h1 {{ margin: 0; font-size: 22px; color: #0C1C3C; }}
  h2 {{
    margin: 18px 0 10px; font-size: 15.5px; color: #0C1C3C;
    border-bottom: 1.5px solid #D4930A; padding-bottom: 4px;
  }}
  h3 {{ margin: 12px 0 6px; font-size: 13.5px; color: #0C1C3C; }}
  .subtitle {{ margin: 4px 0 0; color: #526071; font-size: 13px; }}
  .meta-line {{ font-size: 12px; color: #526071; margin-bottom: 14px; }}
  .print-btn {{
    background: #0C1C3C; color: #FCD34D; border: 1.5px solid #D4930A; padding: 9px 16px;
    border-radius: 6px; font-size: 13px; font-weight: 600; cursor: pointer;
  }}
  .kpi-grid {{
    display: grid; grid-template-columns: repeat(4, 1fr);
    gap: 10px; margin-bottom: 18px;
  }}
  @media screen and (max-width: 760px) {{
    .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }}
  }}
  .kpi-card {{
    background: #FBF9F4; border: 1px solid #DDD7C9; border-top: 3px solid #D4930A;
    border-radius: 8px; padding: 10px 12px;
  }}
  .kpi-lbl {{ font-size: 11px; color: #526071; }}
  .kpi-val {{ font-size: 16px; font-weight: 700; color: #0C8C74; margin-top: 4px; }}
  .chart-grid {{ display: grid; grid-template-columns: 1fr; gap: 14px; margin-bottom: 16px; }}
  .chart-card {{
    border: 1px solid #DDD7C9; border-radius: 8px; padding: 10px;
    background: #FFFFFF; break-inside: avoid; page-break-inside: avoid;
  }}
  .chart-card svg {{
    width: 100%; max-width: 800px; height: auto; display: block; margin: 0 auto; direction: ltr;
  }}
  .risk-grid {{ display: grid; grid-template-columns: 1fr 2fr; gap: 16px; margin-bottom: 18px; }}
  .table-wrap {{ overflow-x: auto; margin-bottom: 10px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 11px; }}
  table.sched-table {{ table-layout: fixed; width: 100%; font-size: 10.5px; }}
  table.sched-table.sched-md {{ font-size: 9.5px; }}
  table.sched-table.sched-lg {{ font-size: 8.4px; }}
  th, td {{
    border: 1px solid #DDD7C9; padding: 4px 5px; text-align: end; white-space: nowrap;
  }}
  table.sched-table th, table.sched-table td {{
    padding: 4px 3px; overflow: hidden; text-overflow: ellipsis;
  }}
  th {{ background: #0C1C3C; color: #F8F5EC; font-weight: 600; border-bottom: 2px solid #D4930A; }}
  th.lbl, td.lbl {{
    text-align: start; font-weight: 500; white-space: normal; word-break: break-word;
    line-height: 1.3;
  }}
  tr.total-row td {{ background: #F3EFE4; font-weight: 700; border-top: 1.5px solid #D4930A; }}
  tr.section-row td {{ background: #EFECE2; font-weight: 700; }}
  td.neg {{ color: #B91C1C; }}
  html[dir="rtl"] td:not(.lbl) {{ direction: ltr; text-align: left; unicode-bidi: embed; }}
  .page-break {{ page-break-before: always; break-before: page; }}
  .schedule-block {{ page-break-inside: avoid; break-inside: avoid; margin-bottom: 14px; }}
  @media print {{
    body {{
      background: #FFFFFF; padding: 0; margin: 0;
      -webkit-print-color-adjust: exact; print-color-adjust: exact;
    }}
    .container {{ border: none; padding: 0; max-width: none; width: 100%; }}
    .no-print {{ display: none !important; }}
    .table-wrap {{ overflow: visible !important; }}
    .chart-grid {{ grid-template-columns: 1fr 1fr; gap: 8px; }}
    .chart-card {{ padding: 6px; }}
    .chart-card svg {{ max-height: 78mm; width: 100%; height: auto; }}
    table.sched-table {{ font-size: 8.8px; }}
    table.sched-table.sched-md {{ font-size: 7.9px; }}
    table.sched-table.sched-lg {{ font-size: 6.9px; }}
    table.sched-table th, table.sched-table td {{ padding: 3px 2px; }}
    h2 {{ margin: 10px 0 6px; font-size: 13.5px; }}
    h3 {{ margin: 8px 0 4px; font-size: 11.5px; }}
  }}
</style>
</head>
<body>
<div class="container">
  <div class="cover-header">
    <div class="brand-header-group">
      {logo_html}
      <div>
        <h1>{escape(title)}</h1>
        <p class="subtitle">{escape(subtitle)}</p>
      </div>
    </div>
    <button class="print-btn no-print" onclick="window.print()">{escape(print_btn_label)}</button>
  </div>
  <div class="meta-line">{escape(meta_summary)}</div>
  <div class="kpi-grid">{kpi_html}</div>

  <h2>{escape(risk_heading)}</h2>
  <div class="risk-grid">
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="lbl">{escape(var_col_lbl)}</th>
            <th>{escape(thresh_col_lbl)}</th>
          </tr>
        </thead>
        <tbody>{"".join(sw_rows)}</tbody>
      </table>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th class="lbl">{escape(scen_col_lbl)}</th><th>NPV ({escape(ccy)})</th>
          <th>IRR</th><th>{escape(eq_irr_col_lbl)}</th></tr>
        </thead>
        <tbody>{scen_rows_html}</tbody>
      </table>
    </div>
  </div>

  <div class="page-break"></div>
  <h2>{escape(charts_heading)}</h2>
  <div class="chart-grid">{charts_html}</div>

  <div class="page-break"></div>
  <h2>{escape(sched_heading)}</h2>
  {schedules_html}
</div>
</body>
</html>"""


def generate_html_report_bytes(
    project: Project,
    results: CalculationResults | None = None,
    *,
    language: Language = "en",
    calendar: CalendarType = "gregorian",
    persian_digits: bool = False,
) -> bytes:
    """Return UTF-8 encoded HTML5 report bytes for browser Blob download."""
    return generate_html_report(
        project,
        results,
        language=language,
        calendar=calendar,
        persian_digits=persian_digits,
    ).encode("utf-8")


def generate_summary_pdf_bytes(
    project: Project,
    results: CalculationResults | None = None,
    *,
    language: Language = "en",
) -> bytes:
    """Generate a compact `fpdf2` executive summary PDF document."""
    res = results or run_financial_engine(project, include_economic=True)
    divisor = _SCALE_DIVISORS[project.unit_scale]
    ccy = project.currency.reference_currency
    kpis = res.kpis

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    logo_path = _resolve_logo_path("top_mark.png")
    if logo_path is not None:
        with contextlib.suppress(Exception):
            pdf.image(str(logo_path), x=pdf.w - 28, y=10, w=15)

    font_path = _resolve_font_path()
    use_ttf = font_path is not None
    if font_path is not None:
        pdf.add_font("Vazirmatn", "", str(font_path))
        font_family = "Vazirmatn"
    else:
        font_family = "Helvetica"

    title_txt = _pdf_safe_text(
        project.name.en or project.name.fa or project.id, allow_unicode=use_ttf
    )
    pdf.set_font(font_family, size=16)
    pdf.cell(0, 10, title_txt, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(font_family, size=10)
    subtitle_txt = _pdf_safe_text(
        f"UNIDO COMFAR III Feasibility Summary | {ccy} ({project.unit_scale}) | "
        f"{project.horizon.construction_periods}C+{project.horizon.production_periods}P | "
        f"Price basis: {res.price_basis}",
        allow_unicode=use_ttf,
    )
    pdf.cell(
        0,
        6,
        subtitle_txt,
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(4)

    rows = [
        ("NPV (Total Investment)", f"{kpis.npv_total_investment / divisor:,.2f} {ccy}"),
        (
            "IRR (Total Investment)",
            f"{(kpis.irr_total_investment.value or 0.0) * 100:.2f}%"
            if kpis.irr_total_investment.converged and kpis.irr_total_investment.value is not None
            else "N/A",
        ),
        ("NPV (Equity)", f"{kpis.npv_equity / divisor:,.2f} {ccy}"),
        (
            "IRR (Equity)",
            f"{(kpis.irr_equity.value or 0.0) * 100:.2f}%"
            if kpis.irr_equity.converged and kpis.irr_equity.value is not None
            else "N/A",
        ),
        (
            "Dynamic Payback",
            f"{kpis.dynamic_payback_periods:.1f} yrs"
            if kpis.dynamic_payback_periods is not None
            else "N/A",
        ),
        (
            "Break-Even Utilization",
            f"{kpis.break_even_utilization_avg * 100:.1f}%"
            if kpis.break_even_utilization_avg is not None
            else "N/A",
        ),
        ("Min DSCR", f"{kpis.min_dscr:.2f}x" if kpis.min_dscr is not None else "N/A"),
        (
            "Economic NPV (ENPV)",
            f"{(kpis.economic_npv or 0.0) / divisor:,.2f} {ccy}",
        ),
        (
            "Balance Sheet Check",
            f"{'Balanced' if res.balance_verified else 'Imbalanced'} "
            f"(max var: {res.max_balance_variance:.2e})",
        ),
    ]
    for lbl, val in rows:
        pdf.cell(90, 7, _pdf_safe_text(lbl, allow_unicode=use_ttf), border=1)
        pdf.cell(
            90,
            7,
            _pdf_safe_text(val, allow_unicode=use_ttf),
            border=1,
            new_x="LMARGIN",
            new_y="NEXT",
        )

    if language == "fa":
        pdf.ln(3)
        pdf.cell(
            0,
            6,
            "Note: For full RTL Persian layout & print pagination, use HTML Print-to-PDF export.",
            new_x="LMARGIN",
            new_y="NEXT",
        )

    return bytes(pdf.output())
