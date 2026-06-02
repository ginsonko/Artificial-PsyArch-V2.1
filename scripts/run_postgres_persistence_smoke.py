from __future__ import annotations

import json
import sys
from pathlib import Path
import argparse
import uuid

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import postgres_config_from_env
from memory.persistence import PostgresMemoryPersistence, check_postgres_environment
from memory.store import MemoryStore


def _item(label: str, *, real: float = 1.0, virtual: float = 0.0) -> dict:
    return {
        "sa_label": label,
        "display_text": label.split("::")[-1],
        "source_type": "external_text",
        "family": "text",
        "real_energy": real,
        "virtual_energy": virtual,
        "cognitive_pressure": real - virtual,
    }


def _memory(*, persistence=None) -> MemoryStore:
    return MemoryStore(
        recall_top_k=4,
        predict_top_k=3,
        prediction_energy_scale=0.6,
        max_snapshots_per_kind=64,
        candidate_limit=16,
        scoring_candidate_limit=16,
        online_enabled=False,
        persistence=persistence,
        persistence_required=persistence is not None,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run APV2.1 PostgreSQL persistence roundtrip smoke.")
    parser.add_argument("--require-real", action="store_true", help="Return non-zero if PostgreSQL is not configured/ready.")
    parser.add_argument("--skip-schema", action="store_true", help="Do not run schema initialization before smoke.")
    args = parser.parse_args(argv)
    config = postgres_config_from_env()
    if config is None:
        preflight = check_postgres_environment(config, connect=False)
        payload = {"ok": False, "skipped": True, "reason": "APV21_PG_DSN is not set", "preflight": preflight}
        print(json.dumps(payload, ensure_ascii=False))
        return 1 if args.require_real else 0
    preflight = check_postgres_environment(config, connect=True, ensure_schema=not args.skip_schema)
    if not preflight.get("ready_for_real_smoke"):
        payload = {"ok": False, "skipped": True, "reason": "postgres_environment_not_ready", "preflight": preflight}
        print(json.dumps(payload, ensure_ascii=False))
        return 1 if args.require_real else 0
    try:
        persistence = PostgresMemoryPersistence(config)
        if not args.skip_schema:
            persistence.ensure_schema()
        writer = _memory(persistence=persistence)
        marker = uuid.uuid4().hex[:12]
        cue = f"text::postgres_cue_{marker}"
        context = f"text::postgres_context_{marker}"
        outcome = f"text::postgres_outcome_{marker}"
        writer.write_snapshot(
            tick_index=0,
            memory_kind="state",
            items=[_item(cue), _item(context)],
            focus_labels=[],
            source_text=f"postgres_cue_{marker} postgres_context_{marker}",
        )
        writer.write_snapshot(
            tick_index=1,
            memory_kind="state",
            items=[_item(outcome)],
            focus_labels=[],
            source_text=f"postgres_outcome_{marker}",
        )
        reader = _memory()
        reader._persistence = persistence
        warm = reader.warm_load_from_persistence(memory_kind="state", limit_per_kind=8, process_indexes=True)
        query = [_item(cue), _item(context)]
        bn = reader.recall(query, memory_kind="state", top_k=2)
        cn = reader.successors(bn[0]["memory_id"], memory_kind="state", top_k=2, source_b_row=bn[0]) if bn else []
        predicted = [str(item.get("sa_label", "") or "") for row in cn for item in list(row.get("predicted_items", []) or [])]
        pg_candidates = persistence.exact_posting_candidates(
            memory_kind="state",
            tokens_by_field={"label": [cue, context]},
            limit=8,
        )
        payload = {
            "ok": bool(bn and marker in str(bn[0].get("source_text", "")) and outcome in predicted and pg_candidates),
            "marker": marker,
            "preflight": preflight,
            "warm_load": warm,
            "bn": [
                {
                    "memory_id": row.get("memory_id"),
                    "source_text": row.get("source_text"),
                    "score": row.get("score"),
                    "candidate_sources": row.get("candidate_sources"),
                }
                for row in bn
            ],
            "predicted": predicted,
            "pg_exact_posting_candidates": pg_candidates,
            "persistence": persistence.summary(),
        }
        persistence.close()
    except Exception as exc:
        payload = {
            "ok": False,
            "error": str(exc),
            "preflight": preflight,
            "hint": "Set APV21_PG_DSN, install psycopg, run scripts/init_postgres_memory.py, and ensure pgvector is installed.",
        }
        print(json.dumps(payload, ensure_ascii=False))
        return 1
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
