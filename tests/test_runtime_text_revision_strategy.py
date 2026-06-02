from __future__ import annotations

from experiments.runtime_text_revision_strategy import run_runtime_text_revision_strategy_experiment


def test_runtime_text_revision_strategy_passes() -> None:
    payload = run_runtime_text_revision_strategy_experiment()
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_output_mismatch_builds_revision_pressure_without_sequence_hardcode() -> None:
    payload = run_runtime_text_revision_strategy_experiment()
    rows = payload["rows"]
    assert any(
        "output_side_revision_pressure" in candidate["notes"]
        for row in rows
        for candidate in row["candidate_rows"]
    )
    assert payload["summary"]["pass_conditions"]["no_sequence_hardcode_notes"]


def test_revision_occurs_inside_humanlike_window_and_changes_buffer() -> None:
    payload = run_runtime_text_revision_strategy_experiment()
    assert payload["summary"]["first_revision_tick"] <= 6
    revision_rows = [row for row in payload["rows"] if row["revision_detected"] or row["revision_events"]]
    assert revision_rows
    assert any(event.get("from_token") and event.get("to_token") for row in revision_rows for event in row["revision_events"])


def test_text_action_enters_full_sa_state_field() -> None:
    payload = run_runtime_text_revision_strategy_experiment()
    boundary = payload["learning_boundary"]
    assert boundary["text_action_kept_anchor_non_core"]
    assert boundary["text_action_enters_state_field"]
    assert boundary["full_sa_learning_allows_text_action"]
    assert boundary["action_feedback_excluded_from_pressure_learning"]
