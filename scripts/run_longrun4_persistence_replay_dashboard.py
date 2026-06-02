from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.longrun4_persistence_replay_dashboard import run_longrun4_persistence_replay_dashboard


if __name__ == "__main__":
    result = run_longrun4_persistence_replay_dashboard(
        output_dir=Path("experiments") / "longrun4_persistence_replay_dashboard",
        longrun3_tick_count=240,
        longrun3_sample_interval=60,
        longrun3_min_required_ticks=240,
    )
    print(
        json.dumps(
            {
                "passed": result["passed"],
                "json_path": result["output_paths"]["json"],
                "html_path": result["output_paths"]["html"],
                "markdown_path": result["output_paths"]["markdown"],
                "summary_png_path": result["output_paths"]["summary_png"],
                "real_postgres_status": result["postgres"]["real_postgres_status"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
