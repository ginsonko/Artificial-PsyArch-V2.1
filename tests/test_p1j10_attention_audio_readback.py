from __future__ import annotations

from core.runtime.engine import APV21Runtime
from observatory.render_model import build_inner_world_render_model
from observatory.reconstruct import reconstruct_tick_observatory
from observatory.server import APV21ObservatoryApp, generated_demo_audio_info


def _candidate(trace: dict, action_id: str) -> dict:
    for row in list((trace.get("action", {}) or {}).get("candidates", []) or []):
        if str(row.get("action_id", "") or "") == action_id:
            return dict(row)
    return {}


def test_p1j10_dynamic_attention_keeps_surprise_dissonance_free_gaze_window() -> None:
    app = APV21ObservatoryApp(warm_demo_memory=True)
    for idx in range(16):
        app.run_tick(text=f"p1j10 surprise dissonance {idx}", use_demo_media=True, inline_assets=True)

    frames = list(app.playback_buffer)
    xs = []
    reasons = []
    policies = set()
    for frame in frames:
        gaze = dict(frame.get("gaze_delta", {}) or {})
        center = list(gaze.get("new_center_norm", []) or [])
        if len(center) >= 2:
            xs.append(float(center[0]))
        model = dict(frame.get("render_model", {}) or {})
        action = dict(model.get("action_panel", {}) or {})
        visual = dict(action.get("visual_gaze", {}) or {})
        for event in list(visual.get("events", []) or []):
            reasons.append(str((event or {}).get("reason", "") or ""))
        comp = dict(action.get("competition_trace", {}) or {})
        if comp.get("policy"):
            policies.add(str(comp.get("policy", "") or ""))

    zones = {"left" if x < 0.40 else "right" if x > 0.65 else "middle" for x in xs}
    assert {"left", "middle", "right"} <= zones
    assert any("visual_attention" in reason or "visual_exploration" in reason for reason in reasons)
    assert "one_winner_per_conflict_domain_independent_threshold_no_global_topn_clip" in policies


def test_audio_panel_reports_original_phrase_and_numeric_reconstruction_diagnostics() -> None:
    info = generated_demo_audio_info(phrase_index=0)
    assert info["phrase"] == "苹果在左边。"
    assert info["wav_bytes"].startswith(b"RIFF")

    runtime = APV21Runtime()
    trace = runtime.process_multimodal_tick("audio diagnostic", audio_bytes=info["wav_bytes"])
    reconstruction = reconstruct_tick_observatory(
        trace,
        snapshot_lookup=runtime.memory.snapshot_by_id,
        successor_lookup=runtime.memory.successor_links,
    )
    model = build_inner_world_render_model(reconstruction, inline_assets=True)
    audio_panel = model["audio_panel"]
    diagnostics = audio_panel["reconstruction_diagnostics"]

    assert audio_panel["playback"]["source"]["role"] == "state_pool_synthesis"
    assert audio_panel["playback"]["source"]["asset_id"] == ""
    assert diagnostics["asset_shortcut_used"] is False
    assert diagnostics["waveform_payload_points"] >= 4096
    assert diagnostics["playback_duration_ms"] >= min(1200.0, diagnostics["input_duration_ms"])
    assert "audio.focus.waveform_slice" in diagnostics["numeric_channels_used"]


def test_recent_thought_readback_can_compete_and_write_control_rows_without_forcing_loop() -> None:
    runtime = APV21Runtime()
    runtime.process_text_tick("alpha beta gamma", trace_mode="debug")
    runtime.process_text_tick("delta epsilon zeta", trace_mode="debug")
    trace = runtime.process_text_tick("", trace_mode="debug")

    readback = trace["slow_system"]["focus_continuation"]["recent_thought_readback"]
    assert readback["schema_id"] == "recent_thought_readback_view/v1"
    assert readback["available"] is True
    candidate = _candidate(trace, "action::recall_recent_context")
    assert candidate
    assert "recent_thought_readback" in list(candidate.get("notes", []) or [])

    rows = runtime._recent_thought_readback_control_rows(
        selected_action={
            "action_id": "action::recall_recent_context",
            "drive": 0.82,
            "params": {"labels": readback["labels"], "horizon": 6},
        },
        focus_continuation_trace=trace["slow_system"]["focus_continuation"],
        fallback_labels=[],
        limit=6,
    )
    assert rows[0]["sa_label"] == "control::recent_thought_readback"
    assert (rows[0]["anchor_meta"] or {})["control_kind"] == "recent_thought_readback"
    assert any(row["sa_label"].startswith("text::") for row in rows[1:])


def test_replay_recent_context_keeps_replay_and_bridges_to_short_term_readback() -> None:
    runtime = APV21Runtime()
    runtime.process_text_tick("alpha beta gamma", trace_mode="debug")
    runtime.process_text_tick("delta epsilon zeta", trace_mode="debug")
    trace = runtime.process_text_tick("", trace_mode="debug")

    rows = runtime._build_action_control_items(
        selected_actions=[{"action_id": "action::replay_recent_context", "drive": 0.91}],
        attention_trace={"selected_labels": ["text::alpha", "text::delta"]},
        fast_bn=[],
        slow_bn=[],
        fast_cn=[],
        slow_cn=[],
        focus_continuation_trace=trace["slow_system"]["focus_continuation"],
    )

    replay_rows = [row for row in rows if (row.get("anchor_meta") or {}).get("control_kind") == "replay_recent_context"]
    readback_rows = [row for row in rows if row.get("sa_label") == "control::recent_thought_readback"]
    assert replay_rows
    assert readback_rows
    meta = readback_rows[0]["anchor_meta"] or {}
    assert meta["source_action_id"] == "action::replay_recent_context"
    assert meta["control_kind"] == "recent_thought_readback"
