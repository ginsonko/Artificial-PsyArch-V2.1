from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math20_two_digit_divisor_random_retention import BAD_ENCODING_MARKERS, run_math20_two_digit_divisor_random_retention


def test_math20_passes_random_retention_curve(tmp_path) -> None:
    payload = run_math20_two_digit_divisor_random_retention(output_dir=tmp_path / "math20")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["round_count"] >= 10
    assert summary["practice_count"] >= 120
    assert summary["new_random_prompt_count"] == summary["practice_count"]
    assert summary["zero_quotient_case_count"] >= 20
    assert summary["three_digit_quotient_case_count"] >= 45
    assert summary["remainder_case_count"] >= 60
    assert summary["exact_case_count"] >= 24
    assert summary["high_pressure_case_count"] >= 30
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["first_round_first_correct_rate"] <= 0.45
    assert summary["last_round_first_correct_rate"] >= 0.85
    assert summary["last_round_first_correct_rate"] > summary["first_round_first_correct_rate"]
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["last_round_revision_count"] < summary["first_round_revision_count"]
    assert summary["pre_submit_revision_count"] >= 16
    assert summary["post_feedback_revision_count"] >= 10
    assert summary["next_step"] == "Math-21"


def test_math20_package_is_retention_not_lookup_table(tmp_path) -> None:
    payload = run_math20_two_digit_divisor_random_retention(output_dir=tmp_path / "math20")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v20"
    assert package["policy"] == "cumulative_skill_experience_two_digit_divisor_vertical_division_random_retention_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v19"
    assert len(package["math20_vertical_retention_practice_events"]) >= 120
    assert len(package["math20_vertical_step_events"]) >= 240
    assert len(package["math20_trial_adjust_events"]) >= 240
    assert len(package["math20_multiply_back_events"]) >= 240
    assert len(package["math20_partial_subtraction_events"]) >= 240
    assert len(package["math20_reverse_check_events"]) >= 240
    assert len(package["math20_remainder_boundary_events"]) >= 240
    assert len(package["math20_local_recompute_events"]) >= 28
    assert len(package["math20_revision_events"]) >= 28
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_two_digit_divisor_vertical_retention_weight_not_hard_rule" in serialized
    assert "action_chain::bring_down_trial_adjust_multiply_subtract" in serialized
    assert "action_chain::estimate_trial_multiply_compare_adjust" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math20_teacher_off_trace_and_curve(tmp_path) -> None:
    payload = run_math20_two_digit_divisor_random_retention(output_dir=tmp_path / "math20")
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
    assert rounds[0]["process_stability_avg"] < rounds[-1]["process_stability_avg"]
    assert all(row["final_correct_rate"] == 1.0 for row in rounds)
    for case in payload["practice_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert not case["is_math19_fixed_prompt"]
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert case["final"]["quotient"] == case["expected_quotient"]
        assert case["final"]["remainder"] == case["expected_remainder"]
        assert 0 <= case["final"]["remainder"] < case["divisor"]
        assert len([row for row in case["vertical_rows"] if row["emits_quotient_digit"]]) >= 2
    pre = [case for case in payload["practice_cases"] if case["pre_submit_revised"]]
    post = [case for case in payload["practice_cases"] if case["post_feedback_revised"]]
    assert len(pre) >= 16
    assert len(post) >= 10
    for case in post:
        punishment = [row for row in case["trace"] if row["event_type"] == "punishment_feedback"][0]
        assert punishment["feedback"]["answer_payload"] is None


def test_math20_uses_cognitive_feelings_and_soft_retention(tmp_path) -> None:
    payload = run_math20_two_digit_divisor_random_retention(output_dir=tmp_path / "math20")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    assert any("practice curve" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_two_digit_divisor_vertical_retention_weight_not_hard_rule" in serialized
    assert "cumulative_skill_experience_two_digit_divisor_vertical_division_random_retention_only" in serialized


def test_math20_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math20-secret")
    payload = run_math20_two_digit_divisor_random_retention(output_dir=tmp_path / "math20")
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
            assert "Math-20" in text
            assert "两位数除数竖式随机保持曲线" in text
        assert "cumulative_skill_experience_two_digit_divisor_vertical_division_random_retention_only" in text
        assert "redacted-test-secret-math20-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

