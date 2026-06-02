from __future__ import annotations

from memory.store import MemoryStore


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=4,
        predict_top_k=4,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=64,
        candidate_limit=32,
        scoring_candidate_limit=32,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=64,
        transition_learned_weight=0.4,
    )


def _item(label: str, *, real: float = 1.0, virtual: float = 0.0) -> dict:
    return {
        "sa_label": str(label),
        "display_text": str(label).split("::")[-1],
        "source_type": "external_text",
        "family": "text",
        "real_energy": float(real),
        "virtual_energy": float(virtual),
        "cognitive_pressure": float(real - virtual),
    }


def _write(memory: MemoryStore, tick: int, labels: list[str], source_text: str) -> None:
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=[_item(label) for label in labels],
        focus_labels=[],
        source_text=source_text,
    )


def test_successor_support_redistributes_fixed_b_budget_without_post_normalization_energy_gain() -> None:
    memory = _memory()
    _write(memory, 0, ["text::needle", "text::clinic"], "needle context 1")
    _write(memory, 1, ["text::pain", "text::avoid"], "pain outcome 1")
    _write(memory, 2, ["text::needle", "text::clinic"], "needle context 2")
    _write(memory, 3, ["text::pain", "text::avoid"], "pain outcome 2")
    _write(memory, 4, ["text::needle", "text::clinic"], "needle context 3")
    _write(memory, 5, ["text::word_stab"], "local successor contrast")

    query = [_item("text::needle", real=1.2), _item("text::clinic", real=1.0)]
    bn = memory.recall(query, memory_kind="state", top_k=4)
    source_b = next(row for row in bn if row["source_text"] == "needle context 2")
    successors = memory.successors(source_b["memory_id"], memory_kind="state", top_k=4, source_b_row=source_b)

    source_mass = float(successors[0]["source_b_energy_mass"])
    transferred = sum(float(row["calibrated_energy_transfer_multiplier"]) for row in successors)
    weights = sum(float(row["successor_normalized_weight"]) for row in successors)
    gains = [float(row["prediction_energy_calibration"]["gain"]) for row in successors]

    assert round(weights, 4) == 1.0
    assert any(gain > 1.0 for gain in gains)
    assert transferred <= source_mass + 1e-6
    assert all(
        row["energy_transfer"]["policy"] == "source_b_effective_energy_distributed_over_successor_payload_under_fixed_budget"
        for row in successors
    )
    assert all(
        item["anchor_meta"]["prediction_energy_transfer"]["energy_budget_semantics"]
        == "virtual_energy_is_prediction_strength_not_occurrence_count"
        for row in successors
        for item in row.get("predicted_items", [])
    )


def test_prediction_energy_scale_is_clamped_to_budget_not_amplifier() -> None:
    memory = MemoryStore(
        recall_top_k=2,
        predict_top_k=2,
        prediction_energy_scale=3.0,
        max_snapshots_per_kind=16,
        online_enabled=False,
    )

    assert memory.prediction_energy_scale == 1.0

