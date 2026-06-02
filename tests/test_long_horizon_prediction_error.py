from __future__ import annotations

from experiments.long_horizon_prediction_error import run_long_horizon_prediction_error_experiment


def test_long_horizon_prediction_error_suite_passes() -> None:
    payload = run_long_horizon_prediction_error_experiment()
    assert payload["summary"]["passed"]


def test_prediction_error_trend_improves_after_repeated_experience() -> None:
    payload = run_long_horizon_prediction_error_experiment()
    trend = payload["trend"]
    assert trend["final_error"] < trend["initial_error"]
    assert trend["second_half_error_avg"] < trend["first_half_error_avg"]
    assert trend["final_correct_virtual"] > trend["initial_correct_virtual"]


def test_calm_reset_recalls_target_b_and_c_successor() -> None:
    payload = run_long_horizon_prediction_error_experiment()
    reset = payload["reset_probe"]
    assert reset["bn_top_is_target"]
    assert reset["cn_predicts_target_good"]
    assert reset["cn_predicts_outcome_ok"]
    assert payload["training"]["latest_memory_tick_before_calm"] == payload["training"]["latest_memory_tick_after_calm"]


def test_prediction_pressure_learning_evidence_accumulates() -> None:
    payload = run_long_horizon_prediction_error_experiment()
    training = payload["training"]
    assert training["target_support_by_episode"][-1] > training["target_support_by_episode"][0]
    assert training["negative_support_by_episode"][-1] > training["negative_support_by_episode"][0]
    reset = payload["reset_probe"]
    assert reset["target_similarity"] > reset["noise_similarity"]
    assert reset["target_similarity"] > reset["distractor_similarity"]
    assert reset["negative_similarity"] < 0.0
