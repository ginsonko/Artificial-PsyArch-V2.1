from __future__ import annotations

from experiments.energy_learning_stability import run_energy_learning_stability_experiment


def test_energy_learning_stability_suite_passes() -> None:
    payload = run_energy_learning_stability_experiment()
    assert payload["summary"]["passed"]


def test_energy_learning_noise_stays_below_repeated_real_evidence() -> None:
    payload = run_energy_learning_stability_experiment()
    scenarios = payload["scenarios"]
    stable = scenarios["repeated_positive_evidence"]["final_score"]
    noise = scenarios["low_energy_noise_bounded"]["final_score"]
    assert 0.0 <= noise < stable


def test_energy_learning_anchor_structure_does_not_drift() -> None:
    payload = run_energy_learning_stability_experiment()
    anchor = payload["scenarios"]["anchor_relation_stability"]
    assert anchor["before_ab"] == anchor["after_ab"]
    assert anchor["before_ba"] == anchor["after_ba"]
    assert anchor["anchor_to_abnormal"] == 0.0


def test_energy_learning_multi_anchor_ratio_is_preserved() -> None:
    payload = run_energy_learning_stability_experiment()
    ratio = payload["scenarios"]["multi_anchor_ratio"]
    assert ratio["ratio_ok"]
    assert ratio["anchor_a_to_subject"] == 0.0
    assert ratio["anchor_b_to_subject"] == 0.0
