from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math5_vertical_two_digit_add_sub import run_math5_vertical_two_digit_add_sub
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math5_passes_vertical_two_digit_process(tmp_path) -> None:
    payload = run_math5_vertical_two_digit_add_sub(output_dir=tmp_path / "math5")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["practice_count"] >= 10
    assert summary["add_case_count"] >= 5
    assert summary["subtract_case_count"] >= 5
    assert summary["carry_case_count"] >= 2
    assert summary["borrow_case_count"] >= 2
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["revision_count"] >= 4
    assert summary["reward_count"] >= summary["practice_count"]
    assert summary["punishment_count"] >= 4
    assert summary["next_step"] == "Math-6"


def test_math5_package_contains_vertical_action_chain_not_lookup_table(tmp_path) -> None:
    payload = run_math5_vertical_two_digit_add_sub(output_dir=tmp_path / "math5")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v5"
    assert package["policy"] == "cumulative_skill_experience_vertical_column_action_chain_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v4"
    assert package["vertical_layout_events"]
    assert package["column_alignment_events"]
    assert package["math_focus_movement_events"]
    assert package["draft_process_events"]
    assert package["action_chain_abstraction_events"]
    serialized = json.dumps(package, ensure_ascii=False)
    assert "layout::vertical_equation" in serialized
    assert "action_chain::vertical_add_columns" in serialized
    assert "action_chain::vertical_subtract_columns" in serialized
    assert "soft_successor_bias_not_hard_scheduler" in serialized
    assert "carry::one_to_next_column" in serialized
    assert "borrow::one_from_next_column" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math5_teacher_off_and_vertical_trace(tmp_path) -> None:
    payload = run_math5_vertical_two_digit_add_sub(output_dir=tmp_path / "math5")
    cases = payload["practice_cases"]
    required = {"align_columns", "draw_horizontal_line", "move_math_focus", "write_column_digit", "reread_vertical_draft", "compose_vertical_result"}
    for case in cases:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
        assert "action_feedback_enter_state_field" in case["event_types"]
        assert "successor_bias_recall_next_action" in case["event_types"]
    for case in [row for row in cases if row["has_carry"]]:
        assert "carry_one" in case["event_types"]
        assert "write_carry_marker" in case["event_types"]
    for case in [row for row in cases if row["has_borrow"]]:
        assert "borrow_one" in case["event_types"]
        assert "write_borrow_regroup" in case["event_types"]


def test_math5_revision_has_punishment_reread_recompute_replace_reward(tmp_path) -> None:
    payload = run_math5_vertical_two_digit_add_sub(output_dir=tmp_path / "math5")
    corrected = [case for case in payload["practice_cases"] if case["corrected"]]
    assert len(corrected) >= 4
    for case in corrected:
        assert not case["first_correct"]
        assert case["final_correct"]
        assert case["punishment"]["punishment"] > 0
        assert case["reward_after_revision"]["reward"] > 0
        event_types = set(case["event_types"])
        assert {"punishment_feedback", "reread_vertical_draft", "recompute_affected_column", "replace_vertical_digit_or_carry", "reward_feedback_after_revision"}.issubset(event_types)


def test_math5_uses_cognitive_feelings_and_soft_action_chain(tmp_path) -> None:
    payload = run_math5_vertical_two_digit_add_sub(output_dir=tmp_path / "math5")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    for case in payload["practice_cases"][:8]:
        serialized = json.dumps(case, ensure_ascii=False)
        assert "CognitiveFeelingFactory" in serialized
        assert "non_answer_judge" in serialized
        assert "soft_state_material" in serialized
        assert "soft_successor_bias_not_scheduler" in serialized


def test_math5_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math5-secret")
    payload = run_math5_vertical_two_digit_add_sub(output_dir=tmp_path / "math5")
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
            assert "Math-5" in text
        assert "cumulative_skill_experience_vertical_column_action_chain_only" in text
        assert "redacted-test-secret-math5-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

