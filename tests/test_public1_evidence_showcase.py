from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from experiments.public1_evidence_showcase import run_public1_evidence_showcase


@pytest.fixture(scope="module")
def public1_result(tmp_path_factory):
    root = tmp_path_factory.mktemp("public1") / "run"
    return run_public1_evidence_showcase(output_dir=root)


def test_public1_showcase_passes_and_is_read_only(public1_result) -> None:
    assert public1_result["passed"] is True, public1_result["pass_conditions"]
    assert public1_result["cognition_feedback"] == "none"
    assert public1_result["source_passed"] == {"longrun2": True, "longrun3": True, "longrun4": True}


def test_public1_showcase_has_public_explanations(public1_result) -> None:
    assert len(public1_result["metric_cards"]) == 4
    assert len(public1_result["capability_cards"]) >= 5
    assert len(public1_result["story_sections"]) == 3
    questions = [row["question"] for row in public1_result["public_faq"]]
    assert "AP 是 Transformer 吗?" in questions
    assert "AP 是纯规则系统吗?" in questions
    assert "AP 有泛化能力吗?" in questions


def test_public1_outputs_artifacts(public1_result) -> None:
    paths = public1_result["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"


def test_public1_public_copy_contains_required_boundaries(public1_result) -> None:
    html = Path(public1_result["output_paths"]["html"]).read_text(encoding="utf-8")
    markdown = Path(public1_result["output_paths"]["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "APV2.1 白箱持续认知证据展板" in text
        assert "cognition_feedback = none" in text
        assert "C* virtual energy = 预测强烈度/把握, 不是发生次数" in text
        assert "不是最终开放世界通用智能证明" in text
        assert "内部行动节点 drive" in text
        assert "当前原型仍有先天规则和工程脚手架" in text
        assert "真实 PostgreSQL" in text
        assert "小白解释" in text
        assert "哲学解释" in text
        assert "证明了什么" in text
        assert "没证明什么" in text
        assert "???" not in text
        assert "涓" not in text
        assert "锟" not in text
