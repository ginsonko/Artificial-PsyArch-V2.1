from __future__ import annotations

import json
from pathlib import Path

from core.runtime.engine import APV21Runtime
from observatory.server import generated_demo_audio_info, generated_gaze_flow_demo_image


def _echo_rows(trace: dict) -> list[dict]:
    return [dict(row) for row in list((trace.get("short_term_echo", {}) or {}).get("items", []) or []) if isinstance(row, dict)]


def _copy_rows(rows: list[dict]) -> list[dict]:
    return [row for row in rows if not str(row.get("sa_label", "") or "").startswith("echo::")]


def _rows_by_kind(rows: list[dict], kind: str) -> list[dict]:
    return [row for row in rows if str(row.get("source_type", "") or "") == kind]


def _has_modality(rows: list[dict], modality: str, *, kind: str | None = None) -> bool:
    for row in rows:
        if kind is not None and str(row.get("source_type", "") or "") != kind:
            continue
        meta = dict(row.get("anchor_meta", {}) or {})
        if str(meta.get("echo_modality", "") or "") == modality:
            return True
    return False


def _has_payload_modality(rows: list[dict], modality: str) -> bool:
    for row in rows:
        meta = dict(row.get("anchor_meta", {}) or {})
        if str(meta.get("echo_modality", "") or "") != modality:
            continue
        payload = row.get("reconstruction_payload")
        if isinstance(payload, dict) and payload:
            return True
    return False


def _max_energy(rows: list[dict], *, kind: str, modality: str) -> float:
    values = []
    for row in _copy_rows(rows):
        meta = dict(row.get("anchor_meta", {}) or {})
        if str(row.get("source_type", "") or "") == kind and str(meta.get("echo_modality", "") or "") == modality:
            values.append(float(row.get("real_energy", 0.0) or 0.0))
    return max(values or [0.0])


def run_p1j13_short_term_echo_multimodal(*, output_dir: str | Path | None = None) -> dict:
    """
    Verify short-term sensory/thought echoes across text, vision, and audio.

    Echoes are expected to use only state-pool SA/numeric payloads. They should
    be clearly marked as afterimage/aftersound/recent-thought residue, not as a
    fresh external input.
    """

    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("p1j13_short_term_echo_multimodal")
    root.mkdir(parents=True, exist_ok=True)

    runtime = APV21Runtime()
    image_bytes = generated_gaze_flow_demo_image(frame_index=2) or b""
    audio_info = generated_demo_audio_info(phrase_index=0)
    audio_bytes = bytes(audio_info.get("wav_bytes", b"") or b"")

    input_text = "apple left"
    input_trace = runtime.process_multimodal_tick(
        input_text,
        image_bytes=image_bytes,
        audio_bytes=audio_bytes,
        trace_mode="debug",
    )
    echo_1 = runtime.process_multimodal_tick("", trace_mode="debug")
    echo_2 = runtime.process_multimodal_tick("", trace_mode="debug")
    echo_3 = runtime.process_multimodal_tick("", trace_mode="debug")

    rows_1 = _echo_rows(echo_1)
    rows_2 = _echo_rows(echo_2)
    rows_3 = _echo_rows(echo_3)
    sensory_1 = _rows_by_kind(rows_1, "sensory_echo")
    thought_2 = _rows_by_kind(rows_2, "thought_echo")
    copy_1 = _copy_rows(rows_1)

    text_energy_1 = _max_energy(rows_1, kind="sensory_echo", modality="text")
    text_energy_2 = _max_energy(rows_2, kind="sensory_echo", modality="text")
    text_energy_3 = _max_energy(rows_3, kind="sensory_echo", modality="text")

    payload = {
        "schema_id": "p1j13_short_term_echo_multimodal/v1",
        "output_dir": str(root),
        "input_text": input_text,
        "input_tick": int(input_trace.get("tick_index", -1) or -1),
        "audio_phrase": str(audio_info.get("phrase", "") or ""),
        "echo_ticks": [
            {
                "tick_index": int(trace.get("tick_index", -1) or -1),
                "echo_count": int((trace.get("short_term_echo", {}) or {}).get("echo_count", 0) or 0),
                "source_counts": dict((trace.get("short_term_echo", {}) or {}).get("source_counts", {}) or {}),
                "items_preview": list((trace.get("short_term_echo", {}) or {}).get("items_preview", []) or [])[:8],
            }
            for trace in (echo_1, echo_2, echo_3)
        ],
        "energy_curve": {
            "text_sensory_echo": [round(text_energy_1, 4), round(text_energy_2, 4), round(text_energy_3, 4)],
        },
        "pass_conditions": {
            "sensory_echo_after_blank_tick": bool(sensory_1),
            "text_echo_present": _has_modality(copy_1, "text"),
            "vision_echo_present": _has_modality(copy_1, "vision"),
            "audio_echo_present": _has_modality(copy_1, "audio"),
            "text_sensory_echo_present": _has_modality(copy_1, "text", kind="sensory_echo"),
            "audio_sensory_echo_present": _has_modality(copy_1, "audio", kind="sensory_echo"),
            "vision_payload_retained": _has_payload_modality(sensory_1, "vision"),
            "audio_payload_retained": _has_payload_modality(sensory_1, "audio"),
            "thought_echo_present": bool(thought_2),
            "not_new_external_marked": bool(copy_1) and all(bool((row.get("anchor_meta", {}) or {}).get("not_new_external_input", False)) for row in copy_1),
            "echo_not_recorded_as_current_input": not any(str(row.get("source_type", "") or "") in {"external_text", "vision_numeric", "audio_numeric"} for row in rows_1),
            "text_energy_decays": text_energy_1 > text_energy_2 > text_energy_3 > 0.0,
        },
    }
    (root / "p1j13_short_term_echo_multimodal_latest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return payload


if __name__ == "__main__":
    result = run_p1j13_short_term_echo_multimodal()
    print(json.dumps(result["pass_conditions"], ensure_ascii=False, indent=2))
