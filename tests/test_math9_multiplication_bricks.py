from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math9_multiplication_bricks import run_math9_multiplication_bricks
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math9_passes_multiplication_bricks(tmp_path) -> None:
    payload = run_math9_multiplication_bricks(output_dir=tmp_path / "math9")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["fact_training_count"] >= 81
    assert summary["table_probe_count"] >= 48
    assert summary["hard_fact_count"] >= 8
    assert summary["table_final_correct_count"] == summary["table_probe_count"]
    assert summary["table_revision_count"] >= 8
    assert summary["repeated_addition_verify_count"] >= 12
    assert summary["partial_product_event_count"] >= 12
    assert summary["place_shift_event_count"] >= 6
    assert summary["partial_sum_event_count"] >= 6
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["last_round_first_correct_rate"] > summary["first_round_first_correct_rate"]
    assert summary["last_round_revision_count"] < summary["first_round_revision_count"]
    assert summary["next_step"] == "Math-10"


def test_math9_package_is_cumulative_multiplication_bricks_not_solver_dispatch(tmp_path) -> None:
    payload = run_math9_multiplication_bricks(output_dir=tmp_path / "math9")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v9"
    assert package["policy"] == "cumulative_skill_experience_multiplication_bricks_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v8"
    assert len(package["math9_multiplication_fact_training_events"]) >= 81
    assert len(package["math9_table_probe_events"]) >= 48
    assert len(package["math9_repeated_addition_verify_events"]) >= 12
    assert len(package["math9_partial_product_events"]) >= 12
    assert len(package["math9_place_shift_events"]) >= 6
    assert len(package["math9_partial_sum_events"]) >= 6
    serialized = json.dumps(package, ensure_ascii=False)
    assert "soft_multiplication_brick_weight_not_hard_rule" in serialized
    assert "action_chain::multiply_each_column_with_carry" in serialized
    assert "action_chain::repeat_column_until_highest_place" in serialized
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized.lower()


def test_math9_teacher_off_trace_and_revision(tmp_path) -> None:
    payload = run_math9_multiplication_bricks(output_dir=tmp_path / "math9")
    required = {"recall_multiplication_fact_candidate", "derive_cognitive_feelings", "write_product_candidate", "reread_product_candidate"}
    for case in payload["table_probe_cases"]:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert case["final_correct"]
        assert required.issubset(set(case["event_types"]))
    corrected = [case for case in payload["table_probe_cases"] if case["corrected"]]
    assert len(corrected) >= 8
    for case in corrected:
        assert not case["first_correct"]
        assert {
            "punishment_feedback",
            "run_repeated_addition_verify",
            "replace_product_candidate",
            "reward_feedback_after_revision",
        }.issubset(set(case["event_types"]))


def test_math9_prevertical_bricks_are_parameterized(tmp_path) -> None:
    payload = run_math9_multiplication_bricks(output_dir=tmp_path / "math9")
    partials = payload["partial_product_cases"]
    shifts = payload["place_shift_cases"]
    sums = payload["partial_sum_cases"]
    assert len(partials) >= 12
    assert len(shifts) >= 6
    assert len(sums) >= 6
    assert any("propagate_multiplication_carry" in row["event_types"] for row in partials)
    assert all(row["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}} for row in partials + shifts + sums)
    assert all(row["place_shift"] >= 1 for row in shifts)
    assert all("recall_existing_addition_column_chain" in row["event_types"] for row in sums)
    assert all("write_column_digit" in row["event_types"] for row in sums)


def test_math9_uses_cognitive_feelings_and_soft_bias(tmp_path) -> None:
    payload = run_math9_multiplication_bricks(output_dir=tmp_path / "math9")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    serialized = json.dumps(payload, ensure_ascii=False)
    assert "CognitiveFeelingFactory" in serialized
    assert "non_answer_judge" in serialized
    assert "soft_state_material" in serialized
    assert "soft_multiplication_brick_weight_not_hard_rule" in serialized


def test_math9_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math9-secret")
    payload = run_math9_multiplication_bricks(output_dir=tmp_path / "math9")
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
            assert "Math-9" in text
        assert "cumulative_skill_experience_multiplication_bricks_only" in text
        assert "redacted-test-secret-math9-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

