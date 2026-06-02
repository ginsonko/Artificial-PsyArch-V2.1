from __future__ import annotations

from pathlib import Path
import sys


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    legacy_root = root / "legacy_apv2"
    if str(legacy_root) not in sys.path:
        sys.path.insert(0, str(legacy_root))

    from observatory_v2.app import ObservatoryV2App  # noqa: WPS433

    source_root = legacy_root.parents[1]
    image_path = source_root / "evidence" / "bundled" / "vision_ocr_probe_20260521" / "digit_3.png"
    audio_path = source_root / "outputs" / "audio_ocr_probe" / "20260523_182120" / "generated_audio" / "tone_low_rise.wav"

    app = ObservatoryV2App()
    items = [
        {
            "text": "看一下这个图像和声音",
            "source_type": "multimodal_input",
            "image_bytes": image_path.read_bytes(),
            "audio_bytes": audio_path.read_bytes(),
        }
    ]
    result = app.start_multimodal_run(
        items=items,
        label="apv21 legacy multimodal smoke",
        tick_interval_ms=0,
        reset_runtime=True,
    )
    app.wait_for_idle(timeout_sec=120.0)
    manifest = app.get_manifest(result.get("run_id", ""))
    print(
        {
            "run_id": result.get("run_id", ""),
            "manifest_ok": bool(manifest),
            "tick_count": manifest.get("tick_count", -1) if isinstance(manifest, dict) else -1,
            "run_kind": manifest.get("run_kind", "") if isinstance(manifest, dict) else "",
        }
    )


if __name__ == "__main__":
    main()
