from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math16_one_digit_division_random_retention import run_math16_one_digit_division_random_retention
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math16_passes_random_retention_curve(tmp_path) -> None:
    payload = run_math16_one_digit_division_random_retention(output_dir=tmp_path / "math16")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["round_count"] >= 7
    assert summary["practice_count"] >= 70
    assert summary["new_random_prompt_count"] == summary["practice_count"]
    assert summary["high_pressure_case_count"] >= 18
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["first_round_first_correct_rate"] <= 0.35
    assert summary["last_round_first_correct_rate"] > summary["first_round_first_correct_rate"]
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["last_round_revision_count"] < summary["first_round_revision_count"]
    assert summary["post_feedback_revision_count"] >= 8
    assert summary["local_recompute_count"] >= 20
    assert summary["next_step"] == "Math-17"


def test_math16_package_is_retention_not_lookup_table(tmp_path) -> None:
    payload = run_math16_one_digit_division_random_retention(output_dir=tmp_path / "math16")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v16"
    assert package["policy"] == "cumulative_skill_experience_one_digit_vertical_division_retention_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v15"
    assert len(package["math16_division_retention_practice_events"]) >= 70
    assert len(package["math16_vertical_step_events"]) >= 140
    assert len(package["math16_quotient_digit_events"]) >= 140
    assert len(package["math16_partial_product_events"]) >= 140
    assert len(package["math16_partial_subtraction_events"]) >= 140
    assert len(package["math16_reverse_check_events"]) >= 140
    assert len(package["math16_remainder_boundary_events"]) >= 140
    assert len(package["math16_local_recompute_events"]) >= 20
    assert len(package["math16_revision_events"]) >= 20
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_one_digit_vertical_division_retention_weight_not_hard_rule" in serialized
    assert "action_chain::bring_down_estimate_multiply_subtract_check" in serialized
    assert "action_chain::multiply_then_add_remainder" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math16_teacher_off_trace_and_practice_curve(tmp_path) -> None:
    payload = run_math16_one_digit_division_random_retention(output_dir=tmp_path / "math16")
    required = {
        "perceive_random_one_digit_division_prompt",
        "recall_retained_vertical_division_chain",
        "align_retained_long_division_layout",
        "bring_down_digit",
        "estimate_quotient_digit",
        "multiply_quotient_digit_by_divisor",
        "subtract_partial_product",
        "check_partial_remainder_boundary",
        "reread_retained_division_draft",
        "derive_retention_division_cognitive_feelings",
        "reverse_multiply_full_quotient_and_remainder",
        "check_final_remainder_boundary",
        "submit_retained_division_answer",
    }
    rounds = payload["round_summaries"]
    assert rounds[0]["first_correct_rate"] < rounds[-1]["first_correct_rate"]
    assert rounds[0]["revision_count"] > rounds[-1]["revision_count"]
    assert rounds[0]["process_stability_avg"] < rounds[-1]["process_stability_avg"]
    assert all(row["final_correct_rate"] == 1.0 for row in rounds)
    for case in payload["practice_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert not case["is_math15_fixed_prompt"]
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert "action_feedback_enter_state_field" in case["event_types"]
        assert "successor_bias_recall_next_vertical_division_action" in case["event_types"]
        assert len(case["long_division_rows"]) == case["digit_count"]
    corrected = [case for case in payload["practice_cases"] if case["corrected"]]
    post = [case for case in payload["practice_cases"] if case["post_feedback_revised"]]
    assert len(corrected) >= 20
    assert len(post) >= 8
    for case in post:
        assert {
            "punishment_feedback",
            "derive_post_feedback_retention_division_feelings",
            "rerun_retained_division_chain_after_feedback",
            "replace_retained_division_answer_after_feedback",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))


def test_math16_uses_cognitive_feelings_and_soft_retention(tmp_path) -> None:
    payload = run_math16_one_digit_division_random_retention(output_dir=tmp_path / "math16")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    assert any("practice curve" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_one_digit_vertical_division_retention_weight_not_hard_rule" in serialized


def test_math16_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math16-secret")
    payload = run_math16_one_digit_division_random_retention(output_dir=tmp_path / "math16")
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
            assert "Math-16" in text
            assert "一位数除法随机保持" in text
        assert "cumulative_skill_experience_one_digit_vertical_division_retention_only" in text
        assert "redacted-test-secret-math16-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

