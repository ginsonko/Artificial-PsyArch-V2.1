from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math8_multi_digit_random_retention import MATH7_FIXED_PROMPTS, run_math8_multi_digit_random_retention
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math8_passes_multi_digit_random_retention(tmp_path) -> None:
    payload = run_math8_multi_digit_random_retention(output_dir=tmp_path / "math8")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["round_count"] >= 4
    assert summary["practice_count"] >= 40
    assert summary["add_case_count"] >= 18
    assert summary["subtract_case_count"] >= 18
    assert summary["three_digit_case_count"] >= 16
    assert summary["four_digit_case_count"] >= 16
    assert summary["multi_propagation_case_count"] >= 8
    assert summary["cross_zero_borrow_case_count"] >= 4
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["revision_count"] >= 8
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["last_round_first_correct_rate"] > summary["first_round_first_correct_rate"]
    assert summary["last_round_revision_count"] < summary["first_round_revision_count"]
    assert summary["next_step"] == "Math-9"


def test_math8_package_contains_random_multi_digit_retention_not_lookup_table(tmp_path) -> None:
    payload = run_math8_multi_digit_random_retention(output_dir=tmp_path / "math8")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v8"
    assert package["policy"] == "cumulative_skill_experience_multi_digit_random_retention_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v7"
    assert len(package["math8_random_practice_events"]) >= 40
    assert len(package["math8_random_feedback_events"]) >= 48
    assert len(package["math8_random_revision_events"]) >= 8
    assert len(package["math8_retention_round_summaries"]) >= 4
    assert len(package["math8_process_stability_events"]) >= 40
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_multi_digit_retention_weight_not_hard_rule" in serialized
    assert "action_chain::repeat_column_until_highest_place" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math8_round_curve_and_new_random_prompts(tmp_path) -> None:
    payload = run_math8_multi_digit_random_retention(output_dir=tmp_path / "math8")
    rounds = payload["round_summaries"]
    assert len(rounds) >= 4
    assert rounds[0]["first_correct_rate"] < rounds[-1]["first_correct_rate"]
    assert rounds[0]["revision_count"] > rounds[-1]["revision_count"]
    assert all(row["final_correct_rate"] == 1.0 for row in rounds)
    prompts = {case["prompt"] for case in payload["practice_cases"]}
    assert len(prompts) == len(payload["practice_cases"])
    assert len(prompts.intersection(MATH7_FIXED_PROMPTS)) == 0


def test_math8_teacher_off_trace_feedback_and_revision(tmp_path) -> None:
    payload = run_math8_multi_digit_random_retention(output_dir=tmp_path / "math8")
    required = {"align_columns", "draw_horizontal_line", "move_math_focus", "write_column_digit", "reread_multi_digit_vertical_draft", "compose_multi_digit_vertical_result"}
    for case in payload["practice_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert case["event_types"].count("move_math_focus") >= 3
        assert case["event_types"].count("write_column_digit") >= 3
        assert "action_feedback_enter_state_field" in case["event_types"]
        assert "successor_bias_recall_next_column_action" in case["event_types"]
    corrected = [case for case in payload["practice_cases"] if case["corrected"]]
    assert len(corrected) >= 8
    for case in corrected:
        assert not case["first_correct"]
        assert case["punishment"]["punishment"] > 0
        assert case["reward_after_revision"]["reward"] > 0
        assert {
            "punishment_feedback",
            "reread_multi_digit_vertical_draft",
            "recompute_affected_column_chain",
            "replace_multi_digit_column_or_carry",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))


def test_math8_uses_cognitive_feelings_and_soft_retention(tmp_path) -> None:
    payload = run_math8_multi_digit_random_retention(output_dir=tmp_path / "math8")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_multi_digit_retention_weight_not_hard_rule" in serialized


def test_math8_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math8-secret")
    payload = run_math8_multi_digit_random_retention(output_dir=tmp_path / "math8")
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
            assert "Math-8" in text
        assert "cumulative_skill_experience_multi_digit_random_retention_only" in text
        assert "redacted-test-secret-math8-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

