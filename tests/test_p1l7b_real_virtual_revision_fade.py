from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l7b_real_virtual_revision_fade import run_p1l7b_real_virtual_revision_fade


def test_p1l7b_real_virtual_revision_fade_passes(tmp_path) -> None:
    payload = run_p1l7b_real_virtual_revision_fade(output_dir=tmp_path / "p1l7b")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]
    assert payload["summary"]["teacher_off_committed_text"] == "我喜欢复盘"
    assert payload["summary"]["teacher_off_action_bias_count"] == 0
    assert payload["summary"]["teacher_off_feedback_count"] == 0


def test_p1l7b_stage_progression_and_teacher_off_contract(tmp_path) -> None:
    payload = run_p1l7b_real_virtual_revision_fade(output_dir=tmp_path / "p1l7b")
    stages = payload["stages"]
    baseline = stages["baseline_no_teacher_slip"]
    strong = stages["strong_scaffold_revision"]
    weak = stages["weak_scaffold_revision"]
    feedback_only = stages["feedback_only_revision"]
    teacher_off = stages["teacher_off_new_slip"]

    assert baseline["with_slip"] is True
    assert baseline["teacher_action_bias_count"] == 0
    assert baseline["teacher_feedback_count"] == 0
    assert baseline["repaired_to_target"] is True
    assert baseline["parameter_learning_count"] == 0

    assert strong["teacher_action_bias_count"] > 0
    assert strong["repaired_to_target"] is True
    assert strong["reread_before_replace"] is True
    assert strong["parameter_event_count"] > 0
    assert strong["parameter_learning_count"] > 0

    assert weak["teacher_action_bias_count"] > 0
    assert weak["repaired_to_target"] is True
    assert weak["action_bias_strength_sum"] < strong["action_bias_strength_sum"]

    assert feedback_only["teacher_action_bias_count"] == 0
    assert feedback_only["teacher_feedback_count"] > 0
    assert feedback_only["repaired_to_target"] is True

    assert teacher_off["teacher_action_bias_count"] == 0
    assert teacher_off["teacher_feedback_count"] == 0
    assert teacher_off["repaired_to_target"] is True
    assert teacher_off["reread_before_replace"] is True
    assert teacher_off["replace_parameter_bias_seen"] or teacher_off["replace_outcome_memory_seen"]


def test_p1l7b_guards_prevent_hard_replace_and_random_rewrite(tmp_path) -> None:
    payload = run_p1l7b_real_virtual_revision_fade(output_dir=tmp_path / "p1l7b")
    no_reread = payload["stages"]["teacher_off_no_reread_guard"]
    coherent = payload["stages"]["teacher_off_coherent_novel_guard"]
    assert no_reread["passed"] is True
    assert no_reread["immediate_replace_selected"] is False
    assert no_reread["first_reread_tick"] >= 0
    if no_reread["first_replace_tick"] >= 0:
        assert no_reread["first_reread_tick"] <= no_reread["first_replace_tick"]
    assert coherent["passed"] is True
    assert coherent["first_replace_tick"] < 0
    assert coherent["committed_text"] == "我喜欢观察"


def test_p1l7b_artifacts_are_clean_and_explain_boundaries(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-p1l7b-test-secret")
    payload = run_p1l7b_real_virtual_revision_fade(output_dir=tmp_path / "p1l7b")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    for text in (serialized, html, markdown):
        assert "redacted-test-secret-p1l7b-test-secret" not in text
        assert "P1-L-7b" in text
        assert "小白解释" in text or "老师先演示" in text
        assert "target_text" in text
        assert "不是开放世界完整语言能力" in text or "open world" in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
        assert "\ufffd" not in text
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"

