from __future__ import annotations

import json
from pathlib import Path

from core.action import ActionConsequencePlanner, SafetyGate, TextActionActuator
from core.runtime.engine import APV21Runtime
from experiments.acceptance_suite import _clone_memory
from experiments.runtime_short_sentence_writing_strategy import _memory_learning_boundary


TEXT_ACTION_IDS = {
    "action::text_insert",
    "action::text_reread",
    "action::text_replace",
    "action::text_delete",
    "action::text_commit",
    "action::wait",
}


def _planner() -> ActionConsequencePlanner:
    return ActionConsequencePlanner(
        enabled=True,
        selection_threshold=0.32,
        max_selected_actions=4,
        fatigue_decay=0.84,
        # These probes isolate learned commit tendency from actuator tiredness.
        # Real runtime still uses fatigue; here we want to audit the P1-G field.
        fatigue_step=0.0,
        bias_learning_rate=0.20,
        bias_gain=0.32,
        confidence_gain=0.18,
        wait_base_drive=0.18,
    )


def _predicted_text_distribution(rows: list[tuple[str, float]]) -> list[dict]:
    return [
        {
            "predicted_items": [
                {
                    "sa_label": f"text::{token}",
                    "display_text": token,
                    "virtual_energy": float(energy),
                }
                for token, energy in rows
            ]
        }
    ]


def _draft_context_items(tokens: str, *, start_tick: int = 1) -> list[dict]:
    actuator = TextActionActuator(max_visible_buffer=24)
    for offset, token in enumerate(tokens):
        actuator.step(
            tick_index=start_tick + offset,
            input_text="",
            selected_actions=[{"action_id": "action::text_insert", "params": {"token": token}}],
            fast_cn=[],
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings={"channels": {}},
        )
    reread = actuator.step(
        tick_index=start_tick + len(tokens),
        input_text="",
        selected_actions=[{"action_id": "action::text_reread", "params": {"span": [0, len(tokens)]}}],
        fast_cn=[],
        slow_cn=[],
        focus_labels=[],
        cognitive_feelings={"channels": {}},
    )
    return actuator.short_term_context_items() + list(reread.get("output_items", []) or [])


def _task_anchor(*, target: str, energy: float = 0.62, strictness: float = 0.42) -> dict:
    return {
        "sa_label": "task::write_matching_draft",
        "display_text": "任务:写出匹配草稿",
        "family": "task",
        "source_type": "task_anchor",
        "real_energy": float(energy),
        "virtual_energy": 0.0,
        "cognitive_pressure": float(energy),
        "anchor_meta": {
            "schema_id": "task_anchor/v1",
            "task_id": "write_matching_draft",
            "task_kind": "external_instruction",
            "target_labels": [target],
            "strictness": float(strictness),
            "expires_after_ticks": 12,
            "meaning": "soft_goal_anchor_not_command",
        },
    }


def _candidate_rows(trace: dict) -> list[dict]:
    rows = []
    for row in list(trace.get("candidates", []) or []):
        if str(row.get("action_id", "") or "") not in TEXT_ACTION_IDS:
            continue
        rows.append(
            {
                "action_id": str(row.get("action_id", "") or ""),
                "drive": row.get("drive", 0.0),
                "base_drive": row.get("base_drive", 0.0),
                "params": dict(row.get("params", {}) or {}),
                "notes": list(row.get("notes", []) or [])[:28],
                "predicted_outcome": dict(row.get("predicted_outcome", {}) or {}),
                "planner_selected": bool(row.get("planner_selected", False)),
            }
        )
    return rows


def _candidate(rows: list[dict], action_id: str) -> dict:
    return next((dict(row) for row in rows if row.get("action_id") == action_id), {})


def _text_domain(trace: dict) -> dict:
    return next(
        (
            dict(row)
            for row in list((trace.get("competition_trace", {}) or {}).get("domains", []) or [])
            if str(row.get("conflict_domain", "") or "") == "single_text_buffer_edit"
        ),
        {},
    )


def _plan(
    planner: ActionConsequencePlanner,
    *,
    draft_tokens: str,
    tick_index: int,
    prediction_rows: list[tuple[str, float]] | None = None,
    extra_state_items: list[dict] | None = None,
    consequence_estimates: dict | None = None,
    pressure: float = 0.10,
    correctness: float = 0.48,
    grasp: float = 0.42,
    uncertainty: float = 0.08,
) -> dict:
    state_items = _draft_context_items(draft_tokens)
    state_items.extend(list(extra_state_items or []))
    trace = planner.plan(
        tick_index=tick_index,
        state_snapshot_items=state_items,
        fast_bn=[],
        fast_cn=_predicted_text_distribution(list(prediction_rows or [])),
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={
            "channels": {
                "correctness": float(correctness),
                "grasp": float(grasp),
                "pressure": float(pressure),
                "uncertainty": float(uncertainty),
            }
        },
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
        action_consequence_trace={"action_estimates": dict(consequence_estimates or {})},
    )
    rows = _candidate_rows(trace)
    return {
        "draft_tokens": draft_tokens,
        "prediction_rows": list(prediction_rows or []),
        "candidates": rows,
        "selected_actions": [str(row.get("action_id", "") or "") for row in list(trace.get("selected_actions", []) or [])],
        "text_domain": _text_domain(trace),
    }


def _train_commit_habit(planner: ActionConsequencePlanner, repeats: int = 12) -> dict:
    feedback_trace = {}
    selected = [
        {
            "action_id": "action::text_commit",
            "actuator_id": "actuator::text_editor",
            "predicted_outcome": {
                "reward": 0.08,
                "punishment": 0.03,
                "correctness": 0.10,
                "pressure": 0.04,
                "confidence": 0.58,
            },
        }
    ]
    for _ in range(int(repeats)):
        feedback_trace = planner.record_feedback(
            selected_actions=selected,
            observed_feedback={"reward": 0.12, "punishment": 0.0, "correctness": 0.18, "confidence": 0.74},
        )
    return feedback_trace


def _field(row: dict) -> dict:
    return dict((row.get("params", {}) or {}).get("satisfaction_field", {}) or {})


def _alignment(row: dict) -> dict:
    return dict((row.get("params", {}) or {}).get("goal_alignment", {}) or {})


def _learning_boundary_probe() -> dict:
    trainer = APV21Runtime()
    trainer.process_text_tick("A")
    runtime = _clone_memory(trainer)
    trace = runtime.process_text_tick("", memory_bootstrap=True, trace_mode="debug")
    return _memory_learning_boundary(runtime, trace)


def run_runtime_spontaneous_commit_satisfaction_experiment(output_path: str | Path | None = None) -> dict:
    """
    Validate P1-G: draft satisfaction as action competition.

    The experiment avoids fixed replies. It changes only evidence around the
    same small draft and checks whether commit, insert, reread/wait, and risk
    pressure move for transparent AP reasons.
    """

    baseline_planner = _planner()
    baseline = _plan(baseline_planner, draft_tokens="OK", tick_index=8)
    baseline_commit = _candidate(baseline["candidates"], "action::text_commit")

    habit_planner = _planner()
    habit_feedback = _train_commit_habit(habit_planner)
    habit = _plan(habit_planner, draft_tokens="OK", tick_index=8)
    habit_commit = _candidate(habit["candidates"], "action::text_commit")

    continuation_planner = _planner()
    continuation = _plan(
        continuation_planner,
        draft_tokens="A",
        tick_index=8,
        prediction_rows=[("B", 0.92), ("C", 0.08)],
    )
    continuation_commit = _candidate(continuation["candidates"], "action::text_commit")
    continuation_insert = _candidate(continuation["candidates"], "action::text_insert")

    taskless_planner = _planner()
    taskless = _plan(taskless_planner, draft_tokens="H", tick_index=8)
    taskless_commit = _candidate(taskless["candidates"], "action::text_commit")
    anchored_planner = _planner()
    anchored = _plan(
        anchored_planner,
        draft_tokens="H",
        tick_index=8,
        extra_state_items=[_task_anchor(target="text::H")],
    )
    anchored_commit = _candidate(anchored["candidates"], "action::text_commit")

    safe_planner = _planner()
    safe = _plan(safe_planner, draft_tokens="OK", tick_index=8)
    safe_commit = _candidate(safe["candidates"], "action::text_commit")
    risk_planner = _planner()
    risk_estimate = {
        "action::text_commit": {
            "support": 0.92,
            "reward": 0.02,
            "punishment": 0.90,
            "correctness": 0.02,
            "pressure": 0.82,
            "confidence": 0.84,
            "source_memory_ids": ["synthetic_risky_commit_memory"],
        }
    }
    risky = _plan(risk_planner, draft_tokens="OK", tick_index=8, consequence_estimates=risk_estimate)
    risky_commit = _candidate(risky["candidates"], "action::text_commit")
    gate = SafetyGate(
        enabled=True,
        veto_pressure_threshold=0.64,
        review_pressure_threshold=0.36,
        min_external_confidence=0.10,
    )
    risky_gate = gate.review(
        tick_index=9,
        candidates=risky["candidates"],
        selected_actions=[risky_commit] if risky_commit else [],
        cognitive_feelings={"channels": {}},
        emotion_state={},
    )

    boundary = _learning_boundary_probe()
    hardcoded_note_found = any(
        any("fixed_sentence" in str(note).lower() or "hardcoded" in str(note).lower() for note in list(candidate.get("notes", []) or []))
        for scenario in (baseline, habit, continuation, taskless, anchored, safe, risky)
        for candidate in list(scenario.get("candidates", []) or [])
    )

    habit_field = _field(habit_commit)
    continuation_field = _field(continuation_commit)
    anchored_field = _field(anchored_commit)
    risky_field = _field(risky_commit)
    anchored_alignment = _alignment(anchored_commit)
    pass_conditions = {
        "habit_commit_candidate_exposes_field": bool(habit_commit)
        and "draft_satisfaction_field_commit_ready" in habit_commit.get("notes", [])
        and habit_field.get("schema_id") == "draft_satisfaction_field/v1",
        "habit_support_raises_commit_drive": float(habit_commit.get("drive", 0.0) or 0.0)
        > float(baseline_commit.get("drive", 0.0) or 0.0),
        "habit_is_marked_action_level_only": "habit_scope=action_level_only" in habit_commit.get("notes", [])
        and float(habit_field.get("habitual_commit_pressure", 0.0) or 0.0) > 0.0,
        "strong_successor_keeps_writing_competitive": bool(continuation_insert)
        and float(continuation_insert.get("drive", 0.0) or 0.0) > float(continuation_commit.get("drive", 0.0) or 0.0)
        and float(continuation_field.get("continuation_pressure", 0.0) or 0.0) >= 0.38,
        "task_anchor_softly_boosts_goal_closure": bool(anchored_commit)
        and float(anchored_commit.get("drive", 0.0) or 0.0) > float(taskless_commit.get("drive", 0.0) or 0.0)
        and float(anchored_field.get("goal_alignment", 0.0) or 0.0) > 0.0
        and "text::H" in list(anchored_alignment.get("target_label_hits", []) or []),
        "risk_suppresses_or_reviews_commit": bool(risky_commit)
        and float(risky_field.get("risk_commit_pressure", 0.0) or 0.0) >= 0.45
        and (
            float(risky_commit.get("drive", 0.0) or 0.0) < float(safe_commit.get("drive", 0.0) or 0.0)
            or "action::text_commit" in list(risky_gate.get("vetoed_action_ids", []) or [])
            or "action::text_commit" in list(risky_gate.get("require_review_action_ids", []) or [])
        ),
        "commit_boundary_is_internal_not_real_send": bool(habit_commit)
        and "commit_is_internal_draft_closure_not_external_send" in habit_commit.get("notes", []),
        "text_action_kept_anchor_non_core": bool(boundary.get("text_action_kept_anchor_non_core", False)),
        "text_action_enters_state_field": bool(boundary.get("text_action_enters_state_field", False)),
        "full_sa_learning_allows_text_action": bool(boundary.get("full_sa_learning_allows_text_action", False)),
        "action_feedback_excluded_from_pressure_learning": bool(boundary.get("action_feedback_excluded_from_pressure_learning", False)),
        "no_sentence_hardcode_notes": not hardcoded_note_found,
    }
    payload = {
        "schema_id": "runtime_spontaneous_commit_satisfaction/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "engineering_signal_window_ticks": "1-2",
            "humanlike_behavior_window_ticks": "5-10",
            "meaning": "commit readiness is judged as an action-field trend, not a fixed next-tick command",
        },
        "scenarios": {
            "baseline_no_task": baseline,
            "habit_after_feedback": {**habit, "habit_feedback": habit_feedback},
            "strong_successor_continuation": continuation,
            "taskless_short_draft": taskless,
            "task_anchor_match": anchored,
            "safe_commit_reference": safe,
            "risk_commit_reference": {**risky, "safety_gate": risky_gate},
        },
        "learning_boundary": boundary,
        "summary": {
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "baseline_commit_drive": baseline_commit.get("drive", 0.0),
            "habit_commit_drive": habit_commit.get("drive", 0.0),
            "continuation_insert_drive": continuation_insert.get("drive", 0.0),
            "continuation_commit_drive": continuation_commit.get("drive", 0.0),
            "taskless_commit_drive": taskless_commit.get("drive", 0.0),
            "anchored_commit_drive": anchored_commit.get("drive", 0.0),
            "safe_commit_drive": safe_commit.get("drive", 0.0),
            "risky_commit_drive": risky_commit.get("drive", 0.0),
            "risky_gate_decision": list(risky_gate.get("vetoed_action_ids", []) or [])
            or list(risky_gate.get("require_review_action_ids", []) or []),
            "meaning": (
                "AP reads its draft as a short-lived action field: habit and "
                "soft task anchors can raise internal commit readiness, strong "
                "successors keep writing alive, and punishment pressure can "
                "suppress or review commit without real external sending."
            ),
        },
    }
    if output_path is not None:
        Path(output_path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload
