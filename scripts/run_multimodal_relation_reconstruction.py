from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.multimodal_relation_reconstruction import run_multimodal_relation_reconstruction_experiment


if __name__ == "__main__":
    output = Path("experiments") / "multimodal_relation_reconstruction_latest.json"
    payload = run_multimodal_relation_reconstruction_experiment(output_path=output)
    print(json.dumps({"passed": payload["summary"]["passed"], "output_path": str(output.resolve())}, ensure_ascii=False))
