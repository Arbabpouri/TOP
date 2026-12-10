"""Pure-Python deterministic SVG chart generators (Vazirmatn-ready, zero Matplotlib)."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from xml.sax.saxutils import escape

from i18n.manager import to_persian_digits

_DEFAULT_PALETTE: tuple[str, ...] = (
    "#0F62FE",
    "#16A34A",
    "#D97706",
    "#DC2626",
    "#7C3AED",
    "#0891B2",
    "#DB2777",
)


@dataclass(frozen=True, slots=True)
class SVGTheme:
    """Color palette used for deterministic SVG rendering."""

    background: str = "#FFFFFF"
    grid: str = "#CBD5E1"
    axis: str = "#64748B"
    text_primary: str = "#0F172A"
    text_secondary: str = "#475569"
    positive: str = "#16A34A"
    negative: str = "#DC2626"
    warning: str = "#D97706"
    accent: str = "#0F62FE"
    secondary_accent: str = "#7C3AED"
    palette: tuple[str, ...] = _DEFAULT_PALETTE


@dataclass(frozen=True, slots=True)
class SpiderSeries:
    """Single variable curve rendered on a Spider sensitivity diagram."""

    key: str
    label: str
    deltas: Sequence[float]
    values: Sequence[float | None]


@dataclass(frozen=True, slots=True)
class BreakdownEntry:
    """Named value entry rendered in a CapEx or OpEx horizontal bar breakdown."""

    label: str
    value: float


def _fmt_num(
    value: float,
    *,
    decimals: int = 1,
    persian_digits: bool = False,
) -> str:
    if not math.isfinite(value):
        return "-"
    if abs(value) >= 1_000_000:
        text = f"{value / 1_000_000:,.2f}M"
    elif abs(value) >= 10_000:
        text = f"{value:,.0f}"
    else:
        text = f"{value:,.{decimals}f}"
    return to_persian_digits(text) if persian_digits else text


def _fmt_pct(fraction: float, *, persian_digits: bool = False) -> str:
    pct = round(fraction * 100.0, 1)
    sign = "+" if pct > 0 else ""
    text = f"{sign}{pct:g}%"
    return to_persian_digits(text) if persian_digits else text


def _truncate_label(label: str, limit: int = 34) -> str:
    """Trim long labels cleanly on a word boundary when possible."""
    clean = " ".join(label.split())
    if len(clean) <= limit:
        return clean
    clipped = clean[: limit - 1]
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0]
    return f"{clipped}…"


def _safe_bounds(values: Sequence[float], *, include_zero: bool = True) -> tuple[float, float]:
    finite = [v for v in values if math.isfinite(v)]
    if not finite:
        return (-1.0, 1.0)
    lo = min(finite)
    hi = max(finite)
    if include_zero:
        lo = min(lo, 0.0)
        hi = max(hi, 0.0)
    if math.isclose(lo, hi, abs_tol=1e-9):
        pad = max(1.0, abs(lo) * 0.2)
        return (lo - pad, hi + pad)
    pad = (hi - lo) * 0.08
    return (lo - pad, hi + pad)


def _svg_open(width: int, height: int, theme: SVGTheme, *, title: str) -> list[str]:
    safe_title = escape(title)
    # Force LTR SVG coordinate geometry while letting individual text runs shape via plaintext
    # so HTML `dir="rtl"` containers never flip `x`/`text-anchor` or collide labels with swatches.
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" dir="ltr" style="direction:ltr" '
        f'viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-label="{safe_title}">',
        "<style>text { font-family: 'Vazirmatn', system-ui, -apple-system, sans-serif; "
        "direction: ltr; unicode-bidi: plaintext; }</style>",
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="8" fill="{theme.background}"/>',
    ]


def render_spider_svg(
    series_list: Sequence[SpiderSeries],
    *,
    title: str,
    x_label: str,
    y_label: str,
    theme: SVGTheme | None = None,
    persian_digits: bool = False,
    rtl: bool = False,
    percent_y: bool = False,
    width: int = 800,
    height: int = 390,
) -> str:
    """Generate a deterministic SVG Spider diagram across parameter perturbations."""
    pal = theme or SVGTheme()
    lines = _svg_open(width, height, pal, title=title)

    pad_l, pad_r, pad_t, pad_b = 88, 215, 56, 58
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    all_deltas = [d for s in series_list for d in s.deltas]
    all_vals = [v for s in series_list for v in s.values if v is not None and math.isfinite(v)]
    d_min = min(all_deltas) if all_deltas else -0.3
    d_max = max(all_deltas) if all_deltas else 0.3
    if math.isclose(d_min, d_max):
        d_min, d_max = -0.3, 0.3
    y_min, y_max = _safe_bounds(all_vals, include_zero=True)

    def _sx(d: float) -> float:
        return pad_l + ((d - d_min) / (d_max - d_min)) * plot_w

    def _sy(v: float) -> float:
        return pad_t + (1.0 - (v - y_min) / (y_max - y_min)) * plot_h

    # Title centered cleanly above the plot box (never collides with right legend).
    _ = rtl
    lines.append(
        f'<text x="{pad_l + plot_w / 2:.1f}" y="28" text-anchor="middle" '
        f'font-size="15" font-weight="700" fill="{pal.text_primary}">{escape(title)}</text>'
    )

    # Horizontal gridlines (5 ticks)
    for step in range(5):
        frac = step / 4.0
        val = y_min + frac * (y_max - y_min)
        y_px = _sy(val)
        lines.append(
            f'<line x1="{pad_l}" y1="{y_px:.1f}" x2="{pad_l + plot_w}" y2="{y_px:.1f}" '
            f'stroke="{pal.grid}" stroke-width="1" stroke-dasharray="3 3"/>'
        )
        lbl = (
            _fmt_pct(val, persian_digits=persian_digits)
            if percent_y
            else _fmt_num(val, persian_digits=persian_digits)
        )
        lines.append(
            f'<text x="{pad_l - 8}" y="{y_px + 4:.1f}" text-anchor="end" '
            f'font-size="11" fill="{pal.text_secondary}">{escape(lbl)}</text>'
        )

    # Zero Y baseline
    if y_min <= 0.0 <= y_max:
        y0 = _sy(0.0)
        lines.append(
            f'<line x1="{pad_l}" y1="{y0:.1f}" x2="{pad_l + plot_w}" y2="{y0:.1f}" '
            f'stroke="{pal.axis}" stroke-width="1.4"/>'
        )

    # Vertical ticks for deltas
    sample_deltas = sorted({round(d, 4) for s in series_list for d in s.deltas}) or [
        -0.3,
        -0.15,
        0.0,
        0.15,
        0.3,
    ]
    for d in sample_deltas:
        x_px = _sx(d)
        is_zero = abs(d) < 1e-9
        lines.append(
            f'<line x1="{x_px:.1f}" y1="{pad_t}" x2="{x_px:.1f}" y2="{pad_t + plot_h}" '
            f'stroke="{pal.axis if is_zero else pal.grid}" '
            f'stroke-width="{"1.2" if is_zero else "0.8"}"/>'
        )
        lines.append(
            f'<text x="{x_px:.1f}" y="{pad_t + plot_h + 18}" text-anchor="middle" '
            f'font-size="11" fill="{pal.text_secondary}">'
            f"{escape(_fmt_pct(d, persian_digits=persian_digits))}</text>"
        )

    # Series polylines & markers
    for idx, series in enumerate(series_list):
        color = pal.palette[idx % len(pal.palette)]
        pts: list[tuple[float, float]] = []
        for d, y_val in zip(series.deltas, series.values, strict=False):
            if y_val is not None and math.isfinite(y_val):
                pts.append((_sx(d), _sy(y_val)))
        if len(pts) >= 2:
            pt_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
            lines.append(
                f'<polyline fill="none" stroke="{color}" stroke-width="2.4" points="{pt_str}"/>'
            )
        for x, y in pts:
            lines.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{color}"/>')

        # Legend entry inside dedicated 215 px right column
        ly = pad_t + 16 + idx * 24
        lx = pad_l + plot_w + 18
        lines.append(
            f'<line x1="{lx}" y1="{ly}" x2="{lx + 18}" y2="{ly}" '
            f'stroke="{color}" stroke-width="3"/>'
        )
        lines.append(
            f'<text x="{lx + 24}" y="{ly + 4}" text-anchor="start" '
            f'font-size="11.5" fill="{pal.text_primary}">'
            f"{escape(_truncate_label(series.label, 24))}</text>"
        )

    # Axis labels
    lines.append(
        f'<text x="{pad_l + plot_w / 2:.1f}" y="{height - 12}" text-anchor="middle" '
        f'font-size="11.5" fill="{pal.text_secondary}">{escape(x_label)}</text>'
    )
    lines.append(
        f'<text x="18" y="{pad_t + plot_h / 2:.1f}" text-anchor="middle" font-size="11.5" '
        f'fill="{pal.text_secondary}" transform="rotate(-90 18 {pad_t + plot_h / 2:.1f})">'
        f"{escape(y_label)}</text>"
    )
    lines.append("</svg>")
    return "\n".join(lines)


def _append_horizontal_legend(
    lines: list[str],
    items: Sequence[tuple[str, str]],
    *,
    center_x: float,
    y: float,
    text_color: str,
    spacing: float = 178.0,
) -> None:
    """Render a centered horizontal legend row cleanly separated from chart titles."""
    n = len(items)
    if n == 0:
        return
    start_x = center_x - (n * spacing) / 2.0 + 18.0
    for idx, (lbl, color) in enumerate(items):
        rx = start_x + idx * spacing
        lines.append(
            f'<rect x="{rx:.1f}" y="{y - 10:.1f}" width="12" height="12" rx="2" fill="{color}"/>'
        )
        lines.append(
            f'<text x="{rx + 18:.1f}" y="{y:.1f}" text-anchor="start" '
            f'font-size="11" fill="{text_color}">{escape(lbl)}</text>'
        )


def render_breakeven_svg(
    fixed_cost: float,
    variable_cost_full: float,
    revenue_full: float,
    bep_utilization: float | None,
    *,
    title: str,
    x_label: str,
    y_label: str,
    revenue_label: str = "Revenue",
    total_cost_label: str = "Total Cost",
    fixed_cost_label: str = "Fixed Cost",
    theme: SVGTheme | None = None,
    persian_digits: bool = False,
    width: int = 760,
    height: int = 360,
) -> str:
    """Generate a deterministic Break-Even SVG chart from 0% to 120% capacity."""
    pal = theme or SVGTheme()
    lines = _svg_open(width, height, pal, title=title)
    pad_l, pad_r, pad_t, pad_b = 88, 36, 74, 56
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    max_u = 1.2
    rev_max = max(0.0, revenue_full * max_u)
    cost_max = max(0.0, fixed_cost + variable_cost_full * max_u)
    y_min, y_max = _safe_bounds([0.0, fixed_cost, rev_max, cost_max], include_zero=True)

    def _sx(u: float) -> float:
        return pad_l + (u / max_u) * plot_w

    def _sy(v: float) -> float:
        return pad_t + (1.0 - (v - y_min) / (y_max - y_min)) * plot_h

    lines.append(
        f'<text x="{pad_l + plot_w / 2:.1f}" y="26" text-anchor="middle" font-size="15" '
        f'font-weight="700" fill="{pal.text_primary}">{escape(title)}</text>'
    )
    _append_horizontal_legend(
        lines,
        (
            (revenue_label, pal.positive),
            (total_cost_label, pal.negative),
            (fixed_cost_label, pal.warning),
        ),
        center_x=pad_l + plot_w / 2.0,
        y=50.0,
        text_color=pal.text_secondary,
        spacing=170.0,
    )

    for step in range(5):
        v = y_min + (step / 4.0) * (y_max - y_min)
        y_px = _sy(v)
        lines.append(
            f'<line x1="{pad_l}" y1="{y_px:.1f}" x2="{pad_l + plot_w}" y2="{y_px:.1f}" '
            f'stroke="{pal.grid}" stroke-dasharray="3 3"/>'
        )
        lines.append(
            f'<text x="{pad_l - 8}" y="{y_px + 4:.1f}" text-anchor="end" '
            f'font-size="11" fill="{pal.text_secondary}">'
            f"{escape(_fmt_num(v, persian_digits=persian_digits))}</text>"
        )

    for u_tick in (0.0, 0.25, 0.5, 0.75, 1.0, 1.2):
        x_px = _sx(u_tick)
        lines.append(
            f'<line x1="{x_px:.1f}" y1="{pad_t}" x2="{x_px:.1f}" y2="{pad_t + plot_h}" '
            f'stroke="{pal.grid}" stroke-width="0.8"/>'
        )
        lbl = f"{round(u_tick * 100)}%"
        if persian_digits:
            lbl = to_persian_digits(lbl)
        lines.append(
            f'<text x="{x_px:.1f}" y="{pad_t + plot_h + 18}" text-anchor="middle" '
            f'font-size="11" fill="{pal.text_secondary}">{escape(lbl)}</text>'
        )

    # Fixed cost horizontal dashed line
    yf = _sy(fixed_cost)
    lines.append(
        f'<line x1="{_sx(0):.1f}" y1="{yf:.1f}" x2="{_sx(max_u):.1f}" y2="{yf:.1f}" '
        f'stroke="{pal.warning}" stroke-width="2" stroke-dasharray="6 4"/>'
    )
    # Total cost line
    lines.append(
        f'<line x1="{_sx(0):.1f}" y1="{_sy(fixed_cost):.1f}" '
        f'x2="{_sx(max_u):.1f}" y2="{_sy(cost_max):.1f}" '
        f'stroke="{pal.negative}" stroke-width="2.6"/>'
    )
    # Revenue line
    lines.append(
        f'<line x1="{_sx(0):.1f}" y1="{_sy(0):.1f}" '
        f'x2="{_sx(max_u):.1f}" y2="{_sy(rev_max):.1f}" '
        f'stroke="{pal.positive}" stroke-width="2.8"/>'
    )

    # BEP marker
    if bep_utilization is not None and 0.0 <= bep_utilization <= max_u:
        bx = _sx(bep_utilization)
        by = _sy(revenue_full * bep_utilization)
        lines.append(
            f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx:.1f}" y2="{pad_t + plot_h}" '
            f'stroke="{pal.accent}" stroke-width="1.5" stroke-dasharray="4 3"/>'
        )
        lines.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="5" fill="{pal.accent}"/>')
        bep_txt = f"{bep_utilization * 100:.1f}%"
        if persian_digits:
            bep_txt = to_persian_digits(bep_txt)
        lines.append(
            f'<text x="{bx:.1f}" y="{max(pad_t + 14, by - 10):.1f}" text-anchor="middle" '
            f'font-size="11.5" font-weight="700" fill="{pal.accent}">{escape(bep_txt)}</text>'
        )

    lines.append(
        f'<text x="{pad_l + plot_w / 2:.1f}" y="{height - 12}" text-anchor="middle" '
        f'font-size="11.5" fill="{pal.text_secondary}">{escape(x_label)}</text>'
    )
    lines.append(
        f'<text x="18" y="{pad_t + plot_h / 2:.1f}" text-anchor="middle" font-size="11.5" '
        f'fill="{pal.text_secondary}" transform="rotate(-90 18 {pad_t + plot_h / 2:.1f})">'
        f"{escape(y_label)}</text>"
    )
    lines.append("</svg>")
    return "\n".join(lines)


def render_cashflow_payback_svg(
    period_labels: Sequence[str],
    annual_cf: Sequence[float],
    cum_undiscounted: Sequence[float],
    cum_discounted: Sequence[float],
    *,
    title: str,
    y_label: str,
    annual_label: str = "Net CF",
    cum_label: str = "Cumulative",
    disc_cum_label: str = "Discounted Cum.",
    theme: SVGTheme | None = None,
    persian_digits: bool = False,
    width: int = 780,
    height: int = 365,
) -> str:
    """Generate SVG bars + cumulative undiscounted & discounted payback curves."""
    pal = theme or SVGTheme()
    lines = _svg_open(width, height, pal, title=title)
    pad_l, pad_r, pad_t, pad_b = 88, 36, 74, 62
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    n = max(1, len(period_labels))
    y_min, y_max = _safe_bounds(
        [*annual_cf, *cum_undiscounted, *cum_discounted],
        include_zero=True,
    )

    def _sy(v: float) -> float:
        return pad_t + (1.0 - (v - y_min) / (y_max - y_min)) * plot_h

    y0 = _sy(0.0)
    lines.append(
        f'<text x="{pad_l + plot_w / 2:.1f}" y="26" text-anchor="middle" font-size="15" '
        f'font-weight="700" fill="{pal.text_primary}">{escape(title)}</text>'
    )
    _append_horizontal_legend(
        lines,
        (
            (annual_label, pal.positive),
            (cum_label, pal.accent),
            (disc_cum_label, pal.secondary_accent),
        ),
        center_x=pad_l + plot_w / 2.0,
        y=50.0,
        text_color=pal.text_secondary,
        spacing=180.0,
    )

    for step in range(5):
        v = y_min + (step / 4.0) * (y_max - y_min)
        y_px = _sy(v)
        lines.append(
            f'<line x1="{pad_l}" y1="{y_px:.1f}" x2="{pad_l + plot_w}" y2="{y_px:.1f}" '
            f'stroke="{pal.grid}" stroke-dasharray="3 3"/>'
        )
        lines.append(
            f'<text x="{pad_l - 8}" y="{y_px + 4:.1f}" text-anchor="end" '
            f'font-size="11" fill="{pal.text_secondary}">'
            f"{escape(_fmt_num(v, persian_digits=persian_digits))}</text>"
        )

    lines.append(
        f'<line x1="{pad_l}" y1="{y0:.1f}" x2="{pad_l + plot_w}" y2="{y0:.1f}" '
        f'stroke="{pal.axis}" stroke-width="1.5"/>'
    )

    slot_w = plot_w / n
    bar_w = max(6.0, min(28.0, slot_w * 0.56))
    undisc_pts: list[tuple[float, float]] = []
    disc_pts: list[tuple[float, float]] = []

    for idx in range(n):
        cx = pad_l + (idx + 0.5) * slot_w
        cf_val = annual_cf[idx] if idx < len(annual_cf) else 0.0
        y_val = _sy(cf_val)
        bar_top = min(y0, y_val)
        bar_h = max(1.0, abs(y_val - y0))
        bar_color = pal.positive if cf_val >= 0 else pal.negative
        lines.append(
            f'<rect x="{cx - bar_w / 2:.1f}" y="{bar_top:.1f}" width="{bar_w:.1f}" '
            f'height="{bar_h:.1f}" rx="2" fill="{bar_color}" opacity="0.45"/>'
        )
        if idx < len(cum_undiscounted):
            undisc_pts.append((cx, _sy(cum_undiscounted[idx])))
        if idx < len(cum_discounted):
            disc_pts.append((cx, _sy(cum_discounted[idx])))

        # Sparse or stacked 2-line tick labels so adjacent period years never overlap
        stride = max(1, n // 12)
        if idx % stride == 0 or idx == n - 1:
            p_lbl = period_labels[idx] if idx < len(period_labels) else f"P{idx + 1}"
            if persian_digits:
                p_lbl = to_persian_digits(p_lbl)
            if " (" in p_lbl and p_lbl.endswith(")"):
                code_part, yr_part = p_lbl.split(" (", 1)
                yr_clean = yr_part[:-1]
                lines.append(
                    f'<text x="{cx:.1f}" y="{pad_t + plot_h + 16}" text-anchor="middle" '
                    f'font-size="10.5" font-weight="600" fill="{pal.text_secondary}">'
                    f"{escape(code_part)}</text>"
                )
                lines.append(
                    f'<text x="{cx:.1f}" y="{pad_t + plot_h + 29}" text-anchor="middle" '
                    f'font-size="9.5" fill="{pal.text_secondary}">{escape(yr_clean)}</text>'
                )
            else:
                lines.append(
                    f'<text x="{cx:.1f}" y="{pad_t + plot_h + 18}" text-anchor="middle" '
                    f'font-size="10.5" fill="{pal.text_secondary}">{escape(p_lbl)}</text>'
                )

    if len(undisc_pts) >= 2:
        pts_u = " ".join(f"{x:.1f},{y:.1f}" for x, y in undisc_pts)
        lines.append(
            f'<polyline fill="none" stroke="{pal.accent}" stroke-width="2.5" points="{pts_u}"/>'
        )
    if len(disc_pts) >= 2:
        pts_d = " ".join(f"{x:.1f},{y:.1f}" for x, y in disc_pts)
        lines.append(
            f'<polyline fill="none" stroke="{pal.secondary_accent}" stroke-width="2.5" '
            f'stroke-dasharray="5 3" points="{pts_d}"/>'
        )

    lines.append(
        f'<text x="18" y="{pad_t + plot_h / 2:.1f}" text-anchor="middle" font-size="11.5" '
        f'fill="{pal.text_secondary}" transform="rotate(-90 18 {pad_t + plot_h / 2:.1f})">'
        f"{escape(y_label)}</text>"
    )
    lines.append("</svg>")
    return "\n".join(lines)


def render_cost_breakdown_svg(
    capex_entries: Sequence[BreakdownEntry],
    opex_entries: Sequence[BreakdownEntry],
    *,
    title: str,
    capex_title: str,
    opex_title: str,
    theme: SVGTheme | None = None,
    persian_digits: bool = False,
    width: int = 800,
    height: int | None = None,
) -> str:
    """Generate a side-by-side CapEx and OpEx proportional bar breakdown SVG."""
    pal = theme or SVGTheme()
    clean_cap = [e for e in capex_entries if e.value > 0][:6]
    clean_opx = [e for e in opex_entries if e.value > 0][:6]
    max_rows = max(len(clean_cap), len(clean_opx), 1)
    computed_h = height if height is not None else max(320, 92 + max_rows * 44)
    lines = _svg_open(width, computed_h, pal, title=title)

    lines.append(
        f'<text x="{width / 2:.1f}" y="28" text-anchor="middle" font-size="15" '
        f'font-weight="700" fill="{pal.text_primary}">{escape(title)}</text>'
    )

    def _draw_group(
        clean: Sequence[BreakdownEntry],
        section_title: str,
        x0: int,
        panel_w: int,
        color_offset: int,
    ) -> None:
        lines.append(
            f'<text x="{x0}" y="58" text-anchor="start" font-size="13" font-weight="700" '
            f'fill="{pal.text_primary}">{escape(section_title)}</text>'
        )
        total = sum(e.value for e in clean)
        if total <= 0:
            total = 1.0
        bar_max_w = max(80, panel_w - 148)
        for idx, entry in enumerate(clean):
            y = 78 + idx * 44
            share = entry.value / total
            w = max(4.0, share * bar_max_w)
            color = pal.palette[(idx + color_offset) % len(pal.palette)]
            pct_str = f"{share * 100:.1f}%"
            val_str = _fmt_num(entry.value, persian_digits=persian_digits)
            if persian_digits:
                pct_str = to_persian_digits(pct_str)
            lines.append(
                f'<text x="{x0}" y="{y + 12}" text-anchor="start" font-size="11.5" '
                f'fill="{pal.text_primary}">{escape(_truncate_label(entry.label, 36))}</text>'
            )
            lines.append(
                f'<rect x="{x0}" y="{y + 18}" width="{bar_max_w}" height="10" '
                f'rx="4" fill="{pal.grid}" opacity="0.45"/>'
            )
            lines.append(
                f'<rect x="{x0}" y="{y + 18}" width="{w:.1f}" height="10" rx="4" fill="{color}"/>'
            )
            lines.append(
                f'<text x="{x0 + bar_max_w + 10}" y="{y + 27}" text-anchor="start" '
                f'font-size="10.5" fill="{pal.text_secondary}">'
                f"{escape(f'{val_str} ({pct_str})')}</text>"
            )

    half_w = (width - 76) // 2
    _draw_group(clean_cap, capex_title, 26, half_w, 0)
    _draw_group(clean_opx, opex_title, 50 + half_w, half_w, 3)
    lines.append("</svg>")
    return "\n".join(lines)
