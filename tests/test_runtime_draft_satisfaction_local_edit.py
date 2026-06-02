from __future__ import annotations

from experiments.runtime_draft_satisfaction_local_edit import run_runtime_draft_satisfaction_local_edit_experiment


def test_runtime_draft_satisfaction_local_edit_passes() -> None:
    payload = run_runtime_draft_satisfaction_local_edit_experiment()
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_decisive_successor_is_more_write_ready_than_ambiguous_successor() -> None:
    payload = run_runtime_draft_satisfaction_local_edit_experiment()
    summary = payload["summary"]
    assert summary["decisive_insert_drive"] > summary["ambiguous_insert_drive"]
    assert payload["summary"]["pass_conditions"]["ambiguous_wait_or_reread_competes"]


def test_tail_repetition_creates_local_cleanup_without_sentence_hardcode() -> None:
    payload = run_runtime_draft_satisfaction_local_edit_experiment()
    assert payload["summary"]["pass_conditions"]["tail_repetition_delete_candidate"]
    assert payload["summary"]["pass_conditions"]["cleanup_reread_or_delete_competes"]
    assert payload["summary"]["pass_conditions"]["no_sentence_hardcode_notes"]


def test_p1f_text_action_enters_full_sa_state_field() -> None:
    payload = run_runtime_draft_satisfaction_local_edit_experiment()
    boundary = payload["learning_boundary"]
    assert boundary["text_action_kept_anchor_non_core"]
    assert boundary["text_action_enters_state_field"]
    assert boundary["full_sa_learning_allows_text_action"]
    assert boundary["action_feedback_excluded_from_pressure_learning"]
