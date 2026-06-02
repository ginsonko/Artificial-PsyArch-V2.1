from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l17_multimodal_multitask_teacher_off import TASKS, run_p1l17_multimodal_multitask_teacher_off


def test_p1l17_multimodal_multitask_teacher_off_passes(tmp_path) -> None:
    payload = run_p1l17_multimodal_multitask_teacher_off(output_dir=tmp_path / "p1l17")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["committed_text_by_task"] == {
        "A": "黄色苹果在左边",
        "B": "红色香蕉在右边",
        "C": "绿色苹果在右边",
    }
    assert payload["timing_policy"]["teacher_off_episode_ticks"] >= 300


def test_p1l17_teacher_off_and_answer_leak_boundaries(tmp_path) -> None:
    payload = run_p1l17_multimodal_multitask_teacher_off(output_dir=tmp_path / "p1l17")
    summary = payload["summary"]
    stage = payload["stages"]["teacher_off_multimodal_multitask_openworld"]
    leak = payload["audits"]["target_leak"]
    rows = stage["rows"]

    assert summary["teacher_off_action_bias_count"] == 0
    assert summary["teacher_off_state_item_count"] == 0
    assert summary["teacher_off_feedback_count"] == 0
    assert all(row["teacher_boundary"]["teacher_action_bias_count"] == 0 for row in rows)
    assert all(row["teacher_boundary"]["teacher_state_item_count"] == 0 for row in rows)
    assert all(row["teacher_boundary"]["teacher_feedback_count"] == 0 for row in rows)

    assert all(leak["target_not_in_curriculum_examples"].values())
    assert all(leak["target_not_in_training_stage_targets"].values())
    assert all(leak["target_not_in_training_teacher_payload"].values())
    assert all(leak["target_not_in_teacher_off_action_params"].values())
    assert all(not item["contains_full_answer_text_label"] for item in leak["final_scene_by_task"].values())
    assert all(not item["contains_full_answer_literal"] for item in leak["final_scene_by_task"].values())


def test_p1l17_humanlike_multitask_process(tmp_path) -> None:
    payload = run_p1l17_multimodal_multitask_teacher_off(output_dir=tmp_path / "p1l17")
    stage = payload["stages"]["teacher_off_multimodal_multitask_openworld"]
    summary = payload["summary"]

    assert all((stage["unfinished_marks"].get(key, {}) or {}).get("stored") for key in TASKS)
    assert all((stage["resolve_traces"].get(key, {}) or {}).get("resolved") for key in TASKS)
    assert stage["familiar_background_ticks"]
    assert not stage["familiar_attention_capture_ticks"]
    assert all(stage["interrupt_attention_ticks_by_event"][key] for key in TASKS)
    assert all(stage["recall_ticks_by_task"][key] for key in TASKS)
    assert all(len(stage["commit_ticks_by_task"][key]) == 1 for key in TASKS)
    assert not stage["premature_commit_events"]
    assert all(event["visible_text_after"] == "" and event["clear_after_commit"] for event in stage["final_commit_events"])
    assert all(value == "" for value in stage["final_visible_text_by_task"].values())
    assert stage["slip_events_by_task"]["A"]
    assert summary["operation_coverage"]["replace"] >= 1
    assert any(
        row["phase"].startswith("quiet_recall")
        and str(row["short_term"]["recall"].get("reason", "")).endswith(":no_param")
        for row in stage["rows"]
    )


def test_p1l17_outputs_reports_and_encoding_are_clean(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-p1l17-secret")
    payload = run_p1l17_multimodal_multitask_teacher_off(output_dir=tmp_path / "p1l17")
    paths = payload["output_paths"]
    media_paths = payload["media"]["paths"]
    for key in ("json", "html", "markdown", "summary_png", "final_report"):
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
    final_report = Path(paths["final_report"]).read_text(encoding="utf-8")
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    for text in (html, markdown, final_report, serialized):
        assert "P1-L-17" in text
        assert "teacher-off" in text
        assert "黄色苹果在左边" in text
        assert "红色香蕉在右边" in text
        assert "绿色苹果在右边" in text
        assert "redacted-test-secret-p1l17-secret" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

