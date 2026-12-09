"""Calculation result structures (11 UNIDO schedules, KPIs, and solver diagnostics)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.domain.common import BilingualText, DomainModel
from core.domain.currency import PriceBasis

AnalysisBasis = Literal["financial", "economic"]


class ScheduleRow(DomainModel):
    """Single row in a UNIDO financial or economic schedule table."""

    key: str = Field(..., min_length=1)
    label: BilingualText
    values: list[float] = Field(default_factory=list)
    total: float | None = None
    is_total: bool = False
    is_section_header: bool = False
    indent_level: int = Field(default=0, ge=0, le=4)


class ScheduleTable(DomainModel):
    """Structured schedule table with column headers and rows."""

    id: str = Field(..., min_length=1)
    title: BilingualText
    period_headers: list[str] = Field(default_factory=list)
    rows: list[ScheduleRow] = Field(default_factory=list)
    currency: str = "USD"


class SolverOutcome(DomainModel):
    """Typed solver status for IRR / MIRR / switching values (Rule 02)."""

    value: float | None = None
    converged: bool = True
    message: str = ""


class KPIBundle(DomainModel):
    """Core UNIDO financial & economic key performance indicators."""

    npv_total_investment: float = 0.0
    irr_total_investment: SolverOutcome = Field(default_factory=SolverOutcome)
    mirr_total_investment: SolverOutcome = Field(default_factory=SolverOutcome)
    npvr: float | None = None
    bcr: float | None = None
    static_payback_periods: float | None = None
    dynamic_payback_periods: float | None = None
    npv_equity: float = 0.0
    irr_equity: SolverOutcome = Field(default_factory=SolverOutcome)
    break_even_utilization_avg: float | None = None
    min_dscr: float | None = None
    avg_dscr: float | None = None
    economic_npv: float | None = None
    economic_irr: SolverOutcome | None = None


class CalculationResults(DomainModel):
    """Complete output package emitted by the UNIDO financial engine."""

    project_id: str
    price_basis: PriceBasis = "constant"
    basis: AnalysisBasis = "financial"
    period_labels: list[str] = Field(default_factory=list)
    schedules: dict[str, ScheduleTable] = Field(default_factory=dict)
    kpis: KPIBundle = Field(default_factory=KPIBundle)
    warnings: list[str] = Field(default_factory=list)
    balance_verified: bool = True
    max_balance_variance: float = 0.0
