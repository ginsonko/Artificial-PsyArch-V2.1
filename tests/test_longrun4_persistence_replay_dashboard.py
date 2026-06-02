from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from experiments.longrun4_persistence_replay_dashboard import run_longrun4_persistence_replay_dashboard


@pytest.fixture(scope="module")
def longrun4_result(tmp_path_factory):
    root = tmp_path_factory.mktemp("longrun4") / "run"
    return run_longrun4_persistence_replay_dashboard(
        output_dir=root,
        longrun3_tick_count=120,
        longrun3_sample_interval=40,
        longrun3_min_required_ticks=120,
    )


def test_longrun4_dashboard_passes_and_is_read_only(longrun4_result) -> None:
    assert longrun4_result["passed"] is True, longrun4_result["pass_conditions"]
    assert longrun4_result["cognition_feedback"] == "none"
    assert longrun4_result["summary"]["conditions_passed"] == longrun4_result["summary"]["conditions_total"]


def test_longrun4_evidence_bundle_is_persisted_and_readable(longrun4_result) -> None:
    bundle = longrun4_result["evidence_bundle"]
    assert bundle["source_passed"] is True
    assert bundle["metrics"]["total_ticks"] >= 240
    assert bundle["public_text_checks"]["has_beginner_explanation"] is True
    assert bundle["public_text_checks"]["has_philosophy_explanation"] is True
    assert bundle["public_text_checks"]["has_failure_boundary"] is True
    for row in bundle["files"].values():
        assert row["exists"] is True
        assert row["size"] > 200
        assert row["sha256_16"]


def test_longrun4_recording_contract_replays_bn_cn_without_full_load(longrun4_result) -> None:
    probe = longrun4_result["recording_probe"]
    assert probe["recording_contract_passed"] is True
    assert probe["write_count"] >= 3
    assert probe["warm_load"]["loaded"] >= 3
    assert "no_full_history_load" in probe["warm_load"]["policy"]
    assert probe["warm_load"]["replay_learning"] is False
    assert probe["bn_top"]["source_text"] == "persist cue context"
    assert "text::persist_outcome" in probe["predicted_labels"]
    assert {"action::avoid", "feeling::pressure", "action_feedback::avoid_success"}.issubset(set(probe["state_field_labels"]))


def test_longrun4_postgres_status_is_reported_without_forcing_real_env(longrun4_result) -> None:
    postgres = longrun4_result["postgres"]
    assert postgres["real_postgres_status"] in {"ready", "skipped_not_configured", "blocked_by_environment"}
    assert postgres["script_importable"] is True
    assert "health" in postgres
    assert postgres["boundary"]


def test_longrun4_outputs_artifacts_and_public_boundaries(longrun4_result) -> None:
    paths = longrun4_result["output_paths"]
    for key in ("json", "html", "markdown", "layers", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "LongRun-4" in text
        assert "cognition_feedback = none" in text
        assert "no_full_history_load" in text
        assert "recording_contract_passed" in text
        assert "real_postgres_status" in text
        assert "C* virtual energy" in text
        assert "不是发生次数" in text
        assert "小白解释" in text
        assert "哲学解释" in text
        assert "失败/边界区" in text
        assert "???" not in text
        assert "涓" not in text
        assert "锟" not in text
