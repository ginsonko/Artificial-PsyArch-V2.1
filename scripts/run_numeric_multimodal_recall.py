from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.numeric_multimodal_recall import run_numeric_multimodal_recall_experiment


if __name__ == "__main__":
    output_path = Path("experiments") / "numeric_multimodal_recall_latest.json"
    payload = run_numeric_multimodal_recall_experiment(output_path=output_path)
    print(json.dumps({"output_path": str(output_path.resolve()), "passed": payload["summary"]["passed"]}, ensure_ascii=False))
