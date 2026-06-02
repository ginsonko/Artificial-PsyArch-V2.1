from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math18_two_digit_divisor_trial_adjust import run_math18_two_digit_divisor_trial_adjust
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math18_passes_two_digit_divisor_trial_adjust(tmp_path) -> None:
    payload = run_math18_two_digit_divisor_trial_adjust(output_dir=tmp_path / "math18")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["round_count"] >= 8
    assert summary["practice_count"] >= 80
    assert summary["new_random_prompt_count"] == summary["practice_count"]
    assert summary["adjust_down_case_count"] >= 16
    assert summary["adjust_up_case_count"] >= 12
    assert summary["zero_digit_case_count"] >= 8
    assert summary["high_pressure_case_count"] >= 18
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["first_round_first_correct_rate"] <= 0.35
    assert summary["last_round_first_correct_rate"] > summary["first_round_first_correct_rate"]
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["last_round_revision_count"] < summary["first_round_revision_count"]
    assert summary["pre_submit_revision_count"] >= 16
    assert summary["post_feedback_revision_count"] >= 10
    assert summary["next_step"] == "Math-19"


def test_math18_package_is_trial_adjust_not_lookup_table(tmp_path) -> None:
    payload = run_math18_two_digit_divisor_trial_adjust(output_dir=tmp_path / "math18")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v18"
    assert package["policy"] == "cumulative_skill_experience_two_digit_divisor_trial_adjust_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v17"
    assert len(package["math18_trial_adjust_practice_events"]) >= 80
    assert len(package["math18_estimate_events"]) >= 80
    assert len(package["math18_trial_product_events"]) >= 160
    assert len(package["math18_comparison_events"]) >= 160
    assert len(package["math18_adjustment_events"]) >= 28
    assert len(package["math18_remainder_boundary_events"]) >= 160
    assert len(package["math18_local_recompute_events"]) >= 28
    assert len(package["math18_revision_events"]) >= 28
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_two_digit_divisor_trial_adjust_weight_not_hard_rule" in serialized
    assert "action::adjust_quotient_digit" in serialized
    assert "action_chain::estimate_trial_multiply_compare_adjust" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math18_teacher_off_trace_and_adjustment_sources(tmp_path) -> None:
    payload = run_math18_two_digit_divisor_trial_adjust(output_dir=tmp_path / "math18")
    required = {
        "perceive_two_digit_divisor_trial_prompt",
        "recall_retained_division_trial_adjust_bricks",
        "estimate_quotient_digit",
        "trial_multiply_estimated_digit",
        "compare_trial_product_to_prefix",
        "check_trial_remainder_boundary",
        "derive_trial_adjust_cognitive_feelings",
        "submit_trial_adjust_digit",
    }
    rounds = payload["round_summaries"]
    assert rounds[0]["first_correct_rate"] < rounds[-1]["first_correct_rate"]
    assert rounds[0]["revision_count"] > rounds[-1]["revision_count"]
    assert all(row["final_correct_rate"] == 1.0 for row in rounds)
    for case in payload["practice_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert not case["is_math17_fixed_prompt"]
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert case["final"]["digit"] == case["expected_digit"]
        assert case["final"]["remainder"] == case["expected_remainder"]
        assert 0 <= case["final"]["digit"] <= 9
        assert 0 <= case["final"]["remainder"] < case["divisor"]
    pre = [case for case in payload["practice_cases"] if case["pre_submit_revised"]]
    post = [case for case in payload["practice_cases"] if case["post_feedback_revised"]]
    assert len(pre) >= 16
    assert len(post) >= 10
    assert any(case["revision_reason"].startswith("over_estimated") for case in payload["practice_cases"])
    assert any(case["revision_reason"].startswith("under_estimated") for case in payload["practice_cases"])
    for case in pre:
        assert {
            "local_recompute_trial_adjust_chain",
            "adjust_trial_quotient_digit_before_submit",
        }.issubset(set(case["event_types"]))
    for case in post:
        assert {
            "punishment_feedback",
            "derive_post_feedback_trial_adjust_feelings",
            "rerun_trial_multiply_compare_after_feedback",
            "adjust_trial_quotient_digit_after_feedback",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))
        punishment = [row for row in case["trace"] if row["event_type"] == "punishment_feedback"][0]
        assert punishment["feedback"]["answer_payload"] is None


def test_math18_uses_cognitive_feelings_and_soft_trial_adjustment(tmp_path) -> None:
    payload = run_math18_two_digit_divisor_trial_adjust(output_dir=tmp_path / "math18")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    assert any("practice curve" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_two_digit_divisor_trial_adjust_weight_not_hard_rule" in serialized


def test_math18_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math18-secret")
    payload = run_math18_two_digit_divisor_trial_adjust(output_dir=tmp_path / "math18")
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
            assert "Math-18" in text
            assert "两位数除数试商调商" in text
        assert "cumulative_skill_experience_two_digit_divisor_trial_adjust_only" in text
        assert "redacted-test-secret-math18-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text


