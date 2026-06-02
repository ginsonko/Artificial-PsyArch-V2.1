from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from experiments.longrun3_long_episode_dashboard import run_longrun3_long_episode_dashboard


@pytest.fixture(scope="module")
def longrun3_result(tmp_path_factory):
    root = tmp_path_factory.mktemp("longrun3") / "run"
    return run_longrun3_long_episode_dashboard(
        output_dir=root,
        scenario_seeds=(0, 1),
        tick_count=180,
        sample_interval=45,
        min_required_ticks=180,
        include_longrun2_baseline=False,
    )


def test_longrun3_dashboard_passes_and_is_read_only(longrun3_result) -> None:
    assert longrun3_result["passed"] is True, longrun3_result["pass_conditions"]
    assert longrun3_result["cognition_feedback"] == "none"
    assert "external_world_disturbance" in longrun3_result["seed_semantics"]
    assert longrun3_result["summary"]["conditions_passed"] == longrun3_result["summary"]["conditions_total"]


def test_longrun3_episode_metrics_are_humanlike(longrun3_result) -> None:
    episodes = longrun3_result["episodes"]
    assert [row["scenario_seed"] for row in episodes] == [0, 1]
    for row in episodes:
        assert row["passed"] is True
        assert row["cognition_feedback"] == "none"
        assert row["tick_count"] >= 180
        assert row["duration_seconds"] >= 18.0
        assert row["stable_side_gaze_rate"] <= row["max_anomaly_side_gaze_rate"]
        assert row["attention_capture_gain"] >= 0
        assert row["sample_frame_count"] > 0
        assert len(row["replay_windows"]) >= 4
        for window in row["replay_windows"]:
            assert window["selected_reason"]
            assert window["sampled_rows"]
            assert "不是全量 tick 回放" in window["boundary"]


def test_longrun3_aggregate_contains_recovery_and_gain(longrun3_result) -> None:
    aggregate = longrun3_result["aggregate"]
    assert aggregate["episode_count"] == 2
    assert aggregate["passed_count"] == 2
    assert aggregate["total_ticks"] >= 360
    assert aggregate["total_duration_seconds"] >= 36.0
    assert aggregate["avg_attention_capture_gain"] > 0
    assert aggregate["quiet_recovery_episode_count"] >= 1


def test_longrun3_outputs_artifacts(longrun3_result) -> None:
    paths = longrun3_result["output_paths"]
    for key in ("json", "html", "markdown", "timeline", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"


def test_longrun3_public_report_contains_required_explanations(longrun3_result) -> None:
    html = Path(longrun3_result["output_paths"]["html"]).read_text(encoding="utf-8")
    markdown = Path(longrun3_result["output_paths"]["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "LongRun-3" in text
        assert "cognition_feedback = none" in text
        assert "分钟级长 episode" in text
        assert "不是小时级/天级真实连续生命体长跑" in text
        assert "不是最终开放世界通用智能证明" in text
        assert "C* virtual energy" in text
        assert "不是发生次数" in text
        assert "小白解释" in text
        assert "哲学解释" in text
        assert "失败/边界区" in text
        assert "???" not in text
        assert "涓" not in text
        assert "锟" not in text
