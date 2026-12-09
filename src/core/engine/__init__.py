"""Pure-Python UNIDO COMFAR III financial and economic engine."""

from core.engine.dcf import DCFResult, compute_dcf_and_kpis, compute_payback_periods
from core.engine.debt import DebtResult, LoanSchedule, compute_debt_and_equity
from core.engine.depreciation import DepreciationResult, compute_depreciation_and_capex
from core.engine.drivers import ResolvedDrivers, resolve_all_drivers
from core.engine.economic import EconomicResult, compute_economic_analysis
from core.engine.errors import AccountingImbalanceError, CircularReferenceError, EngineError
from core.engine.escalation import compute_escalation_factors, resolve_fx_series
from core.engine.operations import OperationsResult, compute_operations
from core.engine.overdraft import CashPlanningResult, solve_cash_and_overdraft
from core.engine.pipeline import (
    IncrementalResults,
    build_period_labels,
    run_financial_engine,
    run_incremental_analysis,
)
from core.engine.sensitivity import (
    SweepPoint,
    SwitchingValueResult,
    find_switching_value,
    run_1d_sweep,
    run_2d_grid,
    run_scenarios,
)
from core.engine.statements import (
    BALANCE_TOLERANCE,
    BalanceSheetResult,
    build_statements_and_verify_balance,
)
from core.engine.tax import (
    PeriodTaxOutcome,
    TaxState,
    compute_unlevered_tax_schedule,
    evaluate_tax_period,
)
from core.engine.working_capital import WorkingCapitalResult, compute_working_capital

__all__ = [
    "BALANCE_TOLERANCE",
    "AccountingImbalanceError",
    "BalanceSheetResult",
    "CashPlanningResult",
    "CircularReferenceError",
    "DCFResult",
    "DebtResult",
    "DepreciationResult",
    "EconomicResult",
    "EngineError",
    "IncrementalResults",
    "LoanSchedule",
    "OperationsResult",
    "PeriodTaxOutcome",
    "ResolvedDrivers",
    "SweepPoint",
    "SwitchingValueResult",
    "TaxState",
    "WorkingCapitalResult",
    "build_period_labels",
    "build_statements_and_verify_balance",
    "compute_dcf_and_kpis",
    "compute_debt_and_equity",
    "compute_depreciation_and_capex",
    "compute_economic_analysis",
    "compute_escalation_factors",
    "compute_operations",
    "compute_payback_periods",
    "compute_unlevered_tax_schedule",
    "compute_working_capital",
    "evaluate_tax_period",
    "find_switching_value",
    "resolve_all_drivers",
    "resolve_fx_series",
    "run_1d_sweep",
    "run_2d_grid",
    "run_financial_engine",
    "run_incremental_analysis",
    "run_scenarios",
    "solve_cash_and_overdraft",
]
