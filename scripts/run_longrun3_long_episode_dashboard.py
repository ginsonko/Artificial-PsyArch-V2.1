from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.longrun3_long_episode_dashboard import run_longrun3_long_episode_dashboard


if __name__ == "__main__":
    result = run_longrun3_long_episode_dashboard(
        output_dir=Path("experiments") / "longrun3_long_episode_dashboard",
        scenario_seeds=(0, 1),
        tick_count=600,
        sample_interval=60,
        min_required_ticks=600,
        include_longrun2_baseline=True,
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
