from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1j15_humanlike_echo_decay import run_p1j15_humanlike_echo_decay


if __name__ == "__main__":
    result = run_p1j15_humanlike_echo_decay()
    print(json.dumps(result["pass_conditions"], ensure_ascii=False, indent=2))
