from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from experiments.longrun2_integrated_evidence import run_longrun2_integrated_evidence


@pytest.fixture(scope="module")
def longrun2_result(tmp_path_factory):
    root = tmp_path_factory.mktemp("longrun2") / "run"
    return run_longrun2_integrated_evidence(
        output_dir=root,
        scenario_seeds=(0, 1),
        tick_count=96,
        sample_interval=32,
        min_required_ticks=96,
    )


def test_longrun2_integrated_evidence_passes(longrun2_result) -> None:
    assert longrun2_result["passed"] is True, longrun2_result["pass_conditions"]
    assert longrun2_result["cognition_feedback"] == "none"
    assert longrun2_result["summary"]["conditions_passed"] == longrun2_result["summary"]["conditions_total"]
    assert longrun2_result["summary"]["capabilities_passed"] == longrun2_result["summary"]["capability_count"]


def test_longrun2_capability_map_has_explanations(longrun2_result) -> None:
    capabilities = longrun2_result["capabilities"]
    assert {row["capability_id"] for row in capabilities} == {
        "prediction_and_attention",
        "short_term_memory",
        "interruption_recovery",
        "protective_action_tendency",
        "draft_satisfaction_commit",
    }
    for row in capabilities:
        assert row["passed"] is True, row
        assert row["plain_explanation"]
        assert row["philosophy"]
        assert row["proves"]
        assert row["does_not_prove"]
        assert row["metrics"]


def test_longrun2_key_metrics_are_humanlike(longrun2_result) -> None:
    by_id = {row["capability_id"]: row for row in longrun2_result["capabilities"]}
    attention = by_id["prediction_and_attention"]["metrics"]
    assert attention["total_ticks"] >= 192
    assert attention["stable_side_gaze_rate_avg"] <= attention["max_anomaly_side_gaze_rate_avg"]

    stm = by_id["short_term_memory"]["metrics"]
    assert stm["first_selected_items"] > 0
    assert stm["first_candidate_count"] >= stm["first_selected_items"]

    interruption = by_id["interruption_recovery"]["metrics"]
    assert interruption["first_runtime_recovery_tick"] >= 0

    needle = by_id["protective_action_tendency"]["metrics"]
    assert needle["avoid_drive_after"] > needle["avoid_drive_before"]

    commit = by_id["draft_satisfaction_commit"]["metrics"]
    assert commit["habit_commit_drive"] > commit["baseline_commit_drive"]
    assert commit["continuation_insert_drive"] > commit["continuation_commit_drive"]


def test_longrun2_outputs_artifacts(longrun2_result) -> None:
    paths = longrun2_result["output_paths"]
    for key in ("json", "html", "markdown", "capability_map", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"


def test_longrun2_public_report_contains_philosophy_and_boundaries(longrun2_result) -> None:
    html = Path(longrun2_result["output_paths"]["html"]).read_text(encoding="utf-8")
    markdown = Path(longrun2_result["output_paths"]["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "LongRun-2" in text
        assert "cognition_feedback = none" in text
        assert "不是同一 runtime 的小时级连续生命体长跑" in text
        assert "不是最终开放世界通用智能证明" in text
        assert "C* virtual energy" in text
        assert "不是发生次数" in text
        assert "内部行动节点 drive" in text
        assert "失败/边界区" in text
        assert "小白解释" in text
        assert "哲学解释" in text
        assert "???" not in text
        assert "涓" not in text
        assert "锟" not in text
