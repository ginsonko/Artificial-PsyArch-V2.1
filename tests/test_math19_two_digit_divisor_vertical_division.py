from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math19_two_digit_divisor_vertical_division import BAD_ENCODING_MARKERS, run_math19_two_digit_divisor_vertical_division


def test_math19_passes_two_digit_divisor_vertical_division(tmp_path) -> None:
    payload = run_math19_two_digit_divisor_vertical_division(output_dir=tmp_path / "math19")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["round_count"] >= 7
    assert summary["practice_count"] >= 70
    assert summary["new_random_prompt_count"] == summary["practice_count"]
    assert summary["zero_quotient_case_count"] >= 10
    assert summary["three_digit_quotient_case_count"] >= 25
    assert summary["remainder_case_count"] >= 25
    assert summary["exact_case_count"] >= 12
    assert summary["high_pressure_case_count"] >= 20
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["first_round_first_correct_rate"] <= 0.35
    assert summary["last_round_first_correct_rate"] > summary["first_round_first_correct_rate"]
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["last_round_revision_count"] < summary["first_round_revision_count"]
    assert summary["pre_submit_revision_count"] >= 14
    assert summary["post_feedback_revision_count"] >= 10
    assert summary["next_step"] == "Math-20"


def test_math19_package_is_vertical_process_not_lookup_table(tmp_path) -> None:
    payload = run_math19_two_digit_divisor_vertical_division(output_dir=tmp_path / "math19")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v19"
    assert package["policy"] == "cumulative_skill_experience_two_digit_divisor_vertical_division_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v18"
    assert len(package["math19_vertical_division_practice_events"]) >= 70
    assert len(package["math19_vertical_step_events"]) >= 140
    assert len(package["math19_trial_adjust_events"]) >= 140
    assert len(package["math19_multiply_back_events"]) >= 140
    assert len(package["math19_partial_subtraction_events"]) >= 140
    assert len(package["math19_reverse_check_events"]) >= 140
    assert len(package["math19_remainder_boundary_events"]) >= 140
    assert len(package["math19_local_recompute_events"]) >= 24
    assert len(package["math19_revision_events"]) >= 24
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_two_digit_divisor_vertical_division_weight_not_hard_rule" in serialized
    assert "action_chain::bring_down_trial_adjust_multiply_subtract" in serialized
    assert "action_chain::estimate_trial_multiply_compare_adjust" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math19_teacher_off_trace_and_revision_sources(tmp_path) -> None:
    payload = run_math19_two_digit_divisor_vertical_division(output_dir=tmp_path / "math19")
    required = {
        "perceive_two_digit_vertical_division_prompt",
        "recall_retained_two_digit_trial_adjust_chain",
        "bring_down_digit",
        "estimate_two_digit_trial_quotient_digit",
        "trial_multiply_estimated_digit",
        "compare_trial_product_to_prefix",
        "multiply_back_quotient_digit",
        "subtract_trial_product",
        "check_partial_remainder_boundary",
        "reread_two_digit_vertical_division_draft",
        "derive_two_digit_vertical_cognitive_feelings",
        "reverse_multiply_full_quotient_and_remainder",
        "check_final_remainder_boundary",
        "submit_two_digit_vertical_division_answer",
    }
    rounds = payload["round_summaries"]
    assert rounds[0]["first_correct_rate"] < rounds[-1]["first_correct_rate"]
    assert rounds[0]["revision_count"] > rounds[-1]["revision_count"]
    assert all(row["final_correct_rate"] == 1.0 for row in rounds)
    for case in payload["practice_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert not case["is_math18_fixed_prompt"]
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert case["final"]["quotient"] == case["expected_quotient"]
        assert case["final"]["remainder"] == case["expected_remainder"]
        assert 0 <= case["final"]["remainder"] < case["divisor"]
        assert len([row for row in case["vertical_rows"] if row["emits_quotient_digit"]]) >= 2
    pre = [case for case in payload["practice_cases"] if case["pre_submit_revised"]]
    post = [case for case in payload["practice_cases"] if case["post_feedback_revised"]]
    assert len(pre) >= 14
    assert len(post) >= 10
    assert any(case["revision_reason"] == "omit_zero_quotient_place_in_full_vertical_chain" for case in payload["practice_cases"])
    assert any(case["revision_reason"].startswith("over_estimated") for case in payload["practice_cases"])
    assert any(case["revision_reason"].startswith("under_estimated") for case in payload["practice_cases"])
    for case in pre:
        assert {"local_recompute_two_digit_vertical_chain", "replace_two_digit_vertical_answer_before_submit"}.issubset(set(case["event_types"]))
    for case in post:
        assert {
            "punishment_feedback",
            "derive_post_feedback_two_digit_vertical_feelings",
            "rerun_two_digit_vertical_chain_after_feedback",
            "replace_two_digit_vertical_answer_after_feedback",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))
        punishment = [row for row in case["trace"] if row["event_type"] == "punishment_feedback"][0]
        assert punishment["feedback"]["answer_payload"] is None


def test_math19_uses_cognitive_feelings_and_soft_composition(tmp_path) -> None:
    payload = run_math19_two_digit_divisor_vertical_division(output_dir=tmp_path / "math19")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    assert any("practice curve" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_two_digit_divisor_vertical_division_weight_not_hard_rule" in serialized
    assert "cumulative_skill_experience_two_digit_divisor_vertical_division_only" in serialized


def test_math19_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math19-secret")
    payload = run_math19_two_digit_divisor_vertical_division(output_dir=tmp_path / "math19")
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
            assert "Math-19" in text
            assert "两位数除数竖式除法" in text
        assert "cumulative_skill_experience_two_digit_divisor_vertical_division_only" in text
        assert "redacted-test-secret-math19-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

