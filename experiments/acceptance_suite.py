from __future__ import annotations

import copy
import io
import math
import struct
import wave
from pathlib import Path

from core.runtime.engine import APV21Runtime


def _round4(value: float) -> float:
    return round(float(value), 4)


def _make_audio_wave_bytes(*, hz: float = 440.0, duration_ms: int = 220) -> bytes:
    sample_rate = 16000
    frame_count = max(1, int(sample_rate * duration_ms / 1000))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        frames = []
        for idx in range(frame_count):
            value = int(12000 * math.sin(2 * math.pi * hz * idx / sample_rate))
            frames.append(struct.pack("<h", value))
        wav.writeframes(b"".join(frames))
    return buf.getvalue()


def _clone_memory(source: APV21Runtime) -> APV21Runtime:
    runtime = APV21Runtime()
    runtime.memory = copy.deepcopy(source.memory)
    return runtime


def _bn_texts(trace: dict) -> list[str]:
    rows = []
    for row in trace.get("fast_system", {}).get("bn", []) or []:
        snapshot = dict(row.get("snapshot", {}) or {})
        snapshot_ref = dict(row.get("snapshot_ref", {}) or {})
        source_text = str(row.get("source_text", snapshot_ref.get("source_text", snapshot.get("source_text", ""))) or "")
        if source_text:
            rows.append(source_text)
    return rows


def run_synonym_bridge_experiment() -> dict:
    trainer = APV21Runtime()
    image_path = next((Path.cwd() / "legacy_apv2" / "evidence").rglob("*.png"))
    image_bytes = image_path.read_bytes()
    for _ in range(4):
        trainer.process_multimodal_tick("apple", image_bytes=image_bytes)
        trainer.process_multimodal_tick("malus", image_bytes=image_bytes)
    runtime = _clone_memory(trainer)
    trace = runtime.process_multimodal_tick("", image_bytes=image_bytes, memory_bootstrap=True)
    labels = [item.get("sa_label") for branch in trace.get("fast_system", {}).get("cn", []) for item in branch.get("predicted_items", [])]
    bn_texts = _bn_texts(trace)
    malus_in_bn = any("malus" in text for text in bn_texts)
    apple_in_bn = any("apple" in text for text in bn_texts)
    verdict = "pass" if malus_in_bn and apple_in_bn else "partial" if malus_in_bn or apple_in_bn else "fail"
    return {
        "experiment": "synonym_bridge",
        "verdict": verdict,
        "bn_texts": bn_texts[:6],
        "predicted_labels": labels[:12],
        "learned_summary": trace.get("learning", {}).get("online_embedding", {}),
        "explainability": {
            "fast_bn": trace.get("explainability", {}).get("fast_bn", []),
            "fast_cn": trace.get("explainability", {}).get("fast_cn", []),
        },
    }


def run_long_distance_dependency_experiment() -> dict:
    trainer = APV21Runtime()
    sequence = ["A", "mist", "stone", "cloud", "B"]
    for _ in range(6):
        for token in sequence:
            trainer.process_text_tick(token)
    runtime = _clone_memory(trainer)
    rows = []
    first_b_tick = None
    for token in ["A", "mist", "stone", "cloud", "", "", ""]:
        trace = runtime.process_text_tick(token, memory_bootstrap=(token == ""))
        predicted = [item.get("sa_label") for branch in trace.get("fast_system", {}).get("cn", []) for item in branch.get("predicted_items", [])]
        bn_texts = _bn_texts(trace)
        rows.append(
            {
                "input": token,
                "bn_texts": bn_texts[:5],
                "predicted_labels": predicted[:8],
                "focus_labels": list(trace.get("attention", {}).get("selected_labels", []) or []),
            }
        )
        if first_b_tick is None and ("text::B" in predicted or any("B" in text for text in bn_texts)):
            first_b_tick = len(rows) - 1
    verdict = "pass" if first_b_tick is not None and first_b_tick <= 5 else "partial" if first_b_tick is not None else "fail"
    return {
        "experiment": "long_distance_dependency",
        "verdict": verdict,
        "first_target_tick": first_b_tick,
        "rows": rows,
        "explainability": {
            "last_fast_bn": trace.get("explainability", {}).get("fast_bn", []),
            "last_fast_cn": trace.get("explainability", {}).get("fast_cn", []),
            "last_focus": trace.get("explainability", {}).get("focus", {}),
        },
    }


def run_yellow_apple_experiment() -> dict:
    runtime = APV21Runtime()
    image_path = next((Path.cwd() / "legacy_apv2" / "evidence").rglob("*.png"))
    image_bytes = image_path.read_bytes()
    audio_bytes = _make_audio_wave_bytes(hz=560.0)
    runtime.process_multimodal_tick("apple", image_bytes=image_bytes)
    runtime.process_multimodal_tick("banana", audio_bytes=audio_bytes)
    trace = runtime.process_multimodal_tick("yellow apple", image_bytes=image_bytes, audio_bytes=audio_bytes)
    snapshot = trace.get("state_pool", {}).get("snapshot", {}).get("items", [])
    vision_rows = [row for row in snapshot if str(row.get("sa_label", "") or "").startswith("vision")]
    audio_rows = [row for row in snapshot if str(row.get("sa_label", "") or "").startswith("audio")]
    verdict = "pass" if vision_rows and audio_rows else "partial" if vision_rows or audio_rows else "fail"
    return {
        "experiment": "yellow_apple",
        "verdict": verdict,
        "vision_count": len(vision_rows),
        "audio_count": len(audio_rows),
        "inner_vision": trace.get("multimodal", {}).get("inner_vision", {}),
        "inner_audio": trace.get("multimodal", {}).get("inner_audio", {}),
        "explainability": {
            "state_pool": trace.get("explainability", {}).get("state_pool", {}),
            "feelings": trace.get("explainability", {}).get("feelings", {}),
        },
    }


def run_slip_correction_experiment() -> dict:
    trainer = APV21Runtime()
    for _ in range(6):
        trainer.process_text_tick("3")
        trainer.process_text_tick("0")
        trainer.process_text_tick("3")
    runtime = _clone_memory(trainer)
    rows = []
    correction_observed = False
    revise_observed = False
    for token in ["0", "3", "", ""]:
        trace = runtime.process_text_tick(token, memory_bootstrap=(token == ""))
        text_output = dict(trace.get("text_output", {}) or {})
        revise_events = list(text_output.get("revision_events", []) or [])
        revise_now = bool(revise_events) or bool(text_output.get("revision_detected", False))
        summary = {
            "input": token,
            "selected_actions": [str(item.get("action_id", "") or "") for item in (trace.get("action", {}).get("selected_actions", []) or [])],
            "feelings": dict(trace.get("cognitive_feelings", {}).get("channels", {}) or {}),
            "bn_texts": _bn_texts(trace)[:4],
            "predicted_labels": [item.get("sa_label") for branch in trace.get("fast_system", {}).get("cn", []) for item in branch.get("predicted_items", [])][:8],
            "text_output": {
                "visible_text": str(text_output.get("visible_text", "") or ""),
                "recent_events": list(text_output.get("recent_events", []) or [])[:6],
                "revision_events": revise_events[:6],
                "revision_detected": bool(text_output.get("revision_detected", False)),
            },
        }
        rows.append(summary)
        revise_observed = revise_observed or revise_now
    if any("text::3" in row["predicted_labels"] for row in rows[2:]) and rows[0]["input"] == "0":
        correction_observed = True
    verdict = "pass" if (correction_observed and revise_observed) else "partial" if correction_observed else "fail"
    return {
        "experiment": "slip_correction",
        "verdict": verdict,
        "correction_observed": correction_observed,
        "revise_observed": revise_observed,
        "rows": rows,
        "explainability": {
            "last_action": trace.get("explainability", {}).get("action", {}),
            "last_feelings": trace.get("explainability", {}).get("feelings", {}),
            "last_text_output": trace.get("explainability", {}).get("text_output", {}),
        },
    }


def run_acceptance_suite() -> dict:
    results = [
        run_synonym_bridge_experiment(),
        run_long_distance_dependency_experiment(),
        run_yellow_apple_experiment(),
        run_slip_correction_experiment(),
    ]
    return {
        "schema_id": "apv21_acceptance_suite/v1",
        "results": results,
    }
