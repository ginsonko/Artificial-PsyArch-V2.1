from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math15_one_digit_vertical_division import run_math15_one_digit_vertical_division
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math15_passes_one_digit_vertical_division(tmp_path) -> None:
    payload = run_math15_one_digit_vertical_division(output_dir=tmp_path / "math15")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["round_count"] >= 5
    assert summary["practice_count"] >= 50
    assert summary["two_digit_case_count"] >= 12
    assert summary["three_digit_case_count"] >= 24
    assert summary["exact_case_count"] >= 15
    assert summary["remainder_case_count"] >= 15
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["pre_submit_revision_count"] >= 10
    assert summary["post_feedback_revision_count"] >= 4
    assert summary["vertical_step_event_count"] >= summary["practice_count"] * 2
    assert summary["quotient_digit_event_count"] >= summary["practice_count"] * 2
    assert summary["partial_product_event_count"] >= summary["practice_count"] * 2
    assert summary["partial_subtraction_event_count"] >= summary["practice_count"] * 2
    assert summary["reverse_check_event_count"] >= summary["practice_count"] * 2
    assert summary["remainder_boundary_event_count"] >= summary["practice_count"] * 2
    assert summary["next_step"] == "Math-16"


def test_math15_package_is_vertical_process_not_lookup_table(tmp_path) -> None:
    payload = run_math15_one_digit_vertical_division(output_dir=tmp_path / "math15")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v15"
    assert package["policy"] == "cumulative_skill_experience_one_digit_vertical_division_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v14"
    assert len(package["math15_vertical_division_practice_events"]) >= 50
    assert len(package["math15_vertical_step_events"]) >= 100
    assert len(package["math15_quotient_digit_events"]) >= 100
    assert len(package["math15_partial_product_events"]) >= 100
    assert len(package["math15_partial_subtraction_events"]) >= 100
    assert len(package["math15_reverse_check_events"]) >= 100
    assert len(package["math15_remainder_boundary_events"]) >= 100
    assert len(package["math15_pre_submit_revision_events"]) >= 10
    assert len(package["math15_post_feedback_revision_events"]) >= 4
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_one_digit_vertical_division_weight_not_hard_rule" in serialized
    assert "action_chain::bring_down_estimate_multiply_subtract_check" in serialized
    assert "action_chain::multiply_then_add_remainder" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math15_teacher_off_trace_and_revision_sources(tmp_path) -> None:
    payload = run_math15_one_digit_vertical_division(output_dir=tmp_path / "math15")
    required = {
        "perceive_vertical_division_prompt",
        "recall_division_prebrick_chain",
        "align_long_division_layout",
        "bring_down_digit",
        "estimate_quotient_digit",
        "multiply_quotient_digit_by_divisor",
        "subtract_partial_product",
        "check_partial_remainder_boundary",
        "reread_long_division_draft",
        "derive_long_division_cognitive_feelings",
        "reverse_multiply_full_quotient_and_remainder",
        "check_final_remainder_boundary",
        "submit_vertical_division_answer",
    }
    for case in payload["practice_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert "action_feedback_enter_state_field" in case["event_types"]
        assert "successor_bias_recall_next_vertical_division_action" in case["event_types"]
        assert case["final"]["quotient"] == case["expected_quotient"]
        assert case["final"]["remainder"] == case["expected_remainder"]
        assert len(case["long_division_rows"]) == case["digit_count"]
    pre = [case for case in payload["practice_cases"] if case["pre_submit_revised"]]
    post = [case for case in payload["practice_cases"] if case["post_feedback_revised"]]
    assert len(pre) >= 10
    assert len(post) >= 4
    for case in pre:
        assert case["revision_source"] == "pre_submit_self_check"
        assert "replace_vertical_division_candidate_before_submit" in case["event_types"]
        assert "punishment_feedback" not in case["event_types"]
        assert case["submitted_correct"]
    for case in post:
        assert case["revision_source"] == "post_feedback_punishment"
        assert {
            "punishment_feedback",
            "derive_post_feedback_long_division_feelings",
            "rerun_long_division_chain_after_feedback",
            "replace_vertical_division_answer_after_feedback",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))
        assert not case["submitted_correct"]


def test_math15_uses_cognitive_feelings_and_soft_bias(tmp_path) -> None:
    payload = run_math15_one_digit_vertical_division(output_dir=tmp_path / "math15")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_one_digit_vertical_division_weight_not_hard_rule" in serialized


def test_math15_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math15-secret")
    payload = run_math15_one_digit_vertical_division(output_dir=tmp_path / "math15")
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
            assert "Math-15" in text
            assert "一位数除数竖式除法" in text
        assert "cumulative_skill_experience_one_digit_vertical_division_only" in text
        assert "redacted-test-secret-math15-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

