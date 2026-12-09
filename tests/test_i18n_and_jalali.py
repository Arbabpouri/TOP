"""Tests for EN/FA i18n parity, digit normalization, Jalali helpers, and shell state."""

# ruff: noqa: RUF001

from __future__ import annotations

import datetime

import pytest

from i18n.manager import (
    I18nManager,
    available_keys,
    format_jalali_date,
    format_number,
    format_period_year,
    gregorian_to_jalali,
    jalali_to_gregorian,
    load_translations,
    normalize_digits,
    parse_localized_number,
    to_persian_digits,
)
from ui.state.app_state import AppState
from ui.theme import DARK_TOKENS, LIGHT_TOKENS, get_tokens


def test_en_fa_key_parity_and_non_empty_values() -> None:
    en_keys = available_keys("en")
    fa_keys = available_keys("fa")
    assert en_keys == fa_keys
    assert len(en_keys) > 0

    en_map = load_translations("en")
    fa_map = load_translations("fa")
    for key in en_keys:
        assert en_map[key].strip() != "", f"Empty EN translation for {key}"
        assert fa_map[key].strip() != "", f"Empty FA translation for {key}"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("۱۲۳,۴۵۶", "123456"),
        ("۱۲۳،۴۵۶", "123456"),
        ("۱۲۳٬۴۵۶٫۷۸", "123456.78"),
        ("١٢٣,٤٥٦.٥٠", "123456.50"),
        ("−۴۵,۶۷۸", "-45678"),
        ("  1,234.56 ", "1234.56"),
    ],
)
def test_digit_normalization(raw: str, expected: str) -> None:
    assert normalize_digits(raw) == expected


def test_parse_localized_number() -> None:
    assert parse_localized_number("۱۲۳,۴۵۶.۵") == pytest.approx(123456.5)
    assert parse_localized_number("(۱,۲۵۰.۰۰)") == pytest.approx(-1250.0)
    with pytest.raises(ValueError):
        parse_localized_number("   ")


def test_number_display_formatting() -> None:
    assert to_persian_digits("2026-03-21") == "۲۰۲۶-۰۳-۲۱"
    assert format_number(123456.78, decimals=2) == "123,456.78"
    assert format_number(123456.78, decimals=2, persian_digits=True) == "۱۲۳,۴۵۶.۷۸"
    assert format_number(-1250, decimals=2, accounting_negative=True) == "(1,250.00)"
    assert (
        format_number(-1250, decimals=2, persian_digits=True, accounting_negative=True)
        == "(۱,۲۵۰.۰۰)"
    )
    assert format_number(-1250, decimals=0, accounting_negative=False) == "-1,250"


def test_jalali_conversion_and_formatting() -> None:
    nowruz_2026 = datetime.date(2026, 3, 21)
    j_date = gregorian_to_jalali(nowruz_2026)
    assert (j_date.year, j_date.month, j_date.day) == (1405, 1, 1)
    assert jalali_to_gregorian(1405, 1, 1) == nowruz_2026

    assert format_jalali_date(nowruz_2026, persian_digits=False) == "1405/01/01"
    assert format_jalali_date(nowruz_2026, persian_digits=True) == "۱۴۰۵/۰۱/۰۱"
    assert (
        format_jalali_date(nowruz_2026, persian_digits=True, month_names=True) == "۱ فروردین ۱۴۰۵"
    )

    assert format_period_year(2026, calendar="gregorian") == "2026"
    assert format_period_year(2026, calendar="jalali", persian_digits=True) == "۱۴۰۵"


def test_i18n_manager_rtl_interpolation_and_fallback() -> None:
    manager = I18nManager("en")
    assert not manager.rtl
    assert manager.t("statusbar.version", version="0.0.1") == "v0.0.1"

    manager.set_language("fa")
    assert manager.rtl
    assert manager.t("mode.results") == "نتایج و جداول"
    assert manager.t("nonexistent.translation.key") == "nonexistent.translation.key"

    # Simulate a key present in EN but missing in FA to verify EN fallback.
    manager._catalogs["en"]["only.in.en"] = "Fallback English"
    assert manager.t("only.in.en") == "Fallback English"


def test_app_state_and_theme_tokens() -> None:
    assert get_tokens("light") == LIGHT_TOKENS
    assert get_tokens("dark") == DARK_TOKENS

    state = AppState()
    events: list[str] = []
    state.subscribe(lambda: events.append(state.language))

    assert not state.rtl
    assert state.mode == "data_input"
    assert not state.is_compact

    state.toggle_language()
    assert state.language == "fa"
    assert state.rtl
    assert state.calendar == "jalali"
    assert state.persian_digits

    state.toggle_theme()
    assert state.theme_mode == "dark"
    assert state.tokens == DARK_TOKENS

    assert state.set_viewport_width(900)
    assert state.is_compact
    assert not state.set_viewport_width(800)  # still compact -> no duplicate transition

    state.set_mode("results")
    assert state.mode == "results"
    state.select_node("capex")
    assert state.selected_node_id == "capex"
    assert state.mode == "data_input"
    assert len(events) >= 4
