from __future__ import annotations

from pathlib import Path

import pytest

from experiments.p1i_long_run_evidence_curriculum import run_p1i_long_run_evidence_curriculum


@pytest.fixture(scope="module")
def p1i3_result(tmp_path_factory):
    root = tmp_path_factory.mktemp("p1i3") / "run"
    return run_p1i_long_run_evidence_curriculum(output_dir=root)


def test_p1i3_long_run_evidence_curriculum_passes(p1i3_result) -> None:
    assert p1i3_result["passed"] is True, p1i3_result["pass_conditions"]
    assert all(row["passed"] for row in p1i3_result["sub_experiments"])


def test_p1i3_prediction_error_and_cstar_trends_are_visible(p1i3_result) -> None:
    trends = p1i3_result["unified_metrics"]["prediction_trends"]
    assert {row["name"] for row in trends} == {
        "long_horizon_prediction_error",
        "continuous_multimodal_prediction_error",
    }
    for row in trends:
        assert row["final_error"] < row["initial_error"]
        assert row["second_half_error_avg"] < row["first_half_error_avg"]
        assert row["final_correct_virtual"] > row["initial_correct_virtual"]
        assert row["final_correct_virtual"] > row["final_top1_correct_virtual"]
        assert row["final_wrong_virtual"] < row["final_correct_virtual"]


def test_p1i3_calm_reset_and_noise_learning_are_preserved(p1i3_result) -> None:
    calm = p1i3_result["unified_metrics"]["calm_reset"]
    assert calm["reset_bn_top_is_target"]
    assert calm["predicts_safe_successor"]
    assert calm["predicts_reward"]
    assert calm["calm_no_new_state_snapshot"]

    bc = p1i3_result["unified_metrics"]["bc_noise_learning"]
    assert bc["bn_recall_prefers_target"]
    assert bc["cn_predicts_target_good"]
    assert bc["cn_predicts_outcome_ok"]
    assert bc["target_support_grew"]
    assert bc["negative_support_grew"]


def test_p1i3_reports_read_only_boundary_and_output_files(p1i3_result) -> None:
    assert p1i3_result["cognition_feedback"] == "none"
    assert p1i3_result["energy_semantics"] == "cstar_virtual_energy_means_prediction_strength_under_fixed_budget_not_occurrence_count"
    output_paths = p1i3_result["output_paths"]
    assert Path(output_paths["json"]).exists()
    assert Path(output_paths["report"]).exists()
    report = Path(output_paths["report"]).read_text(encoding="utf-8")
    assert "P1-I-3" in report
    assert "C* virtual energy" in report
