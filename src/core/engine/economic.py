"""UNIDO Economic (Shadow-Price) Cost-Benefit Analysis stage (ENPV / EIRR)."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import (
    BilingualText,
    Project,
    ScenarioConfig,
    ScheduleRow,
    ScheduleTable,
    SolverOutcome,
)
from core.engine.depreciation import DepreciationResult
from core.engine.operations import OperationsResult
from core.engine.working_capital import WorkingCapitalResult
from core.math.solvers import irr, npv


@dataclass(frozen=True, slots=True)
class EconomicResult:
    """Shadow-priced economic net cash flows, ENPV, EIRR, and schedule."""

    economic_npv: float
    economic_irr: SolverOutcome
    economic_net_cf: list[float]
    schedule: ScheduleTable


def compute_economic_analysis(
    project: Project,
    period_labels: list[str],
    *,
    dep: DepreciationResult,
    ops: OperationsResult,
    wc: WorkingCapitalResult,
    scenario: ScenarioConfig | None = None,
) -> EconomicResult:
    """Compute shadow-priced Economic NPV and EIRR excluding taxes and financing transfers."""
    total_periods = project.horizon.total_periods
    ccy = project.currency.reference_currency
    delta_r = scenario.discount_rate_delta if scenario is not None else 0.0
    econ_rate = max(-0.95, project.discounting.economic_discount_rate + delta_r)

    econ_capex = [0.0] * total_periods
    capex_shadow_weighted_sum = 0.0
    capex_total_sum = 0.0
    for item in project.capex:
        if not item.enabled:
            continue
        series = dep.additions_by_item.get(item.id, [0.0] * total_periods)
        for t in range(total_periods):
            econ_capex[t] += series[t] * item.shadow_factor
            capex_shadow_weighted_sum += series[t] * item.shadow_factor
            capex_total_sum += series[t]

    avg_capex_shadow = (
        capex_shadow_weighted_sum / capex_total_sum if capex_total_sum > 1e-12 else 1.0
    )

    econ_rev = [0.0] * total_periods
    for rev_item in project.revenues:
        if not rev_item.enabled:
            continue
        series = ops.revenues_by_item.get(rev_item.id, [0.0] * total_periods)
        for t in range(total_periods):
            econ_rev[t] += series[t] * rev_item.shadow_factor

    econ_opex = [0.0] * total_periods
    for opex_item in project.opex:
        if not opex_item.enabled:
            continue
        series = ops.opex_by_item.get(opex_item.id, [0.0] * total_periods)
        for t in range(total_periods):
            econ_opex[t] += series[t] * opex_item.shadow_factor

    # Shadow-adjust Working Capital delta proportionally to economic vs financial opex/rev
    econ_delta_nwc = list(wc.delta_nwc)
    terminal_recovery = [0.0] * total_periods
    if total_periods > 0:
        terminal_recovery[-1] = (dep.salvage_value_end * avg_capex_shadow) + wc.terminal_recovery

    econ_net_cf = [
        econ_rev[t] + terminal_recovery[t] - econ_capex[t] - econ_opex[t] - econ_delta_nwc[t]
        for t in range(total_periods)
    ]

    enpv = npv(econ_rate, econ_net_cf, start_period=1)
    eirr_res = irr(econ_net_cf)
    eirr = SolverOutcome(
        value=eirr_res.value,
        converged=eirr_res.converged,
        message=eirr_res.message,
    )

    schedule = ScheduleTable(
        id="economic_analysis",
        title=BilingualText(
            en="Economic Cost-Benefit Analysis (Shadow Prices)",
            fa="تحلیل هزینه-فایده اقتصادی (قیمت‌های سایه‌ای)",
        ),
        period_headers=period_labels,
        rows=[
            ScheduleRow(
                key="econ_benefits",
                label=BilingualText(
                    en="Economic Benefits (Shadow Revenue)",
                    fa="منافع اقتصادی",
                ),
                values=econ_rev,
                total=sum(econ_rev),
            ),
            ScheduleRow(
                key="econ_capex",
                label=BilingualText(
                    en="Economic Investment (Shadow CapEx)",
                    fa="سرمایه‌گذاری اقتصادی",
                ),
                values=econ_capex,
                total=sum(econ_capex),
            ),
            ScheduleRow(
                key="econ_opex",
                label=BilingualText(
                    en="Economic Operating Costs",
                    fa="هزینه‌های عملیاتی اقتصادی",
                ),
                values=econ_opex,
                total=sum(econ_opex),
            ),
            ScheduleRow(
                key="econ_terminal",
                label=BilingualText(
                    en="Economic Terminal Recovery", fa="ارزش بازیافت پایانی اقتصادی"
                ),
                values=terminal_recovery,
                total=sum(terminal_recovery),
            ),
            ScheduleRow(
                key="econ_net_cf",
                label=BilingualText(en="Economic Net Benefit Flow", fa="جریان خالص منافع اقتصادی"),
                values=econ_net_cf,
                total=sum(econ_net_cf),
                is_total=True,
            ),
        ],
        currency=ccy,
    )

    return EconomicResult(
        economic_npv=enpv,
        economic_irr=eirr,
        economic_net_cf=econ_net_cf,
        schedule=schedule,
    )
