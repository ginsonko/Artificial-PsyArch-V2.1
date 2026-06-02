from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1j19_multimodal_interruption_showcase import run_p1j19_multimodal_interruption_showcase


if __name__ == "__main__":
    output_dir = Path("experiments/p1j19_multimodal_interruption_showcase")
    result = run_p1j19_multimodal_interruption_showcase(output_dir=output_dir)
    print(
        json.dumps(
            {
                "output_dir": str(output_dir),
                "public_report_path": result.get("public_report_path"),
                "summary": result.get("summary", {}),
                "pass_conditions": result.get("pass_conditions", {}),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
