from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1l7b_real_virtual_revision_fade import run_p1l7b_real_virtual_revision_fade


if __name__ == "__main__":
    payload = run_p1l7b_real_virtual_revision_fade()
    print(
        json.dumps(
            {
                "passed": payload["summary"]["passed"],
                "baseline_committed_text": payload["summary"]["baseline_committed_text"],
                "teacher_off_committed_text": payload["summary"]["teacher_off_committed_text"],
                "teacher_off_action_bias_count": payload["summary"]["teacher_off_action_bias_count"],
                "teacher_off_feedback_count": payload["summary"]["teacher_off_feedback_count"],
                "html": payload["output_paths"]["html"],
            },
            ensure_ascii=False,
        )
    )
