from __future__ import annotations

from experiments.p1j18_continuous_interruption_recovery import run_p1j18_continuous_interruption_recovery


def test_p1j18_continuous_interruption_recovery_experiment_passes(tmp_path) -> None:
    result = run_p1j18_continuous_interruption_recovery(output_dir=tmp_path / "p1j18")
    assert result["summary"]["passed"], result["pass_conditions"]


def test_runtime_probe_shows_quiet_window_unfinished_recall() -> None:
    result = run_p1j18_continuous_interruption_recovery()
    runtime = result["runtime_probe"]
    quiet_ticks = [tick for tick in runtime["ticks"] if tick["phase"] == "quiet"]

    assert runtime["conditions"]["runtime_quiet_window_has_memory_action"]
    assert runtime["conditions"]["runtime_quiet_window_has_unfinished_recall_candidate"]
    assert runtime["conditions"]["runtime_quiet_window_recalls_alpha"]
    assert 5 <= runtime["first_recovery_tick"] <= 10
    assert any(
        "unfinished_soft_recovery" == candidate.get("recall_mode")
        for tick in quiet_ticks
        for candidate in tick.get("candidate_actions", [])
    )


def test_mechanism_probe_separates_true_interruption_from_soft_recovery() -> None:
    result = run_p1j18_continuous_interruption_recovery()
    mechanism = result["mechanism_probe"]
    conditions = mechanism["conditions"]

    assert conditions["focus_interruption_recorded"]
    assert conditions["focus_resumption_recorded"]
    assert conditions["ordinary_no_param_can_prefer_alarm"]
    assert conditions["unfinished_mark_stored"]
    assert conditions["unfinished_no_param_restores_alpha"]
    assert conditions["unfinished_boost_visible"]
    assert conditions["unfinished_boost_decays"]


def test_boredom_control_is_counterpart_not_failure() -> None:
    result = run_p1j18_continuous_interruption_recovery()
    boredom = result["mechanism_probe"]["boredom_control"]["channels"]

    assert boredom["boredom"] > boredom["fulfillment"]
    assert result["pass_conditions"]["mechanism_boost_decays_and_boredom_control"]
    assert result["pass_conditions"]["no_forced_task_queue"]
