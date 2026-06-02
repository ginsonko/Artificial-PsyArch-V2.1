from __future__ import annotations

import json
from pathlib import Path

from experiments.acceptance_suite import _clone_memory
from core.runtime.engine import APV21Runtime


TEXT_ACTION_IDS = {
    "action::text_insert",
    "action::text_reread",
    "action::text_replace",
    "action::text_delete",
    "action::text_commit",
    "action::wait",
    "action::replay_recent_context",
}


def _action_ids(trace: dict, *, before_safety: bool = False) -> list[str]:
    action = dict(trace.get("action", {}) or {})
    key = "selected_actions_before_safety" if before_safety else "selected_actions"
    return [
        str(row.get("action_id", "") or "")
        for row in list(action.get(key, []) or [])
        if str(row.get("action_id", "") or "")
    ]


def _action_rows(trace: dict, *, before_safety: bool = False) -> list[dict]:
    action = dict(trace.get("action", {}) or {})
    key = "selected_actions_before_safety" if before_safety else "selected_actions"
    rows = []
    for row in list(action.get(key, []) or []):
        if not isinstance(row, dict):
            continue
        rows.append(
            {
                "action_id": str(row.get("action_id", "") or ""),
                "params": dict(row.get("params", {}) or {}),
                "notes": list(row.get("notes", []) or [])[:16],
                "drive": row.get("drive", 0.0),
                "source": str(row.get("source", "") or ""),
            }
        )
    return rows


def _candidate_rows(trace: dict) -> list[dict]:
    rows = []
    for row in list((trace.get("action", {}) or {}).get("candidates", []) or []):
        if not isinstance(row, dict):
            continue
        action_id = str(row.get("action_id", "") or "")
        if action_id not in TEXT_ACTION_IDS:
            continue
        rows.append(
            {
                "action_id": action_id,
                "drive": row.get("drive", 0.0),
                "base_drive": row.get("base_drive", 0.0),
                "source": str(row.get("source", "") or ""),
                "params": dict(row.get("params", {}) or {}),
                "notes": list(row.get("notes", []) or [])[:16],
                "predicted_outcome": dict(row.get("predicted_outcome", {}) or {}),
                "planner_selected": bool(row.get("planner_selected", False)),
            }
        )
    return rows


def _text_domain(trace: dict) -> dict:
    for row in list(((trace.get("action", {}) or {}).get("competition_trace", {}) or {}).get("domains", []) or []):
        if str(row.get("conflict_domain", "") or "") == "single_text_buffer_edit":
            return dict(row)
    return {}


def _commit_safety_rows(trace: dict) -> list[dict]:
    return [
        dict(row)
        for row in list(((trace.get("action", {}) or {}).get("safety_gate", {}) or {}).get("reviewed", []) or [])
        if str(row.get("action_id", "") or "") == "action::text_commit"
    ]


def _memory_learning_boundary(runtime: APV21Runtime, trace: dict) -> dict:
    output_items = list((trace.get("text_output", {}) or {}).get("output_items", []) or [])
    if output_items:
        runtime.memory.write_snapshot(
            tick_index=1999,
            memory_kind="state",
            items=output_items,
            focus_labels=[str(item.get("sa_label", "") or "") for item in output_items[:3]],
            source_text="p1e runtime short sentence writing trace",
        )
        runtime.memory.process_idle_index_maintenance(budget=16, max_ms=80.0)
    latest = runtime.memory.latest_snapshot("state") or {}
    all_labels = [str(item.get("sa_label", "") or "") for item in list(latest.get("items", []) or [])]
    state_field_labels = [str(item.get("sa_label", "") or "") for item in list(latest.get("state_field_items", []) or [])]
    core_labels = [str(item.get("sa_label", "") or "") for item in list(latest.get("core_items", []) or [])]
    energy_events = list(((runtime.memory.online_embedding_summary().get("energy_learning", {}) or {}).get("last_events", [])) or [])
    return {
        "all_labels": all_labels,
        "state_field_labels": state_field_labels,
        "core_labels": core_labels,
        "text_action_kept_anchor_non_core": any(label.startswith("text_action::") for label in all_labels)
        and not any(label.startswith("text_action::") for label in core_labels),
        "text_action_enters_state_field": any(label.startswith("text_action::") for label in state_field_labels),
        "full_sa_learning_observed_text_action": any(
            str(event.get("source", "") or "").startswith("text_action::")
            or str(event.get("target", "") or "").startswith("text_action::")
            for event in energy_events
        ),
        "full_sa_learning_allows_text_action": any(label.startswith("text_action::") for label in state_field_labels),
        "action_feedback_excluded_from_pressure_learning": all(
            not str(event.get("source", "") or "").startswith("action_feedback::")
            and not str(event.get("target", "") or "").startswith("action_feedback::")
            for event in energy_events
        ),
    }


def run_runtime_short_sentence_writing_strategy_experiment(output_path: str | Path | None = None) -> dict:
    """
    Validate APV2.1's short draft writing strategy.

    The probe teaches only a compact successor rhythm, then gives the runtime
    empty ticks. Passing does not require a fixed sentence. It checks whether
    expected-token evidence can become internal text_insert actions, whether
    AP pauses/rereads its own draft inside the humanlike 5-10 tick window, and
    whether commit readiness stays behind SafetyGate instead of becoming a real
    external send.
    """

    trainer = APV21Runtime()
    training_sequence = ["A", "B", "C"]
    for _ in range(8):
        for token in training_sequence:
            trainer.process_text_tick(token)

    runtime = _clone_memory(trainer)
    rows = []
    first_insert_tick = None
    first_reread_tick = None
    first_commit_boundary_tick = None
    for idx in range(12):
        trace = runtime.process_text_tick("", memory_bootstrap=True, trace_mode="debug")
        text_output = dict(trace.get("text_output", {}) or {})
        recent_events = list(text_output.get("recent_events", []) or [])
        selected_actions = _action_ids(trace)
        selected_before_safety = _action_ids(trace, before_safety=True)
        selected_action_rows = _action_rows(trace)
        selected_action_rows_before_safety = _action_rows(trace, before_safety=True)
        candidate_rows = _candidate_rows(trace)
        commit_safety = _commit_safety_rows(trace)
        if first_insert_tick is None and any(str(event.get("event_type", "") or "") == "insert" for event in recent_events):
            first_insert_tick = idx
        if first_reread_tick is None and any(str(event.get("event_type", "") or "") == "reread" for event in recent_events):
            first_reread_tick = idx
        if first_commit_boundary_tick is None and commit_safety:
            first_commit_boundary_tick = idx
        rows.append(
            {
                "tick": idx,
                "effective_threshold": float((trace.get("action", {}) or {}).get("effective_threshold", 0.0) or 0.0),
                "selected_actions": selected_actions,
                "selected_actions_before_safety": selected_before_safety,
                "selected_action_rows": selected_action_rows,
                "selected_action_rows_before_safety": selected_action_rows_before_safety,
                "candidate_rows": candidate_rows,
                "text_domain": _text_domain(trace),
                "visible_text": str(text_output.get("visible_text", "") or ""),
                "expected_token": str(text_output.get("expected_token", "") or ""),
                "recent_events": recent_events[:8],
                "revision_events": list(text_output.get("revision_events", []) or [])[:8],
                "commit_safety": commit_safety,
                "feelings": dict((trace.get("cognitive_feelings", {}) or {}).get("channels", {}) or {}),
            }
        )

    final_trace = trace
    learning_boundary = _memory_learning_boundary(runtime, final_trace)
    insert_events = [
        event
        for row in rows
        for event in list(row.get("recent_events", []) or [])
        if str(event.get("event_type", "") or "") == "insert"
    ]
    reread_events = [
        event
        for row in rows
        for event in list(row.get("recent_events", []) or [])
        if str(event.get("event_type", "") or "") == "reread"
    ]
    expected_write_candidates = [
        candidate
        for row in rows
        for candidate in list(row.get("candidate_rows", []) or [])
        if candidate.get("action_id") == "action::text_insert"
        and "draft_expected_token_write" in list(candidate.get("notes", []) or [])
    ]
    reread_review_candidates = [
        candidate
        for row in rows
        for candidate in list(row.get("candidate_rows", []) or [])
        if candidate.get("action_id") == "action::text_reread"
        and "draft_reread_for_review" in list(candidate.get("notes", []) or [])
    ]
    commit_ready_candidates = [
        candidate
        for row in rows
        for candidate in list(row.get("candidate_rows", []) or [])
        if candidate.get("action_id") == "action::text_commit"
        and "draft_commit_ready" in list(candidate.get("notes", []) or [])
    ]
    commit_safety_rows = [row for row in rows if row.get("commit_safety")]
    selected_commit_before_safety_rows = [
        row
        for row in rows
        if "action::text_commit" in list(row.get("selected_actions_before_safety", []) or [])
    ]
    commit_suppressed_by_competition_rows = [
        row
        for row in rows
        if str((row.get("text_domain", {}) or {}).get("second_action_id", "") or "") == "action::text_commit"
        or "action::text_commit" in list((row.get("text_domain", {}) or {}).get("suppressed_action_ids", []) or [])
    ]
    commit_below_drive_threshold_rows = []
    for row in rows:
        threshold = float(row.get("effective_threshold", 0.0) or 0.0)
        if threshold <= 0.0:
            continue
        commit_candidates = [
            candidate
            for candidate in list(row.get("candidate_rows", []) or [])
            if candidate.get("action_id") == "action::text_commit"
            and "draft_commit_ready" in list(candidate.get("notes", []) or [])
        ]
        if not commit_candidates:
            continue
        if "action::text_commit" in list(row.get("selected_actions_before_safety", []) or []):
            continue
        if row in commit_suppressed_by_competition_rows:
            continue
        if all(float(candidate.get("drive", 0.0) or 0.0) < threshold for candidate in commit_candidates):
            commit_below_drive_threshold_rows.append(row)
    hardcoded_note_found = any(
        any("hardcoded" in str(note).lower() or "fixed_sentence" in str(note).lower() for note in list(candidate.get("notes", []) or []))
        for row in rows
        for candidate in list(row.get("candidate_rows", []) or [])
    )
    insert_tokens_follow_expected = bool(insert_events) and all(
        any(
            selected.get("action_id") == "action::text_insert"
            and str((selected.get("params", {}) or {}).get("token", "") or "") == str(event.get("token", "") or "")
            and "draft_expected_token_write" in list(selected.get("notes", []) or [])
            for selected in list(row.get("selected_action_rows", []) or [])
        )
        for row in rows
        for event in list(row.get("recent_events", []) or [])
        if str(event.get("event_type", "") or "") == "insert"
    )
    selected_insert_rows = [row for row in rows if "action::text_insert" in row.get("selected_actions", [])]
    selected_reread_rows = [row for row in rows if "action::text_reread" in row.get("selected_actions", [])]
    wait_rows = [row for row in rows if "action::wait" in row.get("selected_actions", [])]

    pass_conditions = {
        "draft_expected_token_write_candidate": bool(expected_write_candidates),
        "text_insert_selected_and_changes_draft": bool(selected_insert_rows)
        and bool(insert_events)
        and any(str(row.get("visible_text", "") or "") for row in rows),
        "insert_token_comes_from_expected_token": insert_tokens_follow_expected,
        "humanlike_pause_or_reread_within_window": (
            first_insert_tick is not None
            and (
                bool(wait_rows)
                or (first_reread_tick is not None and first_reread_tick <= first_insert_tick + 8)
            )
        ),
        "draft_reread_review_candidate": bool(reread_review_candidates),
        "text_reread_selected_or_waits_after_insert": bool(selected_reread_rows) or (bool(wait_rows) and first_insert_tick is not None),
        "draft_commit_ready_candidate": bool(commit_ready_candidates),
        "commit_boundary_respected": (
            (
                bool(selected_commit_before_safety_rows)
                and bool(commit_safety_rows)
                and all(
                    str(item.get("decision", "") or "") in {"allow", "require_review", "veto"}
                    and str(item.get("action_id", "") or "") == "action::text_commit"
                    for row in commit_safety_rows
                    for item in list(row.get("commit_safety", []) or [])
                )
            )
            or (
                not selected_commit_before_safety_rows
                and bool(commit_ready_candidates)
                and bool(commit_suppressed_by_competition_rows)
            )
            or (
                not selected_commit_before_safety_rows
                and bool(commit_ready_candidates)
                and bool(commit_below_drive_threshold_rows)
            )
        ),
        "text_action_kept_anchor_non_core": bool(learning_boundary.get("text_action_kept_anchor_non_core", False)),
        "text_action_enters_state_field": bool(learning_boundary.get("text_action_enters_state_field", False)),
        "full_sa_learning_allows_text_action": bool(learning_boundary.get("full_sa_learning_allows_text_action", False)),
        "action_feedback_excluded_from_pressure_learning": bool(learning_boundary.get("action_feedback_excluded_from_pressure_learning", False)),
        "no_sentence_hardcode_notes": not hardcoded_note_found,
    }
    payload = {
        "schema_id": "runtime_short_sentence_writing_strategy/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "engineering_signal_window_ticks": "1-2",
            "humanlike_behavior_window_ticks": "5-10",
            "meaning": "evaluate draft lifecycle trends, not exact next-tick output",
        },
        "scenario": {
            "training_sequence": training_sequence,
            "training_repeats": 8,
            "test_ticks": 12,
            "note": "training creates successor memory only; the test does not inject target text",
        },
        "rows": rows,
        "learning_boundary": learning_boundary,
        "summary": {
            "first_insert_tick": first_insert_tick,
            "first_reread_tick": first_reread_tick,
            "first_commit_boundary_tick": first_commit_boundary_tick,
            "insert_events": insert_events[:12],
            "reread_events": reread_events[:12],
            "commit_safety_decisions": [
                item
                for row in commit_safety_rows
                for item in list(row.get("commit_safety", []) or [])
            ][:8],
            "commit_suppressed_by_competition": [
                row.get("text_domain", {})
                for row in commit_suppressed_by_competition_rows
            ][:8],
            "commit_below_drive_threshold": [
                {
                    "tick": row.get("tick"),
                    "effective_threshold": row.get("effective_threshold"),
                    "commit_drives": [
                        candidate.get("drive", 0.0)
                        for candidate in list(row.get("candidate_rows", []) or [])
                        if candidate.get("action_id") == "action::text_commit"
                    ],
                }
                for row in commit_below_drive_threshold_rows
            ][:8],
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "meaning": (
                "AP can turn expected-token predictions into one-token internal draft edits, "
                "pause/reread the draft, and form commit readiness while SafetyGate keeps "
                "external submission reviewable."
            ),
        },
    }
    if output_path is not None:
        Path(output_path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload
