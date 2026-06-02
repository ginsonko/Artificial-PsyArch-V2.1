from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l7_skill_scaffold_fade_retention import run_p1l7_skill_scaffold_fade_retention


def test_p1l7_skill_scaffold_fade_retention_passes(tmp_path) -> None:
    payload = run_p1l7_skill_scaffold_fade_retention(output_dir=tmp_path / "p1l7")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["teacher_off_committed_text"] == "我喜欢记录"
    assert summary["delayed_teacher_off_committed_text"] == "我喜欢思考"


def test_p1l7_stage_progression_and_fade_contract(tmp_path) -> None:
    payload = run_p1l7_skill_scaffold_fade_retention(output_dir=tmp_path / "p1l7")
    stages = payload["stages"]
    baseline = stages["baseline_no_teacher"]
    strong = stages["strong_scaffold"]
    weak = stages["weak_scaffold"]
    feedback_only = stages["feedback_only"]
    retention = stages["teacher_off_retention"]
    delayed = stages["delayed_teacher_off_retention"]

    assert baseline["with_slip"] is True
    assert baseline["teacher_action_bias_count"] == 0
    assert baseline["teacher_feedback_count"] == 0
    assert baseline["exact_target"] is True
    assert baseline["committed_text"] == "我喜欢学习"

    assert strong["teacher_action_bias_count"] > 0
    assert strong["exact_target"] is True
    assert strong["first_revision_tick"] >= 0
    assert strong["committed_text"] == "我喜欢学习"

    assert weak["teacher_action_bias_count"] > 0
    assert weak["teacher_effective_strength_start"] < strong["teacher_effective_strength_start"]
    assert weak["exact_target"] is True

    assert feedback_only["mode"] == "feedback_only"
    assert feedback_only["teacher_action_bias_count"] == 0
    assert feedback_only["teacher_feedback_count"] > 0
    assert feedback_only["exact_target"] is True

    assert retention["mode"] == "off"
    assert retention["teacher_action_bias_count"] == 0
    assert retention["teacher_feedback_count"] == 0
    assert retention["reread_before_commit"] is True
    assert retention["exact_target"] is True

    assert delayed["teacher_action_bias_count"] == 0
    assert delayed["reread_before_commit"] is True
    assert delayed["exact_target"] is True


def test_p1l7_teacher_off_typo_repair_upgrade_is_explicit(tmp_path) -> None:
    payload = run_p1l7_skill_scaffold_fade_retention(output_dir=tmp_path / "p1l7")
    probe = payload["stages"]["teacher_off_slip_limit_probe"]
    assert probe["with_slip"] is True
    assert probe["teacher_action_bias_count"] == 0
    assert probe["teacher_feedback_count"] == 0
    assert probe["exact_target"] is True
    assert probe["first_revision_tick"] >= 0
    assert probe["committed_text"] == "我喜欢复盘"
    limits = "\n".join(payload["summary"]["honest_limits"])
    assert "P1-L-7b" in limits


def test_p1l7_strong_insert_hints_use_current_expected_token(tmp_path) -> None:
    payload = run_p1l7_skill_scaffold_fade_retention(output_dir=tmp_path / "p1l7")
    strong_rows = payload["stages"]["strong_scaffold"]["rows"]
    insert_biases = [
        (row, bias)
        for row in strong_rows
        for bias in row["teacher_intervention"]["action_biases"]
        if bias["action_id"] == "action::text_insert"
    ]
    assert insert_biases
    for row, bias in insert_biases:
        assert bias["params"].get("token") == row["expected_token"]
        assert "content_from_current_cstar_not_skill_script" in bias["notes"]
    serialized = str(payload)
    assert "fixed_sentence" not in serialized
    assert "hardcoded" not in serialized.lower()


def test_p1l7_artifacts_are_clean_and_include_public_explanation(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-p1l7-test-secret")
    payload = run_p1l7_skill_scaffold_fade_retention(output_dir=tmp_path / "p1l7")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    for text in (serialized, html, markdown):
        assert "redacted-test-secret-p1l7-test-secret" not in text
        assert "P1-L-7" in text
        assert "小白解释" in text or "像教孩子" in text
        assert "诚实边界" in text or "honest_limits" in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
        assert "\ufffd" not in text
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"

