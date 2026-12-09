"""Shared value objects and enumerations for TOP domain models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ProjectMode = Literal["new", "expansion"]
CalendarMode = Literal["gregorian", "jalali"]
UnitScale = Literal["ones", "thousands", "millions", "billions"]


class DomainModel(BaseModel):
    """Base Pydantic model configured for strict domain validation."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
    )


class BilingualText(DomainModel):
    """Bilingual EN/FA display string pair."""

    en: str = Field(..., min_length=1)
    fa: str = Field(..., min_length=1)

    def get(self, lang: str = "en") -> str:
        """Return localized text for `lang`, defaulting to English."""
        return self.fa if lang == "fa" else self.en


def validate_period_map(
    values: dict[int, float], *, allow_negative: bool = False
) -> dict[int, float]:
    """Validate period-indexed value dictionaries (`period >= 1`)."""
    for period, amount in values.items():
        if period < 1:
            raise ValueError(f"Period index must be >= 1, got {period}")
        if not allow_negative and amount < 0:
            raise ValueError(f"Period {period} amount must be >= 0, got {amount}")
    return values


class PeriodSeries(DomainModel):
    """Sparse mapping from 1-based period index (`1..n+m`) to numeric value."""

    values: dict[int, float] = Field(default_factory=dict)

    @field_validator("values")
    @classmethod
    def _check_periods(cls, value: dict[int, float]) -> dict[int, float]:
        return validate_period_map(value, allow_negative=True)
