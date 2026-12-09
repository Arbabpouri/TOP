"""Discounted Cash Flow Schedules 8 (Total Investment) & 9 (Equity) and KPI calculations."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import (
    BilingualText,
    KPIBundle,
    Project,
    ScenarioConfig,
    ScheduleRow,
    ScheduleTable,
    SolverOutcome,
)
from core.engine.debt import DebtResult
from core.engine.depreciation import DepreciationResult
from core.engine.operations import OperationsResult
from core.engine.overdraft import CashPlanningResult
from core.engine.statements import BalanceSheetResult
from core.engine.tax import compute_unlevered_tax_schedule
from core.engine.working_capital import WorkingCapitalResult
from core.math.solvers import SolverResult, irr, mirr, npv


@dataclass(frozen=True, slots=True)
class DCFResult:
    """DCF Schedules 8 & 9 and computed financial KPIs."""

    schedule_total_investment: ScheduleTable
    schedule_equity: ScheduleTable
    kpis: KPIBundle


def _to_outcome(res: SolverResult) -> SolverOutcome:
    return SolverOutcome(value=res.value, converged=res.converged, message=res.message)


def compute_payback_periods(cash_flows: list[float]) -> float | None:
    """Compute fractional payback period (in periods from period 1) or `None` if never."""
    cum = 0.0
    for idx, cf in enumerate(cash_flows):
        prev = cum
        cum += cf
        if idx > 0 and prev < 0.0 and cum >= 0.0 and cf > 0.0:
            fraction = (-prev) / cf
            return float(idx) + fraction
        if idx == 0 and cum > 0.0:
            return 0.0
    return None


def _discounted_series(
    cash_flows: list[float],
    rate: float,
    *,
    start_period: int = 1,
) -> list[float]:
    return [cf / ((1.0 + rate) ** (idx + start_period)) for idx, cf in enumerate(cash_flows)]


def _cumulative(values: list[float]) -> list[float]:
    out: list[float] = []
    acc = 0.0
    for val in values:
        acc += val
        out.append(acc)
    return out


def compute_dcf_and_kpis(
    project: Project,
    period_labels: list[str],
    *,
    dep: DepreciationResult,
    ops: OperationsResult,
    wc: WorkingCapitalResult,
    debt: DebtResult,
    cash: CashPlanningResult,
    bs: BalanceSheetResult,
    scenario: ScenarioConfig | None = None,
) -> DCFResult:
    """Build UNIDO Schedules 8 & 9 and compute NPV, IRR, MIRR, NPVR, BCR, and Paybacks."""
    n = project.horizon.construction_periods
    total_periods = project.horizon.total_periods
    ccy = project.currency.reference_currency
    delta_r = scenario.discount_rate_delta if scenario is not None else 0.0

    r_inv = max(-0.95, project.discounting.discount_rate_total_inv + delta_r)
    r_eq = max(-0.95, project.discounting.discount_rate_equity + delta_r)
    reinvest_r = (
        project.discounting.reinvestment_rate
        if project.discounting.reinvestment_rate is not None
        else r_inv
    )

    # Schedule 8: Total Investment (Unlevered — excludes all financing flows per Rule 02)
    unlevered_ebit = [
        ops.total_revenue[t] - ops.total_opex[t] - dep.total_depreciation[t]
        for t in range(total_periods)
    ]
    unlevered_tax = compute_unlevered_tax_schedule(
        ebit=unlevered_ebit,
        total_capex=dep.total_capex,
        n_construction=n,
        tax_cfg=project.tax,
    )

    terminal_salvage = [0.0] * total_periods
    terminal_nwc = [0.0] * total_periods
    if total_periods > 0:
        terminal_salvage[-1] = dep.salvage_value_end
        terminal_nwc[-1] = wc.terminal_recovery

    unlevered_inflows = [
        ops.total_revenue[t] + terminal_salvage[t] + terminal_nwc[t] for t in range(total_periods)
    ]
    unlevered_outflows = [
        dep.total_capex[t] + ops.total_opex[t] + wc.delta_nwc[t] + unlevered_tax[t]
        for t in range(total_periods)
    ]
    unlevered_net_cf = [unlevered_inflows[t] - unlevered_outflows[t] for t in range(total_periods)]
    unlevered_disc = _discounted_series(unlevered_net_cf, r_inv, start_period=1)
    unlevered_cum_disc = _cumulative(unlevered_disc)

    sched_8 = ScheduleTable(
        id="dcf_total_investment",
        title=BilingualText(
            en="Discounted Cash Flow — Total Investment",
            fa="جریان نقد تنزیل‌شده — کل سرمایه‌گذاری",
        ),
        period_headers=period_labels,
        rows=[
            ScheduleRow(
                key="inflows",
                label=BilingualText(
                    en="Operating & Terminal Inflows",
                    fa="ورودی‌های عملیاتی و پایانی",
                ),
                values=unlevered_inflows,
                total=sum(unlevered_inflows),
            ),
            ScheduleRow(
                key="capex",
                label=BilingualText(en="Fixed Investment (CapEx)", fa="سرمایه‌گذاری ثابت"),
                values=dep.total_capex,
                total=sum(dep.total_capex),
            ),
            ScheduleRow(
                key="opex",
                label=BilingualText(en="Operating Costs", fa="هزینه‌های عملیاتی"),
                values=ops.total_opex,
                total=sum(ops.total_opex),
            ),
            ScheduleRow(
                key="delta_nwc",
                label=BilingualText(en="Change in NWC", fa="تغییر سرمایه در گردش"),
                values=wc.delta_nwc,
                total=sum(wc.delta_nwc),
            ),
            ScheduleRow(
                key="unlevered_tax",
                label=BilingualText(en="Unlevered Income Tax", fa="مالیات بدون اهرم مالی"),
                values=unlevered_tax,
                total=sum(unlevered_tax),
            ),
            ScheduleRow(
                key="net_cash_flow",
                label=BilingualText(
                    en="Net Cash Flow (Total Investment)",
                    fa="جریان نقد خالص کل سرمایه‌گذاری",
                ),
                values=unlevered_net_cf,
                total=sum(unlevered_net_cf),
                is_total=True,
            ),
            ScheduleRow(
                key="discounted_cf",
                label=BilingualText(
                    en="Discounted Net Cash Flow",
                    fa="جریان نقد خالص تنزیل‌شده",
                ),
                values=unlevered_disc,
                total=sum(unlevered_disc),
            ),
            ScheduleRow(
                key="cum_discounted_cf",
                label=BilingualText(
                    en="Cumulative Discounted Cash Flow",
                    fa="جریان نقد تنزیل‌شده تجمعی",
                ),
                values=unlevered_cum_disc,
                total=unlevered_cum_disc[-1] if unlevered_cum_disc else 0.0,
                is_total=True,
            ),
        ],
        currency=ccy,
    )

    # Schedule 9: Equity DCF (Levered Free Cash Flow to Equity)
    # Include terminal recovery of NWC + residual fixed assets minus ending term debt/overdraft
    terminal_debt_payoff = [0.0] * total_periods
    if total_periods > 0:
        terminal_debt_payoff[-1] = debt.total_closing_debt[-1] + cash.overdraft_balance[-1]
        # Salvage includes remaining unamortized capitalized IDC if any? No, CapIDC is non-cash;
        # physical salvage comes from Fixed Assets (`dep.salvage_value_end`) + NWC recovery.

    equity_net_cf = [
        ops.total_revenue[t]
        + debt.total_disbursement[t]
        + terminal_salvage[t]
        + terminal_nwc[t]
        - dep.total_capex[t]
        - debt.total_capitalized_idc[t]
        - ops.total_opex[t]
        - wc.delta_nwc[t]
        - debt.total_principal_repayment[t]
        - debt.total_expensed_financial[t]
        - cash.overdraft_interest[t]
        - cash.tax_outcomes[t].corporate_tax
        - terminal_debt_payoff[t]
        for t in range(total_periods)
    ]
    # Initial cash sits idle until terminal liquidation, so net time value is neutral.
    equity_disc = _discounted_series(equity_net_cf, r_eq, start_period=1)
    equity_cum_disc = _cumulative(equity_disc)

    sched_9 = ScheduleTable(
        id="dcf_equity",
        title=BilingualText(
            en="Discounted Cash Flow — Equity",
            fa="جریان نقد تنزیل‌شده — آورده سهامداران",
        ),
        period_headers=period_labels,
        rows=[
            ScheduleRow(
                key="equity_inflows",
                label=BilingualText(
                    en="Operating, Loan & Terminal Inflows",
                    fa="ورودی‌های عملیاتی، وام و پایانی",
                ),
                values=[
                    ops.total_revenue[t]
                    + debt.total_disbursement[t]
                    + terminal_salvage[t]
                    + terminal_nwc[t]
                    for t in range(total_periods)
                ],
                total=sum(ops.total_revenue)
                + sum(debt.total_disbursement)
                + sum(terminal_salvage)
                + sum(terminal_nwc),
            ),
            ScheduleRow(
                key="debt_service_out",
                label=BilingualText(
                    en="Debt Principal, Interest & Fees",
                    fa="اصل، سود و کارمزد تسهیلات",
                ),
                values=[
                    debt.total_principal_repayment[t]
                    + debt.total_capitalized_idc[t]
                    + debt.total_expensed_financial[t]
                    + cash.overdraft_interest[t]
                    + terminal_debt_payoff[t]
                    for t in range(total_periods)
                ],
                total=sum(debt.total_principal_repayment)
                + sum(debt.total_capitalized_idc)
                + sum(debt.total_expensed_financial)
                + sum(cash.overdraft_interest)
                + sum(terminal_debt_payoff),
            ),
            ScheduleRow(
                key="net_equity_cf",
                label=BilingualText(en="Net Cash Flow to Equity", fa="جریان نقد خالص سهامداران"),
                values=equity_net_cf,
                total=sum(equity_net_cf),
                is_total=True,
            ),
            ScheduleRow(
                key="discounted_equity_cf",
                label=BilingualText(
                    en="Discounted Equity Cash Flow",
                    fa="جریان نقد سهامداران تنزیل‌شده",
                ),
                values=equity_disc,
                total=sum(equity_disc),
            ),
            ScheduleRow(
                key="cum_discounted_equity_cf",
                label=BilingualText(
                    en="Cumulative Discounted Equity CF",
                    fa="جریان نقد تنزیل‌شده تجمعی سهامداران",
                ),
                values=equity_cum_disc,
                total=equity_cum_disc[-1] if equity_cum_disc else 0.0,
                is_total=True,
            ),
        ],
        currency=ccy,
    )

    npv_inv = npv(r_inv, unlevered_net_cf, start_period=1)
    irr_inv = _to_outcome(irr(unlevered_net_cf))
    mirr_inv = _to_outcome(mirr(unlevered_net_cf, r_inv, reinvest_r))

    npv_eq = npv(r_eq, equity_net_cf, start_period=1)
    irr_eq = _to_outcome(irr(equity_net_cf))

    pv_investment = npv(
        r_inv,
        [dep.total_capex[t] + max(0.0, wc.delta_nwc[t]) for t in range(total_periods)],
        start_period=1,
    )
    npvr = (npv_inv / pv_investment) if pv_investment > 1e-9 else None

    pv_benefits = npv(r_inv, unlevered_inflows, start_period=1)
    pv_costs = npv(r_inv, unlevered_outflows, start_period=1)
    bcr = (pv_benefits / pv_costs) if pv_costs > 1e-9 else None

    kpis = KPIBundle(
        npv_total_investment=npv_inv,
        irr_total_investment=irr_inv,
        mirr_total_investment=mirr_inv,
        npvr=npvr,
        bcr=bcr,
        static_payback_periods=compute_payback_periods(unlevered_net_cf),
        dynamic_payback_periods=compute_payback_periods(unlevered_disc),
        npv_equity=npv_eq,
        irr_equity=irr_eq,
        break_even_utilization_avg=bs.break_even_utilization_avg,
        min_dscr=bs.min_dscr,
        avg_dscr=bs.avg_dscr,
    )

    return DCFResult(
        schedule_total_investment=sched_8,
        schedule_equity=sched_9,
        kpis=kpis,
    )
