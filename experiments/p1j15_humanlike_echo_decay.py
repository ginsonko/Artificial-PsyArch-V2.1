from __future__ import annotations

import json
from pathlib import Path

from observatory.server import APV21ObservatoryApp
from observatory.reconstruct import reconstruct_tick_observatory
from observatory.render_model import build_inner_world_render_model


def _echo_rows(trace: dict) -> list[dict]:
    return [dict(row) for row in list((trace.get("short_term_echo", {}) or {}).get("items", []) or []) if isinstance(row, dict)]


def _copy_rows(rows: list[dict], modality: str) -> list[dict]:
    found = []
    for row in rows:
        label = str(row.get("sa_label", "") or "")
        meta = dict(row.get("anchor_meta", {}) or {}) if isinstance(row.get("anchor_meta", {}), dict) else {}
        if label.startswith("echo::"):
            continue
        if str(meta.get("echo_modality", "") or "") != modality:
            continue
        found.append(row)
    return found


def _energy_sum(rows: list[dict]) -> float:
    return round(sum(max(0.0, float(row.get("real_energy", 0.0) or 0.0)) for row in rows), 4)


def run_p1j15_humanlike_echo_decay(*, output_dir: str | Path | None = None) -> dict:
    """
    Measure modality-specific echo decay over a 30-tick blank window.

    AP receives one multimodal tick, then blank ticks. Visual residue should be
    short-lived to avoid afterimage drag; auditory residue can last longer but
    must fade, matching the humanlike difference between iconic and echoic
    sensory memory.
    """

    out = Path(output_dir or Path("experiments") / "p1j15_humanlike_echo_decay")
    out.mkdir(parents=True, exist_ok=True)
    app = APV21ObservatoryApp(warm_demo_memory=True)
    app.run_tick(text="humanlike echo source", use_demo_media=True, inline_assets=True)
    tick_rows = []
    for blank_idx in range(1, 31):
        # Use the runtime directly for true blank ticks. APV21ObservatoryApp.run_tick
        # fills empty text with a preview phrase for UI convenience, which would
        # create new sensory input and keep refreshing the echo buffer.
        trace = app.runtime.process_multimodal_tick("", trace_mode="debug")
        reconstruction = reconstruct_tick_observatory(
            trace,
            snapshot_lookup=app.runtime.memory.snapshot_by_id,
            successor_lookup=app.runtime.memory.successor_links,
        )
        model = build_inner_world_render_model(reconstruction, inline_assets=True)
        rows = _echo_rows(trace)
        vision_rows = _copy_rows(rows, "vision")
        audio_rows = _copy_rows(rows, "audio")
        text_rows = _copy_rows(rows, "text")
        thought_rows = _copy_rows(rows, "thought")
        tick_rows.append(
            {
                "blank_tick": blank_idx,
                "runtime_tick_index": trace.get("tick_index"),
                "vision_energy": _energy_sum(vision_rows),
                "audio_energy": _energy_sum(audio_rows),
                "text_energy": _energy_sum(text_rows),
                "thought_energy": _energy_sum(thought_rows),
                "vision_count": len(vision_rows),
                "audio_count": len(audio_rows),
                "text_count": len(text_rows),
                "thought_count": len(thought_rows),
                "vision_echo_layer_visible": any(
                    row.get("role") == "short_term_echo" and row.get("visible") is True
                    for row in list(((model.get("layer_stack", {}) or {}).get("vision", [])) or [])
                ),
                "audio_echo_layer_visible": any(
                    row.get("role") == "short_term_echo" and row.get("visible") is True
                    for row in list(((model.get("layer_stack", {}) or {}).get("audio", [])) or [])
                ),
                "lifespan_policy": dict((trace.get("short_term_echo", {}) or {}).get("lifespan_policy", {}) or {}),
                "echo_preview": list((trace.get("short_term_echo", {}) or {}).get("items_preview", []) or [])[:6],
            }
        )
    vision_curve = [row["vision_energy"] for row in tick_rows]
    audio_curve = [row["audio_energy"] for row in tick_rows]
    pass_conditions = {
        "vision_echo_initially_present": vision_curve[0] > 0.0,
        "vision_echo_gone_after_5_ticks": all(value <= 0.0 for value in vision_curve[5:]),
        "vision_echo_layer_not_dragging_after_5_ticks": not any(row["vision_echo_layer_visible"] for row in tick_rows[5:]),
        "audio_echo_initially_present": audio_curve[0] > 0.0,
        "audio_echo_persists_past_visual_window": any(value > 0.0 for value in audio_curve[5:12]),
        "audio_echo_fades_over_time": audio_curve[0] > max(audio_curve[10:20] or [0.0]),
        "audio_echo_eventually_gone": all(value <= 0.0 for value in audio_curve[24:]),
        "policy_exposes_modality_lifetimes": bool(tick_rows[0]["lifespan_policy"].get("vision"))
        and bool(tick_rows[0]["lifespan_policy"].get("audio")),
        "not_new_external_marked": all(
            bool(row.get("not_new_external_input", False))
            for tick in tick_rows[:4]
            for row in tick["echo_preview"]
            if row.get("echo_modality") in {"vision", "audio", "text", "thought"}
        ),
    }
    result = {
        "schema_id": "p1j15_humanlike_echo_decay_result/v1",
        "pass_conditions": pass_conditions,
        "curves": {
            "vision_energy": vision_curve,
            "audio_energy": audio_curve,
            "text_energy": [row["text_energy"] for row in tick_rows],
            "thought_energy": [row["thought_energy"] for row in tick_rows],
        },
        "tick_rows": tick_rows,
        "meaning": "visual echo uses short iconic-like decay while audio echo keeps longer echoic-like residue without visual drag",
    }
    (out / "p1j15_humanlike_echo_decay_latest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_p1j15_humanlike_echo_decay(), ensure_ascii=False, indent=2))
