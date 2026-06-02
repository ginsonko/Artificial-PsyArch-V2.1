from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math4_carry_borrow_process_bridge import run_math4_carry_borrow_process_bridge
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math4_passes_carry_borrow_bridge(tmp_path) -> None:
    payload = run_math4_carry_borrow_process_bridge(output_dir=tmp_path / "math4")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["carry_case_count"] >= 8
    assert summary["borrow_case_count"] >= 8
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["revision_count"] >= 4
    assert summary["reward_count"] >= summary["practice_count"]
    assert summary["punishment_count"] >= 4
    assert summary["next_step"] == "Math-5"


def test_math4_package_contains_process_material_not_lookup_table(tmp_path) -> None:
    payload = run_math4_carry_borrow_process_bridge(output_dir=tmp_path / "math4")
    package = json.loads(Path(payload["summary"]["experience_package_path"]).read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v4"
    assert package["policy"] == "cumulative_skill_experience_process_feedback_revision_carry_borrow_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v3"
    assert len(package["place_value_events"]) == 2
    assert len(package["carry_skill_events"]) == 1
    assert len(package["borrow_skill_events"]) == 1
    assert "carry::one_to_next_column" in json.dumps(package["carry_skill_events"], ensure_ascii=False)
    assert "borrow::one_from_next_column" in json.dumps(package["borrow_skill_events"], ensure_ascii=False)
    assert len(package["math4_practice_events"]) >= 16
    assert len(package["math4_feedback_events"]) >= 20
    assert len(package["math4_revision_events"]) >= 4
    serialized = json.dumps(package, ensure_ascii=False).lower()
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized


def test_math4_teacher_off_and_process_traces(tmp_path) -> None:
    payload = run_math4_carry_borrow_process_bridge(output_dir=tmp_path / "math4")
    cases = payload["practice_cases"]
    carry_cases = [case for case in cases if case["kind"] == "carry_add"]
    borrow_cases = [case for case in cases if case["kind"] == "borrow_subtract"]
    assert carry_cases and borrow_cases
    for case in cases:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert case["final_correct"]
    for case in carry_cases:
        assert case["has_carry"]
        assert "carry_one" in {row.get("event_type") for row in case["trace"]}
    for case in borrow_cases:
        assert case["has_borrow"]
        assert "borrow_one" in {row.get("event_type") for row in case["trace"]}


def test_math4_revision_has_punishment_reread_recompute_replace_reward(tmp_path) -> None:
    payload = run_math4_carry_borrow_process_bridge(output_dir=tmp_path / "math4")
    corrected = [case for case in payload["practice_cases"] if case["corrected"]]
    assert len(corrected) >= 4
    for case in corrected:
        assert not case["first_correct"]
        assert case["punishment"]["punishment"] > 0
        assert case["reward_after_revision"]["reward"] > 0
        event_types = {row.get("event_type") for row in case["trace"]}
        assert {"punishment_feedback", "reread_written_process", "recompute_carry_or_borrow", "replace_process_or_digit", "reward_feedback_after_revision"}.issubset(event_types)


def test_math4_uses_cognitive_feelings_as_soft_material(tmp_path) -> None:
    payload = run_math4_carry_borrow_process_bridge(output_dir=tmp_path / "math4")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    for case in payload["practice_cases"][:8]:
        serialized = json.dumps(case, ensure_ascii=False)
        assert "CognitiveFeelingFactory" in serialized
        assert "non_answer_judge" in serialized
        assert "soft_state_material" in serialized


def test_math4_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math4-secret")
    payload = run_math4_carry_borrow_process_bridge(output_dir=tmp_path / "math4")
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
            assert "Math-4" in text
        assert "cumulative_skill_experience_process_feedback_revision_carry_borrow_only" in text
        assert "redacted-test-secret-math4-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

