"""In-memory `ProjectRepository` adapter for deterministic unit testing."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from core.domain import Project
from core.storage.base import ProjectRepository, ProjectSummary, SnapshotRecord, StorageError
from core.templates import TemplateDefinition


class MemoryRepository(ProjectRepository):
    """Thread-local in-memory repository storing deep copies of projects/templates/snapshots."""

    def __init__(self) -> None:
        self._projects: dict[str, Project] = {}
        self._templates: dict[str, TemplateDefinition] = {}
        self._snapshots: dict[str, SnapshotRecord] = {}

    async def list_projects(self) -> list[ProjectSummary]:
        summaries = [
            ProjectSummary(
                id=p.id,
                name=p.name.model_copy(),
                sector_id=p.sector_id,
                mode=p.mode,
                updated_at=p.updated_at,
            )
            for p in self._projects.values()
        ]
        summaries.sort(key=lambda item: item.updated_at, reverse=True)
        return summaries

    async def get(self, project_id: str) -> Project:
        project = self._projects.get(project_id)
        if project is None:
            raise StorageError(f"Project not found: {project_id}", code="not_found")
        return project.model_copy(deep=True)

    async def save(self, project: Project) -> Project:
        stored = project.model_copy(deep=True)
        stored.touch()
        self._projects[stored.id] = stored
        return stored.model_copy(deep=True)

    async def delete(self, project_id: str) -> None:
        self._projects.pop(project_id, None)
        for snap_id in [
            sid for sid, snap in self._snapshots.items() if snap.project_id == project_id
        ]:
            self._snapshots.pop(snap_id, None)

    async def list_templates(self) -> list[TemplateDefinition]:
        return [tpl.model_copy(deep=True) for tpl in self._templates.values()]

    async def get_template(self, template_id: str) -> TemplateDefinition:
        template = self._templates.get(template_id)
        if template is None:
            raise StorageError(f"Template not found: {template_id}", code="not_found")
        return template.model_copy(deep=True)

    async def save_template(self, template: TemplateDefinition) -> TemplateDefinition:
        stored = template.model_copy(update={"is_builtin": False}, deep=True)
        self._templates[stored.id] = stored
        return stored.model_copy(deep=True)

    async def delete_template(self, template_id: str) -> None:
        self._templates.pop(template_id, None)

    async def list_snapshots(self, project_id: str) -> list[SnapshotRecord]:
        records = [
            snap.model_copy(deep=True)
            for snap in self._snapshots.values()
            if snap.project_id == project_id
        ]
        records.sort(key=lambda item: item.created_at, reverse=True)
        return records

    async def save_snapshot(self, project: Project, *, label: str = "") -> SnapshotRecord:
        record = SnapshotRecord(
            id=uuid4().hex,
            project_id=project.id,
            label=label,
            created_at=datetime.now(UTC).isoformat(),
            project=project.model_copy(deep=True),
        )
        self._snapshots[record.id] = record
        return record.model_copy(deep=True)

    async def delete_snapshot(self, snapshot_id: str) -> None:
        self._snapshots.pop(snapshot_id, None)
