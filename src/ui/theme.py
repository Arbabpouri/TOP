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
    """Semantic status dot palette aligned with the TOP brand mark."""

    empty: str = "#94A3B8"
    populated: str = "#0284C7"
    valid: str = "#059669"
    warning: str = "#D97706"
    error: str = "#B91C1C"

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
    brand_gold: str
    brand_emerald: str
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


# Palette sampled directly from assets/logo/top_mark.png (deep navy, emerald-teal, apex gold).
LIGHT_TOKENS = ThemeTokens(
    name="light",
    app_bg="#F2F5F8",
    surface="#FFFFFF",
    surface_subtle="#F6F9FB",
    primary="#0F2D59",
    on_primary="#FFFFFF",
    action_accent="#0A7E73",
    brand_gold="#D97706",
    brand_emerald="#059669",
    grid_border="#D4DDE6",
    table_header="#E6EEF2",
    total_row_bg="#EBF2F4",
    total_row_text="#0B1F3A",
    negative="#B91C1C",
    text_primary="#0B1F3A",
    text_secondary="#4B5D73",
    selected_bg="#E0F2F0",
    topbar_bg="#0B1F3A",
    topbar_text="#F8FAFC",
    statusbar_bg="#E6EEF2",
    chart_secondary="#6366F1",
    chart_palette=(
        "#0F2D59",
        "#059669",
        "#0891B2",
        "#D97706",
        "#B91C1C",
        "#6366F1",
        "#0D9488",
    ),
    heatmap_pos_bg=("#DCFCE7", "#A7F3D0", "#6EE7B7"),
    heatmap_neg_bg=("#FEE2E2", "#FECACA", "#FCA5A5"),
)

# Palette sampled directly from assets/logo/top_mark_dark.png (sky blue, emerald-teal, gold).
DARK_TOKENS = ThemeTokens(
    name="dark",
    app_bg="#07111F",
    surface="#0E1B2E",
    surface_subtle="#0B1626",
    primary="#38BDF8",
    on_primary="#07111F",
    action_accent="#14B8A6",
    brand_gold="#FBBF24",
    brand_emerald="#34D399",
    grid_border="#1E324D",
    table_header="#13253D",
    total_row_bg="#102036",
    total_row_text="#EBF3F9",
    negative="#F87171",
    text_primary="#EBF3F9",
    text_secondary="#8CA3BD",
    selected_bg="#0D3438",
    topbar_bg="#050C17",
    topbar_text="#EBF3F9",
    statusbar_bg="#0B1626",
    chart_secondary="#A78BFA",
    chart_palette=(
        "#38BDF8",
        "#34D399",
        "#FBBF24",
        "#22D3EE",
        "#F87171",
        "#A78BFA",
        "#2DD4BF",
    ),
    heatmap_pos_bg=("#064E3B", "#047857", "#059669"),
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
            tertiary=tokens.brand_gold,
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
