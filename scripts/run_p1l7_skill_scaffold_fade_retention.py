from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1l7_skill_scaffold_fade_retention import run_p1l7_skill_scaffold_fade_retention


if __name__ == "__main__":
    payload = run_p1l7_skill_scaffold_fade_retention()
    print(
        json.dumps(
            {
                "passed": payload["summary"]["passed"],
                "teacher_off_committed_text": payload["summary"]["teacher_off_committed_text"],
                "delayed_teacher_off_committed_text": payload["summary"]["delayed_teacher_off_committed_text"],
                "slip_limit_probe_committed_text": payload["summary"]["slip_limit_probe_committed_text"],
                "html": payload["output_paths"]["html"],
            },
            ensure_ascii=False,
        )
    )
