from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l14_multi_unfinished_multitask_teacher_off import run_p1l14_multi_unfinished_multitask_teacher_off


def test_p1l14_multi_unfinished_teacher_off_passes(tmp_path) -> None:
    payload = run_p1l14_multi_unfinished_multitask_teacher_off(output_dir=tmp_path / "p1l14")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]
    assert payload["summary"]["committed_text_by_task"] == {
        "A": "红色苹果在左边",
        "B": "黄色香蕉在右边",
    }
    assert payload["timing_policy"]["teacher_off_episode_ticks"] >= 100


def test_p1l14_teacher_off_and_multi_unfinished_recall(tmp_path) -> None:
    payload = run_p1l14_multi_unfinished_multitask_teacher_off(output_dir=tmp_path / "p1l14")
    summary = payload["summary"]
    stage = payload["stages"]["teacher_off_multi_unfinished_multitask"]
    rows = stage["rows"]

    assert summary["teacher_off_action_bias_count"] == 0
    assert summary["teacher_off_state_item_count"] == 0
    assert summary["teacher_off_feedback_count"] == 0
    assert all(row["teacher_boundary"]["teacher_action_bias_count"] == 0 for row in rows)
    assert all(row["teacher_boundary"]["teacher_state_item_count"] == 0 for row in rows)
    assert all(row["teacher_boundary"]["teacher_feedback_count"] == 0 for row in rows)

    assert stage["unfinished_marks"]["A"]["stored"]
    assert stage["unfinished_marks"]["B"]["stored"]
    assert stage["recall_ticks_by_task"]["B"]
    assert stage["recall_ticks_by_task"]["A"]
    assert min(stage["recall_ticks_by_task"]["B"]) < min(stage["recall_ticks_by_task"]["A"])
    assert stage["resolve_traces"]["B"]["resolved"]
    assert stage["resolve_traces"]["B"]["tick_index"] - 3000 <= min(stage["recall_ticks_by_task"]["A"])
    assert any(
        row["phase"].startswith("quiet_recall")
        and str(row["short_term"]["recall"].get("reason", "")).endswith(":no_param")
        for row in rows
    )


def test_p1l14_attention_and_text_closure_are_humanlike(tmp_path) -> None:
    payload = run_p1l14_multi_unfinished_multitask_teacher_off(output_dir=tmp_path / "p1l14")
    stage = payload["stages"]["teacher_off_multi_unfinished_multitask"]
    assert stage["familiar_background_ticks"]
    assert not stage["familiar_attention_capture_ticks"]
    assert stage["interrupt_attention_ticks_by_event"]["A"]
    assert stage["interrupt_attention_ticks_by_event"]["B"]
    assert stage["commit_ticks_by_task"]["B"][0] < stage["commit_ticks_by_task"]["A"][0]
    assert not stage["premature_commit_events"]
    for event in stage["final_commit_events"]:
        assert event["visible_text_after"] == ""
        assert event["clear_after_commit"] is True
    assert stage["slip_events_by_task"]["B"]
    assert any(
        row["active_task"] == "B"
        and any(event["event_type"] == "replace" for event in row["text_events"])
        for row in stage["rows"]
    )


def test_p1l14_outputs_reports_and_clean_encoding(tmp_path) -> None:
    payload = run_p1l14_multi_unfinished_multitask_teacher_off(output_dir=tmp_path / "p1l14")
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
        assert "P1-L-14" in text
        assert "红色苹果在左边" in text
        assert "黄色香蕉在右边" in text
        assert "teacher-off" in text
        assert "短期记忆" in text
        assert "任务队列" in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
