from __future__ import annotations

from pathlib import Path

from PIL import Image

from core.runtime.engine import APV21Runtime
from education import LLMTeacherConfig
from education.intervention import normalize_education_intervention
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS, run_p1l1_skill_scaffold_draft_commit


def test_p1l1_skill_scaffold_draft_commit_passes(tmp_path) -> None:
    payload = run_p1l1_skill_scaffold_draft_commit(output_dir=tmp_path / "p1l1")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_p1l1_bot_final_internal_send_and_humanlike_details(tmp_path) -> None:
    payload = run_p1l1_skill_scaffold_draft_commit(output_dir=tmp_path / "p1l1")
    summary = payload["summary"]
    assert summary["final_committed_text"]
    assert payload["bot_final_internal_send"]["meaning"].endswith("not real external network send")
    highlights = "\n".join(summary["humanlike_highlights"])
    assert "回读" in highlights
    assert "局部 replace" in highlights
    assert "内部 commit" in highlights
    training = payload["episodes"]["external_teacher_training"]
    assert training["first_reread_tick"] >= 0
    assert training["first_revision_tick"] >= 0
    assert training["first_commit_tick"] >= 0


def test_p1l1_external_teacher_is_soft_and_content_comes_from_cstar(tmp_path) -> None:
    payload = run_p1l1_skill_scaffold_draft_commit(output_dir=tmp_path / "p1l1")
    conditions = payload["summary"]["pass_conditions"]
    assert conditions["external_teacher_generates_soft_biases"]
    assert conditions["insert_content_from_cstar"]
    assert conditions["parameterized_replace_hint_visible"]
    training_rows = payload["episodes"]["external_teacher_training"]["rows"]
    assert any(
        "soft_drive_bias_only" in note
        for row in training_rows
        for candidate in row["candidates"]
        for note in candidate["notes"]
    )
    assert not any(
        "hardcoded" in note.lower() or "fixed_sentence" in note.lower()
        for row in training_rows
        for candidate in row["candidates"]
        for note in candidate["notes"]
    )


def test_p1l1_strength_decays_and_off_retention_has_no_biases(tmp_path) -> None:
    payload = run_p1l1_skill_scaffold_draft_commit(output_dir=tmp_path / "p1l1")
    conditions = payload["summary"]["pass_conditions"]
    assert conditions["strength_decays_after_success"]
    assert conditions["retention_commits_with_teacher_off"]
    assert conditions["retention_has_reread"]
    assert conditions["teacher_off_has_no_biases"]


def test_p1l1_outputs_clean_artifacts(tmp_path) -> None:
    payload = run_p1l1_skill_scaffold_draft_commit(output_dir=tmp_path / "p1l1")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "APV2.1 P1-L-1" in text
        assert "最终内部发送" in text or "最终内部发送内容" in text
        assert "内部 text_commit trace" in text or "内部 commit trace" in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"


def test_p1l1_external_teacher_boundary_and_key_redaction(tmp_path) -> None:
    payload = run_p1l1_skill_scaffold_draft_commit(output_dir=tmp_path / "p1l1")
    assert payload["teacher_boundary"]["controller_location"] == "education.skill_scaffold"
    assert payload["teacher_boundary"]["ap_core_role"] == "generic education intervention receiver"
    config = payload["llm_teacher_config"]
    assert "api_key" not in config
    assert config["key_storage_policy"] == "env_only_never_write_to_repo_or_artifacts"
    serialized = Path(payload["output_paths"]["json"]).read_text(encoding="utf-8")
    assert "sk-" not in serialized


def test_p1l1_runtime_accepts_generic_parameterized_education_intervention() -> None:
    runtime = APV21Runtime()
    intervention = normalize_education_intervention(
        {
            "source": "unit_test_teacher",
            "teacher_kind": "human",
            "goal": "teach a one-token internal draft action",
            "state_items": [
                {
                    "sa_label": "education_hint::write_one_token",
                    "display_text": "teacher hint: write one token",
                    "real_energy": 0.2,
                }
            ],
            "action_biases": [
                {
                    "action_id": "action::text_insert",
                    "drive_delta": 1.2,
                    "params": {"token": "测", "reason": "unit_test_parameterized_hint"},
                }
            ],
            "feedback": {"reward": 0.2, "correctness": 0.3, "confidence": 0.9},
        }
    )
    trace = runtime.process_text_tick(trace_mode="debug", education_interventions=intervention)
    action = trace["action"]
    selected = action["selected_actions"]
    assert any(row["action_id"] == "action::text_insert" and row["params"].get("token") == "测" for row in selected)
    assert trace["text_output"]["visible_text"] == "测"
    education = trace["education_intervention"]
    assert education["applied"]
    assert education["action_biases"][0]["params"]["token"] == "测"
    observed_feedback = trace["action_feedback"]["observed_feedback"]
    assert observed_feedback["source"] == "education_intervention_buffer"
    assert observed_feedback["reward"] > 0.0
    assert observed_feedback["correctness"] > 0.0


def test_p1l1_llm_teacher_config_public_trace_redacts_secret(monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_BASE_URL", "https://example.invalid")
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-secret-for-test")
    monkeypatch.setenv("APV21_LLM_TEACHER_MODEL", "qwen3-32b")
    trace = LLMTeacherConfig.from_env().public_trace()
    assert trace["api_key_configured"] is True
    assert "redacted-test-secret-secret-for-test" not in str(trace)
    assert trace["model"] == "qwen3-32b"

