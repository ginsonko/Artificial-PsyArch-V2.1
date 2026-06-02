from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from experiments.longrun0_public_evidence_report import run_longrun0_public_evidence_report


@pytest.fixture(scope="module")
def longrun0_result(tmp_path_factory):
    root = tmp_path_factory.mktemp("longrun0") / "run"
    return run_longrun0_public_evidence_report(output_dir=root)


def test_longrun0_public_evidence_report_passes(longrun0_result) -> None:
    assert longrun0_result["passed"] is True, longrun0_result["pass_conditions"]
    assert longrun0_result["cognition_feedback"] == "none"
    assert longrun0_result["summary"]["conditions_passed"] == longrun0_result["summary"]["conditions_total"]


def test_longrun0_outputs_public_artifacts(longrun0_result) -> None:
    paths = longrun0_result["output_paths"]
    for key in ("json", "html", "markdown", "prediction_error_chart", "cstar_strength_chart", "attention_gradient_chart", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"


def test_longrun0_plain_language_report_contains_boundaries(longrun0_result) -> None:
    html = Path(longrun0_result["output_paths"]["html"]).read_text(encoding="utf-8")
    markdown = Path(longrun0_result["output_paths"]["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "APV2.1" in text
        assert "cognition_feedback = none" in text
        assert "C* virtual energy" in text
        assert "不是事件发生次数" in text
        assert "不是最终通用智能证明" in text
        assert "???" not in text


def test_longrun0_evidence_metrics_are_visible(longrun0_result) -> None:
    trends = longrun0_result["evidence"]["prediction_trends"]
    assert len(trends) >= 2
    for row in trends:
        assert row["final_error"] < row["initial_error"]
        assert row["final_correct_virtual"] > row["final_top1_correct_virtual"]
    attention = longrun0_result["evidence"]["attention"]
    assert attention["total_ticks"] >= 96
    assert attention["phase_rows"][0]["phase"] == "stable_long"
    assert max(row["side_gaze_rate"] for row in attention["phase_rows"][1:]) >= attention["phase_rows"][0]["side_gaze_rate"]
