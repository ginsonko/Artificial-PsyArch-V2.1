from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math2_random_feedback_revision_accumulation import run_math2_random_feedback_revision_accumulation
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math2_passes_and_accumulates_experience_package(tmp_path) -> None:
    payload = run_math2_random_feedback_revision_accumulation(output_dir=tmp_path / "math2")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["practice_count"] == 6
    assert summary["final_correct_count"] == 6
    assert summary["revision_count"] >= 2
    assert summary["reward_count"] >= 6
    assert summary["punishment_count"] >= 2
    assert summary["next_step"] == "Math-3"
    assert payload["after_mastery_summary"]["cumulative_event_count"] > payload["before_mastery_summary"]["cumulative_event_count"]


def test_math2_package_is_cumulative_and_not_lookup_table(tmp_path) -> None:
    payload = run_math2_random_feedback_revision_accumulation(output_dir=tmp_path / "math2")
    package_path = Path(payload["summary"]["experience_package_path"])
    package = json.loads(package_path.read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v2"
    assert package["policy"] == "cumulative_skill_experience_process_feedback_revision_only"
    assert package["base_schema_id"] == "math_skill_experience_package/v1"
    assert package["base_policy"] == "persisted_skill_experience_process_only"
    assert package["operation_schemas"]
    assert package["successor_edges"]
    assert package["predecessor_edges"]
    assert len(package["action_outcomes"]) >= 8
    assert len(package["training_events"]) >= 8
    assert len(package["practice_events"]) == 6
    assert len(package["feedback_events"]) >= 8
    assert len(package["revision_events"]) >= 2
    serialized = json.dumps(package, ensure_ascii=False).lower()
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup"):
        assert forbidden not in serialized


def test_math2_teacher_off_reward_punishment_and_revision_trace(tmp_path) -> None:
    payload = run_math2_random_feedback_revision_accumulation(output_dir=tmp_path / "math2")
    cases = {case["case_id"]: case for case in payload["practice_cases"]}
    for case in cases.values():
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert case["final_correct"] is True
        assert case["count_step_event_count"] == {
            "math2_0_plus_4": 4,
            "math2_4_plus_1": 1,
            "math2_5_minus_0": 0,
            "math2_4_minus_3": 3,
            "math2_1_plus_4": 4,
            "math2_5_minus_2": 2,
        }[case["case_id"]]

    for case_id in ("math2_4_minus_3", "math2_1_plus_4"):
        case = cases[case_id]
        assert case["first_correct"] is False
        assert case["final_correct"] is True
        assert case["punishment"]["punishment"] > 0
        assert case["reward_after_revision"]["reward"] > 0
        event_types = {row.get("event_type") for row in case["trace"]}
        assert {"reread_wrong_candidate", "recompute_by_count_step", "replace_digit_candidate"}.issubset(event_types)
        assert case["revision_count_step_event_count"] == case["count_step_event_count"]


def test_math2_uses_cognitive_feelings_as_soft_state_material(tmp_path) -> None:
    payload = run_math2_random_feedback_revision_accumulation(output_dir=tmp_path / "math2")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    for case in payload["practice_cases"]:
        channels = case["feeling_channels"]
        assert "computation_pressure" in channels
        assert "uncertainty" in channels
        serialized = json.dumps(case, ensure_ascii=False)
        assert "CognitiveFeelingFactory" in serialized
        assert "non_answer_judge" in serialized
        assert "soft_state_material" in serialized
        assert "step_expected_evidence_hit" in serialized


def test_math2_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math2-secret")
    payload = run_math2_random_feedback_revision_accumulation(output_dir=tmp_path / "math2")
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
            assert "Math-2" in text
        assert "CognitiveFeelingFactory" in text or key == "experience_package"
        assert "cumulative_skill_experience_process_feedback_revision_only" in text
        assert "redacted-test-secret-math2-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

