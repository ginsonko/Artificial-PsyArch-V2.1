from __future__ import annotations

import json
from pathlib import Path

from core.action import ActionConsequencePlanner
from experiments.needle_long_consequence_prediction import (
    _local_context,
    _local_query,
    _local_successor,
    _long_context,
    _long_successor,
    _memory,
    _neutral_context,
    _neutral_successor,
    _probe,
    _round4,
    _state_pool,
    _write,
)


def _planner() -> ActionConsequencePlanner:
    return ActionConsequencePlanner(
        enabled=True,
        selection_threshold=0.32,
        max_selected_actions=4,
        fatigue_decay=0.84,
        fatigue_step=0.0,
        bias_learning_rate=0.0,
        bias_gain=0.0,
        confidence_gain=0.18,
        wait_base_drive=0.18,
        outcome_memory_enabled=True,
        outcome_memory_learning_rate=0.22,
        outcome_memory_decay_per_tick=0.998,
        outcome_memory_support_scale=2.0,
        outcome_memory_max_drive_bias=0.75,
    )


def _train_needle_memory() -> tuple[object, int]:
    memory = _memory()
    tick = 0
    for episode in range(1, 11):
        for repeat in range(2):
            _write(
                memory,
                tick=tick,
                items=_long_context(episode),
                source_text=f"episode_{episode}_{repeat}: long_consequence_context needle clinic arm sharp",
            )
            tick += 1
            _write(
                memory,
                tick=tick,
                items=_long_successor(),
                source_text=f"episode_{episode}_{repeat}: long_consequence_successor pain pressure avoid withdraw",
            )
            tick += 1
        _write(memory, tick=tick, items=_local_context(), source_text=f"episode_{episode}: local_stab_context needle word")
        tick += 1
        _write(memory, tick=tick, items=_local_successor(), source_text=f"episode_{episode}: local_stab_successor stab")
        tick += 1
        _write(memory, tick=tick, items=_neutral_context(), source_text=f"episode_{episode}: neutral_context clinic cotton calm")
        tick += 1
        _write(memory, tick=tick, items=_neutral_successor(), source_text=f"episode_{episode}: neutral_successor safe_calm")
        tick += 1
        memory.process_idle_index_maintenance(budget=40, max_ms=120.0)
    for _ in range(8):
        memory.process_idle_index_maintenance(budget=24, max_ms=80.0)
        tick += 1
    return memory, tick


def _apply_probe_predictions(probe: dict, *, tick: int) -> tuple[object, dict, dict]:
    pool = _state_pool()
    pool.begin_tick(int(tick))
    pool.apply_predictions(
        list(probe.get("aggregate_predicted_items", []) or []),
        tick_index=int(tick),
        source="needle_action_probe",
    )
    snapshot = pool.snapshot()
    return pool, snapshot, pool.cstar_budget_trace()


def _plan(
    planner: ActionConsequencePlanner,
    *,
    tick: int,
    snapshot: dict,
    probe: dict,
) -> dict:
    return planner.plan(
        tick_index=int(tick),
        state_snapshot_items=list(snapshot.get("items", []) or []),
        fast_bn=list(probe.get("bn", []) or []),
        fast_cn=list(probe.get("cn", []) or []),
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {"pressure": 0.7, "expectation": 0.4, "dissonance": 0.2}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
        memory_action_drive_gain=0.28,
    )


def _candidate(plan: dict, action_id: str) -> dict:
    for row in list(plan.get("candidates", []) or []):
        if str(row.get("action_id", "") or "") == action_id:
            return dict(row)
    return {}


def _compact_candidate(row: dict) -> dict:
    return {
        "action_id": str(row.get("action_id", "") or ""),
        "actuator_id": str(row.get("actuator_id", "") or ""),
        "base_drive": _round4(float(row.get("base_drive", 0.0) or 0.0)),
        "drive": _round4(float(row.get("drive", 0.0) or 0.0)),
        "utility": _round4(float(row.get("utility", 0.0) or 0.0)),
        "outcome_drive_bias": _round4(float(row.get("outcome_drive_bias", 0.0) or 0.0)),
        "notes": list(row.get("notes", []) or []),
        "predicted_outcome": dict(row.get("predicted_outcome", {}) or {}),
        "outcome_memory_estimate": dict(row.get("outcome_memory_estimate", {}) or {}),
    }


def _payload_boundary(memory) -> dict:
    snapshots = [
        dict(snapshot)
        for snapshot in list(memory._recent_by_kind.get("state", []) or [])
        if "long_consequence_successor" in str(snapshot.get("source_text", "") or "")
    ]
    latest = snapshots[-1] if snapshots else {}
    state_field_labels = [str(item.get("sa_label", "") or "") for item in list(latest.get("state_field_items", []) or [])]
    anchor_labels = [str(item.get("sa_label", "") or "") for item in list(latest.get("anchor_items", []) or [])]
    core_labels = [str(item.get("sa_label", "") or "") for item in list(latest.get("core_items", []) or [])]
    payload_labels = [str(item.get("sa_label", "") or "") for item in list(latest.get("prediction_payload_items", []) or [])]
    return {
        "source_text": str(latest.get("source_text", "") or ""),
        "state_field_action_labels": [label for label in state_field_labels if label.startswith("action::")],
        "state_field_feeling_labels": [label for label in state_field_labels if label.startswith(("feeling::", "text::pain", "text::discomfort"))],
        "anchor_external_labels": [
            label
            for label in anchor_labels
            if label.startswith(("text::", "vision_obj::", "audio_event::", "scene::", "body::"))
        ],
        "core_action_labels": [label for label in core_labels if label.startswith("action::")],
        "payload_action_labels": [label for label in payload_labels if label.startswith("action::")],
        "policy": "action_sa_is_first_class_state_field_and_prediction_payload;core_items_is_anchor_compat_view",
    }


def run_needle_action_tendency_closure_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    P1-K-3: verify the generic bridge from predicted action SA to action drive.

    The experiment deliberately avoids any needle/pain -> avoid rule. Avoid and
    withdraw can only appear because they were historical successor action SAs;
    the planner then treats their virtual energy as a learned action tendency.
    """

    memory, tick = _train_needle_memory()
    reset_probe = _probe(memory, episode=10, tick=tick)
    local_path_probe = _probe(memory, episode=10, tick=tick, query_items=_local_query(), top_k=8)
    pool, snapshot, cstar_trace = _apply_probe_predictions(reset_probe, tick=tick)

    planner = _planner()
    before_plan = _plan(planner, tick=tick, snapshot=snapshot, probe=reset_probe)
    avoid_before = _candidate(before_plan, "action::avoid")
    withdraw_before = _candidate(before_plan, "action::withdraw")

    selected_for_feedback = [
        {
            "action_id": "action::avoid",
            "actuator_id": "actuator::protective_orientation",
            "predicted_outcome": dict(avoid_before.get("predicted_outcome", {}) or {}),
        }
    ]
    feedback_trace = {}
    for train_tick in range(tick + 1, tick + 9):
        _plan(planner, tick=train_tick, snapshot=snapshot, probe=reset_probe)
        feedback_trace = planner.record_feedback(
            selected_actions=selected_for_feedback,
            observed_feedback={"reward": 0.42, "punishment": 0.0, "correctness": 0.35, "confidence": 0.9},
        )
    after_plan = _plan(planner, tick=tick + 10, snapshot=snapshot, probe=reset_probe)
    avoid_after = _candidate(after_plan, "action::avoid")
    withdraw_after = _candidate(after_plan, "action::withdraw")

    masses = reset_probe["masses"]
    local_masses = local_path_probe["masses"]
    selected_after = [str(row.get("action_id", "") or "") for row in list(after_plan.get("selected_actions", []) or [])]
    boundary = _payload_boundary(memory)
    pass_conditions = {
        "long_consequence_still_predicts_pain": float(masses["pain_virtual"]) > 0.0
        and float(masses["long_consequence_virtual"]) > float(masses["local_stab_virtual"]),
        "action_sa_enters_cstar": float(masses["avoid_virtual"]) > 0.0 and float(masses["withdraw_virtual"]) > 0.0,
        "cstar_budget_clean": not list(cstar_trace.get("budget_warnings", []) or []),
        "action_sa_enters_state_field_and_payload": {"action::avoid", "action::withdraw"}.issubset(set(boundary["state_field_action_labels"]))
        and {"action::avoid", "action::withdraw"}.issubset(set(boundary["payload_action_labels"])),
        "anchor_view_keeps_external_evidence": bool(boundary["anchor_external_labels"]),
        "memory_predicted_action_candidates_exist": bool(avoid_before) and bool(withdraw_before),
        "avoid_candidate_from_memory_prediction": "drive_source::memory_predicted_action" in list(avoid_before.get("notes", []) or []),
        "withdraw_candidate_from_memory_prediction": "drive_source::memory_predicted_action" in list(withdraw_before.get("notes", []) or []),
        "avoid_drive_positive_before_feedback": float(avoid_before.get("drive", 0.0) or 0.0) > 0.0,
        "outcome_learning_promotes_avoid_drive": float(avoid_after.get("drive", 0.0) or 0.0)
        > float(avoid_before.get("drive", 0.0) or 0.0),
        "avoid_outcome_drive_bias_positive": float(avoid_after.get("outcome_drive_bias", 0.0) or 0.0) > 0.0,
        "avoid_selected_after_success_feedback": "action::avoid" in selected_after,
        "local_stab_path_remains_recallable": float(local_masses["local_stab_virtual"]) > 0.0
        and bool(local_path_probe.get("local_context_rank")),
        "local_path_does_not_force_avoid": float(local_masses["avoid_virtual"]) < float(masses["avoid_virtual"]),
    }
    payload = {
        "schema_id": "needle_action_tendency_closure/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "judgement": "trend_and_drive_trace_not_single_tick_reflex",
            "feedback_training_ticks": 8,
        },
        "reset_masses": masses,
        "local_masses": local_masses,
        "state_snapshot_labels_after_cstar": [
            str(item.get("sa_label", "") or "") for item in list(snapshot.get("items", []) or [])
        ],
        "cstar_trace": cstar_trace,
        "payload_boundary": boundary,
        "before_feedback": {
            "avoid": _compact_candidate(avoid_before),
            "withdraw": _compact_candidate(withdraw_before),
            "selected_action_ids": [str(row.get("action_id", "") or "") for row in list(before_plan.get("selected_actions", []) or [])],
        },
        "after_feedback": {
            "avoid": _compact_candidate(avoid_after),
            "withdraw": _compact_candidate(withdraw_after),
            "selected_action_ids": selected_after,
            "feedback_outcome_memory": dict(feedback_trace.get("outcome_memory", {}) or {}),
        },
        "summary": {
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "meaning": (
                "Historical successor action SAs enter C* as virtual action tendencies; "
                "the generic planner converts them into drive, and repeated successful "
                "feedback further promotes the avoid tendency without any pain->avoid rule."
            ),
        },
    }
    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    output = Path(__file__).with_name("needle_action_tendency_closure_latest.json")
    result = run_needle_action_tendency_closure_experiment(output_path=output)
    print(json.dumps({"passed": result["summary"]["passed"], "output_path": str(output)}, ensure_ascii=False))
