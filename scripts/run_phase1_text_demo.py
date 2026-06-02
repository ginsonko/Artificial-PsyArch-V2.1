from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.runtime.engine import APV21Runtime
from observatory.trace_view import summarize_tick


def main() -> None:
    runtime = APV21Runtime()
    texts = [
        "今天下雨 我想带伞",
        "今天下雨 我想带伞",
        "",
        "",
    ]
    for idx, text in enumerate(texts):
        trace = runtime.process_text_tick(text, memory_bootstrap=(idx >= 2))
        print(f"tick={trace['tick_index']}")
        print(summarize_tick(trace))


if __name__ == "__main__":
    main()
