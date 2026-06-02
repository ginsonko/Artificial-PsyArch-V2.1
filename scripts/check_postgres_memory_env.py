from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import postgres_config_from_env
from memory.persistence import check_postgres_environment


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check APV2.1 PostgreSQL/pgvector memory environment.")
    parser.add_argument("--connect", action="store_true", help="Attempt a real PostgreSQL connection.")
    parser.add_argument("--ensure-schema", action="store_true", help="Run schema initialization before extension checks.")
    parser.add_argument("--require-real", action="store_true", help="Return non-zero unless real PostgreSQL smoke prerequisites are ready.")
    args = parser.parse_args(argv)
    report = check_postgres_environment(
        postgres_config_from_env(),
        connect=bool(args.connect or args.ensure_schema or args.require_real),
        ensure_schema=bool(args.ensure_schema),
    )
    print(json.dumps(report, ensure_ascii=False))
    if args.require_real and not report.get("ready_for_real_smoke"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
