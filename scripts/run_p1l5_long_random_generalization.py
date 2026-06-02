from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1l5_long_random_generalization import run_p1l5_long_random_generalization


if __name__ == "__main__":
    payload = run_p1l5_long_random_generalization()
    print(
        json.dumps(
            {
                "passed": payload["summary"]["passed"],
                "seed": payload["summary"]["seed"],
                "episode_count": payload["summary"]["episode_count"],
                "trial_count": payload["summary"]["trial_count"],
                "global_tick_end": payload["summary"]["global_tick_end"],
                "grade_counts": payload["summary"]["grade_counts"],
                "html": payload["output_paths"]["html"],
            },
            ensure_ascii=False,
        )
    )

