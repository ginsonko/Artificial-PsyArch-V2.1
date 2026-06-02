from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1j13_short_term_echo_multimodal import run_p1j13_short_term_echo_multimodal


if __name__ == "__main__":
    result = run_p1j13_short_term_echo_multimodal()
    print(json.dumps(result["pass_conditions"], ensure_ascii=False, indent=2))
