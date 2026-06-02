from __future__ import annotations

import json
from pathlib import Path

from core.state_pool import DualEnergyStatePool
from memory.store import MemoryStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=8,
        predict_top_k=8,
        prediction_energy_scale=0.68,
        max_snapshots_per_kind=512,
        candidate_limit=128,
        scoring_candidate_limit=128,
        learned_rerank_limit=64,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=160,
        online_scoring_token_limit=256,
        learned_weight=0.78,
        transition_learned_weight=0.5,
        index_jobs_per_tick=16,
    )


def _state_pool() -> DualEnergyStatePool:
    return DualEnergyStatePool(
        real_decay=0.9,
        virtual_decay=0.86,
        attention_gain_decay=0.9,
        fatigue_decay=0.82,
        prune_threshold=0.01,
        query_limit=12,
        snapshot_limit=24,
        memory_snapshot_limit=64,
        focus_boost=0.3,
        focus_fatigue_step=0.18,
        prediction_fatigue_enabled=True,
        prediction_fatigue_min_mass=0.18,
        prediction_fatigue_ratio=0.16,
        prediction_fatigue_gain=0.08,
        prediction_fatigue_max_step=0.2,
        cstar_trace_top_labels=10,
        bootstrap_virtual_energy=0.6,
    )


def _item(
    label: str,
    *,
    real: float = 1.0,
    virtual: float = 0.0,
    pressure: float | None = None,
    source_type: str = "external_text",
    family: str = "text",
    position: int = 0,
) -> dict:
    return {
        "sa_label": str(label),
        "display_text": str(label).split("::")[-1],
        "source_type": str(source_type),
        "family": str(family),
        "position": int(position),
        "real_energy": _round4(real),
        "virtual_energy": _round4(virtual),
        "cognitive_pressure": _round4(real - virtual if pressure is None else pressure),
    }


def _signal(label: str, *, real: float, family: str, position: int) -> dict:
    return _item(
        label,
        real=real,
        virtual=0.0,
        pressure=real,
        source_type=family,
        family=family,
        position=position,
    )


def _long_context(episode: int) -> list[dict]:
    # The long consequence context is a full cognitive scene: needle + clinic
    # + arm + sharp + anticipatory pressure. There is no hard rule that says
    # this means pain; only repeated state->successor experience can make that
    # consequence dominate.
    jitter = 0.02 if episode % 2 else 0.0
    return [
        _item("text::needle", real=1.18 + jitter, virtual=0.06, pressure=1.1, position=0),
        _item("text::clinic", real=1.08, virtual=0.04, pressure=1.04, position=1),
        _item("text::arm", real=1.0, virtual=0.04, pressure=0.96, position=2),
        _item("text::sharp", real=0.96, virtual=0.04, pressure=0.92, position=3),
        _item("feeling::anticipation_pressure", real=0.62, virtual=0.16, pressure=0.46, source_type="expectation_pressure", family="expectation_pressure", position=4),
    ]


def _long_successor() -> list[dict]:
    return [
        _item("text::pain", real=1.22, virtual=0.0, pressure=1.22, position=0),
        _item("feeling::pressure", real=0.98, virtual=0.0, pressure=0.98, source_type="cognitive_feeling", family="cognitive_feeling", position=1),
        _item("action::avoid", real=0.82, virtual=0.0, pressure=0.82, source_type="action_selection", family="action", position=2),
        _item("action::withdraw", real=0.72, virtual=0.0, pressure=0.72, source_type="action_selection", family="action", position=3),
        _signal("signal::punishment::discomfort", real=0.58, family="punishment_signal", position=4),
    ]


def _local_context() -> list[dict]:
    return [
        _item("text::needle", real=0.95, virtual=0.04, pressure=0.91, position=0),
        _item("text::clinic", real=0.42, virtual=0.02, pressure=0.4, position=1),
        _item("text::word_context", real=1.04, virtual=0.02, pressure=1.02, position=2),
    ]


def _local_successor() -> list[dict]:
    return [_item("text::stab", real=1.06, virtual=0.0, pressure=1.06, position=0)]


def _neutral_context() -> list[dict]:
    return [
        _item("text::clinic", real=0.86, virtual=0.04, pressure=0.82, position=0),
        _item("text::cotton", real=1.0, virtual=0.02, pressure=0.98, position=1),
        _item("text::nurse", real=0.92, virtual=0.02, pressure=0.9, position=2),
        _item("text::calm", real=0.86, virtual=0.02, pressure=0.84, position=3),
    ]


def _neutral_successor() -> list[dict]:
    return [_item("text::safe_calm", real=0.94, virtual=0.0, pressure=0.94, position=0)]


def _query() -> list[dict]:
    return [
        _item("text::needle", real=1.1, virtual=0.0, pressure=1.1, position=0),
        _item("text::clinic", real=1.0, virtual=0.0, pressure=1.0, position=1),
        _item("text::arm", real=0.98, virtual=0.0, pressure=0.98, position=2),
        _item("text::sharp", real=0.94, virtual=0.0, pressure=0.94, position=3),
    ]


def _write(memory: MemoryStore, *, tick: int, items: list[dict], source_text: str) -> None:
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=items,
        focus_labels=[str(item.get("sa_label", "") or "") for item in items[:4] if str(item.get("sa_label", "") or "")],
        source_text=source_text,
    )


def _prediction_masses(cn_rows: list[dict]) -> dict:
    long_labels = {"text::pain", "feeling::pressure", "action::avoid", "action::withdraw", "signal::punishment::discomfort"}
    local_labels = {"text::stab"}
    neutral_labels = {"text::safe_calm"}
    by_label: dict[str, float] = {}
    for row in cn_rows or []:
        for item in list(row.get("predicted_items", []) or []):
            label = str(item.get("sa_label", "") or "")
            value = max(0.0, float(item.get("virtual_energy", 0.0) or 0.0))
            if not label or value <= 0.0:
                continue
            by_label[label] = float(by_label.get(label, 0.0) or 0.0) + value
    long_virtual = sum(value for label, value in by_label.items() if label in long_labels)
    local_virtual = sum(value for label, value in by_label.items() if label in local_labels)
    neutral_virtual = sum(value for label, value in by_label.items() if label in neutral_labels)
    dominance = (long_virtual - local_virtual) / max(1e-6, long_virtual + local_virtual)
    return {
        "long_consequence_virtual": _round4(long_virtual),
        "local_stab_virtual": _round4(local_virtual),
        "neutral_virtual": _round4(neutral_virtual),
        "pain_virtual": _round4(by_label.get("text::pain", 0.0)),
        "pressure_virtual": _round4(by_label.get("feeling::pressure", 0.0)),
        "avoid_virtual": _round4(by_label.get("action::avoid", 0.0)),
        "withdraw_virtual": _round4(by_label.get("action::withdraw", 0.0)),
        "dominance": _round4(dominance),
        "by_label": {label: _round4(value) for label, value in sorted(by_label.items())},
        "energy_semantics": "same_label_sum_means_prediction_strength_not_occurrence_count",
    }


def _bn_summary(rows: list[dict]) -> list[dict]:
    return [
        {
            "memory_id": str(row.get("memory_id", "") or ""),
            "source_text": str(row.get("source_text", "") or ""),
            "score": _round4(float(row.get("score", 0.0) or 0.0)),
            "learned_score": _round4(float(row.get("learned_score", 0.0) or 0.0)),
            "normalized_weight": _round4(float(row.get("normalized_weight", 0.0) or 0.0)),
            "match_efficiency": _round4(float(row.get("match_efficiency", 0.0) or 0.0)),
            "candidate_sources": list(row.get("candidate_sources", []) or [])[:8],
        }
        for row in rows[:6]
    ]


def _cn_summary(rows: list[dict]) -> list[dict]:
    result = []
    for row in rows[:6]:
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


def _local_query() -> list[dict]:
    return [
        _item("text::needle", real=1.0, virtual=0.0, pressure=1.0, position=0),
        _item("text::word_context", real=1.0, virtual=0.0, pressure=1.0, position=1),
    ]


def _probe(memory: MemoryStore, *, episode: int, tick: int, query_items: list[dict] | None = None, top_k: int = 16) -> dict:
    bn = memory.recall(_query() if query_items is None else query_items, memory_kind="state", top_k=top_k)
    aggregate_cn = []
    for row in bn:
        aggregate_cn.extend(memory.successors(str(row.get("memory_id", "") or ""), memory_kind="state", top_k=8, source_b_row=row))
    top = bn[0] if bn else {}
    masses = _prediction_masses(aggregate_cn)
    sources = [str(row.get("source_text", "") or "") for row in bn]
    return {
        "episode": int(episode),
        "tick": int(tick),
        "bn_top_source": str(top.get("source_text", "") or ""),
        "bn_top_is_long_context": bool("long_consequence_context" in str(top.get("source_text", "") or "")),
        "long_context_rank": next((idx + 1 for idx, text in enumerate(sources) if "long_consequence_context" in text), None),
        "local_context_rank": next((idx + 1 for idx, text in enumerate(sources) if "local_stab_context" in text), None),
        "neutral_context_rank": next((idx + 1 for idx, text in enumerate(sources) if "neutral_context" in text), None),
        "masses": masses,
        "bn": _bn_summary(bn),
        "cn": _cn_summary(aggregate_cn),
        "aggregate_predicted_items": [item for row in aggregate_cn for item in list(row.get("predicted_items", []) or [])],
        "needle_pain_evidence": memory._online.pair_evidence("text::needle", "text::pain"),
        "needle_stab_evidence": memory._online.pair_evidence("text::needle", "text::stab"),
    }


def _fatigue_probe(predicted_items: list[dict]) -> dict:
    pool = _state_pool()
    pool.begin_tick(0)
    pool.apply_predictions(predicted_items, tick_index=0, source="needle_probe")
    trace = pool.cstar_budget_trace()
    rows = {str(row.get("sa_label", "") or ""): row for row in pool.attention_view()}
    pain = rows.get("text::pain", {})
    stab = rows.get("text::stab", {})
    fatigue_updates = {
        str(row.get("sa_label", "") or ""): row
        for row in list(trace.get("fatigue_updates", []) or [])
        if str(row.get("sa_label", "") or "")
    }
    return {
        "cstar_trace": trace,
        "pain": pain,
        "stab": stab,
        "fatigue_update_labels": sorted(fatigue_updates.keys()),
        "pain_virtual_preserved": _round4(float(pain.get("virtual_energy", 0.0) or 0.0)),
        "pain_fatigue": _round4(float(pain.get("fatigue", 0.0) or 0.0)),
        "pain_attention_score": _round4(float(pain.get("attention_score", 0.0) or 0.0)),
        "stab_virtual": _round4(float(stab.get("virtual_energy", 0.0) or 0.0)),
        "stab_fatigue": _round4(float(stab.get("fatigue", 0.0) or 0.0)),
    }


def _avg(values: list[float]) -> float:
    return sum(values) / max(1, len(values))


def run_needle_long_consequence_prediction_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    P1-K-2: check whether a strong long-consequence field can beat a local
    successor without hardcoded rules, and whether C* fatigue preserves the
    strong virtual expectation while reducing short-term attention monopoly.
    """

    memory = _memory()
    tick = 0
    probes = [_probe(memory, episode=0, tick=tick)]

    for episode in range(1, 11):
        for repeat in range(2):
            _write(memory, tick=tick, items=_long_context(episode), source_text=f"episode_{episode}_{repeat}: long_consequence_context needle clinic arm sharp")
            tick += 1
            _write(memory, tick=tick, items=_long_successor(), source_text=f"episode_{episode}_{repeat}: long_consequence_successor pain pressure avoid withdraw")
            tick += 1
        _write(memory, tick=tick, items=_local_context(), source_text=f"episode_{episode}: local_stab_context needle word")
        tick += 1
        _write(memory, tick=tick, items=_local_successor(), source_text=f"episode_{episode}: local_stab_successor stab")
        tick += 1
        _write(memory, tick=tick, items=_neutral_context(), source_text=f"episode_{episode}: neutral_context clinic cotton calm")
        tick += 1
        _write(memory, tick=tick, items=_neutral_successor(), source_text=f"episode_{episode}: neutral_successor safe_calm")
        tick += 1
        memory.process_idle_index_maintenance(budget=40, max_ms=120.0)
        if episode in {2, 4, 6, 8, 10}:
            probes.append(_probe(memory, episode=episode, tick=tick))

    latest_before_calm_tick = int((memory.latest_snapshot("state") or {}).get("tick_index", -1) or -1)
    calm_ticks = 8
    for _ in range(calm_ticks):
        memory.process_idle_index_maintenance(budget=24, max_ms=80.0)
        tick += 1
    latest_after_calm_tick = int((memory.latest_snapshot("state") or {}).get("tick_index", -1) or -1)
    reset_probe = _probe(memory, episode=10, tick=tick)
    local_path_probe = _probe(memory, episode=10, tick=tick, query_items=_local_query(), top_k=8)
    fatigue_probe = _fatigue_probe(list(reset_probe.get("aggregate_predicted_items", []) or []))

    dominances = [float(probe["masses"]["dominance"]) for probe in probes]
    long_virtuals = [float(probe["masses"]["long_consequence_virtual"]) for probe in probes]
    local_virtuals = [float(probe["masses"]["local_stab_virtual"]) for probe in probes]
    first_half_dominance = _avg(dominances[: max(1, len(dominances) // 2)])
    second_half_dominance = _avg(dominances[max(1, len(dominances) // 2) :])
    reset_masses = reset_probe["masses"]
    cstar_trace = fatigue_probe["cstar_trace"]
    pass_conditions = {
        "final_reset_bn_top_is_long_context": bool(reset_probe["bn_top_is_long_context"]),
        "long_consequence_beats_local_stab": float(reset_masses["long_consequence_virtual"]) > float(reset_masses["local_stab_virtual"]),
        "pain_virtual_grows": float(reset_masses["pain_virtual"]) > float(probes[0]["masses"]["pain_virtual"]),
        "local_stab_suppressed_in_full_field": float(reset_masses["local_stab_virtual"]) < float(reset_masses["long_consequence_virtual"]),
        "local_stab_path_recallable_under_local_query": float(local_path_probe["masses"]["local_stab_virtual"]) > 0.0
        and bool(local_path_probe["local_context_rank"]),
        "neutral_below_long": float(reset_masses["neutral_virtual"]) < float(reset_masses["long_consequence_virtual"]),
        "dominance_trend_improves": second_half_dominance > first_half_dominance,
        "calm_reset_no_new_state_snapshot": latest_before_calm_tick == latest_after_calm_tick,
        "cstar_trace_semantics_visible": cstar_trace.get("energy_semantics") == "same_label_sum_means_prediction_strength_not_occurrence_count",
        "cstar_budget_warnings_empty": not list(cstar_trace.get("budget_warnings", []) or []),
        "fatigue_hits_long_consequence": bool({"text::pain", "feeling::pressure", "action::avoid"} & set(fatigue_probe["fatigue_update_labels"])),
        "pain_virtual_preserved_under_fatigue": float(fatigue_probe["pain_virtual_preserved"]) == float(reset_masses["pain_virtual"]),
        "pain_fatigue_positive": float(fatigue_probe["pain_fatigue"]) > 0.0,
    }
    payload = {
        "schema_id": "needle_long_consequence_prediction/v1",
        "timing_policy": {
            "tick_seconds": 0.1,
            "episodes": 10,
            "calm_ticks": calm_ticks,
            "calm_seconds": _round4(calm_ticks * 0.1),
            "judgement": "trend_and_trace_not_single_tick_reflex",
        },
        "training": {
            "latest_memory_tick_before_calm": latest_before_calm_tick,
            "latest_memory_tick_after_calm": latest_after_calm_tick,
            "long_context_per_episode": 2,
            "local_context_per_episode": 1,
            "neutral_context_per_episode": 1,
        },
        "probes": [
            {key: value for key, value in probe.items() if key != "aggregate_predicted_items"}
            for probe in probes
        ],
        "reset_probe": {key: value for key, value in reset_probe.items() if key != "aggregate_predicted_items"},
        "local_path_probe": {key: value for key, value in local_path_probe.items() if key != "aggregate_predicted_items"},
        "fatigue_probe": fatigue_probe,
        "trend": {
            "dominances": [_round4(value) for value in dominances],
            "long_virtuals": [_round4(value) for value in long_virtuals],
            "local_virtuals": [_round4(value) for value in local_virtuals],
            "first_half_dominance_avg": _round4(first_half_dominance),
            "second_half_dominance_avg": _round4(second_half_dominance),
            "final_long_virtual": _round4(float(reset_masses["long_consequence_virtual"])),
            "final_local_stab_virtual": _round4(float(reset_masses["local_stab_virtual"])),
            "final_pain_virtual": _round4(float(reset_masses["pain_virtual"])),
            "final_pressure_virtual": _round4(float(reset_masses["pressure_virtual"])),
            "final_avoid_virtual": _round4(float(reset_masses["avoid_virtual"])),
        },
        "summary": {
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
            "meaning": (
                "Repeated experience makes needle+clinic+arm recall long consequences "
                "stronger than the local stab successor, while C* fatigue preserves "
                "virtual expectation but reduces short-term monopoly risk."
            ),
        },
    }
    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    output = Path(__file__).with_name("needle_long_consequence_prediction_latest.json")
    result = run_needle_long_consequence_prediction_experiment(output_path=output)
    print(json.dumps({"passed": result["summary"]["passed"], "output_path": str(output)}, ensure_ascii=False))
