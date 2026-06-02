# -*- coding: utf-8 -*-
from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.runtime_v2 import RuntimeV2  # noqa: E402
from observatory_v2.config import load_config  # noqa: E402
from scripts.run_v2_multimodal_teaching_dolphin_probe import (  # noqa: E402
    REPO_ROOT,
    _base_overrides,
    _emotion_row,
    _evaluate_text_recall,
    _mean,
    _round4,
)
from scripts.run_v2_vision_ocr_probe import (  # noqa: E402
    _best_label_from_energy_map,
    _cstar_text_energies,
    _filter_exact_bn,
)


DEFAULT_OUTPUT_ROOT = REPO_ROOT / "outputs" / "sequence_successor_replay_probe"
DEFAULT_DOC_PATH = REPO_ROOT / "docs" / "V2_文本顺序后继优势与长距离回放实验报告_2026-05-25.md"


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(text or ""), encoding="utf-8")


def _mk_runtime(*, overrides: dict[str, Any] | None = None) -> RuntimeV2:
    merged = dict(_base_overrides())
    merged.update(
        {
            "text_sensor_budget": 12,
            "memory_candidate_limit": 192,
            "memory_ann_top_k": 64,
            "short_term_successor_tail_limit": 16,
            "vision_patch_budget": 1,
            "hearing_window_budget": 1,
        }
    )
    if overrides:
        merged.update(overrides)
    return RuntimeV2(config=load_config(overrides=merged), repo_root=REPO_ROOT)


def _probe_runtime(*, payload: dict[str, Any], read_only: bool, overrides: dict[str, Any] | None = None) -> RuntimeV2:
    runtime = _mk_runtime(overrides=overrides)
    runtime.import_payload(copy.deepcopy(payload))
    if read_only:
        runtime.memory_store.write_memory_batch = lambda rows: []
        runtime.memory_store.write_memory = lambda *args, **kwargs: {}
    return runtime


def _run_text_tick(runtime: RuntimeV2, *, tick_index: int, text: str, source_type: str) -> tuple[dict[str, Any], float]:
    started = time.perf_counter()
    tick = runtime.process_text_tick(text=text, tick_index=tick_index, source_type=source_type)
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    runtime.set_last_logic_ms(elapsed_ms)
    return tick, elapsed_ms


def _state_text_energies(tick: dict[str, Any], allowed_texts: set[str]) -> dict[str, float]:
    energies: dict[str, float] = {}
    state_top_rows = [
        dict(item)
        for item in (((tick.get("state_pool_summary", {}) or {}).get("top", []) or []))
        if isinstance(item, dict)
    ]
    for row in state_top_rows:
        label = str(row.get("sa_label", "") or "")
        if not label.startswith("text::"):
            continue
        text = label.split("::", 1)[1]
        if text not in allowed_texts:
            continue
        energies[text] = _round4(energies.get(text, 0.0) + float(row.get("energy", 0.0) or 0.0))
    return energies


def _text_summary(tick: dict[str, Any], allowed_texts: set[str]) -> dict[str, Any]:
    cstar_energies = _cstar_text_energies(dict(tick.get("c_star", {}) or {}), allowed_texts=allowed_texts)
    state_energies = _state_text_energies(tick, allowed_texts=allowed_texts)
    exact_bn = _filter_exact_bn(list(tick.get("bn_list", []) or []), allowed_texts=allowed_texts)
    return {
        "cstar_energies": {key: _round4(value) for key, value in sorted(cstar_energies.items(), key=lambda item: item[0])},
        "state_energies": {key: _round4(value) for key, value in sorted(state_energies.items(), key=lambda item: item[0])},
        "bn_exact_ranked": exact_bn,
        "cstar_best_text": _best_label_from_energy_map(cstar_energies),
        "state_best_text": _best_label_from_energy_map(state_energies),
        "bn_best_text": str(exact_bn[0]["text"]) if exact_bn else "",
    }


def _train_sequence(
    *,
    sequence: list[str],
    epochs: int,
    allowed_texts: set[str],
    source_prefix: str,
    runtime_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    runtime = _mk_runtime(overrides=runtime_overrides)
    rows: list[dict[str, Any]] = []
    tick_index = 0
    for epoch in range(int(epochs)):
        for token in sequence:
            tick, elapsed_ms = _run_text_tick(runtime, tick_index=tick_index, text=token, source_type=f"{source_prefix}::train")
            rows.append(
                {
                    "tick_index": int(tick_index),
                    "epoch": int(epoch),
                    "text": token,
                    "elapsed_ms": _round4(elapsed_ms),
                    "text_summary": _text_summary(tick, allowed_texts),
                    "emotion": _emotion_row(tick, tick_index=tick_index, text=token),
                }
            )
            tick_index += 1
    return {
        "rows": rows,
        "payload": runtime.export_payload(),
        "mean_elapsed_ms": _mean([float(row.get("elapsed_ms", 0.0) or 0.0) for row in rows]),
        "last_tick_index": int(tick_index - 1),
    }


def _observe_empty_sequence(
    *,
    payload: dict[str, Any],
    allowed_texts: set[str],
    observation_ticks: int,
    source_prefix: str,
    runtime_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    runtime = _probe_runtime(payload=payload, read_only=True, overrides=runtime_overrides)
    runtime.reset_transient_state(keep_runtime_controls=True)
    runtime.import_payload({"memory_store": copy.deepcopy(payload.get("memory_store", {}))})
    rows: list[dict[str, Any]] = []
    for probe_tick_index in range(int(observation_ticks)):
        tick, elapsed_ms = _run_text_tick(runtime, tick_index=probe_tick_index, text="", source_type=f"{source_prefix}::empty")
        rows.append(
            {
                "probe_tick_index": int(probe_tick_index),
                "elapsed_ms": _round4(elapsed_ms),
                "text_summary": _text_summary(tick, allowed_texts),
                "focus_units": [str(item or "") for item in ((tick.get("a_focus", {}) or {}).get("focus_units", []) or []) if str(item or "")],
                "emotion": _emotion_row(tick, tick_index=probe_tick_index, text=""),
            }
        )
    return {
        "rows": rows,
        "mean_elapsed_ms": _mean([float(row.get("elapsed_ms", 0.0) or 0.0) for row in rows]),
    }


def _alternation_probe(
    *,
    scenario_id: str,
    training_sequence: list[str],
    epochs: int,
    observation_ticks: int,
    runtime_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    allowed_texts = {"apple", "banana"}
    training = _train_sequence(
        sequence=training_sequence,
        epochs=epochs,
        allowed_texts=allowed_texts,
        source_prefix=f"alternation::{scenario_id}",
        runtime_overrides=runtime_overrides,
    )
    observation = _observe_empty_sequence(
        payload=dict(training.get("payload", {}) or {}),
        allowed_texts=allowed_texts,
        observation_ticks=observation_ticks,
        source_prefix=f"alternation::{scenario_id}",
        runtime_overrides=runtime_overrides,
    )
    last_token = str(training_sequence[-1])
    next_token = "banana" if last_token == "apple" else "apple"
    expected_cycle = []
    token = next_token
    for _ in range(int(observation_ticks)):
        expected_cycle.append(token)
        token = "banana" if token == "apple" else "apple"
    cstar_best_sequence = [str((row.get("text_summary", {}) or {}).get("cstar_best_text", "") or "") for row in observation["rows"]]
    state_best_sequence = [str((row.get("text_summary", {}) or {}).get("state_best_text", "") or "") for row in observation["rows"]]
    cstar_hits = sum(1 for got, expect in zip(cstar_best_sequence, expected_cycle) if got == expect)
    state_hits = sum(1 for got, expect in zip(state_best_sequence, expected_cycle) if got == expect)
    return {
        "scenario_id": scenario_id,
        "training_sequence": list(training_sequence),
        "epochs": int(epochs),
        "last_token": last_token,
        "expected_cycle": expected_cycle,
        "training": {key: value for key, value in training.items() if key != "payload"},
        "observation": observation,
        "cstar_best_sequence": cstar_best_sequence,
        "state_best_sequence": state_best_sequence,
        "cstar_cycle_accuracy": _round4(cstar_hits / max(1, len(expected_cycle))),
        "state_cycle_accuracy": _round4(state_hits / max(1, len(expected_cycle))),
        "first_tick_pass": bool(cstar_best_sequence[:1] == expected_cycle[:1]),
    }


def _phrase_order_probe(
    *,
    scenario_id: str,
    phrase_text: str,
    epochs: int,
    observation_ticks: int,
    runtime_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    allowed_texts = {"apple", "banana"}
    training = _train_sequence(
        sequence=[phrase_text],
        epochs=epochs,
        allowed_texts=allowed_texts,
        source_prefix=f"phrase_order::{scenario_id}",
        runtime_overrides=runtime_overrides,
    )
    observation = _observe_empty_sequence(
        payload=dict(training.get("payload", {}) or {}),
        allowed_texts=allowed_texts,
        observation_ticks=observation_ticks,
        source_prefix=f"phrase_order::{scenario_id}",
        runtime_overrides=runtime_overrides,
    )
    return {
        "scenario_id": scenario_id,
        "phrase_text": phrase_text,
        "epochs": int(epochs),
        "training": {key: value for key, value in training.items() if key != "payload"},
        "observation": observation,
        "cstar_best_sequence": [str((row.get("text_summary", {}) or {}).get("cstar_best_text", "") or "") for row in observation["rows"]],
        "state_best_sequence": [str((row.get("text_summary", {}) or {}).get("state_best_text", "") or "") for row in observation["rows"]],
        "focus_sequences": [list(row.get("focus_units", []) or []) for row in observation["rows"]],
    }


def _long_distance_probe(
    *,
    scenario_id: str,
    sequence: list[str],
    cue_prefix: list[str],
    expected_target: str,
    distractor_texts: list[str],
    epochs: int,
    observation_ticks: int,
    runtime_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    allowed_texts = set(sequence) | set(distractor_texts)
    training = _train_sequence(
        sequence=sequence,
        epochs=epochs,
        allowed_texts=allowed_texts,
        source_prefix=f"long_distance::{scenario_id}",
        runtime_overrides=runtime_overrides,
    )
    runtime = _probe_runtime(payload=dict(training.get("payload", {}) or {}), read_only=True, overrides=runtime_overrides)
    runtime.reset_transient_state(keep_runtime_controls=True)
    runtime.import_payload({"memory_store": copy.deepcopy(training["payload"].get("memory_store", {}))})
    cue_rows: list[dict[str, Any]] = []
    tick_index = 0
    for token in cue_prefix:
        tick, elapsed_ms = _run_text_tick(runtime, tick_index=tick_index, text=token, source_type=f"long_distance::{scenario_id}::cue")
        cue_rows.append(
            {
                "tick_index": int(tick_index),
                "text": token,
                "elapsed_ms": _round4(elapsed_ms),
                "text_summary": _text_summary(tick, allowed_texts),
                "emotion": _emotion_row(tick, tick_index=tick_index, text=token),
            }
        )
        tick_index += 1

    observation_rows: list[dict[str, Any]] = []
    for probe_tick_index in range(int(observation_ticks)):
        tick, elapsed_ms = _run_text_tick(runtime, tick_index=tick_index, text="", source_type=f"long_distance::{scenario_id}::empty")
        text_eval = _evaluate_text_recall(tick=tick, target_text=expected_target, distractor_texts=distractor_texts)
        observation_rows.append(
            {
                "probe_tick_index": int(probe_tick_index),
                "runtime_tick_index": int(tick_index),
                "elapsed_ms": _round4(elapsed_ms),
                "text_summary": _text_summary(tick, allowed_texts),
                "text_eval": text_eval,
                "focus_units": [str(item or "") for item in ((tick.get("a_focus", {}) or {}).get("focus_units", []) or []) if str(item or "")],
                "emotion": _emotion_row(tick, tick_index=tick_index, text=""),
            }
        )
        tick_index += 1

    first_target_tick = next(
        (
            int(row.get("probe_tick_index", 0) or 0)
            for row in observation_rows
            if str(((row.get("text_summary", {}) or {}).get("cstar_best_text", "") or "")) == expected_target
        ),
        None,
    )
    return {
        "scenario_id": scenario_id,
        "sequence": list(sequence),
        "cue_prefix": list(cue_prefix),
        "expected_target": expected_target,
        "epochs": int(epochs),
        "training": {key: value for key, value in training.items() if key != "payload"},
        "cue_rows": cue_rows,
        "observation_rows": observation_rows,
        "first_target_tick": first_target_tick,
        "final_text_eval": dict(observation_rows[-1].get("text_eval", {}) or {}) if observation_rows else {},
    }


def _tick_summary_line(row: dict[str, Any]) -> str:
    text_summary = dict(row.get("text_summary", {}) or {})
    emotion = dict(row.get("emotion", {}) or {})
    return (
        f"- tick {int(row.get('probe_tick_index', row.get('tick_index', 0)) or 0)}: "
        f"C*=`{text_summary.get('cstar_best_text', '')}` / "
        f"state=`{text_summary.get('state_best_text', '')}` / "
        f"Bn=`{text_summary.get('bn_best_text', '')}` / "
        f"surprise={_round4(float(emotion.get('surprise', 0.0) or 0.0))} / "
        f"dissonance={_round4(float(emotion.get('dissonance', 0.0) or 0.0))}"
    )


def _render_report(summary: dict[str, Any]) -> str:
    alternation_rows = list(summary.get("alternation_rows", []) or [])
    phrase_rows = list(summary.get("phrase_rows", []) or [])
    long_rows = list(summary.get("long_distance_rows", []) or [])
    lines: list[str] = []
    lines.append("# V2 文本顺序、后继优势与长距离回放实验报告")
    lines.append("")
    lines.append("## 1. 实验目的")
    lines.append("")
    lines.append("这份报告专门回答文本侧三个问题：")
    lines.append("1. 交替输入 `apple / banana` 后，系统是否会在空 tick 里表现出后继优势和交替预测。")
    lines.append("2. 单个 tick 内部的有序文本（`apple banana` 与 `banana apple`）是否会留下不同的后续预测痕迹。")
    lines.append("3. 跨 tick 插入多个中间项之后，较早的对象是否仍能通过局部回放把较晚目标重新拉进预测包。")
    lines.append("")
    lines.append("为了避免把短时状态残留误当成长期学习，本轮所有正式 probe 都采用相同口径：")
    lines.append("- 先训练出长期记忆")
    lines.append("- 再 `reset_transient_state`")
    lines.append("- 只回灌 memory store")
    lines.append("- 然后做正式 cue / empty observation")
    lines.append("")
    lines.append("## 2. 实验设置")
    lines.append("")
    config = dict(summary.get("config", {}) or {})
    lines.append(f"- 交替训练 epoch：{int(config.get('alternation_epochs', 0) or 0)}")
    lines.append(f"- 单 tick 短语训练 epoch：{int(config.get('phrase_epochs', 0) or 0)}")
    lines.append(f"- 长距离链训练 epoch：{int(config.get('long_distance_epochs', 0) or 0)}")
    lines.append(f"- 空 tick 观察长度：{int(config.get('observation_ticks', 0) or 0)}")
    lines.append("")
    lines.append("## 3. 实验 A：交替后继优势")
    lines.append("")
    for row in alternation_rows:
        lines.append(f"### 3.{1 if row.get('scenario_id') == 'end_on_apple' else 2} `{row.get('scenario_id')}`")
        lines.append("")
        lines.append(f"- 训练序列：`{' '.join(list(row.get('training_sequence', []) or []))}`")
        lines.append(f"- 末尾输入：`{row.get('last_token', '')}`")
        lines.append(f"- 理论期望空 tick 预测链：`{' -> '.join(list(row.get('expected_cycle', []) or []))}`")
        lines.append(f"- 实际 C* 最佳链：`{' -> '.join(list(row.get('cstar_best_sequence', []) or []))}`")
        lines.append(f"- 实际 state 最佳链：`{' -> '.join(list(row.get('state_best_sequence', []) or []))}`")
        lines.append(f"- C* 交替命中率：{row.get('cstar_cycle_accuracy', 0.0)}")
        lines.append(f"- state 交替命中率：{row.get('state_cycle_accuracy', 0.0)}")
        lines.append(f"- 第一拍是否命中理论后继：{'是' if bool(row.get('first_tick_pass', False)) else '否'}")
        lines.append("")
        for obs_row in list((row.get("observation", {}) or {}).get("rows", []) or []):
            lines.append(_tick_summary_line(obs_row))
        lines.append("")
    lines.append("### 3.3 对实验 A 的判断")
    lines.append("")
    lines.append("如果末尾是 `apple` 时第一拍优先出现 `banana`，而末尾是 `banana` 时第一拍优先出现 `apple`，就说明交替序列的后继优势已经真实进入预测层。")
    lines.append("从本轮结果要看两件事：")
    lines.append("1. 第一拍是否命中理论后继。")
    lines.append("2. 后续几拍是否继续维持交替，而不是立刻塌成单对象。")
    lines.append("")
    lines.append("## 4. 实验 B：单 tick 有序文本痕迹")
    lines.append("")
    for row in phrase_rows:
        lines.append(f"### 4.{1 if row.get('scenario_id') == 'phrase_apple_banana' else 2} `{row.get('phrase_text', '')}`")
        lines.append("")
        lines.append(f"- C* 最佳链：`{' -> '.join(list(row.get('cstar_best_sequence', []) or []))}`")
        lines.append(f"- state 最佳链：`{' -> '.join(list(row.get('state_best_sequence', []) or []))}`")
        focus_sequences = list(row.get("focus_sequences", []) or [])
        if focus_sequences:
            lines.append(f"- 第一拍 focus：`{' '.join([str(item or '') for item in list(focus_sequences[0] or [])])}`")
        for obs_row in list((row.get("observation", {}) or {}).get("rows", []) or []):
            lines.append(_tick_summary_line(obs_row))
        lines.append("")
    lines.append("### 4.3 对实验 B 的判断")
    lines.append("")
    lines.append("这一组不要求某个固定词一定胜出，而是看：")
    lines.append("1. `apple banana` 与 `banana apple` 是否留下不同的后续预测链。")
    lines.append("2. 如果结果不同，就说明单 tick 内部顺序信息确实被系统编码了，而不是被当成无序词袋。")
    lines.append("")
    lines.append("## 5. 实验 C：跨 tick 长距离回放")
    lines.append("")
    for row in long_rows:
        lines.append(f"### 5.{1 if row.get('scenario_id') == 'apple_gap_banana' else 2} `{row.get('scenario_id')}`")
        lines.append("")
        lines.append(f"- 训练链：`{' -> '.join(list(row.get('sequence', []) or []))}`")
        lines.append(f"- cue 前缀：`{' -> '.join(list(row.get('cue_prefix', []) or []))}`")
        lines.append(f"- 目标：`{row.get('expected_target', '')}`")
        lines.append(f"- 第一拍命中目标的 observation tick：{row.get('first_target_tick', '-')}")
        final_eval = dict(row.get("final_text_eval", {}) or {})
        lines.append(
            f"- 最终 text_eval：Bn=`{final_eval.get('bn_best_text', '')}` / "
            f"C*=`{final_eval.get('cstar_best_text', '')}` / state=`{final_eval.get('state_best_text', '')}` / "
            f"strict_success={'是' if bool(final_eval.get('strict_success', False)) else '否'}"
        )
        lines.append("")
        for obs_row in list(row.get("observation_rows", []) or []):
            lines.append(_tick_summary_line(obs_row))
        lines.append("")
    lines.append("### 5.3 对实验 C 的判断")
    lines.append("")
    lines.append("这一组真正想测的不是短邻接，而是：在中间插了多个 tick 之后，目标词是否还能在 cue 之后重新进入预测包。")
    lines.append("如果 `Bn / C* / state` 都能把目标重新拉回来，就说明跨 tick 顺序关系已经不只是 2-gram 表面贴合，而是能通过记忆与局部回放持续工作。")
    lines.append("")
    lines.append("## 6. 当前结论")
    lines.append("")
    lines.append("这轮报告应该读成三层：")
    lines.append("1. 交替后继优势是否成立。")
    lines.append("2. 单 tick 内部顺序是否会改变后续预测。")
    lines.append("3. 插入中间项后的跨 tick 目标是否还能被重新拉起。")
    lines.append("")
    lines.append("如果这三层都出现了稳定信号，那么就可以更有把握地说：AP 当前文本侧已经不只是短窗词袋，而是确实有顺序偏置、后继优势和局部回放式的连续组织能力。")
    lines.append("")
    lines.append("## 7. 产物路径")
    lines.append("")
    lines.append(f"- 输出目录：[sequence_successor_replay_probe]({summary.get('output_dir', '')})")
    lines.append(f"- 详细摘要：[summary.json]({summary.get('summary_path', '')})")
    lines.append("")
    return "\n".join(lines)


def run_experiment(
    *,
    output_root: Path,
    doc_path: Path,
    alternation_epochs: int,
    phrase_epochs: int,
    long_distance_epochs: int,
    observation_ticks: int,
    runtime_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    alternation_rows = [
        _alternation_probe(
            scenario_id="end_on_apple",
            training_sequence=["banana", "apple"],
            epochs=alternation_epochs,
            observation_ticks=observation_ticks,
            runtime_overrides=runtime_overrides,
        ),
        _alternation_probe(
            scenario_id="end_on_banana",
            training_sequence=["apple", "banana"],
            epochs=alternation_epochs,
            observation_ticks=observation_ticks,
            runtime_overrides=runtime_overrides,
        ),
    ]

    phrase_rows = [
        _phrase_order_probe(
            scenario_id="phrase_apple_banana",
            phrase_text="apple banana",
            epochs=phrase_epochs,
            observation_ticks=observation_ticks,
            runtime_overrides=runtime_overrides,
        ),
        _phrase_order_probe(
            scenario_id="phrase_banana_apple",
            phrase_text="banana apple",
            epochs=phrase_epochs,
            observation_ticks=observation_ticks,
            runtime_overrides=runtime_overrides,
        ),
    ]

    long_rows = [
        _long_distance_probe(
            scenario_id="apple_gap_banana",
            sequence=["apple", "mist", "stone", "cloud", "banana"],
            cue_prefix=["apple", "mist", "stone", "cloud"],
            expected_target="banana",
            distractor_texts=["apple", "mist", "stone", "cloud"],
            epochs=long_distance_epochs,
            observation_ticks=observation_ticks,
            runtime_overrides=runtime_overrides,
        ),
        _long_distance_probe(
            scenario_id="banana_gap_apple",
            sequence=["banana", "mist", "stone", "cloud", "apple"],
            cue_prefix=["banana", "mist", "stone", "cloud"],
            expected_target="apple",
            distractor_texts=["banana", "mist", "stone", "cloud"],
            epochs=long_distance_epochs,
            observation_ticks=observation_ticks,
            runtime_overrides=runtime_overrides,
        ),
    ]

    summary = {
        "schema_id": "sequence_successor_replay_probe/v1",
        "schema_version": "1.0",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "config": {
            "alternation_epochs": int(alternation_epochs),
            "phrase_epochs": int(phrase_epochs),
            "long_distance_epochs": int(long_distance_epochs),
            "observation_ticks": int(observation_ticks),
            "runtime_overrides": dict(runtime_overrides or {}),
        },
        "alternation_rows": alternation_rows,
        "phrase_rows": phrase_rows,
        "long_distance_rows": long_rows,
    }
    summary_path = output_root / "summary.json"
    report = _render_report(
        {
            **summary,
            "output_dir": str(output_root),
            "summary_path": str(summary_path),
        }
    )
    _write_json(summary_path, summary)
    _write_text(output_root / "report.md", report)
    _write_text(doc_path, report)
    return {
        **summary,
        "output_dir": str(output_root),
        "summary_path": str(summary_path),
        "doc_path": str(doc_path),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run AP V2 sequence/successor/long-distance replay probes.")
    parser.add_argument("--output-dir", default="", help="输出目录，默认写入 outputs/sequence_successor_replay_probe/<timestamp>")
    parser.add_argument("--doc-path", default="", help="正式报告路径")
    parser.add_argument("--alternation-epochs", type=int, default=8, help="交替后继训练 epoch")
    parser.add_argument("--phrase-epochs", type=int, default=8, help="单 tick 有序短语训练 epoch")
    parser.add_argument("--long-distance-epochs", type=int, default=8, help="长距离链训练 epoch")
    parser.add_argument("--observation-ticks", type=int, default=6, help="empty probe 观察 tick")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_root = (
        Path(args.output_dir).expanduser().resolve()
        if str(args.output_dir or "").strip()
        else DEFAULT_OUTPUT_ROOT / timestamp
    )
    doc_path = (
        Path(args.doc_path).expanduser().resolve()
        if str(args.doc_path or "").strip()
        else DEFAULT_DOC_PATH
    )
    summary = run_experiment(
        output_root=output_root,
        doc_path=doc_path,
        alternation_epochs=max(1, int(args.alternation_epochs)),
        phrase_epochs=max(1, int(args.phrase_epochs)),
        long_distance_epochs=max(1, int(args.long_distance_epochs)),
        observation_ticks=max(1, int(args.observation_ticks)),
    )
    print(
        json.dumps(
            {
                "output_dir": str(summary.get("output_dir", "") or ""),
                "summary_path": str(summary.get("summary_path", "") or ""),
                "doc_path": str(summary.get("doc_path", "") or ""),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
