"""Minimal observable application state for the Phase 1 shell."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from i18n.manager import CalendarType, I18nManager, Language
from ui.theme import NodeStatus, ThemeName, ThemeTokens, get_tokens

AppMode = Literal["data_input", "calculate", "results", "charts"]

PREF_LANGUAGE = "top.pref.language"
PREF_THEME = "top.pref.theme"
PREF_CALENDAR = "top.pref.calendar"
PREF_PERSIAN_DIGITS = "top.pref.persian_digits"


@dataclass(frozen=True, slots=True)
class NavNode:
    """Single item in the COMFAR model navigation tree."""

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


@dataclass
class AppState:
    """Observable ViewModel holding shell preferences, layout state, and navigation."""

    i18n: I18nManager = field(default_factory=I18nManager)
    theme_mode: ThemeName = "light"
    calendar: CalendarType = "gregorian"
    persian_digits: bool = False
    mode: AppMode = "data_input"
    selected_node_id: str = "setup"
    nav_collapsed: bool = False
    collapsed_groups: set[str] = field(default_factory=set)
    viewport_width: float = 1280.0
    nav_groups: tuple[NavGroup, ...] = DEFAULT_NAV_GROUPS
    _listeners: list[Callable[[], None]] = field(default_factory=list, repr=False)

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
        """Switch the active workspace mode."""
        self.mode = mode
        self._notify()

    def select_node(self, node_id: str) -> None:
        """Select a navigation tree node and ensure Data Input mode is active."""
        self.selected_node_id = node_id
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
