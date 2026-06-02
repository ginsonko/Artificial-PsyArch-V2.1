from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from experiments.public3_apv21_learning_generalization_showcase import BAD_ENCODING_MARKERS, run_public3_apv21_learning_generalization_showcase


@pytest.fixture(scope="module")
def public3_result(tmp_path_factory):
    root = tmp_path_factory.mktemp("public3") / "run"
    return run_public3_apv21_learning_generalization_showcase(output_dir=root)


def test_public3_showcase_passes_and_is_read_only(public3_result) -> None:
    assert public3_result["passed"] is True, public3_result["pass_conditions"]
    assert public3_result["cognition_feedback"] == "none"
    assert public3_result["source_passed"] == {
        "p1l2": True,
        "p1l3": True,
        "p1l4": True,
        "p1l5": True,
        "p1l6": True,
    }
    assert public3_result["source_cognition_feedback"] == {
        "p1l2": "none",
        "p1l3": "none",
        "p1l4": "none",
        "p1l5": "none",
        "p1l6": "none",
    }


def test_public3_integrates_p1l2_to_p1l6_learning_ladder(public3_result) -> None:
    ladder = public3_result["learning_ladder"]
    assert [step["id"] for step in ladder] == ["p1l2", "p1l3", "p1l4", "p1l5", "p1l6"]
    joined = "\n".join(step["title"] + step["plain"] + step["research"] + step["bot_output"] for step in ladder)
    assert "黄色苹果" in joined
    assert "红色苹果" in joined
    assert "蓝色杯子在右边" in joined
    assert "错例" in joined
    assert "长程随机" in joined
    assert "多 seed" in joined


def test_public3_has_exact_key_metrics(public3_result) -> None:
    labels = {card["label"]: card["value"] for card in public3_result["metric_cards"]}
    assert labels["第一个未见组合"] == "黄色苹果"
    assert labels["复杂组合"] == "4"
    assert "39 trial / 635 tick" == labels["长程随机"]
    assert "117 trial / 1.0 一致率" == labels["多 seed 稳定"]
    p1l6 = public3_result["p1l6_summary"]
    assert p1l6["trial_count"] == 117
    assert p1l6["aggregate_tick_span"] == 1920
    assert p1l6["reference_agreement_rate"] == 1.0
    assert p1l6["aggregate_grade_counts"] == {"exact": 81, "near": 18, "wrong": 18}


def test_public3_has_public_explanations_and_boundaries(public3_result) -> None:
    questions = [row["question"] for row in public3_result["public_faq"]]
    assert "AP 是什么?" in questions
    assert "这次实验到底想证明什么?" in questions
    assert "它是不是 Transformer 或普通大模型?" in questions
    assert "它是不是纯规则系统?" in questions
    assert "这里有没有用 LLM 代写?" in questions
    assert "为什么说这是泛化?" in questions
    assert "这套实验最薄弱的地方是什么?" in questions
    assert any("不是开放世界通用智能证明" in row for row in public3_result["does_not_prove"])
    assert any("LLM/教师" in row and "不能替 AP 写答案" in row for row in public3_result["core_philosophy"])


def test_public3_bot_outputs_are_visible(public3_result) -> None:
    outputs = public3_result["bot_outputs"]
    assert outputs["meaning"] == "TextActionActuator internal commit trace, not external network send"
    assert outputs["p1l2"][0]["committed_text"] == "黄色苹果"
    assert len(outputs["p1l3"]) == 4
    assert any(row["committed_text"] == "蓝色苹果" and row["grade"] == "wrong" for row in outputs["p1l4"])
    assert len(outputs["p1l5_sample"]) == 18
    assert len(outputs["p1l6_judge_sample"]) == 12
    assert all(row["fake_teacher_grade"] == row["reference_grade"] for row in outputs["p1l6_judge_sample"])


def test_public3_outputs_artifacts(public3_result) -> None:
    paths = public3_result["output_paths"]
    for key in ("json", "html", "markdown", "timeline_svg", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"


def test_public3_public_copy_contains_required_text(public3_result) -> None:
    html = Path(public3_result["output_paths"]["html"]).read_text(encoding="utf-8")
    markdown = Path(public3_result["output_paths"]["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "APV2.1 从积木教学到多 seed 泛化稳定" in text
        assert "小白解释" in text
        assert "研究解释" in text
        assert "证明了什么" in text
        assert "没证明什么" in text
        assert "不是开放世界" in text
        assert "不是纯规则系统" in text
        assert "不是 Transformer" in text
        assert "LLM" in text and "代写" in text
        assert "受控课程" in text
        assert "TextActionActuator" in text
        assert "内部 commit trace" in text
        assert "117" in text and "1920" in text and "1.0" in text
        assert "cognition_feedback = none" in text
        assert "sk-" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
        assert "\ufffd" not in text


def test_public3_timeline_svg_is_clean(public3_result) -> None:
    svg = Path(public3_result["output_paths"]["timeline_svg"]).read_text(encoding="utf-8")
    assert "APV2.1 学习证据时间线" in svg
    assert "cognition_feedback = none" in svg
    assert "教积木" in svg
    assert "多 seed 裁判" in svg
    assert "LLM" in svg
    for marker in BAD_ENCODING_MARKERS:
        assert marker not in svg

