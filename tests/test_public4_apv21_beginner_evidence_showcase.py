from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.public4_apv21_beginner_evidence_showcase import BAD_ENCODING_MARKERS, run_public4_apv21_beginner_evidence_showcase


def test_public4_showcase_passes_and_is_read_only(tmp_path) -> None:
    payload = run_public4_apv21_beginner_evidence_showcase(output_dir=tmp_path / "public4")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]
    assert payload["cognition_feedback"] == "none"
    assert payload["source_passed"] == {
        "public3": True,
        "p1l7b": True,
        "p1l9": True,
        "p1l10": True,
        "p1l11": True,
    }
    assert all(value == "none" for value in payload["source_cognition_feedback"].values())


def test_public4_has_beginner_claims_and_transformer_comparison(tmp_path) -> None:
    payload = run_public4_apv21_beginner_evidence_showcase(output_dir=tmp_path / "public4")
    joined = "\n".join(
        [payload["plain_intro"], payload["summary"]["one_sentence_for_friends"]]
        + [card["title"] + card["plain"] + card["evidence"] for card in payload["claim_cards"]]
        + [row["dimension"] + row["transformer"] + row["apv21"] for row in payload["transformer_comparison"]]
    )
    assert "Transformer" in joined
    assert "状态场" in joined
    assert "teacher-off" in joined
    assert "黄色香蕉在右边" in joined
    assert "不是另一个聊天模型" in joined
    assert "白箱" in joined
    assert len(payload["claim_cards"]) >= 5
    assert len(payload["transformer_comparison"]) >= 5


def test_public4_representative_experiments_and_values(tmp_path) -> None:
    payload = run_public4_apv21_beginner_evidence_showcase(output_dir=tmp_path / "public4")
    ids = {row["id"] for row in payload["representative_experiments"]}
    assert {"p1l2", "p1l5", "p1l6", "p1l7b", "p1l9", "p1l11"} <= ids
    values = "\n".join(row["title"] + row["plain"] + row["why_it_matters"] for row in payload["unique_values"])
    assert "白箱可审计" in values
    assert "行动反馈闭环" in values
    assert "教师可退火" in values
    assert "统一状态场" in values
    assert "桌宠" in values


def test_public4_public_claim_boundaries_are_clear(tmp_path) -> None:
    payload = run_public4_apv21_beginner_evidence_showcase(output_dir=tmp_path / "public4")
    proves = "\n".join(payload["proves"])
    limits = "\n".join(payload["does_not_prove"])
    faq = "\n".join(row["question"] + row["answer"] for row in payload["faq"])
    assert "受控课程" in proves
    assert "teacher-off" in proves
    assert "回读" in proves
    assert "开放世界通用智能" in limits
    assert "超过 Transformer" in limits
    assert "纯 if-else" in faq
    assert "LLM" in faq and "代写" in faq


def test_public4_outputs_artifacts_and_clean_text(tmp_path) -> None:
    payload = run_public4_apv21_beginner_evidence_showcase(output_dir=tmp_path / "public4")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "APV2.1 给小白看的拟人证据总展板" in text
        assert "Transformer" in text
        assert "状态场" in text
        assert "teacher-off" in text
        assert "TextActionActuator" not in text or "内部" in text
        assert "cognition_feedback = none" in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

