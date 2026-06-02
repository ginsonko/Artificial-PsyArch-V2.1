from __future__ import annotations

import pytest

from memory.persistence import PostgresMemoryPersistence, PostgresPersistenceConfig, RecordingMemoryPersistence, build_postgres_schema_sql, schema_table_names
from memory.store import MemoryStore


def _item(label: str, *, display: str | None = None, real: float = 1.0, virtual: float = 0.0, source_type: str | None = None, family: str | None = None) -> dict:
    if family is None:
        if label.startswith("action::"):
            family = "action"
        elif label.startswith("feeling::"):
            family = "cognitive_feeling"
        else:
            family = "text"
    if source_type is None:
        if label.startswith("action::"):
            source_type = "action_selection"
        elif label.startswith("feeling::"):
            source_type = "cognitive_feeling"
        else:
            source_type = "external_text"
    return {
        "sa_label": label,
        "display_text": display if display is not None else label.split("::")[-1],
        "source_type": source_type,
        "family": family,
        "real_energy": real,
        "virtual_energy": virtual,
        "cognitive_pressure": real - virtual,
    }


def _memory(**kwargs) -> MemoryStore:
    base = {
        "recall_top_k": 3,
        "predict_top_k": 2,
        "prediction_energy_scale": 0.5,
        "max_snapshots_per_kind": 64,
        "candidate_limit": 3,
        "scoring_candidate_limit": 3,
        "online_enabled": False,
        "ann_enabled": False,
    }
    base.update(kwargs)
    return MemoryStore(**base)


def test_postgres_schema_declares_authoritative_memory_tables_and_pgvector() -> None:
    sql = build_postgres_schema_sql(vector_dim=64)
    assert "CREATE EXTENSION IF NOT EXISTS vector" in sql
    assert "CREATE EXTENSION IF NOT EXISTS pg_trgm" in sql
    assert "vector vector(64)" in sql
    assert "USING brin(tick_index)" in sql
    assert "state_field_item_count integer NOT NULL DEFAULT 0" in sql
    assert "CREATE TABLE IF NOT EXISTS memory_state_field_items" in sql
    for table_name in schema_table_names():
        assert table_name in sql


def test_memory_store_writes_authoritative_snapshot_payload_to_adapter() -> None:
    recorder = RecordingMemoryPersistence()
    memory = _memory(persistence=recorder)
    memory.write_snapshot(
        tick_index=7,
        memory_kind="state",
        items=[
            _item("text::apple", display="apple", real=1.2),
            _item("text::red", display="red", real=0.9),
            _item("feeling::pressure", real=1.1),
            _item("action::avoid", real=1.0),
        ],
        focus_labels=["text::apple"],
        source_text="red apple",
        asset_refs=[{"asset_id": "asset-vision-1", "modality": "vision", "uri": "file://asset.png"}],
    )
    assert len(recorder.writes) == 1
    write = recorder.writes[0]
    assert write["snapshot"]["memory_id"] == "mem-1"
    assert write["snapshot"]["tick_index"] == 7
    assert write["snapshot"]["asset_refs"][0]["asset_id"] == "asset-vision-1"
    assert "text::apple" in write["features"]["labels"]
    state_labels = {item["sa_label"] for item in write["snapshot"]["state_field_items"]}
    core_labels = {item["sa_label"] for item in write["snapshot"]["core_items"]}
    assert {"text::apple", "text::red", "feeling::pressure", "action::avoid"}.issubset(state_labels)
    assert {"feeling::pressure", "action::avoid"}.isdisjoint(core_labels)
    assert write["energy_mass"] > 0
    assert memory.persistence_summary()["write_count_seen_by_memory_store"] == 1


class _FakeCursor:
    def __init__(self) -> None:
        self.executed: list[tuple[str, tuple | None]] = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def execute(self, sql: str, params: tuple | None = None) -> None:
        self.executed.append((str(sql), params))


class _FakeConnection:
    def __init__(self) -> None:
        self.cursor_obj = _FakeCursor()
        self.commit_count = 0
        self.rollback_count = 0

    def cursor(self) -> _FakeCursor:
        return self.cursor_obj

    def commit(self) -> None:
        self.commit_count += 1

    def rollback(self) -> None:
        self.rollback_count += 1


def test_postgres_writer_persists_state_field_items_as_authoritative_view() -> None:
    persistence = PostgresMemoryPersistence(PostgresPersistenceConfig(dsn="postgresql://unused", run_id="11111111-1111-1111-1111-111111111111"))
    fake = _FakeConnection()
    persistence._conn = fake
    snapshot = {
        "memory_id": "mem-test",
        "tick_index": 3,
        "memory_kind": "state",
        "source_text": "needle pressure avoid",
        "focus_labels": [],
        "items": [
            _item("text::needle"),
            _item("feeling::pressure"),
            _item("action::avoid"),
        ],
        "state_field_items": [
            _item("text::needle"),
            _item("feeling::pressure"),
            _item("action::avoid"),
        ],
        "core_items": [_item("text::needle")],
    }

    rows = persistence._write_snapshot_tx(
        snapshot=snapshot,
        features={"labels": ["text::needle", "feeling::pressure", "action::avoid"]},
        vector=[0.0] * 64,
        energy_profile={"text::needle": 1.0, "feeling::pressure": 1.0, "action::avoid": 1.0},
        energy_mass=3.0,
        numeric_features={},
        relation_features={},
        previous_memory_id="",
    )

    sql_rows = [sql for sql, _params in fake.cursor_obj.executed]
    state_field_inserts = [sql for sql in sql_rows if "memory_state_field_items" in sql]
    assert rows > 0
    assert fake.commit_count == 1
    assert len(state_field_inserts) == 3
    snapshot_insert = next(sql for sql in sql_rows if "INSERT INTO memory_snapshots" in sql)
    assert "state_field_item_count" in snapshot_insert


def test_persistence_failure_is_observed_but_not_tick_fatal_by_default() -> None:
    recorder = RecordingMemoryPersistence(fail=True)
    memory = _memory(persistence=recorder)
    snapshot = memory.write_snapshot(
        tick_index=1,
        memory_kind="state",
        items=[_item("text::still_runs")],
        focus_labels=[],
        source_text="still runs",
    )
    assert snapshot["memory_id"] == "mem-1"
    summary = memory.persistence_summary()
    assert summary["error_count_seen_by_memory_store"] == 1
    assert "forced_failure" in summary["last_error_seen_by_memory_store"]


def test_persistence_required_turns_authoritative_write_failure_into_error() -> None:
    recorder = RecordingMemoryPersistence(fail=True)
    memory = _memory(persistence=recorder, persistence_required=True)
    with pytest.raises(RuntimeError, match="forced_failure"):
        memory.write_snapshot(
            tick_index=1,
            memory_kind="state",
            items=[_item("text::must_persist")],
            focus_labels=[],
            source_text="must persist",
        )


def test_recall_audit_finds_exact_high_score_candidate_missed_by_fast_candidate_limit() -> None:
    memory = _memory(candidate_limit=1, scoring_candidate_limit=1)
    memory.write_snapshot(
        tick_index=0,
        memory_kind="state",
        items=[_item("text::alpha"), _item("text::shared")],
        focus_labels=[],
        source_text="alpha shared",
    )
    memory.write_snapshot(
        tick_index=1,
        memory_kind="state",
        items=[_item("text::shared")],
        focus_labels=[],
        source_text="shared only",
    )
    for idx in range(2, 14):
        memory.write_snapshot(
            tick_index=idx,
            memory_kind="state",
            items=[_item("text::shared"), _item(f"text::distractor_{idx}")],
            focus_labels=[],
            source_text=f"shared distractor {idx}",
        )
    memory.process_idle_index_maintenance(budget=8)
    # Simulate the exact risk P1-H is meant to audit: a fast derived index can
    # lag, lose a posting entry, or an ANN layer can miss a good candidate. The
    # authoritative/hot exact scan must still identify the better B object.
    memory._posting.remove("state", "mem-1")

    query = [_item("text::alpha"), _item("text::shared")]
    runtime = memory.recall(query, memory_kind="state", top_k=1)
    audit = memory.audit_recall(query, memory_kind="state", top_k=1, exact_limit=2)

    assert runtime[0]["source_text"] != "alpha shared"
    assert audit["exact_rows"][0]["source_text"] == "alpha shared"
    assert audit["missing_exact_high_score"]
    assert audit["missing_exact_high_score"][0]["source_text"] == "alpha shared"
    assert audit["overlap_ratio_at_k"] == 0.0
    assert audit["candidate_layer"]["cache_stats"]["candidate_miss"] >= 1


def test_recall_audit_report_exposes_white_box_score_breakdown() -> None:
    memory = _memory(candidate_limit=4, scoring_candidate_limit=4)
    memory.write_snapshot(
        tick_index=0,
        memory_kind="state",
        items=[_item("text::dog"), _item("text::bite"), _item("text::me")],
        focus_labels=[],
        source_text="dog bite me",
    )
    memory.process_idle_index_maintenance(budget=8)
    audit = memory.audit_recall([_item("text::dog"), _item("text::bite")], memory_kind="state", top_k=1)
    row = audit["exact_rows"][0]
    assert row["score_breakdown"]["label_overlap"] >= 2
    assert "energy_overlap" in row["score_breakdown"]
    assert row["candidate_sources"] == ["exact_hot_memory_audit"]
