from __future__ import annotations

from experiments.action_outcome_learning import run_action_outcome_learning_experiment


def test_action_outcome_learning_suite_passes() -> None:
    payload = run_action_outcome_learning_experiment()
    assert payload["summary"]["passed"]


def test_repeated_failure_suppresses_action_drive() -> None:
    payload = run_action_outcome_learning_experiment()
    scenario = payload["scenarios"]["repeated_failure_suppresses_drive"]
    assert scenario["failure_count"] >= 8
    assert scenario["final_drive_bias"] < 0.0
    assert scenario["candidate_outcome_drive_bias"] < 0.0


def test_repeated_success_promotes_action_drive() -> None:
    payload = run_action_outcome_learning_experiment()
    scenario = payload["scenarios"]["repeated_success_promotes_drive"]
    assert scenario["success_count"] >= 8
    assert scenario["final_drive_bias"] > 0.0
    assert scenario["candidate_outcome_drive_bias"] > 0.0


def test_punishment_feedback_is_virtual_drive_shaping() -> None:
    payload = run_action_outcome_learning_experiment()
    scenario = payload["scenarios"]["punishment_feedback_is_virtual_drive_shaping"]
    assert scenario["real_energy"] == 0.0
    assert scenario["virtual_energy"] > 0.0
    assert scenario["outcome_drive_bias"] < 0.0
