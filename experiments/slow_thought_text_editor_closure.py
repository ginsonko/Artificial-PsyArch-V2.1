from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from core.action import ActionConsequencePlanner, TextActionActuator
from memory import FocusBuffer
from memory.store import MemoryStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _focus_item(label: str, *, tick: int, weight: float = 1.0, display: str | None = None) -> dict:
    return {
        "sa_label": str(label),
        "display_text": str(display if display is not None else label.split("::")[-1]),
        "family": "text",
        "source_type": "external_text",
        "focus_score": float(weight),
        "query_weight": float(weight),
        "real_energy": _round4(weight),
        "virtual_energy": 0.0,
        "cognitive_pressure": _round4(weight),
        "tick_index": int(tick),
        "last_seen_tick": int(tick),
    }


def _memory_item(
    label: str,
    *,
    tick: int,
    display: str | None = None,
    family: str = "text",
    source_type: str = "external_text",
    position: int = 0,
    real: float = 1.0,
    virtual: float = 0.0,
    pressure: float | None = None,
    anchor_meta: dict | None = None,
) -> dict:
    return {
        "sa_label": str(label),
        "display_text": str(display if display is not None else label.split("::")[-1]),
        "family": str(family),
        "source_type": str(source_type),
        "position": int(position),
        "tick_index": int(tick),
        "last_seen_tick": int(tick),
        "real_energy": _round4(real),
        "virtual_energy": _round4(virtual),
        "cognitive_pressure": _round4(real - virtual if pressure is None else pressure),
        "anchor_meta": dict(anchor_meta or {}),
    }


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=6,
        predict_top_k=6,
        prediction_energy_scale=0.58,
        max_snapshots_per_kind=64,
        candidate_limit=32,
        scoring_candidate_limit=32,
        core_item_limit=24,
        query_feature_limit=24,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=64,
        learned_weight=0.42,
        transition_learned_weight=0.28,
    )


def _planner() -> ActionConsequencePlanner:
    return ActionConsequencePlanner(
        enabled=True,
        selection_threshold=0.1,
        max_selected_actions=2,
        fatigue_decay=0.94,
        fatigue_step=0.0,
        bias_learning_rate=0.0,
        bias_gain=0.0,
        confidence_gain=0.18,
        wait_base_drive=0.18,
        outcome_memory_enabled=True,
        outcome_memory_learning_rate=0.24,
        outcome_memory_decay_per_tick=0.998,
        outcome_memory_support_scale=1.8,
        outcome_memory_max_drive_bias=0.75,
    )


def _predicted_text(token: str) -> list[dict]:
    return [{"predicted_items": [{"sa_label": f"text::{token}", "virtual_energy": 0.6}]}]


def _labels(rows: Iterable[dict]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in rows or [] if str(row.get("sa_label", "") or "")]


def _row_summary(rows: Iterable[dict], *, limit: int = 4) -> list[dict]:
    summary = []
    for row in list(rows or [])[:limit]:
        snapshot_preview = dict(row.get("snapshot_preview", {}) or {})
        summary.append(
            {
                "memory_id": str(row.get("memory_id", "") or ""),
                "source_text": str(row.get("source_text", "") or ""),
                "score": _round4(float(row.get("score", 0.0) or 0.0)),
                "learned_score": _round4(float(row.get("learned_score", 0.0) or 0.0)),
                "normalized_weight": _round4(float(row.get("normalized_weight", 0.0) or 0.0)),
                "match_efficiency": _round4(float(row.get("match_efficiency", 0.0) or 0.0)),
                "core_item_count": int((row.get("snapshot_ref", {}) or {}).get("core_item_count", 0) or 0),
                "preview_labels": list(snapshot_preview.get("labels", []) or [])[:8],
            }
        )
    return summary


def _cn_summary(rows: Iterable[dict], *, limit: int = 4) -> list[dict]:
    summary = []
    for row in list(rows or [])[:limit]:
        predicted = list(row.get("predicted_items", []) or [])
        summary.append(
            {
                "source_memory_id": str(row.get("source_memory_id", "") or ""),
                "successor_memory_id": str(row.get("successor_memory_id", "") or ""),
                "score": _round4(float(row.get("score", 0.0) or 0.0)),
                "predicted_labels": _labels(predicted),
                "predicted_virtual": {
                    str(item.get("sa_label", "") or ""): _round4(float(item.get("virtual_energy", 0.0) or 0.0))
                    for item in predicted
                    if str(item.get("sa_label", "") or "")
                },
            }
        )
    return summary


def run_slow_thought_text_editor_closure_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    Integrated P1-C probe for APV2.1.

    The scenario checks the humanlike writing chain at a mechanism level:
    a slow focus persists, gets interrupted, resumes, rereads a mismatch,
    revises the text buffer, writes action feedback, and keeps action traces
    out of concept-similarity learning.
    """

    focus_buffer = FocusBuffer(focus_history_limit=10, episode_break_overlap=0.25, max_replay_items=4)
    focus_buffer.push(
        [
            _focus_item("text::draft_apple", tick=0, weight=1.0, display="draft apple"),
            _focus_item("text::apple", tick=0, weight=0.9),
            _focus_item("text::sweet", tick=0, weight=0.75),
        ],
        tick_index=0,
    )
    focus_buffer.push(
        [
            _focus_item("text::draft_apple", tick=1, weight=1.0, display="draft apple"),
            _focus_item("text::apple", tick=1, weight=0.95),
            _focus_item("text::sweet", tick=1, weight=0.72),
        ],
        tick_index=1,
    )
    continuation_rows = focus_buffer.build_query_items([], tick_index=2)
    focus_buffer.push(
        [
            _focus_item("text::alarm", tick=2, weight=1.0),
            _focus_item("text::noise", tick=2, weight=0.86),
        ],
        tick_index=2,
    )
    focus_buffer.push(
        [
            _focus_item("text::draft_apple", tick=3, weight=1.0, display="draft apple"),
            _focus_item("text::apple", tick=3, weight=0.92),
            _focus_item("text::sweet", tick=3, weight=0.72),
        ],
        tick_index=3,
    )
    focus_trace = focus_buffer.trace(tick_index=3)
    replay_before = focus_buffer.replay_candidates(tick_index=3, limit=4)
    selected_episode = int(replay_before[0]["episode_id"]) if replay_before else -1
    if selected_episode >= 0:
        focus_buffer.mark_replay_selected(selected_episode)
    replay_after = focus_buffer.replay_candidates(tick_index=4, limit=4)
    replay_query_rows = focus_buffer.build_replay_query_items([], tick_index=4)

    actuator = TextActionActuator(max_visible_buffer=24)
    mismatch = actuator.step(
        tick_index=4,
        input_text="applr",
        selected_actions=[],
        fast_cn=[],
        slow_cn=_predicted_text("apple"),
        focus_labels=focus_buffer.tail(),
        cognitive_feelings={"channels": {"expectation": 0.4}},
    )
    revise = actuator.step(
        tick_index=5,
        input_text="",
        selected_actions=[{"action_id": "action::replay_recent_context", "params": {"horizon": 4}}],
        fast_cn=[],
        slow_cn=_predicted_text("apple"),
        focus_labels=focus_buffer.tail(),
        cognitive_feelings={"channels": {"dissonance": 0.82, "surprise": 0.78, "pressure": 0.36}},
    )
    commit = actuator.step(
        tick_index=6,
        input_text="",
        selected_actions=[{"action_id": "action::text_commit", "params": {"target_channel": "draft"}}],
        fast_cn=[],
        slow_cn=[],
        focus_labels=focus_buffer.tail(),
        cognitive_feelings={"channels": {"correctness": 0.75}},
    )

    span_actuator = TextActionActuator(max_visible_buffer=24)
    for index, token in enumerate("1020", start=7):
        span_actuator.step(
            tick_index=index,
            input_text="",
            selected_actions=[{"action_id": "action::text_insert", "params": {"token": token}}],
            fast_cn=[],
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings={"channels": {}},
        )
    span_replace = span_actuator.step(
        tick_index=11,
        input_text="",
        selected_actions=[{"action_id": "action::text_replace", "params": {"span": [1, 3], "new_text": "23"}}],
        fast_cn=[],
        slow_cn=[],
        focus_labels=[],
        cognitive_feelings={"channels": {}},
    )
    span_delete = span_actuator.step(
        tick_index=12,
        input_text="",
        selected_actions=[{"action_id": "action::text_delete", "params": {"span": [1, 3]}}],
        fast_cn=[],
        slow_cn=[],
        focus_labels=[],
        cognitive_feelings={"channels": {}},
    )

    planner = _planner()
    selected_text_replace = [
        {
            "action_id": "action::text_replace",
            "actuator_id": "actuator::text_editor",
            "predicted_outcome": {"reward": 0.12, "punishment": 0.04, "correctness": 0.22, "pressure": 0.03, "confidence": 0.62},
        }
    ]
    planner_feedback = {}
    for tick in range(13, 17):
        planner.plan(
            tick_index=tick,
            state_snapshot_items=[],
            fast_bn=[],
            fast_cn=[],
            slow_bn=[],
            slow_cn=[],
            cognitive_feelings={"channels": {}},
            rhythm_trace={"channels": {}},
            time_trace={"channels": {}},
        )
        planner_feedback = planner.record_feedback(
            selected_actions=selected_text_replace,
            observed_feedback={"reward": 0.56, "punishment": 0.0, "correctness": 0.46, "confidence": 0.9},
        )
    outcome_estimate = next(
        (dict(row) for row in list((planner_feedback.get("outcome_memory", {}) or {}).get("estimates", []) or []) if row.get("action_id") == "action::text_replace"),
        {},
    )

    action_feedback_item = _memory_item(
        "action_feedback::text_replace",
        tick=17,
        display="text replace feedback",
        family="action_feedback",
        source_type="action_feedback",
        position=5,
        real=0.72,
        virtual=0.0,
        pressure=0.72,
        anchor_meta={
            "action_id": "action::text_replace",
            "observed_feedback": {"reward": 0.56, "punishment": 0.0, "correctness": 0.46, "confidence": 0.9},
            "outcome_memory_estimate": outcome_estimate,
        },
    )
    memory = _memory()
    revision_items = [
        _memory_item("text::draft_apple", tick=17, display="draft apple", position=0, real=1.05),
        _memory_item("text::apple", tick=17, display="apple", position=1, real=1.0),
        _memory_item("text::revision_success", tick=17, display="revision success", position=2, real=0.92),
    ]
    for index, item in enumerate(list(revise.get("output_items", []) or []) + list(commit.get("output_items", []) or []), start=3):
        row = dict(item)
        row.setdefault("family", "text_action")
        row.setdefault("source_type", "text_action")
        row.setdefault("position", index)
        row.setdefault("tick_index", 17)
        row.setdefault("last_seen_tick", 17)
        row.setdefault("cognitive_pressure", float(row.get("real_energy", 0.0) or 0.0) - float(row.get("virtual_energy", 0.0) or 0.0))
        revision_items.append(row)
    revision_items.append(action_feedback_item)
    first_snapshot = memory.write_snapshot(
        tick_index=17,
        memory_kind="state",
        items=revision_items,
        focus_labels=["text::draft_apple", "text::apple"],
        source_text="p1c revision episode apple corrected",
    )
    successor_items = [
        _memory_item("text::revision_done", tick=18, display="revision done", position=0, real=1.0),
        _memory_item("signal::reward::revision_success", tick=18, display="reward revision success", family="reward_signal", source_type="reward_signal", position=1, real=0.96),
    ]
    successor_snapshot = memory.write_snapshot(
        tick_index=18,
        memory_kind="state",
        items=successor_items,
        focus_labels=["text::revision_done"],
        source_text="p1c revision successor reward",
    )
    memory.process_idle_index_maintenance(budget=16, max_ms=80.0)
    query_items = [
        _memory_item("text::draft_apple", tick=25, display="draft apple", position=0, real=0.95),
        _memory_item("text::apple", tick=25, display="apple", position=1, real=0.9),
    ]
    bn_rows = memory.recall(query_items, memory_kind="state", top_k=4)
    cn_rows = memory.successors(str(bn_rows[0].get("memory_id", "") or ""), memory_kind="state", top_k=4, source_b_row=bn_rows[0]) if bn_rows else []
    predicted_labels = [label for row in _cn_summary(cn_rows) for label in row["predicted_labels"]]
    summary = memory.online_embedding_summary()
    energy_events = list((summary.get("energy_learning", {}) or {}).get("last_events", []) or [])
    memory_snapshot = memory.snapshot_by_id(first_snapshot["memory_id"]) or {}
    core_labels = _labels(memory_snapshot.get("core_items", []))
    state_field_labels = _labels(memory_snapshot.get("state_field_items", []))
    all_snapshot_labels = _labels(memory_snapshot.get("items", []))

    selected_after = next((dict(row) for row in replay_after if int(row.get("episode_id", -999)) == selected_episode), {})
    pass_conditions = {
        "focus_continuation_query_exists": any(str(row.get("source_type", "") or "") == "focus_continuation" for row in continuation_rows),
        "interruption_recorded": bool((focus_trace.get("continuity_dynamics", {}) or {}).get("recent_interruptions")),
        "resumption_recorded": bool((focus_trace.get("continuity_dynamics", {}) or {}).get("recent_resumptions")),
        "replay_candidate_and_cooldown": bool(replay_before)
        and selected_episode >= 0
        and "repetition_cooldown" in list((selected_after.get("governance", {}) or {}).get("reasons", []) or []),
        "replay_query_rows_are_damped": bool(replay_query_rows)
        and all(str(row.get("source_type", "") or "") == "focus_replay" for row in replay_query_rows),
        "mismatch_detected": any(str(event.get("event_type", "") or "") == "write_mismatch" for event in mismatch.get("recent_events", [])),
        "revision_rewrites_wrong_token": bool(revise.get("revision_detected")) and revise.get("visible_text") == "apple",
        "commit_event_visible": any(str(item.get("sa_label", "") or "") == "text_action::commit" for item in commit.get("output_items", [])),
        "span_replace_and_delete_work": span_replace.get("visible_text") == "1230" and span_delete.get("visible_text") == "10",
        "action_outcome_promotes_text_replace": float(outcome_estimate.get("support", 0.0) or 0.0) > 0.0
        and int(outcome_estimate.get("success_count", 0) or 0) >= 1
        and float(outcome_estimate.get("drive_bias", 0.0) or 0.0) > 0.0,
        "memory_recalls_revision_episode": bool(bn_rows) and "revision episode" in str(bn_rows[0].get("source_text", "") or ""),
        "cn_predicts_revision_successor": "text::revision_done" in predicted_labels and "signal::reward::revision_success" in predicted_labels,
        "text_action_kept_anchor_non_core": any(label.startswith("text_action::") for label in all_snapshot_labels)
        and not any(label.startswith("text_action::") for label in core_labels),
        "action_traces_enter_state_field": any(label.startswith("text_action::") for label in state_field_labels)
        and "action_feedback::text_replace" in state_field_labels,
        "action_feedback_kept_anchor_non_core": "action_feedback::text_replace" in all_snapshot_labels
        and "action_feedback::text_replace" not in core_labels,
        "full_sa_learning_allows_text_action": any(
            str(event.get("source", "") or "").startswith("text_action::")
            or str(event.get("target", "") or "").startswith("text_action::")
            for event in energy_events
        ),
        "feedback_excluded_from_pressure_learning": all(
            not str(event.get("source", "") or "").startswith("action_feedback::")
            and not str(event.get("target", "") or "").startswith("action_feedback::")
            for event in energy_events
        ),
    }

    payload = {
        "schema_id": "slow_thought_text_editor_closure/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "judgement": "mechanism_signals_are_checked_immediately_but_humanlike_chain_is_multi_tick",
        },
        "focus": {
            "continuation_rows": continuation_rows,
            "focus_trace": focus_trace,
            "replay_before": replay_before,
            "selected_replay_episode": selected_episode,
            "replay_after": replay_after,
            "replay_query_rows": replay_query_rows,
        },
        "text_action": {
            "mismatch": {
                "visible_text": mismatch.get("visible_text", ""),
                "recent_events": list(mismatch.get("recent_events", []) or []),
                "output_items": list(mismatch.get("output_items", []) or []),
            },
            "revise": {
                "visible_text": revise.get("visible_text", ""),
                "recent_events": list(revise.get("recent_events", []) or []),
                "revision_events": list(revise.get("revision_events", []) or []),
                "output_items": list(revise.get("output_items", []) or []),
            },
            "commit": {
                "visible_text": commit.get("visible_text", ""),
                "recent_events": list(commit.get("recent_events", []) or []),
                "output_items": list(commit.get("output_items", []) or []),
            },
            "span_edit": {
                "after_replace": span_replace.get("visible_text", ""),
                "replace_event": list(span_replace.get("recent_events", []) or [])[:1],
                "after_delete": span_delete.get("visible_text", ""),
                "delete_event": list(span_delete.get("recent_events", []) or [])[:1],
            },
        },
        "action_learning": {
            "selected_action": selected_text_replace[0],
            "outcome_estimate": outcome_estimate,
            "outcome_memory": planner_feedback.get("outcome_memory", {}),
        },
        "memory": {
            "revision_memory_id": first_snapshot["memory_id"],
            "successor_memory_id": successor_snapshot["memory_id"],
            "snapshot_all_labels": all_snapshot_labels,
                "snapshot_core_labels": core_labels,
                "snapshot_state_field_labels": state_field_labels,
            "bn_rows": _row_summary(bn_rows),
            "cn_rows": _cn_summary(cn_rows),
            "energy_learning_last_events": energy_events,
            "online_summary": {
                "energy_learning": summary.get("energy_learning", {}),
                "structured_learning_events": summary.get("structured_learning_events", {}),
            },
        },
        "summary": {
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "meaning": (
                "slow focus can continue, be interrupted and resume; text output can be reread and revised; "
                "action feedback shapes future text-replace drive while action traces enter the full-SA state field"
            ),
        },
    }

    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    output = Path(__file__).with_name("slow_thought_text_editor_closure_latest.json")
    result = run_slow_thought_text_editor_closure_experiment(output_path=output)
    print(json.dumps({"passed": result["summary"]["passed"], "output_path": str(output)}, ensure_ascii=False))
