from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.runtime_spontaneous_commit_satisfaction import run_runtime_spontaneous_commit_satisfaction_experiment


if __name__ == "__main__":
    output_path = Path("experiments") / "runtime_spontaneous_commit_satisfaction_latest.json"
    payload = run_runtime_spontaneous_commit_satisfaction_experiment(output_path=output_path)
    print(json.dumps({"output_path": str(output_path.resolve()), "passed": payload["summary"]["passed"]}, ensure_ascii=False))
