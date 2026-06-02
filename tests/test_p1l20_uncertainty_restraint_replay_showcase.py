from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l20_uncertainty_restraint_replay_showcase import run_p1l20_uncertainty_restraint_replay_showcase


def test_p1l20_replay_showcase_passes_and_is_read_only(tmp_path) -> None:
    payload = run_p1l20_uncertainty_restraint_replay_showcase(output_dir=tmp_path / "p1l20")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert payload["source_artifact"] == "P1-L-19"
    assert payload["display_only"] is True
    assert payload["cognition_feedback"] == "none"
    assert summary["source_passed"] is True
    assert summary["teacher_off_counts"] == {"action_bias": 0, "state_items": 0, "feedback": 0}


def test_p1l20_keyframes_cover_uncertainty_story(tmp_path) -> None:
    payload = run_p1l20_uncertainty_restraint_replay_showcase(output_dir=tmp_path / "p1l20")
    frames = payload["frames"]
    keyframes = payload["keyframes"]
    tags = {tag for frame in keyframes for tag in frame["tags"]}

    assert len(frames) >= 70
    assert len(keyframes) >= 8
    assert {
        "clear_commit",
        "ambiguous_restraint",
        "missing_evidence_restraint",
        "evidence_request_or_resample",
        "resolved_after_restraint",
        "final_commit",
    }.issubset(tags)
    assert any(frame["case_key"] == "ambiguous_conflict" and frame["visible_text"] == "黄色" for frame in keyframes)
    assert any(frame["case_key"] == "missing_audio" and frame["visible_text"] == "红色" for frame in keyframes)
    assert any(frame["case_key"] == "conflict_then_resolved" and frame["resolved"] for frame in keyframes)
    assert all(frame["display_only"] is True for frame in frames[:20])


def test_p1l20_emotion_panel_is_trace_based_display_explanation(tmp_path) -> None:
    payload = run_p1l20_uncertainty_restraint_replay_showcase(output_dir=tmp_path / "p1l20")
    keyframes = payload["keyframes"]
    channels = {row["key"] for frame in keyframes for row in frame["emotion_panel"]}
    assert {"uncertainty", "grasp", "dissonance", "pressure", "surprise", "evidence_gap"}.issubset(channels)
    assert {"hesitation", "evidence_seeking", "restraint", "closure"}.issubset(channels)

    for frame in keyframes:
        derived = [row for row in frame["emotion_panel"] if row["key"] in {"hesitation", "evidence_seeking", "restraint", "closure"}]
        assert derived
        assert all(row["source"].startswith("展示派生") for row in derived)
        assert any("不回写 AP" in row["source"] for row in derived)

    ambiguous = next(frame for frame in keyframes if frame["case_key"] == "ambiguous_conflict")
    panel = {row["key"]: row["value"] for row in ambiguous["emotion_panel"]}
    assert panel["uncertainty"] > panel["grasp"]
    assert panel["restraint"] > 0.45
    assert ambiguous["decision_explanation"]["title"].startswith("不提交")


def test_p1l20_beginner_report_contains_clear_claims(tmp_path) -> None:
    payload = run_p1l20_uncertainty_restraint_replay_showcase(output_dir=tmp_path / "p1l20")
    joined = "\n".join(
        [payload["plain_goal"]]
        + [payload["experiment_design"]["question"]]
        + [card["title"] + card["plain"] + card["evidence"] for card in payload["claim_cards"]]
        + [row["title"] + row["plain"] + row["evidence"] for row in payload["timeline_sections"]]
        + [frame["decision_explanation"]["title"] + frame["decision_explanation"]["plain"] for frame in payload["keyframes"]]
        + list(payload["philosophy"].values())
        + payload["summary"]["honest_limits"]
    )
    assert "P1-L-19" in joined
    assert "teacher-off" in joined
    assert "不提交" in joined
    assert "补证据" in joined
    assert "黄色苹果在左边" in joined
    assert "绿色苹果在右边" in joined
    assert "不是把答案从 LLM 写回 AP" in joined
    assert "展示解释" in joined


def test_p1l20_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-p1l20-secret")
    payload = run_p1l20_uncertainty_restraint_replay_showcase(output_dir=tmp_path / "p1l20")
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
        assert "P1-L-20" in text
        assert "cognition_feedback" in text
        assert "不确定性克制" in text or key == "json"
        assert "redacted-test-secret-p1l20-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

