from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.slow_thought_text_editor_closure import run_slow_thought_text_editor_closure_experiment


if __name__ == "__main__":
    output_path = Path("experiments") / "slow_thought_text_editor_closure_latest.json"
    payload = run_slow_thought_text_editor_closure_experiment(output_path=output_path)
    print(json.dumps({"output_path": str(output_path.resolve()), "passed": payload["summary"]["passed"]}, ensure_ascii=False))
