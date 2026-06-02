from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l13_multitask_inattention_stability import run_p1l13_multitask_inattention_stability


def test_p1l13_multitask_inattention_stability_passes(tmp_path) -> None:
    payload = run_p1l13_multitask_inattention_stability(output_dir=tmp_path / "p1l13")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]
    assert payload["summary"]["teacher_off_committed_text"] == "黄色香蕉在右边"
    assert payload["summary"]["teacher_off_target_text"] == "黄色香蕉在右边"
    assert payload["timing_policy"]["teacher_off_episode_ticks"] >= 50


def test_p1l13_teacher_off_boundary_and_interruption_recall(tmp_path) -> None:
    payload = run_p1l13_multitask_inattention_stability(output_dir=tmp_path / "p1l13")
    summary = payload["summary"]
    stage = payload["stages"]["teacher_off_multitask_inattention_yellow_banana_right"]
    rows = stage["rows"]

    assert summary["teacher_off_action_bias_count"] == 0
    assert summary["teacher_off_state_item_count"] == 0
    assert summary["teacher_off_feedback_count"] == 0
    assert all(row["teacher_boundary"]["teacher_action_bias_count"] == 0 for row in rows)
    assert all(row["teacher_boundary"]["teacher_state_item_count"] == 0 for row in rows)
    assert all(row["teacher_boundary"]["teacher_feedback_count"] == 0 for row in rows)

    assert stage["interrupt_attention_ticks"]
    assert stage["familiar_background_ticks"]
    assert stage["familiar_background_state_item_count"] > 0
    assert stage["familiar_background_does_not_capture_attention"] is True
    assert not stage["familiar_attention_capture_ticks"]
    assert summary["pass_conditions"]["familiar_background_visible_before_and_after_interrupt"]
    assert summary["pass_conditions"]["familiar_background_does_not_capture_attention"]
    assert stage["unfinished_mark"]["stored"]
    assert stage["recall_ticks"]
    assert stage["main_recall_ticks"]
    assert stage["resumed_write_ticks"]
    assert min(stage["resumed_write_ticks"]) > min(stage["main_recall_ticks"])
    assert not stage["interrupt_commit_ticks"]
    assert not stage["quiet_recall_commit_ticks"]
    assert any(
        row["phase"] == "quiet_recall"
        and (
            str(row["short_term"]["recall"].get("reason", "")).endswith(":no_param")
            or any(action["params"].get("recall_mode") == "unfinished_soft_recovery" for action in row["selected_action_details"])
        )
        for row in rows
    )


def test_p1l13_text_process_is_humanlike(tmp_path) -> None:
    payload = run_p1l13_multitask_inattention_stability(output_dir=tmp_path / "p1l13")
    stage = payload["stages"]["teacher_off_multitask_inattention_yellow_banana_right"]
    events = [event["event_type"] for row in stage["rows"] for event in row["text_events"]]
    assert "insert" in events
    assert "reread" in events
    assert "replace" in events
    assert "commit" in events
    assert stage["final_commit_ticks"]
    assert len(stage["final_commit_ticks"]) == 1
    assert stage["commit_ticks"] == stage["final_commit_ticks"]
    assert not stage["premature_commit_ticks"]
    assert not stage["premature_commit_events"]
    assert payload["summary"]["pass_conditions"]["no_premature_non_target_commit"]
    assert payload["summary"]["pass_conditions"]["commit_clears_visible_text_buffer"]
    assert any(
        event["event_type"] == "commit" and event["visible_text_after"] == "" and event.get("clear_after_commit")
        for row in stage["rows"]
        for event in row["text_events"]
    )
    assert min(stage["final_commit_ticks"]) > max(stage["resumed_write_ticks"])
    assert any(
        row["phase"] in {"resume_write", "reread_repair_commit"}
        and row["local_tick"] <= min(stage["final_commit_ticks"])
        and any(event["event_type"] == "reread" for event in row["text_events"])
        for row in stage["rows"]
    )
    assert stage["reread_before_first_repair"] is True
    assert stage["slip_events"]
    assert any(row["short_term"]["main_recalled_now"] for row in stage["rows"])
    assert any("短期记忆" in note or "回想" in note for row in stage["rows"] for note in row["notes"])


def test_p1l13_media_reports_and_encoding_are_clean(tmp_path) -> None:
    payload = run_p1l13_multitask_inattention_stability(output_dir=tmp_path / "p1l13")
    paths = payload["output_paths"]
    media_paths = payload["media"]["paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    for key, path_text in media_paths.items():
        path = Path(path_text)
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    for text in (html, markdown, serialized):
        assert "P1-L-13" in text
        assert "黄色香蕉在右边" in text
        assert "teacher-off" in text
        assert "熟悉背景" in text
        assert "同参数" in text
        assert "短期记忆" in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
