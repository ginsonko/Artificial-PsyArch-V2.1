from __future__ import annotations

from experiments.slow_thought_text_editor_closure import run_slow_thought_text_editor_closure_experiment


def test_slow_thought_text_editor_closure_suite_passes() -> None:
    payload = run_slow_thought_text_editor_closure_experiment()
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_focus_continuation_interruption_resumption_and_replay_governance() -> None:
    payload = run_slow_thought_text_editor_closure_experiment()
    conditions = payload["summary"]["pass_conditions"]
    assert conditions["focus_continuation_query_exists"]
    assert conditions["interruption_recorded"]
    assert conditions["resumption_recorded"]
    assert conditions["replay_candidate_and_cooldown"]
    assert conditions["replay_query_rows_are_damped"]


def test_text_editor_revises_mismatch_and_supports_cursor_span_editing() -> None:
    payload = run_slow_thought_text_editor_closure_experiment()
    text = payload["text_action"]
    assert text["mismatch"]["recent_events"][0]["event_type"] == "write_mismatch"
    assert text["revise"]["visible_text"] == "apple"
    assert text["revise"]["revision_events"]
    assert text["commit"]["output_items"][0]["sa_label"] == "text_action::commit"
    assert text["span_edit"]["after_replace"] == "1230"
    assert text["span_edit"]["after_delete"] == "10"


def test_action_feedback_shapes_text_replace_drive_without_concept_pollution() -> None:
    payload = run_slow_thought_text_editor_closure_experiment()
    estimate = payload["action_learning"]["outcome_estimate"]
    assert estimate["support"] > 0.0
    assert estimate["success_count"] >= 1
    assert estimate["drive_bias"] > 0.0

    memory = payload["memory"]
    assert any(label.startswith("text_action::") for label in memory["snapshot_all_labels"])
    assert not any(label.startswith("text_action::") for label in memory["snapshot_core_labels"])
    assert any(label.startswith("text_action::") for label in memory["snapshot_state_field_labels"])
    assert "action_feedback::text_replace" in memory["snapshot_all_labels"]
    assert "action_feedback::text_replace" not in memory["snapshot_core_labels"]
    assert "action_feedback::text_replace" in memory["snapshot_state_field_labels"]
    assert any(
        event["source"].startswith("text_action::") or event["target"].startswith("text_action::")
        for event in memory["energy_learning_last_events"]
    )
    for event in memory["energy_learning_last_events"]:
        assert not event["source"].startswith("action_feedback::")
        assert not event["target"].startswith("action_feedback::")


def test_revision_episode_can_be_recalled_and_predicts_successor() -> None:
    payload = run_slow_thought_text_editor_closure_experiment()
    bn_rows = payload["memory"]["bn_rows"]
    cn_rows = payload["memory"]["cn_rows"]
    assert "revision episode" in bn_rows[0]["source_text"]
    predicted = [label for row in cn_rows for label in row["predicted_labels"]]
    assert "text::revision_done" in predicted
    assert "signal::reward::revision_success" in predicted
