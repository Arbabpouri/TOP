"""Tests for storage repository parity, IndexedDB isolation, and `.cmf.json` serialization."""

from __future__ import annotations

import asyncio
import base64
import io
from collections.abc import Callable
from pathlib import Path
from typing import Any

import openpyxl
import pytest

from core.demo import list_demo_projects, load_demo_project
from core.domain import BilingualText, Project
from core.engine import run_financial_engine
from core.export import (
    export_project_to_excel_bytes,
    generate_html_report,
    generate_summary_pdf_bytes,
)
from core.storage import (
    IndexedDBRepository,
    MemoryRepository,
    ProjectRepository,
    SerializationError,
    SQLiteRepository,
    StorageError,
    deserialize_project,
    deserialize_template,
    get_repository,
    register_project_migration,
    serialize_project,
    serialize_template,
)
from core.templates import TemplateDefinition, TemplateRegistry


class _FakeError(Exception):
    def __init__(self, name: str, message: str) -> None:
        super().__init__(message)
        self.name = name
        self.message = message


class _FakeRequest:
    def __init__(self, runner: Callable[[], Any]) -> None:
        self._runner = runner
        self.onsuccess: Callable[[Any], None] | None = None
        self.onerror: Callable[[Any], None] | None = None
        self.onupgradeneeded: Callable[[Any], None] | None = None
        self.result: Any = None
        self.error: Any = None
        loop = asyncio.get_running_loop()
        loop.call_soon(self._execute)

    def _execute(self) -> None:
        try:
            if self.onupgradeneeded is not None:
                db = self._runner()
                self.result = db
                self.onupgradeneeded(_FakeEvent(self))
                if self.onsuccess is not None:
                    self.onsuccess(_FakeEvent(self))
                return
            self.result = self._runner()
            if self.onsuccess is not None:
                self.onsuccess(_FakeEvent(self))
        except Exception as exc:
            self.error = exc
            if self.onerror is not None:
                self.onerror(_FakeEvent(self))


class _FakeEvent:
    def __init__(self, target: Any) -> None:
        self.target = target


class _FakeStoreNames:
    def __init__(self, stores: dict[str, dict[str, dict[str, Any]]]) -> None:
        self._stores = stores

    def contains(self, name: str) -> bool:
        return name in self._stores


class _FakeObjectStore:
    def __init__(self, data: dict[str, dict[str, Any]], forced_error: Exception | None) -> None:
        self._data = data
        self._forced_error = forced_error

    def _check_err(self) -> None:
        if self._forced_error is not None:
            raise self._forced_error

    def getAll(self) -> _FakeRequest:
        return _FakeRequest(lambda: (self._check_err(), list(self._data.values()))[1])

    def get(self, key: str) -> _FakeRequest:
        return _FakeRequest(lambda: (self._check_err(), self._data.get(key))[1])

    def put(self, record: dict[str, Any]) -> _FakeRequest:
        def _do() -> str:
            self._check_err()
            key = str(record["id"])
            self._data[key] = dict(record)
            return key

        return _FakeRequest(_do)

    def delete(self, key: str) -> _FakeRequest:
        def _do() -> None:
            self._check_err()
            self._data.pop(key, None)

        return _FakeRequest(_do)


class _FakeTransaction:
    def __init__(self, db: _FakeDB) -> None:
        self._db = db

    def objectStore(self, name: str) -> _FakeObjectStore:
        return _FakeObjectStore(self._db.stores[name], self._db.forced_error)


class _FakeDB:
    def __init__(self, forced_error: Exception | None = None) -> None:
        self.stores: dict[str, dict[str, dict[str, Any]]] = {}
        self.objectStoreNames = _FakeStoreNames(self.stores)
        self.forced_error = forced_error

    def createObjectStore(self, name: str, **_kwargs: Any) -> None:
        self.stores.setdefault(name, {})

    def transaction(self, _store_name: str, _mode: str) -> _FakeTransaction:
        return _FakeTransaction(self)

    def close(self) -> None:
        pass


class _FakeIDBFactory:
    def __init__(
        self, *, open_error: Exception | None = None, forced_error: Exception | None = None
    ) -> None:
        self._dbs: dict[str, _FakeDB] = {}
        self._open_error = open_error
        self._forced_error = forced_error

    def open(self, name: str, _version: int) -> _FakeRequest:
        if self._open_error is not None:
            raise self._open_error

        def _get_or_create() -> _FakeDB:
            db = self._dbs.get(name)
            if db is None:
                db = _FakeDB(forced_error=self._forced_error)
                self._dbs[name] = db
            else:
                db.forced_error = self._forced_error
            return db

        return _FakeRequest(_get_or_create)


class _FakeJSModule:
    def __init__(
        self, *, open_error: Exception | None = None, forced_error: Exception | None = None
    ) -> None:
        self.indexedDB = _FakeIDBFactory(open_error=open_error, forced_error=forced_error)


def _make_repo(adapter: str, tmp_path: Path) -> ProjectRepository:
    if adapter == "memory":
        return MemoryRepository()
    if adapter == "sqlite":
        return SQLiteRepository(db_path=tmp_path / "top.db")
    if adapter == "indexeddb":
        return IndexedDBRepository(js_module=_FakeJSModule())
    raise AssertionError(f"Unknown adapter: {adapter}")


@pytest.mark.parametrize("adapter", ["memory", "sqlite", "indexeddb"])
def test_repository_contract_parity(adapter: str, tmp_path: Path) -> None:
    async def _run() -> None:
        repo = _make_repo(adapter, tmp_path)
        registry = TemplateRegistry()

        project_a = registry.instantiate_project(
            "industrial",
            name=BilingualText(en="Steel Mill A", fa="فولاد الف"),
        )
        project_b = registry.instantiate_project(
            "tech_saas",
            name=BilingualText(en="SaaS Platform B", fa="پلتفرم ب"),
        )

        saved_a = await repo.save(project_a)
        saved_b = await repo.save(project_b)

        loaded_a = await repo.get(saved_a.id)
        assert loaded_a.name.en == "Steel Mill A"
        assert loaded_a.capex == saved_a.capex

        summaries = await repo.list_projects()
        assert {s.id for s in summaries} == {saved_a.id, saved_b.id}

        snap = await repo.save_snapshot(loaded_a, label="Before sensitivity")
        snaps = await repo.list_snapshots(saved_a.id)
        assert len(snaps) == 1
        assert snaps[0].id == snap.id
        assert snaps[0].label == "Before sensitivity"

        await repo.delete_snapshot(snap.id)
        assert await repo.list_snapshots(saved_a.id) == []

        await repo.save_snapshot(loaded_a, label="To cascade delete")
        await repo.delete(saved_a.id)
        with pytest.raises(StorageError) as exc_info:
            await repo.get(saved_a.id)
        assert exc_info.value.code == "not_found"
        assert await repo.list_snapshots(saved_a.id) == []

        custom_tpl = TemplateDefinition.from_project(
            saved_b,
            template_id="custom_saas_v2",
            name=BilingualText(en="Custom SaaS", fa="سفارشی"),
        )
        await repo.save_template(custom_tpl)
        loaded_tpl = await repo.get_template("custom_saas_v2")
        assert loaded_tpl.is_builtin is False
        assert len(await repo.list_templates()) == 1

        await repo.delete_template("custom_saas_v2")
        with pytest.raises(StorageError) as tpl_err:
            await repo.get_template("custom_saas_v2")
        assert tpl_err.value.code == "not_found"

    asyncio.run(_run())


def test_indexeddb_isolated_without_browser_and_error_classification() -> None:
    repo_no_browser = IndexedDBRepository()

    async def _run_no_browser() -> None:
        with pytest.raises(StorageError) as exc_info:
            await repo_no_browser.list_projects()
        assert exc_info.value.code == "unavailable"

    asyncio.run(_run_no_browser())

    repo_quota = IndexedDBRepository(
        js_module=_FakeJSModule(forced_error=_FakeError("QuotaExceededError", "Disk full"))
    )

    async def _run_quota() -> None:
        with pytest.raises(StorageError) as exc_info:
            await repo_quota.save(Project())
        assert exc_info.value.code == "quota_exceeded"

    asyncio.run(_run_quota())

    repo_private = IndexedDBRepository(
        js_module=_FakeJSModule(open_error=_FakeError("SecurityError", "Blocked in private mode"))
    )

    async def _run_private() -> None:
        with pytest.raises(StorageError) as exc_info:
            await repo_private.list_projects()
        assert exc_info.value.code == "private_mode"

    asyncio.run(_run_private())


def test_repository_factory(tmp_path: Path) -> None:
    assert isinstance(get_repository("memory"), MemoryRepository)
    assert isinstance(get_repository("sqlite", db_path=tmp_path / "f.db"), SQLiteRepository)
    assert isinstance(get_repository("web"), IndexedDBRepository)
    assert isinstance(get_repository("auto", is_web=True), IndexedDBRepository)
    assert isinstance(
        get_repository("auto", is_web=False, db_path=tmp_path / "auto.db"),
        SQLiteRepository,
    )


def test_serializer_round_trip_and_invalid_inputs() -> None:
    registry = TemplateRegistry()
    project = registry.instantiate_project("agriculture", mode="expansion")
    raw_project = serialize_project(project)
    restored_project = deserialize_project(raw_project)
    assert restored_project == project

    tpl = registry.get("tourism")
    raw_tpl = serialize_template(tpl)
    restored_tpl = deserialize_template(raw_tpl)
    assert restored_tpl == tpl

    with pytest.raises(SerializationError):
        deserialize_project("{not json")

    with pytest.raises(SerializationError):
        deserialize_project("[]")

    with pytest.raises(SerializationError):
        deserialize_project({"schema_version": 999, "id": "future"})

    with pytest.raises(SerializationError):
        deserialize_project({"schema_version": 1, "horizon": {"production_periods": 99}})

    with pytest.raises(SerializationError):
        deserialize_template({"schema_version": 1, "id": "INVALID ID"})


def test_serializer_migration_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    migrations: dict[int, Any] = {}
    monkeypatch.setattr("core.storage.serializer._PROJECT_MIGRATIONS", migrations)
    register_project_migration(
        1,
        lambda payload: {
            **payload,
            "description": {"en": "Migrated v1->v2", "fa": "مهاجرت‌شده"},
        },
    )
    project = TemplateRegistry().instantiate_project("blank_custom")
    v1_dict = project.model_dump()
    v1_dict["schema_version"] = 1

    from core.storage.serializer import _apply_migrations

    migrated = _apply_migrations(v1_dict, migrations, target_version=2)
    assert migrated["schema_version"] == 2
    assert migrated["description"]["en"] == "Migrated v1->v2"
    validated = Project.model_validate(migrated)
    assert validated.schema_version == 2


def test_excel_exporter_opens_matches_engine_values_and_supports_rtl() -> None:
    project = load_demo_project("demo_industrial")
    results = run_financial_engine(project, include_economic=True)

    xlsx_en = export_project_to_excel_bytes(project, results, language="en")
    wb_en = openpyxl.load_workbook(io.BytesIO(xlsx_en))
    assert "Summary & KPIs" in wb_en.sheetnames
    assert "Assumptions & Inputs" in wb_en.sheetnames
    assert "1. Total Investment" in wb_en.sheetnames
    assert "10. Balance Sheet" in wb_en.sheetnames
    assert "11. Ratios & BEP" in wb_en.sheetnames
    assert "12. Economic ENPV" in wb_en.sheetnames

    summary_ws = wb_en["Summary & KPIs"]
    assert summary_ws.views.sheetView[0].rightToLeft is False
    # Locate NPV row cleanly and verify value matches engine scaled by thousands
    npv_rows = [
        r
        for r in range(2, summary_ws.max_row + 1)
        if summary_ws.cell(r, 1).value == "NPV (Total Investment)"
    ]
    assert npv_rows
    assert summary_ws.cell(npv_rows[0], 2).value == pytest.approx(
        results.kpis.npv_total_investment / 1_000.0
    )

    dcf_ws = wb_en["8. DCF Total Inv"]
    net_cf_sched = results.schedules["dcf_total_investment"]
    net_cf_row_engine = next(r for r in net_cf_sched.rows if r.key == "net_cash_flow")
    ws_row = next(
        r
        for r in range(2, dcf_ws.max_row + 1)
        if str(dcf_ws.cell(r, 1).value).strip() == net_cf_row_engine.label.en
    )
    assert dcf_ws.cell(ws_row, 2).value == pytest.approx(net_cf_row_engine.values[0] / 1_000.0)

    xlsx_fa = export_project_to_excel_bytes(
        project,
        results,
        language="fa",
        calendar="jalali",
        persian_digits=True,
    )
    wb_fa = openpyxl.load_workbook(io.BytesIO(xlsx_fa))
    assert "خلاصه و شاخص‌ها" in wb_fa.sheetnames  # noqa: RUF001
    for sheet_name in wb_fa.sheetnames:
        assert wb_fa[sheet_name].views.sheetView[0].rightToLeft is True


def test_html_and_pdf_reports_contain_key_sections_and_svgs() -> None:
    project = load_demo_project("demo_tech_saas")
    results = run_financial_engine(project, include_economic=True)

    html_en = generate_html_report(project, results, language="en")
    assert html_en.startswith("<!DOCTYPE html>")
    assert 'dir="ltr"' in html_en
    assert "@media print" in html_en
    assert "<svg" in html_en
    assert "Vazirmatn" in html_en
    assert "Switching Values" in html_en
    assert "Balance Sheet" in html_en

    html_fa = generate_html_report(
        project,
        results,
        language="fa",
        calendar="jalali",
        persian_digits=True,
    )
    assert 'dir="rtl"' in html_fa
    assert "<svg" in html_fa
    assert project.name.fa in html_fa
    assert " yrs<" not in html_fa
    assert ">N/A<" not in html_fa

    from core.export.html_pdf_reporter import _resolve_logo_path

    resolved_logo = _resolve_logo_path("top_mark.png")
    assert resolved_logo is not None and resolved_logo.is_file()

    pdf_bytes = generate_summary_pdf_bytes(project, results, language="en")
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1_000


def test_verified_demo_projects_balance_and_match_kpis() -> None:
    specs = list_demo_projects()
    assert [s.id for s in specs] == ["demo_industrial", "demo_tech_saas", "demo_agriculture"]

    for spec in specs:
        proj = load_demo_project(spec.id)
        res = run_financial_engine(proj, include_economic=True)
        assert res.balance_verified is True
        assert res.max_balance_variance < 1e-6
        assert res.warnings == []
        assert res.kpis.npv_total_investment > 0
        assert res.kpis.irr_total_investment.converged is True
        assert res.kpis.irr_total_investment.value is not None
        assert res.kpis.irr_total_investment.value > proj.discounting.discount_rate_total_inv
        assert res.kpis.min_dscr is not None and res.kpis.min_dscr > 1.5
        assert (
            res.kpis.break_even_utilization_avg is not None
            and 0.1 < res.kpis.break_even_utilization_avg < 0.75
        )


def test_pyodide_blob_download_helper() -> None:
    from ui.utils import trigger_browser_blob_download

    clicked: list[str] = []

    class _Anchor:
        def __init__(self) -> None:
            self.href = ""
            self.download = ""
            self.style = type("S", (), {"display": ""})()

        def click(self) -> None:
            clicked.append(f"{self.download}:{self.href}")

    class _FakeDoc:
        def __init__(self) -> None:
            self.appended: list[Any] = []
            self.body = self

        def createElement(self, _tag: str) -> _Anchor:
            return _Anchor()

        def appendChild(self, el: Any) -> None:
            self.appended.append(el)

        def removeChild(self, _el: Any) -> None:
            pass

    class _FakeJS:
        document = _FakeDoc()

        class URL:
            @staticmethod
            def createObjectURL(_blob: Any) -> str:
                return "blob:top-test-1"

            @staticmethod
            def revokeObjectURL(_url: str) -> None:
                pass

        class Blob:
            @staticmethod
            def new(parts: Any, _opts: Any) -> tuple[Any, ...]:
                return tuple(parts)

        class Object:
            @staticmethod
            def fromEntries(pairs: Any) -> dict[Any, Any]:
                return dict(pairs)

        class Uint8Array:
            @staticmethod
            def new(size: int) -> bytearray:
                return bytearray(size)

        @staticmethod
        def atob(s: str) -> str:
            return base64.b64decode(s).decode("latin1")

    ok = trigger_browser_blob_download(
        "test.xlsx",
        b"PK\x03\x04",
        "application/octet-stream",
        js_module=_FakeJS,
    )
    assert ok is True
    assert clicked == ["test.xlsx:blob:top-test-1"]
