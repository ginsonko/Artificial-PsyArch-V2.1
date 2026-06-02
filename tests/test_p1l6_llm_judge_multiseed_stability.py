from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.p1l2_building_block_generalization import BAD_ENCODING_MARKERS
from experiments.p1l6_llm_judge_multiseed_stability import (
    DEFAULT_SEEDS,
    reference_posthoc_judge,
    run_p1l6_llm_judge_multiseed_stability,
)
from experiments.p1l3_multi_building_block_generalization import _curriculum_blocks


def test_p1l6_multiseed_stability_passes(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("APV21_LLM_TEACHER_ENABLE_LIVE_JUDGE", raising=False)
    payload = run_p1l6_llm_judge_multiseed_stability(output_dir=tmp_path / "p1l6")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert tuple(summary["seeds"]) == DEFAULT_SEEDS
    assert summary["seed_count"] >= 3
    assert summary["trial_count"] >= 117
    assert summary["aggregate_tick_span"] >= 900
    assert summary["estimated_seconds"] >= 90


def test_p1l6_all_seed_runs_pass_and_keep_metrics(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("APV21_LLM_TEACHER_ENABLE_LIVE_JUDGE", raising=False)
    payload = run_p1l6_llm_judge_multiseed_stability(output_dir=tmp_path / "p1l6")
    runs = payload["seed_runs"]
    assert len(runs) >= 3
    for run in runs:
        summary = run["summary"]
        assert summary["passed"], summary["pass_conditions"]
        assert summary["episode_count"] >= 30
        assert summary["trial_count"] >= 39
        assert summary["retry_improvement_rate"] >= 0.80
        assert summary["wrong_attempt_count"] >= 5
        assert summary["near_match_count"] >= 4
        assert run["bot_final_internal_sends_sample"]


def test_p1l6_reference_judge_agrees_and_covers_all_grades(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("APV21_LLM_TEACHER_ENABLE_LIVE_JUDGE", raising=False)
    payload = run_p1l6_llm_judge_multiseed_stability(output_dir=tmp_path / "p1l6")
    summary = payload["summary"]
    assert summary["reference_agreement_rate"] >= 0.95
    matrix = summary["confusion_matrix_fake_vs_reference"]
    assert matrix["exact"]["exact"] > 0
    assert matrix["near"]["near"] > 0
    assert matrix["wrong"]["wrong"] > 0
    assert summary["forbidden_action_output_count"] == 0
    assert all(row["judge_agrees_with_fake_teacher"] for row in payload["judged_commit_records"])


def test_p1l6_posthoc_judge_outputs_no_action_fields() -> None:
    blocks = _curriculum_blocks()
    record = {
        "committed_text": "在右边黄色小球",
        "target_text": "黄色小球在右边",
        "near_variants": ["在右边黄色小球", "黄色的小球在右边"],
    }
    judged = reference_posthoc_judge(record=record, blocks=blocks)
    assert judged["grade"] == "near"
    assert "action_biases" not in judged
    assert "state_items" not in judged
    assert "params" not in judged
    assert judged["feedback"]["reward"] < 0.68
    assert judged["feedback"]["punishment"] > 0


def test_p1l6_live_llm_is_optional_and_redacted(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("APV21_LLM_TEACHER_ENABLE_LIVE_JUDGE", raising=False)
    monkeypatch.setenv("APV21_LLM_TEACHER_API_KEY", "redacted-test-secret-test-redacted-only")
    payload = run_p1l6_llm_judge_multiseed_stability(output_dir=tmp_path / "p1l6", seeds=DEFAULT_SEEDS, target_episode_count=30)
    live = payload["live_llm_judge"]
    assert live["status"] == "disabled"
    assert live["config"]["api_key_configured"] is True
    assert live["config"]["key_storage_policy"] == "env_only_never_write_to_repo_or_artifacts"
    serialized = Path(payload["output_paths"]["json"]).read_text(encoding="utf-8")
    html = Path(payload["output_paths"]["html"]).read_text(encoding="utf-8")
    markdown = Path(payload["output_paths"]["markdown"]).read_text(encoding="utf-8")
    assert "redacted-test-secret-test-redacted-only" not in serialized
    assert "redacted-test-secret-test-redacted-only" not in html
    assert "redacted-test-secret-test-redacted-only" not in markdown


def test_p1l6_artifacts_are_clean(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("APV21_LLM_TEACHER_ENABLE_LIVE_JUDGE", raising=False)
    payload = run_p1l6_llm_judge_multiseed_stability(output_dir=tmp_path / "p1l6")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    for text in (serialized, html, markdown):
        assert "sk-" not in text
        assert "p1l6" in text.lower()
        assert "事后裁判" in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
        assert "\ufffd" not in text
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"


def test_p1l6_records_keep_post_output_order(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("APV21_LLM_TEACHER_ENABLE_LIVE_JUDGE", raising=False)
    payload = run_p1l6_llm_judge_multiseed_stability(output_dir=tmp_path / "p1l6")
    for record in payload["judged_commit_records"]:
        trace = record["trace_summary"]
        first_commit = int(trace["first_commit_tick"])
        reward_tick = int(trace["reward_tick"])
        punishment_tick = int(trace["punishment_tick"])
        assert first_commit >= 0
        assert reward_tick >= first_commit or punishment_tick >= first_commit
        assert record["reference_judge"]["meaning"].startswith("post-output judge only")
        assert record["committed_text"]


