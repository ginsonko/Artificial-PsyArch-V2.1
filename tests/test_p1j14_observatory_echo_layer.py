from __future__ import annotations

from experiments.p1j14_observatory_echo_layer import run_p1j14_observatory_echo_layer


def test_observatory_exposes_short_term_echo_layer_without_asset_shortcut(tmp_path) -> None:
    result = run_p1j14_observatory_echo_layer(output_dir=tmp_path / "p1j14")
    passes = result["pass_conditions"]

    assert passes["short_term_echo_detail_visible"] is True
    assert passes["vision_echo_layer_visible"] is True
    assert passes["audio_echo_layer_visible"] is True
    assert passes["vision_echo_object_rendered"] is True
    assert passes["audio_echo_event_rendered"] is True
    assert passes["audio_echo_mixed_by_energy"] is True
    assert passes["not_new_external_marked"] is True
    assert passes["no_visual_asset_shortcut"] is True
    assert passes["no_audio_asset_shortcut"] is True
    assert passes["audio_still_state_pool_synthesis"] is True

    model = result["render_model"]
    assert any(row["role"] == "short_term_echo" for row in model["layer_stack"]["vision"])
    assert any(row["role"] == "short_term_echo" for row in model["layer_stack"]["audio"])
    assert any(row["layer_type"] == "echo" for row in model["vision_panel"]["objects"])
    assert any(row["layer_type"] == "echo" for row in model["audio_panel"]["event_sources"])
