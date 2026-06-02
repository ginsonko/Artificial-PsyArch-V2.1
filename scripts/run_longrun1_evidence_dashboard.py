from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.longrun1_evidence_dashboard import run_longrun1_evidence_dashboard


if __name__ == "__main__":
    result = run_longrun1_evidence_dashboard(
        output_dir=Path("experiments") / "longrun1_evidence_dashboard",
        scenario_seeds=(0, 1),
        tick_count=180,
        sample_interval=30,
        min_required_ticks=180,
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
