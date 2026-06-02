from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math17_zero_quotient_long_division import run_math17_zero_quotient_long_division
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math17_passes_zero_quotient_long_division(tmp_path) -> None:
    payload = run_math17_zero_quotient_long_division(output_dir=tmp_path / "math17")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["round_count"] >= 8
    assert summary["practice_count"] >= 80
    assert summary["new_random_prompt_count"] == summary["practice_count"]
    assert summary["zero_quotient_case_count"] >= 40
    assert summary["zero_omission_count"] >= 18
    assert summary["high_pressure_case_count"] >= 18
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["first_round_first_correct_rate"] <= 0.35
    assert summary["last_round_first_correct_rate"] > summary["first_round_first_correct_rate"]
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["last_round_revision_count"] < summary["first_round_revision_count"]
    assert summary["zero_omission_pre_submit_revision_count"] >= 8
    assert summary["zero_omission_post_feedback_revision_count"] >= 6
    assert summary["next_step"] == "Math-18"


def test_math17_package_is_zero_place_process_not_lookup_table(tmp_path) -> None:
    payload = run_math17_zero_quotient_long_division(output_dir=tmp_path / "math17")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v17"
    assert package["policy"] == "cumulative_skill_experience_zero_quotient_long_division_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v16"
    assert len(package["math17_zero_quotient_practice_events"]) >= 80
    assert len(package["math17_vertical_step_events"]) >= 240
    assert len(package["math17_quotient_digit_events"]) >= 240
    assert len(package["math17_partial_product_events"]) >= 240
    assert len(package["math17_partial_subtraction_events"]) >= 240
    assert len(package["math17_zero_place_events"]) >= 40
    assert len(package["math17_reverse_check_events"]) >= 160
    assert len(package["math17_remainder_boundary_events"]) >= 160
    assert len(package["math17_local_recompute_events"]) >= 28
    assert len(package["math17_revision_events"]) >= 28
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_zero_quotient_place_retention_weight_not_hard_rule" in serialized
    assert "action::preserve_zero_quotient_place" in serialized
    assert "action_chain::bring_down_estimate_multiply_subtract_check" in serialized
    assert "action_chain::multiply_then_add_remainder" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math17_teacher_off_trace_zero_place_and_repair_sources(tmp_path) -> None:
    payload = run_math17_zero_quotient_long_division(output_dir=tmp_path / "math17")
    required = {
        "perceive_zero_quotient_long_division_prompt",
        "recall_retained_long_division_chain",
        "align_long_zero_quotient_layout",
        "bring_down_digit",
        "estimate_quotient_digit",
        "multiply_quotient_digit_by_divisor",
        "subtract_partial_product",
        "check_partial_remainder_boundary",
        "reread_zero_quotient_division_draft",
        "derive_zero_place_cognitive_feelings",
        "reverse_multiply_full_quotient_and_remainder",
        "check_final_remainder_boundary",
        "submit_zero_quotient_division_answer",
    }
    rounds = payload["round_summaries"]
    assert rounds[0]["first_correct_rate"] < rounds[-1]["first_correct_rate"]
    assert rounds[0]["revision_count"] > rounds[-1]["revision_count"]
    assert rounds[0]["zero_omission_count"] >= rounds[-1]["zero_omission_count"]
    assert all(row["final_correct_rate"] == 1.0 for row in rounds)
    for case in payload["practice_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert not case["is_math16_fixed_prompt"]
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert "action_feedback_enter_state_field" in case["event_types"]
        assert "successor_bias_recall_next_vertical_division_action" in case["event_types"]
        assert len(case["long_division_rows"]) == case["digit_count"]
        if case["zero_place_count"] > 0:
            assert "preserve_zero_quotient_place" in case["event_types"]
            assert 0 in case["quotient_digits"][1:-1] or case["category"] == "double_zero_bridge"
    zero_omissions = [case for case in payload["practice_cases"] if case["zero_omission_first"]]
    pre = [case for case in zero_omissions if case["pre_submit_revised"]]
    post = [case for case in zero_omissions if case["post_feedback_revised"]]
    assert len(pre) >= 8
    assert len(post) >= 6
    for case in pre:
        assert {
            "local_recompute_affected_zero_quotient_chain",
            "insert_missing_zero_quotient_digit_before_submit",
        }.issubset(set(case["event_types"]))
    for case in post:
        assert {
            "punishment_feedback",
            "derive_post_feedback_zero_place_feelings",
            "rerun_zero_quotient_division_chain_after_feedback",
            "insert_or_replace_zero_quotient_digit_after_feedback",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))
        punishment = [row for row in case["trace"] if row["event_type"] == "punishment_feedback"][0]
        assert punishment["feedback"]["answer_payload"] is None


def test_math17_uses_cognitive_feelings_and_soft_zero_place_retention(tmp_path) -> None:
    payload = run_math17_zero_quotient_long_division(output_dir=tmp_path / "math17")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    assert any("practice curve" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_zero_quotient_place_retention_weight_not_hard_rule" in serialized


def test_math17_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math17-secret")
    payload = run_math17_zero_quotient_long_division(output_dir=tmp_path / "math17")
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
            assert "Math-17" in text
            assert "零商位长除法" in text
        assert "cumulative_skill_experience_zero_quotient_long_division_only" in text
        assert "redacted-test-secret-math17-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text


