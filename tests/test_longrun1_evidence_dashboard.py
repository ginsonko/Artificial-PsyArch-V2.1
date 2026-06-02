from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from experiments.longrun1_evidence_dashboard import run_longrun1_evidence_dashboard


@pytest.fixture(scope="module")
def longrun1_result(tmp_path_factory):
    root = tmp_path_factory.mktemp("longrun1") / "run"
    return run_longrun1_evidence_dashboard(
        output_dir=root,
        scenario_seeds=(0, 1),
        tick_count=96,
        sample_interval=24,
        min_required_ticks=96,
    )


def test_longrun1_dashboard_passes_and_preserves_boundaries(longrun1_result) -> None:
    assert longrun1_result["passed"] is True, longrun1_result["pass_conditions"]
    assert longrun1_result["cognition_feedback"] == "none"
    assert "external_world_disturbance" in longrun1_result["seed_semantics"]
    assert longrun1_result["summary"]["conditions_passed"] == longrun1_result["summary"]["conditions_total"]


def test_longrun1_prediction_baseline_is_visible(longrun1_result) -> None:
    baseline = longrun1_result["prediction_baseline"]
    assert baseline["passed"] is True
    trends = baseline["trends"]
    assert len(trends) >= 2
    for row in trends:
        assert row["final_error"] < row["initial_error"]
        assert row["final_correct_virtual"] > row["final_top1_correct_virtual"]


def test_longrun1_attention_episodes_are_seeded_read_only_runs(longrun1_result) -> None:
    episodes = longrun1_result["attention_episodes"]
    assert [row["scenario_seed"] for row in episodes] == [0, 1]
    for row in episodes:
        assert row["passed"] is True
        assert row["cognition_feedback"] == "none"
        assert row["tick_count"] >= 96
        assert row["stable_side_gaze_rate"] <= row["max_anomaly_side_gaze_rate"]
        assert row["sample_frame_count"] > 0
        assert Path(row["html_player_path"]).exists()
        assert Path(row["replay_json_path"]).exists()


def test_longrun1_outputs_dashboard_artifacts(longrun1_result) -> None:
    paths = longrun1_result["output_paths"]
    for key in ("json", "html", "markdown", "prediction_chart", "attention_chart", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"


def test_longrun1_public_copy_contains_required_boundaries(longrun1_result) -> None:
    html = Path(longrun1_result["output_paths"]["html"]).read_text(encoding="utf-8")
    markdown = Path(longrun1_result["output_paths"]["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "LongRun-1" in text
        assert "cognition_feedback = none" in text
        assert "scenario_seed" in text
        assert "C* virtual energy" in text
        assert "不是发生次数" in text
        assert "不是最终开放世界通用智能证明" in text
        assert "失败/边界" in text
        assert "???" not in text
        assert "涓" not in text
        assert "锟" not in text
