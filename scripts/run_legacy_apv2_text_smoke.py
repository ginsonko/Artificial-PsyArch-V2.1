from __future__ import annotations

from pathlib import Path
import sys


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    legacy_root = root / "legacy_apv2"
    if str(legacy_root) not in sys.path:
        sys.path.insert(0, str(legacy_root))

    from observatory_v2.app import ObservatoryV2App  # noqa: WPS433

    app = ObservatoryV2App()
    result = app.start_text_run(
        texts=["今天 天气 不错", "我 想 出门"],
        label="apv21 legacy text smoke",
        tick_interval_ms=0,
        reset_runtime=True,
    )
    app.wait_for_idle(timeout_sec=60.0)
    manifest = app.get_manifest(result.get("run_id", ""))
    print(
        {
            "run_id": result.get("run_id", ""),
            "manifest_ok": bool(manifest),
            "tick_count": manifest.get("tick_count", -1) if isinstance(manifest, dict) else -1,
            "run_kind": manifest.get("run_kind", "") if isinstance(manifest, dict) else "",
        }
    )


if __name__ == "__main__":
    main()
