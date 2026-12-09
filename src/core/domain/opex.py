"""Operating expenditure (OpEx) item with fixed/variable cost split."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.domain.common import BilingualText, DomainModel
from core.domain.drivers import DirectDriver, DriverSpec

OpExCategory = Literal[
    "raw_materials",
    "utilities",
    "labor",
    "maintenance",
    "overhead",
    "marketing",
    "other",
]


class OpExItem(DomainModel):
    """Operating cost line item with capacity-utilization variable share `v in [0, 1]`."""

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    label: BilingualText
    category: OpExCategory = "raw_materials"
    currency: str = Field(default="USD", min_length=3, max_length=6)
    enabled: bool = True
    driver: DriverSpec = Field(default_factory=DirectDriver)
    variable_share: float = Field(default=1.0, ge=0.0, le=1.0)
    shadow_factor: float = Field(default=1.0, gt=0.0)
