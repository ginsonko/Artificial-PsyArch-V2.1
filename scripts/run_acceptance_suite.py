from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.acceptance_suite import run_acceptance_suite


def main() -> None:
    result = run_acceptance_suite()
    output_path = Path.cwd() / "experiments" / "acceptance_suite_latest.json"
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output_path": str(output_path), "result_count": len(result.get("results", []))}, ensure_ascii=False))


if __name__ == "__main__":
    main()
