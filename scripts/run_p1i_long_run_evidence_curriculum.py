from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1i_long_run_evidence_curriculum import run_p1i_long_run_evidence_curriculum


if __name__ == "__main__":
    result = run_p1i_long_run_evidence_curriculum(
        output_dir=Path("experiments") / "p1i_long_run_evidence_curriculum"
    )
    print(
        json.dumps(
            {
                "passed": result["passed"],
                "json_path": result["output_paths"]["json"],
                "report_path": result["output_paths"]["report"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
