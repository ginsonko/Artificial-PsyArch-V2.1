from __future__ import annotations

import json
from pathlib import Path

from memory.store import MemoryStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=5,
        predict_top_k=3,
        prediction_energy_scale=0.5,
        max_snapshots_per_kind=32,
        candidate_limit=12,
        scoring_candidate_limit=12,
        numeric_enabled=True,
        numeric_weight=2.2,
        online_enabled=False,
    )


def _vision_item(label: str, *, shape: list[float], color: list[float], text: str, energy: float = 1.0) -> dict:
    return {
        "sa_label": label,
        "display_text": text,
        "source_type": "vision_numeric",
        "family": "vision_object",
        "real_energy": float(energy),
        "virtual_energy": 0.0,
        "cognitive_pressure": float(energy),
        "numeric_features": {
            "vision.shape": shape,
            "vision.color": color,
        },
        "anchor_meta": {
            "learnable_handle": True,
            "numeric_schema": "synthetic_vision_object/v1",
        },
    }


def run_numeric_multimodal_recall_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    Synthetic yellow-apple probe for channelized numeric recall.

    The query intentionally has apple-like shape and banana-like color. A correct
    numeric channel system should surface both memories with different channel
    explanations, without needing label overlap.
    """

    memory = _memory()
    apple_shape = [0.92, 0.08, 0.22, 0.04, 0.72, 0.18]
    apple_red = [0.95, 0.08, 0.05, 0.12]
    banana_shape = [0.22, 0.86, 0.12, 0.48, 0.18, 0.65]
    banana_yellow = [0.96, 0.86, 0.08, 0.18]
    block_shape = [0.08, 0.12, 0.94, 0.08, 0.08, 0.08]
    blue_color = [0.08, 0.12, 0.93, 0.10]

    memory.write_snapshot(
        tick_index=0,
        memory_kind="state",
        items=[_vision_item("vision_obj::red_apple_memory", shape=apple_shape, color=apple_red, text="red apple")],
        focus_labels=[],
        source_text="red apple memory",
    )
    memory.write_snapshot(
        tick_index=1,
        memory_kind="state",
        items=[_vision_item("vision_obj::yellow_banana_memory", shape=banana_shape, color=banana_yellow, text="yellow banana")],
        focus_labels=[],
        source_text="yellow banana memory",
    )
    memory.write_snapshot(
        tick_index=2,
        memory_kind="state",
        items=[_vision_item("vision_obj::blue_block_memory", shape=block_shape, color=blue_color, text="blue block")],
        focus_labels=[],
        source_text="blue block memory",
    )
    memory.process_idle_index_maintenance(budget=8, max_ms=50.0)

    yellow_apple_query = [
        _vision_item(
            "vision_obj::query_yellow_apple",
            shape=[0.91, 0.09, 0.23, 0.05, 0.70, 0.19],
            color=[0.94, 0.84, 0.09, 0.17],
            text="query yellow apple",
        )
    ]
    rows = memory.recall(yellow_apple_query, memory_kind="state", top_k=5)
    by_source = {str(row.get("source_text", "")): row for row in rows}
    apple = by_source.get("red apple memory", {})
    banana = by_source.get("yellow banana memory", {})
    block = by_source.get("blue block memory", {})

    apple_channels = dict(apple.get("score_breakdown", {}).get("numeric_channels", {}) or {})
    banana_channels = dict(banana.get("score_breakdown", {}).get("numeric_channels", {}) or {})
    block_channels = dict(block.get("score_breakdown", {}).get("numeric_channels", {}) or {})
    apple_shape_score = float(apple_channels.get("vision.shape", 0.0) or 0.0)
    apple_color_score = float(apple_channels.get("vision.color", 0.0) or 0.0)
    banana_shape_score = float(banana_channels.get("vision.shape", 0.0) or 0.0)
    banana_color_score = float(banana_channels.get("vision.color", 0.0) or 0.0)
    block_score = float(block.get("score_breakdown", {}).get("numeric_score", 0.0) or 0.0)

    pass_conditions = {
        "apple_recalled": bool(apple),
        "banana_recalled": bool(banana),
        "apple_shape_dominates_apple_color": apple_shape_score > apple_color_score,
        "banana_color_dominates_banana_shape": banana_color_score > banana_shape_score,
        "block_not_top": not rows or str(rows[0].get("source_text", "")) != "blue block memory",
        "channel_breakdown_visible": bool(apple_channels) and bool(banana_channels),
        "label_overlap_free": all(int(row.get("label_overlap", 0) or 0) == 0 for row in rows),
    }
    result = {
        "schema_id": "numeric_multimodal_recall/v1",
        "experiment": "synthetic_yellow_apple_channel_recall",
        "rows": [
            {
                "memory_id": row.get("memory_id"),
                "source_text": row.get("source_text"),
                "score": row.get("score"),
                "numeric_score": row.get("numeric_score"),
                "numeric_channels": row.get("score_breakdown", {}).get("numeric_channels", {}),
                "candidate_sources": row.get("candidate_sources", []),
                "label_overlap": row.get("label_overlap", 0),
            }
            for row in rows
        ],
        "interpretation": {
            "apple_shape_score": _round4(apple_shape_score),
            "apple_color_score": _round4(apple_color_score),
            "banana_shape_score": _round4(banana_shape_score),
            "banana_color_score": _round4(banana_color_score),
            "block_numeric_score": _round4(block_score),
        },
        "summary": {
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "numeric_index": memory.numeric_summary(),
        },
    }
    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    output = Path(__file__).with_name("numeric_multimodal_recall_latest.json")
    payload = run_numeric_multimodal_recall_experiment(output_path=output)
    print(json.dumps({"passed": payload["summary"]["passed"], "output_path": str(output)}, ensure_ascii=False))
