from __future__ import annotations

import base64
import json
from pathlib import Path

from core.runtime.engine import APV21Runtime
from observatory.render_model import build_inner_world_render_model
from observatory.reconstruct import reconstruct_tick_observatory
from observatory.server import APV21ObservatoryApp, generated_demo_audio_info


def _decode_data_url(data_url: str) -> bytes:
    marker = "base64,"
    if marker not in str(data_url or ""):
        return b""
    return base64.b64decode(str(data_url).split(marker, 1)[1])


def run_p1j10_dynamic_attention_audio_readback(*, output_dir: str | Path | None = None) -> dict:
    """
    Produce a bounded evidence bundle for P1-J-10.

    The bundle intentionally keeps the original demo audio and AP's inner audio
    reconstruction as two separate files. The original is only a human
    comparison target; AP's render model remains `state_pool_numeric_synthesis`.
    """

    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("p1j10_dynamic_attention_audio_readback")
    root.mkdir(parents=True, exist_ok=True)

    app = APV21ObservatoryApp(warm_demo_memory=True)
    for idx in range(16):
        app.run_tick(text=f"p1j10 surprise dissonance readback {idx}", use_demo_media=True, inline_assets=True)
    frames = list(app.playback_buffer)
    gaze_rows = []
    policies = set()
    for frame in frames:
        model = dict(frame.get("render_model", {}) or {})
        action = dict(model.get("action_panel", {}) or {})
        visual = dict(action.get("visual_gaze", {}) or {})
        gaze = dict(frame.get("gaze_delta", {}) or {})
        center = list(gaze.get("new_center_norm", []) or [])
        x = float(center[0]) if len(center) >= 2 else 0.5
        zone = "left" if x < 0.40 else "right" if x > 0.65 else "middle"
        events = [dict(row) for row in list(visual.get("events", []) or []) if isinstance(row, dict)]
        comp = dict(action.get("competition_trace", {}) or {})
        if comp.get("policy"):
            policies.add(str(comp.get("policy", "") or ""))
        gaze_rows.append(
            {
                "tick_index": model.get("tick_index"),
                "zone": zone,
                "center_norm": center,
                "events": events[:3],
            }
        )

    audio_info = generated_demo_audio_info(phrase_index=0)
    original_audio_path = root / "original_demo_phrase_apple_left.wav"
    original_audio_path.write_bytes(bytes(audio_info.get("wav_bytes", b"") or b""))
    runtime = APV21Runtime()
    trace = runtime.process_multimodal_tick("p1j10 audio compare", audio_bytes=bytes(audio_info.get("wav_bytes", b"") or b""))
    reconstruction = reconstruct_tick_observatory(trace, snapshot_lookup=runtime.memory.snapshot_by_id, successor_lookup=runtime.memory.successor_links)
    model = build_inner_world_render_model(reconstruction, inline_assets=True)
    audio_panel = dict(model.get("audio_panel", {}) or {})
    playback = dict(audio_panel.get("playback", {}) or {})
    source = dict(playback.get("source", {}) or {})
    reconstructed_audio = _decode_data_url(str(source.get("data_url", "") or ""))
    reconstructed_audio_path = root / "state_pool_reconstructed_inner_audio.wav"
    reconstructed_audio_path.write_bytes(reconstructed_audio)

    readback_runtime = APV21Runtime()
    readback_runtime.process_text_tick("alpha beta gamma", trace_mode="debug")
    readback_runtime.process_text_tick("delta epsilon zeta", trace_mode="debug")
    readback_trace = readback_runtime.process_text_tick("", trace_mode="debug")
    readback = dict(readback_trace["slow_system"]["focus_continuation"]["recent_thought_readback"])
    readback_candidate = next(
        (
            dict(row)
            for row in list((readback_trace.get("action", {}) or {}).get("candidates", []) or [])
            if str(row.get("action_id", "") or "") == "action::recall_recent_context"
        ),
        {},
    )
    control_rows = readback_runtime._recent_thought_readback_control_rows(
        selected_action={"action_id": "action::recall_recent_context", "drive": 0.82, "params": {"labels": readback.get("labels", [])}},
        focus_continuation_trace=readback_trace["slow_system"]["focus_continuation"],
        fallback_labels=[],
        limit=6,
    )

    zones = sorted({row["zone"] for row in gaze_rows})
    payload = {
        "schema_id": "p1j10_dynamic_attention_audio_readback/v1",
        "output_dir": str(root),
        "visual_attention": {
            "frame_count": len(frames),
            "zones": zones,
            "policy": sorted(policies),
            "gaze_rows": gaze_rows,
            "humanlike_window_ticks": "8-16",
        },
        "audio": {
            "phrase": str(audio_info.get("phrase", "") or ""),
            "generator": str(audio_info.get("generator", "") or ""),
            "original_wav_path": str(original_audio_path),
            "reconstructed_wav_path": str(reconstructed_audio_path),
            "reconstruction_diagnostics": dict(audio_panel.get("reconstruction_diagnostics", {}) or {}),
            "playback_role": str(source.get("role", "") or ""),
            "asset_shortcut_used": bool((audio_panel.get("reconstruction_diagnostics", {}) or {}).get("asset_shortcut_used", True)),
        },
        "recent_thought_readback": {
            "view": readback,
            "candidate": readback_candidate,
            "control_rows": control_rows,
        },
        "pass_conditions": {
            "visual_left_middle_right": {"left", "middle", "right"} <= set(zones),
            "no_global_topn": "one_winner_per_conflict_domain_independent_threshold_no_global_topn_clip" in policies,
            "audio_original_and_reconstruction_saved": original_audio_path.exists() and reconstructed_audio_path.exists() and reconstructed_audio_path.stat().st_size > 1024,
            "audio_not_asset_shortcut": str(source.get("role", "") or "") == "state_pool_synthesis" and not bool((audio_panel.get("reconstruction_diagnostics", {}) or {}).get("asset_shortcut_used", True)),
            "readback_candidate_exists": bool(readback_candidate),
            "readback_control_exists": bool(control_rows) and str(control_rows[0].get("sa_label", "") or "") == "control::recent_thought_readback",
        },
    }
    (root / "p1j10_dynamic_attention_audio_readback_latest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    result = run_p1j10_dynamic_attention_audio_readback()
    print(json.dumps(result["pass_conditions"], ensure_ascii=False, indent=2))
