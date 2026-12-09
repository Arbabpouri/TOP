"""Pure-Python numerical and financial math solvers (Pyodide-safe, no SciPy/NumPy)."""

from core.math.solvers import SolverResult, brentq, irr, mirr, npv, pmt

__all__ = ["SolverResult", "brentq", "irr", "mirr", "npv", "pmt"]
