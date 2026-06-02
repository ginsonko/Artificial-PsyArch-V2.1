from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1j20_inattention_attention_capture import run_p1j20_inattention_attention_capture


if __name__ == "__main__":
    output_dir = Path("experiments") / "p1j20_inattention_attention_capture"
    result = run_p1j20_inattention_attention_capture(output_dir=output_dir)
    print(json.dumps({"passed": result["summary"]["passed"], "pass_conditions": result["pass_conditions"], "output_path": result["output_path"]}, ensure_ascii=False, indent=2))
