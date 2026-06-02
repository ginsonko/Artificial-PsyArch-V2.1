from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math10_two_digit_vertical_multiplication import run_math10_two_digit_vertical_multiplication
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math10_passes_two_digit_vertical_multiplication(tmp_path) -> None:
    payload = run_math10_two_digit_vertical_multiplication(output_dir=tmp_path / "math10")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["practice_count"] >= 24
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["revision_count"] >= 8
    assert summary["local_recompute_count"] >= 8
    assert summary["partial_row_event_count"] >= summary["practice_count"] * 2
    assert summary["place_shift_event_count"] >= summary["practice_count"]
    assert summary["partial_sum_event_count"] >= summary["practice_count"]
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["last_round_first_correct_rate"] > summary["first_round_first_correct_rate"]
    assert summary["last_round_revision_count"] < summary["first_round_revision_count"]
    assert summary["next_step"] == "Math-11"


def test_math10_package_is_cumulative_vertical_multiplication_not_solver(tmp_path) -> None:
    payload = run_math10_two_digit_vertical_multiplication(output_dir=tmp_path / "math10")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v10"
    assert package["policy"] == "cumulative_skill_experience_two_digit_vertical_multiplication_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v9"
    assert len(package["math10_vertical_multiplication_practice_events"]) >= 24
    assert len(package["math10_partial_row_events"]) >= 48
    assert len(package["math10_place_shift_events"]) >= 24
    assert len(package["math10_partial_sum_events"]) >= 24
    assert len(package["math10_local_recompute_events"]) >= 8
    assert len(package["math10_reread_revision_events"]) >= 8
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_two_digit_vertical_multiplication_composition_not_hard_solver" in serialized
    assert "action_chain::multiply_each_column_with_carry" in serialized
    assert "action_chain::repeat_column_until_highest_place" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math10_teacher_off_trace_has_full_vertical_process(tmp_path) -> None:
    payload = run_math10_two_digit_vertical_multiplication(output_dir=tmp_path / "math10")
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
        assert "action_feedback_enter_state_field" in case["event_types"]
        assert "successor_bias_recall_next_vertical_multiplication_action" in case["event_types"]
        assert case["first_partial"] + case["second_partial_shifted"] == case["expected"]


def test_math10_revision_uses_local_recompute_and_replace(tmp_path) -> None:
    payload = run_math10_two_digit_vertical_multiplication(output_dir=tmp_path / "math10")
    corrected = [case for case in payload["practice_cases"] if case["corrected"]]
    assert len(corrected) >= 8
    for case in corrected:
        assert not case["first_correct"]
        assert {
            "punishment_feedback",
            "local_recompute_affected_vertical_multiplication_chain",
            "replace_vertical_multiplication_result",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))


def test_math10_uses_cognitive_feelings_and_soft_composition(tmp_path) -> None:
    payload = run_math10_two_digit_vertical_multiplication(output_dir=tmp_path / "math10")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_two_digit_vertical_multiplication_composition_not_hard_solver" in serialized


def test_math10_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math10-secret")
    payload = run_math10_two_digit_vertical_multiplication(output_dir=tmp_path / "math10")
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
            assert "Math-10" in text
        assert "cumulative_skill_experience_two_digit_vertical_multiplication_only" in text
        assert "redacted-test-secret-math10-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

