"""Hand-verified unit and edge-case tests for pure-Python math solvers."""

from __future__ import annotations

import math

import pytest

from core.math import brentq, irr, mirr, npv, pmt


def test_npv_hand_verified() -> None:
    """NPV(-1000, 400, 400, 400) at 10% = -1000 + 400/1.1 + 400/1.21 + 400/1.331 = -5.2592036."""
    cfs = [-1000.0, 400.0, 400.0, 400.0]
    expected = -1000.0 + 400.0 / 1.1 + 400.0 / (1.1**2) + 400.0 / (1.1**3)
    assert npv(0.10, cfs) == pytest.approx(expected, rel=1e-12)
    assert npv(0.10, cfs, start_period=1) == pytest.approx(expected / 1.1, rel=1e-12)

    with pytest.raises(ValueError):
        npv(-1.0, cfs)


def test_pmt_hand_verified() -> None:
    """PMT(10%, 5, 1000) = 1000 * 0.1 * 1.1^5 / (1.1^5 - 1) = 263.79748079."""
    expected = 1000.0 * 0.1 * (1.1**5) / ((1.1**5) - 1.0)
    assert pmt(0.10, 5, 1000.0) == pytest.approx(expected, rel=1e-10)
    assert pmt(0.0, 4, 1000.0) == pytest.approx(250.0, rel=1e-12)
    assert pmt(0.08, 5, 0.0) == 0.0

    with pytest.raises(ValueError):
        pmt(0.1, 0, 1000.0)


def test_brentq_root_finding_and_edge_cases() -> None:
    """Solve x^2 - 2 = 0 on [1, 2] -> sqrt(2)."""
    res = brentq(lambda x: x * x - 2.0, 1.0, 2.0)
    assert res.converged is True
    assert res.value == pytest.approx(math.sqrt(2.0), abs=1e-9)

    unbracketed = brentq(lambda x: x * x + 1.0, -2.0, 2.0)
    assert unbracketed.converged is False
    assert unbracketed.value is None

    bad_bounds = brentq(lambda x: x, 2.0, 1.0)
    assert bad_bounds.converged is False


def test_irr_hand_verified_and_no_solution() -> None:
    """IRR(-1000, 600, 600): -1000 + 600/(1+r) + 600/(1+r)^2 = 0."""
    cfs = [-1000.0, 600.0, 600.0]
    expected = (600.0 + math.sqrt(600.0**2 + 4.0 * 1000.0 * 600.0)) / 2000.0 - 1.0
    res = irr(cfs)
    assert res.converged is True
    assert res.value == pytest.approx(expected, abs=1e-8)

    # All-negative and all-positive streams have no real IRR
    no_pos = irr([-100.0, -50.0, -20.0])
    assert no_pos.converged is False
    assert no_pos.value is None

    no_neg = irr([100.0, 200.0])
    assert no_neg.converged is False
    assert no_neg.value is None

    too_short = irr([-100.0])
    assert too_short.converged is False


def test_mirr_hand_verified() -> None:
    """MIRR(-1000, 500, 800) with finance=10%, reinvest=12% -> sqrt(1.36) - 1."""
    cfs = [-1000.0, 500.0, 800.0]
    expected = math.sqrt((500.0 * 1.12 + 800.0) / 1000.0) - 1.0
    res = mirr(cfs, finance_rate=0.10, reinvest_rate=0.12)
    assert res.converged is True
    assert res.value == pytest.approx(expected, rel=1e-10)

    bad = mirr([100.0, 200.0], 0.1, 0.1)
    assert bad.converged is False
    assert mirr([100.0], 0.1, 0.1).converged is False
    assert mirr([-100.0, 200.0], -1.0, 0.1).converged is False

    # Boundary roots in brentq
    at_a = brentq(lambda x: x - 1.0, 1.0, 2.0)
    assert at_a.converged and at_a.value == pytest.approx(1.0)
    at_b = brentq(lambda x: x - 2.0, 1.0, 2.0)
    assert at_b.converged and at_b.value == pytest.approx(2.0)
    non_finite = brentq(lambda x: math.nan if x < 0.5 else x, 0.0, 1.0)
    assert not non_finite.converged
    # Very high IRR (> 2500%) exercising Newton fallback
    high_irr = irr([-1.0, 30.0])
    assert high_irr.converged and high_irr.value == pytest.approx(29.0, rel=1e-6)
