from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l15_multi_error_multitask_revision_teacher_off import run_p1l15_multi_error_multitask_revision_teacher_off


def test_p1l15_multi_error_teacher_off_passes(tmp_path) -> None:
    payload = run_p1l15_multi_error_multitask_revision_teacher_off(output_dir=tmp_path / "p1l15")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["committed_text_by_task"] == {
        "A": "红色苹果在左边",
        "B": "黄色香蕉在右边",
        "C": "绿色球在左边",
    }
    assert payload["timing_policy"]["teacher_off_episode_ticks"] >= 150


def test_p1l15_teacher_off_contract_and_recall(tmp_path) -> None:
    payload = run_p1l15_multi_error_multitask_revision_teacher_off(output_dir=tmp_path / "p1l15")
    summary = payload["summary"]
    stage = payload["stages"]["teacher_off_multi_error_multitask_revision"]
    rows = stage["rows"]

    assert summary["teacher_off_action_bias_count"] == 0
    assert summary["teacher_off_state_item_count"] == 0
    assert summary["teacher_off_feedback_count"] == 0
    assert all(row["teacher_boundary"]["teacher_action_bias_count"] == 0 for row in rows)
    assert all(row["teacher_boundary"]["teacher_state_item_count"] == 0 for row in rows)
    assert all(row["teacher_boundary"]["teacher_feedback_count"] == 0 for row in rows)

    assert all(stage["unfinished_marks"][key]["stored"] for key in ("A", "B", "C"))
    assert any(
        row["phase"].startswith("quiet_recall")
        and str(row["short_term"]["recall"].get("reason", "")).endswith(":no_param")
        for row in rows
    )
    assert sum(1 for ticks in stage["recall_ticks_by_task"].values() if ticks) >= 2
    assert all(stage["resolve_traces"][key]["resolved"] for key in ("A", "B", "C"))


def test_p1l15_multi_error_revision_process(tmp_path) -> None:
    payload = run_p1l15_multi_error_multitask_revision_teacher_off(output_dir=tmp_path / "p1l15")
    summary = payload["summary"]
    stage = payload["stages"]["teacher_off_multi_error_multitask_revision"]

    coverage = summary["operation_coverage"]
    assert coverage["insert"] > 0
    assert coverage["delete"] > 0
    assert coverage["replace"] > 0
    assert coverage["reread"] >= 3
    assert coverage["commit"] == 3
    assert not stage["premature_commit_events"]
    for event in stage["final_commit_events"]:
        assert event["visible_text_after"] == ""
        assert event["clear_after_commit"] is True
    for task_key, operations in stage["operation_order_by_task"].items():
        first_edit = min([index for index, value in enumerate(operations) if value in {"insert", "delete", "replace"}] or [999])
        first_reread = min([index for index, value in enumerate(operations) if value == "reread"] or [999])
        assert first_reread <= first_edit, task_key


def test_p1l15_attention_and_learning_trace(tmp_path) -> None:
    payload = run_p1l15_multi_error_multitask_revision_teacher_off(output_dir=tmp_path / "p1l15")
    stage = payload["stages"]["teacher_off_multi_error_multitask_revision"]
    summary = payload["summary"]

    assert stage["familiar_background_ticks"]
    assert not stage["familiar_attention_capture_ticks"]
    assert all(stage["interrupt_attention_ticks_by_event"][key] for key in ("A", "B", "C"))
    assert summary["pass_conditions"]["trace_has_learned_memory_signal"]
    assert all(summary["parameter_record_counts"].get(f"action::text_{operation}", 0) > 0 for operation in ("insert", "delete", "replace"))
    assert any(
        "parameter_memory_bias" in list(candidate.get("notes", []) or [])
        for row in stage["rows"]
        for candidate in row.get("candidates", [])
    )


def test_p1l15_outputs_reports_and_clean_encoding(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-p1l15-test-secret")
    payload = run_p1l15_multi_error_multitask_revision_teacher_off(output_dir=tmp_path / "p1l15")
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
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    for text in (html, markdown, serialized):
        assert "P1-L-15" in text
        assert "红色苹果在左边" in text
        assert "黄色香蕉在右边" in text
        assert "绿色球在左边" in text
        assert "teacher-off" in text
        assert "短期记忆" in text
        assert "任务队列" in text
        assert "redacted-test-secret-p1l15-test-secret" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

