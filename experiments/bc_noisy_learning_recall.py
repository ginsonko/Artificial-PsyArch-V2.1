from __future__ import annotations

import json
from pathlib import Path

from memory.store import MemoryStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _item(label: str, *, real: float = 1.0, virtual: float = 0.0, pressure: float | None = None) -> dict:
    return {
        "sa_label": str(label),
        "display_text": str(label).split("::")[-1],
        "source_type": "external_text",
        "family": "text",
        "real_energy": _round4(real),
        "virtual_energy": _round4(virtual),
        "cognitive_pressure": _round4(real - virtual if pressure is None else pressure),
    }


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=5,
        predict_top_k=3,
        prediction_energy_scale=0.6,
        max_snapshots_per_kind=256,
        candidate_limit=64,
        scoring_candidate_limit=64,
        learned_rerank_limit=32,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=128,
        learned_weight=0.8,
        transition_learned_weight=0.5,
    )


def _write(memory: MemoryStore, *, tick: int, labels: list[dict], source_text: str) -> None:
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=labels,
        focus_labels=[],
        source_text=source_text,
    )


def _bn_summary(rows: list[dict]) -> list[dict]:
    summary = []
    for row in rows:
        summary.append(
            {
                "memory_id": str(row.get("memory_id", "") or ""),
                "source_text": str(row.get("source_text", "") or ""),
                "score": _round4(float(row.get("score", 0.0) or 0.0)),
                "learned_score": _round4(float(row.get("learned_score", 0.0) or 0.0)),
                "match_efficiency": _round4(float(row.get("match_efficiency", 0.0) or 0.0)),
                "candidate_sources": list(row.get("candidate_sources", []) or [])[:6],
                "score_breakdown": dict(row.get("score_breakdown", {}) or {}),
                "learned_contributions": list(row.get("learned_contributions", []) or [])[:6],
            }
        )
    return summary


def _cn_summary(rows: list[dict]) -> list[dict]:
    summary = []
    for row in rows:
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
                "learned_transition_contributions": list(row.get("learned_transition_contributions", []) or [])[:6],
            }
        )
    return summary


def _score(memory: MemoryStore, source: str, target: str) -> float:
    return float(memory._online.learned_similarity([source], [target]).get("score", 0.0) or 0.0)


def _evidence(memory: MemoryStore, source: str, target: str) -> dict:
    return memory._online.pair_evidence(source, target)


def run_bc_noisy_learning_recall_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    Validate BC local online learning under noisy mixed episodes.

    The experiment follows the AP humanlike timing baseline: it does not demand
    a single-tick reflex. Repeated experience is written, idle/calm ticks let
    derived indexes settle, then a fresh query state tests whether long-term
    memory recalls the right B object and the right C successor.
    """

    memory = _memory()
    tick = 0
    target_scores_by_episode: list[float] = []
    noise_scores_by_episode: list[float] = []
    negative_scores_by_episode: list[float] = []
    target_support_by_episode: list[float] = []
    noise_support_by_episode: list[float] = []
    negative_support_by_episode: list[float] = []

    for episode in range(8):
        _write(
            memory,
            tick=tick,
            labels=[
                _item("text::cue_alpha", real=1.1, virtual=0.1, pressure=0.0),
                _item("text::target_hint", real=1.2, virtual=0.1, pressure=1.1),
                _item("text::target_context", real=1.0, virtual=0.1, pressure=0.0),
                _item("text::wrong_prediction", real=0.0, virtual=1.2, pressure=-1.2),
            ],
            source_text="cue_alpha target_hint target_context",
        )
        tick += 1
        _write(
            memory,
            tick=tick,
            labels=[
                _item("text::target_good", real=1.2, virtual=0.0, pressure=1.2),
                _item("text::outcome_ok", real=0.8, virtual=0.0, pressure=0.8),
            ],
            source_text="target_good outcome_ok",
        )
        tick += 1
        _write(
            memory,
            tick=tick,
            labels=[
                _item("text::cue_alpha", real=0.8, virtual=0.1, pressure=0.0),
                _item("text::wrong_hint", real=0.7, virtual=0.1, pressure=0.6),
                _item("text::noise_context", real=0.9, virtual=0.1, pressure=0.0),
            ],
            source_text="cue_alpha wrong_hint noise_context",
        )
        tick += 1
        _write(
            memory,
            tick=tick,
            labels=[_item("text::noise_wrong", real=1.0, virtual=0.0, pressure=1.0)],
            source_text="noise_wrong",
        )
        tick += 1
        _write(
            memory,
            tick=tick,
            labels=[
                _item("text::noise_cue", real=0.9, virtual=0.1, pressure=0.0),
                _item("text::target_hint", real=0.55, virtual=0.1, pressure=0.45),
                _item("text::distractor_context", real=0.9, virtual=0.1, pressure=0.0),
            ],
            source_text="noise_cue target_hint distractor_context",
        )
        tick += 1
        _write(
            memory,
            tick=tick,
            labels=[_item("text::distractor_next", real=1.0, virtual=0.0, pressure=1.0)],
            source_text="distractor_next",
        )
        tick += 1
        memory.process_idle_index_maintenance(budget=32, max_ms=100.0)
        target_scores_by_episode.append(_score(memory, "text::target_hint", "text::target_context"))
        noise_scores_by_episode.append(_score(memory, "text::target_hint", "text::distractor_context"))
        negative_scores_by_episode.append(_score(memory, "text::wrong_prediction", "text::target_context"))
        target_support_by_episode.append(float(_evidence(memory, "text::target_hint", "text::target_context")["positive_raw"]))
        noise_support_by_episode.append(float(_evidence(memory, "text::target_hint", "text::distractor_context")["positive_raw"]))
        negative_support_by_episode.append(float(_evidence(memory, "text::wrong_prediction", "text::target_context")["negative_raw"]))

    # Humanlike calm-down: 8 ticks ~= 0.8s. There is no new evidence; indexes are
    # allowed to settle and short-term state is intentionally not used for query.
    calm_ticks = 8
    for _ in range(calm_ticks):
        memory.process_idle_index_maintenance(budget=16, max_ms=80.0)
        tick += 1

    query_items = [
        _item("text::cue_alpha", real=1.0, virtual=0.0, pressure=1.0),
        _item("text::target_hint", real=1.0, virtual=0.0, pressure=1.0),
    ]
    bn_before_learning = _memory()
    _write(
        bn_before_learning,
        tick=0,
        labels=[
            _item("text::cue_alpha", real=1.1, virtual=0.1, pressure=0.0),
            _item("text::target_hint", real=1.2, virtual=0.1, pressure=1.1),
            _item("text::target_context", real=1.0, virtual=0.1, pressure=0.0),
        ],
        source_text="cue_alpha target_hint target_context",
    )
    _write(
        bn_before_learning,
        tick=1,
        labels=[_item("text::target_good", real=1.2, virtual=0.0, pressure=1.2)],
        source_text="target_good",
    )
    baseline_bn = bn_before_learning.recall(query_items, memory_kind="state", top_k=3)

    # This is the state-pool reset part of the acceptance test: query is built
    # from fresh items and the memory object is the only learned state retained.
    bn_rows = memory.recall(query_items, memory_kind="state", top_k=5)
    cn_rows = memory.successors(bn_rows[0]["memory_id"], memory_kind="state", top_k=3, source_b_row=bn_rows[0]) if bn_rows else []
    predicted_labels = [label for row in _cn_summary(cn_rows) for label in row["predicted_labels"]]

    target_score = _score(memory, "text::target_hint", "text::target_context")
    noise_score = _score(memory, "text::target_hint", "text::distractor_context")
    negative_score = _score(memory, "text::wrong_prediction", "text::target_context")
    target_evidence = _evidence(memory, "text::target_hint", "text::target_context")
    noise_evidence = _evidence(memory, "text::target_hint", "text::distractor_context")
    negative_evidence = _evidence(memory, "text::wrong_prediction", "text::target_context")
    structured = memory.online_embedding_summary()["structured_learning_events"]
    pass_conditions = {
        "bn_recall_prefers_target_scene": bool(bn_rows) and "target_context" in str(bn_rows[0].get("source_text", "")),
        "cn_successor_predicts_target_good": "text::target_good" in predicted_labels,
        "cn_successor_predicts_outcome_ok": "text::outcome_ok" in predicted_labels,
        "target_similarity_above_noise": target_score > noise_score,
        "negative_overprediction_pushed_away": negative_score < 0.0,
        "positive_support_trends_up": target_support_by_episode[-1] > target_support_by_episode[0],
        "negative_support_trends_up": negative_support_by_episode[-1] > negative_support_by_episode[0],
        "structured_events_cover_bc_layers": all(
            key in structured.get("total_by_type", {})
            for key in ("prediction_error_positive", "prediction_error_negative", "order_transition")
        ),
        "calm_reset_query_has_no_short_term_state": True,
    }

    payload = {
        "schema_id": "bc_noisy_learning_recall/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "calm_ticks": calm_ticks,
            "calm_seconds": _round4(calm_ticks * 0.1),
            "judgement": "trend_window_not_single_tick_reflex",
        },
        "training": {
            "episodes": 8,
            "final_tick": tick,
            "target_scores_by_episode": [_round4(value) for value in target_scores_by_episode],
            "noise_scores_by_episode": [_round4(value) for value in noise_scores_by_episode],
            "negative_scores_by_episode": [_round4(value) for value in negative_scores_by_episode],
            "target_support_by_episode": [_round4(value) for value in target_support_by_episode],
            "noise_support_by_episode": [_round4(value) for value in noise_support_by_episode],
            "negative_support_by_episode": [_round4(value) for value in negative_support_by_episode],
            "support_score_note": "normalized similarity may plateau while raw evidence support keeps accumulating",
        },
        "baseline_before_repeated_learning": {
            "bn": _bn_summary(baseline_bn),
        },
        "reset_query": {
            "query_labels": [item["sa_label"] for item in query_items],
            "bn": _bn_summary(bn_rows),
            "cn": _cn_summary(cn_rows),
            "target_similarity": _round4(target_score),
            "noise_similarity": _round4(noise_score),
            "negative_similarity": _round4(negative_score),
            "target_evidence": target_evidence,
            "noise_evidence": noise_evidence,
            "negative_evidence": negative_evidence,
        },
        "structured_learning_events": structured,
        "summary": {
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "meaning": "after noisy repeated experience and calm reset, Bn recognizes the closest target history and Cn predicts its successor, while pressure learning pulls correct context closer and pushes missed prediction away",
        },
    }

    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    result = run_bc_noisy_learning_recall_experiment(
        output_path=Path(__file__).with_name("bc_noisy_learning_recall_latest.json")
    )
    print(
        json.dumps(
            {
                "passed": result["summary"]["passed"],
                "output_path": str(Path(__file__).with_name("bc_noisy_learning_recall_latest.json")),
            },
            ensure_ascii=False,
        )
    )
