from __future__ import annotations

import base64
import json
from pathlib import Path

from core.runtime.engine import APV21Runtime
from observatory.reconstruct import reconstruct_tick_observatory
from observatory.render_model import build_inner_world_render_model
from observatory.server import generated_demo_audio_info


def _decode_data_url(data_url: str) -> bytes:
    marker = "base64,"
    if marker not in str(data_url or ""):
        return b""
    return base64.b64decode(str(data_url).split(marker, 1)[1])


def run_p1j12_energy_weighted_inner_audio(*, output_dir: str | Path | None = None) -> dict:
    """
    Validate that inner audio is mixed from state-pool numeric events by energy.

    The original WAV is saved only for human A/B comparison. AP's playback source
    remains a synthesized WAV from numeric reconstruction payloads.
    """

    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("p1j12_energy_weighted_inner_audio")
    root.mkdir(parents=True, exist_ok=True)

    runtime = APV21Runtime()
    phrase_infos = [generated_demo_audio_info(phrase_index=idx) for idx in range(3)]
    original_paths = []
    render_models = []
    traces = []
    for idx, info in enumerate(phrase_infos):
        wav_bytes = bytes(info.get("wav_bytes", b"") or b"")
        original_path = root / f"original_phrase_{idx + 1:02d}.wav"
        original_path.write_bytes(wav_bytes)
        original_paths.append(str(original_path))
        trace = runtime.process_multimodal_tick(f"p1j12 audio phrase {idx}", audio_bytes=wav_bytes, trace_mode="debug")
        traces.append(trace)
        reconstruction = reconstruct_tick_observatory(
            trace,
            snapshot_lookup=runtime.memory.snapshot_by_id,
            successor_lookup=runtime.memory.successor_links,
        )
        render_models.append(build_inner_world_render_model(reconstruction, inline_assets=True))

    latest_model = render_models[-1]
    audio_panel = dict(latest_model.get("audio_panel", {}) or {})
    playback = dict(audio_panel.get("playback", {}) or {})
    source = dict(playback.get("source", {}) or {})
    diagnostics = dict(audio_panel.get("reconstruction_diagnostics", {}) or {})
    mix = dict(audio_panel.get("audio_mix", {}) or {})
    reconstructed_audio = _decode_data_url(str(source.get("data_url", "") or ""))
    reconstructed_path = root / "state_pool_energy_weighted_inner_audio.wav"
    reconstructed_path.write_bytes(reconstructed_audio)
    rows = list(mix.get("event_mix_weights", []) or [])
    weights = [float(row.get("weight", 0.0) or 0.0) for row in rows]
    raw_energy = [float(row.get("raw_energy", 0.0) or 0.0) for row in rows]
    mix_event_keys = [str(row.get("mix_event_key", "") or "") for row in rows]

    payload = {
        "schema_id": "p1j12_energy_weighted_inner_audio/v1",
        "output_dir": str(root),
        "phrases": [str(info.get("phrase", "") or "") for info in phrase_infos],
        "generators": [str(info.get("generator", "") or "") for info in phrase_infos],
        "original_audio_paths": original_paths,
        "reconstructed_audio_path": str(reconstructed_path),
        "playback_source": {
            "role": str(source.get("role", "") or ""),
            "asset_id": str(source.get("asset_id", "") or ""),
            "numeric_channels_used": list(source.get("numeric_channels_used", []) or []),
            "energy_weighted_loudness": bool(source.get("energy_weighted_loudness", False)),
            "mixed_event_count": int(source.get("mixed_event_count", 0) or 0),
        },
        "diagnostics": diagnostics,
        "audio_mix": mix,
        "pass_conditions": {
            "state_pool_synthesis": str(source.get("role", "") or "") == "state_pool_synthesis",
            "no_asset_shortcut": str(source.get("asset_id", "") or "") == "" and diagnostics.get("asset_shortcut_used") is False,
            "energy_weighted_loudness": diagnostics.get("energy_weighted_loudness") is True,
            "mixed_event_count_present": int(diagnostics.get("mixed_event_count", 0) or 0) >= 1,
            "mix_weights_normalized": abs(sum(weights) - 1.0) <= 0.03 if weights else False,
            "dominant_weight_matches_energy": bool(weights and raw_energy and weights[raw_energy.index(max(raw_energy))] == max(weights)),
            "mix_event_keys_unique": bool(mix_event_keys and all(mix_event_keys) and len(set(mix_event_keys)) == len(mix_event_keys)),
            "waveform_payload_preserved": int(diagnostics.get("waveform_payload_points", 0) or 0) >= 8192,
            "audio_files_saved": reconstructed_path.exists() and reconstructed_path.stat().st_size > 1024 and all(Path(path).exists() for path in original_paths),
        },
    }
    (root / "p1j12_energy_weighted_inner_audio_latest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return payload


if __name__ == "__main__":
    result = run_p1j12_energy_weighted_inner_audio()
    print(json.dumps(result["pass_conditions"], ensure_ascii=False, indent=2))
