from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SECRET_RE = re.compile(r"sk-[A-Za-z0-9_-]{12,}")
PRIVATE_CHANNEL_MARKER = "newapi" + "_channel_conn"
PRIVATE_ENDPOINT_MARKER = "sener" + "api.com"
FORBIDDEN_DIR_NAMES = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
FORBIDDEN_FILE_SUFFIXES = {".pyc", ".pyo", ".log"}
MAX_GITHUB_FILE_BYTES = 95 * 1024 * 1024


def _iter_files() -> list[Path]:
    return [path for path in ROOT.rglob("*") if path.is_file() and ".git" not in path.parts]


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ""


def verify_release_package() -> dict:
    files = _iter_files()
    problems: list[str] = []

    identity = ROOT / "core" / "release_identity.py"
    if not identity.exists():
        problems.append("missing core/release_identity.py")
    else:
        text = _read_text(identity)
        for marker in (
            "apv21_release_lineage/endogenous_cognitivism/v1",
            "review-grain-20260602-ginsonko-apv21",
            "apv21-endogenous-cognitivism-temporary-review-20260602",
        ):
            if marker not in text:
                problems.append(f"missing release marker: {marker}")

    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        if any(part in FORBIDDEN_DIR_NAMES for part in path.parts):
            problems.append(f"cache directory included: {rel}")
        if path.suffix.lower() in FORBIDDEN_FILE_SUFFIXES:
            problems.append(f"forbidden generated file included: {rel}")
        if path.stat().st_size > MAX_GITHUB_FILE_BYTES:
            problems.append(f"file too large for normal GitHub push: {rel}")

        text = _read_text(path)
        if text and SECRET_RE.search(text):
            problems.append(f"real-looking API key pattern found: {rel}")
        if text and PRIVATE_CHANNEL_MARKER in text:
            problems.append(f"private channel config marker found: {rel}")
        if text and PRIVATE_ENDPOINT_MARKER in text:
            problems.append(f"private API endpoint found: {rel}")

    summary = {
        "schema_id": "apv21_release_verification/v1",
        "root": str(ROOT),
        "file_count": len(files),
        "problems": problems,
        "passed": not problems,
    }
    return summary


def main() -> int:
    summary = verify_release_package()
    print(f"APV2.1 release verification: passed={summary['passed']} files={summary['file_count']}")
    for problem in summary["problems"]:
        print(f" - {problem}")
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
