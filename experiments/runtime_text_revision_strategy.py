from __future__ import annotations

import json
from pathlib import Path

from experiments.acceptance_suite import _clone_memory
from core.runtime.engine import APV21Runtime


def _action_ids(trace: dict) -> list[str]:
    return [
        str(row.get("action_id", "") or "")
        for row in list((trace.get("action", {}) or {}).get("selected_actions", []) or [])
        if str(row.get("action_id", "") or "")
    ]


def _candidate_rows(trace: dict) -> list[dict]:
    rows = []
    for row in list((trace.get("action", {}) or {}).get("candidates", []) or []):
        if not isinstance(row, dict):
            continue
        action_id = str(row.get("action_id", "") or "")
        if action_id not in {"action::text_reread", "action::text_replace", "action::replay_recent_context"}:
            continue
        rows.append(
            {
                "action_id": action_id,
                "drive": row.get("drive", 0.0),
                "base_drive": row.get("base_drive", 0.0),
                "source": str(row.get("source", "") or ""),
                "params": dict(row.get("params", {}) or {}),
                "notes": list(row.get("notes", []) or [])[:12],
                "predicted_outcome": dict(row.get("predicted_outcome", {}) or {}),
            }
        )
    return rows


def _text_domain(trace: dict) -> dict:
    for row in list(((trace.get("action", {}) or {}).get("competition_trace", {}) or {}).get("domains", []) or []):
        if str(row.get("conflict_domain", "") or "") == "single_text_buffer_edit":
            return dict(row)
    return {}


def _memory_learning_boundary(runtime: APV21Runtime, trace: dict) -> dict:
    output_items = list((trace.get("text_output", {}) or {}).get("output_items", []) or [])
    if output_items:
        runtime.memory.write_snapshot(
            tick_index=999,
            memory_kind="state",
            items=output_items,
            focus_labels=[str(item.get("sa_label", "") or "") for item in output_items[:2]],
            source_text="p1d runtime text revision trace",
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


def run_runtime_text_revision_strategy_experiment(output_path: str | Path | None = None) -> dict:
    """
    Validate the runtime-level humanlike text revision loop.

    The experiment intentionally trains a small sequence and then supplies a
    slip-like output. It does not assert a hard-coded token rule; it checks that
    generic write_mismatch evidence raises revision pressure, enters action
    competition, and produces an auditable reread/revise trace inside the
    5-10 tick humanlike observation window.
    """

    trainer = APV21Runtime()
    for _ in range(6):
        trainer.process_text_tick("3")
        trainer.process_text_tick("0")
        trainer.process_text_tick("3")

    runtime = _clone_memory(trainer)
    rows = []
    first_revision_tick = None
    for idx, token in enumerate(["0", "3", "", "", "", "", ""]):
        trace = runtime.process_text_tick(token, memory_bootstrap=(token == ""), trace_mode="debug")
        text_output = dict(trace.get("text_output", {}) or {})
        revision_now = bool(text_output.get("revision_detected", False)) or bool(text_output.get("revision_events", []))
        if first_revision_tick is None and revision_now:
            first_revision_tick = idx
        rows.append(
            {
                "tick": idx,
                "input": token,
                "selected_actions": _action_ids(trace),
                "candidate_rows": _candidate_rows(trace),
                "text_domain": _text_domain(trace),
                "visible_text": str(text_output.get("visible_text", "") or ""),
                "expected_token": str(text_output.get("expected_token", "") or ""),
                "recent_events": list(text_output.get("recent_events", []) or [])[:6],
                "revision_events": list(text_output.get("revision_events", []) or [])[:6],
                "revision_detected": bool(text_output.get("revision_detected", False)),
                "feelings": dict((trace.get("cognitive_feelings", {}) or {}).get("channels", {}) or {}),
            }
        )

    final_trace = trace
    learning_boundary = _memory_learning_boundary(runtime, final_trace)
    mismatch_rows = [
        row
        for row in rows
        for event in list(row.get("recent_events", []) or [])
        if str(event.get("event_type", "") or "") == "write_mismatch"
    ]
    pressure_candidate_rows = [
        candidate
        for row in rows
        for candidate in list(row.get("candidate_rows", []) or [])
        if "output_side_revision_pressure" in list(candidate.get("notes", []) or [])
    ]
    selected_revision_rows = [
        row
        for row in rows
        if any(action_id in {"action::text_reread", "action::text_replace", "action::replay_recent_context"} for action_id in row.get("selected_actions", []))
    ]
    revision_rows = [row for row in rows if bool(row.get("revision_detected", False)) or row.get("revision_events")]
    hardcoded_note_markers = {
        "hardcoded",
        "fixed_sequence",
        "fixed_sentence",
        "token_0_to_3",
        "sequence_303_rule",
    }
    hardcoded_note_found = any(
        any(any(marker in str(note).lower() for marker in hardcoded_note_markers) for note in candidate.get("notes", []))
        for row in rows
        for candidate in row.get("candidate_rows", [])
    )

    pass_conditions = {
        "write_mismatch_observed": bool(mismatch_rows),
        "output_side_revision_pressure_candidate": bool(pressure_candidate_rows),
        "revision_related_action_selected": bool(selected_revision_rows),
        "revision_happens_within_humanlike_window": first_revision_tick is not None and first_revision_tick <= 6,
        "revision_event_is_in_place_edit": bool(revision_rows)
        and any(event.get("from_token") and event.get("to_token") for row in revision_rows for event in row.get("revision_events", [])),
        "text_action_kept_anchor_non_core": bool(learning_boundary.get("text_action_kept_anchor_non_core", False)),
        "text_action_enters_state_field": bool(learning_boundary.get("text_action_enters_state_field", False)),
        "full_sa_learning_allows_text_action": bool(learning_boundary.get("full_sa_learning_allows_text_action", False)),
        "action_feedback_excluded_from_pressure_learning": bool(learning_boundary.get("action_feedback_excluded_from_pressure_learning", False)),
        "no_sequence_hardcode_notes": not hardcoded_note_found,
    }
    payload = {
        "schema_id": "runtime_text_revision_strategy/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "engineering_signal_window_ticks": "1-2",
            "humanlike_behavior_window_ticks": "5-10",
            "meaning": "single_tick_nonresponse_is_not_failure; trend and trace are judged across a humanlike window",
        },
        "scenario": {
            "training_sequence": ["3", "0", "3"],
            "training_repeats": 6,
            "test_sequence": ["0", "3", "", "", "", "", ""],
            "note": "tokens are a compact slip scenario; planner logic uses generic write_mismatch and expected token fields",
        },
        "rows": rows,
        "learning_boundary": learning_boundary,
        "summary": {
            "first_revision_tick": first_revision_tick,
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "meaning": (
                "runtime output mismatch becomes revision pressure; AP can select memory replay/reread-like "
                "actions and revise the internal draft without hard-coded sequence rules"
            ),
        },
    }
    if output_path is not None:
        Path(output_path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload
