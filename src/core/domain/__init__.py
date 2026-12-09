"""Core domain models for UNIDO COMFAR III feasibility studies."""

from core.domain.capex import CapExCategory, CapExItem, DepreciationMethod
from core.domain.common import (
    BilingualText,
    CalendarMode,
    DomainModel,
    PeriodSeries,
    ProjectMode,
    UnitScale,
)
from core.domain.currency import CurrencyConfig, PriceBasis, SecondaryCurrency
from core.domain.discounting import DiscountingConfig
from core.domain.drivers import (
    DirectDriver,
    DriverSpec,
    DriverType,
    FormulaDriver,
    FormulaFactor,
    PercentageDriver,
    UnitDriver,
)
from core.domain.horizon import Horizon
from core.domain.loan import (
    EquityContribution,
    FinancingConfig,
    IDCMode,
    LoanFacility,
    RepaymentType,
)
from core.domain.opex import OpExCategory, OpExItem
from core.domain.project import Project
from core.domain.results import (
    AnalysisBasis,
    CalculationResults,
    KPIBundle,
    ScheduleRow,
    ScheduleTable,
    SolverOutcome,
)
from core.domain.revenue import RevenueItem
from core.domain.scenario import ScenarioConfig
from core.domain.tax import TaxBracket, TaxConfig
from core.domain.tree import NodeGroup, TreeNode, collect_node_ids, validate_unique_node_ids
from core.domain.working_capital import (
    WorkingCapitalBase,
    WorkingCapitalConfig,
    WorkingCapitalItem,
    WorkingCapitalSide,
)

__all__ = [
    "AnalysisBasis",
    "BilingualText",
    "CalculationResults",
    "CalendarMode",
    "CapExCategory",
    "CapExItem",
    "CurrencyConfig",
    "DepreciationMethod",
    "DirectDriver",
    "DiscountingConfig",
    "DomainModel",
    "DriverSpec",
    "DriverType",
    "EquityContribution",
    "FinancingConfig",
    "FormulaDriver",
    "FormulaFactor",
    "Horizon",
    "IDCMode",
    "KPIBundle",
    "LoanFacility",
    "NodeGroup",
    "OpExCategory",
    "OpExItem",
    "PercentageDriver",
    "PeriodSeries",
    "PriceBasis",
    "Project",
    "ProjectMode",
    "RepaymentType",
    "RevenueItem",
    "ScenarioConfig",
    "ScheduleRow",
    "ScheduleTable",
    "SecondaryCurrency",
    "SolverOutcome",
    "TaxBracket",
    "TaxConfig",
    "TreeNode",
    "UnitDriver",
    "UnitScale",
    "WorkingCapitalBase",
    "WorkingCapitalConfig",
    "WorkingCapitalItem",
    "WorkingCapitalSide",
    "collect_node_ids",
    "validate_unique_node_ids",
]
