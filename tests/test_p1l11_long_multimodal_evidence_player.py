from __future__ import annotations

import json
from pathlib import Path

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l11_long_multimodal_evidence_player import run_p1l11_long_multimodal_evidence_player


def test_p1l11_long_multimodal_evidence_player_passes(tmp_path) -> None:
    payload = run_p1l11_long_multimodal_evidence_player(output_dir=tmp_path / "p1l11")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]
    assert payload["timing_policy"]["episode_ticks"] >= 100
    assert payload["summary"]["teacher_off_final_commit"] == "黄色香蕉在右边"
    assert payload["summary"]["teacher_off_target"] == "黄色香蕉在右边"


def test_p1l11_teacher_off_boundary_and_process(tmp_path) -> None:
    payload = run_p1l11_long_multimodal_evidence_player(output_dir=tmp_path / "p1l11")
    frames = payload["frames"]
    teacher_off = [frame for frame in frames if frame["stage_id"] == "teacher_off_yellow_banana_right"]
    assert teacher_off
    assert all(frame["teacher_boundary"]["teacher_action_bias_count"] == 0 for frame in teacher_off)
    assert all(frame["teacher_boundary"]["teacher_state_item_count"] == 0 for frame in teacher_off)
    assert all(frame["teacher_boundary"]["teacher_feedback_count"] == 0 for frame in teacher_off)
    event_types = [event for frame in teacher_off for event in frame["event_types"]]
    assert "insert" in event_types
    assert "reread" in event_types
    assert "replace" in event_types
    assert "commit" in event_types
    assert any(frame["slip_event"] for frame in teacher_off)


def test_p1l11_frames_expose_energy_field_and_cstar(tmp_path) -> None:
    payload = run_p1l11_long_multimodal_evidence_player(output_dir=tmp_path / "p1l11")
    frames = payload["frames"]
    assert any(frame["state_energy_bars"] for frame in frames)
    assert any(frame["action_drive_bars"] for frame in frames)
    assert any((frame["cstar"] or {}).get("next_token") for frame in frames)
    assert any(frame["opportunities"] for frame in frames)
    assert any(bar["label"] == "违和感" for frame in frames for bar in frame["state_energy_bars"])
    assert any(bar["selected"] for frame in frames for bar in frame["action_drive_bars"])
    assert all(frame["display_only"] is True for frame in frames[:10])


def test_p1l11_media_and_reports_are_clean(tmp_path) -> None:
    payload = run_p1l11_long_multimodal_evidence_player(output_dir=tmp_path / "p1l11")
    paths = payload["output_paths"]
    media = payload["media"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    for path_text in [
        media["original_audio"]["path"],
        media["inner_audio"]["path"],
        media["keyframe_png"],
    ]:
        path = Path(path_text)
        assert path.exists()
        assert path.stat().st_size > 200
    assert media["original_audio"]["duration_seconds"] >= 2.0
    assert media["inner_audio"]["duration_seconds"] >= 8.0
    assert media["inner_audio"]["raw_audio_replay_used"] is False
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    for text in (html, markdown, serialized):
        assert "P1-L-11" in text
        assert "黄色香蕉在右边" in text
        assert "状态场" in text
        assert "teacher-off" in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

