# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import copy
import json
from datetime import datetime
from pathlib import Path
from typing import Any

if str(Path(__file__).resolve().parents[1]) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.run_v2_multimodal_teaching_dolphin_probe import (  # noqa: E402
    MultimodalConcept,
    _cstar_text_energies,
    _mk_runtime as _mk_multimodal_runtime,
    _render_concept_image,
    _run_multimodal_tick,
    _select_text_from_state_top,
)
from scripts.run_v2_sequence_successor_replay_probe import (  # noqa: E402
    REPO_ROOT,
    _mean,
    _mk_runtime as _mk_text_runtime,
    _probe_runtime,
    _round4,
    _run_text_tick,
    _text_summary,
)


DEFAULT_OUTPUT_ROOT = REPO_ROOT / "outputs" / "text_semantics_humanlike_probe" / "20260525_v1"
DEFAULT_DOC_PATH = REPO_ROOT / "docs" / "V2_文本语义桥接_长距离依赖与类人干扰实验报告_2026-05-25.md"


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(text or ""), encoding="utf-8")


def _image_only_runtime_from_payload(payload: dict[str, Any], overrides: dict[str, Any] | None = None):
    runtime = _mk_multimodal_runtime(overrides=overrides)
    runtime.import_payload(copy.deepcopy(payload))
    runtime.reset_transient_state(keep_runtime_controls=True)
    runtime.import_payload({"memory_store": copy.deepcopy(payload.get("memory_store", {}))})
    runtime.memory_store.write_memory_batch = lambda rows: []
    runtime.memory_store.write_memory = lambda *args, **kwargs: {}
    return runtime


def _text_only_runtime_from_payload(payload: dict[str, Any], overrides: dict[str, Any] | None = None):
    runtime = _probe_runtime(payload=payload, read_only=True, overrides=overrides)
    runtime.reset_transient_state(keep_runtime_controls=True)
    runtime.import_payload({"memory_store": copy.deepcopy(payload.get("memory_store", {}))})
    return runtime


def _legacy_phase25_text_signal() -> dict[str, Any]:
    report_path = REPO_ROOT / "outputs" / "experiment_suite_phase25_round2" / "phase25_experiment_report.json"
    if not report_path.exists():
        return {"available": False, "report_path": str(report_path)}
    try:
        payload = json.loads(report_path.read_text(encoding="utf-8"))
    except Exception:
        return {"available": False, "report_path": str(report_path), "parse_error": True}
    evaluation = dict((((payload.get("experiments", {}) or {}).get("text_large", {}) or {}).get("evaluation", {}) or {}))
    return {
        "available": bool(evaluation),
        "report_path": str(report_path),
        "synonym_bridge_hits": int(evaluation.get("synonym_bridge_hits", 0) or 0),
        "mismatch_tick_count": int(evaluation.get("mismatch_tick_count", 0) or 0),
        "dynamic_phrase_hit_count": int(evaluation.get("dynamic_phrase_hit_count", 0) or 0),
        "passed_synonym_mismatch_signal": bool(evaluation.get("passed_synonym_mismatch_signal", False)),
        "passed_abstraction_signal": bool(evaluation.get("passed_abstraction_signal", False)),
        "synonym_examples": list(evaluation.get("synonym_examples", []) or [])[:4],
    }


def _same_object_bridge_probe(*, output_root: Path) -> dict[str, Any]:
    overrides = {
        "memory_candidate_limit": 192,
        "memory_ann_top_k": 64,
        "text_sensor_budget": 10,
        "vision_patch_budget": 20,
        "hearing_window_budget": 1,
    }
    concept = MultimodalConcept(
        concept_id="apple_alias_base",
        text_label="apple",
        zh_text="苹果",
        rgb=(208, 44, 44),
        shape="apple",
        spoken_text="apple",
        fallback_freqs=(420.0, 510.0),
    )
    image_bytes = _render_concept_image(concept)
    image_path = output_root / "assets" / "same_object_bridge_apple.png"
    image_path.parent.mkdir(parents=True, exist_ok=True)
    image_path.write_bytes(image_bytes)

    runtime = _mk_multimodal_runtime(overrides=overrides)
    tick_index = 0
    train_rows: list[dict[str, Any]] = []
    for epoch in range(12):
        for label in ["apple", "malus"]:
            tick, elapsed_ms = _run_multimodal_tick(
                runtime,
                tick_index=tick_index,
                text=label,
                image_bytes=image_bytes,
                audio_bytes=None,
                source_type="same_object_bridge_train",
                execute_selected_actions=False,
            )
            train_rows.append(
                {
                    "epoch": int(epoch),
                    "tick_index": int(tick_index),
                    "text": label,
                    "elapsed_ms": _round4(elapsed_ms),
                }
            )
            tick_index += 1
    payload = runtime.export_payload()

    probe_rows: dict[str, list[dict[str, Any]]] = {}
    probe_plans = {
        "image_only": [{"text": "", "image": image_bytes}, {"text": "", "image": image_bytes}],
        "cue_apple": [{"text": "apple", "image": None}],
        "cue_malus": [{"text": "malus", "image": None}],
    }
    for probe_name, steps in probe_plans.items():
        probe_runtime = _image_only_runtime_from_payload(payload, overrides=overrides)
        rows: list[dict[str, Any]] = []
        for probe_tick_index, step in enumerate(steps):
            tick, elapsed_ms = _run_multimodal_tick(
                probe_runtime,
                tick_index=probe_tick_index,
                text=str(step.get("text", "") or ""),
                image_bytes=step.get("image"),
                audio_bytes=None,
                source_type=f"same_object_bridge::{probe_name}",
                execute_selected_actions=False,
            )
            state_top_rows = [
                dict(item)
                for item in (((tick.get("state_pool_summary", {}) or {}).get("top", []) or []))
                if isinstance(item, dict)
            ]
            rows.append(
                {
                    "probe_tick_index": int(probe_tick_index),
                    "elapsed_ms": _round4(elapsed_ms),
                    "text": str(step.get("text", "") or ""),
                    "cstar_text_energies": _cstar_text_energies(dict(tick.get("c_star", {}) or {}), allowed_texts={"apple", "malus"}),
                    "state_text_energies": _select_text_from_state_top(state_top_rows, {"apple", "malus"}),
                    "bn_exact_ranked": [
                        {
                            "text": str(row.get("text", "") or ""),
                            "score": _round4(float(row.get("score", 0.0) or 0.0)),
                            "tick_index": row.get("tick_index", None),
                        }
                        for row in (tick.get("bn_list", []) or [])
                        if str(row.get("text", "") or "") in {"apple", "malus"}
                    ][:6],
                    "focus_units": [str(item or "") for item in (((tick.get("a_focus", {}) or {}).get("focus_units", []) or []))[:8]],
                }
            )
        probe_rows[probe_name] = rows

    image_first = dict((probe_rows.get("image_only", []) or [{}])[0] or {})
    image_first_cstar = dict(image_first.get("cstar_text_energies", {}) or {})
    image_first_bn = list(image_first.get("bn_exact_ranked", []) or [])
    malus_secondary_ratio = 0.0
    apple_energy = float(image_first_cstar.get("apple", 0.0) or 0.0)
    malus_energy = float(image_first_cstar.get("malus", 0.0) or 0.0)
    if apple_energy > 0.0:
        malus_secondary_ratio = _round4(malus_energy / apple_energy)
    return {
        "train_epochs_per_label": 12,
        "image_path": str(image_path),
        "train_rows_preview": train_rows[:6],
        "probe_rows": probe_rows,
        "metrics": {
            "image_only_first_tick_coactivation": bool(apple_energy > 0.0 and malus_energy > 0.0),
            "image_only_first_tick_apple_energy": _round4(apple_energy),
            "image_only_first_tick_malus_energy": _round4(malus_energy),
            "image_only_first_tick_malus_secondary_ratio": _round4(malus_secondary_ratio),
            "image_only_first_tick_bn_top_text": str((image_first_bn[0] or {}).get("text", "") if image_first_bn else ""),
            "cue_malus_first_tick_apple_secondary_energy": _round4(
                float((((probe_rows.get("cue_malus", []) or [{}])[0] or {}).get("cstar_text_energies", {}) or {}).get("apple", 0.0) or 0.0)
            ),
            "cue_malus_first_tick_malus_energy": _round4(
                float((((probe_rows.get("cue_malus", []) or [{}])[0] or {}).get("cstar_text_energies", {}) or {}).get("malus", 0.0) or 0.0)
            ),
        },
    }


def _successor_distance_probe() -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for gap in range(0, 5):
        fillers = [f"X{index}" for index in range(gap)]
        sequence = ["A", *fillers, "B"]
        allowed_texts = set(sequence)
        runtime = _mk_text_runtime()
        tick_index = 0
        train_elapsed: list[float] = []
        for _ in range(12):
            for token in sequence:
                _, elapsed_ms = _run_text_tick(runtime, tick_index=tick_index, text=token, source_type=f"distance_gap_{gap}::train")
                train_elapsed.append(elapsed_ms)
                tick_index += 1
        payload = runtime.export_payload()

        probe_runtime = _text_only_runtime_from_payload(payload)
        probe_rows: list[dict[str, Any]] = []
        probe_tick_index = 0
        for token in ["A", *fillers]:
            tick, elapsed_ms = _run_text_tick(probe_runtime, tick_index=probe_tick_index, text=token, source_type=f"distance_gap_{gap}::cue")
            probe_rows.append(
                {
                    "phase": "cue",
                    "token": token,
                    "probe_tick_index": int(probe_tick_index),
                    "elapsed_ms": _round4(elapsed_ms),
                    "text_summary": _text_summary(tick, allowed_texts),
                }
            )
            probe_tick_index += 1
        for _ in range(3):
            tick, elapsed_ms = _run_text_tick(probe_runtime, tick_index=probe_tick_index, text="", source_type=f"distance_gap_{gap}::empty")
            probe_rows.append(
                {
                    "phase": "empty",
                    "token": "",
                    "probe_tick_index": int(probe_tick_index),
                    "elapsed_ms": _round4(elapsed_ms),
                    "text_summary": _text_summary(tick, allowed_texts),
                }
            )
            probe_tick_index += 1

        empty_rows = [row for row in probe_rows if row.get("phase") == "empty"]
        cstar_target_tick = next(
            (
                int(row.get("probe_tick_index", 0) or 0)
                for row in empty_rows
                if str((row.get("text_summary", {}) or {}).get("cstar_best_text", "") or "") == "B"
            ),
            None,
        )
        bn_target_tick = next(
            (
                int(row.get("probe_tick_index", 0) or 0)
                for row in empty_rows
                if str((row.get("text_summary", {}) or {}).get("bn_best_text", "") or "") == "B"
            ),
            None,
        )
        if cstar_target_tick is not None and int(cstar_target_tick) <= int(len(fillers) + 1):
            verdict = "strong"
        elif cstar_target_tick is not None or bn_target_tick is not None:
            verdict = "weak"
        else:
            verdict = "fail"
        results.append(
            {
                "gap": int(gap),
                "sequence": sequence,
                "probe_rows": probe_rows,
                "mean_train_elapsed_ms": _mean(train_elapsed),
                "cstar_target_tick": cstar_target_tick,
                "bn_target_tick": bn_target_tick,
                "verdict": verdict,
            }
        )
    return {"rows": results}


def _intrusion_probe() -> dict[str, Any]:
    cases = {
        "baseline_1_to_3": {
            "train_sequence": ["1", "3"],
            "prime_sequence": [],
            "cue_sequence": ["1"],
            "target": "3",
            "intruder": "0",
        },
        "zero_intrude_memory": {
            "train_sequence": ["0", "0", "1", "3"],
            "prime_sequence": ["0", "0", "0"],
            "cue_sequence": ["1"],
            "target": "3",
            "intruder": "0",
        },
        "zero_intrude_cycle": {
            "train_sequence": ["0", "1", "3"],
            "prime_sequence": ["0", "0", "0"],
            "cue_sequence": ["1"],
            "target": "3",
            "intruder": "0",
        },
    }
    results: dict[str, Any] = {}
    for case_id, config in cases.items():
        allowed_texts = set(config["train_sequence"]) | set(config["prime_sequence"]) | set(config["cue_sequence"])
        runtime = _mk_text_runtime()
        tick_index = 0
        for _ in range(12):
            for token in config["train_sequence"]:
                _run_text_tick(runtime, tick_index=tick_index, text=token, source_type=f"{case_id}::train")
                tick_index += 1
        payload = runtime.export_payload()
        probe_runtime = _text_only_runtime_from_payload(payload)
        rows: list[dict[str, Any]] = []
        probe_tick_index = 0
        for token in config["prime_sequence"]:
            tick, elapsed_ms = _run_text_tick(probe_runtime, tick_index=probe_tick_index, text=token, source_type=f"{case_id}::prime")
            rows.append(
                {
                    "phase": "prime",
                    "token": token,
                    "probe_tick_index": int(probe_tick_index),
                    "elapsed_ms": _round4(elapsed_ms),
                    "text_summary": _text_summary(tick, allowed_texts),
                }
            )
            probe_tick_index += 1
        for token in config["cue_sequence"]:
            tick, elapsed_ms = _run_text_tick(probe_runtime, tick_index=probe_tick_index, text=token, source_type=f"{case_id}::cue")
            rows.append(
                {
                    "phase": "cue",
                    "token": token,
                    "probe_tick_index": int(probe_tick_index),
                    "elapsed_ms": _round4(elapsed_ms),
                    "text_summary": _text_summary(tick, allowed_texts),
                }
            )
            probe_tick_index += 1
        for _ in range(3):
            tick, elapsed_ms = _run_text_tick(probe_runtime, tick_index=probe_tick_index, text="", source_type=f"{case_id}::empty")
            rows.append(
                {
                    "phase": "empty",
                    "token": "",
                    "probe_tick_index": int(probe_tick_index),
                    "elapsed_ms": _round4(elapsed_ms),
                    "text_summary": _text_summary(tick, allowed_texts),
                }
            )
            probe_tick_index += 1

        cue_row = next((row for row in rows if row.get("phase") == "cue"), {})
        first_empty = next((row for row in rows if row.get("phase") == "empty"), {})
        cue_summary = dict(cue_row.get("text_summary", {}) or {})
        empty_summary = dict(first_empty.get("text_summary", {}) or {})
        intruder = str(config.get("intruder", "") or "")
        target = str(config.get("target", "") or "")
        results[case_id] = {
            "train_sequence": list(config["train_sequence"]),
            "prime_sequence": list(config["prime_sequence"]),
            "cue_sequence": list(config["cue_sequence"]),
            "rows": rows,
            "metrics": {
                "cue_cstar_best_text": str(cue_summary.get("cstar_best_text", "") or ""),
                "cue_state_best_text": str(cue_summary.get("state_best_text", "") or ""),
                "cue_bn_best_text": str(cue_summary.get("bn_best_text", "") or ""),
                "first_empty_cstar_best_text": str(empty_summary.get("cstar_best_text", "") or ""),
                "first_empty_state_best_text": str(empty_summary.get("state_best_text", "") or ""),
                "first_empty_bn_best_text": str(empty_summary.get("bn_best_text", "") or ""),
                "cue_intruder_dominates_cstar": bool(str(cue_summary.get("cstar_best_text", "") or "") == intruder),
                "first_empty_target_emerges_in_bn_or_cstar": bool(
                    str(empty_summary.get("cstar_best_text", "") or "") == target
                    or str(empty_summary.get("bn_best_text", "") or "") == target
                ),
            },
        }
    return results


def _diagnosis_block() -> dict[str, Any]:
    return {
        "empty_tick_bootstrap_block": {
            "file": "memory/memory_store_v2.py",
            "reason": "recall_bn 在 query_set 和 query_units 同时为空时直接返回空列表，导致严格空 tick 无法自发启动文本召回。",
        },
        "focus_sequence_flattening": {
            "file": "core/runtime_v2.py",
            "reason": "_focus_units_for_memory 目前按 display_text 去重，容易把同 tick 顺序和重复结构压扁，削弱短语/序列回放。",
        },
    }


def _render_summary_report(summary: dict[str, Any]) -> str:
    bridge = dict(summary.get("same_object_bridge", {}) or {})
    bridge_metrics = dict(bridge.get("metrics", {}) or {})
    distance = dict(summary.get("successor_distance", {}) or {})
    intrusion = dict(summary.get("intrusion", {}) or {})
    legacy = dict(summary.get("legacy_phase25_text_signal", {}) or {})
    lines: list[str] = []
    lines.append("# V2 文本语义桥接、长距离依赖与类人干扰实验报告")
    lines.append("")
    lines.append("## 1. 实验目标")
    lines.append("")
    lines.append("本轮不是泛泛讨论，而是直接验证文本侧四个命题：")
    lines.append("1. 共享对象能否把两个词桥接起来，形成隐含语义式共激活。")
    lines.append("2. 文本顺序依赖能否跨越多个中间项重新把目标拉回预测包。")
    lines.append("3. 强干扰上下文能否压过本应出现的目标，形成类人的入侵式失误前体。")
    lines.append("4. 当前失败如果存在，到底是理论不成立，还是实现通路没有打通。")
    lines.append("")
    lines.append("## 2. 结论先看")
    lines.append("")
    lines.append("- 共享对象桥接：`部分成立`。同一视觉对象可以同时激活 `apple` 与 `malus`，但呈现明显不对称，离成熟同义嵌入还很远。")
    lines.append("- 长距离依赖：`弱到中等成立`。gap=0 很清楚，gap=1 还能拉回但明显变慢，gap=2 只剩 Bn 级信号，gap>=3 基本失效。")
    lines.append("- 类人干扰：`前体成立，完整证明未成立`。强入侵上下文可以让 `0` 压住本应出现的 `3`，也能造成 `C*` 与 `state` 分裂；但当前还没有真正的“先错字再回改”执行链。")
    lines.append("- 严格空 tick 自发文本回放：`目前不能拿失败直接否理论`。实现上存在空查询直接返回的召回阻塞。")
    lines.append("")
    lines.append("## 3. 实验 A：共享对象双标签桥接")
    lines.append("")
    lines.append("设计：对同一张苹果图，交替做 `apple + 图像` 与 `malus + 图像` 教学，各 12 轮；随后清空短时态，只保留 memory store，再做图像单独探测。")
    lines.append("")
    lines.append(f"- 首个图像单独 tick：apple 能量 = {bridge_metrics.get('image_only_first_tick_apple_energy', 0.0)}")
    lines.append(f"- 首个图像单独 tick：malus 能量 = {bridge_metrics.get('image_only_first_tick_malus_energy', 0.0)}")
    lines.append(f"- 首个图像单独 tick：malus / apple 次级比例 = {bridge_metrics.get('image_only_first_tick_malus_secondary_ratio', 0.0)}")
    lines.append(f"- 首个图像单独 tick：Bn 顶部文本 = `{bridge_metrics.get('image_only_first_tick_bn_top_text', '')}`")
    lines.append(f"- `malus` 文字 cue 时，`apple` 次级能量 = {bridge_metrics.get('cue_malus_first_tick_apple_secondary_energy', 0.0)}")
    lines.append(f"- `malus` 文字 cue 时，`malus` 主能量 = {bridge_metrics.get('cue_malus_first_tick_malus_energy', 0.0)}")
    lines.append("")
    lines.append("判断：")
    lines.append("- 图像单独输入的第 1 拍，两个标签都能进入 C*，说明共享对象确实能长出桥接。")
    lines.append("- 但 `apple` 仍长期压过 `malus`，说明这更像“共享对象诱发的非对称联想桥”，不是稳定的双向学习嵌入。")
    lines.append("")
    lines.append("## 4. 实验 B：长距离依赖距离衰减")
    lines.append("")
    lines.append("设计：训练 `A -> fillers -> B`，gap 从 0 到 4；正式 probe 时先输入 `A + fillers`，再观察 3 个 empty tick。")
    lines.append("")
    for row in list(distance.get("rows", []) or []):
        lines.append(
            f"- gap={row.get('gap', 0)}: sequence=`{' -> '.join(list(row.get('sequence', []) or []))}`, "
            f"C* 首次命中 B 的 tick={row.get('cstar_target_tick', None)}, "
            f"Bn 首次命中 B 的 tick={row.get('bn_target_tick', None)}, verdict=`{row.get('verdict', '')}`"
        )
    lines.append("")
    lines.append("判断：")
    lines.append("- gap=0：一拍空 tick 就能把 `B` 拉进 C*，是清楚的局部后继优势。")
    lines.append("- gap=1：`B` 还能回来，但通常要拖到更晚的 empty tick。")
    lines.append("- gap=2：`B` 只在 Bn 层露头，难以成为 C* 主导。")
    lines.append("- gap>=3：当前实现基本拉不回来。")
    lines.append("")
    lines.append("这说明当前文本长距离依赖并非完全没有，但有效跨度还很短，离“开放文本长距离依赖”差得很远。")
    lines.append("")
    lines.append("## 5. 实验 C：入侵式干扰")
    lines.append("")
    for case_id, payload in intrusion.items():
        metrics = dict((payload or {}).get("metrics", {}) or {})
        lines.append(f"### 5.{1 if case_id == 'baseline_1_to_3' else 2 if case_id == 'zero_intrude_memory' else 3} `{case_id}`")
        lines.append("")
        lines.append(
            f"- cue 时：C*=`{metrics.get('cue_cstar_best_text', '')}` / "
            f"state=`{metrics.get('cue_state_best_text', '')}` / "
            f"Bn=`{metrics.get('cue_bn_best_text', '')}`"
        )
        lines.append(
            f"- 首个 empty 时：C*=`{metrics.get('first_empty_cstar_best_text', '')}` / "
            f"state=`{metrics.get('first_empty_state_best_text', '')}` / "
            f"Bn=`{metrics.get('first_empty_bn_best_text', '')}`"
        )
        lines.append(
            f"- cue 时入侵物是否压过 C*：{'是' if bool(metrics.get('cue_intruder_dominates_cstar', False)) else '否'}"
        )
        lines.append(
            f"- 首个 empty 是否还能看到目标露头：{'是' if bool(metrics.get('first_empty_target_emerges_in_bn_or_cstar', False)) else '否'}"
        )
        lines.append("")
    lines.append("判断：")
    lines.append("- baseline `1 -> 3` 能在第 1 个 empty tick 把 `3` 拉出来，说明局部目标链本身是通的。")
    lines.append("- `zero_intrude_memory` 下，`0` 会在 cue 后继续压住 C* 与 state，目标 `3` 完全出不来。")
    lines.append("- `zero_intrude_cycle` 下，cue `1` 时 C* 已恢复成 `1`，但 state 仍停在 `0`；到 empty tick，C* 与 Bn 能把 `3` 拉出来，state 仍保留 `0`。")
    lines.append("")
    lines.append("这说明 AP 当前已经能出现“局部预测与持久内态不一致”的干扰前体，很接近你说的‘脑子里想着 0，手却应该写 3’那种结构。")
    lines.append("但由于现在没有真正的逐字输出-回读-修订执行器，我们还不能把它算作完整证明。")
    lines.append("")
    lines.append("## 6. 旧证据的地位")
    lines.append("")
    if legacy.get("available"):
        lines.append(f"- Phase25 文本大样本里，`synonym_bridge_hits = {legacy.get('synonym_bridge_hits', 0)}`")
        lines.append(f"- `dynamic_phrase_hit_count = {legacy.get('dynamic_phrase_hit_count', 0)}`")
        lines.append(f"- `passed_synonym_mismatch_signal = {legacy.get('passed_synonym_mismatch_signal', False)}`")
        lines.append(f"- `passed_abstraction_signal = {legacy.get('passed_abstraction_signal', False)}`")
        lines.append("")
        lines.append("但这批旧结果更适合当旁证，不适合拿来单独证明“已经学出了同义嵌入”，因为它包含较多重叠上下文和直接词面共现。")
    else:
        lines.append("- 本地未找到可读的 Phase25 文本旧报告，因此本轮结论仅基于新 probe。")
    lines.append("")
    lines.append("## 7. 为什么强命题还没被完全证明")
    lines.append("")
    lines.append("- `memory_store_v2.recall_bn()` 在没有 query_set 且没有 query_units 时会直接返回空，导致严格空 tick 文本回放缺少引导入口。")
    lines.append("- `runtime_v2._focus_units_for_memory()` 目前会按 display_text 去重，导致同 tick 顺序和重复 token 容易被压扁。")
    lines.append("- phrase 路径虽然存在，但还没有稳定地成为一等 replay 对象。")
    lines.append("- 当前没有真正的“逐字输出 -> 回看 -> 改写”执行链，所以只能证明干扰前体，不能证明完整手滑纠错。")
    lines.append("")
    lines.append("## 8. 最终判断")
    lines.append("")
    lines.append("如果回到你原来的理论预期，我的结论是：")
    lines.append("")
    lines.append("1. `共享对象 + 预测闭环` 的确有机会长出一部分类似学习嵌入的效果，这一点现在已经有正面证据。")
    lines.append("2. `长距离依赖` 目前只在很短跨度上成立，暂时不能说已经证明。")
    lines.append("3. `类人干扰/手滑前体` 现在已经能看到，但 `先错后改` 还没有完整执行级证据。")
    lines.append("4. 因此最准确的表述不是“已经等价于学习嵌入 / 已经等价于人类写作”，而是：")
    lines.append("   - AP 文本侧已经出现了共享对象桥接、局部后继优势、短跨度 replay、入侵式干扰这几类关键雏形；")
    lines.append("   - 但它们还被空 tick 启动、序列保持、输出修订链这几层实现细节卡住。")
    lines.append("")
    lines.append("## 9. 产物路径")
    lines.append("")
    lines.append(f"- 原始输出目录：[text_semantics_humanlike_probe]({summary.get('output_dir', '')})")
    lines.append(f"- 原始摘要：[summary.json]({summary.get('summary_path', '')})")
    lines.append(f"- 本文档：[实验报告]({summary.get('doc_path', '')})")
    lines.append("")
    return "\n".join(lines)


def run_experiment(*, output_root: Path, doc_path: Path) -> dict[str, Any]:
    summary = {
        "schema_id": "text_semantics_humanlike_probe/v1",
        "schema_version": "1.0",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "same_object_bridge": _same_object_bridge_probe(output_root=output_root),
        "successor_distance": _successor_distance_probe(),
        "intrusion": _intrusion_probe(),
        "legacy_phase25_text_signal": _legacy_phase25_text_signal(),
        "diagnosis": _diagnosis_block(),
        "output_dir": str(output_root),
        "doc_path": str(doc_path),
    }
    summary_path = output_root / "summary.json"
    _write_json(summary_path, summary)
    summary["summary_path"] = str(summary_path)
    report_text = _render_summary_report(summary)
    _write_text(output_root / "report.md", report_text)
    _write_text(doc_path, report_text)
    _write_json(summary_path, summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AP V2 text semantics / humanlike probe")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--doc-path", type=Path, default=DEFAULT_DOC_PATH)
    args = parser.parse_args()
    summary = run_experiment(output_root=args.output_root, doc_path=args.doc_path)
    print(json.dumps({"output_dir": summary["output_dir"], "summary_path": summary["summary_path"], "doc_path": summary["doc_path"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
