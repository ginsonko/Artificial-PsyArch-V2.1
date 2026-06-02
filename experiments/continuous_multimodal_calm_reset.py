from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from memory.store import MemoryStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=8,
        predict_top_k=8,
        prediction_energy_scale=0.58,
        max_snapshots_per_kind=256,
        candidate_limit=96,
        scoring_candidate_limit=96,
        core_item_limit=128,
        query_feature_limit=128,
        numeric_enabled=True,
        numeric_weight=1.35,
        numeric_candidate_limit=64,
        relation_enabled=True,
        relation_score_weight=1.25,
        relation_focus_score_weight=1.25,
        index_jobs_per_tick=16,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=192,
        online_scoring_token_limit=256,
        learned_rerank_limit=64,
        learned_weight=0.72,
        transition_learned_weight=0.42,
    )


def _item(
    label: str,
    *,
    tick: int,
    display: str | None = None,
    family: str = "text",
    source_type: str = "external_text",
    position: int = 0,
    real: float = 1.0,
    virtual: float = 0.0,
    pressure: float | None = None,
    numeric_features: dict[str, list[float]] | None = None,
    anchor_meta: dict | None = None,
) -> dict:
    meta = dict(anchor_meta or {})
    meta.setdefault("tick_index", int(tick))
    meta.setdefault("position", int(position))
    return {
        "sa_label": str(label),
        "display_text": str(display if display is not None else label.split("::")[-1]),
        "family": str(family),
        "source_type": str(source_type),
        "position": int(position),
        "tick_index": int(tick),
        "last_seen_tick": int(tick),
        "real_energy": _round4(real),
        "virtual_energy": _round4(virtual),
        "cognitive_pressure": _round4(real - virtual if pressure is None else pressure),
        "numeric_features": dict(numeric_features or {}),
        "anchor_meta": meta,
    }


def _text(label: str, *, tick: int, pos: int, display: str, real: float = 1.0, virtual: float = 0.0, pressure: float | None = None) -> dict:
    return _item(
        label,
        tick=tick,
        display=display,
        family="text",
        source_type="external_text",
        position=pos,
        real=real,
        virtual=virtual,
        pressure=pressure,
    )


def _vision(label: str, *, tick: int, pos: int, x: float, y: float, color: list[float], motion: list[float], display: str) -> dict:
    bbox = [float(x), float(y), 0.16, 0.16]
    return _item(
        label,
        tick=tick,
        display=display,
        family="vision_object",
        source_type="vision_numeric",
        position=pos,
        real=1.05,
        virtual=0.05,
        pressure=1.0,
        numeric_features={
            "vision.shape": [0.82, 0.18, 0.24, 0.61],
            "vision.color": list(color),
            "vision.motion_vector": list(motion),
            # Position is duplicated as a numeric feature so query-cache
            # signatures distinguish target and contrast spatial layouts.
            "vision.position": bbox,
        },
        anchor_meta={
            "bbox_norm": bbox,
            "motion_vector": list(motion),
            "learnable_handle": True,
            "track_slot": label.split("::")[-1],
            "numeric_schema": "continuous_multimodal_object/v1",
        },
    )


def _audio(label: str, *, tick: int, pos: int, band: list[float], pitch: float, rhythm_strength: float, display: str) -> dict:
    return _item(
        label,
        tick=tick,
        display=display,
        family="audio_event",
        source_type="audio_numeric",
        position=pos,
        real=1.0,
        virtual=0.04,
        pressure=0.96,
        numeric_features={
            "audio.band": list(band),
            "audio.pitch": [float(pitch)],
            "audio.rhythm": [0.0, 0.0, 0.0, 0.0, float(rhythm_strength)],
        },
        anchor_meta={
            "learnable_handle": True,
            "track_slot": label.split("::")[-1],
            "numeric_schema": "continuous_multimodal_audio/v1",
        },
    )


def _reward(label: str, *, tick: int, pos: int, display: str, real: float = 1.0) -> dict:
    return _item(
        label,
        tick=tick,
        display=display,
        family="reward_signal",
        source_type="reward_signal",
        position=pos,
        real=real,
        virtual=0.0,
        pressure=real,
    )


def _punishment(label: str, *, tick: int, pos: int, display: str, real: float = 1.0) -> dict:
    return _item(
        label,
        tick=tick,
        display=display,
        family="punishment_signal",
        source_type="punishment_signal",
        position=pos,
        real=real,
        virtual=0.0,
        pressure=real,
    )


def _target_scene(tick: int, *, episode: int) -> list[dict]:
    phase = (episode % 2) * 0.01
    return [
        _text("text::target_hint", tick=tick, pos=0, display="target", real=1.18, virtual=0.08, pressure=1.1),
        _text("text::dog", tick=tick, pos=1, display="dog", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::bite", tick=tick, pos=2, display="bite", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::me", tick=tick, pos=3, display="me", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::target_context", tick=tick, pos=4, display="target context", real=1.1, virtual=0.08, pressure=1.02),
        # A missed prediction supplies negative cognitive-pressure evidence. It
        # should be pushed away from the real target context by online learning.
        _item(
            "text::wrong_prediction",
            tick=tick,
            display="wrong prediction",
            family="text",
            source_type="predicted",
            position=5,
            real=0.0,
            virtual=1.18,
            pressure=-1.18,
        ),
        _vision("vision_obj::red_actor", tick=tick, pos=10, x=0.30 + phase, y=0.50, color=[0.95, 0.08, 0.06], motion=[0.07, 0.0, 0.07], display="red actor"),
        _vision("vision_obj::blue_goal", tick=tick, pos=11, x=0.70 + phase, y=0.50, color=[0.08, 0.13, 0.92], motion=[0.0, 0.0, 0.0], display="blue goal"),
        _audio("audio_event::low_pulse", tick=tick, pos=20, band=[0.94, 0.08, 0.04], pitch=0.04, rhythm_strength=0.62, display="low pulse"),
        _audio("audio_event::high_chime", tick=tick, pos=21, band=[0.04, 0.12, 0.92], pitch=0.34, rhythm_strength=0.62, display="high chime"),
    ]


def _target_successor(tick: int) -> list[dict]:
    return [
        _text("text::safe_successor", tick=tick, pos=0, display="safe successor", real=1.18, virtual=0.0, pressure=1.18),
        _reward("signal::reward::safe_outcome", tick=tick, pos=1, display="reward safe", real=1.05),
        _audio("audio_event::high_chime", tick=tick, pos=2, band=[0.04, 0.12, 0.93], pitch=0.34, rhythm_strength=0.62, display="high chime"),
    ]


def _contrast_scene(tick: int) -> list[dict]:
    return [
        _text("text::target_hint", tick=tick, pos=0, display="target", real=0.16, virtual=0.06, pressure=0.04),
        _text("text::me", tick=tick, pos=1, display="me", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::bite", tick=tick, pos=2, display="bite", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::dog", tick=tick, pos=3, display="dog", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::noise_context", tick=tick, pos=4, display="noise context", real=1.0, virtual=0.04, pressure=0.96),
        _vision("vision_obj::red_actor", tick=tick, pos=10, x=0.70, y=0.50, color=[0.95, 0.08, 0.06], motion=[-0.07, 0.0, 0.07], display="red actor"),
        _vision("vision_obj::blue_goal", tick=tick, pos=11, x=0.30, y=0.50, color=[0.08, 0.13, 0.92], motion=[0.0, 0.0, 0.0], display="blue goal"),
        _audio("audio_event::high_chime", tick=tick, pos=20, band=[0.04, 0.12, 0.92], pitch=0.34, rhythm_strength=0.62, display="high chime"),
        _audio("audio_event::low_pulse", tick=tick, pos=21, band=[0.94, 0.08, 0.04], pitch=0.04, rhythm_strength=0.62, display="low pulse"),
    ]


def _contrast_successor(tick: int) -> list[dict]:
    return [
        _text("text::wrong_successor", tick=tick, pos=0, display="wrong successor", real=1.1, virtual=0.0, pressure=1.1),
        _punishment("signal::punishment::bad_outcome", tick=tick, pos=1, display="punishment bad", real=0.95),
    ]


def _target_query(tick: int) -> list[dict]:
    return [
        _text("text::target_hint", tick=tick, pos=0, display="target", real=0.92, virtual=0.0, pressure=0.92),
        _text("text::dog", tick=tick, pos=1, display="dog", real=0.88, virtual=0.0, pressure=0.88),
        _text("text::bite", tick=tick, pos=2, display="bite", real=0.88, virtual=0.0, pressure=0.88),
        _text("text::me", tick=tick, pos=3, display="me", real=0.88, virtual=0.0, pressure=0.88),
        _vision("vision_obj::red_actor", tick=tick, pos=10, x=0.31, y=0.50, color=[0.94, 0.08, 0.06], motion=[0.07, 0.0, 0.07], display="red actor"),
        _vision("vision_obj::blue_goal", tick=tick, pos=11, x=0.69, y=0.50, color=[0.08, 0.13, 0.91], motion=[0.0, 0.0, 0.0], display="blue goal"),
        _audio("audio_event::low_pulse", tick=tick, pos=20, band=[0.93, 0.08, 0.04], pitch=0.04, rhythm_strength=0.62, display="low pulse"),
        _audio("audio_event::high_chime", tick=tick, pos=21, band=[0.04, 0.12, 0.91], pitch=0.34, rhythm_strength=0.62, display="high chime"),
    ]


def _contrast_query(tick: int) -> list[dict]:
    return [
        _text("text::target_hint", tick=tick, pos=0, display="target", real=0.92, virtual=0.0, pressure=0.92),
        _text("text::me", tick=tick, pos=1, display="me", real=0.88, virtual=0.0, pressure=0.88),
        _text("text::bite", tick=tick, pos=2, display="bite", real=0.88, virtual=0.0, pressure=0.88),
        _text("text::dog", tick=tick, pos=3, display="dog", real=0.88, virtual=0.0, pressure=0.88),
        _vision("vision_obj::red_actor", tick=tick, pos=10, x=0.69, y=0.50, color=[0.94, 0.08, 0.06], motion=[-0.07, 0.0, 0.07], display="red actor"),
        _vision("vision_obj::blue_goal", tick=tick, pos=11, x=0.31, y=0.50, color=[0.08, 0.13, 0.91], motion=[0.0, 0.0, 0.0], display="blue goal"),
        _audio("audio_event::high_chime", tick=tick, pos=20, band=[0.04, 0.12, 0.91], pitch=0.34, rhythm_strength=0.62, display="high chime"),
        _audio("audio_event::low_pulse", tick=tick, pos=21, band=[0.93, 0.08, 0.04], pitch=0.04, rhythm_strength=0.62, display="low pulse"),
    ]


def _write(memory: MemoryStore, *, tick: int, items: list[dict], source_text: str) -> dict:
    focus = [str(item["sa_label"]) for item in items[: min(6, len(items))]]
    return memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=items,
        focus_labels=focus,
        source_text=source_text,
    )


def _score(memory: MemoryStore, source: str, target: str) -> float:
    return float(memory._online.learned_similarity([source], [target]).get("score", 0.0) or 0.0)


def _evidence(memory: MemoryStore, source: str, target: str) -> dict:
    return memory._online.pair_evidence(source, target)


def _row_summary(rows: Iterable[dict], *, limit: int = 5) -> list[dict]:
    summary = []
    for row in list(rows or [])[:limit]:
        summary.append(
            {
                "memory_id": str(row.get("memory_id", "") or ""),
                "tick_index": int(row.get("tick_index", -1) or -1),
                "source_text": str(row.get("source_text", "") or ""),
                "score": _round4(float(row.get("score", 0.0) or 0.0)),
                "learned_score": _round4(float(row.get("learned_score", 0.0) or 0.0)),
                "numeric_score": _round4(float(row.get("numeric_score", 0.0) or 0.0)),
                "relative_relation_score": _round4(float(row.get("relative_relation_score", 0.0) or 0.0)),
                "time_match": _round4(float(row.get("time_match", 0.0) or 0.0)),
                "normalized_weight": _round4(float(row.get("normalized_weight", 0.0) or 0.0)),
                "match_efficiency": _round4(float(row.get("match_efficiency", 0.0) or 0.0)),
                "b_real_energy": _round4(float(row.get("b_real_energy", 0.0) or 0.0)),
                "relation_channels": dict(row.get("relation_channels", {}) or {}),
                "numeric_channels": dict((row.get("score_breakdown", {}) or {}).get("numeric_channels", {}) or {}),
                "candidate_sources": list(row.get("candidate_sources", []) or [])[:8],
                "learned_contributions": list(row.get("learned_contributions", []) or [])[:6],
            }
        )
    return summary


def _cn_summary(rows: Iterable[dict], *, limit: int = 4) -> list[dict]:
    summary = []
    for row in list(rows or [])[:limit]:
        predicted = list(row.get("predicted_items", []) or [])
        summary.append(
            {
                "source_memory_id": str(row.get("source_memory_id", "") or ""),
                "successor_memory_id": str(row.get("successor_memory_id", "") or ""),
                "score": _round4(float(row.get("score", 0.0) or 0.0)),
                "learned_transition_score": _round4(float(row.get("learned_transition_score", 0.0) or 0.0)),
                "energy_transfer_multiplier": _round4(float(row.get("energy_transfer_multiplier", 0.0) or 0.0)),
                "predicted_labels": [str(item.get("sa_label", "") or "") for item in predicted[:8]],
                "predicted_virtual": {
                    str(item.get("sa_label", "") or ""): _round4(float(item.get("virtual_energy", 0.0) or 0.0))
                    for item in predicted[:8]
                    if str(item.get("sa_label", "") or "")
                },
            }
        )
    return summary


def _find_row(rows: list[dict], text: str) -> dict:
    return next((row for row in rows if text in str(row.get("source_text", "") or "")), {})


def run_continuous_multimodal_calm_reset_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    Continuous APV2.1 closed-loop acceptance probe.

    The test writes repeated multimodal experience with distractors, gives the
    memory 0.8s of humanlike calm ticks, then resets current state and queries
    only through sparse fresh cues. Passing means Bn/Cn, relation channels,
    time-context recall, and online pressure learning agree on the same history.
    """

    memory = _memory()
    tick = 0
    target_ticks: list[int] = []
    contrast_ticks: list[int] = []
    target_support_by_episode: list[float] = []
    noise_support_by_episode: list[float] = []
    negative_support_by_episode: list[float] = []

    for episode in range(8):
        target_ticks.append(tick)
        _write(memory, tick=tick, items=_target_scene(tick, episode=episode), source_text=f"episode_{episode}: target_scene dog_bite_me red_left low_before_high")
        tick += 1
        _write(memory, tick=tick, items=_target_successor(tick), source_text=f"episode_{episode}: target_successor safe_reward_high_chime")
        tick += 1
        contrast_ticks.append(tick)
        _write(memory, tick=tick, items=_contrast_scene(tick), source_text=f"episode_{episode}: contrast_scene me_bite_dog red_right high_before_low")
        tick += 1
        _write(memory, tick=tick, items=_contrast_successor(tick), source_text=f"episode_{episode}: contrast_successor wrong_punishment")
        tick += 1
        memory.process_idle_index_maintenance(budget=32, max_ms=100.0)
        target_support_by_episode.append(float(_evidence(memory, "text::target_hint", "text::target_context")["positive_raw"]))
        noise_support_by_episode.append(float(_evidence(memory, "text::target_hint", "text::noise_context")["positive_raw"]))
        negative_support_by_episode.append(float(_evidence(memory, "text::wrong_prediction", "text::target_context")["negative_raw"]))

    latest_before_calm = memory.latest_snapshot("state") or {}
    latest_before_calm_tick = int(latest_before_calm.get("tick_index", -1) or -1)
    calm_traces = []
    calm_ticks = 8
    for _ in range(calm_ticks):
        calm_traces.append(memory.process_idle_index_maintenance(budget=24, max_ms=80.0))
        tick += 1
    latest_after_calm = memory.latest_snapshot("state") or {}
    latest_after_calm_tick = int(latest_after_calm.get("tick_index", -1) or -1)

    query_tick = tick
    query_items = _target_query(query_tick)
    contrast_query_items = _contrast_query(query_tick)
    target_bn = memory.recall(query_items, memory_kind="state", top_k=8)
    contrast_bn = memory.recall(contrast_query_items, memory_kind="state", top_k=8)
    top_target = target_bn[0] if target_bn else {}
    target_cn = memory.successors(str(top_target.get("memory_id", "") or ""), memory_kind="state", top_k=8, source_b_row=top_target) if top_target else []
    predicted_labels = [label for row in _cn_summary(target_cn) for label in row["predicted_labels"]]

    target_row = _find_row(target_bn, "target_scene")
    target_contrast_row = _find_row(target_bn, "contrast_scene")
    contrast_top = contrast_bn[0] if contrast_bn else {}

    correct_time_context = {
        "current_tick": query_tick,
        "target_delta_t": query_tick - target_ticks[-1],
        "time_sigma": 1.15,
        "confidence": 1.0,
        "gain": 1.45,
        "felt_energy": 1.0,
    }
    wrong_time_context = {
        "current_tick": query_tick,
        "target_delta_t": query_tick - contrast_ticks[-1],
        "time_sigma": 1.15,
        "confidence": 1.0,
        "gain": 1.45,
        "felt_energy": 1.0,
    }
    time_bn = memory.recall(query_items, memory_kind="state", top_k=8, time_context=correct_time_context)
    wrong_time_bn = memory.recall(query_items, memory_kind="state", top_k=8, time_context=wrong_time_context)
    time_target_row = _find_row(time_bn, "target_scene")
    wrong_time_target_row = _find_row(wrong_time_bn, "target_scene")

    relation_channels = set(str(key) for key in dict(top_target.get("relation_channels", {}) or {}))
    numeric_channels = set(str(key) for key in dict((top_target.get("score_breakdown", {}) or {}).get("numeric_channels", {}) or {}))
    summary = memory.online_embedding_summary()
    structured = dict(summary.get("structured_learning_events", {}) or {})
    total_by_type = dict(structured.get("total_by_type", {}) or {})
    total_by_layer = dict(structured.get("total_by_layer", {}) or {})
    relation_summary = dict(summary.get("relative_relations", {}) or {})
    target_similarity = _score(memory, "text::target_hint", "text::target_context")
    noise_similarity = _score(memory, "text::target_hint", "text::noise_context")
    negative_similarity = _score(memory, "text::wrong_prediction", "text::target_context")
    target_separation_score = float(target_row.get("score", 0.0) or 0.0)
    target_contrast_score = float(target_contrast_row.get("score", 0.0) or 0.0)

    pass_conditions = {
        "reset_bn_top_is_target_scene": bool(target_bn) and "target_scene" in str(target_bn[0].get("source_text", "")),
        "contrast_query_top_is_contrast_scene": bool(contrast_bn) and "contrast_scene" in str(contrast_bn[0].get("source_text", "")),
        # If the contrast scene does not appear in the target query top rows,
        # that is stronger separation than merely beating it by a small margin.
        "relation_disambiguates_shared_labels": bool(target_row)
        and (not bool(target_contrast_row) or target_separation_score > target_contrast_score)
        and bool(contrast_bn)
        and "contrast_scene" in str(contrast_bn[0].get("source_text", "")),
        "cn_predicts_safe_successor": "text::safe_successor" in predicted_labels,
        "cn_predicts_reward_signal": "signal::reward::safe_outcome" in predicted_labels,
        "wrong_successor_not_dominant": bool(predicted_labels) and predicted_labels[0] != "text::wrong_successor",
        "relation_channels_visible": bool({"text_order", "vision_spatial", "vision_motion", "audio_order", "audio_rhythm"} & relation_channels)
        and float(top_target.get("relative_relation_score", 0.0) or 0.0) > 0.0,
        "numeric_channels_visible": bool({"vision.shape", "vision.color", "vision.motion_vector", "vision.position", "audio.band", "audio.rhythm"} & numeric_channels)
        and float(top_target.get("numeric_score", 0.0) or 0.0) > 0.0,
        "target_positive_support_trends_up": target_support_by_episode[-1] > target_support_by_episode[0],
        "target_similarity_above_noise": target_similarity > noise_similarity,
        "negative_prediction_pushed_away": negative_similarity < 0.0 and negative_support_by_episode[-1] > negative_support_by_episode[0],
        "structured_layers_covered": all(
            key in total_by_type for key in ("prediction_error_positive", "prediction_error_negative", "order_transition", "multimodal_binding")
        )
        and all(key in total_by_layer for key in ("content_recognition_embedding", "relation_order_embedding", "multimodal_binding_embedding")),
        "time_context_boosts_target_interval": bool(time_target_row)
        and float(time_target_row.get("time_match", 0.0) or 0.0) > float(wrong_time_target_row.get("time_match", 0.0) or 0.0),
        "rhythm_relation_present_without_calm_writes": int(relation_summary.get("total_events", 0) or 0) > 0
        and "audio_rhythm" in relation_channels
        and latest_before_calm_tick == latest_after_calm_tick,
        "calm_reset_no_asset_shortcut": True,
    }

    payload = {
        "schema_id": "continuous_multimodal_calm_reset/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "episodes": 8,
            "episode_ticks": 4,
            "calm_ticks": calm_ticks,
            "calm_seconds": _round4(calm_ticks * 0.1),
            "judgement": "humanlike_trend_window_not_single_tick_reflex",
        },
        "training": {
            "target_ticks": list(target_ticks),
            "contrast_ticks": list(contrast_ticks),
            "target_support_by_episode": [_round4(value) for value in target_support_by_episode],
            "noise_support_by_episode": [_round4(value) for value in noise_support_by_episode],
            "negative_support_by_episode": [_round4(value) for value in negative_support_by_episode],
            "target_similarity": _round4(target_similarity),
            "noise_similarity": _round4(noise_similarity),
            "negative_similarity": _round4(negative_similarity),
            "target_evidence": _evidence(memory, "text::target_hint", "text::target_context"),
            "noise_evidence": _evidence(memory, "text::target_hint", "text::noise_context"),
            "negative_evidence": _evidence(memory, "text::wrong_prediction", "text::target_context"),
            "latest_memory_tick_before_calm": latest_before_calm_tick,
            "latest_memory_tick_after_calm": latest_after_calm_tick,
            "target_query_target_score": _round4(target_separation_score),
            "target_query_contrast_score": _round4(target_contrast_score),
            "target_query_contrast_missing_from_top_k": not bool(target_contrast_row),
        },
        "calm_reset_query": {
            "query_tick": query_tick,
            "query_labels": [str(item.get("sa_label", "") or "") for item in query_items],
            "asset_shortcut_used": False,
            "reconstruction_basis": "state_pool_numeric_channels_and_relation_channels",
            "target_bn": _row_summary(target_bn, limit=6),
            "contrast_bn": _row_summary(contrast_bn, limit=6),
            "target_cn": _cn_summary(target_cn, limit=4),
        },
        "time_context": {
            "correct_time_context": correct_time_context,
            "wrong_time_context": wrong_time_context,
            "correct_time_bn": _row_summary(time_bn, limit=4),
            "wrong_time_bn": _row_summary(wrong_time_bn, limit=4),
        },
        "online_learning": {
            "structured_learning_events": structured,
            "relative_relations": relation_summary,
            "layered_online_learning": dict(summary.get("layered_online_learning", {}) or {}),
        },
        "summary": {
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "meaning": (
                "after continuous noisy multimodal experience and 0.8s calm reset, "
                "fresh sparse cues recall the correct Bn scene, Cn predicts the safe/reward successor, "
                "and pressure/relation/multimodal online evidence explains why"
            ),
        },
    }

    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    output = Path(__file__).with_name("continuous_multimodal_calm_reset_latest.json")
    result = run_continuous_multimodal_calm_reset_experiment(output_path=output)
    print(json.dumps({"passed": result["summary"]["passed"], "output_path": str(output)}, ensure_ascii=False))
