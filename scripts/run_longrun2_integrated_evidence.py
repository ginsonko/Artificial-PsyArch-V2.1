from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.longrun2_integrated_evidence import run_longrun2_integrated_evidence


if __name__ == "__main__":
    result = run_longrun2_integrated_evidence(
        output_dir=Path("experiments") / "longrun2_integrated_evidence",
        scenario_seeds=(0, 1),
        tick_count=120,
        sample_interval=30,
        min_required_ticks=120,
    )
    print(
        json.dumps(
            {
                "passed": result["passed"],
                "json_path": result["output_paths"]["json"],
                "html_path": result["output_paths"]["html"],
                "markdown_path": result["output_paths"]["markdown"],
                "summary_png_path": result["output_paths"]["summary_png"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
