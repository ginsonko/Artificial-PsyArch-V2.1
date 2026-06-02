from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1j18_continuous_interruption_recovery import run_p1j18_continuous_interruption_recovery


if __name__ == "__main__":
    output_dir = Path("experiments/p1j18_continuous_interruption_recovery")
    result = run_p1j18_continuous_interruption_recovery(output_dir=output_dir)
    print(json.dumps({"output_dir": str(output_dir), "pass_conditions": result["pass_conditions"]}, ensure_ascii=False, indent=2))
