from __future__ import annotations

from experiments.bc_noisy_learning_recall import run_bc_noisy_learning_recall_experiment


def test_bc_noisy_learning_recall_suite_passes() -> None:
    payload = run_bc_noisy_learning_recall_experiment()
    assert payload["summary"]["passed"]


def test_noisy_learning_recalls_b_and_c_after_calm_reset() -> None:
    payload = run_bc_noisy_learning_recall_experiment()
    reset = payload["reset_query"]
    assert "target_context" in reset["bn"][0]["source_text"]
    predicted = [label for row in reset["cn"] for label in row["predicted_labels"]]
    assert "text::target_good" in predicted
    assert "text::outcome_ok" in predicted


def test_bc_pressure_learning_moves_correct_and_wrong_relations_in_expected_directions() -> None:
    payload = run_bc_noisy_learning_recall_experiment()
    training = payload["training"]
    assert training["target_support_by_episode"][-1] > training["target_support_by_episode"][0]
    assert training["negative_support_by_episode"][-1] > training["negative_support_by_episode"][0]
    reset = payload["reset_query"]
    assert reset["target_similarity"] > reset["noise_similarity"]
    assert reset["negative_similarity"] < 0.0
    assert reset["target_evidence"]["positive_raw"] > reset["noise_evidence"]["positive_raw"]
    assert reset["negative_evidence"]["negative_raw"] > 0.0


def test_structured_learning_events_cover_bc_memory_layers() -> None:
    payload = run_bc_noisy_learning_recall_experiment()
    structured = payload["structured_learning_events"]
    total_by_type = structured["total_by_type"]
    assert total_by_type["prediction_error_positive"] > 0
    assert total_by_type["prediction_error_negative"] > 0
    assert total_by_type["order_transition"] > 0
    assert structured["total_by_layer"]["content_recognition_embedding"] > 0
    assert structured["total_by_layer"]["relation_order_embedding"] > 0
