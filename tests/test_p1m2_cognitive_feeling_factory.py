from __future__ import annotations

from pathlib import Path

from PIL import Image

from channels.cognitive_feelings.channel import CognitiveFeelingFactory, CognitiveFeelingSpec
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1m2_cognitive_feeling_factory import run_p1m2_cognitive_feeling_factory


def test_p1m2_passes_and_outputs_core_cases(tmp_path) -> None:
    payload = run_p1m2_cognitive_feeling_factory(output_dir=tmp_path / "p1m2")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert len(payload["cases"]) >= 5
    assert summary["next_step"] == "Math-0"


def test_p1m2_quantity_grasp_is_not_an_answer_judge(tmp_path) -> None:
    payload = run_p1m2_cognitive_feeling_factory(output_dir=tmp_path / "p1m2")
    cases = {case["case_id"]: case for case in payload["cases"]}
    small = cases["small_quantity_grounded"]
    large = cases["large_quantity_needs_counting"]
    assert small["channels"]["quantity_grasp"] > 0.45
    assert large["channels"]["quantity_grasp"] < small["channels"]["quantity_grasp"]
    assert large["channels"]["computation_pressure"] > 0.35
    joined = "\n".join(item for item in payload["philosophy_guardrails"])
    assert "不是答案器" in joined
    assert "真实能力仍来自 B/C 召回" in joined
    serialized = str(small["trace"])
    assert "answer_value" not in serialized.lower()
    assert "answer_text" not in serialized.lower()
    assert "final_answer" not in serialized.lower()


def test_p1m2_gap_closure_and_sensory_channels(tmp_path) -> None:
    payload = run_p1m2_cognitive_feeling_factory(output_dir=tmp_path / "p1m2")
    cases = {case["case_id"]: case for case in payload["cases"]}
    assert cases["missing_audio_visual_conflict"]["channels"]["evidence_gap"] > 0.35
    assert cases["missing_audio_visual_conflict"]["channels"]["uncertainty"] > 0.35
    assert cases["step_closed_after_reread"]["channels"]["step_closure"] > 0.50
    assert cases["noisy_sensory_unclear"]["channels"]["sensory_clarity"] < 0.20
    assert cases["noisy_sensory_unclear"]["channels"]["evidence_gap"] > 0.20


def test_p1m2_custom_spec_extends_factory_without_controller_branch() -> None:
    factory = CognitiveFeelingFactory(
        [
            CognitiveFeelingSpec(
                key="dialog_intent_uncertainty",
                display_text="对话意图不确定",
                positive_features={"ambiguous_intent": 0.5, "low_grasp": 0.3},
                negative_features={"clarified_by_user": 0.4},
                min_activation=0.08,
            )
        ],
        min_activation=0.08,
    )
    trace = factory.derive(features={"ambiguous_intent": 0.9, "low_grasp": 0.7, "clarified_by_user": 0.0}, source="test")
    assert trace["schema_id"] == "cognitive_feeling_factory_trace/v1"
    assert trace["channels"]["dialog_intent_uncertainty"] > 0.5
    assert trace["items"][0]["sa_label"] == "feeling::dialog_intent_uncertainty"
    assert trace["items"][0]["anchor_meta"]["non_answer_judge"] is True
    assert trace["items"][0]["anchor_meta"]["soft_state_material"] is True


def test_p1m2_channel_probe_integrates_factory_items(tmp_path) -> None:
    payload = run_p1m2_cognitive_feeling_factory(output_dir=tmp_path / "p1m2")
    probe = payload["channel_probe"]
    assert probe["factory_policy"] == "generic_feature_to_feeling_sa_soft_bias_not_answer_judge"
    assert "feeling::quantity_grasp" in probe["item_labels"]
    assert "feeling::step_closure" in probe["item_labels"]


def test_p1m2_outputs_artifacts_and_clean_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "sk-p1m2-secret")
    payload = run_p1m2_cognitive_feeling_factory(output_dir=tmp_path / "p1m2")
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
        assert "P1-M-2" in text
        assert "non_answer_judge" in text
        assert "soft_state_material" in text
        assert "all-SA" in text
        assert "feeling::*" in text
        assert "sk-p1m2-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
