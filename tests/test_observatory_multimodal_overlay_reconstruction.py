from __future__ import annotations

import wave
from pathlib import Path

from experiments.observatory_multimodal_overlay_reconstruction import (
    export_observatory_multimodal_overlay_source_comparison,
    run_observatory_multimodal_overlay_reconstruction_experiment,
)


def test_yellow_apple_reconstructs_apple_dominant_banana_weak_overlay(tmp_path: Path) -> None:
    payload = run_observatory_multimodal_overlay_reconstruction_experiment(output_dir=tmp_path)
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]
    weights = payload["summary"]["weights"]
    assert weights["apple"] > weights["banana"] > 0.0
    assert weights["apple"] >= 0.58
    assert 0.12 <= weights["banana"] <= 0.42
    assert any("apple" in row["source_text"] for row in payload["bn"])
    assert any("banana" in row["source_text"] for row in payload["bn"])


def test_overlay_outputs_are_state_pool_synthesis_not_asset_replay(tmp_path: Path) -> None:
    payload = run_observatory_multimodal_overlay_reconstruction_experiment(output_dir=tmp_path)
    png = Path(payload["vision"]["png_path"])
    wav = Path(payload["audio"]["wav_path"])
    html = Path(payload["html_path"])

    assert payload["vision"]["asset_shortcut_used"] is False
    assert payload["audio"]["asset_shortcut_used"] is False
    assert payload["vision"]["reconstruction_basis"] == "state_pool_numeric_channels_and_cstar_overlay"
    assert payload["audio"]["reconstruction_basis"] == "state_pool_numeric_channels_and_cstar_overlay"
    assert png.exists() and png.stat().st_size > 256
    assert wav.exists() and wav.stat().st_size > 4000
    assert html.exists() and "data:image/png;base64" in html.read_text(encoding="utf-8")


def test_audio_motif_is_meaningful_and_parseable(tmp_path: Path) -> None:
    payload = run_observatory_multimodal_overlay_reconstruction_experiment(output_dir=tmp_path)
    segments = {row["concept"]: row for row in payload["audio"]["motif_segments"]}
    assert segments["apple"]["pulse_count"] == 2
    assert segments["banana"]["pulse_count"] == 3
    assert segments["apple"]["energy"] > segments["banana"]["energy"] > 0.0

    with wave.open(payload["audio"]["wav_path"], "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getframerate() == 16000
        assert wav.getnframes() >= 12000


def test_overlay_json_exposes_white_box_sources(tmp_path: Path) -> None:
    payload = run_observatory_multimodal_overlay_reconstruction_experiment(output_dir=tmp_path)
    contributions = {row["concept"]: row for row in payload["overlay"]["contributions"]}
    assert contributions["apple"]["source_memory_ids"]
    assert contributions["banana"]["source_memory_ids"]
    assert contributions["apple"]["vision_payloads"]
    assert contributions["banana"]["vision_payloads"]
    assert contributions["apple"]["audio_payloads"]
    assert contributions["banana"]["audio_payloads"]


def test_source_payload_comparison_exports_original_teaching_and_query_views(tmp_path: Path) -> None:
    payload = export_observatory_multimodal_overlay_source_comparison(output_dir=tmp_path)
    assert payload["summary"]["passed"], payload["summary"]
    assert payload["summary"]["source_count"] == 3

    source_ids = {row["id"] for row in payload["sources"]}
    assert source_ids == {"source_apple", "source_banana", "source_yellow_apple_query"}
    for source in payload["sources"]:
        png = Path(source["vision"]["png_path"])
        wav = Path(source["audio"]["wav_path"])
        assert source["vision"]["asset_shortcut_used"] is False
        assert source["audio"]["asset_shortcut_used"] is False
        assert png.exists() and png.stat().st_size > 256
        assert wav.exists() and wav.stat().st_size > 4000
        with wave.open(str(wav), "rb") as wav_file:
            assert wav_file.getnchannels() == 1
            assert wav_file.getframerate() == source["audio"]["metadata"]["sample_rate"]
            assert wav_file.getnframes() > 8000

    html_path = Path(payload["html_path"])
    html = html_path.read_text(encoding="utf-8")
    assert "不是外部原始照片或录音" in html
    assert "data:image/png;base64" in html
    assert "data:audio/wav;base64" in html
