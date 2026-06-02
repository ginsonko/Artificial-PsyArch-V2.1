from __future__ import annotations

import importlib.util
import os

import pytest

from config.persistence import postgres_config_from_env
from memory.persistence import PostgresMemoryPersistence, RecordingMemoryPersistence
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


def _memory(**kwargs) -> MemoryStore:
    base = {
        "recall_top_k": 4,
        "predict_top_k": 3,
        "prediction_energy_scale": 0.6,
        "max_snapshots_per_kind": 32,
        "candidate_limit": 16,
        "scoring_candidate_limit": 16,
        "online_enabled": False,
        "ann_enabled": False,
    }
    base.update(kwargs)
    return MemoryStore(**base)


def test_postgres_config_from_env_requires_explicit_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APV21_PG_DSN", raising=False)
    assert postgres_config_from_env() is None
    monkeypatch.setenv("APV21_PG_DSN", "postgresql://ap:ap@localhost:5432/apv21")
    monkeypatch.setenv("APV21_PG_RUN_ID", "11111111-1111-1111-1111-111111111111")
    monkeypatch.setenv("APV21_PG_VECTOR_DIM", "96")
    monkeypatch.setenv("APV21_PG_HOT_PER_KIND", "24")
    config = postgres_config_from_env()
    assert config is not None
    assert config.run_id == "11111111-1111-1111-1111-111111111111"
    assert config.vector_dim == 96
    assert config.resident_hot_snapshots_per_kind == 24


def test_recording_persistence_load_recent_is_bounded_per_kind() -> None:
    recorder = RecordingMemoryPersistence()
    writer = _memory(persistence=recorder)
    for tick in range(5):
        writer.write_snapshot(
            tick_index=tick,
            memory_kind="state",
            items=[_item(f"text::state_{tick}")],
            focus_labels=[],
            source_text=f"state {tick}",
        )
    for tick in range(5, 8):
        writer.write_snapshot(
            tick_index=tick,
            memory_kind="focus",
            items=[_item(f"text::focus_{tick}")],
            focus_labels=[f"text::focus_{tick}"],
            source_text=f"focus {tick}",
        )
    rows = recorder.load_recent_snapshots(limit_per_kind=2)
    assert [row["source_text"] for row in rows] == ["focus 6", "focus 7", "state 3", "state 4"]
    state_rows = recorder.load_recent_snapshots(memory_kind="state", limit_per_kind=3)
    assert [row["source_text"] for row in state_rows] == ["state 2", "state 3", "state 4"]


def test_warm_load_rebuilds_bounded_runtime_recall_and_successors() -> None:
    recorder = RecordingMemoryPersistence()
    writer = _memory(persistence=recorder)
    writer.write_snapshot(
        tick_index=0,
        memory_kind="state",
        items=[_item("text::cue"), _item("text::context")],
        focus_labels=[],
        source_text="cue context",
    )
    writer.write_snapshot(
        tick_index=1,
        memory_kind="state",
        items=[_item("text::outcome")],
        focus_labels=[],
        source_text="outcome",
    )

    reader = _memory()
    reader._persistence = recorder
    warm = reader.warm_load_from_persistence(memory_kind="state", limit_per_kind=8)
    assert warm["loaded"] == 2
    assert warm["policy"].startswith("bounded_hot_window")

    bn = reader.recall([_item("text::cue"), _item("text::context")], memory_kind="state", top_k=2)
    assert bn[0]["source_text"] == "cue context"
    cn = reader.successors(bn[0]["memory_id"], memory_kind="state", top_k=2, source_b_row=bn[0])
    predicted = [item["sa_label"] for row in cn for item in row["predicted_items"]]
    assert "text::outcome" in predicted


def test_warm_load_does_not_replay_online_learning_by_default() -> None:
    recorder = RecordingMemoryPersistence()
    writer = _memory(persistence=recorder, online_enabled=True, online_min_support_to_promote=1, online_per_tick_update_limit=32)
    writer.write_snapshot(
        tick_index=0,
        memory_kind="state",
        items=[_item("text::unexpected", real=1.2, virtual=0.1), _item("text::context")],
        focus_labels=[],
        source_text="unexpected context",
    )
    reader = _memory(online_enabled=True, online_min_support_to_promote=1, online_per_tick_update_limit=32)
    reader._persistence = recorder
    warm = reader.warm_load_from_persistence(memory_kind="state", limit_per_kind=4, replay_learning=False)
    assert warm["loaded"] == 1
    assert reader.online_embedding_summary()["energy_learning"]["total_events"] == 0


def test_scripts_are_importable_without_postgres_environment() -> None:
    assert importlib.util.find_spec("scripts.init_postgres_memory") is not None
    assert importlib.util.find_spec("scripts.run_postgres_persistence_smoke") is not None


@pytest.mark.skipif(
    not os.environ.get("APV21_PG_DSN") or importlib.util.find_spec("psycopg") is None,
    reason="requires APV21_PG_DSN and psycopg",
)
def test_real_postgres_roundtrip_when_configured() -> None:
    config = postgres_config_from_env()
    assert config is not None
    persistence = PostgresMemoryPersistence(config)
    persistence.ensure_schema()
    writer = _memory(persistence=persistence, persistence_required=True)
    writer.write_snapshot(
        tick_index=0,
        memory_kind="state",
        items=[_item("text::pg_roundtrip_cue"), _item("text::pg_roundtrip_context")],
        focus_labels=[],
        source_text="pg_roundtrip_cue pg_roundtrip_context",
    )
    writer.write_snapshot(
        tick_index=1,
        memory_kind="state",
        items=[_item("text::pg_roundtrip_outcome")],
        focus_labels=[],
        source_text="pg_roundtrip_outcome",
    )
    reader = _memory()
    reader._persistence = persistence
    warm = reader.warm_load_from_persistence(memory_kind="state", limit_per_kind=8)
    assert warm["loaded"] >= 2
    bn = reader.recall([_item("text::pg_roundtrip_cue"), _item("text::pg_roundtrip_context")], memory_kind="state", top_k=3)
    assert any("pg_roundtrip_context" in str(row.get("source_text", "")) for row in bn)
    persistence.close()
