from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from experiments.longrun5_temporal_applicability_dashboard import run_longrun5_temporal_applicability_dashboard


@pytest.fixture(scope="module")
def longrun5_result(tmp_path_factory):
    root = tmp_path_factory.mktemp("longrun5") / "run"
    return run_longrun5_temporal_applicability_dashboard(output_dir=root)


def test_longrun5_dashboard_passes_and_is_read_only(longrun5_result) -> None:
    assert longrun5_result["passed"] is True, longrun5_result["pass_conditions"]
    assert longrun5_result["cognition_feedback"] == "none"
    assert longrun5_result["humanlike_testing"]["tick_seconds"] == 0.1
    assert longrun5_result["humanlike_testing"]["day_ticks"] == 864_000


def test_longrun5_trauma_fades_but_is_not_deleted(longrun5_result) -> None:
    points = longrun5_result["trauma_fade"]["points"]
    assert points[0]["trauma_row"]["source_text"] == "day0 needle pressure trauma"
    assert points[-1]["trauma_row"]["source_text"] == "day0 needle pressure trauma"
    assert points[-1]["trauma_row"]["temporal_applicability"] < points[0]["trauma_row"]["temporal_applicability"]
    assert points[-1]["trauma_row"]["temporal_applicability"] >= 0.18


def test_longrun5_new_memories_cover_old_weight(longrun5_result) -> None:
    cover = longrun5_result["new_memory_cover"]
    assert cover["old_weight_drop_after_repairs"] > 0.0
    assert cover["new_weight_gain_after_repairs"] > 0.0
    assert cover["points"][-1]["new_weight_total"] > cover["points"][0]["new_weight_total"]


def test_longrun5_refresher_restores_handfeel(longrun5_result) -> None:
    refresher = longrun5_result["refresher_handfeel"]
    assert refresher["before"]["top"]["source_text"] == "old piano clumsy lesson"
    assert refresher["after"]["top"]["source_text"] == "recent piano refresher"
    assert refresher["after"]["top"]["temporal_applicability_phase"] == "recent_gain"


def test_longrun5_old_punishment_drive_recovers(longrun5_result) -> None:
    recovery = longrun5_result["action_consequence_recovery"]
    points = recovery["points"]
    assert recovery["suppression_drop_old_only"] > 0.0
    assert points[2]["reward"] > points[2]["punishment"]
    assert points[1]["suppression_pressure"] < points[0]["suppression_pressure"]


def test_longrun5_outputs_artifacts_and_public_boundaries(longrun5_result) -> None:
    paths = longrun5_result["output_paths"]
    for key in ("json", "html", "markdown", "curves", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "LongRun-5" in text
        assert "cognition_feedback = none" in text
        assert "小白解释" in text
        assert "哲学解释" in text
        assert "失败/边界区" in text
        assert "不是发生次数" in text
        assert "不是实际连续运行 120 天" in text
        assert "旧记忆被删除" in text
        assert "???" not in text
        assert "涓" not in text
        assert "锟" not in text

