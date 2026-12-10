"""Production and sales revenue item model."""

from __future__ import annotations

from pydantic import Field

from core.domain.common import BilingualText, DomainModel
from core.domain.drivers import DirectDriver, DriverSpec


class RevenueItem(DomainModel):
    """Revenue stream item supporting capacity-utilization scaling and shadow pricing."""

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    label: BilingualText
    currency: str = Field(default="USD", min_length=3, max_length=6)
    enabled: bool = True
    driver: DriverSpec = Field(default_factory=DirectDriver)
    capacity_linked: bool = True
    shadow_factor: float = Field(default=1.0, gt=0.0)
