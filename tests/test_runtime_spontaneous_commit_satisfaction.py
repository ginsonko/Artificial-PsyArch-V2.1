from __future__ import annotations

from experiments.runtime_spontaneous_commit_satisfaction import run_runtime_spontaneous_commit_satisfaction_experiment


def test_runtime_spontaneous_commit_satisfaction_passes() -> None:
    payload = run_runtime_spontaneous_commit_satisfaction_experiment()
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_habit_and_task_anchor_raise_commit_without_external_send() -> None:
    payload = run_runtime_spontaneous_commit_satisfaction_experiment()
    summary = payload["summary"]
    assert summary["habit_commit_drive"] > summary["baseline_commit_drive"]
    assert summary["anchored_commit_drive"] > summary["taskless_commit_drive"]
    assert payload["summary"]["pass_conditions"]["commit_boundary_is_internal_not_real_send"]


def test_strong_successor_and_risk_counter_commit_readiness() -> None:
    payload = run_runtime_spontaneous_commit_satisfaction_experiment()
    summary = payload["summary"]
    assert summary["continuation_insert_drive"] > summary["continuation_commit_drive"]
    assert payload["summary"]["pass_conditions"]["risk_suppresses_or_reviews_commit"]


def test_p1g_text_action_enters_full_sa_state_field() -> None:
    payload = run_runtime_spontaneous_commit_satisfaction_experiment()
    boundary = payload["learning_boundary"]
    assert boundary["text_action_kept_anchor_non_core"]
    assert boundary["text_action_enters_state_field"]
    assert boundary["full_sa_learning_allows_text_action"]
    assert boundary["action_feedback_excluded_from_pressure_learning"]
