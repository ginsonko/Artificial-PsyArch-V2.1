from __future__ import annotations

import json
from pathlib import Path

from core.action import ActionConsequencePlanner
from core.runtime import APV21Runtime


def _round4(value: float) -> float:
    return round(float(value), 4)


def _planner() -> ActionConsequencePlanner:
    return ActionConsequencePlanner(
        enabled=True,
        selection_threshold=0.1,
        max_selected_actions=1,
        fatigue_decay=0.92,
        fatigue_step=0.0,
        bias_learning_rate=0.0,
        bias_gain=0.0,
        confidence_gain=0.18,
        wait_base_drive=0.18,
        outcome_memory_enabled=True,
        outcome_memory_learning_rate=0.22,
        outcome_memory_decay_per_tick=0.998,
        outcome_memory_support_scale=2.0,
        outcome_memory_max_drive_bias=0.75,
    )


def _empty_plan(planner: ActionConsequencePlanner, tick: int) -> dict:
    return planner.plan(
        tick_index=tick,
        state_snapshot_items=[],
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
    )


def _candidate(plan: dict, action_id: str) -> dict:
    return next(row for row in plan["candidates"] if str(row.get("action_id", "") or "") == action_id)


def run_action_outcome_learning_experiment(*, output_path: str | Path | None = None) -> dict:
    """
    Probe the action-shaping layer without letting reward/punishment become
    concept teaching.
    """

    results: dict[str, dict] = {"schema_id": "action_outcome_learning/v1", "scenarios": {}}

    failure_planner = _planner()
    failure_action = [
        {
            "action_id": "action::inspect_residual",
            "actuator_id": "actuator::attention",
            "predicted_outcome": {"reward": 0.08, "punishment": 0.08, "correctness": 0.04, "pressure": 0.03, "confidence": 0.5},
        }
    ]
    failure_biases: list[float] = []
    for tick in range(8):
        _empty_plan(failure_planner, tick)
        trace = failure_planner.record_feedback(
            selected_actions=failure_action,
            observed_feedback={"reward": 0.0, "punishment": 0.62, "correctness": 0.0, "confidence": 0.88},
        )
        estimate = next(row for row in trace["outcome_memory"]["estimates"] if row["action_id"] == "action::inspect_residual")
        failure_biases.append(float(estimate["drive_bias"]))
    failure_plan = failure_planner.plan(
        tick_index=9,
        state_snapshot_items=[],
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {"pressure": 1.0, "dissonance": 1.0}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
    )
    failure_candidate = _candidate(failure_plan, "action::inspect_residual")
    results["scenarios"]["repeated_failure_suppresses_drive"] = {
        "drive_biases": [_round4(value) for value in failure_biases],
        "final_drive_bias": _round4(failure_biases[-1]),
        "candidate_outcome_drive_bias": _round4(float(failure_candidate.get("outcome_drive_bias", 0.0) or 0.0)),
        "outcome_support": _round4(float(failure_candidate.get("outcome_memory_estimate", {}).get("support", 0.0) or 0.0)),
        "failure_count": int(failure_candidate.get("outcome_memory_estimate", {}).get("failure_count", 0) or 0),
    }

    success_planner = _planner()
    success_action = [
        {
            "action_id": "action::replay_recent_context",
            "actuator_id": "actuator::memory",
            "predicted_outcome": {"reward": 0.12, "punishment": 0.04, "correctness": 0.12, "pressure": 0.02, "confidence": 0.55},
        }
    ]
    success_biases: list[float] = []
    for tick in range(8):
        _empty_plan(success_planner, tick)
        trace = success_planner.record_feedback(
            selected_actions=success_action,
            observed_feedback={"reward": 0.52, "punishment": 0.0, "correctness": 0.42, "confidence": 0.9},
        )
        estimate = next(row for row in trace["outcome_memory"]["estimates"] if row["action_id"] == "action::replay_recent_context")
        success_biases.append(float(estimate["drive_bias"]))
    success_plan = success_planner.plan(
        tick_index=9,
        state_snapshot_items=[],
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {"expectation": 0.4, "grasp": 0.3}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {"confidence": 0.5}},
    )
    success_candidate = _candidate(success_plan, "action::replay_recent_context")
    results["scenarios"]["repeated_success_promotes_drive"] = {
        "drive_biases": [_round4(value) for value in success_biases],
        "final_drive_bias": _round4(success_biases[-1]),
        "candidate_outcome_drive_bias": _round4(float(success_candidate.get("outcome_drive_bias", 0.0) or 0.0)),
        "outcome_support": _round4(float(success_candidate.get("outcome_memory_estimate", {}).get("support", 0.0) or 0.0)),
        "success_count": int(success_candidate.get("outcome_memory_estimate", {}).get("success_count", 0) or 0),
    }

    runtime = APV21Runtime()
    feedback_items = runtime._build_action_feedback_items(
        selected_actions=[
            {
                "action_id": "action::inspect_residual",
                "predicted_outcome": {"reward": 0.0, "punishment": 0.2, "correctness": 0.0, "pressure": 0.2},
                "consequence_estimate": {},
            }
        ],
        observed_feedback={"reward": 0.0, "punishment": 0.8, "correctness": 0.0, "confidence": 0.9},
        planner_feedback={
            "outcome_memory": {
                "estimates": [
                    {
                        "action_id": "action::inspect_residual",
                        "support": 0.5,
                        "drive_bias": -0.2,
                    }
                ]
            }
        },
        causal_window={"schema_id": "action_causal_window/v1", "action_ids": ["action::inspect_residual"]},
    )
    item = feedback_items[0]
    results["scenarios"]["punishment_feedback_is_virtual_drive_shaping"] = {
        "real_energy": _round4(float(item.get("real_energy", 0.0) or 0.0)),
        "virtual_energy": _round4(float(item.get("virtual_energy", 0.0) or 0.0)),
        "energy_semantics": dict((item.get("anchor_meta", {}) or {}).get("feedback_energy_semantics", {}) or {}),
        "outcome_drive_bias": _round4(float((item.get("anchor_meta", {}) or {}).get("outcome_memory_estimate", {}).get("drive_bias", 0.0) or 0.0)),
    }

    scenario = results["scenarios"]
    pass_conditions = {
        "failure_suppresses": scenario["repeated_failure_suppresses_drive"]["final_drive_bias"] < 0.0
        and scenario["repeated_failure_suppresses_drive"]["candidate_outcome_drive_bias"] < 0.0
        and scenario["repeated_failure_suppresses_drive"]["failure_count"] >= 8,
        "success_promotes": scenario["repeated_success_promotes_drive"]["final_drive_bias"] > 0.0
        and scenario["repeated_success_promotes_drive"]["candidate_outcome_drive_bias"] > 0.0
        and scenario["repeated_success_promotes_drive"]["success_count"] >= 8,
        "punishment_visible_as_virtual": scenario["punishment_feedback_is_virtual_drive_shaping"]["real_energy"] == 0.0
        and scenario["punishment_feedback_is_virtual_drive_shaping"]["virtual_energy"] > 0.0
        and scenario["punishment_feedback_is_virtual_drive_shaping"]["outcome_drive_bias"] < 0.0,
    }
    results["summary"] = {
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }

    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    payload = run_action_outcome_learning_experiment(
        output_path=Path(__file__).with_name("action_outcome_learning_latest.json")
    )
    print(json.dumps({"passed": payload["summary"]["passed"], "output_path": str(Path(__file__).with_name("action_outcome_learning_latest.json"))}, ensure_ascii=False))
