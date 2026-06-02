from __future__ import annotations

import base64
import json
from pathlib import Path

from observatory.server import APV21ObservatoryApp, generated_demo_audio_info


def _decode_data_url(data_url: str) -> bytes:
    marker = "base64,"
    if marker not in str(data_url or ""):
        return b""
    return base64.b64decode(str(data_url).split(marker, 1)[1])


def _zone_from_center(center: list) -> str:
    if len(center) < 2:
        return "unknown"
    x = float(center[0])
    if x < 0.40:
        return "left"
    if x > 0.65:
        return "right"
    return "middle"


def _selected_action_ids(trace: dict) -> list[str]:
    return [
        str(row.get("action_id", "") or "")
        for row in list(((trace.get("action", {}) or {}).get("selected_actions", [])) or [])
        if str(row.get("action_id", "") or "")
    ]


def _candidate_rows(trace: dict, action_ids: set[str]) -> list[dict]:
    rows = []
    for row in list(((trace.get("action", {}) or {}).get("candidates", [])) or []):
        action_id = str(row.get("action_id", "") or "")
        if action_id not in action_ids:
            continue
        rows.append(
            {
                "action_id": action_id,
                "drive": float(row.get("drive", 0.0) or 0.0),
                "notes": list(row.get("notes", []) or [])[:8],
            }
        )
    return rows


def _control_kinds(trace: dict) -> list[str]:
    kinds = []
    for row in list(((trace.get("action", {}) or {}).get("control_items", [])) or []):
        meta = dict((row or {}).get("anchor_meta", {}) or {})
        kind = str(meta.get("control_kind", "") or "")
        if kind:
            kinds.append(kind)
    return kinds


def _audio_phrase_for_tick(tick_offset: int) -> dict:
    # APV21ObservatoryApp increments phrase index after each demo-media tick.
    # Warm demo history consumes phrase 0 before the first public tick, so the
    # visible tick uses phrase 1. This is only provenance for the experiment
    # report; AP still receives the WAV through the normal sensor path.
    return generated_demo_audio_info(phrase_index=tick_offset + 1)


def run_p1j11_continuous_multimodal_joint_loop(
    *,
    output_dir: str | Path | None = None,
    tick_count: int = 20,
) -> dict:
    """
    Run one continuous AP runtime through visual, audio, and readback evidence.

    Unlike P1-J-10, this experiment does not split vision/audio/readback into
    separate runtimes. The evidence is extracted from the same moving state pool
    so a pass means the signals coexisted in one continuous cognition stream.
    """

    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("p1j11_continuous_multimodal_joint_loop")
    root.mkdir(parents=True, exist_ok=True)

    app = APV21ObservatoryApp(warm_demo_memory=True)
    tick_rows: list[dict] = []
    policies: set[str] = set()
    phrase_set: set[str] = set()
    selected_parallel_ticks = 0
    recent_control_ticks = 0
    recall_selected_ticks = 0
    gaze_score_component_ticks = 0
    reconstruction_paths: list[str] = []

    original_audio_info = generated_demo_audio_info(phrase_index=1)
    original_audio_path = root / "original_demo_phrase_tick1.wav"
    original_audio_path.write_bytes(bytes(original_audio_info.get("wav_bytes", b"") or b""))

    for idx in range(max(1, int(tick_count))):
        phrase_info = _audio_phrase_for_tick(idx)
        phrase = str(phrase_info.get("phrase", "") or "")
        if phrase:
            phrase_set.add(phrase)
        response = app.run_tick(text=f"p1j11 joint cognition tick {idx}", use_demo_media=True, inline_assets=True)
        trace = dict(response.get("trace", {}) or {})
        model = dict(response.get("render_model", {}) or {})
        action = dict(trace.get("action", {}) or {})
        selected = _selected_action_ids(trace)
        competition = dict(action.get("competition_trace", {}) or {})
        if competition.get("policy"):
            policies.add(str(competition.get("policy", "") or ""))

        gaze = dict(((model.get("action_panel", {}) or {}).get("visual_gaze", {}) or {}))
        gaze_events = [dict(row) for row in list(gaze.get("events", []) or []) if isinstance(row, dict)]
        gaze_delta = dict((list(app.playback_buffer)[-1].get("gaze_delta", {}) if app.playback_buffer else {}) or {})
        center = list(gaze_delta.get("new_center_norm", []) or [])
        zone = _zone_from_center(center)
        if any(dict(event.get("score_components", {}) or {}) for event in gaze_events):
            gaze_score_component_ticks += 1

        audio_panel = dict(model.get("audio_panel", {}) or {})
        playback_source = dict((audio_panel.get("playback", {}) or {}).get("source", {}) or {})
        audio_diag = dict(audio_panel.get("reconstruction_diagnostics", {}) or {})
        reconstructed_audio = _decode_data_url(str(playback_source.get("data_url", "") or ""))
        reconstructed_path = ""
        if idx in {0, max(0, int(tick_count) // 2), max(0, int(tick_count) - 1)} and reconstructed_audio:
            target = root / f"state_pool_reconstructed_inner_audio_tick_{idx + 1:02d}.wav"
            target.write_bytes(reconstructed_audio)
            reconstructed_path = str(target)
            reconstruction_paths.append(reconstructed_path)

        focus_trace = dict(((trace.get("slow_system", {}) or {}).get("focus_continuation", {}) or {}))
        readback = dict(focus_trace.get("recent_thought_readback", {}) or {})
        control_kinds = _control_kinds(trace)
        has_readback_control = "recent_thought_readback" in control_kinds
        if has_readback_control:
            recent_control_ticks += 1
        if any(action_id in selected for action_id in {"action::recall_recent_context", "action::replay_recent_context"}):
            recall_selected_ticks += 1
        if (
            any(action_id in selected for action_id in {"action::move_gaze_to", "action::zoom_visual_focus", "action::hold_gaze"})
            and any(action_id in selected for action_id in {"action::slide_audio_band", "action::hold_audio_band"})
            and any(action_id in selected for action_id in {"action::recall_recent_context", "action::replay_recent_context"})
        ):
            selected_parallel_ticks += 1

        tick_rows.append(
            {
                "tick_index": trace.get("tick_index"),
                "input_phrase": phrase,
                "gaze_zone": zone,
                "gaze_center_norm": center,
                "gaze_events": [
                    {
                        "action_id": str(event.get("action_id", "") or ""),
                        "target": str(event.get("target", "") or ""),
                        "reason": str(event.get("reason", "") or ""),
                        "score_components": dict(event.get("score_components", {}) or {}),
                    }
                    for event in gaze_events[:3]
                ],
                "selected_actions": selected,
                "recent_context_candidates": _candidate_rows(
                    trace,
                    {"action::recall_recent_context", "action::replay_recent_context"},
                ),
                "readback": {
                    "available": bool(readback.get("available", False)),
                    "strength": float(readback.get("strength", 0.0) or 0.0),
                    "drift_score": float(readback.get("drift_score", 0.0) or 0.0),
                    "branch_end_score": float(readback.get("branch_end_score", 0.0) or 0.0),
                    "labels": list(readback.get("labels", []) or [])[:8],
                    "control_written": has_readback_control,
                },
                "audio": {
                    "generator": str(phrase_info.get("generator", "") or ""),
                    "playback_role": str(playback_source.get("role", "") or ""),
                    "asset_shortcut_used": bool(audio_diag.get("asset_shortcut_used", True)),
                    "waveform_payload_points": int(audio_diag.get("waveform_payload_points", 0) or 0),
                    "waveform_coverage_ratio": float(audio_diag.get("waveform_coverage_ratio", 0.0) or 0.0),
                    "intelligibility_risk": str(audio_diag.get("intelligibility_risk", "") or ""),
                    "reconstructed_wav_path": reconstructed_path,
                },
            }
        )

    zones = sorted({row["gaze_zone"] for row in tick_rows if row["gaze_zone"] != "unknown"})
    pass_conditions = {
        "single_runtime_continuous_ticks": len(tick_rows) >= 16,
        "visual_left_middle_right": {"left", "middle", "right"} <= set(zones),
        "gaze_score_components_present": gaze_score_component_ticks >= 1,
        "no_global_topn": "one_winner_per_conflict_domain_independent_threshold_no_global_topn_clip" in policies,
        "parallel_visual_audio_memory_tick": selected_parallel_ticks >= 1,
        "multiple_chinese_phrases": len(phrase_set) >= 3,
        "audio_not_asset_shortcut": all(not bool((row.get("audio", {}) or {}).get("asset_shortcut_used", True)) for row in tick_rows),
        "audio_state_pool_synthesis": all(str((row.get("audio", {}) or {}).get("playback_role", "") or "") == "state_pool_synthesis" for row in tick_rows),
        "readback_available_in_stream": any(bool((row.get("readback", {}) or {}).get("available", False)) for row in tick_rows),
        "recent_context_selected": recall_selected_ticks >= 1,
        "readback_control_written": recent_control_ticks >= 1,
        "audio_evidence_saved": original_audio_path.exists() and bool(reconstruction_paths),
    }
    payload = {
        "schema_id": "p1j11_continuous_multimodal_joint_loop/v1",
        "output_dir": str(root),
        "tick_count": len(tick_rows),
        "humanlike_window_ticks": "16-20",
        "policies": sorted(policies),
        "zones": zones,
        "phrases": sorted(phrase_set),
        "original_audio_path": str(original_audio_path),
        "reconstructed_audio_paths": reconstruction_paths,
        "selected_parallel_ticks": int(selected_parallel_ticks),
        "recent_control_ticks": int(recent_control_ticks),
        "recent_context_selected_ticks": int(recall_selected_ticks),
        "tick_rows": tick_rows,
        "pass_conditions": pass_conditions,
    }
    (root / "p1j11_continuous_multimodal_joint_loop_latest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return payload


if __name__ == "__main__":
    result = run_p1j11_continuous_multimodal_joint_loop()
    print(json.dumps(result["pass_conditions"], ensure_ascii=False, indent=2))
