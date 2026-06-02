from __future__ import annotations

import json
from pathlib import Path

from memory.embedding.online_store import OnlineEmbeddingStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _score(store: OnlineEmbeddingStore, source: str, target: str) -> float:
    return float(store.learned_similarity([source], [target]).get("score", 0.0) or 0.0)


def _ratio(left: float, right: float) -> float:
    denom = abs(float(right))
    if denom <= 1e-9:
        return 0.0
    return abs(float(left)) / denom


def run_energy_learning_stability_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    Bounded stability probe for APV2.1 directed energy learning.

    The experiment intentionally uses OnlineEmbeddingStore directly. It verifies
    the core learning primitive before adding sensor/runtime noise:
    pressure-bearing subjects move relative to anchors; anchors do not move.
    """

    store = OnlineEmbeddingStore(
        dim=16,
        token_limit=128,
        min_support_to_promote=1,
        per_tick_update_limit=64,
    )
    results: dict[str, dict] = {"schema_id": "energy_learning_stability/v1", "scenarios": {}}

    # Scenario 1: repeated real evidence should monotonically strengthen a directed positive relation.
    repeated_scores: list[float] = []
    for tick in range(8):
        store.begin_tick(tick)
        store.observe_positive_anchor("sa::unexpected_round_yellow", "sa::real_round_anchor", weight=0.5)
        repeated_scores.append(_score(store, "sa::unexpected_round_yellow", "sa::real_round_anchor"))
    results["scenarios"]["repeated_positive_evidence"] = {
        "scores": [_round4(value) for value in repeated_scores],
        "monotonic_non_decreasing": all(repeated_scores[idx] <= repeated_scores[idx + 1] + 1e-9 for idx in range(len(repeated_scores) - 1)),
        "final_score": _round4(repeated_scores[-1]),
    }

    # Scenario 2: low-energy/noise-like weak events should remain bounded and below stable evidence.
    noise_scores: list[float] = []
    for tick in range(8, 16):
        store.begin_tick(tick)
        store.observe_positive_anchor("sa::noise_subject", "sa::real_round_anchor", weight=0.05)
        noise_scores.append(_score(store, "sa::noise_subject", "sa::real_round_anchor"))
    results["scenarios"]["low_energy_noise_bounded"] = {
        "scores": [_round4(value) for value in noise_scores],
        "final_score": _round4(noise_scores[-1]),
        "below_repeated_positive": noise_scores[-1] < repeated_scores[-1],
    }

    # Scenario 3: repeated missed prediction should accumulate directed negative evidence.
    negative_scores: list[float] = []
    for tick in range(16, 24):
        store.begin_tick(tick)
        store.observe_negative_anchor("sa::missed_prediction", "sa::actual_context", weight=0.4)
        negative_scores.append(_score(store, "sa::missed_prediction", "sa::actual_context"))
    results["scenarios"]["repeated_negative_evidence"] = {
        "scores": [_round4(value) for value in negative_scores],
        "monotonic_non_increasing": all(negative_scores[idx] >= negative_scores[idx + 1] - 1e-9 for idx in range(len(negative_scores) - 1)),
        "final_score": _round4(negative_scores[-1]),
    }

    # Scenario 4: anchors keep their normal mutual relation when an abnormal subject moves relative to one anchor.
    store.begin_tick(24)
    store.observe_positive_pair("sa::normal_a", "sa::normal_b", weight=1.0)
    before_ab = _score(store, "sa::normal_a", "sa::normal_b")
    before_ba = _score(store, "sa::normal_b", "sa::normal_a")
    for tick in range(25, 29):
        store.begin_tick(tick)
        store.observe_negative_anchor("sa::abnormal_subject", "sa::normal_a", weight=0.75)
    after_ab = _score(store, "sa::normal_a", "sa::normal_b")
    after_ba = _score(store, "sa::normal_b", "sa::normal_a")
    results["scenarios"]["anchor_relation_stability"] = {
        "before_ab": _round4(before_ab),
        "after_ab": _round4(after_ab),
        "before_ba": _round4(before_ba),
        "after_ba": _round4(after_ba),
        "abnormal_to_anchor": _round4(_score(store, "sa::abnormal_subject", "sa::normal_a")),
        "anchor_to_abnormal": _round4(_score(store, "sa::normal_a", "sa::abnormal_subject")),
        "stable": before_ab == after_ab and before_ba == after_ba and _score(store, "sa::normal_a", "sa::abnormal_subject") == 0.0,
    }

    # Scenario 5: multi-anchor negative evidence keeps requested proportions because updates are sparse/directed.
    store.begin_tick(29)
    store.observe_negative_anchor("sa::ratio_subject", "sa::anchor_a", weight=2.0)
    store.observe_negative_anchor("sa::ratio_subject", "sa::anchor_b", weight=1.0)
    away_a = _score(store, "sa::ratio_subject", "sa::anchor_a")
    away_b = _score(store, "sa::ratio_subject", "sa::anchor_b")
    ratio = _ratio(away_a, away_b)
    results["scenarios"]["multi_anchor_ratio"] = {
        "away_a": _round4(away_a),
        "away_b": _round4(away_b),
        "ratio_abs": _round4(ratio),
        "ratio_target": 2.0,
        "ratio_ok": 1.95 <= ratio <= 2.05,
        "anchor_a_to_subject": _round4(_score(store, "sa::anchor_a", "sa::ratio_subject")),
        "anchor_b_to_subject": _round4(_score(store, "sa::anchor_b", "sa::ratio_subject")),
    }

    # Scenario 6: idle ticks do not drift learned scores.
    tracked_before = {
        "positive": _score(store, "sa::unexpected_round_yellow", "sa::real_round_anchor"),
        "noise": _score(store, "sa::noise_subject", "sa::real_round_anchor"),
        "negative": _score(store, "sa::missed_prediction", "sa::actual_context"),
    }
    for tick in range(30, 36):
        store.begin_tick(tick)
    tracked_after = {
        "positive": _score(store, "sa::unexpected_round_yellow", "sa::real_round_anchor"),
        "noise": _score(store, "sa::noise_subject", "sa::real_round_anchor"),
        "negative": _score(store, "sa::missed_prediction", "sa::actual_context"),
    }
    results["scenarios"]["idle_no_drift"] = {
        "before": {key: _round4(value) for key, value in tracked_before.items()},
        "after": {key: _round4(value) for key, value in tracked_after.items()},
        "stable": tracked_before == tracked_after,
    }

    summary = store.summary()
    scenario_values = results["scenarios"]
    pass_conditions = {
        "repeated_positive_grows": bool(scenario_values["repeated_positive_evidence"]["monotonic_non_decreasing"])
        and scenario_values["repeated_positive_evidence"]["final_score"] > 0.0,
        "noise_bounded": bool(scenario_values["low_energy_noise_bounded"]["below_repeated_positive"]),
        "negative_accumulates": bool(scenario_values["repeated_negative_evidence"]["monotonic_non_increasing"])
        and scenario_values["repeated_negative_evidence"]["final_score"] < 0.0,
        "anchors_stable": bool(scenario_values["anchor_relation_stability"]["stable"]),
        "ratio_preserved": bool(scenario_values["multi_anchor_ratio"]["ratio_ok"]),
        "idle_no_drift": bool(scenario_values["idle_no_drift"]["stable"]),
        "budget_bounded": int(summary.get("token_count", 0) or 0) <= int(summary.get("token_limit", 0) or 0),
    }
    results["summary"] = {
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
        "online_embedding": summary,
    }

    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    payload = run_energy_learning_stability_experiment(
        output_path=Path(__file__).with_name("energy_learning_stability_latest.json")
    )
    print(json.dumps({"passed": payload["summary"]["passed"], "output_path": str(Path(__file__).with_name("energy_learning_stability_latest.json"))}, ensure_ascii=False))
