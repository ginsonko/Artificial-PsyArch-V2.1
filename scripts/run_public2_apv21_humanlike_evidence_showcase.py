from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.public2_apv21_humanlike_evidence_showcase import run_public2_apv21_humanlike_evidence_showcase


if __name__ == "__main__":
    result = run_public2_apv21_humanlike_evidence_showcase(
        output_dir=Path("experiments") / "public2_apv21_humanlike_evidence_showcase",
    )
    print(
        json.dumps(
            {
                "passed": result["passed"],
                "json_path": result["output_paths"]["json"],
                "html_path": result["output_paths"]["html"],
                "markdown_path": result["output_paths"]["markdown"],
                "evidence_map_path": result["output_paths"]["evidence_map"],
                "summary_png_path": result["output_paths"]["summary_png"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
