from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.needle_long_consequence_prediction import run_needle_long_consequence_prediction_experiment


if __name__ == "__main__":
    output = Path("experiments") / "needle_long_consequence_prediction_latest.json"
    result = run_needle_long_consequence_prediction_experiment(output_path=output)
    print(json.dumps({"output_path": str(output.resolve()), "passed": result["summary"]["passed"]}, ensure_ascii=False))
