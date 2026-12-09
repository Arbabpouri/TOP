"""Multi-loan debt service, IDC capitalization/expensing, and equity inflow stage."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import LoanFacility, Project, ScenarioConfig
from core.engine.escalation import resolve_fx_series
from core.math.solvers import pmt


@dataclass(frozen=True, slots=True)
class LoanSchedule:
    """Per-period debt schedule for a single loan facility in reference currency."""

    loan_id: str
    opening_balance: list[float]
    disbursement: list[float]
    principal_repayment: list[float]
    interest: list[float]
    fees: list[float]
    closing_balance: list[float]
    capitalized_idc: list[float]
    expensed_cost: list[float]


@dataclass(frozen=True, slots=True)
class DebtResult:
    """Aggregated debt service, capitalized IDC + IDC depreciation, and equity inflows."""

    loan_schedules: dict[str, LoanSchedule]
    equity_inflows: list[float]
    initial_cash: float
    total_disbursement: list[float]
    total_principal_repayment: list[float]
    total_interest: list[float]
    total_fees: list[float]
    total_debt_service: list[float]
    total_closing_debt: list[float]
    total_capitalized_idc: list[float]
    total_expensed_financial: list[float]
    idc_depreciation: list[float]
    cum_capitalized_idc: list[float]
    cum_idc_depreciation: list[float]


def _resolve_single_loan(
    loan: LoanFacility,
    project: Project,
    *,
    fx_rates: list[float],
) -> LoanSchedule:
    n = project.horizon.construction_periods
    total_periods = project.horizon.total_periods

    opening = [0.0] * total_periods
    disb = [0.0] * total_periods
    repay = [0.0] * total_periods
    interest = [0.0] * total_periods
    fees = [0.0] * total_periods
    closing = [0.0] * total_periods
    cap_idc = [0.0] * total_periods
    exp_cost = [0.0] * total_periods

    if not loan.enabled:
        return LoanSchedule(
            loan_id=loan.id,
            opening_balance=opening,
            disbursement=disb,
            principal_repayment=repay,
            interest=interest,
            fees=fees,
            closing_balance=closing,
            capitalized_idc=cap_idc,
            expensed_cost=exp_cost,
        )

    if loan.disbursement_by_period:
        for t in range(total_periods):
            disb[t] = loan.disbursement_by_period.get(t + 1, 0.0) * fx_rates[t]
    elif loan.principal > 0.0:
        disb[0] = loan.principal * fx_rates[0]

    total_committed = max(sum(disb), loan.principal * fx_rates[0])

    rep_start = (
        loan.repayment_start_period - 1
        if loan.repayment_start_period is not None
        else n + loan.grace_periods
    )
    rep_start = max(0, rep_start)
    rep_end = min(total_periods, rep_start + loan.repayment_periods)

    annuity_payment: float | None = None
    cum_drawn = 0.0
    bal = 0.0

    for t in range(total_periods):
        opening[t] = bal
        d_t = disb[t]
        cum_drawn += d_t
        undrawn = max(0.0, total_committed - cum_drawn)

        # Interest on opening balance + half of current-period disbursement
        avg_bal = bal + 0.5 * d_t
        int_t = avg_bal * loan.interest_rate
        fee_t = d_t * loan.upfront_fee_rate + undrawn * loan.commitment_fee_rate

        rep_t = 0.0
        available_bal = bal + d_t
        if loan.repayment_type == "custom":
            rep_t = min(available_bal, loan.custom_repayments.get(t + 1, 0.0) * fx_rates[t])
        elif rep_start <= t < rep_end and available_bal > 1e-12:
            if loan.repayment_type == "equal_principal":
                rem_periods = max(1, rep_end - t)
                # Divide initial principal across scheduled repayment_periods, capped at balance
                scheduled = total_committed / loan.repayment_periods
                rep_t = available_bal if rem_periods == 1 else min(available_bal, scheduled)
            elif loan.repayment_type == "bullet":
                if t == rep_end - 1:
                    rep_t = available_bal
            elif loan.repayment_type == "annuity":
                if annuity_payment is None:
                    rem_n = max(1, loan.repayment_periods)
                    annuity_payment = pmt(loan.interest_rate, rem_n, available_bal)
                interest_at_start = available_bal * loan.interest_rate
                int_t = interest_at_start
                rep_t = min(available_bal, max(0.0, annuity_payment - int_t))

        bal = available_bal - rep_t
        interest[t] = int_t
        fees[t] = fee_t
        repay[t] = rep_t
        closing[t] = bal

        fin_total = int_t + fee_t
        if t < n and loan.idc_mode == "capitalize":
            cap_idc[t] = fin_total
        else:
            exp_cost[t] = fin_total

    return LoanSchedule(
        loan_id=loan.id,
        opening_balance=opening,
        disbursement=disb,
        principal_repayment=repay,
        interest=interest,
        fees=fees,
        closing_balance=closing,
        capitalized_idc=cap_idc,
        expensed_cost=exp_cost,
    )


def compute_debt_and_equity(
    project: Project,
    *,
    scenario: ScenarioConfig | None = None,
) -> DebtResult:
    """Compute all loan schedules, capitalized IDC + amortization, and equity inflows."""
    n = project.horizon.construction_periods
    m = project.horizon.production_periods
    total_periods = project.horizon.total_periods
    fx_mult = scenario.fx_multiplier if scenario is not None else 1.0

    equity_inflows = [
        project.financing.equity.contributions_by_period.get(t + 1, 0.0)
        for t in range(total_periods)
    ]
    initial_cash = project.financing.equity.initial_cash

    loan_schedules: dict[str, LoanSchedule] = {}
    total_disb = [0.0] * total_periods
    total_repay = [0.0] * total_periods
    total_int = [0.0] * total_periods
    total_fees = [0.0] * total_periods
    total_closing = [0.0] * total_periods
    total_cap_idc = [0.0] * total_periods
    total_exp_fin = [0.0] * total_periods

    for loan in project.financing.loans:
        fx_rates = resolve_fx_series(
            project.currency,
            loan.currency,
            total_periods,
            fx_multiplier=fx_mult,
        )
        sched = _resolve_single_loan(loan, project, fx_rates=fx_rates)
        loan_schedules[loan.id] = sched
        for t in range(total_periods):
            total_disb[t] += sched.disbursement[t]
            total_repay[t] += sched.principal_repayment[t]
            total_int[t] += sched.interest[t]
            total_fees[t] += sched.fees[t]
            total_closing[t] += sched.closing_balance[t]
            total_cap_idc[t] += sched.capitalized_idc[t]
            total_exp_fin[t] += sched.expensed_cost[t]

    total_debt_service = [
        total_repay[t] + total_int[t] + total_fees[t] for t in range(total_periods)
    ]

    # Capitalized IDC behaves as a pre-production fixed asset amortized SL over min(5, m) in P1..
    cum_cap_idc = [0.0] * total_periods
    running_idc = 0.0
    for t in range(total_periods):
        running_idc += total_cap_idc[t]
        cum_cap_idc[t] = running_idc

    idc_dep = [0.0] * total_periods
    cum_idc_dep = [0.0] * total_periods
    total_idc_base = sum(total_cap_idc[:n])
    if total_idc_base > 0.0 and m > 0:
        amort_life = min(5, m)
        annual_idc_dep = total_idc_base / amort_life
        for k in range(amort_life):
            idc_dep[n + k] = annual_idc_dep
    running_idc_dep = 0.0
    for t in range(total_periods):
        running_idc_dep += idc_dep[t]
        cum_idc_dep[t] = running_idc_dep

    return DebtResult(
        loan_schedules=loan_schedules,
        equity_inflows=equity_inflows,
        initial_cash=initial_cash,
        total_disbursement=total_disb,
        total_principal_repayment=total_repay,
        total_interest=total_int,
        total_fees=total_fees,
        total_debt_service=total_debt_service,
        total_closing_debt=total_closing,
        total_capitalized_idc=total_cap_idc,
        total_expensed_financial=total_exp_fin,
        idc_depreciation=idc_dep,
        cum_capitalized_idc=cum_cap_idc,
        cum_idc_depreciation=cum_idc_dep,
    )
