from __future__ import annotations

from experiments.needle_long_consequence_prediction import run_needle_long_consequence_prediction_experiment


def test_needle_long_consequence_prediction_suite_passes() -> None:
    payload = run_needle_long_consequence_prediction_experiment()
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_long_consequence_beats_local_stab_while_local_path_remains_recallable() -> None:
    payload = run_needle_long_consequence_prediction_experiment()
    reset = payload["reset_probe"]
    local = payload["local_path_probe"]
    masses = reset["masses"]

    assert reset["bn_top_is_long_context"]
    assert masses["long_consequence_virtual"] > masses["local_stab_virtual"]
    assert masses["neutral_virtual"] < masses["long_consequence_virtual"]
    assert local["local_context_rank"]
    assert local["masses"]["local_stab_virtual"] > 0.0


def test_cstar_fatigue_preserves_pain_virtual_energy() -> None:
    payload = run_needle_long_consequence_prediction_experiment()
    fatigue = payload["fatigue_probe"]
    reset_masses = payload["reset_probe"]["masses"]

    assert fatigue["cstar_trace"]["energy_semantics"] == "same_label_sum_means_prediction_strength_not_occurrence_count"
    assert not fatigue["cstar_trace"]["budget_warnings"]
    assert set(fatigue["fatigue_update_labels"]) & {"text::pain", "feeling::pressure", "action::avoid"}
    assert fatigue["pain_virtual_preserved"] == reset_masses["pain_virtual"]
    assert fatigue["pain_fatigue"] > 0.0


def test_long_consequence_dominance_improves_over_training_window() -> None:
    payload = run_needle_long_consequence_prediction_experiment()
    trend = payload["trend"]

    assert trend["second_half_dominance_avg"] > trend["first_half_dominance_avg"]
    assert trend["final_long_virtual"] > trend["final_local_stab_virtual"]
    assert trend["final_pain_virtual"] > 0.0
