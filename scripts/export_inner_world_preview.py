from __future__ import annotations

import argparse
import io
import math
import struct
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.runtime.engine import APV21Runtime
from observatory import reconstruct_tick_observatory, render_inner_world_html


def main() -> None:
    parser = argparse.ArgumentParser(description="Export an APV2.1 inner-world layered HTML preview.")
    parser.add_argument("--text", default="inner world preview", help="Text stimulus for the demo tick.")
    parser.add_argument("--image", default="", help="Optional image path. Defaults to the first legacy evidence PNG.")
    parser.add_argument("--audio", default="", help="Optional WAV path. Defaults to a generated sine preview.")
    parser.add_argument("--out", default="experiments/inner_world_preview_latest.html", help="Output HTML path.")
    args = parser.parse_args()

    root = Path.cwd()
    image_path = Path(args.image) if args.image else next((root / "legacy_apv2" / "evidence").rglob("*.png"))
    image_bytes = image_path.read_bytes() if image_path.exists() else None
    audio_bytes = Path(args.audio).read_bytes() if args.audio else _generated_wav()

    runtime = APV21Runtime()
    trace = runtime.process_multimodal_tick(args.text, image_bytes=image_bytes, audio_bytes=audio_bytes)
    reconstructed = reconstruct_tick_observatory(
        trace,
        snapshot_lookup=runtime.memory.snapshot_by_id,
        successor_lookup=runtime.memory.successor_links,
    )
    html = render_inner_world_html(reconstructed, title="APV2.1 Inner World Preview")
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print({"output_path": str(out_path.resolve()), "tick_index": trace.get("tick_index"), "bytes": out_path.stat().st_size})


def _generated_wav() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        frames = []
        for idx in range(3200):
            envelope = 0.65 + 0.35 * math.sin(2 * math.pi * idx / 800)
            value = int(11000 * envelope * math.sin(2 * math.pi * 440 * idx / 16000))
            frames.append(struct.pack("<h", value))
        wav.writeframes(b"".join(frames))
    return buf.getvalue()


if __name__ == "__main__":
    main()
