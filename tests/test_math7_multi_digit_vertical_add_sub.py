from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math7_multi_digit_vertical_add_sub import run_math7_multi_digit_vertical_add_sub
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math7_passes_multi_digit_vertical_process(tmp_path) -> None:
    payload = run_math7_multi_digit_vertical_add_sub(output_dir=tmp_path / "math7")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["practice_count"] >= 16
    assert summary["add_case_count"] >= 8
    assert summary["subtract_case_count"] >= 8
    assert summary["three_digit_case_count"] >= 6
    assert summary["four_digit_case_count"] >= 6
    assert summary["multi_propagation_case_count"] >= 6
    assert summary["cross_zero_borrow_case_count"] >= 2
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["revision_count"] >= 5
    assert summary["next_step"] == "Math-8"


def test_math7_package_contains_multi_digit_chain_not_lookup_table(tmp_path) -> None:
    payload = run_math7_multi_digit_vertical_add_sub(output_dir=tmp_path / "math7")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v7"
    assert package["policy"] == "cumulative_skill_experience_multi_digit_vertical_column_chain_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v6"
    assert package["multi_digit_place_value_events"]
    assert package["multi_digit_column_chain_events"]
    assert package["multi_digit_carry_propagation_events"]
    assert package["multi_digit_borrow_propagation_events"]
    assert len(package["math7_practice_events"]) >= 16
    assert len(package["math7_feedback_events"]) >= 21
    assert len(package["math7_revision_events"]) >= 5
    serialized = json.dumps(package, ensure_ascii=False)
    assert "place_value::hundreds" in serialized
    assert "place_value::thousands" in serialized
    assert "action_chain::repeat_column_until_highest_place" in serialized
    assert "soft_successor_bias_not_hard_loop" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math7_teacher_off_multi_column_trace(tmp_path) -> None:
    payload = run_math7_multi_digit_vertical_add_sub(output_dir=tmp_path / "math7")
    required = {"align_columns", "draw_horizontal_line", "move_math_focus", "write_column_digit", "reread_multi_digit_vertical_draft", "compose_multi_digit_vertical_result"}
    for case in payload["practice_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert case["event_types"].count("move_math_focus") >= 3
        assert case["event_types"].count("write_column_digit") >= 3
        assert "action_feedback_enter_state_field" in case["event_types"]
        assert "successor_bias_recall_next_column_action" in case["event_types"]
    for case in [row for row in payload["practice_cases"] if row["operator"] == "add" and row["carry_event_count"] >= 2]:
        assert "propagate_carry" in case["event_types"]
    for case in [row for row in payload["practice_cases"] if row["operator"] == "subtract" and row["borrow_event_count"] >= 2]:
        assert "propagate_borrow" in case["event_types"]


def test_math7_revision_has_punishment_reread_recompute_replace_reward(tmp_path) -> None:
    payload = run_math7_multi_digit_vertical_add_sub(output_dir=tmp_path / "math7")
    corrected = [case for case in payload["practice_cases"] if case["corrected"]]
    assert len(corrected) >= 5
    for case in corrected:
        assert not case["first_correct"]
        assert case["final_correct"]
        assert case["punishment"]["punishment"] > 0
        assert case["reward_after_revision"]["reward"] > 0
        assert {
            "punishment_feedback",
            "reread_multi_digit_vertical_draft",
            "recompute_affected_column_chain",
            "replace_multi_digit_column_or_carry",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))


def test_math7_uses_cognitive_feelings_and_soft_column_chain(tmp_path) -> None:
    payload = run_math7_multi_digit_vertical_add_sub(output_dir=tmp_path / "math7")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_successor_bias_not_hard_loop" in serialized


def test_math7_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math7-secret")
    payload = run_math7_multi_digit_vertical_add_sub(output_dir=tmp_path / "math7")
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
            assert "Math-7" in text
        assert "cumulative_skill_experience_multi_digit_vertical_column_chain_only" in text
        assert "redacted-test-secret-math7-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

