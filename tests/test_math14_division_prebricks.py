from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math14_division_prebricks import run_math14_division_prebricks
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math14_passes_division_prebricks(tmp_path) -> None:
    payload = run_math14_division_prebricks(output_dir=tmp_path / "math14")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["practice_count"] >= 50
    assert summary["exact_case_count"] >= 15
    assert summary["remainder_case_count"] >= 15
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["pre_submit_revision_count"] >= 10
    assert summary["post_feedback_revision_count"] >= 4
    assert summary["grouping_event_count"] >= summary["practice_count"]
    assert summary["repeated_subtraction_event_count"] >= summary["practice_count"]
    assert summary["reverse_multiplication_event_count"] >= summary["practice_count"] * 2
    assert summary["remainder_boundary_event_count"] >= summary["practice_count"] * 2
    assert summary["next_step"] == "Math-15"


def test_math14_package_is_prebricks_not_answer_table(tmp_path) -> None:
    payload = run_math14_division_prebricks(output_dir=tmp_path / "math14")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v14"
    assert package["policy"] == "cumulative_skill_experience_division_prebricks_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v13"
    assert len(package["math14_division_practice_events"]) >= 50
    assert len(package["math14_grouping_events"]) >= 50
    assert len(package["math14_repeated_subtraction_events"]) >= 50
    assert len(package["math14_reverse_multiplication_events"]) >= 100
    assert len(package["math14_remainder_boundary_events"]) >= 100
    assert len(package["math14_pre_submit_revision_events"]) >= 10
    assert len(package["math14_post_feedback_revision_events"]) >= 4
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_division_prebrick_weight_not_hard_rule" in serialized
    assert "action_chain::multiply_then_add_remainder" in serialized
    assert "action_chain::division_grouping_or_contained_subtraction" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math14_teacher_off_and_two_revision_sources(tmp_path) -> None:
    payload = run_math14_division_prebricks(output_dir=tmp_path / "math14")
    required = {
        "perceive_division_prompt",
        "recall_division_prebrick_candidates",
        "run_grouping_or_contained_division",
        "write_division_candidate",
        "reread_division_candidate",
        "derive_cognitive_feelings",
        "reverse_multiply_candidate",
        "check_remainder_boundary",
        "submit_division_answer",
    }
    for case in payload["practice_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert case["final"]["quotient"] == case["expected_quotient"]
        assert case["final"]["remainder"] == case["expected_remainder"]
    pre = [case for case in payload["practice_cases"] if case["pre_submit_revised"]]
    post = [case for case in payload["practice_cases"] if case["post_feedback_revised"]]
    assert len(pre) >= 10
    assert len(post) >= 4
    for case in pre:
        assert case["revision_source"] == "pre_submit_self_check"
        assert "replace_division_candidate_before_submit" in case["event_types"]
        assert "punishment_feedback" not in case["event_types"]
        assert case["submitted_correct"]
    for case in post:
        assert case["revision_source"] == "post_feedback_punishment"
        assert {
            "punishment_feedback",
            "derive_post_feedback_cognitive_feelings",
            "rerun_repeated_subtraction_after_feedback",
            "replace_division_candidate_after_feedback",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))
        assert not case["submitted_correct"]


def test_math14_uses_cognitive_feelings_and_soft_bias(tmp_path) -> None:
    payload = run_math14_division_prebricks(output_dir=tmp_path / "math14")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_division_prebrick_weight_not_hard_rule" in serialized


def test_math14_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-math14-secret")
    payload = run_math14_division_prebricks(output_dir=tmp_path / "math14")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png", "final_report", "experience_package"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 300, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"
    for key in ("html", "markdown", "final_report", "json", "experience_package"):
        text = Path(paths[key]).read_text(encoding="utf-8")
        if key != "experience_package":
            assert "Math-14" in text
            assert "除法前置积木" in text
        assert "cumulative_skill_experience_division_prebricks_only" in text
        assert "redacted-math14-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
