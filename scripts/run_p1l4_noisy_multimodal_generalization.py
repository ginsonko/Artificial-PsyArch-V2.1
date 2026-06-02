from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1l4_noisy_multimodal_generalization import run_p1l4_noisy_multimodal_generalization


if __name__ == "__main__":
    payload = run_p1l4_noisy_multimodal_generalization()
    print(
        json.dumps(
            {
                "passed": payload["summary"]["passed"],
                "trial_count": payload["summary"]["trial_count"],
                "final_committed_texts": payload["summary"]["final_committed_texts"],
                "html": payload["output_paths"]["html"],
            },
            ensure_ascii=False,
        )
    )

