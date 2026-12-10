"""Tests for UNIDO MDC working capital calculations and edge cases."""

from __future__ import annotations

import pytest

from core.domain import (
    BilingualText,
    DirectDriver,
    Horizon,
    OpExItem,
    Project,
    RevenueItem,
    WorkingCapitalConfig,
    WorkingCapitalItem,
)
from core.engine import (
    compute_operations,
    compute_working_capital,
    resolve_all_drivers,
)


def test_working_capital_mdc_and_terminal_recovery() -> None:
    """Hand-verified MDC working capital:
    1C + 2P; Raw Materials = 360/yr (MDC=60 -> CoT=6 -> Inv=60);
    Sales = 720/yr (MDC=30 -> CoT=12 -> AR=60);
    Payables on raw materials (MDC=45 -> CoT=8 -> AP=45).
    NWC = 60 + 60 - 45 = 75 in P1 and P2.
    Delta NWC = [0, +75, 0], terminal recovery = 75.
    """
    project = Project(
        horizon=Horizon(construction_periods=1, production_periods=2),
        revenues=[
            RevenueItem(
                id="rev",
                label=BilingualText(en="Sales", fa="فروش"),
                driver=DirectDriver(values={2: 720.0, 3: 720.0}),
            )
        ],
        opex=[
            OpExItem(
                id="mat",
                label=BilingualText(en="Materials", fa="مواد"),
                category="raw_materials",
                driver=DirectDriver(values={2: 360.0, 3: 360.0}),
            )
        ],
        working_capital=WorkingCapitalConfig(
            recover_at_horizon_end=True,
            items=[
                WorkingCapitalItem(
                    id="inv",
                    label=BilingualText(en="Inventory", fa="موجودی"),
                    side="asset",
                    mdc=60.0,
                    base_flow="raw_materials",
                ),
                WorkingCapitalItem(
                    id="ar",
                    label=BilingualText(en="Receivables", fa="دریافتنی"),
                    side="asset",
                    mdc=30.0,
                    base_flow="sales_revenue",
                ),
                WorkingCapitalItem(
                    id="ap",
                    label=BilingualText(en="Payables", fa="پرداختنی"),
                    side="liability",
                    mdc=45.0,
                    base_flow="raw_materials",
                ),
                WorkingCapitalItem(
                    id="zero_mdc",
                    label=BilingualText(en="Zero MDC", fa="صفر"),
                    side="asset",
                    mdc=0.0,
                    base_flow="sales_revenue",
                ),
            ],
        ),
    )

    resolved = resolve_all_drivers(project)
    ops = compute_operations(project, resolved)
    wc = compute_working_capital(project, ops, [0.0, 0.0, 0.0])

    assert wc.balances_by_item["zero_mdc"] == [0.0, 0.0, 0.0]
    assert wc.current_assets == pytest.approx([0.0, 120.0, 120.0])
    assert wc.current_liabilities == pytest.approx([0.0, 45.0, 45.0])
    assert wc.net_working_capital == pytest.approx([0.0, 75.0, 75.0])
    assert wc.delta_nwc == pytest.approx([0.0, 75.0, 0.0])
    assert wc.terminal_recovery == pytest.approx(75.0)
