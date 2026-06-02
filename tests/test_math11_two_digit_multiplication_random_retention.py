from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math11_two_digit_multiplication_random_retention import run_math11_two_digit_multiplication_random_retention
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math11_passes_two_digit_multiplication_random_retention(tmp_path) -> None:
    payload = run_math11_two_digit_multiplication_random_retention(output_dir=tmp_path / "math11")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["round_count"] >= 5
    assert summary["practice_count"] >= 40
    assert summary["new_random_prompt_count"] >= 36
    assert summary["carry_heavy_case_count"] >= 15
    assert summary["high_pressure_case_count"] >= 12
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["revision_count"] >= 10
    assert summary["local_recompute_count"] >= 10
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["last_round_first_correct_rate"] > summary["first_round_first_correct_rate"]
    assert summary["last_round_revision_count"] < summary["first_round_revision_count"]
    assert summary["next_step"] == "Math-12"


def test_math11_package_is_random_retention_not_lookup_table(tmp_path) -> None:
    payload = run_math11_two_digit_multiplication_random_retention(output_dir=tmp_path / "math11")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v11"
    assert package["policy"] == "cumulative_skill_experience_two_digit_vertical_multiplication_retention_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v10"
    assert len(package["math11_random_vertical_multiplication_practice_events"]) >= 40
    assert len(package["math11_partial_row_events"]) >= 80
    assert len(package["math11_place_shift_events"]) >= 40
    assert len(package["math11_partial_sum_events"]) >= 40
    assert len(package["math11_revision_events"]) >= 10
    assert len(package["math11_local_recompute_events"]) >= 10
    assert len(package["math11_feedback_events"]) >= 50
    assert len(package["math11_process_stability_events"]) >= 40
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_two_digit_vertical_multiplication_retention_weight_not_hard_rule" in serialized
    assert "action_chain::multiply_each_column_with_carry" in serialized
    assert "action_chain::repeat_column_until_highest_place" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math11_round_curve_and_new_random_prompts(tmp_path) -> None:
    payload = run_math11_two_digit_multiplication_random_retention(output_dir=tmp_path / "math11")
    rounds = payload["round_summaries"]
    assert len(rounds) >= 5
    assert rounds[0]["first_correct_rate"] < rounds[-1]["first_correct_rate"]
    assert rounds[0]["revision_count"] > rounds[-1]["revision_count"]
    assert all(row["final_correct_rate"] == 1.0 for row in rounds)
    prompts = {case["prompt"] for case in payload["practice_cases"]}
    assert len(prompts) == len(payload["practice_cases"])
    assert all(not case["is_math10_fixed_prompt"] for case in payload["practice_cases"])


def test_math11_teacher_off_trace_feedback_and_revision(tmp_path) -> None:
    payload = run_math11_two_digit_multiplication_random_retention(output_dir=tmp_path / "math11")
    required = {
        "recall_vertical_multiplication_composition_chain",
        "write_first_partial_row",
        "write_second_partial_row",
        "shift_second_partial_row",
        "add_partial_rows_with_existing_column_chain",
        "reread_vertical_multiplication_draft",
        "compose_vertical_multiplication_result",
    }
    for case in payload["practice_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert "perceive_random_two_digit_multiplication_prompt" in case["event_types"]
        assert "action_feedback_enter_state_field" in case["event_types"]
        assert "successor_bias_recall_next_vertical_multiplication_action" in case["event_types"]
        assert case["first_partial"] + case["second_partial_shifted"] == case["expected"]
    corrected = [case for case in payload["practice_cases"] if case["corrected"]]
    assert len(corrected) >= 10
    for case in corrected:
        assert not case["first_correct"]
        assert {
            "punishment_feedback",
            "local_recompute_affected_vertical_multiplication_chain",
            "replace_vertical_multiplication_result",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))


def test_math11_uses_cognitive_feelings_and_soft_retention(tmp_path) -> None:
    payload = run_math11_two_digit_multiplication_random_retention(output_dir=tmp_path / "math11")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_two_digit_vertical_multiplication_retention_weight_not_hard_rule" in serialized


def test_math11_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math11-secret")
    payload = run_math11_two_digit_multiplication_random_retention(output_dir=tmp_path / "math11")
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
            assert "Math-11" in text
        assert "cumulative_skill_experience_two_digit_vertical_multiplication_retention_only" in text
        assert "redacted-test-secret-math11-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

