from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l10_multimodal_draft_revision_loop import run_p1l10_multimodal_draft_revision_loop


def test_p1l10_multimodal_draft_revision_loop_passes(tmp_path) -> None:
    payload = run_p1l10_multimodal_draft_revision_loop(output_dir=tmp_path / "p1l10")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]
    assert payload["summary"]["teacher_off_committed_text"] == "黄色香蕉在右边"
    assert payload["summary"]["teacher_off_target_text"] == "黄色香蕉在右边"


def test_p1l10_teacher_off_boundary_and_actions(tmp_path) -> None:
    payload = run_p1l10_multimodal_draft_revision_loop(output_dir=tmp_path / "p1l10")
    teacher_off = payload["stages"]["teacher_off_yellow_banana_right"]
    assert teacher_off["teacher_action_bias_count"] == 0
    assert teacher_off["teacher_state_item_count"] == 0
    assert teacher_off["teacher_feedback_count"] == 0
    assert teacher_off["reread_before_first_repair"] is True
    assert teacher_off["event_counts"]["replace"] > 0
    assert teacher_off["event_counts"]["commit"] > 0
    assert teacher_off["slip_events"]
    assert "action::text_reread" in {action for row in teacher_off["rows"] for action in row["selected_actions"]}


def test_p1l10_multimodal_state_and_teacher_params_clean(tmp_path) -> None:
    payload = run_p1l10_multimodal_draft_revision_loop(output_dir=tmp_path / "p1l10")
    teacher_off = payload["stages"]["teacher_off_yellow_banana_right"]
    assert any(
        row["state_item_families"].get("vision_scene", 0) > 0
        and row["state_item_families"].get("audio_event", 0) > 0
        and (row["state_item_families"].get("text", 0) > 0 or row["state_item_families"].get("text_action", 0) > 0)
        for row in teacher_off["rows"]
    )
    assert payload["summary"]["pass_conditions"]["teacher_params_do_not_contain_targets"]
    serialized = Path(payload["output_paths"]["json"]).read_text(encoding="utf-8")
    assert "sk-" not in serialized


def test_p1l10_media_artifacts_and_reports_are_clean(tmp_path) -> None:
    payload = run_p1l10_multimodal_draft_revision_loop(output_dir=tmp_path / "p1l10")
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
    for text in (html, markdown, serialized):
        assert "P1-L-10" in text
        assert "黄色香蕉在右边" in text
        assert "状态池能量加权" in text or "state_pool_energy_weighted_synthesis" in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
