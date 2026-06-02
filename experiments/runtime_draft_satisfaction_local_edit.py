from __future__ import annotations

import json
from pathlib import Path

from core.action import ActionConsequencePlanner, TextActionActuator
from experiments.runtime_short_sentence_writing_strategy import _memory_learning_boundary
from experiments.acceptance_suite import _clone_memory
from core.runtime.engine import APV21Runtime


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
        fatigue_step=0.14,
        bias_learning_rate=0.28,
        bias_gain=0.4,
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
                "notes": list(row.get("notes", []) or [])[:16],
                "predicted_outcome": dict(row.get("predicted_outcome", {}) or {}),
            }
        )
    return rows


def _candidate(rows: list[dict], action_id: str) -> dict:
    return next((dict(row) for row in rows if row.get("action_id") == action_id), {})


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
    items = actuator.short_term_context_items()
    return items + list(reread.get("output_items", []) or [])


def _plan_for_distribution(*, prediction_rows: list[tuple[str, float]], draft_tokens: str, tick_index: int) -> dict:
    planner = _planner()
    state_items = _draft_context_items(draft_tokens)
    trace = planner.plan(
        tick_index=tick_index,
        state_snapshot_items=state_items,
        fast_bn=[],
        fast_cn=_predicted_text_distribution(prediction_rows),
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {"correctness": 0.42, "grasp": 0.36, "pressure": 0.12}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
    )
    rows = _candidate_rows(trace)
    return {
        "prediction_rows": prediction_rows,
        "draft_tokens": draft_tokens,
        "candidates": rows,
        "selected_actions": [str(row.get("action_id", "") or "") for row in list(trace.get("selected_actions", []) or [])],
        "text_domain": next(
            (
                dict(row)
                for row in list((trace.get("competition_trace", {}) or {}).get("domains", []) or [])
                if str(row.get("conflict_domain", "") or "") == "single_text_buffer_edit"
            ),
            {},
        ),
    }


def _runtime_tail_cleanup_probe() -> dict:
    runtime = APV21Runtime()
    for token in "ABBB":
        runtime.text_actuator.step(
            tick_index=runtime.tick_index + 1,
            input_text="",
            selected_actions=[{"action_id": "action::text_insert", "params": {"token": token}}],
            fast_cn=[],
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings={"channels": {}},
        )
    rows = []
    first_delete_tick = None
    for idx in range(8):
        trace = runtime.process_text_tick("", memory_bootstrap=True, trace_mode="debug")
        text_output = dict(trace.get("text_output", {}) or {})
        candidate_rows = [
            {
                "action_id": str(row.get("action_id", "") or ""),
                "drive": row.get("drive", 0.0),
                "params": dict(row.get("params", {}) or {}),
                "notes": list(row.get("notes", []) or [])[:16],
            }
            for row in list((trace.get("action", {}) or {}).get("candidates", []) or [])
            if str(row.get("action_id", "") or "") in TEXT_ACTION_IDS
        ]
        selected_actions = [
            str(row.get("action_id", "") or "")
            for row in list((trace.get("action", {}) or {}).get("selected_actions", []) or [])
        ]
        recent_events = list(text_output.get("recent_events", []) or [])
        if first_delete_tick is None and any(str(event.get("event_type", "") or "") == "delete" for event in recent_events):
            first_delete_tick = idx
        rows.append(
            {
                "tick": idx,
                "selected_actions": selected_actions,
                "candidate_rows": candidate_rows,
                "visible_text": str(text_output.get("visible_text", "") or ""),
                "recent_events": recent_events[:8],
                "revision_events": list(text_output.get("revision_events", []) or [])[:8],
            }
        )
    return {
        "initial_draft": "ABBB",
        "rows": rows,
        "first_delete_tick": first_delete_tick,
        "final_visible_text": rows[-1]["visible_text"] if rows else "",
    }


def run_runtime_draft_satisfaction_local_edit_experiment(output_path: str | Path | None = None) -> dict:
    """
    Validate P1-F: successor-distribution-aware draft rhythm plus local cleanup.

    The probe does not expect a fixed sentence. It checks whether strong
    successor evidence raises insert readiness, ambiguous successors raise
    wait/reread pressure, and a local repeated tail can create a delete action.
    """

    decisive = _plan_for_distribution(
        prediction_rows=[("B", 0.82), ("C", 0.10), ("D", 0.08)],
        draft_tokens="A",
        tick_index=20,
    )
    ambiguous = _plan_for_distribution(
        prediction_rows=[("B", 0.38), ("C", 0.35), ("D", 0.31)],
        draft_tokens="A",
        tick_index=20,
    )
    cleanup_plan = _plan_for_distribution(
        prediction_rows=[("C", 0.46), ("B", 0.42), ("D", 0.18)],
        draft_tokens="ABBB",
        tick_index=30,
    )
    runtime_cleanup = _runtime_tail_cleanup_probe()

    decisive_rows = decisive["candidates"]
    ambiguous_rows = ambiguous["candidates"]
    cleanup_rows = cleanup_plan["candidates"]
    decisive_insert = _candidate(decisive_rows, "action::text_insert")
    ambiguous_insert = _candidate(ambiguous_rows, "action::text_insert")
    decisive_wait = _candidate(decisive_rows, "action::wait")
    ambiguous_wait = _candidate(ambiguous_rows, "action::wait")
    ambiguous_reread = _candidate(ambiguous_rows, "action::text_reread")
    cleanup_delete = _candidate(cleanup_rows, "action::text_delete")
    cleanup_reread = _candidate(cleanup_rows, "action::text_reread")

    trainer = APV21Runtime()
    trainer.process_text_tick("A")
    runtime_for_boundary = _clone_memory(trainer)
    boundary_trace = runtime_for_boundary.process_text_tick("", memory_bootstrap=True, trace_mode="debug")
    learning_boundary = _memory_learning_boundary(runtime_for_boundary, boundary_trace)

    hardcoded_note_found = any(
        any("fixed_sentence" in str(note).lower() or "hardcoded" in str(note).lower() for note in list(row.get("notes", []) or []))
        for group in (decisive_rows, ambiguous_rows, cleanup_rows)
        for row in group
    )
    runtime_delete_events = [
        event
        for row in runtime_cleanup["rows"]
        for event in list(row.get("recent_events", []) or [])
        if str(event.get("event_type", "") or "") == "delete"
    ]
    pass_conditions = {
        "decisive_successor_marks_insert": bool(decisive_insert)
        and "successor_decisive" in decisive_insert.get("notes", []),
        "ambiguous_successor_marks_pause": bool(ambiguous_insert)
        and "successor_ambiguous" in ambiguous_insert.get("notes", [])
        and (
            "successor_ambiguity_pause" in ambiguous_wait.get("notes", [])
            or "successor_distribution_review" in ambiguous_reread.get("notes", [])
        ),
        "decisive_insert_stronger_than_ambiguous_insert": float(decisive_insert.get("drive", 0.0) or 0.0)
        > float(ambiguous_insert.get("drive", 0.0) or 0.0),
        "ambiguous_wait_or_reread_competes": max(
            float(ambiguous_wait.get("drive", 0.0) or 0.0),
            float(ambiguous_reread.get("drive", 0.0) or 0.0),
        )
        >= float(ambiguous_insert.get("drive", 0.0) or 0.0) * 0.72,
        "tail_repetition_delete_candidate": bool(cleanup_delete)
        and "draft_tail_repetition_cleanup" in cleanup_delete.get("notes", []),
        "cleanup_reread_or_delete_competes": max(
            float(cleanup_delete.get("drive", 0.0) or 0.0),
            float(cleanup_reread.get("drive", 0.0) or 0.0),
        )
        >= 0.32,
        "runtime_tail_delete_happens_or_candidate_visible": bool(runtime_delete_events)
        or any(
            candidate.get("action_id") == "action::text_delete"
            and "draft_tail_repetition_cleanup" in list(candidate.get("notes", []) or [])
            for row in runtime_cleanup["rows"]
            for candidate in list(row.get("candidate_rows", []) or [])
        ),
        "text_action_kept_anchor_non_core": bool(learning_boundary.get("text_action_kept_anchor_non_core", False)),
        "text_action_enters_state_field": bool(learning_boundary.get("text_action_enters_state_field", False)),
        "full_sa_learning_allows_text_action": bool(learning_boundary.get("full_sa_learning_allows_text_action", False)),
        "action_feedback_excluded_from_pressure_learning": bool(learning_boundary.get("action_feedback_excluded_from_pressure_learning", False)),
        "no_sentence_hardcode_notes": not hardcoded_note_found,
    }
    payload = {
        "schema_id": "runtime_draft_satisfaction_local_edit/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "humanlike_behavior_window_ticks": "5-10",
            "meaning": "strong successors may flow into writing; ambiguous successors should pause/reread/settle",
        },
        "scenarios": {
            "decisive_successor": decisive,
            "ambiguous_successor": ambiguous,
            "tail_cleanup_plan": cleanup_plan,
            "runtime_tail_cleanup": runtime_cleanup,
        },
        "learning_boundary": learning_boundary,
        "summary": {
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "decisive_insert_drive": decisive_insert.get("drive", 0.0),
            "ambiguous_insert_drive": ambiguous_insert.get("drive", 0.0),
            "ambiguous_wait_drive": ambiguous_wait.get("drive", 0.0),
            "ambiguous_reread_drive": ambiguous_reread.get("drive", 0.0),
            "cleanup_delete_drive": cleanup_delete.get("drive", 0.0),
            "runtime_delete_events": runtime_delete_events[:8],
            "meaning": (
                "AP can separate clear successor flow from ambiguous successor hesitation, "
                "and can form local cleanup actions from draft state rather than sentence scripts."
            ),
        },
    }
    if output_path is not None:
        Path(output_path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload
