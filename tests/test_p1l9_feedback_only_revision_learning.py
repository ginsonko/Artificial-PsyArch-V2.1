from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l9_feedback_only_revision_learning import run_p1l9_feedback_only_revision_learning


def test_p1l9_feedback_only_revision_learning_passes(tmp_path) -> None:
    payload = run_p1l9_feedback_only_revision_learning(output_dir=tmp_path / "p1l9")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["teacher_off_committed_text"] == "我喜欢安静复盘"
    assert summary["teacher_off_action_bias_count"] == 0
    assert summary["teacher_off_state_item_count"] == 0
    assert summary["teacher_off_feedback_count"] == 0


def test_p1l9_feedback_only_contract_and_fade(tmp_path) -> None:
    payload = run_p1l9_feedback_only_revision_learning(output_dir=tmp_path / "p1l9")
    stages = payload["stages"]
    training_ids = [
        "feedback_insert_missing",
        "feedback_delete_extra",
        "feedback_replace_phrase",
        "feedback_multi_conflict",
        "fade_medium_mixed",
        "fade_low_order_extra",
    ]
    for stage_id in training_ids:
        stage = stages[stage_id]
        assert stage["teacher_action_bias_count"] == 0
        assert stage["teacher_state_item_count"] == 0
        assert stage["teacher_feedback_count"] > 0
        assert stage["teacher_feedback_param_leak"] is False
        assert stage["exact_target"] is True
    supports = payload["summary"]["support_scale_sequence"]
    assert min(supports[-2:]) < max(supports[:2])


def test_p1l9_edit_coverage_and_teacher_off_trace(tmp_path) -> None:
    payload = run_p1l9_feedback_only_revision_learning(output_dir=tmp_path / "p1l9")
    summary = payload["summary"]
    counts = summary["edit_event_counts"]
    assert counts["insert"] > 0
    assert counts["delete"] > 0
    assert counts["replace"] > 0
    records = summary["parameter_record_counts"]
    assert records.get("action::text_insert", 0) > 0
    assert records.get("action::text_delete", 0) > 0
    assert records.get("action::text_replace", 0) > 0

    teacher_off = payload["stages"]["teacher_off_new_mixed_revision"]
    assert teacher_off["exact_target"] is True
    assert teacher_off["reread_before_first_edit"] is True
    assert sum(1 for key in ("insert", "delete", "replace") if teacher_off["event_counts"].get(key, 0) > 0) >= 2
    assert teacher_off["parameter_memory_bias_seen"] or teacher_off["outcome_memory_seen"]


def test_p1l9_guards_prevent_hard_edit_and_random_rewrite(tmp_path) -> None:
    payload = run_p1l9_feedback_only_revision_learning(output_dir=tmp_path / "p1l9")
    no_reread = payload["stages"]["teacher_off_no_reread_guard"]
    coherent = payload["stages"]["teacher_off_coherent_guard"]
    assert no_reread["passed"] is True
    assert no_reread["reread_selected"] is True
    assert no_reread["immediate_edit_selected"] is False
    assert coherent["passed"] is True
    assert coherent["committed_or_final_text"] == "我喜欢观察"
    assert coherent["event_counts"]["insert"] == 0
    assert coherent["event_counts"]["delete"] == 0
    assert coherent["event_counts"]["replace"] == 0


def test_p1l9_artifacts_are_clean_and_explain_boundaries(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-p1l9-test-secret")
    payload = run_p1l9_feedback_only_revision_learning(output_dir=tmp_path / "p1l9")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    for text in (serialized, html, markdown):
        assert "redacted-test-secret-p1l9-test-secret" not in text
        assert "P1-L-9" in text
        assert "小白解释" in text or "老师不再握着孩子的手" in text
        assert "no_teacher_parameter_hint" in text
        assert "受控内部草稿实验" in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
        assert "\ufffd" not in text
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"

