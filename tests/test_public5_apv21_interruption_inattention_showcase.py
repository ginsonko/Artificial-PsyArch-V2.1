from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.public5_apv21_interruption_inattention_showcase import (
    BAD_ENCODING_MARKERS,
    run_public5_apv21_interruption_inattention_showcase,
)


def test_public5_showcase_passes_and_is_read_only(tmp_path) -> None:
    payload = run_public5_apv21_interruption_inattention_showcase(output_dir=tmp_path / "public5")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]
    assert payload["cognition_feedback"] == "none"
    assert payload["source_passed"] == {"p1l12": True, "p1l13": True}
    assert payload["source_cognition_feedback"] == {"p1l12": "none", "p1l13": "none"}


def test_public5_contains_core_interruption_and_inattention_evidence(tmp_path) -> None:
    payload = run_public5_apv21_interruption_inattention_showcase(output_dir=tmp_path / "public5")
    summary = payload["summary"]
    assert payload["final_bot_send"] == "黄色香蕉在右边"
    assert payload["p1l12_summary"]["commit_ticks"] == [45]
    assert payload["p1l13_summary"]["commit_ticks"] == [54]
    assert payload["p1l12_summary"]["premature_commit_ticks"] == []
    assert payload["p1l13_summary"]["premature_commit_ticks"] == []
    assert payload["p1l13_summary"]["familiar_background_ticks"] == [3, 4, 5, 34]
    assert payload["p1l13_summary"]["familiar_attention_capture_ticks"] == []
    assert payload["p1l13_summary"]["commit_event"]["visible_text_after"] == ""
    assert payload["p1l13_summary"]["commit_event"]["clear_after_commit"] is True
    assert summary["pass_conditions"]["p1l13_familiar_background_does_not_capture_attention"]
    assert summary["pass_conditions"]["p1l13_interrupt_then_recall"]


def test_public5_has_beginner_report_and_honest_boundaries(tmp_path) -> None:
    payload = run_public5_apv21_interruption_inattention_showcase(output_dir=tmp_path / "public5")
    joined = "\n".join(
        [payload["plain_intro"], payload["summary"]["one_sentence_for_friends"]]
        + [card["title"] + card["plain"] + card["philosophy"] + card["evidence"] for card in payload["claim_cards"]]
        + [row["step"] + row["plain"] + row["trace"] for row in payload["beginner_flow"]]
        + [row["dimension"] + row["transformer"] + row["ap"] for row in payload["transformer_comparison"]]
        + payload["proves"]
        + payload["does_not_prove"]
    )
    assert "teacher-off" in joined
    assert "短期记忆" in joined
    assert "熟悉背景" in joined
    assert "不抢注意" in joined
    assert "提交后文本框清空" in joined or "文本框清空" in joined
    assert "黄色香蕉在右边" in joined
    assert "Transformer" in joined
    assert "不是现实网络发送" in joined
    assert len(payload["claim_cards"]) >= 6
    assert len(payload["beginner_flow"]) >= 6
    assert len(payload["next_steps"]) >= 3


def test_public5_outputs_artifacts_and_clean_text(tmp_path) -> None:
    payload = run_public5_apv21_interruption_inattention_showcase(output_dir=tmp_path / "public5")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 300, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "APV2.1 Public-5" in text
        assert "打断" in text
        assert "回想" in text
        assert "不注意" in text
        assert "teacher-off" in text
        assert "cognition_feedback = none" in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
