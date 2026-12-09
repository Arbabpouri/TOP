"""Pure-Python financial solvers: NPV, IRR, MIRR, PMT, and Brent root-finding."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SolverResult:
    """Typed solver outcome (Rule 02: never return silent wrong numbers on non-convergence)."""

    value: float | None
    converged: bool
    iterations: int = 0
    message: str = ""


def npv(rate: float, cash_flows: Sequence[float], *, start_period: int = 0) -> float:
    """Compute Net Present Value `sum(cf / (1 + rate) ** (i + start_period))`."""
    if rate <= -1.0:
        raise ValueError(f"Discount rate must be > -1.0, got {rate}")
    total = 0.0
    factor = 1.0 + rate
    for idx, cf in enumerate(cash_flows):
        power = idx + start_period
        total += cf / (factor**power)
    return total


def pmt(rate: float, nper: int, pv: float) -> float:
    """Compute constant periodic annuity payment for present value `pv` over `nper` periods."""
    if nper < 1:
        raise ValueError(f"nper must be >= 1, got {nper}")
    if pv == 0.0:
        return 0.0
    if abs(rate) < 1e-12:
        return pv / nper
    growth = (1.0 + rate) ** nper
    return pv * (rate * growth) / (growth - 1.0)


def brentq(
    func: Callable[[float], float],
    a: float,
    b: float,
    *,
    xtol: float = 1e-10,
    rtol: float = 1e-10,
    maxiter: int = 100,
) -> SolverResult:
    """Find a root of `func` in `[a, b]` via Brent's method with bisection fallback."""
    if a >= b:
        return SolverResult(value=None, converged=False, message="Lower bound must be < upper")

    fa = func(a)
    if not math.isfinite(fa):
        return SolverResult(value=None, converged=False, message="f(a) is not finite")
    if abs(fa) <= xtol:
        return SolverResult(value=a, converged=True, iterations=0)

    fb = func(b)
    if not math.isfinite(fb):
        return SolverResult(value=None, converged=False, message="f(b) is not finite")
    if abs(fb) <= xtol:
        return SolverResult(value=b, converged=True, iterations=0)

    if fa * fb > 0.0:
        return SolverResult(
            value=None,
            converged=False,
            iterations=0,
            message="Root not bracketed (f(a) and f(b) have the same sign)",
        )

    c = a
    fc = fa
    d = b - a
    e = d

    for iteration in range(1, maxiter + 1):
        if (fb > 0.0 and fc > 0.0) or (fb < 0.0 and fc < 0.0):
            c = a
            fc = fa
            d = b - a
            e = d

        if abs(fc) < abs(fb):
            a, b, c = b, c, b
            fa, fb, fc = fb, fc, fb

        tol = 2.0 * 1e-15 * abs(b) + 0.5 * (xtol + rtol * abs(b))
        m = 0.5 * (c - b)

        if abs(m) <= tol or abs(fb) <= xtol:
            return SolverResult(value=b, converged=True, iterations=iteration)

        if abs(e) >= tol and abs(fa) > abs(fb):
            s = fb / fa
            if a == c:
                p = 2.0 * m * s
                q = 1.0 - s
            else:
                q = fa / fc
                r = fb / fc
                p = s * (2.0 * m * q * (q - r) - (b - a) * (r - 1.0))
                q = (q - 1.0) * (r - 1.0) * (s - 1.0)
            if p > 0.0:
                q = -q
            p = abs(p)
            min1 = 3.0 * m * q - abs(tol * q)
            min2 = abs(e * q)
            if 2.0 * p < (min1 if min1 < min2 else min2):
                e = d
                d = p / q
            else:
                d = m
                e = m
        else:
            d = m
            e = m

        a = b
        fa = fb
        b += d if abs(d) > tol else (tol if m > 0.0 else -tol)
        fb = func(b)
        if not math.isfinite(fb):
            # Bisection fallback if step landed outside finite domain
            b = 0.5 * (a + c)
            fb = func(b)
            if not math.isfinite(fb):
                return SolverResult(
                    value=None,
                    converged=False,
                    iterations=iteration,
                    message="Non-finite function value during search",
                )

    return SolverResult(
        value=None,
        converged=False,
        iterations=maxiter,
        message="Brent solver reached max iterations without convergence",
    )


def _dnpv(rate: float, cash_flows: Sequence[float]) -> float:
    factor = 1.0 + rate
    total = 0.0
    for idx, cf in enumerate(cash_flows):
        if idx > 0:
            total -= idx * cf / (factor ** (idx + 1))
    return total


def irr(
    cash_flows: Sequence[float],
    *,
    guess: float = 0.1,
    tol: float = 1e-9,
    maxiter: int = 100,
) -> SolverResult:
    """Compute Internal Rate of Return using bracketed Brent with Newton fallback."""
    if len(cash_flows) < 2:
        return SolverResult(
            value=None,
            converged=False,
            message="At least two cash flow periods are required for IRR",
        )

    has_pos = any(cf > 1e-12 for cf in cash_flows)
    has_neg = any(cf < -1e-12 for cf in cash_flows)
    if not (has_pos and has_neg):
        return SolverResult(
            value=None,
            converged=False,
            message="Cash flows do not change sign; IRR is undefined",
        )

    def f(r: float) -> float:
        return npv(r, cash_flows, start_period=0)

    # Scan candidate grid for a sign-change bracket near typical financial rates first.
    grid = [
        -0.95,
        -0.8,
        -0.6,
        -0.4,
        -0.2,
        -0.1,
        -0.05,
        0.0,
        0.05,
        0.1,
        0.15,
        0.2,
        0.3,
        0.5,
        0.8,
        1.2,
        2.0,
        5.0,
        10.0,
        25.0,
    ]
    prev_r = grid[0]
    prev_val = f(prev_r)
    for cur_r in grid[1:]:
        cur_val = f(cur_r)
        if abs(cur_val) <= tol:
            return SolverResult(value=cur_r, converged=True, iterations=1)
        if math.isfinite(prev_val) and math.isfinite(cur_val) and prev_val * cur_val < 0.0:
            res = brentq(f, prev_r, cur_r, xtol=tol, rtol=tol, maxiter=maxiter)
            if res.converged:
                return res
        prev_r, prev_val = cur_r, cur_val

    # Newton-Raphson fallback from `guess`
    r = guess
    for iteration in range(1, maxiter + 1):
        val = f(r)
        if abs(val) <= tol:
            return SolverResult(value=r, converged=True, iterations=iteration)
        deriv = _dnpv(r, cash_flows)
        if abs(deriv) < 1e-14:
            break
        next_r = r - val / deriv
        if next_r <= -0.9999 or not math.isfinite(next_r):
            break
        if abs(next_r - r) <= tol:
            return SolverResult(value=next_r, converged=True, iterations=iteration)
        r = next_r

    return SolverResult(
        value=None,
        converged=False,
        iterations=maxiter,
        message="Unable to bracket or converge on a real IRR",
    )


def mirr(
    cash_flows: Sequence[float],
    finance_rate: float,
    reinvest_rate: float,
) -> SolverResult:
    """Compute Modified Internal Rate of Return (UNIDO/Excel MIRR convention)."""
    n = len(cash_flows)
    if n < 2:
        return SolverResult(
            value=None,
            converged=False,
            message="At least two cash flow periods are required for MIRR",
        )
    if finance_rate <= -1.0 or reinvest_rate <= -1.0:
        return SolverResult(
            value=None,
            converged=False,
            message="Finance and reinvestment rates must be > -1.0",
        )

    pv_neg = 0.0
    fv_pos = 0.0
    last_idx = n - 1
    for idx, cf in enumerate(cash_flows):
        if cf < 0.0:
            pv_neg += -cf / ((1.0 + finance_rate) ** idx)
        elif cf > 0.0:
            fv_pos += cf * ((1.0 + reinvest_rate) ** (last_idx - idx))

    if pv_neg <= 1e-12 or fv_pos <= 1e-12:
        return SolverResult(
            value=None,
            converged=False,
            message="MIRR requires both positive inflows and negative outflows",
        )

    value = (fv_pos / pv_neg) ** (1.0 / last_idx) - 1.0
    return SolverResult(value=value, converged=True, iterations=1)
