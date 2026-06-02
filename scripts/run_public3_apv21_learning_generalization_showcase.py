from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.public3_apv21_learning_generalization_showcase import run_public3_apv21_learning_generalization_showcase


if __name__ == "__main__":
    result = run_public3_apv21_learning_generalization_showcase(
        output_dir=Path("experiments") / "public3_apv21_learning_generalization_showcase",
    )
    print(
        json.dumps(
            {
                "passed": result["passed"],
                "html_path": result["output_paths"]["html"],
                "markdown_path": result["output_paths"]["markdown"],
                "timeline_svg_path": result["output_paths"]["timeline_svg"],
                "summary_png_path": result["output_paths"]["summary_png"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )

