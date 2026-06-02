from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l8_open_draft_revision import run_p1l8_open_draft_revision


def test_p1l8_open_draft_revision_passes(tmp_path) -> None:
    payload = run_p1l8_open_draft_revision(output_dir=tmp_path / "p1l8")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["teacher_off_committed_text"] == "我喜欢观察记录"
    assert summary["teacher_off_action_bias_count"] == 0
    assert summary["teacher_off_feedback_count"] == 0


def test_p1l8_stage_coverage_and_teacher_off_contract(tmp_path) -> None:
    payload = run_p1l8_open_draft_revision(output_dir=tmp_path / "p1l8")
    stages = payload["stages"]
    assert stages["strong_missing_insert"]["event_counts"]["insert"] > 0
    assert stages["strong_missing_insert"]["exact_target"] is True

    assert stages["strong_extra_delete"]["event_counts"]["delete"] > 0
    assert stages["strong_extra_delete"]["exact_target"] is True

    assert stages["weak_order_replace"]["event_counts"]["replace"] > 0
    assert stages["weak_order_replace"]["exact_target"] is True

    feedback_only = stages["feedback_only_multi_conflict"]
    assert feedback_only["teacher_action_bias_count"] == 0
    assert feedback_only["teacher_feedback_count"] > 0
    assert feedback_only["exact_target"] is True

    teacher_off = stages["teacher_off_mixed_revision"]
    assert teacher_off["teacher_action_bias_count"] == 0
    assert teacher_off["teacher_feedback_count"] == 0
    assert teacher_off["exact_target"] is True
    assert teacher_off["reread_before_first_edit"] is True
    assert sum(1 for key in ("insert", "delete", "replace") if teacher_off["event_counts"].get(key, 0) > 0) >= 2
    assert teacher_off["parameter_memory_bias_seen"] is True


def test_p1l8_parameter_memory_records_insert_delete_replace(tmp_path) -> None:
    payload = run_p1l8_open_draft_revision(output_dir=tmp_path / "p1l8")
    counts = payload["summary"]["parameter_record_counts"]
    assert counts.get("action::text_insert", 0) > 0
    assert counts.get("action::text_delete", 0) > 0
    assert counts.get("action::text_replace", 0) > 0
    teacher_off_rows = payload["stages"]["teacher_off_mixed_revision"]["rows"]
    assert any(
        event.get("action_id") in {"action::text_insert", "action::text_delete", "action::text_replace"}
        for row in teacher_off_rows
        for event in row["parameter_events"]
    )


def test_p1l8_guards_prevent_hard_edit_and_random_rewrite(tmp_path) -> None:
    payload = run_p1l8_open_draft_revision(output_dir=tmp_path / "p1l8")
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


def test_p1l8_artifacts_are_clean_and_explain_boundaries(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-p1l8-test-secret")
    payload = run_p1l8_open_draft_revision(output_dir=tmp_path / "p1l8")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    for text in (serialized, html, markdown):
        assert "redacted-test-secret-p1l8-test-secret" not in text
        assert "P1-L-8" in text
        assert "小白解释" in text or "像观察一个孩子改草稿" in text
        assert "target_text_scope" in text
        assert "不是开放世界完整语言审稿器" in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
        assert "\ufffd" not in text
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"

