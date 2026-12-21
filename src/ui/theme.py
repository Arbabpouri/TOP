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
    valid: str = "#0C8C74"
    warning: str = "#D4930A"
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
    brand_gold_soft: str
    brand_gold_text: str
    brand_emerald: str
    grid_border: str
    table_header: str
    table_header_text: str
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


# Sovereign Wealth palette sampled directly from assets/logo/top_mark.png:
# Deep Navy (#0C1C3C / #14346C) + Wealth Emerald (#0C8C74) + Imperial Gold (#EC9414 / #FCAC1C).
LIGHT_TOKENS = ThemeTokens(
    name="light",
    app_bg="#F6F5F0",
    surface="#FFFFFF",
    surface_subtle="#FBF9F4",
    primary="#0C1C3C",
    on_primary="#FFFFFF",
    action_accent="#0A7A65",
    brand_gold="#D4930A",
    brand_gold_soft="#FDF5E0",
    brand_gold_text="#8A5A00",
    brand_emerald="#0C8C74",
    grid_border="#DDD7C9",
    table_header="#0C1C3C",
    table_header_text="#F8F5EC",
    total_row_bg="#F3EFE4",
    total_row_text="#0C1C3C",
    negative="#B91C1C",
    text_primary="#0C1C3C",
    text_secondary="#526071",
    selected_bg="#FDF5E0",
    topbar_bg="#0B1A33",
    topbar_text="#F8F5EC",
    statusbar_bg="#EFECE2",
    chart_secondary="#5B4BC4",
    chart_palette=(
        "#14346C",
        "#0C8C74",
        "#EC9414",
        "#0891B2",
        "#B91C1C",
        "#5B4BC4",
        "#0CB47C",
    ),
    heatmap_pos_bg=("#DCF5EC", "#A3E4CC", "#67CFA9"),
    heatmap_neg_bg=("#FEE2E2", "#FECACA", "#FCA5A5"),
)

# Executive Desk palette sampled directly from assets/logo/top_mark_dark.png:
# Midnight Navy (#060E1B) + Sky Blue (#54C4FC) + Radiant Emerald (#24E49C / #1CB494)
# + Sovereign Gold (#FCC42C / #FCAC1C).
DARK_TOKENS = ThemeTokens(
    name="dark",
    app_bg="#060E1B",
    surface="#0C1A2E",
    surface_subtle="#091526",
    primary="#54C4FC",
    on_primary="#060E1B",
    action_accent="#1CB494",
    brand_gold="#FCC42C",
    brand_gold_soft="#261E08",
    brand_gold_text="#FCC42C",
    brand_emerald="#24E49C",
    grid_border="#1F324D",
    table_header="#0F2342",
    table_header_text="#EEF4FA",
    total_row_bg="#142640",
    total_row_text="#F8F5EC",
    negative="#F87171",
    text_primary="#EEF4FA",
    text_secondary="#90A4BE",
    selected_bg="#231D0B",
    topbar_bg="#050B16",
    topbar_text="#F8F5EC",
    statusbar_bg="#091526",
    chart_secondary="#A78BFA",
    chart_palette=(
        "#54C4FC",
        "#24E49C",
        "#FCC42C",
        "#1CB494",
        "#F87171",
        "#A78BFA",
        "#38BDF8",
    ),
    heatmap_pos_bg=("#064E3B", "#047857", "#0C8C74"),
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
