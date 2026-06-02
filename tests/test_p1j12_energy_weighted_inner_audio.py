from __future__ import annotations

from experiments.p1j12_energy_weighted_inner_audio import run_p1j12_energy_weighted_inner_audio
from observatory.render_model import build_inner_world_render_model


def test_p1j12_inner_audio_uses_energy_weighted_state_pool_mix(tmp_path) -> None:
    result = run_p1j12_energy_weighted_inner_audio(output_dir=tmp_path / "p1j12")
    passes = result["pass_conditions"]

    assert passes["state_pool_synthesis"] is True
    assert passes["no_asset_shortcut"] is True
    assert passes["energy_weighted_loudness"] is True
    assert passes["mixed_event_count_present"] is True
    assert passes["mix_weights_normalized"] is True
    assert passes["dominant_weight_matches_energy"] is True
    assert passes["waveform_payload_preserved"] is True
    assert passes["audio_files_saved"] is True

    diagnostics = result["diagnostics"]
    assert diagnostics["asset_shortcut_used"] is False
    assert diagnostics["energy_weighted_loudness"] is True
    assert diagnostics["event_mix_weights"]
    assert all(row.get("mix_event_key") for row in diagnostics["event_mix_weights"])
    assert len({row["mix_event_key"] for row in diagnostics["event_mix_weights"]}) == len(diagnostics["event_mix_weights"])
    assert result["playback_source"]["asset_id"] == ""
    assert "audio.focus.waveform_slice" in result["playback_source"]["numeric_channels_used"]
    assert passes["mix_event_keys_unique"] is True


def test_p1j12_louder_event_gets_higher_mix_weight_without_text_shortcut() -> None:
    payload = {
        "inner_world": {
            "inner_audio_reconstruction": {
                "schema_id": "inner_audio_reconstruction/v2",
                "preview": {"preview_duration_ms": 600.0, "sample_rate": 16000, "raw_preview_payload": False},
                "focus": {"payloads": {"audio.focus.waveform_slice": {"payload_values": [0.0, 0.1, -0.1]}}},
                "events": [
                    {
                        "source": "real_input",
                        "event_id": "audio_event::quiet",
                        "opacity": 0.2,
                        "feature_summary": {"rms": 0.02, "onset_strength": 0.0, "sample_rate": 16000},
                        "waveform_payload": {
                            "payload_values": [0.0, 0.08, -0.08, 0.03],
                            "sampling_precision": 0.6,
                        },
                    },
                    {
                        "source": "cstar_prediction",
                        "event_id": "audio_event::loud_prediction",
                        "opacity": 0.8,
                        "virtual_energy": 1.4,
                        "feature_summary": {"rms": 0.18, "onset_strength": 0.05, "sample_rate": 16000},
                        "waveform_payload": {
                            "payload_values": [0.0, 0.42, -0.42, 0.18],
                            "sampling_precision": 0.7,
                        },
                    },
                ],
                "layers": [{"layer_type": "real"}, {"layer_type": "predicted"}],
            }
        },
        "tick_index": 0,
    }

    model = build_inner_world_render_model(payload, inline_assets=True)
    audio_panel = model["audio_panel"]
    weights = audio_panel["audio_mix"]["event_mix_weights"]
    by_id = {row["event_id"]: row for row in weights}

    assert audio_panel["playback"]["source"]["role"] == "state_pool_synthesis"
    assert audio_panel["playback"]["source"]["asset_id"] == ""
    assert audio_panel["reconstruction_diagnostics"]["energy_weighted_loudness"] is True
    assert by_id["audio_event::loud_prediction"]["weight"] > by_id["audio_event::quiet"]["weight"]
    assert audio_panel["reconstruction_diagnostics"]["dominant_event_id"] == "audio_event::loud_prediction"
    assert audio_panel["reconstruction_diagnostics"]["dominant_mix_event_key"].endswith("audio_event::loud_prediction")
