from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1l1_skill_scaffold_draft_commit import run_p1l1_skill_scaffold_draft_commit


if __name__ == "__main__":
    payload = run_p1l1_skill_scaffold_draft_commit()
    print(
        json.dumps(
            {
                "passed": payload["summary"]["passed"],
                "final_committed_text": payload["summary"]["final_committed_text"],
                "html": payload["output_paths"]["html"],
            },
            ensure_ascii=False,
        )
    )

