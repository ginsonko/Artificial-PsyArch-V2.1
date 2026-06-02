from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.p1l15_multi_error_multitask_revision_teacher_off import run_p1l15_multi_error_multitask_revision_teacher_off


def main() -> None:
    payload = run_p1l15_multi_error_multitask_revision_teacher_off()
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    print(json.dumps(payload["output_paths"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
