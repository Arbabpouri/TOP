"""Repository interface and typed storage records/errors."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Literal

from pydantic import Field

from core.domain import BilingualText, DomainModel, Project, ProjectMode
from core.templates import TemplateDefinition

StorageErrorCode = Literal[
    "not_found",
    "invalid_data",
    "quota_exceeded",
    "private_mode",
    "unavailable",
    "io_error",
]


class StorageError(Exception):
    """Typed storage failure raised across all repository adapters."""

    def __init__(self, message: str, *, code: StorageErrorCode = "io_error") -> None:
        super().__init__(message)
        self.code = code


class ProjectSummary(DomainModel):
    """Lightweight project listing metadata."""

    id: str
    name: BilingualText
    sector_id: str
    mode: ProjectMode
    updated_at: str


class SnapshotRecord(DomainModel):
    """Point-in-time saved snapshot of a `Project`."""

    id: str
    project_id: str
    label: str = ""
    created_at: str
    project: Project = Field(...)


class ProjectRepository(ABC):
    """Abstract storage contract shared across IndexedDB, SQLite, and memory adapters."""

    @abstractmethod
    async def list_projects(self) -> list[ProjectSummary]:
        """List all stored projects ordered by `updated_at` descending."""

    @abstractmethod
    async def get(self, project_id: str) -> Project:
        """Load a stored project by ID or raise `StorageError(code='not_found')`."""

    @abstractmethod
    async def save(self, project: Project) -> Project:
        """Persist a project and return the saved copy."""

    @abstractmethod
    async def delete(self, project_id: str) -> None:
        """Delete a project (and its snapshots); no-op or error handled cleanly."""

    @abstractmethod
    async def list_templates(self) -> list[TemplateDefinition]:
        """List all user-saved custom templates."""

    @abstractmethod
    async def get_template(self, template_id: str) -> TemplateDefinition:
        """Load a custom template by ID or raise `StorageError(code='not_found')`."""

    @abstractmethod
    async def save_template(self, template: TemplateDefinition) -> TemplateDefinition:
        """Persist a custom template."""

    @abstractmethod
    async def delete_template(self, template_id: str) -> None:
        """Delete a custom template by ID."""

    @abstractmethod
    async def list_snapshots(self, project_id: str) -> list[SnapshotRecord]:
        """List snapshots belonging to `project_id` ordered newest first."""

    @abstractmethod
    async def save_snapshot(self, project: Project, *, label: str = "") -> SnapshotRecord:
        """Create and store a point-in-time snapshot of `project`."""

    @abstractmethod
    async def delete_snapshot(self, snapshot_id: str) -> None:
        """Delete a stored snapshot by ID."""
