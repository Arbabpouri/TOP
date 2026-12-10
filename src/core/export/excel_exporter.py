"""Multi-sheet Excel (`.xlsx`) UNIDO COMFAR III workbook exporter using `openpyxl`."""

from __future__ import annotations

import io
from collections.abc import Sequence

import openpyxl  # type: ignore[import-untyped]
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # type: ignore[import-untyped]
from openpyxl.utils import get_column_letter  # type: ignore[import-untyped]
from openpyxl.worksheet.worksheet import Worksheet  # type: ignore[import-untyped]

from core.domain import CalculationResults, Project, ScheduleTable, UnitScale
from core.engine import run_financial_engine, run_scenarios
from i18n.manager import CalendarType, Language, format_period_year, to_persian_digits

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

_SHEET_TITLES: dict[str, tuple[str, str]] = {
    "total_investment": ("1. Total Investment", "۱. کل سرمایه‌گذاری"),  # noqa: RUF001
    "operating_costs": ("2. Operating Costs", "۲. هزینه‌های عملیاتی"),
    "sales": ("3. Sales & Revenue", "۳. برنامه فروش"),
    "working_capital": ("4. Working Capital", "۴. سرمایه در گردش"),
    "financing": ("5. Financing & Debt", "۵. تامین مالی"),  # noqa: RUF001
    "income_statement": ("6. Income Statement", "۶. سود و زیان"),
    "cash_flow_planning": ("7. Cash Flow Plan", "۷. جریان نقدی"),  # noqa: RUF001
    "dcf_total_investment": ("8. DCF Total Inv", "۸. تنزیل سرمایه‌گذاری"),
    "dcf_equity": ("9. DCF Equity", "۹. تنزیل سهامدار"),
    "balance_sheet": ("10. Balance Sheet", "۱۰. ترازنامه"),  # noqa: RUF001
    "ratios_break_even": ("11. Ratios & BEP", "۱۱. نسبت‌ها و سربه‌سر"),  # noqa: RUF001
    "economic_analysis": ("12. Economic ENPV", "۱۲. تحلیل اقتصادی"),
}

_HEADER_FILL = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
_SUBHEADER_FILL = PatternFill(start_color="E8EEF5", end_color="E8EEF5", fill_type="solid")
_TOTAL_FILL = PatternFill(start_color="EEF3F8", end_color="EEF3F8", fill_type="solid")
_THIN_SIDE = Side(style="thin", color="CBD5E1")
_CELL_BORDER = Border(left=_THIN_SIDE, right=_THIN_SIDE, top=_THIN_SIDE, bottom=_THIN_SIDE)


def _safe_sheet_title(raw: str, existing: set[str]) -> str:
    cleaned = raw
    for ch in ("[", "]", "*", "?", ":", "/", "\\"):
        cleaned = cleaned.replace(ch, "-")
    cleaned = cleaned.strip()[:31] or "Sheet"
    candidate = cleaned
    counter = 2
    while candidate in existing:
        suffix = f"_{counter}"
        candidate = f"{cleaned[: 31 - len(suffix)]}{suffix}"
        counter += 1
    existing.add(candidate)
    return candidate


def _apply_sheet_chrome(ws: Worksheet, *, language: Language, freeze_cell: str = "B2") -> None:
    ws.views.sheetView[0].rightToLeft = language == "fa"
    ws.freeze_panes = freeze_cell


def _auto_fit_columns(ws: Worksheet, *, min_width: int = 12, max_width: int = 42) -> None:
    for col_cells in ws.columns:
        col_letter = get_column_letter(col_cells[0].column or 1)
        longest = max((len(str(c.value or "")) for c in col_cells), default=min_width)
        ws.column_dimensions[col_letter].width = max(min_width, min(max_width, longest + 3))


def _period_labels(
    project: Project,
    period_codes: Sequence[str],
    *,
    calendar: CalendarType,
    persian_digits: bool,
) -> list[str]:
    out: list[str] = []
    for idx, code in enumerate(period_codes):
        disp_code = to_persian_digits(code) if persian_digits else code
        if idx < project.horizon.total_periods:
            yr = format_period_year(
                project.horizon.start_year + idx,
                calendar=calendar,
                persian_digits=persian_digits,
            )
            out.append(f"{disp_code} ({yr})")
        else:
            out.append(disp_code)
    return out


def _write_summary_sheet(
    ws: Worksheet,
    project: Project,
    results: CalculationResults,
    *,
    language: Language,
    include_scenarios: bool,
) -> None:
    is_fa = language == "fa"
    divisor = _SCALE_DIVISORS[project.unit_scale]
    money_fmt = "#,##0;(#,##0);0" if project.unit_scale == "ones" else "#,##0.00;(#,##0.00);0.00"
    pct_fmt = "0.00%"
    font_name = "Vazirmatn" if is_fa else "Calibri"

    headers = ["شاخص / اطلاعات طرح", "مقدار"] if is_fa else ["Metric / Project Parameter", "Value"]
    ws.append(headers)
    for col_idx in (1, 2):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = _HEADER_FILL
        cell.font = Font(name=font_name, size=11, bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="right" if is_fa else "left", vertical="center")

    kpis = results.kpis
    meta_rows: list[tuple[str, str | float | None, str | None]] = [
        ("نام طرح" if is_fa else "Project Name", project.name.get(language), None),
        ("بخش / الگو" if is_fa else "Sector", project.sector_id, None),
        ("نوع طرح" if is_fa else "Study Mode", project.mode, None),
        (
            "ارز مرجع" if is_fa else "Reference Currency",
            project.currency.reference_currency,
            None,
        ),
        ("مقیاس واحد" if is_fa else "Unit Scale", project.unit_scale, None),
        ("مبنای قیمت" if is_fa else "Price Basis", results.price_basis, None),
        (
            "وضعیت ترازنامه" if is_fa else "Balance Sheet Verified",
            ("تراز ✓" if results.balance_verified else "نامتوازن ✗")
            if is_fa
            else ("Balanced ✓" if results.balance_verified else "Imbalanced ✗"),
            None,
        ),
        (
            "حداکثر اختلاف تراز" if is_fa else "Max Balance Variance",
            results.max_balance_variance,
            "0.00E+00",
        ),
        (
            "NPV کل سرمایه‌گذاری" if is_fa else "NPV (Total Investment)",
            kpis.npv_total_investment / divisor,
            money_fmt,
        ),
        (
            "IRR کل سرمایه‌گذاری" if is_fa else "IRR (Total Investment)",
            kpis.irr_total_investment.value,
            pct_fmt,
        ),
        (
            "MIRR کل سرمایه‌گذاری" if is_fa else "MIRR (Total Investment)",
            kpis.mirr_total_investment.value,
            pct_fmt,
        ),
        (
            "نسبت منفعت به هزینه (BCR)" if is_fa else "Benefit-Cost Ratio (BCR)",
            kpis.bcr,
            "0.00",
        ),
        (
            "NPV سهامداران" if is_fa else "NPV (Equity)",
            kpis.npv_equity / divisor,
            money_fmt,
        ),
        (
            "IRR سهامداران" if is_fa else "Equity IRR",
            kpis.irr_equity.value,
            pct_fmt,
        ),
        (
            "دوره بازگشت ساده (سال)" if is_fa else "Static Payback (yrs)",
            kpis.static_payback_periods,
            "0.0",
        ),
        (
            "دوره بازگشت پویا (سال)" if is_fa else "Dynamic Payback (yrs)",
            kpis.dynamic_payback_periods,
            "0.0",
        ),
        (
            "میانگین نقطه سربه‌سر (BEP)" if is_fa else "Avg Break-Even Utilization",
            kpis.break_even_utilization_avg,
            pct_fmt,
        ),
        (
            "حداقل نسبت پوشش بدهی (Min DSCR)" if is_fa else "Min DSCR",
            kpis.min_dscr,
            '0.00"x"',
        ),
        (
            "NPV اقتصادی (ENPV)" if is_fa else "Economic NPV (ENPV)",
            (kpis.economic_npv / divisor) if kpis.economic_npv is not None else None,
            money_fmt,
        ),
        (
            "IRR اقتصادی (EIRR)" if is_fa else "Economic IRR (EIRR)",
            kpis.economic_irr.value if kpis.economic_irr is not None else None,
            pct_fmt,
        ),
    ]

    for row_idx, (label, val, num_fmt) in enumerate(meta_rows, start=2):
        c1 = ws.cell(row=row_idx, column=1, value=label)
        c2 = ws.cell(row=row_idx, column=2, value=val if val is not None else "-")
        c1.font = Font(name=font_name, size=10, bold=True)
        c2.font = Font(name=font_name, size=10)
        c1.border = _CELL_BORDER
        c2.border = _CELL_BORDER
        c1.alignment = Alignment(horizontal="right" if is_fa else "left")
        c2.alignment = Alignment(horizontal="right" if isinstance(val, (int, float)) else "left")
        if isinstance(val, (int, float)) and num_fmt:
            c2.number_format = num_fmt

    if include_scenarios:
        scen_results = run_scenarios(project)
        start_row = len(meta_rows) + 4
        scen_headers = (
            ["سناریو", "NPV کل", "IRR کل", "NPV سهامدار", "IRR سهامدار", "حداقل DSCR"]
            if is_fa
            else ["Scenario", "NPV Total", "IRR Total", "Equity NPV", "Equity IRR", "Min DSCR"]
        )
        for col_idx, h_txt in enumerate(scen_headers, start=1):
            c = ws.cell(row=start_row, column=col_idx, value=h_txt)
            c.fill = _HEADER_FILL
            c.font = Font(name=font_name, size=10, bold=True, color="FFFFFF")
            c.border = _CELL_BORDER

        scen_names = {s.id: s.name.get(language) for s in project.scenarios}
        for offset, (sid, sres) in enumerate(scen_results.items(), start=1):
            r = start_row + offset
            sk = sres.kpis
            row_vals: list[tuple[str | float | None, str | None]] = [
                (scen_names.get(sid, sid), None),
                (sk.npv_total_investment / divisor, money_fmt),
                (sk.irr_total_investment.value, pct_fmt),
                (sk.npv_equity / divisor, money_fmt),
                (sk.irr_equity.value, pct_fmt),
                (sk.min_dscr, '0.00"x"'),
            ]
            for col_idx, (v, nf) in enumerate(row_vals, start=1):
                c = ws.cell(row=r, column=col_idx, value=v if v is not None else "-")
                c.font = Font(name=font_name, size=10)
                c.border = _CELL_BORDER
                if isinstance(v, (int, float)) and nf:
                    c.number_format = nf

    _apply_sheet_chrome(ws, language=language, freeze_cell="A2")
    _auto_fit_columns(ws)


def _write_inputs_sheet(
    ws: Worksheet,
    project: Project,
    *,
    language: Language,
    calendar: CalendarType,
    persian_digits: bool,
) -> None:
    is_fa = language == "fa"
    font_name = "Vazirmatn" if is_fa else "Calibri"
    divisor = _SCALE_DIVISORS[project.unit_scale]
    money_fmt = "#,##0;(#,##0);0" if project.unit_scale == "ones" else "#,##0.00;(#,##0.00);0.00"

    headers = (
        ["گروه", "شناسه", "عنوان", "ارز", "محرک / روش", "مجموع / پارامتر"]
        if is_fa
        else ["Section", "ID", "Label", "Currency", "Driver / Method", "Total / Parameter"]
    )
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(row=1, column=col_idx)
        c.fill = _HEADER_FILL
        c.font = Font(name=font_name, size=10, bold=True, color="FFFFFF")
        c.border = _CELL_BORDER

    row_idx = 2
    for cap in project.capex:
        vals = [
            "CapEx" if not is_fa else "سرمایه‌گذاری ثابت",
            cap.id,
            cap.label.get(language),
            cap.currency,
            f"{cap.category} / {cap.driver.mode} ({cap.depreciation_method}, {cap.useful_life}y)",
            f"Shadow={cap.shadow_factor:g}",
        ]
        for col_idx, v in enumerate(vals, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=v)
            cell.font = Font(name=font_name, size=10)
            cell.border = _CELL_BORDER
        row_idx += 1

    for rev in project.revenues:
        vals = [
            "Revenue" if not is_fa else "فروش و درآمد",
            rev.id,
            rev.label.get(language),
            rev.currency,
            rev.driver.mode,
            f"Shadow={rev.shadow_factor:g}",
        ]
        for col_idx, v in enumerate(vals, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=v)
            cell.font = Font(name=font_name, size=10)
            cell.border = _CELL_BORDER
        row_idx += 1

    for op in project.opex:
        vals = [
            "OpEx" if not is_fa else "هزینه عملیاتی",
            op.id,
            op.label.get(language),
            op.currency,
            f"{op.category} / {op.driver.mode}",
            f"VarShare={op.variable_share * 100:.0f}%",
        ]
        for col_idx, v in enumerate(vals, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=v)
            cell.font = Font(name=font_name, size=10)
            cell.border = _CELL_BORDER
        row_idx += 1

    for wc_item in project.working_capital.items:
        vals = [
            "Working Capital" if not is_fa else "سرمایه در گردش",
            wc_item.id,
            wc_item.label.get(language),
            project.currency.reference_currency,
            f"{wc_item.side} / {wc_item.base_flow}",
            f"MDC={wc_item.mdc:g}d",
        ]
        for col_idx, v in enumerate(vals, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=v)
            cell.font = Font(name=font_name, size=10)
            cell.border = _CELL_BORDER
        row_idx += 1

    for loan in project.financing.loans:
        vals_num = loan.principal / divisor
        terms_desc = (
            f"{loan.repayment_type} ({loan.interest_rate * 100:.2f}%, "
            f"{loan.grace_periods}g/{loan.repayment_periods}r)"
        )
        vals_row: list[str | float] = [
            "Loan" if not is_fa else "تسهیلات",
            loan.id,
            loan.label.get(language),
            loan.currency,
            terms_desc,
            vals_num,
        ]
        for col_idx, loan_val in enumerate(vals_row, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=loan_val)
            cell.font = Font(name=font_name, size=10)
            cell.border = _CELL_BORDER
            if isinstance(loan_val, float):
                cell.number_format = money_fmt
        row_idx += 1

    # Horizon utilization strip below inputs
    row_idx += 1
    p_codes = [project.horizon.period_code(i + 1) for i in range(project.horizon.total_periods)]
    p_hdrs = _period_labels(project, p_codes, calendar=calendar, persian_digits=persian_digits)
    u_hdr_label = "بهره‌برداری ظرفیت" if is_fa else "Capacity Utilization"
    c0 = ws.cell(row=row_idx, column=1, value=u_hdr_label)
    c0.fill = _SUBHEADER_FILL
    c0.font = Font(name=font_name, size=10, bold=True)
    for idx, hdr in enumerate(p_hdrs, start=2):
        hc = ws.cell(row=row_idx, column=idx, value=hdr)
        hc.fill = _SUBHEADER_FILL
        hc.font = Font(name=font_name, size=10, bold=True)
        u_val = (
            0.0
            if idx - 2 < project.horizon.construction_periods
            else project.horizon.capacity_utilization[
                idx - 2 - project.horizon.construction_periods
            ]
        )
        vc = ws.cell(row=row_idx + 1, column=idx, value=u_val)
        vc.font = Font(name=font_name, size=10)
        vc.number_format = "0.0%"

    _apply_sheet_chrome(ws, language=language, freeze_cell="A2")
    _auto_fit_columns(ws)


def _write_schedule_sheet(
    ws: Worksheet,
    project: Project,
    schedule: ScheduleTable,
    *,
    language: Language,
    calendar: CalendarType,
    persian_digits: bool,
) -> None:
    is_fa = language == "fa"
    font_name = "Vazirmatn" if is_fa else "Calibri"
    divisor = _SCALE_DIVISORS[project.unit_scale]
    money_fmt = (
        "#,##0;[Red](#,##0);0" if project.unit_scale == "ones" else "#,##0.00;[Red](#,##0.00);0.00"
    )
    pct_fmt = "0.0%;[Red](0.0%);0.0%"
    ratio_fmt = '0.00"x";[Red](0.00"x");0.00"x"'

    period_hdrs = _period_labels(
        project,
        schedule.period_headers,
        calendar=calendar,
        persian_digits=persian_digits,
    )
    total_lbl = "جمع / مانده" if is_fa else "Total / Ending"
    item_lbl = "شرح ردیف" if is_fa else "Line Item"
    headers = [item_lbl, *period_hdrs, total_lbl]
    ws.append(headers)

    for col_idx in range(1, len(headers) + 1):
        c = ws.cell(row=1, column=col_idx)
        c.fill = _HEADER_FILL
        c.font = Font(name=font_name, size=10, bold=True, color="FFFFFF")
        c.alignment = Alignment(
            horizontal=("right" if is_fa else "left") if col_idx == 1 else "center",
            vertical="center",
        )
        c.border = _CELL_BORDER

    for r_idx, s_row in enumerate(schedule.rows, start=2):
        indent = "  " * s_row.indent_level
        c_lbl = ws.cell(row=r_idx, column=1, value=f"{indent}{s_row.label.get(language)}")
        c_lbl.font = Font(
            name=font_name,
            size=10,
            bold=(s_row.is_total or s_row.is_section_header),
        )
        c_lbl.alignment = Alignment(horizontal="right" if is_fa else "left", vertical="center")
        c_lbl.border = _CELL_BORDER
        if s_row.is_total:
            c_lbl.fill = _TOTAL_FILL
        elif s_row.is_section_header:
            c_lbl.fill = _SUBHEADER_FILL

        if s_row.key in _PERCENT_ROW_KEYS:
            fmt = pct_fmt
            scale = 1.0
        elif s_row.key in _RATIO_ROW_KEYS:
            fmt = ratio_fmt
            scale = 1.0
        else:
            fmt = money_fmt
            scale = divisor

        for p_i in range(len(schedule.period_headers)):
            col_idx = p_i + 2
            raw_v = s_row.values[p_i] if p_i < len(s_row.values) else None
            val: float | None
            if (s_row.is_section_header and not s_row.values) or raw_v is None:
                val = None
            else:
                val = raw_v / scale
            cell = ws.cell(row=r_idx, column=col_idx, value=val)
            cell.font = Font(name=font_name, size=10, bold=s_row.is_total)
            cell.alignment = Alignment(horizontal="right", vertical="center")
            cell.border = _CELL_BORDER
            if val is not None:
                cell.number_format = fmt
            if s_row.is_total:
                cell.fill = _TOTAL_FILL

        total_col = len(schedule.period_headers) + 2
        t_val = None if s_row.total is None else s_row.total / scale
        c_tot = ws.cell(row=r_idx, column=total_col, value=t_val)
        c_tot.font = Font(name=font_name, size=10, bold=True)
        c_tot.alignment = Alignment(horizontal="right", vertical="center")
        c_tot.border = _CELL_BORDER
        if t_val is not None:
            c_tot.number_format = fmt
        if s_row.is_total:
            c_tot.fill = _TOTAL_FILL

    _apply_sheet_chrome(ws, language=language, freeze_cell="B2")
    _auto_fit_columns(ws)


def export_project_to_excel_bytes(
    project: Project,
    results: CalculationResults | None = None,
    *,
    language: Language = "en",
    calendar: CalendarType = "gregorian",
    persian_digits: bool = False,
    include_scenarios: bool = True,
) -> bytes:
    """Export KPIs, assumptions, scenarios, and all UNIDO schedules to `.xlsx` bytes."""
    resolved_results = results or run_financial_engine(project, include_economic=True)
    wb = openpyxl.Workbook()
    used_names: set[str] = set()

    summary_ws = wb.active
    assert summary_ws is not None
    summary_title = "خلاصه و شاخص‌ها" if language == "fa" else "Summary & KPIs"  # noqa: RUF001
    summary_ws.title = _safe_sheet_title(summary_title, used_names)
    _write_summary_sheet(
        summary_ws,
        project,
        resolved_results,
        language=language,
        include_scenarios=include_scenarios,
    )

    inputs_title = "مفروضات و ورودی‌ها" if language == "fa" else "Assumptions & Inputs"  # noqa: RUF001
    inputs_ws = wb.create_sheet(title=_safe_sheet_title(inputs_title, used_names))
    _write_inputs_sheet(
        inputs_ws,
        project,
        language=language,
        calendar=calendar,
        persian_digits=persian_digits,
    )

    for sched_id in _ORDERED_SCHEDULE_IDS:
        sched = resolved_results.schedules.get(sched_id)
        if sched is None:
            continue
        en_t, fa_t = _SHEET_TITLES.get(sched_id, (sched.title.en, sched.title.fa))
        ws = wb.create_sheet(
            title=_safe_sheet_title(fa_t if language == "fa" else en_t, used_names)
        )
        _write_schedule_sheet(
            ws,
            project,
            sched,
            language=language,
            calendar=calendar,
            persian_digits=persian_digits,
        )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
