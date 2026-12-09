"""Net working capital (MDC method) and terminal recovery (Rule 02)."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import Project, WorkingCapitalItem
from core.engine.operations import OperationsResult


@dataclass(frozen=True, slots=True)
class WorkingCapitalResult:
    """Working capital balances and per-period incremental changes (`Delta NWC`)."""

    balances_by_item: dict[str, list[float]]
    current_assets: list[float]
    current_liabilities: list[float]
    net_working_capital: list[float]
    delta_nwc: list[float]
    terminal_recovery: float


def _select_base_flow(
    item: WorkingCapitalItem,
    ops: OperationsResult,
    total_depreciation: list[float],
    total_periods: int,
) -> list[float]:
    if item.base_flow == "raw_materials":
        return ops.raw_materials_cost
    if item.base_flow in ("operating_costs", "cash_opex"):
        return ops.total_opex
    if item.base_flow == "production_costs":
        return [ops.total_opex[t] + total_depreciation[t] for t in range(total_periods)]
    if item.base_flow == "sales_revenue":
        return ops.total_revenue
    return [item.custom_base_by_period.get(t + 1, 0.0) for t in range(total_periods)]


def compute_working_capital(
    project: Project,
    ops: OperationsResult,
    total_depreciation: list[float],
) -> WorkingCapitalResult:
    """Compute CA, CL, NWC, Delta NWC, and terminal recovery via MDC (`CoT = 360 / MDC`)."""
    n = project.horizon.construction_periods
    total_periods = project.horizon.total_periods

    balances_by_item: dict[str, list[float]] = {}
    current_assets = [0.0] * total_periods
    current_liabilities = [0.0] * total_periods

    for wc_item in project.working_capital.items:
        bal = [0.0] * total_periods
        cot = wc_item.coefficient_of_turnover
        if wc_item.enabled and cot > 0.0:
            base_flow = _select_base_flow(wc_item, ops, total_depreciation, total_periods)
            start_idx = 0 if wc_item.base_flow == "custom" else n
            for t in range(start_idx, total_periods):
                bal[t] = base_flow[t] / cot
                if wc_item.side == "asset":
                    current_assets[t] += bal[t]
                else:
                    current_liabilities[t] += bal[t]
        balances_by_item[wc_item.id] = bal

    nwc = [current_assets[t] - current_liabilities[t] for t in range(total_periods)]
    delta_nwc = [0.0] * total_periods
    prev = 0.0
    for t in range(total_periods):
        delta_nwc[t] = nwc[t] - prev
        prev = nwc[t]

    terminal_recovery = nwc[-1] if (project.working_capital.recover_at_horizon_end and nwc) else 0.0

    return WorkingCapitalResult(
        balances_by_item=balances_by_item,
        current_assets=current_assets,
        current_liabilities=current_liabilities,
        net_working_capital=nwc,
        delta_nwc=delta_nwc,
        terminal_recovery=terminal_recovery,
    )
