from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math13_three_by_two_random_retention import run_math13_three_by_two_random_retention
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math13_passes_three_by_two_random_retention(tmp_path) -> None:
    payload = run_math13_three_by_two_random_retention(output_dir=tmp_path / "math13")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["round_count"] >= 6
    assert summary["practice_count"] >= 60
    assert summary["new_random_prompt_count"] >= 60
    assert summary["carry_heavy_case_count"] >= 24
    assert summary["high_pressure_case_count"] >= 18
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["revision_count"] >= 20
    assert summary["local_recompute_count"] >= 20
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["last_round_first_correct_rate"] > summary["first_round_first_correct_rate"]
    assert summary["last_round_revision_count"] < summary["first_round_revision_count"]
    assert summary["next_step"] == "Math-14"


def test_math13_package_is_retention_not_lookup_table(tmp_path) -> None:
    payload = run_math13_three_by_two_random_retention(output_dir=tmp_path / "math13")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v13"
    assert package["policy"] == "cumulative_skill_experience_three_by_two_vertical_multiplication_retention_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v12"
    assert len(package["math13_three_by_two_retention_practice_events"]) >= 60
    assert len(package["math13_partial_row_events"]) >= 120
    assert len(package["math13_place_shift_events"]) >= 60
    assert len(package["math13_partial_sum_events"]) >= 60
    assert len(package["math13_revision_events"]) >= 20
    assert len(package["math13_local_recompute_events"]) >= 20
    assert len(package["math13_feedback_events"]) >= 80
    assert len(package["math13_process_stability_events"]) >= 60
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_three_by_two_vertical_multiplication_retention_weight_not_hard_rule" in serialized
    assert "action_chain::multiply_each_column_with_carry" in serialized
    assert "action_chain::repeat_column_until_highest_place" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math13_round_curve_prompt_shape_and_future_plan(tmp_path) -> None:
    payload = run_math13_three_by_two_random_retention(output_dir=tmp_path / "math13")
    rounds = payload["round_summaries"]
    assert len(rounds) >= 6
    assert rounds[0]["first_correct_rate"] < rounds[-1]["first_correct_rate"]
    assert rounds[0]["revision_count"] > rounds[-1]["revision_count"]
    assert all(row["final_correct_rate"] == 1.0 for row in rounds)
    assert any("除法" in row for row in payload["future_math_plan"])
    prompts = {case["prompt"] for case in payload["practice_cases"]}
    assert len(prompts) == len(payload["practice_cases"])
    for case in payload["practice_cases"]:
        assert case["multiplicand_digit_count"] == 3
        assert case["multiplier_digit_count"] == 2
        assert 100 <= case["multiplicand"] <= 999
        assert 10 <= case["multiplier"] <= 99
        assert not case["is_math12_fixed_prompt"]


def test_math13_teacher_off_trace_and_revision(tmp_path) -> None:
    payload = run_math13_three_by_two_random_retention(output_dir=tmp_path / "math13")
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
        assert "perceive_three_by_two_retention_prompt" in case["event_types"]
        assert "action_feedback_enter_state_field" in case["event_types"]
        assert "successor_bias_recall_next_vertical_multiplication_action" in case["event_types"]
        assert case["first_partial"] + case["second_partial_shifted"] == case["expected"]
        assert len(case["first_row_columns"]) >= 3
        assert len(case["second_row_columns"]) >= 3
        assert len(case["partial_sum_columns"]) >= 4
    corrected = [case for case in payload["practice_cases"] if case["corrected"]]
    assert len(corrected) >= 20
    for case in corrected:
        assert not case["first_correct"]
        assert {
            "punishment_feedback",
            "local_recompute_affected_vertical_multiplication_chain",
            "replace_vertical_multiplication_result",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))


def test_math13_uses_cognitive_feelings_and_soft_retention(tmp_path) -> None:
    payload = run_math13_three_by_two_random_retention(output_dir=tmp_path / "math13")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_three_by_two_vertical_multiplication_retention_weight_not_hard_rule" in serialized


def test_math13_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math13-secret")
    payload = run_math13_three_by_two_random_retention(output_dir=tmp_path / "math13")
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
            assert "Math-13" in text
        assert "cumulative_skill_experience_three_by_two_vertical_multiplication_retention_only" in text
        assert "redacted-test-secret-math13-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

