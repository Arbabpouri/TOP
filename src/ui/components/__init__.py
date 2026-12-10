"""Reusable shell UI components."""

from ui.components.kpi_ribbon import (
    KPICardSpec,
    KPIRibbon,
    build_kpi_card_specs,
    format_scaled_money,
    scale_divisor,
)
from ui.components.mode_switcher import ModeSwitcher
from ui.components.nav_tree import NavTree
from ui.components.node_inspector import NodeInspector
from ui.components.spreadsheet_grid import GridRowSpec, SpreadsheetGrid
from ui.components.status_bar import StatusBar
from ui.components.top_bar import TopBar

__all__ = [
    "GridRowSpec",
    "KPICardSpec",
    "KPIRibbon",
    "ModeSwitcher",
    "NavTree",
    "NodeInspector",
    "SpreadsheetGrid",
    "StatusBar",
    "TopBar",
    "build_kpi_card_specs",
    "format_scaled_money",
    "scale_divisor",
]
