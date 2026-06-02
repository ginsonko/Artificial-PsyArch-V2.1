from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1l6_llm_judge_multiseed_stability import run_p1l6_llm_judge_multiseed_stability


if __name__ == "__main__":
    payload = run_p1l6_llm_judge_multiseed_stability()
    print(
        json.dumps(
            {
                "passed": payload["summary"]["passed"],
                "seeds": payload["summary"]["seeds"],
                "trial_count": payload["summary"]["trial_count"],
                "aggregate_tick_span": payload["summary"]["aggregate_tick_span"],
                "reference_agreement_rate": payload["summary"]["reference_agreement_rate"],
                "live_llm_status": payload["summary"]["live_llm_status"],
                "html": payload["output_paths"]["html"],
            },
            ensure_ascii=False,
        )
    )

