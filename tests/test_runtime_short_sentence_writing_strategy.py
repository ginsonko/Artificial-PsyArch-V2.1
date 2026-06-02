from __future__ import annotations

from experiments.runtime_short_sentence_writing_strategy import run_runtime_short_sentence_writing_strategy_experiment


def test_runtime_short_sentence_writing_strategy_passes() -> None:
    payload = run_runtime_short_sentence_writing_strategy_experiment()
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_expected_token_becomes_internal_insert_without_fixed_sentence() -> None:
    payload = run_runtime_short_sentence_writing_strategy_experiment()
    rows = payload["rows"]
    assert any(
        candidate["action_id"] == "action::text_insert"
        and "draft_expected_token_write" in candidate["notes"]
        for row in rows
        for candidate in row["candidate_rows"]
    )
    assert payload["summary"]["pass_conditions"]["insert_token_comes_from_expected_token"]
    assert payload["summary"]["pass_conditions"]["no_sentence_hardcode_notes"]


def test_draft_lifecycle_contains_pause_or_reread_and_commit_boundary() -> None:
    payload = run_runtime_short_sentence_writing_strategy_experiment()
    assert payload["summary"]["first_insert_tick"] is not None
    assert payload["summary"]["first_reread_tick"] is not None
    assert payload["summary"]["first_reread_tick"] <= payload["summary"]["first_insert_tick"] + 8
    assert payload["summary"]["pass_conditions"]["draft_commit_ready_candidate"]
    assert payload["summary"]["pass_conditions"]["commit_boundary_respected"]


def test_text_action_enters_state_field_for_short_sentence_strategy() -> None:
    payload = run_runtime_short_sentence_writing_strategy_experiment()
    boundary = payload["learning_boundary"]
    assert boundary["text_action_kept_anchor_non_core"]
    assert boundary["text_action_enters_state_field"]
    assert boundary["full_sa_learning_allows_text_action"]
    assert boundary["action_feedback_excluded_from_pressure_learning"]
