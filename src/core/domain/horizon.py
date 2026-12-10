"""Project planning horizon model (construction + production phases)."""

from __future__ import annotations

from pydantic import Field, model_validator

from core.domain.common import CalendarMode, DomainModel


class Horizon(DomainModel):
    """Planning horizon split into construction (`C1..Cn`) and production (`P1..Pm`)."""

    construction_periods: int = Field(default=1, ge=1, le=10)
    production_periods: int = Field(default=10, ge=1, le=40)
    start_year: int = Field(default=2026, ge=1900, le=2200)
    calendar: CalendarMode = "gregorian"
    capacity_utilization: list[float] = Field(default_factory=list)

    @property
    def total_periods(self) -> int:
        """Total periods `n + m`."""
        return self.construction_periods + self.production_periods

    @model_validator(mode="after")
    def _validate_utilization(self) -> Horizon:
        if not self.capacity_utilization:
            self.capacity_utilization = [1.0] * self.production_periods
        if len(self.capacity_utilization) != self.production_periods:
            raise ValueError(
                "capacity_utilization length must match production_periods "
                f"({self.production_periods}), got {len(self.capacity_utilization)}"
            )
        for idx, util in enumerate(self.capacity_utilization, start=1):
            if not 0.0 <= util <= 1.0:
                raise ValueError(
                    f"Capacity utilization in P{idx} must be in [0.0, 1.0], got {util}"
                )
        return self

    def period_code(self, period: int) -> str:
        """Return UNIDO period code (`C1..Cn` or `P1..Pm`) for 1-based `period`."""
        if not 1 <= period <= self.total_periods:
            raise ValueError(f"Period {period} outside 1..{self.total_periods}")
        if period <= self.construction_periods:
            return f"C{period}"
        return f"P{period - self.construction_periods}"
