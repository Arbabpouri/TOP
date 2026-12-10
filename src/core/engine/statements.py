"""UNIDO Schedules 1-7, 10 (Balance Sheet with invariant check), and 11 (Ratios & BEP)."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import BilingualText, Project, ScheduleRow, ScheduleTable
from core.engine.debt import DebtResult
from core.engine.depreciation import DepreciationResult
from core.engine.errors import AccountingImbalanceError
from core.engine.operations import OperationsResult
from core.engine.overdraft import CashPlanningResult
from core.engine.working_capital import WorkingCapitalResult

BALANCE_TOLERANCE = 1e-4


@dataclass(frozen=True, slots=True)
class BalanceSheetResult:
    """Verified Balance Sheet arrays and schedules."""

    total_assets: list[float]
    total_liabilities: list[float]
    total_equity: list[float]
    max_variance: float
    schedules: dict[str, ScheduleTable]
    break_even_utilization_avg: float | None
    min_dscr: float | None
    avg_dscr: float | None


def _row(
    key: str,
    en: str,
    fa: str,
    values: list[float],
    *,
    is_total: bool = False,
    total_override: float | None = None,
    indent: int = 0,
) -> ScheduleRow:
    return ScheduleRow(
        key=key,
        label=BilingualText(en=en, fa=fa),
        values=list(values),
        total=sum(values) if total_override is None else total_override,
        is_total=is_total,
        indent_level=indent,
    )


def build_statements_and_verify_balance(
    project: Project,
    period_labels: list[str],
    *,
    dep: DepreciationResult,
    ops: OperationsResult,
    wc: WorkingCapitalResult,
    debt: DebtResult,
    cash: CashPlanningResult,
) -> BalanceSheetResult:
    """Construct UNIDO Schedules 1-7, 10, 11 and enforce Balance Sheet equilibrium."""
    n = project.horizon.construction_periods
    total_periods = project.horizon.total_periods
    ccy = project.currency.reference_currency

    net_fixed_assets = [
        dep.net_fixed_assets[t] + debt.cum_capitalized_idc[t] - debt.cum_idc_depreciation[t]
        for t in range(total_periods)
    ]
    total_dep = [dep.total_depreciation[t] + debt.idc_depreciation[t] for t in range(total_periods)]

    total_assets: list[float] = []
    total_liabilities: list[float] = []
    total_equity: list[float] = []
    variances: list[float] = []
    max_variance = 0.0

    for t in range(total_periods):
        assets_t = cash.ending_cash[t] + wc.current_assets[t] + net_fixed_assets[t]
        liab_t = wc.current_liabilities[t] + debt.total_closing_debt[t] + cash.overdraft_balance[t]
        eq_t = cash.paid_in_capital[t] + cash.legal_reserve_balance[t] + cash.retained_earnings[t]
        var_t = assets_t - (liab_t + eq_t)
        if abs(var_t) >= BALANCE_TOLERANCE:
            raise AccountingImbalanceError(period=t + 1, variance=var_t)

        total_assets.append(assets_t)
        total_liabilities.append(liab_t)
        total_equity.append(eq_t)
        variances.append(var_t)
        max_variance = max(max_variance, abs(var_t))

    # Schedule 1: Total Investment
    total_investment_row = [
        dep.total_capex[t] + debt.total_capitalized_idc[t] + wc.delta_nwc[t]
        for t in range(total_periods)
    ]
    sched_1_rows = [
        _row(
            item.id,
            item.label.en,
            item.label.fa,
            dep.additions_by_item[item.id],
            indent=1,
        )
        for item in project.capex
        if item.enabled
    ]
    sched_1_rows.extend(
        [
            _row("capex_total", "Total Fixed Investment", "جمع سرمایه‌گذاری ثابت", dep.total_capex),
            _row(
                "cap_idc",
                "Capitalized Interest & Fees (IDC)",
                "سود و کارمزد سرمایه‌شده دوران ساخت",
                debt.total_capitalized_idc,
            ),
            _row(
                "delta_nwc",
                "Increase in Net Working Capital",
                "تغییر سرمایه در گردش",
                wc.delta_nwc,
            ),
            _row(
                "total_investment",
                "Total Investment Costs",
                "جمع کل سرمایه‌گذاری",
                total_investment_row,
                is_total=True,
            ),
        ]
    )
    sched_1 = ScheduleTable(
        id="total_investment",
        title=BilingualText(en="Total Investment Schedule", fa="جدول کل سرمایه‌گذاری"),
        period_headers=period_labels,
        rows=sched_1_rows,
        currency=ccy,
    )

    # Schedule 2: Operating Costs
    sched_2_rows = [
        _row(
            item.id,
            item.label.en,
            item.label.fa,
            ops.opex_by_item[item.id],
            indent=1,
        )
        for item in project.opex
        if item.enabled
    ]
    sched_2_rows.extend(
        [
            _row("fixed_opex", "Fixed Operating Costs", "هزینه‌های عملیاتی ثابت", ops.fixed_opex),
            _row(
                "variable_opex",
                "Variable Operating Costs",
                "هزینه‌های عملیاتی متغیر",
                ops.variable_opex,
            ),
            _row(
                "total_opex",
                "Total Cash Operating Costs",
                "جمع هزینه‌های عملیاتی نقدی",
                ops.total_opex,
                is_total=True,
            ),
            _row("depreciation", "Depreciation & Amortization", "استهلاک دارایی‌ها", total_dep),  # noqa: RUF001
            _row(
                "total_prod_costs",
                "Total Production Costs",
                "جمع بهای تمام‌شده تولید",
                [ops.total_opex[t] + total_dep[t] for t in range(total_periods)],
                is_total=True,
            ),
        ]
    )
    sched_2 = ScheduleTable(
        id="operating_costs",
        title=BilingualText(en="Operating Costs Schedule", fa="جدول هزینه‌های عملیاتی"),
        period_headers=period_labels,
        rows=sched_2_rows,
        currency=ccy,
    )

    # Schedule 3: Sales & Revenue
    sched_3_rows = [
        _row(
            item.id,
            item.label.en,
            item.label.fa,
            ops.revenues_by_item[item.id],
            indent=1,
        )
        for item in project.revenues
        if item.enabled
    ]
    util_series = [0.0] * n + list(project.horizon.capacity_utilization)
    sched_3_rows.extend(
        [
            _row(
                "capacity_utilization",
                "Capacity Utilization",
                "نرخ بهره‌برداری از ظرفیت",
                util_series,
                total_override=(
                    sum(project.horizon.capacity_utilization)
                    / len(project.horizon.capacity_utilization)
                    if project.horizon.capacity_utilization
                    else 0.0
                ),
            ),
            _row(
                "total_revenue",
                "Total Sales Revenue",
                "جمع درآمد فروش",
                ops.total_revenue,
                is_total=True,
            ),
        ]
    )
    sched_3 = ScheduleTable(
        id="sales",
        title=BilingualText(en="Sales & Revenue Schedule", fa="جدول فروش و درآمد"),
        period_headers=period_labels,
        rows=sched_3_rows,
        currency=ccy,
    )

    # Schedule 4: Working Capital
    sched_4_rows = [
        _row(
            item.id,
            item.label.en,
            item.label.fa,
            wc.balances_by_item[item.id],
            indent=1,
        )
        for item in project.working_capital.items
        if item.enabled
    ]
    sched_4_rows.extend(
        [
            _row(
                "current_assets",
                "Total Current Assets (excl. Cash)",
                "جمع دارایی‌های جاری (بدون نقد)",
                wc.current_assets,
                total_override=wc.current_assets[-1] if wc.current_assets else 0.0,
            ),
            _row(
                "current_liabilities",
                "Total Current Liabilities",
                "جمع بدهی‌های جاری",
                wc.current_liabilities,
                total_override=wc.current_liabilities[-1] if wc.current_liabilities else 0.0,
            ),
            _row(
                "nwc",
                "Net Working Capital (NWC)",
                "سرمایه در گردش خالص",
                wc.net_working_capital,
                is_total=True,
                total_override=wc.net_working_capital[-1] if wc.net_working_capital else 0.0,
            ),
            _row("delta_nwc", "Change in NWC (Delta NWC)", "تغییر سرمایه در گردش", wc.delta_nwc),
        ]
    )
    sched_4 = ScheduleTable(
        id="working_capital",
        title=BilingualText(en="Net Working Capital Schedule", fa="جدول سرمایه در گردش"),
        period_headers=period_labels,
        rows=sched_4_rows,
        currency=ccy,
    )

    # Schedule 5: Financing & Debt Service
    sched_5 = ScheduleTable(
        id="financing",
        title=BilingualText(en="Financing & Debt Service", fa="جدول تامین مالی و بازپرداخت بدهی"),
        period_headers=period_labels,
        rows=[
            _row("equity_inflow", "Paid-In Equity", "آورده سهامداران", debt.equity_inflows),
            _row("loan_disb", "Loan Disbursements", "تسهیلات دریافتی", debt.total_disbursement),
            _row(
                "principal_repay",
                "Principal Repayments",
                "بازپرداخت اصل تسهیلات",
                debt.total_principal_repayment,
            ),
            _row(
                "interest_fees",
                "Term Loan Interest & Fees",
                "سود و کارمزد تسهیلات",
                [debt.total_interest[t] + debt.total_fees[t] for t in range(total_periods)],
            ),
            _row(
                "overdraft_draw",
                "Overdraft Draw / (Repay)",
                "تغییر اضافه‌برداشت بانکی",
                cash.overdraft_draw,
            ),
            _row(
                "overdraft_interest",
                "Overdraft Interest",
                "هزینه سود اضافه‌برداشت",
                cash.overdraft_interest,
            ),
            _row(
                "closing_debt",
                "Closing Long-Term Debt",
                "مانده تسهیلات بلندمدت",
                debt.total_closing_debt,
                is_total=True,
                total_override=debt.total_closing_debt[-1] if debt.total_closing_debt else 0.0,
            ),
        ],
        currency=ccy,
    )

    # Schedule 6: Income Statement (P&L)
    ebitda = [ops.total_revenue[t] - ops.total_opex[t] for t in range(total_periods)]
    ebit = [ebitda[t] - total_dep[t] for t in range(total_periods)]
    ebt = [out.ebt for out in cash.tax_outcomes]
    tax_col = [out.corporate_tax for out in cash.tax_outcomes]
    net_inc = [out.net_income for out in cash.tax_outcomes]
    res_add = [out.legal_reserve_add for out in cash.tax_outcomes]
    divs = [out.dividends for out in cash.tax_outcomes]

    sched_6 = ScheduleTable(
        id="income_statement",
        title=BilingualText(en="Income Statement (P&L)", fa="صورت سود و زیان"),
        period_headers=period_labels,
        rows=[
            _row("revenue", "Sales Revenue", "درآمد فروش", ops.total_revenue),
            _row("opex", "Cash Operating Costs", "هزینه‌های عملیاتی نقدی", ops.total_opex),
            _row("ebitda", "EBITDA", "سود عملیاتی قبل از استهلاک", ebitda, is_total=True),
            _row("depreciation", "Depreciation & Amortization", "استهلاک", total_dep),
            _row("ebit", "EBIT (Operating Profit)", "سود عملیاتی (EBIT)", ebit),
            _row(
                "fin_expense",
                "Expensed Loan Interest & Fees",
                "هزینه مالی تسهیلات",
                debt.total_expensed_financial,
            ),
            _row("od_interest", "Overdraft Interest", "سود اضافه‌برداشت", cash.overdraft_interest),
            _row("ebt", "Profit Before Tax (EBT)", "سود قبل از مالیات", ebt),
            _row("tax", "Corporate Income Tax", "مالیات بر درآمد", tax_col),
            _row("net_income", "Net Income", "سود خالص", net_inc, is_total=True),
            _row("legal_reserve_add", "Legal Reserve Allocation", "ذخیره قانونی", res_add),
            _row("dividends", "Dividends Paid", "سود سهام پرداختی", divs),
            _row(
                "retained_earnings",
                "Accumulated Retained Earnings",
                "سود انباشته پایان دوره",
                cash.retained_earnings,
                total_override=cash.retained_earnings[-1] if cash.retained_earnings else 0.0,
            ),
        ],
        currency=ccy,
    )

    # Schedule 7: Cash Flow for Financial Planning
    sched_7 = ScheduleTable(
        id="cash_flow_planning",
        title=BilingualText(
            en="Cash Flow for Financial Planning",
            fa="جریان نقدی برنامه‌ریزی مالی",
        ),
        period_headers=period_labels,
        rows=[
            _row("inflows", "Total Cash Inflows", "جمع ورودی‌های نقدی", cash.total_inflows),
            _row("outflows", "Total Cash Outflows", "جمع خروجی‌های نقدی", cash.total_outflows),
            _row(
                "net_cash_flow",
                "Net Cash Flow (before Overdraft)",
                "جریان نقد خالص (قبل از اضافه‌برداشت)",
                cash.net_cash_flow,
                is_total=True,
            ),
            _row(
                "overdraft_balance",
                "Closing Overdraft Balance",
                "مانده اضافه‌برداشت پایان دوره",
                cash.overdraft_balance,
                total_override=cash.overdraft_balance[-1] if cash.overdraft_balance else 0.0,
            ),
            _row(
                "ending_cash",
                "Closing Cash Balance",
                "موجودی نقد پایان دوره",
                cash.ending_cash,
                is_total=True,
                total_override=cash.ending_cash[-1] if cash.ending_cash else 0.0,
            ),
        ],
        currency=ccy,
    )

    # Schedule 10: Balance Sheet
    sched_10 = ScheduleTable(
        id="balance_sheet",
        title=BilingualText(en="Balance Sheet", fa="ترازنامه"),
        period_headers=period_labels,
        rows=[
            _row(
                "cash",
                "Cash & Bank",
                "نقد و بانک",
                cash.ending_cash,
                total_override=cash.ending_cash[-1] if cash.ending_cash else 0.0,
                indent=1,
            ),
            _row(
                "current_assets",
                "Current Assets (Working Capital)",
                "دارایی‌های جاری (سرمایه در گردش)",
                wc.current_assets,
                total_override=wc.current_assets[-1] if wc.current_assets else 0.0,
                indent=1,
            ),
            _row(
                "net_fixed_assets",
                "Net Fixed Assets",
                "دارایی‌های ثابت خالص",
                net_fixed_assets,
                total_override=net_fixed_assets[-1] if net_fixed_assets else 0.0,
                indent=1,
            ),
            _row(
                "total_assets",
                "Total Assets",
                "جمع دارایی‌ها",  # noqa: RUF001
                total_assets,
                is_total=True,
                total_override=total_assets[-1] if total_assets else 0.0,
            ),
            _row(
                "current_liabilities",
                "Current Liabilities",
                "بدهی‌های جاری",
                wc.current_liabilities,
                total_override=wc.current_liabilities[-1] if wc.current_liabilities else 0.0,
                indent=1,
            ),
            _row(
                "long_term_debt",
                "Long-Term Debt",
                "بدهی‌های بلندمدت",
                debt.total_closing_debt,
                total_override=debt.total_closing_debt[-1] if debt.total_closing_debt else 0.0,
                indent=1,
            ),
            _row(
                "overdraft",
                "Bank Overdraft",
                "اضافه‌برداشت بانکی",
                cash.overdraft_balance,
                total_override=cash.overdraft_balance[-1] if cash.overdraft_balance else 0.0,
                indent=1,
            ),
            _row(
                "total_liabilities",
                "Total Liabilities",
                "جمع بدهی‌ها",  # noqa: RUF001
                total_liabilities,
                is_total=True,
                total_override=total_liabilities[-1] if total_liabilities else 0.0,
            ),
            _row(
                "paid_in_capital",
                "Paid-In Share Capital",
                "سرمایه پرداخت‌شده",
                cash.paid_in_capital,
                total_override=cash.paid_in_capital[-1] if cash.paid_in_capital else 0.0,
                indent=1,
            ),
            _row(
                "legal_reserve",
                "Legal Reserve",
                "ذخیره قانونی",
                cash.legal_reserve_balance,
                total_override=(
                    cash.legal_reserve_balance[-1] if cash.legal_reserve_balance else 0.0
                ),
                indent=1,
            ),
            _row(
                "retained_earnings",
                "Retained Earnings",
                "سود انباشته",
                cash.retained_earnings,
                total_override=cash.retained_earnings[-1] if cash.retained_earnings else 0.0,
                indent=1,
            ),
            _row(
                "total_equity",
                "Total Equity",
                "جمع حقوق صاحبان سهام",
                total_equity,
                is_total=True,
                total_override=total_equity[-1] if total_equity else 0.0,
            ),
            _row(
                "balance_variance",
                "Balance Variance (Assets - L - E)",
                "اختلاف تراز (دارایی - بدهی - سرمایه)",
                variances,
                total_override=max_variance,
            ),
        ],
        currency=ccy,
    )

    # Schedule 11: Ratios & Break-Even
    dscr_series = [0.0] * total_periods
    dscr_samples: list[float] = []
    bep_util_series = [0.0] * total_periods
    bep_rev_series = [0.0] * total_periods
    bep_samples: list[float] = []
    current_ratio = [0.0] * total_periods
    debt_to_equity = [0.0] * total_periods
    roe = [0.0] * total_periods

    for t in range(total_periods):
        liab_curr = wc.current_liabilities[t] + cash.overdraft_balance[t]
        if liab_curr > 1e-9:
            current_ratio[t] = (cash.ending_cash[t] + wc.current_assets[t]) / liab_curr
        if total_equity[t] > 1e-9:
            debt_to_equity[t] = total_liabilities[t] / total_equity[t]
            roe[t] = net_inc[t] / total_equity[t]

        if t >= n:
            ds = debt.total_debt_service[t] + cash.overdraft_interest[t]
            if ds > 1e-9:
                cfads = ebitda[t] - tax_col[t]
                dscr_t = cfads / ds
                dscr_series[t] = dscr_t
                dscr_samples.append(dscr_t)

            # Break-even utilization = (Fixed OpEx + Dep + Financial) / Contribution Margin at 100%
            u_t = project.horizon.capacity_utilization[t - n]
            rev_full = ops.total_revenue[t] / u_t if u_t > 1e-9 else 0.0
            var_full = ops.variable_opex[t] / u_t if u_t > 1e-9 else 0.0
            contrib_full = rev_full - var_full
            fixed_all = (
                ops.fixed_opex[t]
                + total_dep[t]
                + debt.total_expensed_financial[t]
                + cash.overdraft_interest[t]
            )
            if contrib_full > 1e-9:
                bep_u = fixed_all / contrib_full
                bep_util_series[t] = bep_u
                bep_rev_series[t] = bep_u * rev_full
                bep_samples.append(bep_u)

    sched_11 = ScheduleTable(
        id="ratios_break_even",
        title=BilingualText(en="Financial Ratios & Break-Even", fa="نسبت‌های مالی و نقطه سربه‌سر"),
        period_headers=period_labels,
        rows=[
            _row(
                "dscr",
                "Debt Service Coverage Ratio (DSCR)",
                "نسبت پوشش بدهی (DSCR)",
                dscr_series,
            ),
            _row("current_ratio", "Current Ratio", "نسبت جاری", current_ratio),
            _row(
                "debt_to_equity",
                "Debt to Equity Ratio",
                "نسبت بدهی به حقوق صاحبان سهام",
                debt_to_equity,
            ),
            _row("roe", "Return on Equity (ROE)", "بازده حقوق صاحبان سهام", roe),
            _row(
                "bep_utilization",
                "Break-Even Capacity Utilization",
                "ظرفیت نقطه سربه‌سر",
                bep_util_series,
            ),
            _row("bep_revenue", "Break-Even Revenue", "فروش نقطه سربه‌سر", bep_rev_series),
        ],
        currency=ccy,
    )

    return BalanceSheetResult(
        total_assets=total_assets,
        total_liabilities=total_liabilities,
        total_equity=total_equity,
        max_variance=max_variance,
        schedules={
            "total_investment": sched_1,
            "operating_costs": sched_2,
            "sales": sched_3,
            "working_capital": sched_4,
            "financing": sched_5,
            "income_statement": sched_6,
            "cash_flow_planning": sched_7,
            "balance_sheet": sched_10,
            "ratios_break_even": sched_11,
        },
        break_even_utilization_avg=(sum(bep_samples) / len(bep_samples)) if bep_samples else None,
        min_dscr=min(dscr_samples) if dscr_samples else None,
        avg_dscr=(sum(dscr_samples) / len(dscr_samples)) if dscr_samples else None,
    )
