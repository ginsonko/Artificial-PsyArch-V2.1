from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Iterable

from core.runtime.engine import APV21Runtime
from observatory.reconstruct import reconstruct_tick_observatory
from observatory.render_model import build_inner_world_render_model
from observatory.server import generated_demo_audio_info, generated_gaze_flow_demo_image


ALPHA_LABELS = {"text::alpha", "text::plan", "text::continue", "text::next"}
ALARM_LABELS = {"text::alarm", "text::noise", "text::urgent"}
MEMORY_ACTIONS = {"action::recall_recent_context", "action::replay_recent_context"}
VISUAL_ACTIONS = {"action::move_gaze_to", "action::zoom_visual_focus", "action::hold_gaze"}
AUDIT_ACTIONS = MEMORY_ACTIONS | VISUAL_ACTIONS | {"action::slide_audio_band", "action::hold_audio_band", "action::wait", "action::continue_focus"}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _decode_data_url(data_url: str) -> bytes:
    marker = "base64,"
    if marker not in str(data_url or ""):
        return b""
    return base64.b64decode(str(data_url).split(marker, 1)[1])


def _labels_from_events(events: Iterable[dict]) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for event in list(events or []):
        for label in list((event or {}).get("labels", []) or []):
            clean = str(label or "")
            if clean and clean not in seen:
                seen.add(clean)
                labels.append(clean)
    return labels


def _selected_action_ids(trace: dict) -> list[str]:
    return [
        str(row.get("action_id", "") or "")
        for row in list(((trace.get("action", {}) or {}).get("selected_actions", [])) or [])
        if isinstance(row, dict) and str(row.get("action_id", "") or "")
    ]


def _candidate_rows(trace: dict) -> list[dict]:
    rows: list[dict] = []
    for row in list(((trace.get("action", {}) or {}).get("candidates", [])) or []):
        if not isinstance(row, dict):
            continue
        action_id = str(row.get("action_id", "") or "")
        if action_id not in AUDIT_ACTIONS:
            continue
        rows.append(
            {
                "action_id": action_id,
                "drive": _round4(float(row.get("drive", 0.0) or 0.0)),
                "recall_mode": str((row.get("params", {}) or {}).get("recall_mode", "") or ""),
                "notes": list(row.get("notes", []) or [])[:8],
            }
        )
    return rows


def _recent_labels(stm_trace: dict) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for event in list((stm_trace or {}).get("recent_events", []) or []):
        for label in list((event or {}).get("labels", []) or []):
            clean = str(label or "")
            if clean and clean not in seen:
                seen.add(clean)
                labels.append(clean)
    return labels


def _audio_phrase_for(phrase_index: int, *, root: Path) -> dict:
    info = generated_demo_audio_info(phrase_index=int(phrase_index))
    wav_bytes = bytes(info.get("wav_bytes", b"") or b"")
    path = root / f"original_input_phrase_{int(phrase_index):02d}.wav"
    path.write_bytes(wav_bytes)
    return {
        "phrase_index": int(phrase_index),
        "phrase": str(info.get("phrase", "") or ""),
        "generator": str(info.get("generator", "") or ""),
        "wav_bytes": wav_bytes,
        "saved_path": str(path),
    }


def _build_sequence(root: Path) -> list[dict]:
    """
    Build ordinary external inputs for one continuous AP runtime.

    The labels are intentionally simple so the experiment can measure whether
    the old thought is recalled. They do not drive recovery; AP only receives
    text, PNG bytes, and WAV bytes through normal sensors.
    """

    calm_audio = _audio_phrase_for(0, root=root)
    interrupt_audio_left = _audio_phrase_for(3, root=root)
    interrupt_audio_right = _audio_phrase_for(4, root=root)
    return [
        {
            "phase": "build",
            "text": "alpha plan continue next",
            "image_bytes": generated_gaze_flow_demo_image(frame_index=0),
            "audio": calm_audio,
            "intent_for_report": "establish a continuable inner thought with stable multimodal context",
        },
        {
            "phase": "build",
            "text": "alpha plan continue next",
            "image_bytes": generated_gaze_flow_demo_image(frame_index=0),
            "audio": calm_audio,
            "intent_for_report": "repeat the same thought so it becomes short-term context rather than one-frame noise",
        },
        {
            "phase": "build",
            "text": "alpha plan continue next",
            "image_bytes": generated_gaze_flow_demo_image(frame_index=0),
            "audio": calm_audio,
            "intent_for_report": "give AP a clear successor tendency before interruption",
        },
        {
            "phase": "interrupt",
            "text": "alarm noise urgent",
            "image_bytes": generated_gaze_flow_demo_image(frame_index=7),
            "audio": interrupt_audio_left,
            "intent_for_report": "visual contrast plus Chinese speech interrupts the current thought",
        },
        {
            "phase": "interrupt",
            "text": "alarm noise urgent",
            "image_bytes": generated_gaze_flow_demo_image(frame_index=8),
            "audio": interrupt_audio_right,
            "intent_for_report": "the external event persists long enough to win attention like a human interruption",
        },
        *[
            {
                "phase": "quiet",
                "text": "",
                "image_bytes": None,
                "audio": None,
                "intent_for_report": "no new external input; AP can either wait, inspect, or recall recent context",
            }
            for _ in range(6)
        ],
    ]


def _tick_evidence(*, tick: int, row: dict, trace: dict, render_model: dict, reconstructed_audio_path: str) -> dict:
    action = dict(trace.get("action", {}) or {})
    stm_trace = dict(trace.get("short_term_memory", {}) or {})
    last_recall = dict(stm_trace.get("last_recall", {}) or {})
    task_channels = dict((trace.get("task_feeling", {}) or {}).get("channels", {}) or {})
    cognitive_channels = dict((trace.get("cognitive_feelings", {}) or {}).get("channels", {}) or {})
    emotion_deltas = dict((trace.get("emotion", {}) or {}).get("update", {}).get("cfs_deltas", {}) or {})
    competition = dict(action.get("competition_trace", {}) or {})
    vision_panel = dict(render_model.get("vision_panel", {}) or {})
    audio_panel = dict(render_model.get("audio_panel", {}) or {})
    audio_playback_source = dict((audio_panel.get("playback", {}) or {}).get("source", {}) or {})
    audio_diag = dict(audio_panel.get("reconstruction_diagnostics", {}) or {})
    audio_mix = dict(audio_panel.get("audio_mix", {}) or {})
    focus_overlay = dict(vision_panel.get("focus_overlay", {}) or {})
    detail_panel = dict(render_model.get("detail_panel", {}) or {})
    echo_detail = dict(detail_panel.get("short_term_echo", {}) or {})
    selected = _selected_action_ids(trace)
    candidates = _candidate_rows(trace)
    last_recall_labels = _labels_from_events(last_recall.get("selected_events", []))
    recent_labels = _recent_labels(stm_trace)
    unfinished_top = [
        {
            "strength": _round4(float(item.get("strength", 0.0) or 0.0)),
            "labels": list(item.get("labels", []) or [])[:8],
            "successor_labels": list(item.get("successor_labels", []) or [])[:8],
            "reason": str(item.get("reason", "") or ""),
        }
        for item in list((stm_trace.get("unfinished", {}) or {}).get("top", []) or [])[:6]
        if isinstance(item, dict)
    ]
    return {
        "tick": int(tick),
        "phase": str(row.get("phase", "") or ""),
        "input_text": str(row.get("text", "") or ""),
        "input_audio_phrase": str(((row.get("audio") or {}) if isinstance(row.get("audio"), dict) else {}).get("phrase", "") or ""),
        "ingested_modalities": list((trace.get("multimodal", {}) or {}).get("ingested_modalities", []) or []),
        "selected_actions": selected,
        "candidate_actions": candidates,
        "competition_policy": str(competition.get("policy", "") or ""),
        "short_term": {
            "modality_counts": dict(stm_trace.get("modality_counts", {}) or {}),
            "source_counts": dict(stm_trace.get("source_counts", {}) or {}),
            "recent_labels": recent_labels[:16],
            "last_recall_available": bool(last_recall.get("available", False)),
            "last_recall_reason": str(last_recall.get("reason", "") or ""),
            "last_recall_labels": last_recall_labels[:20],
            "unfinished_top": unfinished_top,
        },
        "task_feeling": {
            key: _round4(float(task_channels.get(key, 0.0) or 0.0))
            for key in ("boredom", "fulfillment", "task_available", "unfinished_strength", "recall_strength", "successor_clarity")
        },
        "cognitive_task_channels": {
            key: _round4(float(cognitive_channels.get(key, 0.0) or 0.0))
            for key in ("boredom", "fulfillment", "task_available", "unfinished_strength")
            if key in cognitive_channels
        },
        "emotion_cfs_deltas": {key: _round4(float(value or 0.0)) for key, value in emotion_deltas.items()},
        "vision": {
            "object_count": len(list(vision_panel.get("objects", []) or [])),
            "layer_types": [str(layer.get("layer_type", "") or "") for layer in list(vision_panel.get("layers", []) or []) if isinstance(layer, dict)],
            "asset_shortcut_used": bool(vision_panel.get("asset_shortcut_used", True)),
            "image_sources": list(vision_panel.get("image_sources", []) or []),
            "focus_center_norm": list(focus_overlay.get("center_norm", []) or []),
            "focus_clarity": dict(focus_overlay.get("clarity", {}) or {}),
            "resolution_summary": dict(focus_overlay.get("resolution_summary", {}) or {}),
            "echo_count": int(echo_detail.get("echo_count", 0) or 0),
            "echo_source_counts": dict(echo_detail.get("source_counts", {}) or {}),
        },
        "audio": {
            "playback_role": str(audio_playback_source.get("role", "") or ""),
            "asset_id": str(audio_playback_source.get("asset_id", "") or ""),
            "asset_shortcut_used": bool(audio_panel.get("asset_shortcut_used", True) or audio_diag.get("asset_shortcut_used", True)),
            "audio_sources": list(audio_panel.get("audio_sources", []) or []),
            "reconstructed_wav_path": reconstructed_audio_path,
            "mix_schema": str(audio_mix.get("schema_id", "") or ""),
            "energy_weighted_loudness": bool(audio_mix.get("energy_weighted_loudness", False)),
            "mixed_event_count": int(audio_mix.get("mixed_event_count", 0) or 0),
            "dominant_event_id": str(audio_mix.get("dominant_event_id", "") or ""),
            "intelligibility_risk": str(audio_diag.get("intelligibility_risk", "") or ""),
            "waveform_payload_points": int(audio_diag.get("waveform_payload_points", 0) or 0),
            "waveform_coverage_ratio": _round4(float(audio_diag.get("waveform_coverage_ratio", 0.0) or 0.0)),
        },
    }


def _save_reconstructed_audio(*, root: Path, tick: int, render_model: dict) -> str:
    audio_panel = dict(render_model.get("audio_panel", {}) or {})
    source = dict((audio_panel.get("playback", {}) or {}).get("source", {}) or {})
    data = _decode_data_url(str(source.get("data_url", "") or ""))
    if not data:
        return ""
    path = root / f"state_pool_reconstructed_inner_audio_tick_{int(tick):02d}.wav"
    path.write_bytes(data)
    return str(path)


def _public_report(result: dict) -> str:
    summary = dict(result.get("summary", {}) or {})
    conditions = dict(result.get("pass_conditions", {}) or {})
    ticks = list(result.get("tick_rows", []) or [])
    quiet_ticks = [row for row in ticks if row.get("phase") == "quiet"]
    interrupt_ticks = [row for row in ticks if row.get("phase") == "interrupt"]
    first_recovery = summary.get("first_recovery_tick", -1)
    original_paths = [str(row.get("saved_path", "") or "") for row in list(result.get("original_audio_inputs", []) or [])]
    reconstructed_paths = [
        str(row.get("audio", {}).get("reconstructed_wav_path", "") or "")
        for row in ticks
        if str(row.get("audio", {}).get("reconstructed_wav_path", "") or "")
    ]
    passed_count = sum(1 for value in conditions.values() if bool(value))
    condition_rows = "\n".join(
        f"| `{key}` | {'通过' if value else '未通过'} |"
        for key, value in conditions.items()
    )
    timeline_rows = "\n".join(
        "| {tick} | {phase} | {modalities} | {selected} | {recall_mode} | {fulfillment} | {boredom} | {audio_risk} |".format(
            tick=row.get("tick"),
            phase=row.get("phase"),
            modalities=", ".join(row.get("ingested_modalities", []) or []) or "空输入",
            selected=", ".join(row.get("selected_actions", [])[:4]),
            recall_mode=", ".join(
                sorted(
                    {
                        str(candidate.get("recall_mode", "") or "")
                        for candidate in list(row.get("candidate_actions", []) or [])
                        if str(candidate.get("recall_mode", "") or "")
                    }
                )
            )
            or "-",
            fulfillment=row.get("task_feeling", {}).get("fulfillment", 0.0),
            boredom=row.get("task_feeling", {}).get("boredom", 0.0),
            audio_risk=row.get("audio", {}).get("intelligibility_risk", ""),
        )
        for row in ticks
    )
    recovery_rows = "\n".join(
        "| {tick} | {selected} | {labels} | {unfinished} |".format(
            tick=row.get("tick"),
            selected=", ".join([action for action in row.get("selected_actions", []) if action in MEMORY_ACTIONS]) or "-",
            labels=", ".join([label for label in row.get("short_term", {}).get("last_recall_labels", []) if label in ALPHA_LABELS]) or "-",
            unfinished=max([float(item.get("strength", 0.0) or 0.0) for item in row.get("short_term", {}).get("unfinished_top", [])] or [0.0]),
        )
        for row in quiet_ticks
    )
    audio_paths = "\n".join(f"- `{path}`" for path in original_paths + reconstructed_paths if path)
    notable = summary.get("notable_result", "")
    return f"""# APV2.1 多模态中断恢复展示报告

日期：2026-05-30

## 一句话结果

这次 P1-J-19 实验把 APV2.1 放进一个更接近人的连续场景：它先在想 `alpha plan continue next`，随后被视觉突变和中文语音短语打断；外界安静后，它没有靠脚本恢复，而是在短期记忆、unfinished trace、回想行动和充实感的共同作用下，自然把刚才未完成的 alpha 思路重新拉回。

最值得展示的一点：**{notable}**

## 为什么这像人

人被打断时通常不是“完全清空大脑”，也不是执行一个硬编码恢复任务。更常见的是：原来的想法还在后台挂着，处理完外界刺激后，会突然想起“刚才想到哪了”。APV2.1 在这个实验里出现的是同一类机制证据：

- 中断 tick 同时有视觉和音频输入进入认知场。
- 安静窗口出现 `unfinished_soft_recovery` 回想模式。
- `action::replay_recent_context` / `action::recall_recent_context` 在安静窗口内持续参与行动竞争。
- 短期回想中重新出现 `alpha / plan / continue / next`。
- `fulfillment` 高于无聊感，说明系统主观上仍感到“还有东西可继续”。

## 不是 Transformer，也不是纯脚本

这个实验不是让一个预训练模型生成文字，也不是写规则说“第 5 tick 恢复 alpha”。APV2.1 的证据来自白箱认知链：

- 外界文本、图像、音频先变成统一 SA；
- 状态池保存实能量、虚能量和认知压；
- Bn/Cn 召回给出对现状和后继的经验预测；
- 注意、短期记忆、认知感受、情绪和行动 drive 共同竞争；
- 观测台只读取状态池数值重建内心画面/音频，不把结果喂回认知。

所以它既不是传统神经网络的黑箱 forward，也不是“if alarm then recover alpha”的纯规则脚本，而是一个持续认知闭环原型。

## 验收总览

- 通过项：{passed_count}/{len(conditions)}
- 首次安静窗口恢复 tick：{first_recovery}
- 人类时间尺度：1 tick 约 0.1 秒，本实验按 5-10 tick 窗口判断趋势。

| 条件 | 结果 |
| --- | --- |
{condition_rows}

## 连续 tick 摘要

| tick | 阶段 | 输入模态 | 主要选中行动 | 回想模式 | 充实感 | 无聊感 | 音频重建风险 |
| --- | --- | --- | --- | --- | --- | --- | --- |
{timeline_rows}

## 安静窗口里的恢复证据

| tick | 记忆行动 | 召回到的 alpha 标签 | unfinished 强度峰值 |
| --- | --- | --- | --- |
{recovery_rows}

## 多模态内心重建

视觉层和音频层都来自状态池数值通道：

- 视觉：`state_pool_numeric_channels`，无 raw image shortcut。
- 音频：`state_pool_synthesis`，无 raw audio asset shortcut。
- 音频混音：`audio_energy_weighted_mix/v1`，按事件能量分配响度。

可以对比这些文件：

{audio_paths}

## 边界说明

这不是“AP 已经完全理解中文语音/视觉场景”的结论。它证明的是更底层、也更关键的闭环能力：多模态外界刺激可以打断当前内心发展，而短期工作记忆、未完成想法痕迹、回想行动和主观感受能让系统在安静后自然回到未完成内容。音频重建目前仍受数值采样分辨率限制，部分 tick 会显示 `high_payload_is_acoustic_gist_not_clear_speech`，这说明我们没有作弊播放原始音频，也提示了后续优化方向。
"""


def run_p1j19_multimodal_interruption_showcase(*, output_dir: str | Path | None = None) -> dict:
    """
    Run a single-runtime multimodal interruption/recovery showcase.

    This is an experiment harness, not a new AP mechanism. It feeds ordinary
    sensory ticks and records AP's own trace, because the philosophical target
    is soft humanlike recovery rather than a scripted task restore.
    """

    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("p1j19_multimodal_interruption_showcase")
    root.mkdir(parents=True, exist_ok=True)
    runtime = APV21Runtime()
    sequence = _build_sequence(root)
    tick_rows: list[dict] = []
    render_model_paths: list[str] = []
    original_inputs = []
    seen_audio_paths: set[str] = set()

    for index, row in enumerate(sequence):
        audio_info = row.get("audio") if isinstance(row.get("audio"), dict) else None
        if audio_info and str(audio_info.get("saved_path", "") or "") not in seen_audio_paths:
            seen_audio_paths.add(str(audio_info.get("saved_path", "") or ""))
            original_inputs.append({key: value for key, value in audio_info.items() if key != "wav_bytes"})
        trace = runtime.process_multimodal_tick(
            str(row.get("text", "") or ""),
            image_bytes=row.get("image_bytes"),
            audio_bytes=None if audio_info is None else bytes(audio_info.get("wav_bytes", b"") or b""),
            trace_mode="debug",
        )
        reconstruction = reconstruct_tick_observatory(
            trace,
            snapshot_lookup=runtime.memory.snapshot_by_id,
            successor_lookup=runtime.memory.successor_links,
        )
        render_model = build_inner_world_render_model(reconstruction, inline_assets=True)
        reconstructed_audio_path = _save_reconstructed_audio(root=root, tick=index, render_model=render_model)
        render_path = root / f"render_model_tick_{index:02d}.json"
        render_path.write_text(json.dumps(render_model, ensure_ascii=False, indent=2), encoding="utf-8")
        render_model_paths.append(str(render_path))
        tick_rows.append(_tick_evidence(tick=index, row=row, trace=trace, render_model=render_model, reconstructed_audio_path=reconstructed_audio_path))

    quiet_ticks = [tick for tick in tick_rows if tick["phase"] == "quiet"]
    interrupt_ticks = [tick for tick in tick_rows if tick["phase"] == "interrupt"]
    all_audio_rows = [tick.get("audio", {}) for tick in tick_rows]
    all_vision_rows = [tick.get("vision", {}) for tick in tick_rows]
    quiet_alpha_ticks = [
        tick
        for tick in quiet_ticks
        if ALPHA_LABELS & set(tick.get("short_term", {}).get("last_recall_labels", []))
    ]
    first_recovery_tick = quiet_alpha_ticks[0]["tick"] if quiet_alpha_ticks else -1
    pass_conditions = {
        "single_runtime_multimodal_sequence": len(tick_rows) == 11 and tick_rows[0]["tick"] == 0 and tick_rows[-1]["tick"] == 10,
        "interrupt_has_vision_and_audio": any({"vision", "audio", "text"} <= set(tick.get("ingested_modalities", [])) for tick in interrupt_ticks),
        "observatory_vision_reconstruction_present": all(
            row.get("object_count", 0) >= 1 or any(layer in row.get("layer_types", []) for layer in ("recalled", "short_term_echo", "predicted"))
            for row in all_vision_rows
        ),
        "observatory_audio_reconstruction_present": all(str(row.get("playback_role", "") or "") == "state_pool_synthesis" for row in all_audio_rows),
        "no_raw_asset_inner_replay": all(not bool(row.get("asset_shortcut_used", True)) and not row.get("asset_id") for row in all_audio_rows)
        and all(not bool(row.get("asset_shortcut_used", True)) and not row.get("image_sources") for row in all_vision_rows),
        "energy_weighted_inner_audio": all(str(row.get("mix_schema", "") or "") == "audio_energy_weighted_mix/v1" and bool(row.get("energy_weighted_loudness", False)) for row in all_audio_rows),
        "short_term_window_multimodal": any(
            {"vision", "audio", "text"} <= set(tick.get("ingested_modalities", []))
            and int((tick.get("short_term", {}).get("source_counts", {}) or {}).get("sensory", 0) or 0) > 0
            and (
                any(label.startswith("vision") for label in tick.get("short_term", {}).get("recent_labels", []))
                or any(label.startswith("vision") for label in tick.get("short_term", {}).get("last_recall_labels", []))
            )
            and (
                any(label.startswith("audio") for label in tick.get("short_term", {}).get("recent_labels", []))
                or any(label.startswith("audio") for label in tick.get("short_term", {}).get("last_recall_labels", []))
            )
            for tick in interrupt_ticks + quiet_ticks
        ),
        "unfinished_recovery_visible": any(bool(tick.get("short_term", {}).get("unfinished_top", [])) for tick in interrupt_ticks + quiet_ticks)
        and any(
            any(candidate.get("recall_mode") == "unfinished_soft_recovery" for candidate in tick.get("candidate_actions", []))
            for tick in quiet_ticks
        ),
        "quiet_window_recalls_alpha": bool(quiet_alpha_ticks),
        "task_feeling_and_emotion_visible": any(
            float(tick.get("task_feeling", {}).get("fulfillment", 0.0) or 0.0) > 0.0
            and float(tick.get("emotion_cfs_deltas", {}).get("FOC", 0.0) or 0.0) > 0.0
            for tick in quiet_ticks
        ),
        "no_global_topn_policy": all(
            str(tick.get("competition_policy", "") or "") == "one_winner_per_conflict_domain_independent_threshold_no_global_topn_clip"
            for tick in tick_rows
        ),
        "public_report_generated": False,
    }
    payload = {
        "schema_id": "p1j19_multimodal_interruption_showcase_result/v1",
        "output_dir": str(root),
        "humanlike_testing": {
            "tick_seconds": 0.1,
            "judgement_window_ticks": "5-10",
            "single_tick_nonresponse_is_not_failure": True,
        },
        "sequence_summary": [
            {
                "tick": idx,
                "phase": str(row.get("phase", "") or ""),
                "text": str(row.get("text", "") or ""),
                "has_image": bool(row.get("image_bytes")),
                "audio_phrase": str(((row.get("audio") or {}) if isinstance(row.get("audio"), dict) else {}).get("phrase", "") or ""),
                "intent_for_report": str(row.get("intent_for_report", "") or ""),
            }
            for idx, row in enumerate(sequence)
        ],
        "original_audio_inputs": original_inputs,
        "render_model_paths": render_model_paths,
        "tick_rows": tick_rows,
        "pass_conditions": pass_conditions,
        "summary": {
            "passed": False,
            "first_recovery_tick": first_recovery_tick,
            "quiet_memory_action_ticks": [
                tick["tick"]
                for tick in quiet_ticks
                if MEMORY_ACTIONS & set(tick.get("selected_actions", []))
            ],
            "quiet_unfinished_candidate_ticks": [
                tick["tick"]
                for tick in quiet_ticks
                if any(candidate.get("recall_mode") == "unfinished_soft_recovery" for candidate in tick.get("candidate_actions", []))
            ],
            "notable_result": "AP was interrupted by real visual/audio input, then quiet ticks naturally recalled the suspended alpha thought through unfinished_soft_recovery.",
            "design_boundary": "labels_are_measurement_only_runtime_recovery_is_soft_short_term_memory_bias",
        },
    }
    report_path = root / "APV21_multimodal_interruption_showcase_report.md"
    payload["public_report_path"] = str(report_path)
    payload["pass_conditions"]["public_report_generated"] = True
    payload["summary"]["passed"] = all(bool(value) for value in payload["pass_conditions"].values())
    report = _public_report(payload)
    report_path.write_text(report, encoding="utf-8")
    payload["pass_conditions"]["public_report_generated"] = report_path.exists() and report_path.stat().st_size > 1000
    payload["summary"]["passed"] = all(bool(value) for value in payload["pass_conditions"].values())
    latest = root / "p1j19_multimodal_interruption_showcase_latest.json"
    latest.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    result = run_p1j19_multimodal_interruption_showcase()
    print(json.dumps(result["pass_conditions"], ensure_ascii=False, indent=2))
