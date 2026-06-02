from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from dataclasses import replace

from config.defaults import RuntimeConfig
from core.runtime.engine import APV21Runtime
from observatory.server import APV21ObservatoryApp, create_observatory_server


def test_observatory_server_exposes_state_pool_render_model_without_asset_playback(tmp_path) -> None:
    runtime = APV21Runtime(
        config=replace(
            RuntimeConfig(),
            multimodal_assets=replace(RuntimeConfig().multimodal_assets, asset_root_dir=str(tmp_path / "assets")),
        )
    )
    app = APV21ObservatoryApp(runtime=runtime, warm_demo_memory=True)
    server = create_observatory_server(host="127.0.0.1", port=0, app=app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        health = _get_json(f"{base_url}/api/health")
        assert health["schema_id"] == "apv21_observatory_health/v1"
        assert health["asset_layer_enabled"] is False
        assert health["inner_playback_source"] == "state_pool_numeric_channels"

        html = _get_text(f"{base_url}/")
        assert "visionCanvas" in html
        assert "/api/inner-world/render-model" in html

        model = _get_json(f"{base_url}/api/inner-world/render-model")
        assert model["schema_id"] == "apv21_inner_world_render_model/v1"
        assert model["vision_panel"]["objects"]
        assert model["audio_panel"]["spectrum_bands"]

        posted = _post_json(f"{base_url}/api/tick", {"text": "server tick", "use_demo_media": True})
        assert posted["schema_id"] == "apv21_observatory_tick_response/v1"
        assert posted["render_model"]["tick_index"] is not None
        detail_panel = posted["render_model"]["detail_panel"]
        assert detail_panel["schema_id"] == "apv21_observatory_detail_panel/v1"
        assert {"fast_bn", "slow_bn_prime", "fast_cn", "slow_cn_prime"} <= set(detail_panel["memory_layers"])
        assert "focus_summary" in detail_panel
        assert detail_panel["focus_summary"]["resolution_summary"]["policy"] == "continuous_foveated_object_payload_resolution"
        layer_stack = posted["render_model"]["layer_stack"]
        assert {row["role"] for row in layer_stack["vision"]} >= {
            "current_input",
            "recalled_memory",
            "cstar_prediction",
            "focus_precision",
        }
        assert {row["role"] for row in layer_stack["audio"]} >= {
            "current_input",
            "recalled_memory",
            "cstar_prediction",
            "focus_band",
        }
        audio_panel = posted["render_model"]["audio_panel"]
        assert audio_panel["playback"]["enabled"] is True
        assert audio_panel["playback"]["source"]["playable"] is True
        assert audio_panel["playback"]["duration_ms"] > 0
        assert audio_panel["waveform_source"] == "state_pool_numeric_synthesis"
        assert audio_panel["spectrum_source"] == "state_pool_numeric_channels"
        assert audio_panel["playback"]["source"]["role"] == "state_pool_synthesis"
        assert audio_panel["playback"]["source"]["asset_id"] == ""
        assert audio_panel["playback"]["source"]["data_url"].startswith("data:audio/wav;base64,")
        assert "audio.focus.waveform_slice" in audio_panel["playback"]["source"]["numeric_channels_used"]
        assert "audio.focus.waveform_slice" in audio_panel["focus_payload_channels"]
        assert audio_panel["playback"]["decoded_for_preview"] is False
        assert len(audio_panel["waveform_preview"]) >= 32
        assert audio_panel["focus_band_overlay"]["visible"] is True
        assert audio_panel["focus_band_overlay"]["center_hz"] > 0
        assert audio_panel["focus_band_overlay"]["precision"] > 0
        assert any(row["focus_gain"] > 0 for row in audio_panel["spectrum_bands"])

        vision_panel = posted["render_model"]["vision_panel"]
        assert vision_panel["reconstruction_source"] == "state_pool_numeric_channels"
        assert vision_panel["asset_shortcut_used"] is False
        assert vision_panel["field"]["payloads"]["vision.field.color_grid"]["payload_values"]
        focus_overlay = vision_panel["focus_overlay"]
        assert focus_overlay["visible"] is True
        assert len(focus_overlay["center_norm"]) == 2
        assert all(0.0 <= float(value) <= 1.0 for value in focus_overlay["center_norm"])
        assert focus_overlay["precision_grid"]["payload_values"]
        assert focus_overlay["clarity"]["near_focus"] >= focus_overlay["clarity"]["far_periphery"]
        assert focus_overlay["object_focus"]
        assert focus_overlay["resolution_summary"]["max_color_cells"] >= focus_overlay["resolution_summary"]["min_color_cells"]
        assert focus_overlay["resolution_summary"]["focus_detail_patch_count"] >= 1
        assert any(row["color_layout_payload"]["payload_values"] for row in vision_panel["objects"])
        assert any(row["focus_detail_patch_payload"]["payload_values"] for row in vision_panel["objects"])
        assert any(row.get("sampling_focus") or row.get("focus_precision", 0.0) > 0.0 for row in vision_panel["objects"])
        assert any(row.get("variable_resolution", {}).get("color_grid_shape") for row in vision_panel["objects"])
        timeline = posted["render_model"]["attention_timeline"]
        assert 1 <= len(timeline) <= 10
        assert len(timeline[-1]["gaze_center_norm"]) == 2
        assert timeline[-1]["resolution"]["policy"] == "continuous_foveated_object_payload_resolution"
        assert timeline[-1]["resolution"]["focus_detail_patch_count"] >= 1
        assert timeline[-1]["gaze_action"]["schema_id"] == "apv21_timeline_gaze_action/v1"
        for idx in range(11):
            _post_json(f"{base_url}/api/tick", {"text": f"timeline tick {idx}", "use_demo_media": True})
        latest = _get_json(f"{base_url}/api/inner-world/render-model")
        assert len(latest["attention_timeline"]) == 10
        assert vision_panel["image_sources"] == []
        assert posted["render_model"]["audio_panel"]["audio_sources"] == []

        feedback = _post_json(
            f"{base_url}/api/feedback",
            {"reward": 0.25, "punishment": 0.45, "correctness": 0.1, "confidence": 0.8, "source": "test_api"},
        )
        assert feedback["schema_id"] == "external_feedback_queue_trace/v1"
        assert feedback["queued"] is True
        after_feedback = _post_json(f"{base_url}/api/tick", {"text": "feedback tick", "use_demo_media": False})
        feedback_trace = after_feedback["trace"]["action_feedback"]
        assert feedback_trace["applied"] is True
        assert any(item["sa_label"] == "signal::punishment" for item in feedback_trace["feedback_items"])

        missing = _open_expect_error(f"{base_url}/api/assets/..%2Fsecret")
        assert missing.code == 400
        disabled = _open_expect_error(f"{base_url}/api/assets/asset-000001-disabled")
        assert disabled.code == 404
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


def _get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=8) as response:
        return json.loads(response.read().decode("utf-8"))


def _get_text(url: str) -> str:
    with urllib.request.urlopen(url, timeout=8) as response:
        return response.read().decode("utf-8")


def _get_bytes(url: str, *, headers: dict | None = None) -> dict:
    request = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(request, timeout=8) as response:
        return {
            "status": int(response.status),
            "content_type": str(response.headers.get("content-type", "")),
            "content_range": str(response.headers.get("content-range", "")),
            "body": response.read(),
        }


def _post_json(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, method="POST", headers={"content-type": "application/json"})
    with urllib.request.urlopen(request, timeout=8) as response:
        return json.loads(response.read().decode("utf-8"))


def _open_expect_error(url: str) -> urllib.error.HTTPError:
    try:
        urllib.request.urlopen(url, timeout=8)
    except urllib.error.HTTPError as exc:
        return exc
    raise AssertionError("expected HTTPError")
