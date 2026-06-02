from __future__ import annotations

import json
from pathlib import Path

from observatory.server import APV21ObservatoryApp


def run_p1j14_observatory_echo_layer(*, output_dir: str | Path | None = None) -> dict:
    """
    Validate that short-term echo becomes an observatory layer.

    The experiment uses the same APV21ObservatoryApp path as the localhost UI:
    AP receives real text/demo image/demo audio in one tick, then an empty tick.
    The second tick should show decayed sensory residue as a read-only echo
    layer. The observatory must still synthesize audio from state-pool numeric
    payloads and expose no raw image/audio asset shortcuts.
    """

    out = Path(output_dir or Path("experiments") / "p1j14_observatory_echo_layer")
    out.mkdir(parents=True, exist_ok=True)
    app = APV21ObservatoryApp(warm_demo_memory=True)
    app.run_tick(text="echo source tick", use_demo_media=True, inline_assets=True)
    response = app.run_tick(text="", use_demo_media=False, inline_assets=True)
    model = dict(response.get("render_model", {}) or {})
    reconstruction = dict(response.get("reconstruction", {}) or {})
    vision_panel = dict(model.get("vision_panel", {}) or {})
    audio_panel = dict(model.get("audio_panel", {}) or {})
    detail_panel = dict(model.get("detail_panel", {}) or {})
    layer_stack = dict(model.get("layer_stack", {}) or {})
    echo_detail = dict(detail_panel.get("short_term_echo", {}) or {})
    vision_layers = list(layer_stack.get("vision", []) or [])
    audio_layers = list(layer_stack.get("audio", []) or [])
    echo_objects = [row for row in list(vision_panel.get("objects", []) or []) if row.get("layer_type") == "echo"]
    echo_events = [row for row in list(audio_panel.get("event_sources", []) or []) if row.get("layer_type") == "echo"]
    audio_mix_rows = list(((audio_panel.get("audio_mix", {}) or {}).get("event_mix_weights", [])) or [])
    echo_mix_rows = [row for row in audio_mix_rows if str(row.get("source", "") or "") == "short_term_echo"]
    pass_conditions = {
        "short_term_echo_detail_visible": bool(echo_detail.get("applied", False)) and int(echo_detail.get("echo_count", 0) or 0) > 0,
        "vision_echo_layer_visible": any(row.get("role") == "short_term_echo" and row.get("visible") is True for row in vision_layers),
        "audio_echo_layer_visible": any(row.get("role") == "short_term_echo" and row.get("visible") is True for row in audio_layers),
        "vision_echo_object_rendered": bool(echo_objects)
        and all(row.get("reconstruction_basis") == "short_term_echo_state_pool_numeric_payload" for row in echo_objects),
        "audio_echo_event_rendered": bool(echo_events),
        "audio_echo_mixed_by_energy": bool(echo_mix_rows)
        and bool((audio_panel.get("audio_mix", {}) or {}).get("energy_weighted_loudness", False)),
        "not_new_external_marked": any(
            bool(row.get("not_new_external_input", False))
            for row in list(echo_detail.get("items_preview", []) or [])
        ),
        "no_visual_asset_shortcut": vision_panel.get("asset_shortcut_used") is False and vision_panel.get("image_sources", []) == [],
        "no_audio_asset_shortcut": audio_panel.get("asset_shortcut_used") is False and audio_panel.get("audio_sources", []) == [],
        "audio_still_state_pool_synthesis": (audio_panel.get("playback", {}) or {}).get("source", {}).get("role") == "state_pool_synthesis",
    }
    result = {
        "schema_id": "p1j14_observatory_echo_layer_result/v1",
        "tick_index": model.get("tick_index"),
        "pass_conditions": pass_conditions,
        "summary": {
            "vision_echo_object_count": len(echo_objects),
            "audio_echo_event_count": len(echo_events),
            "echo_source_counts": dict(echo_detail.get("source_counts", {}) or {}),
            "echo_mix_rows": echo_mix_rows[:4],
            "audio_playback_role": (audio_panel.get("playback", {}) or {}).get("source", {}).get("role", ""),
            "inner_world_echo_schema": ((reconstruction.get("inner_world", {}) or {}).get("short_term_echo", {}) or {}).get("schema_id", ""),
        },
        "render_model": model,
    }
    latest = out / "p1j14_observatory_echo_layer_latest.json"
    latest.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_p1j14_observatory_echo_layer(), ensure_ascii=False, indent=2))
