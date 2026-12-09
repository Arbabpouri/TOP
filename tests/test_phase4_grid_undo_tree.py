"""Pure-logic tests for Phase 4 row tools, TSV parser, UndoManager, tree CRUD, and AppState."""

from __future__ import annotations

import pytest

from core.domain import (
    BilingualText,
    CapExItem,
    DirectDriver,
    Project,
    RevenueItem,
    TreeNode,
    collect_node_ids,
)
from core.templates import TemplateRegistry
from ui.state import (
    AppState,
    UndoManager,
    add_tree_node,
    apply_growth,
    clear_series,
    compute_module_statuses,
    delete_tree_node,
    duplicate_tree_node,
    fill_production_only,
    fill_right,
    find_tree_node,
    format_tsv_rows,
    interpolate_series,
    parse_tsv_matrix,
    rename_tree_node,
    reorder_tree_node,
    scale_series,
    slugify_node_id,
    toggle_tree_node,
)


def _sample_project(name_en: str = "Initial") -> Project:
    registry = TemplateRegistry()
    return registry.instantiate_project(
        "industrial",
        name=BilingualText(en=name_en, fa=name_en),
    )


def test_undo_manager_record_undo_redo_and_max_history() -> None:
    mgr = UndoManager(max_history=3)
    p0 = _sample_project("P0")
    assert not mgr.can_undo
    assert not mgr.can_redo
    assert mgr.undo(p0) is None

    p1 = _sample_project("P1")
    p2 = _sample_project("P2")
    p3 = _sample_project("P3")
    p4 = _sample_project("P4")

    mgr.record(p0)
    mgr.record(p1)
    mgr.record(p2)
    mgr.record(p3)  # p0 evicted because max_history=3
    assert mgr.can_undo

    undone1 = mgr.undo(p4)
    assert undone1 is not None
    assert undone1.name.en == "P3"
    assert mgr.can_redo

    undone2 = mgr.undo(undone1)
    assert undone2 is not None
    assert undone2.name.en == "P2"

    undone3 = mgr.undo(undone2)
    assert undone3 is not None
    assert undone3.name.en == "P1"
    assert not mgr.can_undo

    redone = mgr.redo(undone3)
    assert redone is not None
    assert redone.name.en == "P2"

    # Recording a new edit clears redo stack
    mgr.record(redone)
    assert not mgr.can_redo

    mgr.clear()
    assert not mgr.can_undo
    assert not mgr.can_redo


def test_row_tools_transform_series_accurately() -> None:
    base = [100.0, 10.0, 20.0, 40.0, 0.0]

    assert fill_right(base, start_index=1) == [100.0, 10.0, 10.0, 10.0, 10.0]
    assert fill_right(base, start_index=9) == base

    assert fill_production_only(base, n_construction=2) == [0.0, 0.0, 20.0, 20.0, 20.0]
    assert fill_production_only(base, n_construction=2, fill_value=50.0) == [
        0.0,
        0.0,
        50.0,
        50.0,
        50.0,
    ]

    grown = apply_growth([100.0, 0.0, 0.0, 0.0], start_index=0, growth_rate=0.10)
    assert grown == pytest.approx([100.0, 110.0, 121.0, 133.1])

    interp = interpolate_series([10.0, 99.0, 99.0, 40.0])
    assert interp == pytest.approx([10.0, 20.0, 30.0, 40.0])

    assert scale_series([10.0, -5.0, 0.0], 2.5) == pytest.approx([25.0, -12.5, 0.0])
    assert clear_series(4) == [0.0, 0.0, 0.0, 0.0]
    assert clear_series(0) == []


def test_tsv_parser_and_formatter_support_persian_and_arabic_digits() -> None:
    raw = "۱٬۲۰۰.۵\t-۳۰۰\t\n١٠٠٠\t2500.25\t۰٫۵"  # noqa: RUF001
    matrix = parse_tsv_matrix(raw)
    assert matrix == [
        pytest.approx([1200.5, -300.0, 0.0]),
        pytest.approx([1000.0, 2500.25, 0.5]),
    ]

    tsv_en = format_tsv_rows([[12.5, -3.0]], decimals=1, persian_digits=False)
    assert tsv_en == "12.5\t-3.0"

    tsv_fa = format_tsv_rows([[12.5, -3.0]], decimals=1, persian_digits=True)
    assert tsv_fa == "۱۲.۵\t-۳.۰"  # noqa: RUF001


def test_tree_crud_helpers_and_slugify() -> None:
    existing = {"capex_root", "machinery", "machinery_2"}
    assert slugify_node_id("Machinery & Tools", existing) == "machinery_tools"
    assert slugify_node_id("Machinery", existing) == "machinery_3"
    assert slugify_node_id("123 !!", existing, prefix="item") == "item_123"

    tree = [
        TreeNode(
            id="grp_a",
            label=BilingualText(en="Group A", fa="گروه الف"),
            group="capex",
            children=[
                TreeNode(
                    id="item_1",
                    label=BilingualText(en="Item 1", fa="قلم ۱"),  # noqa: RUF001
                    group="capex",
                    driver=DirectDriver(values={1: 100.0}),
                )
            ],
        )
    ]

    leaf = TreeNode(
        id="item_2",
        label=BilingualText(en="Item 2", fa="قلم ۲"),
        group="capex",
        driver=DirectDriver(values={1: 50.0}),
    )
    tree2 = add_tree_node(tree, parent_id="grp_a", node=leaf)
    assert [n.id for n in tree2[0].children] == ["item_1", "item_2"]

    with pytest.raises(ValueError, match="Cannot add child under leaf"):
        add_tree_node(tree2, parent_id="item_1", node=leaf)

    tree3 = reorder_tree_node(tree2, "item_2", -1)
    assert [n.id for n in tree3[0].children] == ["item_2", "item_1"]

    tree4 = rename_tree_node(tree3, "item_2", BilingualText(en="Renamed", fa="تغییرنام"))
    renamed_node = find_tree_node(tree4, "item_2")
    assert renamed_node is not None
    assert renamed_node.label.en == "Renamed"

    tree5, dup_id = duplicate_tree_node(tree4, "item_2")
    assert dup_id == "item_2_copy"
    assert dup_id in collect_node_ids(tree5)

    tree6 = toggle_tree_node(tree5, dup_id)
    dup_node = find_tree_node(tree6, dup_id)
    assert dup_node is not None
    assert dup_node.enabled is False

    tree7 = delete_tree_node(tree6, dup_id)
    assert dup_id not in collect_node_ids(tree7)


def test_app_state_mutate_undo_tree_sync_and_custom_template() -> None:
    state = AppState()
    initial_name = state.project.name.en

    state.mutate_project(
        lambda proj: setattr(proj.name, "en", "Edited Project") or proj,
        label="rename_project",
    )
    assert state.project.name.en == "Edited Project"
    assert state.dirty is True
    assert state.undo.can_undo

    assert state.perform_undo() is True
    assert state.project.name.en == initial_name
    assert state.perform_redo() is True
    assert state.project.name.en == "Edited Project"

    # Create project from template with expansion mode
    expanded = state.create_project_from_template(
        "industrial",
        mode="expansion",
        name=BilingualText(en="Expansion Plant", fa="طرح توسعه"),
    )
    assert expanded.mode == "expansion"
    assert expanded.name.en == "Expansion Plant"

    # Analytical tree CRUD stays in sync with CapEx / Revenue / OpEx lists
    state.selected_node_id = "capex"
    capex_id = state.add_analytical_node(
        parent_id=None,
        label=BilingualText(en="Solar Array", fa="نیروگاه خورشیدی"),
        group="capex",
        is_group=False,
        driver=DirectDriver(values={1: 250.0}),
    )
    assert any(item.id == capex_id for item in state.project.capex)
    assert capex_id in collect_node_ids(state.project.tree)

    state.rename_analytical_node(capex_id, BilingualText(en="Solar PV", fa="خورشیدی"))
    capex_item = next(item for item in state.project.capex if item.id == capex_id)
    assert isinstance(capex_item, CapExItem)
    assert capex_item.label.en == "Solar PV"

    dup_capex = state.duplicate_analytical_node(capex_id)
    assert dup_capex is not None
    assert any(item.id == dup_capex for item in state.project.capex)

    state.toggle_analytical_node(dup_capex)
    assert next(i for i in state.project.capex if i.id == dup_capex).enabled is False

    state.delete_analytical_node(dup_capex)
    assert all(item.id != dup_capex for item in state.project.capex)

    # Sales node stays synced too
    sales_id = state.add_analytical_node(
        parent_id=None,
        label=BilingualText(en="Byproduct", fa="محصول فرعی"),
        group="revenue",
        is_group=False,
        driver=DirectDriver(values={3: 100.0}),
    )
    assert any(
        isinstance(item, RevenueItem) and item.id == sales_id for item in state.project.revenues
    )

    # Custom template creation and status map
    custom_tpl = state.build_custom_template_from_project(
        template_id="my_plant_tpl",
        name=BilingualText(en="My Plant Template", fa="الگوی کارخانه من"),
        description=BilingualText(en="Saved from state", fa="ذخیره از وضعیت"),
    )
    assert custom_tpl.id in {tpl.id for tpl in state.template_registry.list_templates()}
    statuses = compute_module_statuses(state.project)
    assert statuses["capex"] == "populated"
    assert statuses["sales"] == "populated"
