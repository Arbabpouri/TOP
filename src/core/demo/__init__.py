"""Verified UNIDO COMFAR III demo feasibility studies (Industrial, Tech SaaS, Agriculture)."""

from core.demo.demos import (
    DEMO_CATALOG,
    DemoProjectSpec,
    build_agriculture_demo,
    build_industrial_demo,
    build_tech_saas_demo,
    list_demo_projects,
    load_demo_project,
)

__all__ = [
    "DEMO_CATALOG",
    "DemoProjectSpec",
    "build_agriculture_demo",
    "build_industrial_demo",
    "build_tech_saas_demo",
    "list_demo_projects",
    "load_demo_project",
]
