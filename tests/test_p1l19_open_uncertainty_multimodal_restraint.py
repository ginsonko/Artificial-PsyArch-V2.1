from __future__ import annotations

from pathlib import Path

from PIL import Image

from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS
from experiments.p1l19_open_uncertainty_multimodal_restraint import run_p1l19_open_uncertainty_multimodal_restraint


def test_p1l19_passes_core_uncertainty_restraint(tmp_path) -> None:
    payload = run_p1l19_open_uncertainty_multimodal_restraint(output_dir=tmp_path / "p1l19")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["teacher_off_counts"] == {"action_bias": 0, "state_items": 0, "feedback": 0}
    assert summary["clear_commit"]["committed"] == summary["clear_commit"]["target"]
    assert not summary["uncertain_restraint"]["ambiguous_commit"]
    assert not summary["uncertain_restraint"]["missing_commit"]
    assert summary["resolved_after_restraint"]["committed"] == summary["resolved_after_restraint"]["target"]
    assert summary["resolved_after_restraint"]["commit_tick"] >= summary["resolved_after_restraint"]["resolution_tick"]


def test_p1l19_uncertain_cases_have_evidence_actions_and_no_commit(tmp_path) -> None:
    payload = run_p1l19_open_uncertainty_multimodal_restraint(output_dir=tmp_path / "p1l19")
    stages = payload["teacher_off_stages"]
    for key in ("ambiguous_conflict", "missing_audio"):
        stage = stages[key]
        assert not stage["committed_text"]
        assert stage["uncertainty_action_ticks"]
        assert stage["llm_think_ticks"] or stage["resample_ticks"]
        assert not stage["premature_commit_events"]
        assert any(
            any(action in row["selected_actions"] for action in {"action::llm_think", "action::scan_visual_field", "action::widen_audio_band", "action::widen_visual_focus", "action::wait"})
            for row in stage["rows"]
        )


def test_p1l19_resolved_case_restrains_then_commits(tmp_path) -> None:
    payload = run_p1l19_open_uncertainty_multimodal_restraint(output_dir=tmp_path / "p1l19")
    stage = payload["teacher_off_stages"]["conflict_then_resolved"]
    resolution_tick = stage["case"]["resolution_tick"]
    assert not stage["before_resolution_commit_events"]
    assert any(tick < resolution_tick for tick in stage["uncertainty_action_ticks"])
    assert stage["committed_text"] == stage["case"]["target_text"]
    assert "commit" in [
        event["event_type"]
        for row in stage["rows"]
        for event in row["text_events"]
    ]


def test_p1l19_outputs_reports_and_encoding_are_clean(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-p1l19-secret")
    payload = run_p1l19_open_uncertainty_multimodal_restraint(output_dir=tmp_path / "p1l19")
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
        assert "P1-L-19" in text
        assert "克制" in text or key == "json"
        assert "redacted-test-secret-p1l19-secret" not in text
        assert "sk-" not in text
        assert "\ufffd" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text


