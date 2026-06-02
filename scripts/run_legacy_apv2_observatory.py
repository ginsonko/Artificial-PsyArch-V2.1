from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Launch preserved APV2 observatory from the APV2.1 workspace.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    legacy_root = root / "legacy_apv2"
    cmd = [
        sys.executable,
        "-m",
        "observatory_v2",
        "serve",
        "--host",
        str(args.host),
        "--port",
        str(args.port),
    ]
    if args.no_browser:
        cmd.append("--no-browser")
    raise SystemExit(subprocess.call(cmd, cwd=str(legacy_root)))


if __name__ == "__main__":
    main()
