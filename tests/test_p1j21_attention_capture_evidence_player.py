from __future__ import annotations

from pathlib import Path

from experiments.p1j21_attention_capture_evidence_player import run_p1j21_attention_capture_evidence_player


def test_p1j21_attention_capture_evidence_player_passes(tmp_path) -> None:
    result = run_p1j21_attention_capture_evidence_player(output_dir=tmp_path / "p1j21")

    assert result["passed"] is True
    assert Path(result["html_player_path"]).exists()
    assert Path(result["replay_json_path"]).exists()
    payload = result["player_payload"]
    assert all(payload["pass_conditions"].values()), payload["pass_conditions"]
    assert payload["cognition_feedback"] == "none"


def test_p1j21_player_distills_real_p1j20_tick_evidence(tmp_path) -> None:
    result = run_p1j21_attention_capture_evidence_player(output_dir=tmp_path / "p1j21")
    payload = result["player_payload"]
    frames = payload["frames"]

    assert len(frames) == 14
    assert [frame["tick"] for frame in frames] == list(range(14))
    assert {"build", "stable", "capture", "quiet"} <= {frame["phase"] for frame in frames}
    assert {"left", "right"} <= {
        frame["focus"]["zone"]
        for frame in frames
        if frame["phase"] == "capture"
    }
    assert any(frame["thought"]["alpha_visible"] for frame in frames if frame["phase"] == "stable")
    assert any(frame["thought"]["alpha_visible"] for frame in frames if frame["phase"] == "quiet")
    assert any(
        {"unfinished_soft_recovery", "no_param_recent_context"} & set(frame["thought"]["recall_modes"])
        for frame in frames
        if frame["phase"] == "quiet"
    )
    assert any(frame["objects"] for frame in frames)
    assert any(frame["focus"]["resolution_summary"].get("variable_resolution_active") for frame in frames)


def test_p1j21_player_shows_parameterized_gaze_and_read_only_audio_boundary(tmp_path) -> None:
    result = run_p1j21_attention_capture_evidence_player(output_dir=tmp_path / "p1j21")
    payload = result["player_payload"]
    frames = payload["frames"]

    assert payload["metrics"]["parameter_feedback_ticks"]
    assert any(frame["actions"]["parameter_feedback_count"] > 0 for frame in frames)
    assert any(frame["gaze_action"]["primary_move_target"].startswith("vision_obj::") for frame in frames)
    assert all(
        not frame["audio"]["enabled"]
        or (frame["audio"]["role"] == "state_pool_synthesis" and frame["audio"]["asset_id"] == "")
        for frame in frames
    )


def test_p1j21_html_contains_visible_player_contract(tmp_path) -> None:
    result = run_p1j21_attention_capture_evidence_player(output_dir=tmp_path / "p1j21")
    html = Path(result["html_player_path"]).read_text(encoding="utf-8")

    assert "APV2.1 不注意与注意抢占连续证据" in html
    assert "scene" in html
    assert "timeline" in html
    assert "alpha 思路" in html
    assert "cognition_feedback" in html
    assert "evidence-data" in html
