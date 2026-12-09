"""Bilingual (EN/FA) translation manager, digit utilities, and Jalali helpers."""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Literal, cast

import jdatetime  # type: ignore[import-untyped]

Language = Literal["en", "fa"]
CalendarType = Literal["gregorian", "jalali"]

SUPPORTED_LANGUAGES: tuple[Language, ...] = ("en", "fa")

_I18N_DIR = Path(__file__).resolve().parent

_PERSIAN_DIGITS = "\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9"
_ARABIC_INDIC_DIGITS = "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"
_LATIN_DIGITS = "0123456789"

_NORMALIZE_TABLE = str.maketrans(
    {
        **{p: ascii_d for p, ascii_d in zip(_PERSIAN_DIGITS, _LATIN_DIGITS, strict=True)},
        **{a: ascii_d for a, ascii_d in zip(_ARABIC_INDIC_DIGITS, _LATIN_DIGITS, strict=True)},
        "\u066b": ".",  # Arabic decimal separator
        "\u2212": "-",  # Unicode minus
        "\u2010": "-",  # Unicode hyphen
    }
)

_PERSIAN_DIGIT_TABLE = str.maketrans(
    {ascii_d: p for ascii_d, p in zip(_LATIN_DIGITS, _PERSIAN_DIGITS, strict=True)}
)

_STRIP_SEPARATORS = (",", "\u060c", "\u066c", " ", "\u00a0", "\u200c")


def normalize_digits(text: str) -> str:
    """Convert Persian/Arabic-Indic digits to ASCII and strip grouping separators."""
    translated = text.strip().translate(_NORMALIZE_TABLE)
    for sep in _STRIP_SEPARATORS:
        translated = translated.replace(sep, "")
    return translated


def parse_localized_number(text: str) -> float:
    """Parse a localized number string (including accounting parentheses) to float."""
    cleaned = normalize_digits(text)
    if not cleaned:
        raise ValueError("Cannot parse empty number string")
    if cleaned.startswith("(") and cleaned.endswith(")") and len(cleaned) > 2:
        cleaned = f"-{cleaned[1:-1]}"
    return float(cleaned)


def to_persian_digits(text: str) -> str:
    """Convert ASCII digits (0-9) in a string to Persian digits (U+06F0..U+06F9)."""
    return text.translate(_PERSIAN_DIGIT_TABLE)


def format_number(
    value: int | float,
    *,
    decimals: int = 0,
    persian_digits: bool = False,
    accounting_negative: bool = True,
) -> str:
    """Format a numeric value with thousands grouping and optional Persian digits."""
    is_negative = value < 0
    magnitude = abs(float(value))
    formatted = f"{magnitude:,.{decimals}f}"
    if is_negative:
        formatted = f"({formatted})" if accounting_negative else f"-{formatted}"
    return to_persian_digits(formatted) if persian_digits else formatted


def gregorian_to_jalali(value: datetime.date) -> jdatetime.date:
    """Convert a Gregorian date to a Jalali date."""
    return jdatetime.date.fromgregorian(date=value)


def jalali_to_gregorian(year: int, month: int, day: int) -> datetime.date:
    """Convert Jalali year/month/day to a Gregorian `datetime.date`."""
    return cast(datetime.date, jdatetime.date(year, month, day).togregorian())


def format_jalali_date(
    value: datetime.date,
    *,
    persian_digits: bool = True,
    month_names: bool = False,
) -> str:
    """Format a Gregorian date as a Jalali date string."""
    j_date = gregorian_to_jalali(value)
    if month_names:
        month_label = jdatetime.date.j_months_fa[j_date.month - 1]
        text = f"{j_date.day} {month_label} {j_date.year}"
    else:
        text = f"{j_date.year:04d}/{j_date.month:02d}/{j_date.day:02d}"
    return to_persian_digits(text) if persian_digits else text


def format_period_year(
    gregorian_year: int,
    *,
    calendar: CalendarType = "gregorian",
    persian_digits: bool = False,
) -> str:
    """Format a period year in Gregorian or Jalali calendar."""
    year = (
        jdatetime.date.fromgregorian(year=gregorian_year, month=6, day=1).year
        if calendar == "jalali"
        else gregorian_year
    )
    text = str(year)
    return to_persian_digits(text) if persian_digits else text


def load_translations(lang: Language) -> dict[str, str]:
    """Load flat key-value translation mappings from `<lang>.json`."""
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language: {lang}")
    path = _I18N_DIR / f"{lang}.json"
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid translation file format: {path}")
    return {str(k): str(v) for k, v in data.items()}


def available_keys(lang: Language) -> set[str]:
    """Return the set of translation keys defined for a language."""
    return set(load_translations(lang).keys())


class I18nManager:
    """Manages active UI language, RTL state, and string lookup with EN fallback."""

    def __init__(self, language: Language = "en") -> None:
        self._catalogs: dict[Language, dict[str, str]] = {
            lang: load_translations(lang) for lang in SUPPORTED_LANGUAGES
        }
        self._language: Language = language if language in SUPPORTED_LANGUAGES else "en"

    @property
    def language(self) -> Language:
        """Currently active language code (`en` or `fa`)."""
        return self._language

    @property
    def rtl(self) -> bool:
        """Whether the active language renders right-to-left."""
        return self._language == "fa"

    def set_language(self, language: str) -> Language:
        """Set active language; defaults to `en` if unsupported."""
        normalized: Language = "fa" if language == "fa" else "en"
        self._language = normalized
        return self._language

    def t(self, key: str, **kwargs: object) -> str:
        """Translate `key` using the active language, falling back to English then `key`."""
        template = self._catalogs[self._language].get(key)
        if template is None:
            template = self._catalogs["en"].get(key, key)
        if kwargs:
            try:
                return template.format(**kwargs)
            except (KeyError, ValueError):
                return template
        return template
