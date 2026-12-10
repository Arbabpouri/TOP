"""Observable application state (ViewModel) for TOP."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from core.domain import (
    AnalysisBasis,
    BilingualText,
    CalculationResults,
    CapExItem,
    DirectDriver,
    DriverSpec,
    NodeGroup,
    OpExItem,
    PriceBasis,
    Project,
    ProjectMode,
    RevenueItem,
    ScenarioConfig,
    TreeNode,
    collect_node_ids,
)
from core.engine import (
    AccountingImbalanceError,
    EngineError,
    run_financial_engine,
)
from core.templates import TemplateDefinition, TemplateRegistry
from i18n.manager import CalendarType, I18nManager, Language
from ui.state.undo import (
    UndoManager,
    add_tree_node,
    delete_tree_node,
    duplicate_tree_node,
    find_tree_node,
    rename_tree_node,
    reorder_tree_node,
    slugify_node_id,
    toggle_tree_node,
)
from ui.theme import NodeStatus, ThemeName, ThemeTokens, get_tokens

AppMode = Literal["data_input", "calculate", "results", "charts"]
CalcState = Literal["idle", "up_to_date", "stale", "error"]
ChartsTab = Literal["sensitivity", "heatmap", "financial_curves", "scenarios"]
ChartMetric = Literal["npv", "irr"]

_STANDARD_SCENARIO_PRESETS: dict[str, ScenarioConfig] = {
    "base": ScenarioConfig(
        id="base",
        name=BilingualText(en="Base Case", fa="سناریوی پایه"),
    ),
    "optimistic": ScenarioConfig(
        id="optimistic",
        name=BilingualText(en="Optimistic", fa="خوش‌بینانه"),
        price_multiplier=1.15,
        volume_multiplier=1.10,
        capex_multiplier=0.95,
        opex_multiplier=0.95,
    ),
    "pessimistic": ScenarioConfig(
        id="pessimistic",
        name=BilingualText(en="Pessimistic", fa="بدبینانه"),
        price_multiplier=0.85,
        volume_multiplier=0.90,
        capex_multiplier=1.15,
        opex_multiplier=1.10,
    ),
    "high_inflation": ScenarioConfig(
        id="high_inflation",
        name=BilingualText(en="High Inflation", fa="تورم بالا"),
        price_multiplier=1.20,
        capex_multiplier=1.25,
        opex_multiplier=1.35,
        fx_multiplier=1.20,
        discount_rate_delta=0.05,
    ),
}

PREF_LANGUAGE = "top.pref.language"
PREF_THEME = "top.pref.theme"
PREF_CALENDAR = "top.pref.calendar"
PREF_PERSIAN_DIGITS = "top.pref.persian_digits"
PREF_LAST_PROJECT_ID = "top.pref.last_project_id"


@dataclass(frozen=True, slots=True)
class NavNode:
    """Single module item in the COMFAR model navigation tree."""

    id: str
    title_key: str
    icon_name: str
    status: NodeStatus = "empty"


@dataclass(frozen=True, slots=True)
class NavGroup:
    """Collapsible group in the model navigation tree."""

    id: str
    title_key: str
    nodes: tuple[NavNode, ...]


DEFAULT_NAV_GROUPS: tuple[NavGroup, ...] = (
    NavGroup(
        id="foundation",
        title_key="nav.group.foundation",
        nodes=(
            NavNode("setup", "nav.node.setup", "tune"),
            NavNode("currency", "nav.node.currency", "currency_exchange"),
        ),
    ),
    NavGroup(
        id="operations",
        title_key="nav.group.operations",
        nodes=(
            NavNode("capex", "nav.node.capex", "precision_manufacturing"),
            NavNode("sales", "nav.node.sales", "trending_up"),
            NavNode("opex", "nav.node.opex", "receipt_long"),
            NavNode("working_capital", "nav.node.working_capital", "account_balance_wallet"),
        ),
    ),
    NavGroup(
        id="financing",
        title_key="nav.group.financing",
        nodes=(
            NavNode("financing", "nav.node.financing", "account_balance"),
            NavNode("taxes", "nav.node.taxes", "percent"),
            NavNode("discounting", "nav.node.discounting", "calculate"),
            NavNode("scenarios", "nav.node.scenarios", "analytics"),
        ),
    ),
)


def compute_module_statuses(project: Project) -> dict[str, NodeStatus]:
    """Compute semantic status dot states across all 10 COMFAR input modules."""
    has_capex = any(item.enabled for item in project.capex)
    has_sales = any(item.enabled for item in project.revenues)
    has_opex = any(item.enabled for item in project.opex)
    has_wc = any(item.enabled and item.mdc > 0 for item in project.working_capital.items)
    has_fin = bool(
        project.financing.loans
        or project.financing.equity.contributions_by_period
        or project.financing.equity.initial_cash > 0
    )
    has_fx = bool(
        project.currency.secondary_currencies
        or project.currency.default_escalation_rate != 0.0
        or project.currency.price_basis == "current"
    )
    has_scen = bool(project.scenarios)

    return {
        "setup": "valid" if project.name.en.strip() else "warning",
        "currency": "populated" if has_fx else "valid",
        "capex": "populated" if has_capex else "empty",
        "sales": "populated" if has_sales else "warning",
        "opex": "populated" if has_opex else "empty",
        "working_capital": "populated" if has_wc else "empty",
        "financing": "populated" if has_fin else "warning",
        "taxes": "valid",
        "discounting": "valid",
        "scenarios": "populated" if has_scen else "empty",
    }


def _default_project() -> Project:
    return TemplateRegistry().instantiate_project("industrial")


@dataclass
class AppState:
    """Observable ViewModel holding shell preferences, active `Project`, Undo, and navigation."""

    i18n: I18nManager = field(default_factory=I18nManager)
    theme_mode: ThemeName = "light"
    calendar: CalendarType = "gregorian"
    persian_digits: bool = False
    mode: AppMode = "data_input"
    selected_node_id: str = "setup"
    selected_tree_node_id: str | None = None
    selected_item_id: str | None = None
    nav_collapsed: bool = False
    collapsed_groups: set[str] = field(default_factory=set)
    viewport_width: float = 1280.0
    nav_groups: tuple[NavGroup, ...] = DEFAULT_NAV_GROUPS
    template_registry: TemplateRegistry = field(default_factory=TemplateRegistry)
    project: Project = field(default_factory=_default_project)
    undo: UndoManager = field(default_factory=UndoManager)
    dirty: bool = False
    saving: bool = False
    last_saved_at: str | None = None
    storage_error: str | None = None
    calc_state: CalcState = "idle"
    calc_results: CalculationResults | None = None
    calc_error: str | None = None
    calc_error_period: int | None = None
    calc_error_variance: float | None = None
    results_price_basis: PriceBasis | None = None
    results_analysis_basis: AnalysisBasis = "financial"
    selected_schedule_id: str = "total_investment"
    project_revision: int = 0
    charts_tab: ChartsTab = "sensitivity"
    chart_metric: ChartMetric = "npv"
    chart_extra_node: str | None = None
    heatmap_x_var: str = "price"
    heatmap_y_var: str = "capex"
    on_autosave: Callable[[Project], None] | None = field(default=None, repr=False)
    on_toast: Callable[[str], None] | None = field(default=None, repr=False)
    _listeners: list[Callable[[], None]] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        self._refresh_nav_statuses()
        self._sync_default_selection()

    @property
    def language(self) -> Language:
        """Current UI language code."""
        return self.i18n.language

    @property
    def rtl(self) -> bool:
        """Whether current UI layout is right-to-left."""
        return self.i18n.rtl

    @property
    def tokens(self) -> ThemeTokens:
        """Active theme design tokens."""
        return get_tokens(self.theme_mode)

    @property
    def is_compact(self) -> bool:
        """True when viewport is narrower than the responsive drawer breakpoint."""
        return self.viewport_width < self.tokens.responsive_breakpoint

    def subscribe(self, listener: Callable[[], None]) -> None:
        """Register a listener notified on state mutations."""
        if listener not in self._listeners:
            self._listeners.append(listener)

    def unsubscribe(self, listener: Callable[[], None]) -> None:
        """Remove a previously registered state listener."""
        if listener in self._listeners:
            self._listeners.remove(listener)

    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    def _refresh_nav_statuses(self) -> None:
        statuses = compute_module_statuses(self.project)
        self.nav_groups = tuple(
            NavGroup(
                id=group.id,
                title_key=group.title_key,
                nodes=tuple(
                    NavNode(
                        id=node.id,
                        title_key=node.title_key,
                        icon_name=node.icon_name,
                        status=statuses.get(node.id, node.status),
                    )
                    for node in group.nodes
                ),
            )
            for group in DEFAULT_NAV_GROUPS
        )

    def _sync_default_selection(self) -> None:
        if self.selected_node_id == "capex" and self.project.capex:
            if not any(i.id == self.selected_item_id for i in self.project.capex):
                self.selected_item_id = self.project.capex[0].id
        elif self.selected_node_id == "sales" and self.project.revenues:
            if not any(i.id == self.selected_item_id for i in self.project.revenues):
                self.selected_item_id = self.project.revenues[0].id
        elif self.selected_node_id == "opex" and self.project.opex:
            if not any(i.id == self.selected_item_id for i in self.project.opex):
                self.selected_item_id = self.project.opex[0].id
        elif (
            self.selected_node_id == "working_capital"
            and self.project.working_capital.items
            and not any(i.id == self.selected_item_id for i in self.project.working_capital.items)
        ):
            self.selected_item_id = self.project.working_capital.items[0].id

    # ------------------------------------------------------------------
    # Preferences & navigation
    # ------------------------------------------------------------------

    def set_language(self, language: str, *, sync_defaults: bool = True) -> None:
        """Switch UI language (`en` / `fa`) and optionally sync calendar & digits."""
        resolved = self.i18n.set_language(language)
        if sync_defaults:
            self.persian_digits = resolved == "fa"
            self.calendar = "jalali" if resolved == "fa" else "gregorian"
        self._notify()

    def toggle_language(self) -> Language:
        """Toggle between English and Persian."""
        next_lang: Language = "fa" if self.language == "en" else "en"
        self.set_language(next_lang, sync_defaults=True)
        return next_lang

    def set_theme_mode(self, theme_mode: str) -> None:
        """Set active theme mode (`light` or `dark`)."""
        self.theme_mode = "dark" if theme_mode == "dark" else "light"
        self._notify()

    def toggle_theme(self) -> ThemeName:
        """Toggle between light and dark themes."""
        next_theme: ThemeName = "dark" if self.theme_mode == "light" else "light"
        self.set_theme_mode(next_theme)
        return next_theme

    def set_calendar(self, calendar: str) -> None:
        """Set active calendar (`gregorian` or `jalali`)."""
        self.calendar = "jalali" if calendar == "jalali" else "gregorian"
        self._notify()

    def toggle_calendar(self) -> CalendarType:
        """Toggle between Gregorian and Jalali calendars."""
        next_cal: CalendarType = "jalali" if self.calendar == "gregorian" else "gregorian"
        self.set_calendar(next_cal)
        return next_cal

    def set_persian_digits(self, enabled: bool) -> None:
        """Toggle Persian numeral formatting."""
        self.persian_digits = bool(enabled)
        self._notify()

    def toggle_persian_digits(self) -> bool:
        """Flip Persian numeral formatting."""
        self.persian_digits = not self.persian_digits
        self._notify()
        return self.persian_digits

    def set_mode(self, mode: AppMode) -> None:
        """Switch active workspace mode; `calculate` runs the engine and opens results."""
        if mode == "calculate":
            self.run_calculation(switch_to_results=True)
            return
        self.mode = mode
        self._notify()

    def _mark_calc_stale(self) -> None:
        if self.calc_results is not None or self.calc_state in ("up_to_date", "error"):
            self.calc_state = "stale"

    def run_calculation(
        self,
        *,
        price_basis: PriceBasis | None = None,
        switch_to_results: bool = True,
    ) -> CalculationResults | None:
        """Execute UNIDO engine on current `project` and cache results or errors."""
        effective_basis = (
            price_basis or self.results_price_basis or self.project.currency.price_basis
        )
        try:
            res = run_financial_engine(
                self.project,
                price_basis=effective_basis,
                include_economic=True,
            )
            self.calc_results = res
            self.calc_state = "up_to_date"
            self.calc_error = None
            self.calc_error_period = None
            self.calc_error_variance = None
            self.results_price_basis = res.price_basis
            if self.selected_schedule_id not in res.schedules:
                self.selected_schedule_id = next(iter(res.schedules), "total_investment")
            if switch_to_results:
                self.mode = "results"
            self._notify()
            self.notify_toast(self.i18n.t("results.calc_done_toast"))
            return res
        except AccountingImbalanceError as err:
            self.calc_state = "error"
            self.calc_error = str(err)
            self.calc_error_period = err.period
            self.calc_error_variance = err.variance
            if switch_to_results:
                self.mode = "results"
            self._notify()
            self.notify_toast(self.i18n.t("results.calc_fail_toast"))
            return None
        except (EngineError, Exception) as err:
            self.calc_state = "error"
            self.calc_error = str(err)
            self.calc_error_period = None
            self.calc_error_variance = None
            if switch_to_results:
                self.mode = "results"
            self._notify()
            self.notify_toast(self.i18n.t("results.calc_fail_toast"))
            return None

    def set_results_price_basis(self, basis: PriceBasis) -> None:
        """Switch results between Constant and Current prices and re-run engine."""
        self.results_price_basis = basis
        if self.calc_results is not None or self.mode == "results":
            self.run_calculation(price_basis=basis, switch_to_results=False)
        else:
            self._notify()

    def set_results_analysis_basis(self, basis: AnalysisBasis) -> None:
        """Switch results between Financial and Economic analysis views."""
        self.results_analysis_basis = basis
        if basis == "economic":
            if self.calc_results is not None and "economic_analysis" in self.calc_results.schedules:
                self.selected_schedule_id = "economic_analysis"
        elif self.selected_schedule_id == "economic_analysis":
            self.selected_schedule_id = "dcf_total_investment"
        self._notify()

    def select_schedule(self, schedule_id: str) -> None:
        """Select the active schedule tab in the Results workspace."""
        self.selected_schedule_id = schedule_id
        self._notify()

    def select_node(self, node_id: str) -> None:
        """Select a navigation tree module and ensure Data Input mode is active."""
        self.selected_node_id = node_id
        self._sync_default_selection()
        if self.mode != "data_input":
            self.mode = "data_input"
        self._notify()

    def select_item(self, item_id: str | None) -> None:
        """Select a line item within the active data input module."""
        self.selected_item_id = item_id
        self._notify()

    def select_tree_node(self, tree_node_id: str | None) -> None:
        """Select an analytical tree node and jump to its corresponding module."""
        self.selected_tree_node_id = tree_node_id
        if tree_node_id is not None:
            found = find_tree_node(self.project.tree, tree_node_id)
            if found is not None:
                group_to_module: dict[NodeGroup, str] = {
                    "capex": "capex",
                    "revenue": "sales",
                    "opex": "opex",
                    "working_capital": "working_capital",
                    "financing": "financing",
                    "other": "setup",
                }
                self.selected_node_id = group_to_module.get(found.group, "capex")
                if found.is_leaf:
                    self.selected_item_id = found.id
                if self.mode != "data_input":
                    self.mode = "data_input"
        self._notify()

    def toggle_nav_collapsed(self) -> None:
        """Collapse or expand the desktop side navigation panel."""
        self.nav_collapsed = not self.nav_collapsed
        self._notify()

    def toggle_group_collapsed(self, group_id: str) -> None:
        """Collapse or expand a specific tree group."""
        if group_id in self.collapsed_groups:
            self.collapsed_groups.remove(group_id)
        else:
            self.collapsed_groups.add(group_id)
        self._notify()

    def set_viewport_width(self, width: float | None) -> bool:
        """Update viewport width; returns True if compact breakpoint state changed."""
        if width is None or width <= 0:
            return False
        was_compact = self.is_compact
        self.viewport_width = float(width)
        changed = was_compact != self.is_compact
        if changed:
            self._notify()
        return changed

    def selected_node(self) -> NavNode | None:
        """Return the currently selected `NavNode`, if found."""
        for group in self.nav_groups:
            for node in group.nodes:
                if node.id == self.selected_node_id:
                    return node
        return None

    # ------------------------------------------------------------------
    # Project mutations, Undo/Redo, Persistence & Tree CRUD
    # ------------------------------------------------------------------

    def mutate_project(
        self,
        mutator: Callable[[Project], Project],
        *,
        record_undo: bool = True,
        label: str = "",
    ) -> None:
        """Apply an immutable-style mutation to `project`, record undo, and trigger autosave."""
        if record_undo:
            self.undo.record(self.project, label)
        updated = mutator(self.project.model_copy(deep=True))
        updated.touch()
        self.project = updated
        self.dirty = True
        self.project_revision += 1
        self.storage_error = None
        self._mark_calc_stale()
        self._refresh_nav_statuses()
        self._sync_default_selection()
        self._notify()
        if self.on_autosave is not None:
            self.on_autosave(self.project)

    def perform_undo(self) -> bool:
        """Revert to previous `Project` snapshot if available."""
        prev = self.undo.undo(self.project)
        if prev is None:
            return False
        self.project = prev
        self.dirty = True
        self.project_revision += 1
        self._mark_calc_stale()
        self._refresh_nav_statuses()
        self._sync_default_selection()
        self._notify()
        if self.on_autosave is not None:
            self.on_autosave(self.project)
        return True

    def perform_redo(self) -> bool:
        """Re-apply undone `Project` snapshot if available."""
        nxt = self.undo.redo(self.project)
        if nxt is None:
            return False
        self.project = nxt
        self.dirty = True
        self.project_revision += 1
        self._mark_calc_stale()
        self._refresh_nav_statuses()
        self._sync_default_selection()
        self._notify()
        if self.on_autosave is not None:
            self.on_autosave(self.project)
        return True

    def load_project(self, project: Project, *, mark_clean: bool = True) -> None:
        """Replace active project (clearing Undo history)."""
        self.project = project.model_copy(deep=True)
        self.undo.clear()
        self.dirty = not mark_clean
        self.project_revision += 1
        self.selected_tree_node_id = None
        self.selected_item_id = None
        self.calc_state = "idle"
        self.calc_results = None
        self.calc_error = None
        self.calc_error_period = None
        self.calc_error_variance = None
        self.results_price_basis = None
        self.results_analysis_basis = "financial"
        self.selected_schedule_id = "total_investment"
        self._refresh_nav_statuses()
        self._sync_default_selection()
        self._notify()

    def create_project_from_template(
        self,
        template_id: str,
        *,
        mode: ProjectMode = "new",
        name: BilingualText | None = None,
    ) -> Project:
        """Create and load a new project from a registered template."""
        created = self.template_registry.instantiate_project(
            template_id,
            mode=mode,
            name=name,
            baseline_project=(self.project.model_copy(deep=True) if mode == "expansion" else None),
        )
        self.load_project(created, mark_clean=False)
        if self.on_autosave is not None:
            self.on_autosave(self.project)
        return created

    def mark_saving(self, saving: bool) -> None:
        """Update saving indicator without disturbing undo stack."""
        self.saving = saving
        self._notify()

    def mark_saved(self, timestamp: str) -> None:
        """Mark project as clean and saved at `timestamp`."""
        self.dirty = False
        self.saving = False
        self.last_saved_at = timestamp
        self.storage_error = None
        self._notify()

    def set_storage_error(self, message: str | None) -> None:
        """Expose storage quota/private-mode errors in the status bar."""
        self.saving = False
        self.storage_error = message
        self._notify()

    def notify_toast(self, message: str) -> None:
        """Emit a transient UI notification if handler is wired."""
        if self.on_toast is not None:
            self.on_toast(message)

    # ------------------------------------------------------------------
    # Analytical Tree CRUD (synced with CapEx / OpEx / Revenue lists)
    # ------------------------------------------------------------------

    def add_analytical_node(
        self,
        *,
        parent_id: str | None,
        label: BilingualText,
        group: NodeGroup,
        is_group: bool = False,
        driver: DriverSpec | None = None,
    ) -> str:
        """Add a leaf item or sub-group to `project.tree` (and matching domain list)."""
        existing_ids = set(collect_node_ids(self.project.tree))
        existing_ids.update(item.id for item in self.project.capex)
        existing_ids.update(item.id for item in self.project.opex)
        existing_ids.update(item.id for item in self.project.revenues)
        prefix = f"grp_{group}" if is_group else group
        node_id = slugify_node_id(label.en, existing_ids, prefix=prefix)
        node_driver = None if is_group else (driver or DirectDriver())

        new_node = TreeNode(
            id=node_id,
            label=label,
            group=group,
            driver=node_driver,
            children=[],
        )

        def _apply(proj: Project) -> Project:
            proj.tree = add_tree_node(proj.tree, parent_id=parent_id, node=new_node)
            if not is_group:
                ccy = proj.currency.reference_currency
                drv = node_driver or DirectDriver()
                if group == "capex":
                    proj.capex.append(CapExItem(id=node_id, label=label, currency=ccy, driver=drv))
                elif group == "opex":
                    proj.opex.append(OpExItem(id=node_id, label=label, currency=ccy, driver=drv))
                elif group == "revenue":
                    proj.revenues.append(
                        RevenueItem(id=node_id, label=label, currency=ccy, driver=drv)
                    )
            return proj

        self.mutate_project(_apply, label=f"Add {node_id}")
        self.selected_tree_node_id = node_id
        if not is_group:
            self.selected_item_id = node_id
        self._notify()
        return node_id

    def rename_analytical_node(self, node_id: str, label: BilingualText) -> None:
        """Rename a node in `project.tree` and any matching CapEx/OpEx/Revenue item."""

        def _apply(proj: Project) -> Project:
            proj.tree = rename_tree_node(proj.tree, node_id, label)
            for collection in (proj.capex, proj.opex, proj.revenues):
                for item in collection:
                    if item.id == node_id:
                        item.label = label.model_copy(deep=True)
            return proj

        self.mutate_project(_apply, label=f"Rename {node_id}")

    def duplicate_analytical_node(self, node_id: str) -> str | None:
        """Duplicate a tree node (and matching item if leaf)."""
        created_id_holder: list[str | None] = [None]

        def _apply(proj: Project) -> Project:
            new_tree, dup_id = duplicate_tree_node(proj.tree, node_id)
            proj.tree = new_tree
            created_id_holder[0] = dup_id
            if dup_id is not None:
                dup_node = find_tree_node(proj.tree, dup_id)
                if dup_node is not None and dup_node.is_leaf:
                    for c_item in proj.capex:
                        if c_item.id == node_id:
                            proj.capex.append(
                                c_item.model_copy(
                                    update={"id": dup_id, "label": dup_node.label}, deep=True
                                )
                            )
                            return proj
                    for o_item in proj.opex:
                        if o_item.id == node_id:
                            proj.opex.append(
                                o_item.model_copy(
                                    update={"id": dup_id, "label": dup_node.label}, deep=True
                                )
                            )
                            return proj
                    for r_item in proj.revenues:
                        if r_item.id == node_id:
                            proj.revenues.append(
                                r_item.model_copy(
                                    update={"id": dup_id, "label": dup_node.label}, deep=True
                                )
                            )
                            return proj
            return proj

        self.mutate_project(_apply, label=f"Duplicate {node_id}")
        return created_id_holder[0]

    def reorder_analytical_node(self, node_id: str, direction: int) -> None:
        """Move `node_id` up (`direction < 0`) or down (`direction > 0`)."""

        def _apply(proj: Project) -> Project:
            proj.tree = reorder_tree_node(proj.tree, node_id, direction)
            return proj

        self.mutate_project(_apply, label=f"Reorder {node_id}")

    def toggle_analytical_node(self, node_id: str) -> None:
        """Enable/disable `node_id` in tree and matching domain item."""

        def _apply(proj: Project) -> Project:
            proj.tree = toggle_tree_node(proj.tree, node_id)
            toggled = find_tree_node(proj.tree, node_id)
            if toggled is not None:
                for collection in (proj.capex, proj.opex, proj.revenues):
                    for item in collection:
                        if item.id == node_id:
                            item.enabled = toggled.enabled
            return proj

        self.mutate_project(_apply, label=f"Toggle {node_id}")

    def delete_analytical_node(self, node_id: str) -> None:
        """Delete `node_id` (and subtree items) from `project.tree` and domain collections."""

        def _apply(proj: Project) -> Project:
            target = find_tree_node(proj.tree, node_id)
            removed_ids = set(collect_node_ids([target])) if target is not None else {node_id}
            proj.tree = delete_tree_node(proj.tree, node_id)
            proj.capex = [i for i in proj.capex if i.id not in removed_ids]
            proj.opex = [i for i in proj.opex if i.id not in removed_ids]
            proj.revenues = [i for i in proj.revenues if i.id not in removed_ids]
            return proj

        if self.selected_tree_node_id == node_id:
            self.selected_tree_node_id = None
        if self.selected_item_id == node_id:
            self.selected_item_id = None
        self.mutate_project(_apply, label=f"Delete {node_id}")

    def build_custom_template_from_project(
        self,
        *,
        template_id: str,
        name: BilingualText,
        description: BilingualText | None = None,
    ) -> TemplateDefinition:
        """Build, register, and return a custom template from the current `project`."""
        existing = {tpl.id for tpl in self.template_registry.list_templates()}
        safe_id = slugify_node_id(template_id or name.en, existing, prefix="custom")
        template = TemplateDefinition.from_project(
            self.project,
            template_id=safe_id,
            name=name,
            description=description,
        )
        return self.template_registry.register_custom(template)

    # ------------------------------------------------------------------
    # Charts, sensitivity & scenario workspace controls
    # ------------------------------------------------------------------

    def set_charts_tab(self, tab: ChartsTab) -> None:
        """Switch the active Charts & Risk sub-tab."""
        self.charts_tab = tab
        self._notify()

    def set_chart_metric(self, metric: ChartMetric) -> None:
        """Toggle chart sensitivity metric between NPV and IRR."""
        self.chart_metric = metric
        self._notify()

    def set_chart_extra_node(self, node_id: str | None) -> None:
        """Choose an optional line item (`node:<id>`) to plot on the Spider diagram."""
        self.chart_extra_node = node_id or None
        self._notify()

    def set_heatmap_vars(self, x_var: str, y_var: str) -> None:
        """Set X and Y sensitivity variables for the 2D heatmap."""
        self.heatmap_x_var = x_var
        self.heatmap_y_var = y_var
        self._notify()

    def add_standard_scenario(self, preset_id: str) -> bool:
        """Add a COMFAR preset scenario (`base`, `optimistic`, `pessimistic`, `high_inflation`)."""
        preset = _STANDARD_SCENARIO_PRESETS.get(preset_id)
        if preset is None:
            return False
        if any(s.id == preset.id for s in self.project.scenarios):
            return False
        self.mutate_project(
            lambda p: p.model_copy(
                update={"scenarios": [*p.scenarios, preset.model_copy(deep=True)]}
            ),
            label=f"Add preset scenario {preset.id}",
        )
        return True

    def remove_scenario(self, scenario_id: str) -> None:
        """Remove scenario `scenario_id` from `project.scenarios`."""
        self.mutate_project(
            lambda p: p.model_copy(
                update={"scenarios": [s for s in p.scenarios if s.id != scenario_id]}
            ),
            label=f"Delete scenario {scenario_id}",
        )
