from __future__ import annotations

from pathlib import Path

from PIL import Image

from education import SkillScaffoldProtocolV2Controller, normalize_skill_scaffold_spec_v2
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1m1_skill_scaffold_protocol_v2 import run_p1m1_skill_scaffold_protocol_v2


def test_p1m1_passes_and_uses_one_protocol_for_three_domains(tmp_path) -> None:
    payload = run_p1m1_skill_scaffold_protocol_v2(output_dir=tmp_path / "p1m1")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["skills"] == [
        "skill::draft_reread_before_commit",
        "skill::math_counting_basics",
        "skill::visual_search_focus",
    ]
    assert len(payload["skill_specs"]) == 3
    assert len(payload["skill_runs"]) == 3


def test_p1m1_phase_gates_are_correct(tmp_path) -> None:
    payload = run_p1m1_skill_scaffold_protocol_v2(output_dir=tmp_path / "p1m1")
    for row in payload["phase_rows"]:
        assert row["strong_state_items"] > 0
        assert row["strong_action_biases"] > 0
        assert row["strong_has_feedback"]
        assert row["feedback_only_state_items"] == 0
        assert row["feedback_only_action_biases"] == 0
        assert row["feedback_only_has_feedback"]
        assert row["teacher_off_state_items"] == 0
        assert row["teacher_off_action_biases"] == 0
        assert not row["teacher_off_has_feedback"]
        assert float(row["after_strength"]) < float(row["before_strength"])


def test_p1m1_preserves_action_params_and_teacher_off_boundary(tmp_path) -> None:
    payload = run_p1m1_skill_scaffold_protocol_v2(output_dir=tmp_path / "p1m1")
    for run in payload["skill_runs"]:
        assert any(run["preserved_action_params"]), run["skill_id"]
        strong_biases = run["strong_scaffold"]["action_biases"]
        assert any(dict(row.get("params", {}) or {}) for row in strong_biases)
        assert run["teacher_off_boundary"]["passed"]
        teacher_off = run["teacher_off"]
        assert teacher_off["state_items"] == []
        assert teacher_off["action_biases"] == []
        assert teacher_off["feedback"] == {}
        notes = "\n".join(teacher_off.get("notes", []))
        assert "teacher-off" in notes
        assert "no hardcoded answers" in notes


def test_p1m1_controller_is_data_driven_and_not_domain_specific() -> None:
    spec = normalize_skill_scaffold_spec_v2(
        {
            "skill_id": "skill::custom_safe_tool",
            "title": "自定义安全工具",
            "goal": "teach a new domain through the same schema",
            "domain_tags": ["tool"],
            "steps": [
                {
                    "step_id": "custom_step",
                    "state_items": [{"sa_label": "tool::visible_state", "real_energy": 0.2}],
                    "action_biases": [
                        {
                            "action_id": "action::tool_click",
                            "drive_delta": 0.3,
                            "params": {"x": 10, "y": 20},
                        }
                    ],
                    "feedback": {"reward": 0.2, "correctness": 0.2},
                    "expected_evidence": ["action::tool_click"],
                }
            ],
        }
    )
    controller = SkillScaffoldProtocolV2Controller([spec])
    controller.enable("skill::custom_safe_tool", phase_id="strong_scaffold")
    intervention = controller.build_intervention(skill_id="skill::custom_safe_tool", step_id="custom_step", tick_index=1)
    assert intervention["schema_id"] == "education_intervention/v1"
    assert intervention["state_items"]
    assert intervention["action_biases"][0]["params"] == {"x": 10, "y": 20}
    controller.set_phase("skill::custom_safe_tool", "teacher_off")
    off = controller.build_intervention(skill_id="skill::custom_safe_tool", step_id="custom_step", tick_index=2)
    assert off["state_items"] == []
    assert off["action_biases"] == []
    assert off["feedback"] == {}


def test_p1m1_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "sk-p1m1-secret")
    payload = run_p1m1_skill_scaffold_protocol_v2(output_dir=tmp_path / "p1m1")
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
        assert "P1-M-1" in text
        assert "education_intervention/v1" in text
        assert "teacher-off" in text
        assert "soft bias" in text
        assert "all-SA" in text
        assert "parameterized action" in text
        assert "external teacher, not AP core" in text
        assert "sk-p1m1-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
