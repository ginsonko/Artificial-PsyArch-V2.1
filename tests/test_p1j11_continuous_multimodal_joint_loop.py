from __future__ import annotations

from experiments.p1j11_continuous_multimodal_joint_loop import run_p1j11_continuous_multimodal_joint_loop


def test_p1j11_joint_loop_keeps_vision_audio_and_readback_in_one_runtime(tmp_path) -> None:
    result = run_p1j11_continuous_multimodal_joint_loop(output_dir=tmp_path / "p1j11", tick_count=20)
    passes = result["pass_conditions"]

    assert passes["single_runtime_continuous_ticks"] is True
    assert passes["visual_left_middle_right"] is True
    assert passes["gaze_score_components_present"] is True
    assert passes["no_global_topn"] is True
    assert passes["parallel_visual_audio_memory_tick"] is True
    assert passes["multiple_chinese_phrases"] is True
    assert passes["audio_not_asset_shortcut"] is True
    assert passes["audio_state_pool_synthesis"] is True
    assert passes["readback_available_in_stream"] is True
    assert passes["recent_context_selected"] is True
    assert passes["readback_control_written"] is True
    assert passes["audio_evidence_saved"] is True


def test_p1j11_joint_loop_records_human_readable_evidence_without_forced_script(tmp_path) -> None:
    result = run_p1j11_continuous_multimodal_joint_loop(output_dir=tmp_path / "p1j11", tick_count=20)

    assert {"left", "middle", "right"} <= set(result["zones"])
    assert len(result["phrases"]) >= 3
    assert result["selected_parallel_ticks"] >= 1
    assert result["recent_context_selected_ticks"] >= 1
    assert result["recent_control_ticks"] >= 1
    assert result["original_audio_path"].endswith(".wav")
    assert result["reconstructed_audio_paths"]
    assert "one_winner_per_conflict_domain_independent_threshold_no_global_topn_clip" in result["policies"]

    assert any(
        row["gaze_events"] and (row["gaze_events"][0].get("score_components") or {})
        for row in result["tick_rows"]
    )
    assert any(
        "action::slide_audio_band" in row["selected_actions"]
        and any(action in row["selected_actions"] for action in {"action::move_gaze_to", "action::zoom_visual_focus"})
        and any(action in row["selected_actions"] for action in {"action::recall_recent_context", "action::replay_recent_context"})
        for row in result["tick_rows"]
    )
    assert any(row["readback"]["control_written"] for row in result["tick_rows"])
    assert all(row["audio"]["playback_role"] == "state_pool_synthesis" for row in result["tick_rows"])
