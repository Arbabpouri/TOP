"""Scenario overrides and sensitivity analysis definitions."""

from __future__ import annotations

from pydantic import Field

from core.domain.common import BilingualText, DomainModel


class ScenarioConfig(DomainModel):
    """Named scenario applying global multipliers or per-node overrides."""

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    name: BilingualText
    price_multiplier: float = Field(default=1.0, gt=0.0)
    volume_multiplier: float = Field(default=1.0, gt=0.0)
    capex_multiplier: float = Field(default=1.0, gt=0.0)
    opex_multiplier: float = Field(default=1.0, gt=0.0)
    fx_multiplier: float = Field(default=1.0, gt=0.0)
    discount_rate_delta: float = Field(default=0.0, ge=-0.5, le=1.0)
    node_multipliers: dict[str, float] = Field(default_factory=dict)
