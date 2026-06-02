from __future__ import annotations

import json
import subprocess
import sys

import pytest

from memory.persistence import check_postgres_environment


def test_postgres_environment_health_reports_missing_dsn_and_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APV21_PG_DSN", raising=False)
    report = check_postgres_environment(connect=False)
    assert report["schema_id"] == "apv21_postgres_environment_health/v1"
    assert not report["checks"]["dsn_configured"]
    assert "APV21_PG_DSN is not set" in report["blockers"]
    assert "checks" in report
    assert "hints" in report


def test_postgres_environment_health_does_not_connect_unless_requested(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APV21_PG_DSN", "postgresql://invalid:invalid@127.0.0.1:1/invalid")
    report = check_postgres_environment(connect=False)
    assert report["checks"]["dsn_configured"]
    assert not report["checks"]["connection_ok"]
    assert report["ready_for_real_smoke"] is False


def test_check_postgres_memory_env_script_reports_json_without_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APV21_PG_DSN", raising=False)
    completed = subprocess.run(
        [sys.executable, "scripts/check_postgres_memory_env.py"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0
    payload = json.loads(completed.stdout)
    assert payload["checks"]["dsn_configured"] is False
    assert "APV21_PG_DSN is not set" in payload["blockers"]


def test_check_postgres_memory_env_require_real_fails_without_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APV21_PG_DSN", raising=False)
    completed = subprocess.run(
        [sys.executable, "scripts/check_postgres_memory_env.py", "--require-real"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 1
    payload = json.loads(completed.stdout)
    assert payload["ready_for_real_smoke"] is False


def test_postgres_smoke_skips_without_dsn_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APV21_PG_DSN", raising=False)
    completed = subprocess.run(
        [sys.executable, "scripts/run_postgres_persistence_smoke.py"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0
    payload = json.loads(completed.stdout)
    assert payload["skipped"] is True
    assert payload["preflight"]["checks"]["dsn_configured"] is False


def test_postgres_smoke_require_real_fails_without_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APV21_PG_DSN", raising=False)
    completed = subprocess.run(
        [sys.executable, "scripts/run_postgres_persistence_smoke.py", "--require-real"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 1
    payload = json.loads(completed.stdout)
    assert payload["skipped"] is True
    assert payload["preflight"]["ready_for_real_smoke"] is False
