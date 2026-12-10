"""COMFAR-inspired design tokens and Flet Light/Dark theme builders."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import flet as ft

ThemeName = Literal["light", "dark"]
LogoVariant = Literal["mark", "wordmark"]
NodeStatus = Literal["empty", "populated", "valid", "warning", "error"]

FONT_FAMILY_NAME = "Vazirmatn"

# Relative to `assets_dir="assets"` used by `ft.run` / `flet build web`.
FONT_ASSETS: dict[str, str] = {
    FONT_FAMILY_NAME: "fonts/Vazirmatn-Regular.ttf",
    "Vazirmatn-Medium": "fonts/Vazirmatn-Medium.ttf",
    "Vazirmatn-SemiBold": "fonts/Vazirmatn-SemiBold.ttf",
    "Vazirmatn-Bold": "fonts/Vazirmatn-Bold.ttf",
}

LOGO_ASSETS: dict[tuple[LogoVariant, ThemeName], str] = {
    ("mark", "light"): "logo/top_mark.png",
    ("mark", "dark"): "logo/top_mark_dark.png",
    ("wordmark", "light"): "logo/top_wordmark_light.png",
    ("wordmark", "dark"): "logo/top_wordmark_dark.png",
}


def get_logo_asset(variant: LogoVariant, theme_mode: ThemeName) -> str:
    """Return the relative Flet asset path for the requested logo variant and theme."""
    return LOGO_ASSETS[(variant, theme_mode)]


@dataclass(frozen=True, slots=True)
class StatusDotColors:
    """Semantic status dot palette (Rule 03)."""

    empty: str = "#94A3B8"
    populated: str = "#0284C7"
    valid: str = "#16A34A"
    warning: str = "#D97706"
    error: str = "#DC2626"

    def for_status(self, status: NodeStatus) -> str:
        """Return the hex color for a node status."""
        mapping: dict[NodeStatus, str] = {
            "empty": self.empty,
            "populated": self.populated,
            "valid": self.valid,
            "warning": self.warning,
            "error": self.error,
        }
        return mapping[status]


STATUS_DOT_COLORS = StatusDotColors()


@dataclass(frozen=True, slots=True)
class ThemeTokens:
    """All UI color and dimension tokens for Light or Dark mode (Rule 03)."""

    name: ThemeName
    app_bg: str
    surface: str
    surface_subtle: str
    primary: str
    on_primary: str
    action_accent: str
    grid_border: str
    table_header: str
    total_row_bg: str
    total_row_text: str
    negative: str
    text_primary: str
    text_secondary: str
    selected_bg: str
    topbar_bg: str
    topbar_text: str
    statusbar_bg: str
    chart_secondary: str
    chart_palette: tuple[str, ...]
    heatmap_pos_bg: tuple[str, str, str]
    heatmap_neg_bg: tuple[str, str, str]
    status_dots: StatusDotColors = STATUS_DOT_COLORS
    nav_width: int = 280
    nav_collapsed_width: int = 52
    responsive_breakpoint: int = 1024


LIGHT_TOKENS = ThemeTokens(
    name="light",
    app_bg="#F4F6F9",
    surface="#FFFFFF",
    surface_subtle="#F8FAFC",
    primary="#1E3A5F",
    on_primary="#FFFFFF",
    action_accent="#0F62FE",
    grid_border="#D5DCE6",
    table_header="#E8EEF5",
    total_row_bg="#EEF3F8",
    total_row_text="#0F172A",
    negative="#C62828",
    text_primary="#0F172A",
    text_secondary="#475569",
    selected_bg="#E2ECF7",
    topbar_bg="#1E3A5F",
    topbar_text="#FFFFFF",
    statusbar_bg="#E8EEF5",
    chart_secondary="#7C3AED",
    chart_palette=(
        "#0F62FE",
        "#16A34A",
        "#D97706",
        "#C62828",
        "#7C3AED",
        "#0891B2",
        "#DB2777",
    ),
    heatmap_pos_bg=("#DCFCE7", "#BBF7D0", "#86EFAC"),
    heatmap_neg_bg=("#FEE2E2", "#FECACA", "#FCA5A5"),
)

DARK_TOKENS = ThemeTokens(
    name="dark",
    app_bg="#0F172A",
    surface="#1E293B",
    surface_subtle="#162032",
    primary="#38BDF8",
    on_primary="#0F172A",
    action_accent="#38BDF8",
    grid_border="#334155",
    table_header="#243247",
    total_row_bg="#1E293B",
    total_row_text="#F1F5F9",
    negative="#F87171",
    text_primary="#F1F5F9",
    text_secondary="#94A3B8",
    selected_bg="#1E3A5F",
    topbar_bg="#0B1220",
    topbar_text="#F1F5F9",
    statusbar_bg="#162032",
    chart_secondary="#A78BFA",
    chart_palette=(
        "#38BDF8",
        "#4ADE80",
        "#FBBF24",
        "#F87171",
        "#A78BFA",
        "#22D3EE",
        "#F472B6",
    ),
    heatmap_pos_bg=("#14532D", "#166534", "#15803D"),
    heatmap_neg_bg=("#450A0A", "#7F1D1D", "#991B1B"),
)


def get_tokens(theme_mode: ThemeName) -> ThemeTokens:
    """Return design tokens for the requested theme mode."""
    return DARK_TOKENS if theme_mode == "dark" else LIGHT_TOKENS


def build_flet_theme(theme_mode: ThemeName, *, font_family: str = FONT_FAMILY_NAME) -> ft.Theme:
    """Build a Material 3 `ft.Theme` aligned with COMFAR design tokens."""
    tokens = get_tokens(theme_mode)
    return ft.Theme(
        use_material3=True,
        font_family=font_family,
        scaffold_bgcolor=tokens.app_bg,
        card_bgcolor=tokens.surface,
        divider_color=tokens.grid_border,
        color_scheme=ft.ColorScheme(
            primary=tokens.primary,
            on_primary=tokens.on_primary,
            secondary=tokens.action_accent,
            on_secondary=tokens.on_primary,
            surface=tokens.surface,
            on_surface=tokens.text_primary,
            on_surface_variant=tokens.text_secondary,
            outline=tokens.grid_border,
            error=tokens.negative,
            on_error=tokens.on_primary,
            primary_container=tokens.selected_bg,
            on_primary_container=tokens.text_primary,
        ),
    )
