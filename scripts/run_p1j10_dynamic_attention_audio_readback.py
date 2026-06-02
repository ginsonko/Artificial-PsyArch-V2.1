from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1j10_dynamic_attention_audio_readback import run_p1j10_dynamic_attention_audio_readback


if __name__ == "__main__":
    payload = run_p1j10_dynamic_attention_audio_readback()
    print(json.dumps(payload["pass_conditions"], ensure_ascii=False, indent=2))
