"""Pure-Python chart, Excel workbook, HTML report, and PDF summary generators."""

from core.export.excel_exporter import export_project_to_excel_bytes
from core.export.html_pdf_reporter import (
    generate_html_report,
    generate_html_report_bytes,
    generate_summary_pdf_bytes,
)
from core.export.svg_charts import (
    BreakdownEntry,
    SpiderSeries,
    SVGTheme,
    render_breakeven_svg,
    render_cashflow_payback_svg,
    render_cost_breakdown_svg,
    render_spider_svg,
)

__all__ = [
    "BreakdownEntry",
    "SVGTheme",
    "SpiderSeries",
    "export_project_to_excel_bytes",
    "generate_html_report",
    "generate_html_report_bytes",
    "generate_summary_pdf_bytes",
    "render_breakeven_svg",
    "render_cashflow_payback_svg",
    "render_cost_breakdown_svg",
    "render_spider_svg",
]
