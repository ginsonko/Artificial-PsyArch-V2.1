from __future__ import annotations

from pathlib import Path

import pytest

from experiments.p1j22_long_attention_gradient import PHASE_ORDER, run_p1j22_long_attention_gradient


@pytest.fixture(scope="module")
def p1j22_short_result(tmp_path_factory):
    # The production artifact is 300 ticks. Tests use a shorter complete phase
    # cycle so CI verifies semantics without spending minutes on duplicate AP
    # runtime and render-model construction.
    root = tmp_path_factory.mktemp("p1j22") / "run"
    return run_p1j22_long_attention_gradient(
        output_dir=root,
        tick_count=96,
        sample_interval=12,
        min_required_ticks=96,
    )


def test_p1j22_long_attention_gradient_passes_short_ci_window(p1j22_short_result) -> None:
    result = p1j22_short_result

    assert result["passed"] is True
    assert Path(result["html_player_path"]).exists()
    assert Path(result["replay_json_path"]).exists()
    assert all(result["player_payload"]["pass_conditions"].values()), result["player_payload"]["pass_conditions"]


def test_p1j22_records_humanlike_long_scene_and_read_only_boundary(p1j22_short_result) -> None:
    result = p1j22_short_result
    payload = result["player_payload"]

    assert payload["cognition_feedback"] == "none"
    assert payload["humanlike_testing"]["tick_seconds"] == 0.1
    assert payload["humanlike_testing"]["total_ticks"] == 96
    assert payload["humanlike_testing"]["duration_seconds"] == 9.6
    assert set(PHASE_ORDER) <= set(row["phase"] for row in payload["rows"])
    assert len(payload["sample_frames"]) < len(payload["rows"])
    assert len(payload["sample_frames"]) >= 8


def test_p1j22_shows_attention_gradient_and_quiet_recovery(p1j22_short_result) -> None:
    result = p1j22_short_result
    stats = result["player_payload"]["phase_stats"]
    rows = result["player_payload"]["rows"]

    assert stats["strong_anomaly"]["max_motion"] >= stats["weak_anomaly"]["max_motion"] or (
        stats["strong_anomaly"]["max_move_drive"] >= stats["weak_anomaly"]["max_move_drive"]
    )
    assert stats["stable_long"]["max_motion"] <= max(
        stats["weak_anomaly"]["max_motion"],
        stats["medium_anomaly"]["max_motion"],
        stats["strong_anomaly"]["max_motion"],
    )
    assert any(
        row["alpha_visible"]
        for row in rows
        if row["phase"] in {"quiet_after_weak", "quiet_after_medium", "final_quiet"}
    )
    assert any(
        {"unfinished_soft_recovery", "no_param_recent_context"} & set(row["recall_modes"])
        for row in rows
        if row["phase"] in {"quiet_after_weak", "quiet_after_medium", "final_quiet"}
    )


def test_p1j22_player_contains_visible_contract(p1j22_short_result) -> None:
    result = p1j22_short_result
    html = Path(result["html_player_path"]).read_text(encoding="utf-8")

    assert "APV2.1 长场景不注意与注意抢占梯度证据" in html
    assert "cognition_feedback" in html
    assert "抽样状态池画面" in html
    assert "真实运行" in html
    assert "phaseCards" in html
