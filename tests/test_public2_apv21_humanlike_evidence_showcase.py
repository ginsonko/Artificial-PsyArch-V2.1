from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from experiments.public2_apv21_humanlike_evidence_showcase import BAD_ENCODING_MARKERS, run_public2_apv21_humanlike_evidence_showcase


@pytest.fixture(scope="module")
def public2_result(tmp_path_factory):
    root = tmp_path_factory.mktemp("public2") / "run"
    return run_public2_apv21_humanlike_evidence_showcase(output_dir=root)


def test_public2_showcase_passes_and_is_read_only(public2_result) -> None:
    assert public2_result["passed"] is True, public2_result["pass_conditions"]
    assert public2_result["cognition_feedback"] == "none"
    assert public2_result["source_passed"] == {
        "longrun2": True,
        "longrun3": True,
        "longrun4": True,
        "longrun5": True,
    }
    assert public2_result["source_cognition_feedback"] == {
        "longrun2": "none",
        "longrun3": "none",
        "longrun4": "none",
        "longrun5": "none",
    }


def test_public2_integrates_longrun5_temporal_evidence(public2_result) -> None:
    labels = [card["label"] for card in public2_result["metric_cards"]]
    values_by_label = {card["label"]: card["value"] for card in public2_result["metric_cards"]}
    assert "旧创伤适用性下降" in labels
    assert values_by_label["旧创伤适用性下降"] == "0.6876"
    joined = "\n".join(story["title"] + story["plain"] + story["evidence"] for story in public2_result["story_sections"])
    assert "时间抚平创伤" in joined
    assert "新回忆覆盖" in joined
    assert "复健找回手感" in joined
    assert "旧惩罚" in joined


def test_public2_has_public_explanations_and_boundaries(public2_result) -> None:
    assert len(public2_result["metric_cards"]) == 5
    assert len(public2_result["capability_cards"]) >= 5
    assert len(public2_result["story_sections"]) == 4
    questions = [row["question"] for row in public2_result["public_faq"]]
    assert "AP 是什么?" in questions
    assert "AP 是不是 Transformer?" in questions
    assert "AP 是不是纯规则系统?" in questions
    assert "AP 有没有泛化能力?" in questions
    assert "Public-2 会不会反过来影响 AP?" in questions


def test_public2_outputs_artifacts(public2_result) -> None:
    paths = public2_result["output_paths"]
    for key in ("json", "html", "markdown", "evidence_map", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"


def test_public2_public_copy_contains_required_text(public2_result) -> None:
    html = Path(public2_result["output_paths"]["html"]).read_text(encoding="utf-8")
    markdown = Path(public2_result["output_paths"]["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "APV2.1 拟人认知证据总展板" in text
        assert "小白解释" in text
        assert "哲学解释" in text
        assert "cognition_feedback = none" in text
        assert "C* virtual energy = 预测强烈度/把握, 不是发生次数" in text
        assert "所有 SA 都是一等公民" in text
        assert "不是 Transformer" in text
        assert "不是纯规则系统" in text
        assert "当前原型仍有先天规则和工程脚手架" in text
        assert "不是最终开放世界通用智能证明" in text
        assert "内部行动节点 drive, 不是真实 OS/鼠标键盘外部执行" in text
        assert "真实 PostgreSQL" in text
        assert "时间抚平创伤" in text
        assert "新回忆覆盖" in text
        assert "复健找回手感" in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text


def test_public2_evidence_map_is_clean(public2_result) -> None:
    svg = Path(public2_result["output_paths"]["evidence_map"]).read_text(encoding="utf-8")
    assert "APV2.1 四类拟人证据地图" in svg
    assert "cognition_feedback = none" in svg
    assert "所有 SA 都是一等公民" in svg
    for marker in BAD_ENCODING_MARKERS:
        assert marker not in svg
