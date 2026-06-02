from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l16_multimodal_openworld_generalization import (
    WITHHELD_TARGET,
    run_p1l16_multimodal_openworld_generalization,
)


def test_p1l16_multimodal_openworld_generalization_passes(tmp_path) -> None:
    payload = run_p1l16_multimodal_openworld_generalization(output_dir=tmp_path / "p1l16")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["teacher_off_committed_text"] == WITHHELD_TARGET
    assert summary["withheld_target"] == WITHHELD_TARGET
    assert 5 <= payload["timing_policy"]["teacher_off_ticks"] <= 10


def test_p1l16_teacher_off_and_no_answer_leak_contract(tmp_path) -> None:
    payload = run_p1l16_multimodal_openworld_generalization(output_dir=tmp_path / "p1l16")
    summary = payload["summary"]
    teacher_off = payload["stages"]["teacher_off_unseen_yellow_apple"]
    leak = payload["audits"]["target_leak"]
    scene = payload["audits"]["final_scene"]

    assert summary["teacher_off_action_bias_count"] == 0
    assert summary["teacher_off_state_item_count"] == 0
    assert summary["teacher_off_feedback_count"] == 0
    assert teacher_off["teacher_action_bias_count"] == 0
    assert teacher_off["teacher_state_item_count"] == 0
    assert teacher_off["teacher_feedback_count"] == 0
    assert leak["target_not_in_curriculum_examples"]
    assert leak["target_not_in_training_stage_targets"]
    assert leak["target_not_in_training_teacher_payload"]
    assert leak["target_not_in_teacher_off_action_params"]
    assert not scene["contains_full_answer_text_label"]
    assert "text::黄色苹果" not in scene["state_labels"]


def test_p1l16_multimodal_sources_and_process_are_visible(tmp_path) -> None:
    payload = run_p1l16_multimodal_openworld_generalization(output_dir=tmp_path / "p1l16")
    summary = payload["summary"]
    teacher_off = payload["stages"]["teacher_off_unseen_yellow_apple"]
    rows = teacher_off["rows"]
    source_blocks = set(summary["teacher_off_source_blocks_used"])
    operation_order = summary["teacher_off_operation_order"]

    assert {"color_yellow", "object_apple"}.issubset(source_blocks)
    assert "reread" in operation_order
    assert "commit" in operation_order
    assert any(item in operation_order for item in ("replace", "delete"))
    assert teacher_off["slip_events"]
    assert any(
        row["state_item_families"].get("vision_scene", 0) > 0
        and row["state_item_families"].get("vision_object", 0) > 0
        and row["state_item_families"].get("audio_event", 0) > 0
        for row in rows
    )
    first = teacher_off["first_ticks"]
    assert 0 <= first["reread"] <= first["commit"]
    commit_events = [
        event
        for row in rows
        for event in row["text_events"]
        if event["event_type"] == "commit" and event["token"] == WITHHELD_TARGET
    ]
    assert commit_events
    assert all(event["clear_after_commit"] and event["visible_text_after"] == "" for event in commit_events)


def test_p1l16_reports_media_and_encoding_are_clean(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-p1l16-secret")
    payload = run_p1l16_multimodal_openworld_generalization(output_dir=tmp_path / "p1l16")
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
    with Image.open(media_paths["scene_png"]) as image:
        assert image.size == (960, 540)
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    payload_json = json.loads(serialized)
    assert payload_json["summary"]["teacher_off_committed_text"] == WITHHELD_TARGET
    for text in (html, markdown, serialized):
        assert "P1-L-16" in text
        assert "黄色苹果" in text
        assert "teacher-off" in text
        assert "状态池能量加权" in text or "state_pool_energy_weighted_synthesis" in text
        assert "redacted-test-secret-p1l16-secret" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

