"""Corporate taxation (holidays, loss carry-forward, brackets, credits), reserves & dividends."""

from __future__ import annotations

from dataclasses import dataclass

from core.domain import TaxBracket, TaxConfig


@dataclass(frozen=True, slots=True)
class TaxState:
    """Immutable carry-over state across periods for losses, tax credits, and equity."""

    loss_buckets: tuple[tuple[int, float], ...] = ()  # (expiry_period_idx, amount)
    unused_credit: float = 0.0
    paid_in_capital: float = 0.0
    legal_reserve: float = 0.0
    retained_earnings: float = 0.0


@dataclass(frozen=True, slots=True)
class PeriodTaxOutcome:
    """Tax, reserve, and dividend results for a single period."""

    ebt: float
    loss_utilized: float
    taxable_income: float
    gross_tax: float
    tax_credit_used: float
    corporate_tax: float
    net_income: float
    legal_reserve_add: float
    dividends: float
    retained_earnings_end: float


def _compute_bracket_tax(taxable_income: float, brackets: list[TaxBracket]) -> float:
    tax = 0.0
    prev_upper = 0.0
    remaining = taxable_income
    for bracket in brackets:
        if remaining <= 0.0:
            break
        if bracket.upper_bound is None:
            tax += remaining * bracket.rate
            remaining = 0.0
        else:
            band = bracket.upper_bound - prev_upper
            taxable_in_band = min(remaining, band)
            tax += taxable_in_band * bracket.rate
            remaining -= taxable_in_band
            prev_upper = bracket.upper_bound
    return tax


def evaluate_tax_period(
    state: TaxState,
    *,
    ebt: float,
    capex_t: float,
    equity_inflow_t: float,
    period_idx: int,
    n_construction: int,
    tax_cfg: TaxConfig,
) -> tuple[TaxState, PeriodTaxOutcome]:
    """Pure per-period tax, legal reserve, and dividend evaluation (Rule 02)."""
    paid_in = state.paid_in_capital + equity_inflow_t
    credit_pool = state.unused_credit + max(0.0, capex_t) * tax_cfg.investment_tax_credit_rate

    # Drop expired loss carry-forward buckets
    active_losses = [
        (exp_idx, amt)
        for exp_idx, amt in state.loss_buckets
        if exp_idx >= period_idx and amt > 1e-12
    ]

    in_production = period_idx >= n_construction
    in_holiday = in_production and ((period_idx - n_construction) < tax_cfg.tax_holiday_periods)

    loss_utilized = 0.0
    taxable_income = 0.0
    gross_tax = 0.0
    credit_used = 0.0
    corporate_tax = 0.0

    if ebt < 0.0:
        if tax_cfg.loss_carry_forward_periods > 0:
            expiry = period_idx + tax_cfg.loss_carry_forward_periods
            active_losses.append((expiry, -ebt))
    elif ebt > 0.0:
        rem = ebt
        updated_losses: list[tuple[int, float]] = []
        for exp_idx, amt in active_losses:
            if rem > 0.0:
                used = min(rem, amt)
                rem -= used
                loss_utilized += used
                leftover = amt - used
                if leftover > 1e-12:
                    updated_losses.append((exp_idx, leftover))
            else:
                updated_losses.append((exp_idx, amt))
        active_losses = updated_losses
        taxable_income = rem

        if not in_holiday and taxable_income > 0.0:
            gross_tax = (
                _compute_bracket_tax(taxable_income, tax_cfg.brackets)
                if tax_cfg.brackets
                else taxable_income * tax_cfg.corporate_tax_rate
            )
            credit_used = min(gross_tax, credit_pool)
            credit_pool -= credit_used
            corporate_tax = gross_tax - credit_used

    net_income = ebt - corporate_tax

    legal_reserve_add = 0.0
    if net_income > 0.0 and tax_cfg.legal_reserve_rate > 0.0:
        cap_target = paid_in * tax_cfg.legal_reserve_cap_ratio
        room = max(0.0, cap_target - state.legal_reserve)
        legal_reserve_add = min(net_income * tax_cfg.legal_reserve_rate, room)

    new_legal_reserve = state.legal_reserve + legal_reserve_add

    dividends = 0.0
    available_after_reserve = state.retained_earnings + net_income - legal_reserve_add
    if net_income > 0.0 and available_after_reserve > 0.0 and tax_cfg.dividend_payout_ratio > 0.0:
        distributable = max(0.0, net_income - legal_reserve_add)
        dividends = min(available_after_reserve, distributable * tax_cfg.dividend_payout_ratio)

    retained_end = state.retained_earnings + net_income - legal_reserve_add - dividends

    next_state = TaxState(
        loss_buckets=tuple(active_losses),
        unused_credit=credit_pool,
        paid_in_capital=paid_in,
        legal_reserve=new_legal_reserve,
        retained_earnings=retained_end,
    )
    outcome = PeriodTaxOutcome(
        ebt=ebt,
        loss_utilized=loss_utilized,
        taxable_income=taxable_income,
        gross_tax=gross_tax,
        tax_credit_used=credit_used,
        corporate_tax=corporate_tax,
        net_income=net_income,
        legal_reserve_add=legal_reserve_add,
        dividends=dividends,
        retained_earnings_end=retained_end,
    )
    return next_state, outcome


def compute_unlevered_tax_schedule(
    *,
    ebit: list[float],
    total_capex: list[float],
    n_construction: int,
    tax_cfg: TaxConfig,
) -> list[float]:
    """Compute unlevered corporate tax schedule for Total Investment DCF (Schedule 8)."""
    state = TaxState()
    taxes: list[float] = []
    for t, ebit_t in enumerate(ebit):
        state, out = evaluate_tax_period(
            state,
            ebt=ebit_t,
            capex_t=total_capex[t],
            equity_inflow_t=0.0,
            period_idx=t,
            n_construction=n_construction,
            tax_cfg=tax_cfg,
        )
        taxes.append(out.corporate_tax)
    return taxes
