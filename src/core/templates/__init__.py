"""Built-in sector templates and custom template registry."""

from core.templates.registry import (
    BUILTIN_TEMPLATE_IDS,
    TemplateDefaults,
    TemplateDefinition,
    TemplateRegistry,
    load_template_schema,
)

__all__ = [
    "BUILTIN_TEMPLATE_IDS",
    "TemplateDefaults",
    "TemplateDefinition",
    "TemplateRegistry",
    "load_template_schema",
]
