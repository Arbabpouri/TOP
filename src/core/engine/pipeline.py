"""End-to-end UNIDO financial/economic calculation pipeline and incremental expansion."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import (
    BilingualText,
    CalculationResults,
    KPIBundle,
    PriceBasis,
    Project,
    ScenarioConfig,
    ScheduleRow,
    ScheduleTable,
    SolverOutcome,
)
from core.engine.dcf import compute_dcf_and_kpis, compute_payback_periods
from core.engine.debt import compute_debt_and_equity
from core.engine.depreciation import compute_depreciation_and_capex
from core.engine.drivers import resolve_all_drivers
from core.engine.economic import compute_economic_analysis
from core.engine.operations import compute_operations
from core.engine.overdraft import solve_cash_and_overdraft
from core.engine.statements import build_statements_and_verify_balance
from core.engine.working_capital import compute_working_capital
from core.math.solvers import irr, mirr, npv


@dataclass(frozen=True, slots=True)
class IncrementalResults:
    """With-vs-without expansion incremental evaluation outputs."""

    with_results: CalculationResults
    without_results: CalculationResults | None
    incremental_kpis: KPIBundle
    incremental_schedule: ScheduleTable


def build_period_labels(project: Project) -> list[str]:
    """Generate `C1..Cn, P1..Pm` period labels for `project.horizon`."""
    return [
        project.horizon.period_code(period)
        for period in range(1, project.horizon.total_periods + 1)
    ]


def run_financial_engine(
    project: Project,
    *,
    price_basis: PriceBasis | None = None,
    scenario: ScenarioConfig | None = None,
    include_economic: bool = True,
) -> CalculationResults:
    """Execute the full pure-Python UNIDO COMFAR III pipeline on `project`."""
    effective_basis = price_basis or project.currency.price_basis
    period_labels = build_period_labels(project)

    resolved = resolve_all_drivers(project, price_basis=effective_basis, scenario=scenario)
    dep = compute_depreciation_and_capex(project, resolved.capex, resolved.escalation_factors)
    ops = compute_operations(project, resolved)
    wc = compute_working_capital(project, ops, dep.total_depreciation)
    debt = compute_debt_and_equity(project, scenario=scenario)
    cash = solve_cash_and_overdraft(project, dep=dep, ops=ops, wc=wc, debt=debt)
    bs = build_statements_and_verify_balance(
        project,
        period_labels,
        dep=dep,
        ops=ops,
        wc=wc,
        debt=debt,
        cash=cash,
    )
    dcf = compute_dcf_and_kpis(
        project,
        period_labels,
        dep=dep,
        ops=ops,
        wc=wc,
        debt=debt,
        cash=cash,
        bs=bs,
        scenario=scenario,
    )

    schedules: dict[str, ScheduleTable] = {
        "total_investment": bs.schedules["total_investment"],
        "operating_costs": bs.schedules["operating_costs"],
        "sales": bs.schedules["sales"],
        "working_capital": bs.schedules["working_capital"],
        "financing": bs.schedules["financing"],
        "income_statement": bs.schedules["income_statement"],
        "cash_flow_planning": bs.schedules["cash_flow_planning"],
        "dcf_total_investment": dcf.schedule_total_investment,
        "dcf_equity": dcf.schedule_equity,
        "balance_sheet": bs.schedules["balance_sheet"],
        "ratios_break_even": bs.schedules["ratios_break_even"],
    }

    kpis = dcf.kpis
    if include_economic:
        econ = compute_economic_analysis(
            project,
            period_labels,
            dep=dep,
            ops=ops,
            wc=wc,
            scenario=scenario,
        )
        kpis = kpis.model_copy(
            update={
                "economic_npv": econ.economic_npv,
                "economic_irr": econ.economic_irr,
            }
        )
        schedules["economic_analysis"] = econ.schedule

    return CalculationResults(
        project_id=project.id,
        price_basis=effective_basis,
        basis="financial",
        period_labels=period_labels,
        schedules=schedules,
        kpis=kpis,
        warnings=list(cash.warnings),
        balance_verified=True,
        max_balance_variance=bs.max_variance,
    )


def _extract_row_values(table: ScheduleTable, key: str) -> list[float]:
    for row in table.rows:
        if row.key == key:
            return list(row.values)
    raise KeyError(f"Schedule '{table.id}' missing row '{key}'")


def run_incremental_analysis(
    with_project: Project,
    without_project: Project | None = None,
    *,
    price_basis: PriceBasis | None = None,
) -> IncrementalResults:
    """Compute With-vs-Without incremental cash flows and KPIs for expansion projects."""
    baseline = without_project if without_project is not None else with_project.baseline_project
    with_res = run_financial_engine(with_project, price_basis=price_basis)

    if baseline is None:
        with_cf = _extract_row_values(with_res.schedules["dcf_total_investment"], "net_cash_flow")
        table = ScheduleTable(
            id="incremental_analysis",
            title=BilingualText(
                en="Incremental Cash Flow (With vs Without)",
                fa="جریان نقدی افزایشی (با طرح در برابر بدون طرح)",
            ),
            period_headers=with_res.period_labels,
            rows=[
                ScheduleRow(
                    key="incremental_net_cf",
                    label=BilingualText(
                        en="Incremental Net Cash Flow", fa="جریان نقد خالص افزایشی"
                    ),
                    values=with_cf,
                    total=sum(with_cf),
                    is_total=True,
                )
            ],
            currency=with_project.currency.reference_currency,
        )
        return IncrementalResults(
            with_results=with_res,
            without_results=None,
            incremental_kpis=with_res.kpis,
            incremental_schedule=table,
        )

    without_res = run_financial_engine(baseline, price_basis=price_basis)
    with_cf = _extract_row_values(with_res.schedules["dcf_total_investment"], "net_cash_flow")
    without_cf = _extract_row_values(without_res.schedules["dcf_total_investment"], "net_cash_flow")
    with_eq = _extract_row_values(with_res.schedules["dcf_equity"], "net_equity_cf")
    without_eq = _extract_row_values(without_res.schedules["dcf_equity"], "net_equity_cf")

    length = max(len(with_cf), len(without_cf))
    inc_cf = [
        (with_cf[i] if i < len(with_cf) else 0.0) - (without_cf[i] if i < len(without_cf) else 0.0)
        for i in range(length)
    ]
    inc_eq = [
        (with_eq[i] if i < len(with_eq) else 0.0) - (without_eq[i] if i < len(without_eq) else 0.0)
        for i in range(length)
    ]

    r_inv = with_project.discounting.discount_rate_total_inv
    r_eq = with_project.discounting.discount_rate_equity
    reinvest_r = (
        with_project.discounting.reinvestment_rate
        if with_project.discounting.reinvestment_rate is not None
        else r_inv
    )

    inc_npv_inv = npv(r_inv, inc_cf, start_period=1)
    inc_irr_inv = irr(inc_cf)
    inc_mirr_inv = mirr(inc_cf, r_inv, reinvest_r)
    inc_npv_eq = npv(r_eq, inc_eq, start_period=1)
    inc_irr_eq = irr(inc_eq)
    inc_disc = [cf / ((1.0 + r_inv) ** (i + 1)) for i, cf in enumerate(inc_cf)]

    headers = (
        with_res.period_labels
        if len(with_res.period_labels) >= len(without_res.period_labels)
        else without_res.period_labels
    )
    table = ScheduleTable(
        id="incremental_analysis",
        title=BilingualText(
            en="Incremental Cash Flow (With vs Without)",
            fa="جریان نقدی افزایشی (با طرح در برابر بدون طرح)",
        ),
        period_headers=headers,
        rows=[
            ScheduleRow(
                key="with_project_cf",
                label=BilingualText(en="With-Project Net Cash Flow", fa="جریان نقد با طرح"),
                values=with_cf + [0.0] * (length - len(with_cf)),
                total=sum(with_cf),
            ),
            ScheduleRow(
                key="without_project_cf",
                label=BilingualText(en="Without-Project Net Cash Flow", fa="جریان نقد بدون طرح"),
                values=without_cf + [0.0] * (length - len(without_cf)),
                total=sum(without_cf),
            ),
            ScheduleRow(
                key="incremental_net_cf",
                label=BilingualText(en="Incremental Net Cash Flow", fa="جریان نقد خالص افزایشی"),
                values=inc_cf,
                total=sum(inc_cf),
                is_total=True,
            ),
            ScheduleRow(
                key="incremental_equity_cf",
                label=BilingualText(
                    en="Incremental Equity Cash Flow",
                    fa="جریان نقد افزایشی سهامداران",
                ),
                values=inc_eq,
                total=sum(inc_eq),
            ),
        ],
        currency=with_project.currency.reference_currency,
    )

    inc_kpis = KPIBundle(
        npv_total_investment=inc_npv_inv,
        irr_total_investment=SolverOutcome(
            value=inc_irr_inv.value,
            converged=inc_irr_inv.converged,
            message=inc_irr_inv.message,
        ),
        mirr_total_investment=SolverOutcome(
            value=inc_mirr_inv.value,
            converged=inc_mirr_inv.converged,
            message=inc_mirr_inv.message,
        ),
        static_payback_periods=compute_payback_periods(inc_cf),
        dynamic_payback_periods=compute_payback_periods(inc_disc),
        npv_equity=inc_npv_eq,
        irr_equity=SolverOutcome(
            value=inc_irr_eq.value,
            converged=inc_irr_eq.converged,
            message=inc_irr_eq.message,
        ),
    )

    return IncrementalResults(
        with_results=with_res,
        without_results=without_res,
        incremental_kpis=inc_kpis,
        incremental_schedule=table,
    )
