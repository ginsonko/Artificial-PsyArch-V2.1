from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.observatory_multimodal_overlay_reconstruction import run_observatory_multimodal_overlay_reconstruction_experiment


if __name__ == "__main__":
    payload = run_observatory_multimodal_overlay_reconstruction_experiment()
    print(
        json.dumps(
            {
                "passed": payload["summary"]["passed"],
                "output_dir": str(Path(payload["html_path"]).parent.resolve()),
                "png_path": str(Path(payload["vision"]["png_path"]).resolve()),
                "wav_path": str(Path(payload["audio"]["wav_path"]).resolve()),
                "html_path": str(Path(payload["html_path"]).resolve()),
            },
            ensure_ascii=False,
        )
    )

