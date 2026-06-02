from __future__ import annotations

from core.action import ActionConsequenceEvaluator
from memory.store import MemoryStore


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=6,
        predict_top_k=6,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=256,
        candidate_limit=64,
        scoring_candidate_limit=64,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=64,
        temporal_fatigue_window_ticks=0,
        temporal_recent_gain_window_ticks=10,
        temporal_recent_gain=0.2,
        temporal_long_half_life_ticks=20,
        temporal_floor=0.2,
    )


def _item(
    label: str,
    *,
    real: float = 1.0,
    virtual: float = 0.0,
    family: str | None = None,
    source_type: str | None = None,
    anchor_meta: dict | None = None,
) -> dict:
    if family is None:
        if label.startswith("action_feedback::"):
            family = "action_feedback"
        elif label.startswith("action::"):
            family = "action"
        elif label.startswith("feeling::"):
            family = "cognitive_feeling"
        else:
            family = "text"
    if source_type is None:
        if label.startswith("action_feedback::"):
            source_type = "action_feedback"
        elif label.startswith("action::"):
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
        "anchor_meta": dict(anchor_meta or {}),
    }


def _write(memory: MemoryStore, tick: int, labels: list[str], source_text: str) -> dict:
    return memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=[_item(label) for label in labels],
        focus_labels=[],
        source_text=source_text,
    )


def _write_action_feedback(
    memory: MemoryStore,
    tick: int,
    *,
    source_text: str,
    reward: float = 0.0,
    punishment: float = 0.0,
) -> dict:
    return memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=[
            _item("text::taste"),
            _item(
                "action_feedback::taste_food",
                real=max(reward, punishment),
                virtual=max(reward, punishment),
                anchor_meta={
                    "action_id": "action::taste_food",
                    "observed_feedback": {
                        "reward": float(reward),
                        "punishment": float(punishment),
                        "correctness": 0.0,
                        "confidence": 1.0,
                    },
                },
            ),
        ],
        focus_labels=[],
        source_text=source_text,
    )


def test_newer_similar_memory_gets_more_grasp_than_old_memory() -> None:
    memory = _memory()
    _write(memory, 0, ["text::apple", "text::sweet", "feeling::pleasure"], "old apple")
    _write(memory, 80, ["text::apple", "text::sweet", "feeling::pleasure"], "new apple")

    query = [_item("text::apple", real=1.2, anchor_meta={"tick_index": 100}), _item("text::sweet", real=1.0, anchor_meta={"tick_index": 100})]
    rows = memory.recall(query, memory_kind="state", top_k=4)
    by_text = {row["source_text"]: row for row in rows}

    assert by_text["new apple"]["score"] > by_text["old apple"]["score"]
    assert by_text["new apple"]["temporal_applicability"] > by_text["old apple"]["temporal_applicability"]
    assert by_text["old apple"]["score_breakdown"]["score_before_temporal"] >= by_text["old apple"]["score"]
    assert by_text["old apple"]["temporal_applicability_phase"] == "long_decay"


def test_old_memory_is_faded_but_still_recallable_when_it_is_the_only_match() -> None:
    memory = _memory()
    _write(memory, 0, ["text::needle", "feeling::pressure", "action::avoid"], "old needle trauma")

    query = [_item("text::needle", real=1.2, anchor_meta={"tick_index": 140})]
    rows = memory.recall(query, memory_kind="state", top_k=2)

    assert rows
    assert rows[0]["source_text"] == "old needle trauma"
    assert rows[0]["temporal_applicability"] >= memory.temporal_floor
    assert rows[0]["b_effective_virtual_energy"] >= 0.0


def test_recent_refresher_restores_hand_feel_without_deleting_old_memory() -> None:
    memory = _memory()
    _write(memory, 0, ["text::piano", "action::play", "feeling::clumsy"], "old piano lesson")
    _write(memory, 96, ["text::piano", "action::play", "feeling::flow"], "recent refresher")

    query = [_item("text::piano", real=1.2, anchor_meta={"tick_index": 100}), _item("action::play", real=1.1, anchor_meta={"tick_index": 100})]
    rows = memory.recall(query, memory_kind="state", top_k=4)
    by_text = {row["source_text"]: row for row in rows}

    assert by_text["recent refresher"]["temporal_applicability_phase"] == "recent_gain"
    assert by_text["recent refresher"]["score"] > by_text["old piano lesson"]["score"]
    assert by_text["old piano lesson"]["temporal_applicability_phase"] == "long_decay"


def test_old_punishment_consequence_fades_before_action_evaluation() -> None:
    memory = _memory()
    old_cue = _write(memory, 0, ["text::taste"], "old taste cue")
    _write_action_feedback(memory, 1, source_text="old bitter outcome", punishment=1.0)
    new_cue = _write(memory, 90, ["text::taste"], "new taste cue")
    _write_action_feedback(memory, 91, source_text="new pleasant outcome", reward=1.0)

    query = [_item("text::taste", real=1.2, anchor_meta={"tick_index": 100})]
    bn_rows = memory.recall(query, memory_kind="state", top_k=6)
    old_bn = next(row for row in bn_rows if row["memory_id"] == old_cue["memory_id"])
    new_bn = next(row for row in bn_rows if row["memory_id"] == new_cue["memory_id"])
    old_cn = memory.successors(old_bn["memory_id"], memory_kind="state", top_k=2, source_b_row=old_bn, current_tick=100)
    new_cn = memory.successors(new_bn["memory_id"], memory_kind="state", top_k=2, source_b_row=new_bn, current_tick=100)

    evaluator = ActionConsequenceEvaluator(max_successor_rows=6, max_evidence_per_action=6, max_horizon=1)
    trace = evaluator.evaluate(
        fast_bn=[old_bn, new_bn],
        fast_cn=old_cn + new_cn,
        slow_bn=[],
        slow_cn=[],
        snapshot_lookup=memory.snapshot_by_id,
        successor_lookup=memory.successor_links,
        action_ids=["action::taste_food"],
        current_tick=100,
    )

    estimate = trace["action_estimates"]["action::taste_food"]
    assert estimate["method"] == "successor_action_feedback"
    assert estimate["reward"] > estimate["punishment"]
    assert estimate["evidence_paths"]
    phases = {row["temporal_applicability_phase"] for row in estimate["evidence_paths"]}
    assert "long_decay" in phases
    assert "recent_gain" in phases or "fresh" in phases

