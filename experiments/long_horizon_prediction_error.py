from __future__ import annotations

import json
from pathlib import Path

from memory.store import MemoryStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _item(label: str, *, real: float = 1.0, virtual: float = 0.0, pressure: float | None = None, source_type: str = "external_text") -> dict:
    return {
        "sa_label": str(label),
        "display_text": str(label).split("::")[-1],
        "source_type": str(source_type),
        "family": "text" if not str(label).startswith("signal::") else "reward_signal",
        "real_energy": _round4(real),
        "virtual_energy": _round4(virtual),
        "cognitive_pressure": _round4(real - virtual if pressure is None else pressure),
    }


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=6,
        predict_top_k=4,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=512,
        candidate_limit=96,
        scoring_candidate_limit=96,
        learned_rerank_limit=48,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=160,
        learned_weight=0.82,
        transition_learned_weight=0.56,
        index_jobs_per_tick=16,
    )


def _write(memory: MemoryStore, *, tick: int, labels: list[dict], source_text: str) -> dict:
    return memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=labels,
        focus_labels=[],
        source_text=source_text,
    )


def _target_context() -> list[dict]:
    return [
        _item("text::cue_alpha", real=1.1, virtual=0.08, pressure=0.0),
        _item("text::target_hint", real=1.2, virtual=0.08, pressure=1.12),
        _item("text::target_context", real=1.05, virtual=0.08, pressure=0.97),
        _item("text::wrong_prediction", real=0.0, virtual=1.16, pressure=-1.16, source_type="predicted"),
    ]


def _target_successor() -> list[dict]:
    return [
        _item("text::target_good", real=1.2, virtual=0.0, pressure=1.2),
        _item("text::outcome_ok", real=0.86, virtual=0.0, pressure=0.86),
        _item("signal::reward::target_ok", real=0.52, virtual=0.0, pressure=0.52, source_type="reward_signal"),
    ]


def _noise_context() -> list[dict]:
    return [
        _item("text::cue_alpha", real=0.78, virtual=0.08, pressure=0.0),
        _item("text::wrong_hint", real=0.7, virtual=0.08, pressure=0.62),
        _item("text::noise_context", real=0.95, virtual=0.08, pressure=0.87),
    ]


def _noise_successor() -> list[dict]:
    return [_item("text::noise_wrong", real=1.0, virtual=0.0, pressure=1.0)]


def _distractor_context() -> list[dict]:
    return [
        _item("text::noise_cue", real=0.92, virtual=0.08, pressure=0.84),
        _item("text::target_hint", real=0.45, virtual=0.08, pressure=0.37),
        _item("text::distractor_context", real=0.96, virtual=0.08, pressure=0.88),
    ]


def _distractor_successor() -> list[dict]:
    return [_item("text::distractor_next", real=1.0, virtual=0.0, pressure=1.0)]


def _query_items() -> list[dict]:
    return [
        _item("text::cue_alpha", real=1.0, virtual=0.0, pressure=1.0),
        _item("text::target_hint", real=1.0, virtual=0.0, pressure=1.0),
    ]


def _actual_next_real() -> float:
    return sum(float(item.get("real_energy", 0.0) or 0.0) for item in _target_successor() if str(item.get("sa_label", "") or "") in {"text::target_good", "text::outcome_ok"})


def _score(memory: MemoryStore, source: str, target: str) -> float:
    return float(memory._online.learned_similarity([source], [target]).get("score", 0.0) or 0.0)


def _evidence(memory: MemoryStore, source: str, target: str) -> dict:
    return memory._online.pair_evidence(source, target)


def _prediction_masses(cn_rows: list[dict]) -> dict:
    correct_labels = {"text::target_good", "text::outcome_ok"}
    wrong_labels = {"text::noise_wrong", "text::distractor_next", "text::wrong_successor"}
    correct = 0.0
    wrong = 0.0
    reward = 0.0
    by_label: dict[str, float] = {}
    for row in cn_rows or []:
        for item in list(row.get("predicted_items", []) or []):
            label = str(item.get("sa_label", "") or "")
            value = max(0.0, float(item.get("virtual_energy", 0.0) or 0.0))
            if not label or value <= 0.0:
                continue
            by_label[label] = _round4(float(by_label.get(label, 0.0) or 0.0) + value)
            if label in correct_labels:
                correct += value
            if label in wrong_labels:
                wrong += value
            if label.startswith("signal::reward"):
                reward += value
    actual = _actual_next_real()
    alignment_error = abs(actual - correct) / max(actual, 1e-6)
    weighted_error = alignment_error + wrong / max(actual, 1e-6)
    return {
        "correct_virtual": _round4(correct),
        "wrong_virtual": _round4(wrong),
        "reward_virtual": _round4(reward),
        "actual_next_real": _round4(actual),
        "alignment_error": _round4(alignment_error),
        "weighted_prediction_error": _round4(weighted_error),
        "by_label": by_label,
    }


def _bn_summary(rows: list[dict]) -> list[dict]:
    return [
        {
            "memory_id": str(row.get("memory_id", "") or ""),
            "tick_index": int(row.get("tick_index", -1) or -1),
            "source_text": str(row.get("source_text", "") or ""),
            "score": _round4(float(row.get("score", 0.0) or 0.0)),
            "learned_score": _round4(float(row.get("learned_score", 0.0) or 0.0)),
            "match_efficiency": _round4(float(row.get("match_efficiency", 0.0) or 0.0)),
            "candidate_sources": list(row.get("candidate_sources", []) or [])[:8],
        }
        for row in rows[:5]
    ]


def _cn_summary(rows: list[dict]) -> list[dict]:
    result = []
    for row in rows[:4]:
        predicted = list(row.get("predicted_items", []) or [])
        result.append(
            {
                "source_memory_id": str(row.get("source_memory_id", "") or ""),
                "successor_memory_id": str(row.get("successor_memory_id", "") or ""),
                "score": _round4(float(row.get("score", 0.0) or 0.0)),
                "learned_transition_score": _round4(float(row.get("learned_transition_score", 0.0) or 0.0)),
                "predicted_labels": [str(item.get("sa_label", "") or "") for item in predicted[:8]],
                "predicted_virtual": {
                    str(item.get("sa_label", "") or ""): _round4(float(item.get("virtual_energy", 0.0) or 0.0))
                    for item in predicted[:8]
                    if str(item.get("sa_label", "") or "")
                },
            }
        )
    return result


def _probe(memory: MemoryStore, *, episode: int, tick: int) -> dict:
    query = _query_items()
    bn = memory.recall(query, memory_kind="state", top_k=6)
    top = bn[0] if bn else {}
    top1_cn = memory.successors(str(top.get("memory_id", "") or ""), memory_kind="state", top_k=4, source_b_row=top) if top else []
    aggregate_cn = []
    # AP's theoretical C* is not a single B object's successor. The runtime
    # recalls successors from all current Bn rows and lets their predicted
    # items compete/merge in the state pool. Keep top1 as a diagnostic, but use
    # aggregated C* as the main prediction-error readout.
    for b_row in bn:
        aggregate_cn.extend(memory.successors(str(b_row.get("memory_id", "") or ""), memory_kind="state", top_k=4, source_b_row=b_row))
    masses = _prediction_masses(aggregate_cn)
    top1_masses = _prediction_masses(top1_cn)
    source_texts = [str(row.get("source_text", "") or "") for row in bn]
    target_rank = next((idx + 1 for idx, text in enumerate(source_texts) if "target_context" in text), None)
    noise_rank = next((idx + 1 for idx, text in enumerate(source_texts) if "noise_context" in text), None)
    distractor_rank = next((idx + 1 for idx, text in enumerate(source_texts) if "distractor_context" in text), None)
    predicted_labels = [label for row in _cn_summary(aggregate_cn) for label in row["predicted_labels"]]
    return {
        "episode": int(episode),
        "tick": int(tick),
        "bn_top_source": str(top.get("source_text", "") or ""),
        "target_rank": target_rank,
        "noise_rank": noise_rank,
        "distractor_rank": distractor_rank,
        "bn_top_is_target": bool("target_context" in str(top.get("source_text", "") or "")),
        "cn_predicts_target_good": "text::target_good" in predicted_labels,
        "cn_predicts_outcome_ok": "text::outcome_ok" in predicted_labels,
        "masses": masses,
        "aggregated_masses": masses,
        "top1_masses": top1_masses,
        "bn": _bn_summary(bn),
        "cn": _cn_summary(aggregate_cn),
        "top1_cn": _cn_summary(top1_cn),
        "target_similarity": _round4(_score(memory, "text::target_hint", "text::target_context")),
        "noise_similarity": _round4(_score(memory, "text::target_hint", "text::noise_context")),
        "distractor_similarity": _round4(_score(memory, "text::target_hint", "text::distractor_context")),
        "negative_similarity": _round4(_score(memory, "text::wrong_prediction", "text::target_context")),
        "target_evidence": _evidence(memory, "text::target_hint", "text::target_context"),
        "negative_evidence": _evidence(memory, "text::wrong_prediction", "text::target_context"),
    }


def _avg(values: list[float]) -> float:
    return sum(values) / max(1, len(values))


def run_long_horizon_prediction_error_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    Long-horizon APV2.1 prediction-error trend experiment.

    The experiment judges humanlike learning by multi-episode trends, not by a
    single immediate tick reflex. It repeatedly mixes target, noise and
    distractor contexts, then checks whether Bn/Cn and virtual-real alignment
    improve after calm reset.
    """

    memory = _memory()
    tick = 0
    probes: list[dict] = [_probe(memory, episode=0, tick=tick)]
    target_support_by_episode: list[float] = []
    negative_support_by_episode: list[float] = []

    for episode in range(1, 13):
        _write(memory, tick=tick, labels=_target_context(), source_text=f"episode_{episode}: target_context cue_alpha target_hint")
        tick += 1
        _write(memory, tick=tick, labels=_target_successor(), source_text=f"episode_{episode}: target_successor target_good outcome_ok")
        tick += 1
        _write(memory, tick=tick, labels=_noise_context(), source_text=f"episode_{episode}: noise_context cue_alpha wrong_hint")
        tick += 1
        _write(memory, tick=tick, labels=_noise_successor(), source_text=f"episode_{episode}: noise_successor noise_wrong")
        tick += 1
        _write(memory, tick=tick, labels=_distractor_context(), source_text=f"episode_{episode}: distractor_context weak_target_hint")
        tick += 1
        _write(memory, tick=tick, labels=_distractor_successor(), source_text=f"episode_{episode}: distractor_successor distractor_next")
        tick += 1
        memory.process_idle_index_maintenance(budget=32, max_ms=100.0)
        target_support_by_episode.append(float(_evidence(memory, "text::target_hint", "text::target_context")["positive_raw"]))
        negative_support_by_episode.append(float(_evidence(memory, "text::wrong_prediction", "text::target_context")["negative_raw"]))
        if episode in {2, 4, 6, 8, 10, 12}:
            probes.append(_probe(memory, episode=episode, tick=tick))

    latest_before_calm_tick = int((memory.latest_snapshot("state") or {}).get("tick_index", -1) or -1)
    calm_ticks = 8
    for _ in range(calm_ticks):
        memory.process_idle_index_maintenance(budget=24, max_ms=80.0)
        tick += 1
    latest_after_calm_tick = int((memory.latest_snapshot("state") or {}).get("tick_index", -1) or -1)
    reset_probe = _probe(memory, episode=12, tick=tick)

    errors = [float(probe["masses"]["weighted_prediction_error"]) for probe in probes]
    correct_virtuals = [float(probe["masses"]["correct_virtual"]) for probe in probes]
    wrong_virtuals = [float(probe["masses"]["wrong_virtual"]) for probe in probes]
    top1_correct_virtuals = [float(probe["top1_masses"]["correct_virtual"]) for probe in probes]
    first_half_error = _avg(errors[: max(1, len(errors) // 2)])
    second_half_error = _avg(errors[max(1, len(errors) // 2) :])
    structured = memory.online_embedding_summary()["structured_learning_events"]
    pass_conditions = {
        "final_reset_bn_top_is_target": bool(reset_probe["bn_top_is_target"]),
        "final_reset_cn_predicts_target_good": bool(reset_probe["cn_predicts_target_good"]),
        "final_reset_cn_predicts_outcome_ok": bool(reset_probe["cn_predicts_outcome_ok"]),
        "correct_virtual_grows": correct_virtuals[-1] > correct_virtuals[0],
        "final_wrong_virtual_below_correct": wrong_virtuals[-1] < correct_virtuals[-1],
        "final_error_below_initial": errors[-1] < errors[0],
        "second_half_error_below_first_half": second_half_error < first_half_error,
        "target_positive_support_grows": target_support_by_episode[-1] > target_support_by_episode[0],
        "negative_support_grows": negative_support_by_episode[-1] > negative_support_by_episode[0],
        "aggregated_virtual_above_top1": correct_virtuals[-1] > top1_correct_virtuals[-1],
        "final_error_below_p1i_platform": errors[-1] < 0.8836,
        "target_similarity_above_noise_and_distractor": reset_probe["target_similarity"] > reset_probe["noise_similarity"]
        and reset_probe["target_similarity"] > reset_probe["distractor_similarity"],
        "negative_prediction_pushed_away": reset_probe["negative_similarity"] < 0.0,
        "structured_events_cover_prediction_and_order": all(
            key in structured.get("total_by_type", {})
            for key in ("prediction_error_positive", "prediction_error_negative", "order_transition")
        ),
        "calm_reset_no_new_state_snapshot": latest_before_calm_tick == latest_after_calm_tick,
    }

    payload = {
        "schema_id": "long_horizon_prediction_error/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "episodes": 12,
            "episode_ticks": 6,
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
            "final_aggregated_correct_virtual": _round4(correct_virtuals[-1]),
        },
        "reset_probe": reset_probe,
        "structured_learning_events": structured,
        "summary": {
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "meaning": "repeated noisy experience improves Bn/Cn successor prediction and makes predicted virtual energy move closer to actual next real energy after calm reset",
        },
    }
    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    output = Path(__file__).with_name("long_horizon_prediction_error_latest.json")
    result = run_long_horizon_prediction_error_experiment(output_path=output)
    print(json.dumps({"passed": result["summary"]["passed"], "output_path": str(output)}, ensure_ascii=False))
