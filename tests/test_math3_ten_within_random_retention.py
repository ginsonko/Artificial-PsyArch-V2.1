from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math3_ten_within_random_retention import run_math3_ten_within_random_retention
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math3_passes_and_retention_curve_improves(tmp_path) -> None:
    payload = run_math3_ten_within_random_retention(output_dir=tmp_path / "math3")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["round_count"] >= 4
    assert summary["practice_count"] >= 40
    assert summary["final_correct_count"] == summary["practice_count"]
    assert summary["revision_count"] >= 8
    assert summary["reward_count"] >= summary["practice_count"]
    assert summary["punishment_count"] >= 8
    assert summary["second_half_first_correct_rate"] > summary["first_half_first_correct_rate"]
    assert summary["next_step"] == "Math-4"


def test_math3_package_extends_digits_and_keeps_process_policy(tmp_path) -> None:
    payload = run_math3_ten_within_random_retention(output_dir=tmp_path / "math3")
    package_path = Path(payload["summary"]["experience_package_path"])
    package = json.loads(package_path.read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v3"
    assert package["policy"] == "cumulative_skill_experience_process_feedback_revision_retention_only"
    assert package["source_schema_id"] == "math_skill_experience_package/v2"
    assert len(package["digit_extension_events"]) == 4
    assert len(package["relation_extension_events"]) == 4
    digit_values = {int(row["value"]) for row in package["digit_blocks"]}
    assert set(range(10)).issubset(digit_values)
    successor = {int(k): int(v) for k, v in package["successor_edges"].items()}
    predecessor = {int(k): int(v) for k, v in package["predecessor_edges"].items()}
    assert successor[5] == 6
    assert successor[8] == 9
    assert predecessor[6] == 5
    assert predecessor[9] == 8
    assert len(package["math3_practice_events"]) >= 40
    assert len(package["math3_feedback_events"]) >= 48
    assert len(package["math3_revision_events"]) >= 8
    serialized = json.dumps(package, ensure_ascii=False).lower()
    for forbidden in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup", "final_answer_injection"):
        assert forbidden not in serialized


def test_math3_teacher_off_feedback_and_revision_trace(tmp_path) -> None:
    payload = run_math3_ten_within_random_retention(output_dir=tmp_path / "math3")
    cases = payload["practice_cases"]
    assert any(max(case["left"], case["right"], case["expected_digit"]) >= 6 for case in cases)
    for case in cases:
        assert case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert case["final_correct"] is True
        assert case["count_step_event_count"] == case["right"]
    slip_cases = [case for case in cases if case["corrected"]]
    assert len(slip_cases) >= 8
    for case in slip_cases:
        assert case["first_correct"] is False
        assert case["punishment"]["punishment"] > 0
        assert case["reward_after_revision"]["reward"] > 0
        assert case["revision_count_step_event_count"] == case["right"]
        event_types = {row.get("event_type") for row in case["trace"]}
        assert {"reread_wrong_candidate", "recompute_by_count_step", "replace_digit_candidate"}.issubset(event_types)


def test_math3_round_summaries_show_later_stability(tmp_path) -> None:
    payload = run_math3_ten_within_random_retention(output_dir=tmp_path / "math3")
    rounds = payload["round_summaries"]
    assert len(rounds) >= 4
    assert rounds[0]["first_correct_rate"] < rounds[-1]["first_correct_rate"]
    assert all(row["final_correct_rate"] == 1.0 for row in rounds)
    assert rounds[0]["revision_count"] > rounds[-1]["revision_count"]
    assert payload["after_mastery_summary"]["cumulative_event_count"] > payload["before_mastery_summary"]["cumulative_event_count"]


def test_math3_uses_cognitive_feelings_as_soft_material(tmp_path) -> None:
    payload = run_math3_ten_within_random_retention(output_dir=tmp_path / "math3")
    assert any("all-SA" in row for row in payload["philosophy_guardrails"])
    assert any("soft bias" in row for row in payload["philosophy_guardrails"])
    for case in payload["practice_cases"][:12]:
        serialized = json.dumps(case, ensure_ascii=False)
        assert "CognitiveFeelingFactory" in serialized
        assert "non_answer_judge" in serialized
        assert "soft_state_material" in serialized
        assert "execute_parameterized_count_step" in serialized or case["right"] == 0


def test_math3_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math3-secret")
    payload = run_math3_ten_within_random_retention(output_dir=tmp_path / "math3")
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
            assert "Math-3" in text
        assert "cumulative_skill_experience_process_feedback_revision_retention_only" in text
        assert "redacted-test-secret-math3-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

