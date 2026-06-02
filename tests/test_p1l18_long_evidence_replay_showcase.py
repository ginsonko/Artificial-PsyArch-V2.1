from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l18_long_evidence_replay_showcase import run_p1l18_long_evidence_replay_showcase


def test_p1l18_replay_showcase_passes_and_is_read_only(tmp_path) -> None:
    payload = run_p1l18_long_evidence_replay_showcase(output_dir=tmp_path / "p1l18")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert payload["cognition_feedback"] == "none"
    assert payload["display_only"] is True
    assert payload["source_artifact"] == "P1-L-17"
    assert summary["source_passed"] is True
    assert summary["teacher_off_counts"] == {"action_bias": 0, "state_items": 0, "feedback": 0}


def test_p1l18_frames_and_keyframes_cover_core_evidence(tmp_path) -> None:
    payload = run_p1l18_long_evidence_replay_showcase(output_dir=tmp_path / "p1l18")
    frames = payload["frames"]
    keyframes = payload["keyframes"]
    kinds = {kind for frame in keyframes for kind in frame["kinds"]}

    assert len(frames) >= 300
    assert len(keyframes) >= 12
    assert {"slip_repair", "familiar_no_capture", "interrupt", "recall", "commit"}.issubset(kinds)
    assert any(frame["short_term"]["source_semantics"].startswith("短期回想") for frame in keyframes)
    assert any(frame["teacher_boundary"] == {"teacher_action_bias_count": 0, "teacher_state_item_count": 0, "teacher_feedback_count": 0} for frame in frames)
    assert all(frame["display_only"] is True for frame in frames[:20])
    assert any(bar["label"] == "短期记忆残响" for frame in frames for bar in frame["state_energy_bars"])
    assert any(bar["selected"] for frame in frames for bar in frame["action_drive_bars"])


def test_p1l18_contains_final_sends_and_beginner_explanations(tmp_path) -> None:
    payload = run_p1l18_long_evidence_replay_showcase(output_dir=tmp_path / "p1l18")
    summary = payload["summary"]
    assert summary["committed_text_by_task"] == {
        "C": "绿色苹果在右边",
        "B": "红色香蕉在右边",
        "A": "黄色苹果在左边",
    }

    joined = "\n".join(
        [payload["experiment_design"]["plain_goal"]]
        + [card["title"] + card["plain"] + card["evidence"] for card in payload["claim_cards"]]
        + [row["title"] + row["plain"] + row["evidence"] for row in payload["timeline_sections"]]
        + [frame["plain_explanation"] + frame["philosophy_explanation"] for frame in payload["keyframes"]]
        + list(payload["philosophy"].values())
        + summary["honest_limits"]
    )
    assert "P1-L-17" in joined
    assert "teacher-off" in joined
    assert "短期记忆" in joined
    assert "不是隐藏任务队列" in joined
    assert "熟悉背景" in joined
    assert "突发" in joined
    assert "黄色苹果在左边" in joined
    assert "红色香蕉在右边" in joined
    assert "绿色苹果在右边" in joined


def test_p1l18_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-p1l18-secret")
    payload = run_p1l18_long_evidence_replay_showcase(output_dir=tmp_path / "p1l18")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png", "final_report"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 300, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"

    for key in ("html", "markdown", "final_report", "json"):
        text = Path(paths[key]).read_text(encoding="utf-8")
        assert "P1-L-18" in text
        assert "replay" in text
        assert "播放" in text or key == "json"
        assert "黄色苹果在左边" in text
        assert "红色香蕉在右边" in text
        assert "绿色苹果在右边" in text
        assert "cognition_feedback" in text
        assert "redacted-test-secret-p1l18-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

