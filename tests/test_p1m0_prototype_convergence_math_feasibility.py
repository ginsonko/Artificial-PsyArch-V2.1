from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1m0_prototype_convergence_math_feasibility import run_p1m0_prototype_convergence_math_feasibility


def test_p1m0_passes_and_answers_planning_questions(tmp_path) -> None:
    payload = run_p1m0_prototype_convergence_math_feasibility(output_dir=tmp_path / "p1m0")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert "16-26" in summary["short_answer"]
    assert "一到两周" in summary["time_estimate"]
    assert summary["next_step"] == "P1-M-1 Skill Scaffold Protocol v2"
    assert "不能直接跳到开放随机小学题稳定正确" in summary["math_verdict"]


def test_p1m0_preserves_ap_philosophy_boundaries(tmp_path) -> None:
    payload = run_p1m0_prototype_convergence_math_feasibility(output_dir=tmp_path / "p1m0")
    guardrails = "\n".join(payload["philosophy_guardrails"])
    assert "all-SA" in guardrails
    assert "soft bias" in guardrails
    assert "teacher-off" in guardrails
    assert "no hardcoded answers" in guardrails
    assert "parameterized actions" in guardrails
    assert "action_bias/state_items/feedback" in guardrails


def test_p1m0_backlog_and_deferred_items_are_prioritized(tmp_path) -> None:
    payload = run_p1m0_prototype_convergence_math_feasibility(output_dir=tmp_path / "p1m0")
    backlog = payload["short_term_backlog"]
    ids = [item["id"] for item in backlog]
    assert ids[:3] == ["P1-M-1", "P1-M-2", "P1-M-3"]
    assert any(item["id"] == "P1-M-6" and item["estimated_nodes"] == "5-8" for item in backlog)
    assert all(item["status"] in {"now", "soon"} for item in backlog)
    deferred = "\n".join(item["item"] + item["reason"] for item in payload["deferred_after_convergence"])
    assert "真实桌宠" in deferred
    assert "长跑" in deferred
    assert "真 PG" in deferred


def test_p1m0_math_curriculum_requires_teacher_off_without_answer_injection(tmp_path) -> None:
    payload = run_p1m0_prototype_convergence_math_feasibility(output_dir=tmp_path / "p1m0")
    curriculum = payload["math_curriculum"]
    assert [row["id"] for row in curriculum] == ["Math-0", "Math-1", "Math-2", "Math-3", "Math-4", "Math-5"]
    joined = "\n".join(row["teach"] + row["teacher_off_probe"] + row["risk"] for row in curriculum)
    assert "teacher-off" in joined
    assert "答案不能作为参数" in joined
    assert "if-else" in joined
    assert "数量 grounding" in joined
    assert "count_step" in joined
    assert "重算" in joined


def test_p1m0_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "sk-p1m0-secret")
    payload = run_p1m0_prototype_convergence_math_feasibility(output_dir=tmp_path / "p1m0")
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
        assert "P1-M-0" in text
        assert "小学数学" in text
        assert "teacher-off" in text
        assert "sk-p1m0-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
