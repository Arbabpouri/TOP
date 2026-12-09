"""Auto-overdraft fixed-point solver and integrated P&L / cash planning loop (Rule 02)."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import Project
from core.engine.debt import DebtResult
from core.engine.depreciation import DepreciationResult
from core.engine.operations import OperationsResult
from core.engine.tax import PeriodTaxOutcome, TaxState, evaluate_tax_period
from core.engine.working_capital import WorkingCapitalResult


@dataclass(frozen=True, slots=True)
class CashPlanningResult:
    """Converged cash, overdraft, tax, reserve, and dividend trajectories."""

    overdraft_balance: list[float]
    overdraft_draw: list[float]
    overdraft_interest: list[float]
    ending_cash: list[float]
    net_cash_flow: list[float]
    total_inflows: list[float]
    total_outflows: list[float]
    tax_outcomes: list[PeriodTaxOutcome]
    paid_in_capital: list[float]
    legal_reserve_balance: list[float]
    retained_earnings: list[float]
    warnings: list[str]
    max_overdraft_residual: float


def solve_cash_and_overdraft(
    project: Project,
    *,
    dep: DepreciationResult,
    ops: OperationsResult,
    wc: WorkingCapitalResult,
    debt: DebtResult,
    tol: float = 1e-8,
    max_iter: int = 50,
) -> CashPlanningResult:
    """Solve per-period overdraft, tax, dividends, and ending cash until residual < 1e-6."""
    n = project.horizon.construction_periods
    total_periods = project.horizon.total_periods
    od_rate = project.financing.overdraft_interest_rate
    od_limit = project.financing.overdraft_limit
    min_cash = project.financing.minimum_cash_balance

    od_balance = [0.0] * total_periods
    od_draw = [0.0] * total_periods
    od_interest = [0.0] * total_periods
    ending_cash = [0.0] * total_periods
    net_cash_flow = [0.0] * total_periods
    total_inflows = [0.0] * total_periods
    total_outflows = [0.0] * total_periods
    tax_outcomes: list[PeriodTaxOutcome] = []
    paid_in_capital = [0.0] * total_periods
    legal_reserve_balance = [0.0] * total_periods
    retained_earnings = [0.0] * total_periods
    warnings: list[str] = []

    prev_cash = debt.initial_cash
    prev_od = 0.0
    tax_state = TaxState(paid_in_capital=debt.initial_cash)
    max_residual = 0.0

    for t in range(total_periods):
        total_dep_t = dep.total_depreciation[t] + debt.idc_depreciation[t]
        rev_t = ops.total_revenue[t]
        opex_t = ops.total_opex[t]
        capex_t = dep.total_capex[t]
        cap_idc_t = debt.total_capitalized_idc[t]
        delta_nwc_t = wc.delta_nwc[t]
        eq_in_t = debt.equity_inflows[t]
        loan_disb_t = debt.total_disbursement[t]
        debt_repay_t = debt.total_principal_repayment[t]
        exp_fin_t = debt.total_expensed_financial[t]

        od_t = 0.0
        next_state = tax_state
        outcome: PeriodTaxOutcome | None = None
        od_int_t = 0.0
        cash_before_od = 0.0
        inflow_t = 0.0
        outflow_t = 0.0

        for _iteration in range(max_iter):
            avg_od = 0.5 * (prev_od + od_t)
            od_int_t = avg_od * od_rate
            ebt_t = rev_t - opex_t - total_dep_t - exp_fin_t - od_int_t

            next_state, outcome = evaluate_tax_period(
                tax_state,
                ebt=ebt_t,
                capex_t=capex_t,
                equity_inflow_t=eq_in_t,
                period_idx=t,
                n_construction=n,
                tax_cfg=project.tax,
            )

            inflow_t = eq_in_t + loan_disb_t + rev_t
            outflow_t = (
                capex_t
                + cap_idc_t
                + opex_t
                + delta_nwc_t
                + debt_repay_t
                + exp_fin_t
                + od_int_t
                + outcome.corporate_tax
                + outcome.dividends
            )
            net_cf_t = inflow_t - outflow_t
            cash_before_od = prev_cash - prev_od + net_cf_t

            needed_od = max(0.0, min_cash - cash_before_od)
            new_od = od_limit if od_limit is not None and needed_od > od_limit else needed_od

            residual = abs(new_od - od_t)
            od_t = new_od
            if residual < tol:
                max_residual = max(max_residual, residual)
                break
        else:
            max_residual = max(max_residual, abs(new_od - od_t))
            warnings.append(
                f"Overdraft solver reached max iterations ({max_iter}) in period {t + 1}"
            )

        assert outcome is not None
        cash_t = cash_before_od + od_t
        if cash_t < min_cash - 1e-6:
            warnings.append(
                f"Liquidity deficit in period {t + 1}: cash={cash_t:.2f} < minimum={min_cash:.2f}"
            )

        od_balance[t] = od_t
        od_draw[t] = od_t - prev_od
        od_interest[t] = od_int_t
        ending_cash[t] = cash_t
        total_inflows[t] = inflow_t
        total_outflows[t] = outflow_t
        net_cash_flow[t] = inflow_t - outflow_t
        tax_outcomes.append(outcome)
        paid_in_capital[t] = next_state.paid_in_capital
        legal_reserve_balance[t] = next_state.legal_reserve
        retained_earnings[t] = next_state.retained_earnings

        prev_cash = cash_t
        prev_od = od_t
        tax_state = next_state

    return CashPlanningResult(
        overdraft_balance=od_balance,
        overdraft_draw=od_draw,
        overdraft_interest=od_interest,
        ending_cash=ending_cash,
        net_cash_flow=net_cash_flow,
        total_inflows=total_inflows,
        total_outflows=total_outflows,
        tax_outcomes=tax_outcomes,
        paid_in_capital=paid_in_capital,
        legal_reserve_balance=legal_reserve_balance,
        retained_earnings=retained_earnings,
        warnings=warnings,
        max_overdraft_residual=max_residual,
    )
