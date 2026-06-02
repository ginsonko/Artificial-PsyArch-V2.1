from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import postgres_config_from_env
from memory.persistence import PostgresMemoryPersistence


def main() -> int:
    config = postgres_config_from_env()
    if config is None:
        print(json.dumps({"ok": False, "error": "APV21_PG_DSN is not set"}, ensure_ascii=False))
        return 2
    try:
        persistence = PostgresMemoryPersistence(config)
        persistence.ensure_schema()
        payload = {"ok": True, "summary": persistence.summary()}
        persistence.close()
    except Exception as exc:
        payload = {"ok": False, "error": str(exc), "hint": "Install psycopg and ensure PostgreSQL has pgvector/pg_trgm extensions."}
        print(json.dumps(payload, ensure_ascii=False))
        return 1
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
