"""KPI ribbon component and pure KPI formatting/view-model helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import flet as ft

from core.domain import (
    AnalysisBasis,
    CalculationResults,
    Project,
    SolverOutcome,
    UnitScale,
)
from i18n.manager import I18nManager, format_number, to_persian_digits
from ui.state.app_state import AppState

CardTone = Literal["neutral", "positive", "negative", "warning"]

_SCALE_DIVISORS: dict[UnitScale, float] = {
    "ones": 1.0,
    "thousands": 1_000.0,
    "millions": 1_000_000.0,
    "billions": 1_000_000_000.0,
}


@dataclass(frozen=True, slots=True)
class KPICardSpec:
    """View-model payload for a single card in the KPI ribbon."""

    key: str
    label: str
    value: str
    subtitle: str = ""
    tone: CardTone = "neutral"


def scale_divisor(unit_scale: UnitScale) -> float:
    """Return numeric divisor matching `Project.unit_scale`."""
    return _SCALE_DIVISORS[unit_scale]


def format_scaled_money(
    value: float,
    *,
    unit_scale: UnitScale,
    currency: str,
    persian_digits: bool,
    decimals: int | None = None,
) -> str:
    """Format a monetary KPI scaled by `unit_scale` with currency suffix."""
    scaled = value / scale_divisor(unit_scale)
    dec = (0 if unit_scale == "ones" else 2) if decimals is None else decimals
    num_str = format_number(
        scaled,
        decimals=dec,
        persian_digits=persian_digits,
        accounting_negative=True,
    )
    return f"{num_str} {currency}".strip()


def _sign_tone(value: float) -> CardTone:
    if value > 0:
        return "positive"
    if value < 0:
        return "negative"
    return "neutral"


def format_percent_outcome(
    outcome: SolverOutcome | None,
    *,
    persian_digits: bool,
    na_label: str,
    not_converged_label: str,
) -> tuple[str, CardTone]:
    """Format an IRR/EIRR `SolverOutcome` as percentage and semantic tone."""
    if outcome is None or not outcome.converged or outcome.value is None:
        return (not_converged_label if outcome and not outcome.converged else na_label, "warning")
    pct_str = format_number(
        outcome.value * 100.0,
        decimals=2,
        persian_digits=persian_digits,
        accounting_negative=False,
    )
    return (f"{pct_str}%", _sign_tone(outcome.value))


def format_years(
    periods: float | None,
    *,
    i18n: I18nManager,
    persian_digits: bool,
) -> str:
    """Format a payback duration in years."""
    if periods is None:
        return i18n.t("kpi.na")
    num_str = format_number(
        periods,
        decimals=1,
        persian_digits=persian_digits,
        accounting_negative=False,
    )
    return i18n.t("kpi.years_unit", val=num_str)


def format_ratio_x(
    value: float | None,
    *,
    persian_digits: bool,
    na_label: str,
) -> str:
    """Format a coverage ratio such as DSCR (`1.85x`)."""
    if value is None:
        return na_label
    num_str = format_number(
        value,
        decimals=2,
        persian_digits=persian_digits,
        accounting_negative=False,
    )
    return f"{num_str}x"


def build_kpi_card_specs(
    results: CalculationResults,
    *,
    project: Project,
    basis: AnalysisBasis,
    i18n: I18nManager,
    persian_digits: bool,
) -> list[KPICardSpec]:
    """Build all KPI ribbon cards from `CalculationResults`."""
    t = i18n.t
    kpis = results.kpis
    ccy = project.currency.reference_currency
    unit_scale = project.unit_scale
    scale_lbl = t(f"scale.{unit_scale}")

    if basis == "economic":
        primary_npv = kpis.economic_npv if kpis.economic_npv is not None else 0.0
        primary_npv_label = t("kpi.enpv")
        primary_rate_str = format_number(
            project.discounting.economic_discount_rate * 100.0,
            decimals=1,
            persian_digits=persian_digits,
        )
        primary_irr_label = t("kpi.eirr")
        primary_irr_val, primary_irr_tone = format_percent_outcome(
            kpis.economic_irr,
            persian_digits=persian_digits,
            na_label=t("kpi.na"),
            not_converged_label=t("kpi.not_converged"),
        )
        secondary_label = t("kpi.npv")
        secondary_val = format_scaled_money(
            kpis.npv_total_investment,
            unit_scale=unit_scale,
            currency=ccy,
            persian_digits=persian_digits,
        )
        fin_irr_val, _ = format_percent_outcome(
            kpis.irr_total_investment,
            persian_digits=persian_digits,
            na_label=t("kpi.na"),
            not_converged_label=t("kpi.not_converged"),
        )
        secondary_sub = f"{t('kpi.irr')}: {fin_irr_val}"
        secondary_tone = _sign_tone(kpis.npv_total_investment)
    else:
        primary_npv = kpis.npv_total_investment
        primary_npv_label = t("kpi.npv")
        primary_rate_str = format_number(
            project.discounting.discount_rate_total_inv * 100.0,
            decimals=1,
            persian_digits=persian_digits,
        )
        primary_irr_label = t("kpi.irr")
        primary_irr_val, primary_irr_tone = format_percent_outcome(
            kpis.irr_total_investment,
            persian_digits=persian_digits,
            na_label=t("kpi.na"),
            not_converged_label=t("kpi.not_converged"),
        )
        eq_irr_str, eq_irr_tone = format_percent_outcome(
            kpis.irr_equity,
            persian_digits=persian_digits,
            na_label=t("kpi.na"),
            not_converged_label=t("kpi.not_converged"),
        )
        eq_npv_str = format_scaled_money(
            kpis.npv_equity,
            unit_scale=unit_scale,
            currency=ccy,
            persian_digits=persian_digits,
        )
        secondary_label = t("kpi.equity_irr")
        secondary_val = eq_irr_str
        secondary_sub = t("kpi.equity_npv_sub", val=eq_npv_str)
        secondary_tone = eq_irr_tone

    npv_tone = _sign_tone(primary_npv)
    npv_text = format_scaled_money(
        primary_npv,
        unit_scale=unit_scale,
        currency=ccy,
        persian_digits=persian_digits,
    )

    dyn_payback = format_years(
        kpis.dynamic_payback_periods, i18n=i18n, persian_digits=persian_digits
    )
    stat_payback = format_years(
        kpis.static_payback_periods, i18n=i18n, persian_digits=persian_digits
    )

    if kpis.break_even_utilization_avg is not None:
        bep_num = format_number(
            kpis.break_even_utilization_avg * 100.0,
            decimals=1,
            persian_digits=persian_digits,
        )
        bep_text = f"{bep_num}%"
        bep_tone: CardTone = (
            "positive"
            if kpis.break_even_utilization_avg <= 0.75
            else ("warning" if kpis.break_even_utilization_avg <= 1.0 else "negative")
        )
    else:
        bep_text = t("kpi.na")
        bep_tone = "neutral"

    dscr_val = format_ratio_x(kpis.min_dscr, persian_digits=persian_digits, na_label=t("kpi.na"))
    avg_dscr_str = format_ratio_x(
        kpis.avg_dscr, persian_digits=persian_digits, na_label=t("kpi.na")
    )
    dscr_tone: CardTone = "neutral"
    if kpis.min_dscr is not None:
        if kpis.min_dscr >= 1.3:
            dscr_tone = "positive"
        elif kpis.min_dscr >= 1.0:
            dscr_tone = "warning"
        else:
            dscr_tone = "negative"

    var_str = f"{results.max_balance_variance:.2e}"
    if persian_digits:
        var_str = to_persian_digits(var_str)

    return [
        KPICardSpec(
            key="npv",
            label=f"{primary_npv_label} ({scale_lbl})",
            value=npv_text,
            subtitle=t("kpi.rate_sub", rate=f"{primary_rate_str}%"),
            tone=npv_tone,
        ),
        KPICardSpec(
            key="irr",
            label=primary_irr_label,
            value=primary_irr_val,
            subtitle=t("kpi.rate_sub", rate=f"{primary_rate_str}%"),
            tone=primary_irr_tone,
        ),
        KPICardSpec(
            key="equity_or_alt",
            label=secondary_label,
            value=secondary_val,
            subtitle=secondary_sub,
            tone=secondary_tone,
        ),
        KPICardSpec(
            key="payback",
            label=t("kpi.payback"),
            value=dyn_payback,
            subtitle=t("kpi.static_payback_sub", val=stat_payback),
            tone="neutral",
        ),
        KPICardSpec(
            key="bep",
            label=t("kpi.bep"),
            value=bep_text,
            subtitle=t("kpi.bep_sub"),
            tone=bep_tone,
        ),
        KPICardSpec(
            key="dscr",
            label=t("kpi.dscr"),
            value=dscr_val,
            subtitle=t("kpi.dscr_avg_sub", val=avg_dscr_str),
            tone=dscr_tone,
        ),
        KPICardSpec(
            key="balance",
            label=t("kpi.balance"),
            value=t("kpi.balance_ok" if results.balance_verified else "kpi.balance_fail"),
            subtitle=t("kpi.balance_var_sub", var=var_str),
            tone="positive" if results.balance_verified else "negative",
        ),
    ]


class KPIRibbon:
    """Responsive KPI summary ribbon displayed at the top of `ResultsView`."""

    def __init__(self, state: AppState) -> None:
        self._state = state
        self._row = ft.ResponsiveRow(spacing=10, run_spacing=10)
        self.control = ft.Container(content=self._row)
        self.update_state()

    def update_state(self) -> None:
        """Rebuild KPI cards for the latest cached `CalculationResults`."""
        res = self._state.calc_results
        if res is None:
            self.control.visible = False
            self._row.controls = []
            return

        self.control.visible = True
        tokens = self._state.tokens
        specs = build_kpi_card_specs(
            res,
            project=self._state.project,
            basis=self._state.results_analysis_basis,
            i18n=self._state.i18n,
            persian_digits=self._state.persian_digits,
        )

        cards: list[ft.Control] = []
        for spec in specs:
            if spec.tone == "positive":
                val_color = tokens.brand_emerald
                accent_bar = (
                    tokens.brand_gold if spec.key in ("npv", "balance") else tokens.brand_emerald
                )
            elif spec.tone == "negative":
                val_color = tokens.negative
                accent_bar = tokens.negative
            elif spec.tone == "warning":
                val_color = tokens.brand_gold_text
                accent_bar = tokens.brand_gold
            else:
                val_color = tokens.primary
                accent_bar = tokens.brand_gold

            is_hero = spec.key in ("npv", "balance") and spec.tone == "positive"
            cards.append(
                ft.Container(
                    col={"xs": 12, "sm": 6, "md": 4, "lg": 3},
                    padding=ft.Padding.symmetric(horizontal=14, vertical=12),
                    border_radius=8,
                    bgcolor=tokens.brand_gold_soft if is_hero else tokens.surface,
                    border=ft.Border(
                        top=ft.BorderSide(3.5 if is_hero else 3, accent_bar),
                        left=ft.BorderSide(
                            1,
                            tokens.brand_gold if is_hero else tokens.grid_border,
                        ),
                        right=ft.BorderSide(
                            1,
                            tokens.brand_gold if is_hero else tokens.grid_border,
                        ),
                        bottom=ft.BorderSide(
                            1,
                            tokens.brand_gold if is_hero else tokens.grid_border,
                        ),
                    ),
                    content=ft.Column(
                        spacing=4,
                        controls=[
                            ft.Text(
                                spec.label,
                                size=11,
                                weight=ft.FontWeight.W_500,
                                color=tokens.text_secondary,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(
                                spec.value,
                                size=18,
                                weight=ft.FontWeight.BOLD,
                                color=val_color,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(
                                spec.subtitle,
                                size=10.5,
                                color=tokens.text_secondary,
                                visible=bool(spec.subtitle),
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                        ],
                    ),
                )
            )
        self._row.controls = cards
