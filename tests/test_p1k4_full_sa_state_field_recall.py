from __future__ import annotations

from memory.store import MemoryStore


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=4,
        predict_top_k=6,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=64,
        candidate_limit=32,
        scoring_candidate_limit=32,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=64,
    )


def _item(label: str, *, real: float = 1.0, virtual: float = 0.0, family: str | None = None, source_type: str | None = None) -> dict:
    if family is None:
        if label.startswith("action::"):
            family = "action"
        elif label.startswith("feeling::"):
            family = "cognitive_feeling"
        else:
            family = "text"
    if source_type is None:
        if label.startswith("action::"):
            source_type = "action_selection"
        elif label.startswith("feeling::"):
            source_type = "cognitive_feeling"
        else:
            source_type = "external_text"
    return {
        "sa_label": str(label),
        "display_text": str(label).split("::")[-1],
        "family": family,
        "source_type": source_type,
        "real_energy": float(real),
        "virtual_energy": float(virtual),
        "cognitive_pressure": float(real - virtual),
    }


def _write(memory: MemoryStore, tick: int, labels: list[str], source_text: str) -> dict:
    return memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=[_item(label) for label in labels],
        focus_labels=[],
        source_text=source_text,
    )


def test_state_field_contains_action_and_feeling_while_anchor_keeps_external_items() -> None:
    memory = _memory()
    snapshot = _write(
        memory,
        0,
        ["text::needle", "scene::clinic", "feeling::pressure", "action::avoid"],
        "needle pressure avoid state",
    )

    state_labels = {item["sa_label"] for item in snapshot["state_field_items"]}
    anchor_labels = {item["sa_label"] for item in snapshot["anchor_items"]}

    assert {"text::needle", "scene::clinic", "feeling::pressure", "action::avoid"}.issubset(state_labels)
    assert {"text::needle", "scene::clinic"}.issubset(anchor_labels)
    assert snapshot["core_items"] == snapshot["anchor_items"]


def test_action_and_feeling_query_can_drive_b_recall_as_first_class_sa() -> None:
    memory = _memory()
    _write(memory, 0, ["text::needle", "scene::clinic", "feeling::pressure", "action::avoid"], "needle avoid field")
    _write(memory, 1, ["text::needle", "scene::sewing", "feeling::calm", "action::continue_focus"], "sewing calm field")

    query = [_item("feeling::pressure", real=1.2), _item("action::avoid", real=1.1)]
    rows = memory.recall(query, memory_kind="state", top_k=2)

    assert rows
    assert rows[0]["source_text"] == "needle avoid field"
    assert rows[0]["label_overlap"] >= 2
    assert "recent_direct" in rows[0]["candidate_sources"] or rows[0]["candidate_sources"]


def test_anchor_context_still_modulates_intuition_not_hard_global_binding() -> None:
    memory = _memory()
    _write(memory, 0, ["text::needle", "scene::clinic", "feeling::pressure", "action::avoid"], "needle avoid field")
    _write(memory, 1, ["text::needle", "scene::sewing", "feeling::calm", "action::continue_focus"], "sewing calm field")

    sewing_query = [_item("text::needle", real=1.0), _item("scene::sewing", real=1.2), _item("feeling::calm", real=1.0)]
    rows = memory.recall(sewing_query, memory_kind="state", top_k=2)

    assert rows
    assert rows[0]["source_text"] == "sewing calm field"

