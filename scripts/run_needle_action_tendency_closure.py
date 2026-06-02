from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.needle_action_tendency_closure import run_needle_action_tendency_closure_experiment


if __name__ == "__main__":
    output = Path("experiments/needle_action_tendency_closure_latest.json")
    result = run_needle_action_tendency_closure_experiment(output_path=output)
    print(json.dumps({"passed": result["summary"]["passed"], "output_path": str(output.resolve())}, ensure_ascii=False))
