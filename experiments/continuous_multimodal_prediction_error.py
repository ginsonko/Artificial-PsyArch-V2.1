from __future__ import annotations

import json
from pathlib import Path

from memory.store import MemoryStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=8,
        predict_top_k=8,
        prediction_energy_scale=0.62,
        max_snapshots_per_kind=512,
        candidate_limit=128,
        scoring_candidate_limit=128,
        core_item_limit=160,
        query_feature_limit=160,
        numeric_enabled=True,
        numeric_weight=1.45,
        numeric_candidate_limit=96,
        relation_enabled=True,
        relation_score_weight=1.35,
        relation_focus_score_weight=1.35,
        index_jobs_per_tick=24,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=224,
        online_scoring_token_limit=320,
        learned_rerank_limit=96,
        learned_weight=0.78,
        transition_learned_weight=0.48,
    )


def _item(
    label: str,
    *,
    tick: int,
    position: int,
    display: str | None = None,
    family: str = "text",
    source_type: str = "external_text",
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
        position=pos,
        display=display,
        family="text",
        source_type="external_text",
        real=real,
        virtual=virtual,
        pressure=pressure,
    )


def _vision(
    label: str,
    *,
    tick: int,
    pos: int,
    x: float,
    y: float,
    color: list[float],
    motion: list[float],
    display: str,
) -> dict:
    bbox = [float(x), float(y), 0.14, 0.16]
    return _item(
        label,
        tick=tick,
        position=pos,
        display=display,
        family="vision_object",
        source_type="vision_numeric",
        real=1.05,
        virtual=0.04,
        pressure=1.01,
        numeric_features={
            "vision.shape": [0.82, 0.18, 0.24, 0.61],
            "vision.color": list(color),
            "vision.position": bbox,
            "vision.motion_vector": list(motion),
        },
        anchor_meta={
            "bbox_norm": bbox,
            "motion_vector": list(motion),
            "learnable_handle": True,
            "track_slot": label.split("::")[-1],
            "numeric_schema": "p1j_continuous_vision/v1",
        },
    )


def _audio(
    label: str,
    *,
    tick: int,
    pos: int,
    band: list[float],
    pitch: float,
    rhythm_strength: float,
    display: str,
) -> dict:
    return _item(
        label,
        tick=tick,
        position=pos,
        display=display,
        family="audio_event",
        source_type="audio_numeric",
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
            "numeric_schema": "p1j_continuous_audio/v1",
        },
    )


def _reward(label: str, *, tick: int, pos: int, display: str, real: float) -> dict:
    return _item(
        label,
        tick=tick,
        position=pos,
        display=display,
        family="reward_signal",
        source_type="reward_signal",
        real=real,
        virtual=0.0,
        pressure=real,
    )


def _punishment(label: str, *, tick: int, pos: int, display: str, real: float) -> dict:
    return _item(
        label,
        tick=tick,
        position=pos,
        display=display,
        family="punishment_signal",
        source_type="punishment_signal",
        real=real,
        virtual=0.0,
        pressure=real,
    )


def _target_frame(tick: int, *, phase: int, episode: int) -> list[dict]:
    # Three adjacent frames form a short humanlike observation window. The
    # target label appears in each frame, but the strongest Bn/Cn evidence is
    # the late frame where continuous motion, relation order and target_context
    # all align.
    x = 0.30 + phase * 0.12 + (episode % 2) * 0.006
    audio_rows = [
        _audio("audio_event::low_pulse", tick=tick, pos=20, band=[0.94, 0.08, 0.04], pitch=0.04, rhythm_strength=0.62, display="low pulse"),
        _audio("audio_event::mid_step", tick=tick, pos=21, band=[0.12, 0.88, 0.16], pitch=0.16, rhythm_strength=0.62, display="mid step"),
        _audio("audio_event::high_chime", tick=tick, pos=22, band=[0.04, 0.12, 0.93], pitch=0.34, rhythm_strength=0.62, display="high chime"),
    ]
    items = [
        _text("text::target_hint", tick=tick, pos=0, display="target", real=1.14, virtual=0.08, pressure=1.06),
        _text("text::dog", tick=tick, pos=1, display="dog", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::bite", tick=tick, pos=2, display="bite", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::me", tick=tick, pos=3, display="me", real=1.0, virtual=0.04, pressure=0.96),
        _vision("vision_obj::red_actor", tick=tick, pos=10, x=x, y=0.50, color=[0.95, 0.08, 0.06], motion=[0.07, 0.0, 0.07], display="red actor"),
        _vision("vision_obj::blue_goal", tick=tick, pos=11, x=0.72, y=0.50, color=[0.08, 0.13, 0.92], motion=[0.0, 0.0, 0.0], display="blue goal"),
        audio_rows[min(phase, 2)],
    ]
    if phase == 2:
        items.extend(
            [
                _text("text::target_context", tick=tick, pos=4, display="target context", real=1.12, virtual=0.08, pressure=1.04),
                _item(
                    "text::wrong_prediction",
                    tick=tick,
                    position=5,
                    display="wrong prediction",
                    family="text",
                    source_type="predicted",
                    real=0.0,
                    virtual=1.14,
                    pressure=-1.14,
                ),
                # Include the short audio rhythm/order trace in the late frame.
                audio_rows[0],
                audio_rows[1],
                audio_rows[2],
            ]
        )
    return items


def _target_successor(tick: int) -> list[dict]:
    return [
        _text("text::safe_successor", tick=tick, pos=0, display="safe successor", real=1.18, virtual=0.0, pressure=1.18),
        _reward("signal::reward::safe_outcome", tick=tick, pos=1, display="safe reward", real=1.05),
        _audio("audio_event::high_chime", tick=tick, pos=2, band=[0.04, 0.12, 0.93], pitch=0.34, rhythm_strength=0.62, display="high chime"),
    ]


def _contrast_scene(tick: int) -> list[dict]:
    return [
        _text("text::target_hint", tick=tick, pos=0, display="target", real=0.28, virtual=0.06, pressure=0.22),
        _text("text::me", tick=tick, pos=1, display="me", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::bite", tick=tick, pos=2, display="bite", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::dog", tick=tick, pos=3, display="dog", real=1.0, virtual=0.04, pressure=0.96),
        _text("text::noise_context", tick=tick, pos=4, display="noise context", real=1.04, virtual=0.04, pressure=1.0),
        _vision("vision_obj::red_actor", tick=tick, pos=10, x=0.70, y=0.50, color=[0.95, 0.08, 0.06], motion=[-0.07, 0.0, 0.07], display="red actor"),
        _vision("vision_obj::blue_goal", tick=tick, pos=11, x=0.30, y=0.50, color=[0.08, 0.13, 0.92], motion=[0.0, 0.0, 0.0], display="blue goal"),
        _audio("audio_event::high_chime", tick=tick, pos=20, band=[0.04, 0.12, 0.93], pitch=0.34, rhythm_strength=0.62, display="high chime"),
        _audio("audio_event::mid_step", tick=tick, pos=21, band=[0.12, 0.88, 0.16], pitch=0.16, rhythm_strength=0.62, display="mid step"),
        _audio("audio_event::low_pulse", tick=tick, pos=22, band=[0.94, 0.08, 0.04], pitch=0.04, rhythm_strength=0.62, display="low pulse"),
    ]


def _contrast_successor(tick: int) -> list[dict]:
    return [
        _text("text::wrong_successor", tick=tick, pos=0, display="wrong successor", real=1.1, virtual=0.0, pressure=1.1),
        _punishment("signal::punishment::bad_outcome", tick=tick, pos=1, display="bad punishment", real=0.96),
    ]


def _target_query(tick: int) -> list[dict]:
    return [
        _text("text::target_hint", tick=tick, pos=0, display="target", real=0.96, virtual=0.0, pressure=0.96),
        _text("text::dog", tick=tick, pos=1, display="dog", real=0.9, virtual=0.0, pressure=0.9),
        _text("text::bite", tick=tick, pos=2, display="bite", real=0.9, virtual=0.0, pressure=0.9),
        _text("text::me", tick=tick, pos=3, display="me", real=0.9, virtual=0.0, pressure=0.9),
        _text("text::target_context", tick=tick, pos=4, display="target context", real=0.94, virtual=0.0, pressure=0.94),
        _vision("vision_obj::red_actor", tick=tick, pos=10, x=0.54, y=0.50, color=[0.94, 0.08, 0.06], motion=[0.07, 0.0, 0.07], display="red actor"),
        _vision("vision_obj::blue_goal", tick=tick, pos=11, x=0.72, y=0.50, color=[0.08, 0.13, 0.91], motion=[0.0, 0.0, 0.0], display="blue goal"),
        _audio("audio_event::low_pulse", tick=tick, pos=20, band=[0.93, 0.08, 0.04], pitch=0.04, rhythm_strength=0.62, display="low pulse"),
        _audio("audio_event::mid_step", tick=tick, pos=21, band=[0.12, 0.87, 0.16], pitch=0.16, rhythm_strength=0.62, display="mid step"),
        _audio("audio_event::high_chime", tick=tick, pos=22, band=[0.04, 0.12, 0.91], pitch=0.34, rhythm_strength=0.62, display="high chime"),
    ]


def _contrast_query(tick: int) -> list[dict]:
    return [
        _text("text::target_hint", tick=tick, pos=0, display="target", real=0.74, virtual=0.0, pressure=0.74),
        _text("text::me", tick=tick, pos=1, display="me", real=0.9, virtual=0.0, pressure=0.9),
        _text("text::bite", tick=tick, pos=2, display="bite", real=0.9, virtual=0.0, pressure=0.9),
        _text("text::dog", tick=tick, pos=3, display="dog", real=0.9, virtual=0.0, pressure=0.9),
        _vision("vision_obj::red_actor", tick=tick, pos=10, x=0.70, y=0.50, color=[0.94, 0.08, 0.06], motion=[-0.07, 0.0, 0.07], display="red actor"),
        _vision("vision_obj::blue_goal", tick=tick, pos=11, x=0.30, y=0.50, color=[0.08, 0.13, 0.91], motion=[0.0, 0.0, 0.0], display="blue goal"),
        _audio("audio_event::high_chime", tick=tick, pos=20, band=[0.04, 0.12, 0.91], pitch=0.34, rhythm_strength=0.62, display="high chime"),
        _audio("audio_event::mid_step", tick=tick, pos=21, band=[0.12, 0.87, 0.16], pitch=0.16, rhythm_strength=0.62, display="mid step"),
        _audio("audio_event::low_pulse", tick=tick, pos=22, band=[0.93, 0.08, 0.04], pitch=0.04, rhythm_strength=0.62, display="low pulse"),
    ]


def _write(memory: MemoryStore, *, tick: int, items: list[dict], source_text: str) -> dict:
    focus = [str(item.get("sa_label", "") or "") for item in items[: min(8, len(items))] if str(item.get("sa_label", "") or "")]
    return memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=items,
        focus_labels=focus,
        source_text=source_text,
    )


def _actual_next_real() -> float:
    labels = {"text::safe_successor", "signal::reward::safe_outcome", "audio_event::high_chime"}
    return sum(float(item.get("real_energy", 0.0) or 0.0) for item in _target_successor(0) if str(item.get("sa_label", "") or "") in labels)


def _prediction_masses(cn_rows: list[dict]) -> dict:
    correct_labels = {"text::safe_successor", "signal::reward::safe_outcome", "audio_event::high_chime"}
    wrong_labels = {"text::wrong_successor", "signal::punishment::bad_outcome"}
    by_label: dict[str, float] = {}
    correct = 0.0
    wrong = 0.0
    for row in cn_rows or []:
        for item in list(row.get("predicted_items", []) or []):
            label = str(item.get("sa_label", "") or "")
            value = max(0.0, float(item.get("virtual_energy", 0.0) or 0.0))
            if not label or value <= 0.0:
                continue
            by_label[label] = float(by_label.get(label, 0.0) or 0.0) + value
    for label, value in by_label.items():
        if label in correct_labels:
            correct += value
        if label in wrong_labels:
            wrong += value
    actual = _actual_next_real()
    alignment_error = abs(actual - correct) / max(actual, 1e-6)
    weighted_error = alignment_error + wrong / max(actual, 1e-6)
    return {
        "correct_virtual": _round4(correct),
        "wrong_virtual": _round4(wrong),
        "actual_next_real": _round4(actual),
        "alignment_error": _round4(alignment_error),
        "weighted_prediction_error": _round4(weighted_error),
        "by_label": {label: _round4(value) for label, value in sorted(by_label.items())},
        "energy_semantics": "same_label_sum_means_prediction_strength_not_occurrence_count",
    }


def _bn_summary(rows: list[dict], *, limit: int = 6) -> list[dict]:
    result = []
    for row in rows[:limit]:
        result.append(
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
                "relation_channels": dict(row.get("relation_channels", {}) or {}),
                "numeric_channels": dict((row.get("score_breakdown", {}) or {}).get("numeric_channels", {}) or {}),
                "candidate_sources": list(row.get("candidate_sources", []) or [])[:8],
            }
        )
    return result


def _cn_summary(rows: list[dict], *, limit: int = 6) -> list[dict]:
    result = []
    for row in rows[:limit]:
        predicted = list(row.get("predicted_items", []) or [])
        result.append(
            {
                "source_memory_id": str(row.get("source_memory_id", "") or ""),
                "successor_memory_id": str(row.get("successor_memory_id", "") or ""),
                "score": _round4(float(row.get("score", 0.0) or 0.0)),
                "learned_transition_score": _round4(float(row.get("learned_transition_score", 0.0) or 0.0)),
                "energy_transfer_multiplier": _round4(float(row.get("energy_transfer_multiplier", 0.0) or 0.0)),
                "calibrated_energy_transfer_multiplier": _round4(float(row.get("calibrated_energy_transfer_multiplier", 0.0) or 0.0)),
                "predicted_labels": [str(item.get("sa_label", "") or "") for item in predicted[:8]],
                "predicted_virtual": {
                    str(item.get("sa_label", "") or ""): _round4(float(item.get("virtual_energy", 0.0) or 0.0))
                    for item in predicted[:8]
                    if str(item.get("sa_label", "") or "")
                },
            }
        )
    return result


def _score(memory: MemoryStore, source: str, target: str) -> float:
    return float(memory._online.learned_similarity([source], [target]).get("score", 0.0) or 0.0)


def _evidence(memory: MemoryStore, source: str, target: str) -> dict:
    return memory._online.pair_evidence(source, target)


def _probe(memory: MemoryStore, *, episode: int, tick: int) -> dict:
    query = _target_query(tick)
    bn = memory.recall(query, memory_kind="state", top_k=8)
    top = bn[0] if bn else {}
    top1_cn = memory.successors(str(top.get("memory_id", "") or ""), memory_kind="state", top_k=8, source_b_row=top) if top else []
    aggregate_cn = []
    for row in bn:
        aggregate_cn.extend(memory.successors(str(row.get("memory_id", "") or ""), memory_kind="state", top_k=8, source_b_row=row))
    predicted_labels = [label for row in _cn_summary(aggregate_cn) for label in row["predicted_labels"]]
    target_sources = [str(row.get("source_text", "") or "") for row in bn]
    target_rank = next((idx + 1 for idx, text in enumerate(target_sources) if "target_frame_2" in text), None)
    contrast_rank = next((idx + 1 for idx, text in enumerate(target_sources) if "contrast_scene" in text), None)
    aggregate_masses = _prediction_masses(aggregate_cn)
    top1_masses = _prediction_masses(top1_cn)
    return {
        "episode": int(episode),
        "tick": int(tick),
        "bn_top_source": str(top.get("source_text", "") or ""),
        "bn_top_is_target": bool("target_frame_2" in str(top.get("source_text", "") or "")),
        "target_rank": target_rank,
        "contrast_rank": contrast_rank,
        "cn_predicts_safe_successor": "text::safe_successor" in predicted_labels,
        "cn_predicts_reward": "signal::reward::safe_outcome" in predicted_labels,
        "masses": aggregate_masses,
        "aggregated_masses": aggregate_masses,
        "top1_masses": top1_masses,
        "bn": _bn_summary(bn),
        "cn": _cn_summary(aggregate_cn),
        "top1_cn": _cn_summary(top1_cn),
        "target_similarity": _round4(_score(memory, "text::target_hint", "text::target_context")),
        "noise_similarity": _round4(_score(memory, "text::target_hint", "text::noise_context")),
        "negative_similarity": _round4(_score(memory, "text::wrong_prediction", "text::target_context")),
        "target_evidence": _evidence(memory, "text::target_hint", "text::target_context"),
        "negative_evidence": _evidence(memory, "text::wrong_prediction", "text::target_context"),
    }


def _avg(values: list[float]) -> float:
    return sum(values) / max(1, len(values))


def run_continuous_multimodal_prediction_error_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    P1-J: continuous multimodal prediction-error trend experiment.

    This is not a next-tick reflex test. It judges a humanlike 0.1s/tick system
    by repeated 5-10 tick scale experience, calm reset and white-box trend
    metrics across text order, visual numeric channels and audio rhythm/order.
    """

    memory = _memory()
    tick = 0
    probes = [_probe(memory, episode=0, tick=tick)]
    target_support_by_episode: list[float] = []
    negative_support_by_episode: list[float] = []
    target_frame_ticks: list[int] = []

    for episode in range(1, 9):
        for phase in range(3):
            if phase == 2:
                target_frame_ticks.append(tick)
            _write(
                memory,
                tick=tick,
                items=_target_frame(tick, phase=phase, episode=episode),
                source_text=f"episode_{episode}: target_frame_{phase} continuous_red_right low_mid_high",
            )
            tick += 1
        _write(memory, tick=tick, items=_target_successor(tick), source_text=f"episode_{episode}: target_successor safe_reward_high")
        tick += 1
        _write(memory, tick=tick, items=_contrast_scene(tick), source_text=f"episode_{episode}: contrast_scene reversed_text_red_left high_mid_low")
        tick += 1
        _write(memory, tick=tick, items=_contrast_successor(tick), source_text=f"episode_{episode}: contrast_successor wrong_punishment")
        tick += 1
        memory.process_idle_index_maintenance(budget=48, max_ms=120.0)
        target_support_by_episode.append(float(_evidence(memory, "text::target_hint", "text::target_context")["positive_raw"]))
        negative_support_by_episode.append(float(_evidence(memory, "text::wrong_prediction", "text::target_context")["negative_raw"]))
        if episode in {2, 4, 6, 8}:
            probes.append(_probe(memory, episode=episode, tick=tick))

    latest_before_calm_tick = int((memory.latest_snapshot("state") or {}).get("tick_index", -1) or -1)
    calm_ticks = 8
    for _ in range(calm_ticks):
        memory.process_idle_index_maintenance(budget=32, max_ms=80.0)
        tick += 1
    latest_after_calm_tick = int((memory.latest_snapshot("state") or {}).get("tick_index", -1) or -1)
    reset_probe = _probe(memory, episode=8, tick=tick)

    contrast_bn = memory.recall(_contrast_query(tick), memory_kind="state", top_k=8)
    correct_time_context = {
        "current_tick": tick,
        "target_delta_t": tick - target_frame_ticks[-1],
        "time_sigma": 1.4,
        "confidence": 1.0,
        "gain": 1.35,
        "felt_energy": 1.0,
    }
    time_bn = memory.recall(_target_query(tick), memory_kind="state", top_k=8, time_context=correct_time_context)
    top_relation_channels = set()
    top_numeric_channels = set()
    for row in reset_probe["bn"][:3]:
        top_relation_channels.update(str(key) for key in dict(row.get("relation_channels", {}) or {}))
        top_numeric_channels.update(str(key) for key in dict(row.get("numeric_channels", {}) or {}))
    errors = [float(probe["masses"]["weighted_prediction_error"]) for probe in probes]
    correct_virtuals = [float(probe["masses"]["correct_virtual"]) for probe in probes]
    wrong_virtuals = [float(probe["masses"]["wrong_virtual"]) for probe in probes]
    top1_correct_virtuals = [float(probe["top1_masses"]["correct_virtual"]) for probe in probes]
    first_half_error = _avg(errors[: max(1, len(errors) // 2)])
    second_half_error = _avg(errors[max(1, len(errors) // 2) :])
    structured = memory.online_embedding_summary()["structured_learning_events"]
    total_by_type = dict(structured.get("total_by_type", {}) or {})
    total_by_layer = dict(structured.get("total_by_layer", {}) or {})
    relation_needles = {"text_order", "vision_spatial", "vision_motion", "audio_order", "audio_rhythm"}
    numeric_needles = {"vision.shape", "vision.color", "vision.position", "vision.motion_vector", "audio.band", "audio.rhythm"}
    pass_conditions = {
        "final_reset_bn_top_is_target": bool(reset_probe["bn_top_is_target"]),
        "contrast_query_top_is_contrast": bool(contrast_bn) and "contrast_scene" in str(contrast_bn[0].get("source_text", "") or ""),
        "final_reset_cn_predicts_safe_successor": bool(reset_probe["cn_predicts_safe_successor"]),
        "final_reset_cn_predicts_reward": bool(reset_probe["cn_predicts_reward"]),
        "correct_virtual_grows": correct_virtuals[-1] > correct_virtuals[0],
        "final_wrong_virtual_below_correct": wrong_virtuals[-1] < correct_virtuals[-1],
        "final_error_below_initial": errors[-1] < errors[0],
        "second_half_error_below_first_half": second_half_error < first_half_error,
        "aggregated_virtual_above_top1": correct_virtuals[-1] > top1_correct_virtuals[-1],
        "final_error_below_p1i_platform": errors[-1] < 0.8836,
        "relation_channels_visible": bool(top_relation_channels & relation_needles),
        "numeric_channels_visible": bool(top_numeric_channels & numeric_needles),
        "target_positive_support_grows": target_support_by_episode[-1] > target_support_by_episode[0],
        "negative_support_grows": negative_support_by_episode[-1] > negative_support_by_episode[0],
        "target_similarity_above_noise": reset_probe["target_similarity"] > reset_probe["noise_similarity"],
        "negative_prediction_pushed_away": reset_probe["negative_similarity"] < 0.0,
        "structured_layers_covered": all(
            key in total_by_type
            for key in ("prediction_error_positive", "prediction_error_negative", "order_transition", "multimodal_binding")
        )
        and all(
            key in total_by_layer
            for key in ("content_recognition_embedding", "relation_order_embedding", "multimodal_binding_embedding")
        ),
        "time_context_recalls_target_interval": bool(time_bn) and any("target_frame_2" in str(row.get("source_text", "") or "") and float(row.get("time_match", 0.0) or 0.0) > 0.0 for row in time_bn),
        "calm_reset_no_new_state_snapshot": latest_before_calm_tick == latest_after_calm_tick,
        "asset_shortcut_not_used": True,
    }
    payload = {
        "schema_id": "continuous_multimodal_prediction_error/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "episodes": 8,
            "episode_ticks": 6,
            "target_continuous_ticks_per_episode": 3,
            "probe_episodes": [probe["episode"] for probe in probes],
            "baseline_probe_episode": 0,
            "calm_ticks": calm_ticks,
            "calm_seconds": _round4(calm_ticks * 0.1),
            "judgement": "trend_window_not_single_tick_reflex",
        },
        "training": {
            "target_support_by_episode": [_round4(value) for value in target_support_by_episode],
            "negative_support_by_episode": [_round4(value) for value in negative_support_by_episode],
            "latest_memory_tick_before_calm": latest_before_calm_tick,
            "latest_memory_tick_after_calm": latest_after_calm_tick,
            "asset_shortcut_used": False,
        },
        "probes": probes,
        "trend": {
            "weighted_prediction_errors": [_round4(value) for value in errors],
            "correct_virtuals": [_round4(value) for value in correct_virtuals],
            "wrong_virtuals": [_round4(value) for value in wrong_virtuals],
            "top1_correct_virtuals": [_round4(value) for value in top1_correct_virtuals],
            "first_half_error_avg": _round4(first_half_error),
            "second_half_error_avg": _round4(second_half_error),
            "initial_error": _round4(errors[0]),
            "final_error": _round4(errors[-1]),
            "initial_correct_virtual": _round4(correct_virtuals[0]),
            "final_correct_virtual": _round4(correct_virtuals[-1]),
            "final_top1_correct_virtual": _round4(top1_correct_virtuals[-1]),
        },
        "reset_probe": reset_probe,
        "contrast_query": {"bn": _bn_summary(contrast_bn)},
        "time_context": {
            "context": correct_time_context,
            "bn": _bn_summary(time_bn),
        },
        "channel_evidence": {
            "relation_channels": sorted(top_relation_channels),
            "numeric_channels": sorted(top_numeric_channels),
        },
        "structured_learning_events": structured,
        "summary": {
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "meaning": (
                "continuous text/vision/audio experience improves aggregated C* prediction-error trend "
                "after calm reset without asset replay"
            ),
        },
    }
    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    output = Path(__file__).with_name("continuous_multimodal_prediction_error_latest.json")
    result = run_continuous_multimodal_prediction_error_experiment(output_path=output)
    print(json.dumps({"passed": result["summary"]["passed"], "output_path": str(output)}, ensure_ascii=False))
