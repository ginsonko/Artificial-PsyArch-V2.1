from __future__ import annotations

from experiments.needle_action_tendency_closure import run_needle_action_tendency_closure_experiment


def test_needle_action_tendency_closure_suite_passes() -> None:
    payload = run_needle_action_tendency_closure_experiment()
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_predicted_action_sa_becomes_memory_drive_candidate() -> None:
    payload = run_needle_action_tendency_closure_experiment()
    before = payload["before_feedback"]

    assert payload["reset_masses"]["avoid_virtual"] > 0.0
    assert payload["reset_masses"]["withdraw_virtual"] > 0.0
    assert "drive_source::memory_predicted_action" in before["avoid"]["notes"]
    assert "drive_source::memory_predicted_action" in before["withdraw"]["notes"]
    assert before["avoid"]["drive"] > 0.0


def test_action_prediction_payload_and_state_field_are_first_class() -> None:
    payload = run_needle_action_tendency_closure_experiment()
    boundary = payload["payload_boundary"]

    assert {"action::avoid", "action::withdraw"}.issubset(set(boundary["state_field_action_labels"]))
    assert {"action::avoid", "action::withdraw"}.issubset(set(boundary["payload_action_labels"]))
    assert boundary["anchor_external_labels"]
    assert boundary["policy"] == "action_sa_is_first_class_state_field_and_prediction_payload;core_items_is_anchor_compat_view"


def test_successful_feedback_promotes_avoid_without_pain_rule() -> None:
    payload = run_needle_action_tendency_closure_experiment()
    before = payload["before_feedback"]["avoid"]
    after = payload["after_feedback"]["avoid"]

    assert after["drive"] > before["drive"]
    assert after["outcome_drive_bias"] > 0.0
    assert after["outcome_memory_estimate"]["support"] > 0.0
    assert "action::avoid" in payload["after_feedback"]["selected_action_ids"]


def test_local_stab_path_remains_available() -> None:
    payload = run_needle_action_tendency_closure_experiment()

    assert payload["local_masses"]["local_stab_virtual"] > 0.0
    assert payload["local_masses"]["avoid_virtual"] < payload["reset_masses"]["avoid_virtual"]
