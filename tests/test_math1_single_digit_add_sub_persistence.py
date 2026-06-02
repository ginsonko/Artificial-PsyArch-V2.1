from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.math1_single_digit_add_sub_persistence import run_math1_single_digit_add_sub_persistence
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math1_passes_and_solves_cold_teacher_off_probes(tmp_path) -> None:
    payload = run_math1_single_digit_add_sub_persistence(output_dir=tmp_path / "math1")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["cold_probe_count"] == 5
    assert summary["correct_cold_probe_count"] == 5
    assert summary["next_step"] == "Math-2"
    assert all(probe["correct"] for probe in payload["cold_teacher_off_probes"])


def test_math1_persists_skill_experience_without_problem_answer_table(tmp_path) -> None:
    payload = run_math1_single_digit_add_sub_persistence(output_dir=tmp_path / "math1")
    package_path = Path(payload["summary"]["experience_package_path"])
    assert package_path.exists()
    package = json.loads(package_path.read_text(encoding="utf-8"))
    assert package["schema_id"] == "math_skill_experience_package/v1"
    assert package["policy"] == "persisted_skill_experience_process_only"
    assert "operation_schemas" in package
    assert "successor_edges" in package
    assert "predecessor_edges" in package
    assert "action_outcomes" in package
    serialized = json.dumps(package, ensure_ascii=False).lower()
    assert "problem_answer_table" not in serialized
    assert "teacher_answer" not in serialized
    assert "answer_param" not in serialized
    assert "lookup_answer" not in serialized


def test_math1_cold_start_does_not_retrain_or_receive_teacher_signals(tmp_path) -> None:
    payload = run_math1_single_digit_add_sub_persistence(output_dir=tmp_path / "math1")
    cold = payload["cold_load"]
    assert cold["loaded"] is True
    assert cold["training_replayed"] is False
    assert cold["teacher_enabled"] is False
    training = payload["training_protocol_trace"]
    assert training["teacher_off_boundary"]["passed"]
    off = training["teacher_off_intervention"]
    assert off["state_items"] == []
    assert off["action_biases"] == []
    assert off["feedback"] == {}
    for probe in payload["cold_teacher_off_probes"]:
        assert probe["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        assert probe["trained_problem"] is False


def test_math1_count_steps_match_operand_and_are_parameterized(tmp_path) -> None:
    payload = run_math1_single_digit_add_sub_persistence(output_dir=tmp_path / "math1")
    expected_steps = {
        "cold_1_plus_3": 3,
        "cold_2_plus_3": 3,
        "cold_5_minus_3": 3,
        "cold_3_plus_2": 2,
        "cold_5_minus_4": 4,
    }
    for probe in payload["cold_teacher_off_probes"]:
        assert probe["count_step_event_count"] == expected_steps[probe["probe_id"]]
        count_events = [row for row in probe["trace"] if row.get("event_type") == "execute_parameterized_count_step"]
        assert len(count_events) == expected_steps[probe["probe_id"]]
        for index, row in enumerate(count_events, start=1):
            params = row["action"]["params"]
            assert params["step_index"] == index
            assert params["direction"] in {"forward", "backward"}
            assert params["from_digit"] != params["to_digit"]
            assert params["operation"] in {"add", "subtract"}
    five_minus_four = next(probe for probe in payload["cold_teacher_off_probes"] if probe["probe_id"] == "cold_5_minus_4")
    path = [(row["action"]["params"]["from_digit"], row["action"]["params"]["to_digit"]) for row in five_minus_four["trace"] if row.get("event_type") == "execute_parameterized_count_step"]
    assert path == [("5", "4"), ("4", "3"), ("3", "2"), ("2", "1")]


def test_math1_cognitive_feelings_scale_with_computation_pressure(tmp_path) -> None:
    payload = run_math1_single_digit_add_sub_persistence(output_dir=tmp_path / "math1")
    by_id = {probe["probe_id"]: probe for probe in payload["cold_teacher_off_probes"]}
    assert by_id["cold_5_minus_4"]["feeling_channels"]["computation_pressure"] > by_id["cold_3_plus_2"]["feeling_channels"]["computation_pressure"]
    for probe in payload["cold_teacher_off_probes"]:
        assert probe["closure_channels"]["step_closure"] > 0.45
        serialized = str(probe).lower()
        assert "teacher_answer" not in serialized
        assert "answer_param" not in serialized
        assert "lookup_answer" not in serialized
        assert "final_answer_injection" not in serialized


def test_math1_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math1-secret")
    payload = run_math1_single_digit_add_sub_persistence(output_dir=tmp_path / "math1")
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
            assert "Math-1" in text
            assert "Skill Scaffold Protocol v2" in text
            assert "CognitiveFeelingFactory" in text
            assert "小学数学" in text
        assert "teacher-off" in text or "teacher_off" in text
        assert "persisted_skill_experience_process_only" in text
        assert "redacted-test-secret-math1-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

