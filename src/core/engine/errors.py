"""Typed errors for the UNIDO financial calculation engine."""

from __future__ import annotations


class EngineError(Exception):
    """Base error raised by financial engine stages."""


class AccountingImbalanceError(EngineError):
    """Raised when Balance Sheet identity `|Assets - (Liabilities + Equity)| >= tol` fails."""

    def __init__(self, period: int, variance: float) -> None:
        self.period = period
        self.variance = variance
        super().__init__(
            f"Balance sheet out of balance in period {period}: variance={variance:.6g}"
        )


class CircularReferenceError(EngineError):
    """Raised when percentage-linked drivers form a dependency cycle."""

    def __init__(self, cycle: list[str]) -> None:
        self.cycle = cycle
        super().__init__(f"Circular driver reference detected: {' -> '.join(cycle)}")
