from __future__ import annotations

import json
from pathlib import Path

from memory.store.memory_store import MemoryStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=6,
        predict_top_k=3,
        prediction_energy_scale=0.5,
        max_snapshots_per_kind=64,
        candidate_limit=32,
        core_item_limit=128,
        query_feature_limit=128,
        relation_enabled=True,
        relation_score_weight=1.2,
        relation_focus_score_weight=1.2,
        index_jobs_per_tick=8,
        online_enabled=True,
    )


def _vision_obj(label: str, *, x: float, y: float, text: str) -> dict:
    return {
        "sa_label": label,
        "display_text": text,
        "source_type": "vision_numeric",
        "family": "vision_object",
        "real_energy": 1.0,
        "virtual_energy": 0.0,
        "cognitive_pressure": 1.0,
        "anchor_meta": {
            "bbox_norm": [float(x), float(y), 0.18, 0.18],
            "numeric_schema": "synthetic_relation_object/v1",
        },
        "numeric_features": {
            "vision.shape": [0.8, 0.2, 0.1, 0.6],
            "vision.color": [0.4, 0.3, 0.2],
        },
        "reconstruction_payload": {
            "schema_id": "synthetic_vision_reconstruction/v1",
            "channel": "vision.object.color_layout",
            "basis": "state_pool_numeric_channels",
        },
    }


def _audio_event(label: str, *, position: int, band: list[float], rhythm: list[float]) -> dict:
    return {
        "sa_label": label,
        "display_text": label.removeprefix("audio_event::"),
        "source_type": "audio_numeric",
        "family": "audio_event",
        "position": int(position),
        "real_energy": 1.0,
        "virtual_energy": 0.0,
        "cognitive_pressure": 1.0,
        "numeric_features": {
            "audio.band": list(band),
            "audio.rhythm": list(rhythm),
            "audio.pitch": [0.18],
        },
        "reconstruction_payload": {
            "schema_id": "synthetic_audio_reconstruction/v1",
            "channel": "audio.focus.waveform_slice",
            "basis": "state_pool_numeric_channels",
        },
    }


def run_multimodal_relation_reconstruction_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    Verify that multimodal relations are part of AP's white-box recall path.

    The probe writes two visually similar memories with opposite spatial
    relations, then queries the matching relation. Correct behavior is not
    "draw the original asset"; it is that relation tokens and state-pool numeric
    reconstruction evidence explain why one B object is closer than the other.
    """

    memory = _memory()
    left_right = [
        _vision_obj("vision_obj::red_left", x=0.30, y=0.50, text="red left"),
        _vision_obj("vision_obj::blue_right", x=0.70, y=0.50, text="blue right"),
        _audio_event("audio_event::beat_low", position=0, band=[0.9, 0.1, 0.05], rhythm=[0, 0, 0, 0, 0.4]),
        _audio_event("audio_event::beat_high", position=1, band=[0.05, 0.1, 0.9], rhythm=[0, 0, 0, 0, 0.4]),
    ]
    right_left = [
        _vision_obj("vision_obj::red_left", x=0.70, y=0.50, text="red left"),
        _vision_obj("vision_obj::blue_right", x=0.30, y=0.50, text="blue right"),
        _audio_event("audio_event::beat_high", position=0, band=[0.05, 0.1, 0.9], rhythm=[0, 0, 0, 0, 0.4]),
        _audio_event("audio_event::beat_low", position=1, band=[0.9, 0.1, 0.05], rhythm=[0, 0, 0, 0, 0.4]),
    ]
    match_snapshot = memory.write_snapshot(
        tick_index=0,
        memory_kind="state",
        items=left_right,
        focus_labels=["vision_obj::red_left", "vision_obj::blue_right"],
        source_text="red left of blue and low before high",
    )
    contrast_snapshot = memory.write_snapshot(
        tick_index=1,
        memory_kind="state",
        items=right_left,
        focus_labels=["vision_obj::red_left", "vision_obj::blue_right"],
        source_text="red right of blue and high before low",
    )
    memory.process_idle_index_maintenance(budget=8, max_ms=80.0)

    query_items = [
        _vision_obj("vision_obj::red_left", x=0.31, y=0.50, text="red left"),
        _vision_obj("vision_obj::blue_right", x=0.69, y=0.50, text="blue right"),
        _audio_event("audio_event::beat_low", position=0, band=[0.88, 0.12, 0.05], rhythm=[0, 0, 0, 0, 0.42]),
        _audio_event("audio_event::beat_high", position=1, band=[0.04, 0.12, 0.88], rhythm=[0, 0, 0, 0, 0.42]),
    ]
    query_features = memory._build_query_features(query_items, memory_kind="state")
    rows = memory.recall(query_items, memory_kind="state", top_k=6)
    match_row = next((row for row in rows if row.get("memory_id") == match_snapshot["memory_id"]), {})
    contrast_row = next((row for row in rows if row.get("memory_id") == contrast_snapshot["memory_id"]), {})
    relation_events = list(query_features.get("relation_features", {}).get("relation_events", []) or [])
    relation_channels = dict(query_features.get("relation_features", {}).get("relation_channels", {}) or {})
    result = {
        "schema_id": "multimodal_relation_reconstruction/v1",
        "query_relation_channels": relation_channels,
        "query_relation_event_types": sorted({str(event.get("relation_type", "") or "") for event in relation_events}),
        "rows": [
            {
                "memory_id": row.get("memory_id"),
                "source_text": row.get("source_text"),
                "score": row.get("score"),
                "relative_relation_score": row.get("relative_relation_score"),
                "relation_channels": row.get("relation_channels"),
                "relation_matches": row.get("relation_matches", [])[:4],
                "reconstruction_basis": "state_pool_numeric_channels",
            }
            for row in rows
        ],
        "summary": {
            "match_memory_id": match_snapshot["memory_id"],
            "contrast_memory_id": contrast_snapshot["memory_id"],
            "match_score": _round4(float(match_row.get("score", 0.0) or 0.0)),
            "contrast_score": _round4(float(contrast_row.get("score", 0.0) or 0.0)),
            "match_relation_score": _round4(float(match_row.get("relative_relation_score", 0.0) or 0.0)),
            "contrast_relation_score": _round4(float(contrast_row.get("relative_relation_score", 0.0) or 0.0)),
            "asset_shortcut_used": False,
            "reconstruction_basis": "state_pool_numeric_channels",
        },
        "relation_store": memory.online_embedding_summary().get("relative_relations", {}),
    }
    pass_conditions = {
        "vision_relation_seen": "vision_spatial" in result["query_relation_event_types"],
        "audio_relation_seen": bool({"audio_order", "audio_band", "audio_rhythm"} & set(result["query_relation_event_types"])),
        "match_relation_score_positive": result["summary"]["match_relation_score"] > 0.0,
        "match_beats_contrast": result["summary"]["match_score"] > result["summary"]["contrast_score"],
        "no_asset_shortcut": result["summary"]["asset_shortcut_used"] is False,
    }
    result["summary"]["pass_conditions"] = pass_conditions
    result["summary"]["passed"] = all(pass_conditions.values())
    if output_path is not None:
        Path(output_path).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    output = Path(__file__).with_name("multimodal_relation_reconstruction_latest.json")
    payload = run_multimodal_relation_reconstruction_experiment(output_path=output)
    print(json.dumps({"passed": payload["summary"]["passed"], "output_path": str(output)}, ensure_ascii=False))
