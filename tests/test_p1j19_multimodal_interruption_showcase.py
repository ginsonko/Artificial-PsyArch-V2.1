from __future__ import annotations

from pathlib import Path

from experiments.p1j19_multimodal_interruption_showcase import (
    ALPHA_LABELS,
    MEMORY_ACTIONS,
    run_p1j19_multimodal_interruption_showcase,
)


def test_p1j19_multimodal_interruption_showcase_passes(tmp_path) -> None:
    result = run_p1j19_multimodal_interruption_showcase(output_dir=tmp_path / "p1j19")

    assert result["summary"]["passed"], result["pass_conditions"]
    assert all(result["pass_conditions"].values())
    assert Path(result["public_report_path"]).exists()


def test_p1j19_uses_one_runtime_and_keeps_inner_media_numeric(tmp_path) -> None:
    result = run_p1j19_multimodal_interruption_showcase(output_dir=tmp_path / "p1j19")
    rows = result["tick_rows"]

    assert len(rows) == 11
    assert rows[0]["tick"] == 0
    assert rows[-1]["tick"] == 10
    assert any({"vision", "audio", "text"} <= set(row["ingested_modalities"]) for row in rows if row["phase"] == "interrupt")
    assert all(row["audio"]["playback_role"] == "state_pool_synthesis" for row in rows)
    assert all(row["audio"]["asset_id"] == "" for row in rows)
    assert all(row["audio"]["asset_shortcut_used"] is False for row in rows)
    assert all(row["vision"]["asset_shortcut_used"] is False for row in rows)
    assert all(row["vision"]["image_sources"] == [] for row in rows)
    assert all(row["audio"]["mix_schema"] == "audio_energy_weighted_mix/v1" for row in rows)
    assert all(row["audio"]["energy_weighted_loudness"] is True for row in rows)


def test_p1j19_quiet_window_recovers_suspended_alpha_without_task_queue(tmp_path) -> None:
    result = run_p1j19_multimodal_interruption_showcase(output_dir=tmp_path / "p1j19")
    quiet = [row for row in result["tick_rows"] if row["phase"] == "quiet"]

    assert 5 <= int(result["summary"]["first_recovery_tick"]) <= 10
    assert any(MEMORY_ACTIONS & set(row["selected_actions"]) for row in quiet)
    assert any(
        any(candidate.get("recall_mode") == "unfinished_soft_recovery" for candidate in row["candidate_actions"])
        for row in quiet
    )
    assert any(ALPHA_LABELS & set(row["short_term"]["last_recall_labels"]) for row in quiet)
    assert any(row["short_term"]["unfinished_top"] for row in quiet)
    assert result["summary"]["design_boundary"] == "labels_are_measurement_only_runtime_recovery_is_soft_short_term_memory_bias"


def test_p1j19_public_report_contains_showcase_evidence(tmp_path) -> None:
    result = run_p1j19_multimodal_interruption_showcase(output_dir=tmp_path / "p1j19")
    report = Path(result["public_report_path"]).read_text(encoding="utf-8")

    assert "APV2.1 多模态中断恢复展示报告" in report
    assert "不是 Transformer，也不是纯脚本" in report
    assert "unfinished_soft_recovery" in report
    assert "state_pool_synthesis" in report
    assert "audio_energy_weighted_mix/v1" in report
    assert "边界说明" in report
