from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.math0_digit_quantity_sequence_blocks import run_math0_digit_quantity_sequence_blocks
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS


def test_math0_passes_and_solves_teacher_off_probes(tmp_path) -> None:
    payload = run_math0_digit_quantity_sequence_blocks(output_dir=tmp_path / "math0")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["teacher_off_probe_count"] == 5
    assert summary["correct_probe_count"] == 5
    assert summary["next_step"] == "Math-1"
    assert all(probe["correct"] for probe in payload["teacher_off_probes"])


def test_math0_teacher_off_has_zero_teacher_signal(tmp_path) -> None:
    payload = run_math0_digit_quantity_sequence_blocks(output_dir=tmp_path / "math0")
    training = payload["training_protocol_trace"]
    assert training["teacher_off_boundary"]["passed"]
    off = training["teacher_off_intervention"]
    assert off["state_items"] == []
    assert off["action_biases"] == []
    assert off["feedback"] == {}
    for probe in payload["teacher_off_probes"]:
        assert probe["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}}
        serialized = str(probe["trace"]).lower()
        assert "teacher_answer" not in serialized
        assert "answer_param" not in serialized
        assert "lookup_answer" not in serialized


def test_math0_uses_protocol_factory_and_philosophy_terms(tmp_path) -> None:
    payload = run_math0_digit_quantity_sequence_blocks(output_dir=tmp_path / "math0")
    joined = "\n".join(payload["philosophy_guardrails"]) + str(payload["training_protocol_trace"]) + str(payload["teacher_off_probes"])
    assert "Skill Scaffold Protocol v2" in joined
    assert "CognitiveFeelingFactory" in joined
    assert "teacher-off" in joined
    assert "all-SA" in joined
    assert "soft bias" in joined
    assert "non_answer_judge" in joined
    assert "soft_state_material" in joined
    assert "parameterized action" in joined


def test_math0_two_step_count_is_composed_not_single_jump(tmp_path) -> None:
    payload = run_math0_digit_quantity_sequence_blocks(output_dir=tmp_path / "math0")
    by_id = {probe["probe_id"]: probe for probe in payload["teacher_off_probes"]}
    two_step = by_id["two_steps_from_two"]
    assert two_step["produced_digit"] == 4
    assert two_step["count_step_event_count"] >= 2
    count_events = [
        row
        for row in two_step["trace"]
        if row.get("event_type") == "execute_parameterized_count_step"
    ]
    assert [row["action"]["params"]["from_digit"] for row in count_events] == ["2", "3"]
    assert [row["action"]["params"]["to_digit"] for row in count_events] == ["3", "4"]


def test_math0_cognitive_feelings_are_present_but_not_answers(tmp_path) -> None:
    payload = run_math0_digit_quantity_sequence_blocks(output_dir=tmp_path / "math0")
    by_id = {probe["probe_id"]: probe for probe in payload["teacher_off_probes"]}
    assert by_id["visual_four_dots_to_digit"]["feeling_channels"]["quantity_grasp"] > 0.45
    assert by_id["two_steps_from_two"]["feeling_channels"]["computation_pressure"] > 0.25
    for probe in payload["teacher_off_probes"]:
        assert probe["closure_channels"]["step_closure"] > 0.45
        serialized = str(probe)
        assert "answer_value" not in serialized.lower()
        assert "final_answer" not in serialized.lower()


def test_math0_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-math0-secret")
    payload = run_math0_digit_quantity_sequence_blocks(output_dir=tmp_path / "math0")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png", "final_report"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 300, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"
    for key in ("html", "markdown", "final_report", "json"):
        text = Path(paths[key]).read_text(encoding="utf-8")
        assert "Math-0" in text
        assert "teacher-off" in text
        assert "Skill Scaffold Protocol v2" in text
        assert "CognitiveFeelingFactory" in text
        assert "小学数学" in text
        assert "redacted-test-secret-math0-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text

