from __future__ import annotations

from observatory.server import APV21ObservatoryApp, generated_demo_audio_info, generated_demo_wav, generated_gaze_flow_demo_image
from sensors.audio.numeric_sensor import NativeAudioNumericSensor
from sensors.vision.numeric_sensor import NativeVisionNumericSensor


def test_dynamic_demo_sequence_exposes_left_center_right_motion_evidence() -> None:
    sensor = NativeVisionNumericSensor(max_objects=4)
    xs_by_frame: list[list[float]] = []
    motion_frames = 0

    for idx in range(12):
        image_bytes = generated_gaze_flow_demo_image(frame_index=idx)
        assert image_bytes
        packet = sensor.ingest_image_bytes(
            image_bytes,
            tick_index=idx,
            focus_state={"center_x": 0.5, "center_y": 0.5, "scale": 1.0},
        )
        objects = packet["inner_vision"]["object_reconstruction"]
        xs = [float((row.get("bbox_norm", []) or [0.5])[0]) for row in objects]
        xs_by_frame.append(xs)
        if any(float((row.get("motion_vector", []) or [0.0, 0.0, 0.0])[2]) > 0.04 for row in objects):
            motion_frames += 1

    all_x = [value for xs in xs_by_frame for value in xs]
    assert any(value < 0.35 for value in all_x)
    assert any(0.40 <= value <= 0.62 for value in all_x)
    assert any(value > 0.70 for value in all_x)
    assert motion_frames >= 3


def test_observatory_dynamic_demo_moves_gaze_across_left_center_right_window() -> None:
    app = APV21ObservatoryApp(warm_demo_memory=True)

    for idx in range(12):
        app.run_tick(text=f"p1j9 dynamic attention {idx}", use_demo_media=True, inline_assets=True)

    frames = list(app.playback_buffer)
    xs = []
    policies = set()
    for frame in frames:
        gaze = dict(frame.get("gaze_delta", {}) or {})
        new_center = list(gaze.get("new_center_norm", []) or [])
        if len(new_center) >= 2:
            xs.append(float(new_center[0]))
        competition = dict(((frame.get("render_model", {}) or {}).get("action_panel", {}) or {}).get("competition_trace", {}) or {})
        if competition.get("policy"):
            policies.add(str(competition.get("policy", "") or ""))

    zones = {"left" if x < 0.40 else "right" if x > 0.65 else "middle" for x in xs}
    assert {"left", "middle", "right"} <= zones
    assert "one_winner_per_conflict_domain_independent_threshold_no_global_topn_clip" in policies

    buffer_view = app.playback_buffer_view()
    assert buffer_view["frame_count"] >= 10
    assert any((frame.get("gaze_delta", {}) or {}).get("action_id") == "action::move_gaze_to" for frame in buffer_view["frames"])


def test_demo_audio_uses_speech_like_wav_and_numeric_reconstruction_payloads() -> None:
    info = generated_demo_audio_info(phrase_index=0)
    assert info["phrase"] == "苹果在左边。"
    assert info["generator"] in {"windows_sapi", "speech_like_fallback"}
    audio_bytes = generated_demo_wav(phrase_index=0)
    assert audio_bytes.startswith(b"RIFF")
    packet = NativeAudioNumericSensor().ingest_wav_bytes(audio_bytes, tick_index=0)
    audio = packet["inner_audio"]

    assert audio["preview_asset_ref"]["raw_preview_payload"] is False
    assert audio["preview_asset_ref"]["preview_duration_ms"] >= 250.0
    payloads = audio["focus_reconstruction"]["payloads"]
    assert payloads["audio.focus.waveform_slice"]["payload_values"]
    assert payloads["audio.focus.envelope"]["payload_values"]
    assert payloads["audio.focus.pitch_contour"]["payload_values"]
    diagnostics = audio["feature_summary"]["speech_like_reconstruction"]
    assert diagnostics["policy"] == "state_pool_numeric_payload_not_raw_audio_asset"
    assert diagnostics["waveform_payload_points"] >= 4096
