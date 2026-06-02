from __future__ import annotations

import json
import threading
import urllib.request

from observatory.server import APV21ObservatoryApp, create_observatory_server


def test_observatory_playback_buffer_keeps_multitick_numeric_render_frames() -> None:
    app = APV21ObservatoryApp(warm_demo_memory=True)
    server = create_observatory_server(host="127.0.0.1", port=0, app=app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        first = _get_json(f"{base_url}/api/inner-world/playback-buffer")
        assert first["schema_id"] == "apv21_observatory_playback_buffer/v1"
        assert first["cognition_feedback"] == "none"
        assert first["frame_interval_ms"] == 100
        assert first["frame_count"] >= 1

        first_latest_tick = first["latest_tick_index"]
        second = _get_json(f"{base_url}/api/inner-world/playback-buffer")
        assert second["latest_tick_index"] == first_latest_tick
        assert second["frame_count"] == first["frame_count"]

        for idx in range(6):
            _post_json(f"{base_url}/api/tick", {"text": f"playback tick {idx}", "use_demo_media": True})

        buffer_payload = _get_json(f"{base_url}/api/inner-world/playback-buffer")
        assert buffer_payload["schema_id"] == "apv21_observatory_playback_buffer/v1"
        assert buffer_payload["source"] == "observatory_render_model_buffer"
        assert buffer_payload["frame_count"] >= 6
        assert buffer_payload["frame_count"] <= buffer_payload["max_frames"] == 16
        assert buffer_payload["inspect_interval_options_ms"] == [100, 250, 500]

        frames = buffer_payload["frames"]
        assert [row["schema_id"] for row in frames[-3:]] == ["apv21_observatory_playback_frame/v1"] * 3
        assert [row["frame_seq"] for row in frames] == sorted(row["frame_seq"] for row in frames)
        latest_tick = frames[-1]["tick_index"]
        assert buffer_payload["latest_tick_index"] == latest_tick

        frame = frames[-1]
        model = frame["render_model"]
        assert model["schema_id"] == "apv21_inner_world_render_model/v1"
        assert model["vision_panel"]["reconstruction_source"] == "state_pool_numeric_channels"
        assert model["vision_panel"]["image_sources"] == []
        assert model["audio_panel"]["audio_sources"] == []
        assert model["audio_panel"]["playback"]["source"]["role"] == "state_pool_synthesis"
        assert model["audio_panel"]["playback"]["source"]["asset_id"] == ""
        assert model["audio_panel"]["playback"]["source"]["data_url"].startswith("data:audio/wav;base64,")
        assert "action_panel" in model

        gaze_delta = frame["gaze_delta"]
        assert gaze_delta["schema_id"] == "apv21_playback_gaze_delta/v1"
        assert "action_id" in gaze_delta
        assert "target" in gaze_delta
        assert "reason" in gaze_delta
        if gaze_delta["selected"] and gaze_delta["old_center_norm"] and gaze_delta["new_center_norm"]:
            assert len(gaze_delta["delta_norm"]) == 2
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


def test_observatory_shell_exposes_playback_controls() -> None:
    html = _local_shell_html()
    assert "Tick Playback" in html
    assert "capture8" in html
    assert "playPause" in html
    assert "frameStrip" in html
    assert "/api/inner-world/playback-buffer" in html
    assert "playCurrentFrameAudio" in html


def _local_shell_html() -> str:
    from observatory.render_model import render_observatory_shell_html

    return render_observatory_shell_html()


def _get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=8) as response:
        return json.loads(response.read().decode("utf-8"))


def _post_json(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, method="POST", headers={"content-type": "application/json"})
    with urllib.request.urlopen(request, timeout=8) as response:
        return json.loads(response.read().decode("utf-8"))
