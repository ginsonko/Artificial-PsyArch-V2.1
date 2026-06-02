from __future__ import annotations

import json
from pathlib import Path
from statistics import mean
from typing import Any, Callable

from experiments.bc_noisy_learning_recall import run_bc_noisy_learning_recall_experiment
from experiments.continuous_multimodal_calm_reset import run_continuous_multimodal_calm_reset_experiment
from experiments.continuous_multimodal_prediction_error import run_continuous_multimodal_prediction_error_experiment
from experiments.energy_learning_stability import run_energy_learning_stability_experiment
from experiments.long_horizon_prediction_error import run_long_horizon_prediction_error_experiment


ExperimentRunner = Callable[..., dict]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _avg(values: list[float]) -> float:
    return mean(values) if values else 0.0


def _passed(payload: dict) -> bool:
    return bool((payload.get("summary", {}) or {}).get("passed", False))


def _write_sub_result(root: Path, name: str, runner: ExperimentRunner) -> dict:
    output_path = root / "sub_results" / f"{name}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = runner(output_path=output_path)
    return {"name": name, "output_path": str(output_path), "payload": payload}


def _prediction_summary(name: str, payload: dict) -> dict:
    trend = dict(payload.get("trend", {}) or {})
    probes = list(payload.get("probes", []) or [])
    errors = [_safe_float(value) for value in list(trend.get("weighted_prediction_errors", []) or [])]
    correct_virtuals = [_safe_float(value) for value in list(trend.get("correct_virtuals", []) or [])]
    wrong_virtuals = [_safe_float(value) for value in list(trend.get("wrong_virtuals", []) or [])]
    top1_correct_virtuals = [_safe_float(value) for value in list(trend.get("top1_correct_virtuals", []) or [])]
    final_correct = _safe_float(trend.get("final_correct_virtual", correct_virtuals[-1] if correct_virtuals else 0.0))
    initial_correct = _safe_float(trend.get("initial_correct_virtual", correct_virtuals[0] if correct_virtuals else 0.0))
    final_error = _safe_float(trend.get("final_error", errors[-1] if errors else 0.0))
    initial_error = _safe_float(trend.get("initial_error", errors[0] if errors else 0.0))
    first_half = _safe_float(trend.get("first_half_error_avg", _avg(errors[: max(1, len(errors) // 2)])))
    second_half = _safe_float(trend.get("second_half_error_avg", _avg(errors[max(1, len(errors) // 2) :])))
    final_top1 = _safe_float(trend.get("final_top1_correct_virtual", top1_correct_virtuals[-1] if top1_correct_virtuals else 0.0))
    final_wrong = wrong_virtuals[-1] if wrong_virtuals else 0.0
    return {
        "name": name,
        "passed": _passed(payload),
        "probe_count": len(probes),
        "initial_error": _round4(initial_error),
        "final_error": _round4(final_error),
        "first_half_error_avg": _round4(first_half),
        "second_half_error_avg": _round4(second_half),
        "initial_correct_virtual": _round4(initial_correct),
        "final_correct_virtual": _round4(final_correct),
        "final_top1_correct_virtual": _round4(final_top1),
        "final_wrong_virtual": _round4(final_wrong),
        "error_improved": final_error < initial_error,
        "late_window_improved": second_half < first_half,
        "correct_virtual_grew": final_correct > initial_correct,
        "cstar_above_top1": final_correct > final_top1,
        "wrong_below_correct": final_wrong < final_correct,
    }


def _calm_summary(payload: dict) -> dict:
    reset = dict(payload.get("calm_reset_query", {}) or {})
    target_bn = list(reset.get("target_bn", []) or [])
    target_cn = list(reset.get("target_cn", []) or [])
    training = dict(payload.get("training", {}) or {})
    predicted = [label for row in target_cn for label in list((row or {}).get("predicted_labels", []) or [])]
    return {
        "passed": _passed(payload),
        "target_bn_top": str((target_bn[0] if target_bn else {}).get("source_text", "") or ""),
        "reset_bn_top_is_target": bool(target_bn) and "target_scene" in str(target_bn[0].get("source_text", "") or ""),
        "predicts_safe_successor": "text::safe_successor" in predicted,
        "predicts_reward": "signal::reward::safe_outcome" in predicted,
        "calm_no_new_state_snapshot": training.get("latest_memory_tick_before_calm") == training.get("latest_memory_tick_after_calm"),
        "target_similarity": _round4(_safe_float(training.get("target_similarity"))),
        "noise_similarity": _round4(_safe_float(training.get("noise_similarity"))),
        "negative_similarity": _round4(_safe_float(training.get("negative_similarity"))),
    }


def _bc_summary(payload: dict) -> dict:
    training = dict(payload.get("training", {}) or {})
    reset = dict(payload.get("reset_query", {}) or {})
    target_support = [_safe_float(value) for value in list(training.get("target_support_by_episode", []) or [])]
    negative_support = [_safe_float(value) for value in list(training.get("negative_support_by_episode", []) or [])]
    predicted = [label for row in list(reset.get("cn", []) or []) for label in list((row or {}).get("predicted_labels", []) or [])]
    return {
        "passed": _passed(payload),
        "bn_recall_prefers_target": bool(reset.get("bn")) and "target_context" in str(reset["bn"][0].get("source_text", "") or ""),
        "cn_predicts_target_good": "text::target_good" in predicted,
        "cn_predicts_outcome_ok": "text::outcome_ok" in predicted,
        "target_support_grew": bool(target_support) and target_support[-1] > target_support[0],
        "negative_support_grew": bool(negative_support) and negative_support[-1] > negative_support[0],
        "target_similarity": _round4(_safe_float(reset.get("target_similarity"))),
        "noise_similarity": _round4(_safe_float(reset.get("noise_similarity"))),
        "negative_similarity": _round4(_safe_float(reset.get("negative_similarity"))),
    }


def _energy_summary(payload: dict) -> dict:
    scenarios = dict(payload.get("scenarios", {}) or {})
    repeated = dict(scenarios.get("repeated_positive_evidence", {}) or {})
    noise = dict(scenarios.get("low_energy_noise_bounded", {}) or {})
    anchor = dict(scenarios.get("anchor_relation_stability", {}) or {})
    ratio = dict(scenarios.get("multi_anchor_ratio", {}) or {})
    idle = dict(scenarios.get("idle_no_drift", {}) or {})
    return {
        "passed": _passed(payload),
        "repeated_positive_final": _round4(_safe_float(repeated.get("final_score"))),
        "noise_final": _round4(_safe_float(noise.get("final_score"))),
        "noise_below_repeated_positive": bool(noise.get("below_repeated_positive", False)),
        "anchors_stable": bool(anchor.get("stable", False)),
        "ratio_preserved": bool(ratio.get("ratio_ok", False)),
        "idle_no_drift": bool(idle.get("stable", False)),
    }


def _structured_learning_coverage(payloads: list[dict]) -> dict:
    by_type: dict[str, int] = {}
    by_layer: dict[str, int] = {}
    for payload in payloads:
        candidates = [
            payload.get("structured_learning_events", {}),
            (payload.get("online_learning", {}) or {}).get("structured_learning_events", {}),
        ]
        for structured in candidates:
            if not isinstance(structured, dict):
                continue
            for key, value in dict(structured.get("total_by_type", {}) or {}).items():
                by_type[str(key)] = by_type.get(str(key), 0) + int(value or 0)
            for key, value in dict(structured.get("total_by_layer", {}) or {}).items():
                by_layer[str(key)] = by_layer.get(str(key), 0) + int(value or 0)
    required_types = {"prediction_error_positive", "prediction_error_negative", "order_transition", "multimodal_binding"}
    required_layers = {"content_recognition_embedding", "relation_order_embedding", "multimodal_binding_embedding"}
    return {
        "total_by_type": dict(sorted(by_type.items())),
        "total_by_layer": dict(sorted(by_layer.items())),
        "required_types_present": sorted(required_types & set(by_type)),
        "required_layers_present": sorted(required_layers & set(by_layer)),
        "covers_required_types": required_types <= set(by_type),
        "covers_required_layers": required_layers <= set(by_layer),
    }


def _public_report(result: dict) -> str:
    metrics = dict(result.get("unified_metrics", {}) or {})
    conditions = dict(result.get("pass_conditions", {}) or {})
    condition_rows = "\n".join(f"| `{key}` | {'通过' if value else '未通过'} |" for key, value in conditions.items())
    sub_rows = []
    for row in list(result.get("sub_experiments", []) or []):
        sub_rows.append(f"| `{row['name']}` | {'通过' if row['passed'] else '未通过'} | `{row['output_path']}` |")
    prediction_rows = []
    for row in list(metrics.get("prediction_trends", []) or []):
        prediction_rows.append(
            "| `{name}` | {initial_error} | {final_error} | {initial_correct_virtual} | {final_correct_virtual} | {final_wrong_virtual} |".format(
                **row
            )
        )
    return f"""# APV2.1 P1-I-3 长期预测误差综合课程报告

日期: 2026-05-30

## 结论

P1-I-3 是一个短期可靠性综合验收, 不是最终数小时/数天长跑。它把已有的长期预测误差、多模态噪声学习、冷静重置、在线学习稳定性实验组织成同一个证据面板。

总结果: **{'通过' if result.get('passed') else '未通过'}**

## 子实验

| 实验 | 结果 | 产物 |
| --- | --- | --- |
{chr(10).join(sub_rows)}

## 预测误差趋势

| 实验 | initial error | final error | initial correct virtual | final correct virtual | final wrong virtual |
| --- | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(prediction_rows)}

解释: C* virtual energy 表示在当前 Bn 支持和固定预测预算下的预测强烈度/把握, 不是事件发生次数。多 B 聚合强于 top-1 Cn, 表示多个历史对象共同把预测预算分给同一后继。

## 通过条件

| 条件 | 结果 |
| --- | --- |
{condition_rows}

## 冷静重置

```json
{json.dumps(metrics.get('calm_reset', {}), ensure_ascii=False, indent=2)}
```

## 在线学习覆盖

```json
{json.dumps(metrics.get('structured_learning_coverage', {}), ensure_ascii=False, indent=2)}
```

## 远期长跑规划

1. 把本报告中的子实验扩展为小时级/天级长跑, 并记录稳定性曲线。
2. 把 P1-J 观测台系列接入长跑只读播放器, 展示连续 tick 的视觉/听觉/文本重建。
3. 加入持久化数据库冷启动/热窗口/冷历史召回一致性审计。
4. 将所有实验总表作为长跑选择清单, 每轮只选代表性子集, 防止测试成本失控。
"""


def run_p1i_long_run_evidence_curriculum(*, output_dir: str | Path | None = None) -> dict:
    """
    Build a read-only evidence board for APV2.1 long-run prediction error.

    This function intentionally composes existing experiments instead of
    inventing a new cognitive shortcut. The curriculum controls only external
    evidence and metric aggregation; Bn/Cn/C* results still come from the same
    MemoryStore recall, successor, online-learning, relation, and numeric paths.
    """

    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("p1i_long_run_evidence_curriculum")
    root.mkdir(parents=True, exist_ok=True)
    sub_runs = [
        _write_sub_result(root, "long_horizon_prediction_error", run_long_horizon_prediction_error_experiment),
        _write_sub_result(root, "continuous_multimodal_prediction_error", run_continuous_multimodal_prediction_error_experiment),
        _write_sub_result(root, "continuous_multimodal_calm_reset", run_continuous_multimodal_calm_reset_experiment),
        _write_sub_result(root, "bc_noisy_learning_recall", run_bc_noisy_learning_recall_experiment),
        _write_sub_result(root, "energy_learning_stability", run_energy_learning_stability_experiment),
    ]
    payload_by_name = {row["name"]: row["payload"] for row in sub_runs}
    prediction_trends = [
        _prediction_summary("long_horizon_prediction_error", payload_by_name["long_horizon_prediction_error"]),
        _prediction_summary("continuous_multimodal_prediction_error", payload_by_name["continuous_multimodal_prediction_error"]),
    ]
    calm_reset = _calm_summary(payload_by_name["continuous_multimodal_calm_reset"])
    bc_noise = _bc_summary(payload_by_name["bc_noisy_learning_recall"])
    energy_stability = _energy_summary(payload_by_name["energy_learning_stability"])
    structured = _structured_learning_coverage(
        [
            payload_by_name["long_horizon_prediction_error"],
            payload_by_name["continuous_multimodal_prediction_error"],
            payload_by_name["continuous_multimodal_calm_reset"],
            payload_by_name["bc_noisy_learning_recall"],
        ]
    )
    pass_conditions = {
        "all_sub_experiments_passed": all(_passed(row["payload"]) for row in sub_runs),
        "text_prediction_error_improves": bool(prediction_trends[0]["error_improved"] and prediction_trends[0]["late_window_improved"]),
        "multimodal_prediction_error_improves": bool(prediction_trends[1]["error_improved"] and prediction_trends[1]["late_window_improved"]),
        "text_correct_virtual_grows": bool(prediction_trends[0]["correct_virtual_grew"]),
        "multimodal_correct_virtual_grows": bool(prediction_trends[1]["correct_virtual_grew"]),
        "cstar_aggregation_visible": all(row["cstar_above_top1"] for row in prediction_trends),
        "wrong_virtual_below_correct": all(row["wrong_below_correct"] for row in prediction_trends),
        "calm_reset_recalls_b_and_c": bool(
            calm_reset["reset_bn_top_is_target"]
            and calm_reset["predicts_safe_successor"]
            and calm_reset["predicts_reward"]
            and calm_reset["calm_no_new_state_snapshot"]
        ),
        "bc_noise_learning_direction_ok": bool(
            bc_noise["bn_recall_prefers_target"]
            and bc_noise["cn_predicts_target_good"]
            and bc_noise["cn_predicts_outcome_ok"]
            and bc_noise["target_support_grew"]
            and bc_noise["negative_support_grew"]
        ),
        "energy_stability_ok": bool(
            energy_stability["noise_below_repeated_positive"]
            and energy_stability["anchors_stable"]
            and energy_stability["ratio_preserved"]
            and energy_stability["idle_no_drift"]
        ),
        "structured_learning_coverage_ok": bool(structured["covers_required_types"] and structured["covers_required_layers"]),
    }
    result = {
        "schema_id": "p1i_long_run_evidence_curriculum/v1",
        "humanlike_testing": {
            "tick_seconds": 0.1,
            "judgement": "trend_window_and_calm_reset_not_single_tick_reflex",
            "scope": "short_reliable_curriculum_before_future_long_run",
        },
        "cognition_feedback": "none",
        "sub_experiments": [
            {
                "name": row["name"],
                "passed": _passed(row["payload"]),
                "output_path": row["output_path"],
                "schema_id": str(row["payload"].get("schema_id", "") or ""),
            }
            for row in sub_runs
        ],
        "unified_metrics": {
            "prediction_trends": prediction_trends,
            "calm_reset": calm_reset,
            "bc_noise_learning": bc_noise,
            "energy_stability": energy_stability,
            "structured_learning_coverage": structured,
        },
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
        "energy_semantics": "cstar_virtual_energy_means_prediction_strength_under_fixed_budget_not_occurrence_count",
        "future_long_run_plan": [
            "promote the same evidence schema to hour/day scale runs",
            "sample P1-J observatory players as read-only visualization evidence",
            "add PostgreSQL warm-load and cold-history recall consistency audits",
            "select representative experiments from APV2.1 experiment catalog instead of rerunning every showcase every time",
        ],
    }
    json_path = root / "p1i_long_run_evidence_curriculum_latest.json"
    report_path = root / "APV21_P1I_long_run_evidence_report.md"
    result["output_paths"] = {
        "json": str(json_path),
        "report": str(report_path),
    }
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(_public_report(result), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_p1i_long_run_evidence_curriculum(), ensure_ascii=False, indent=2))
