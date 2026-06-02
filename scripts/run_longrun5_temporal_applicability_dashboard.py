from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.longrun5_temporal_applicability_dashboard import run_longrun5_temporal_applicability_dashboard


if __name__ == "__main__":
    result = run_longrun5_temporal_applicability_dashboard(
        output_dir=Path("experiments") / "longrun5_temporal_applicability_dashboard",
    )
    print(
        json.dumps(
            {
                "passed": result["passed"],
                "json_path": result["output_paths"]["json"],
                "html_path": result["output_paths"]["html"],
                "markdown_path": result["output_paths"]["markdown"],
                "summary_png_path": result["output_paths"]["summary_png"],
                "trauma_temporal_drop": result["summary"]["trauma_temporal_drop"],
                "new_memory_weight_gain": result["summary"]["new_memory_weight_gain"],
                "old_punishment_suppression_drop": result["summary"]["old_punishment_suppression_drop"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )

