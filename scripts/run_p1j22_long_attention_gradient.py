from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1j22_long_attention_gradient import run_p1j22_long_attention_gradient


if __name__ == "__main__":
    result = run_p1j22_long_attention_gradient(
        output_dir=Path("experiments") / "p1j22_long_attention_gradient"
    )
    print(
        json.dumps(
            {
                "passed": result["passed"],
                "html_player_path": result["html_player_path"],
                "replay_json_path": result["replay_json_path"],
                "public_report_path": result["public_report_path"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
