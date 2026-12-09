"""Tests for loan repayment modes, IDC capitalization/expensing, and overdraft solver."""

from __future__ import annotations

import pytest

from core.domain import (
    BilingualText,
    CapExItem,
    DirectDriver,
    EquityContribution,
    FinancingConfig,
    Horizon,
    LoanFacility,
    OpExItem,
    Project,
    RevenueItem,
)
from core.engine import run_financial_engine
from core.math import pmt


def test_loan_repayment_modes_and_idc() -> None:
    """Verify equal_principal, annuity, bullet, and custom loan repayments plus IDC capitalize."""
    project = Project(
        horizon=Horizon(construction_periods=1, production_periods=4),
        capex=[
            CapExItem(
                id="equip",
                label=BilingualText(en="Equip", fa="تجهیزات"),
                driver=DirectDriver(values={1: 1000.0}),
                useful_life=4,
            )
        ],
        revenues=[
            RevenueItem(
                id="rev",
                label=BilingualText(en="Sales", fa="فروش"),
                driver=DirectDriver(values={2: 600.0, 3: 600.0, 4: 600.0, 5: 600.0}),
            )
        ],
        financing=FinancingConfig(
            equity=EquityContribution(contributions_by_period={1: 400.0}),
            loans=[
                LoanFacility(
                    id="loan_eq",
                    label=BilingualText(en="Equal Principal", fa="اصل مساوی"),
                    principal=300.0,
                    disbursement_by_period={1: 300.0},
                    interest_rate=0.10,
                    grace_periods=0,
                    repayment_periods=3,
                    repayment_type="equal_principal",
                    idc_mode="capitalize",
                ),
                LoanFacility(
                    id="loan_ann",
                    label=BilingualText(en="Annuity", fa="اقساط مساوی"),
                    principal=200.0,
                    disbursement_by_period={1: 200.0},
                    interest_rate=0.10,
                    grace_periods=0,
                    repayment_periods=4,
                    repayment_type="annuity",
                    idc_mode="expense",
                ),
                LoanFacility(
                    id="loan_bullet",
                    label=BilingualText(en="Bullet", fa="بازپرداخت یکجا"),
                    principal=100.0,
                    disbursement_by_period={1: 100.0},
                    interest_rate=0.08,
                    grace_periods=1,
                    repayment_periods=2,
                    repayment_type="bullet",
                    idc_mode="expense",
                ),
                LoanFacility(
                    id="loan_custom",
                    label=BilingualText(en="Custom", fa="سفارشی"),
                    principal=100.0,
                    disbursement_by_period={1: 100.0},
                    interest_rate=0.05,
                    repayment_type="custom",
                    custom_repayments={2: 40.0, 3: 60.0},
                    idc_mode="expense",
                ),
            ],
        ),
    )

    res = run_financial_engine(project)
    assert res.balance_verified is True
    assert res.max_balance_variance < 1e-8

    # Closing debt at horizon end: all 4 loans are fully repaid by P4 (period index 4)
    closing_debt = next(
        r.values for r in res.schedules["financing"].rows if r.key == "closing_debt"
    )
    assert closing_debt[-1] == pytest.approx(0.0, abs=1e-8)

    # Check annuity PMT helper matches schedule math
    expected_ann = pmt(0.10, 4, 200.0)
    assert expected_ann == pytest.approx(200.0 * 0.1 * (1.1**4) / ((1.1**4) - 1.0))


def test_auto_overdraft_convergence_and_liquidity_deficit_warning() -> None:
    """Verify overdraft solver covers deficit with residual < 1e-6 and keeps BS balanced."""
    base_project = Project(
        horizon=Horizon(construction_periods=1, production_periods=3),
        capex=[
            CapExItem(
                id="plant",
                label=BilingualText(en="Plant", fa="کارخانه"),
                driver=DirectDriver(values={1: 500.0}),
                useful_life=3,
            )
        ],
        opex=[
            OpExItem(
                id="op",
                label=BilingualText(en="OpEx", fa="عملیاتی"),
                driver=DirectDriver(values={2: 200.0, 3: 50.0, 4: 50.0}),
            )
        ],
        revenues=[
            RevenueItem(
                id="rev",
                label=BilingualText(en="Rev", fa="فروش"),
                driver=DirectDriver(values={2: 50.0, 3: 400.0, 4: 400.0}),
            )
        ],
        financing=FinancingConfig(
            equity=EquityContribution(contributions_by_period={1: 500.0}),
            overdraft_interest_rate=0.12,
            minimum_cash_balance=20.0,
        ),
    )

    res = run_financial_engine(base_project)
    assert res.balance_verified is True
    assert res.max_balance_variance < 1e-8
    assert res.warnings == []

    od_bal = next(
        r.values for r in res.schedules["cash_flow_planning"].rows if r.key == "overdraft_balance"
    )
    end_cash = next(
        r.values for r in res.schedules["cash_flow_planning"].rows if r.key == "ending_cash"
    )
    # Period 1 (C1) has cash=0 < min_cash=20 -> OD=20; Period 2 (P1) has -150 deficit -> OD rises;
    # Period 3 & 4 recover surplus and pay off OD to 0.
    assert od_bal[0] > 0.0
    assert od_bal[1] > od_bal[0]
    assert od_bal[3] == pytest.approx(0.0, abs=1e-8)
    assert all(c >= 20.0 - 1e-8 for c in end_cash)

    # Cap overdraft below required amount and verify liquidity deficit warning + BS balances
    capped = base_project.model_copy(
        update={"financing": base_project.financing.model_copy(update={"overdraft_limit": 50.0})}
    )
    res_capped = run_financial_engine(capped)
    assert res_capped.balance_verified is True
    assert res_capped.max_balance_variance < 1e-8
    assert any("Liquidity deficit" in w for w in res_capped.warnings)
