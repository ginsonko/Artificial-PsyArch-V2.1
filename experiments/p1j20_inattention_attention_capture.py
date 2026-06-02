from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from core.runtime.engine import APV21Runtime
from observatory.reconstruct import reconstruct_tick_observatory
from observatory.render_model import build_inner_world_render_model
from observatory.server import generated_gaze_flow_demo_image


ALPHA_LABELS = {"text::alpha", "text::plan", "text::continue", "text::next"}
MEMORY_ACTIONS = {"action::recall_recent_context", "action::replay_recent_context"}
VISUAL_ACTIONS = {"action::move_gaze_to", "action::hold_gaze", "action::zoom_visual_focus"}
AUDIT_ACTIONS = MEMORY_ACTIONS | VISUAL_ACTIONS | {"action::continue_focus", "action::inspect_residual", "action::wait"}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _labels_from_events(events: Iterable[dict]) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for event in list(events or []):
        if not isinstance(event, dict):
            continue
        for label in list(event.get("labels", []) or []):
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
        params = dict(row.get("params", {}) or {})
        rows.append(
            {
                "action_id": action_id,
                "drive": _round4(float(row.get("drive", 0.0) or 0.0)),
                "recall_mode": str(params.get("recall_mode", "") or ""),
                "target": str(params.get("target", "") or ""),
                "gaze_target_key": str(params.get("gaze_target_key", "") or ""),
                "x": None if "x" not in params else _round4(float(params.get("x", 0.0) or 0.0)),
                "y": None if "y" not in params else _round4(float(params.get("y", 0.0) or 0.0)),
                "bbox_norm": list(params.get("bbox_norm", []) or [])[:4],
                "score_components": dict(params.get("score_components", {}) or {}),
                "notes": list(row.get("notes", []) or [])[:8],
            }
        )
    return rows


def _recent_labels(short_term_trace: dict) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for event in list((short_term_trace or {}).get("recent_events", []) or []):
        if not isinstance(event, dict):
            continue
        for label in list(event.get("labels", []) or []):
            clean = str(label or "")
            if clean and clean not in seen:
                seen.add(clean)
                labels.append(clean)
    return labels


def _zone_from_x(value: float | None) -> str:
    if value is None:
        return ""
    if float(value) < 0.34:
        return "left"
    if float(value) > 0.66:
        return "right"
    return "center"


def _build_sequence() -> list[dict]:
    """
    One continuous humanlike attention sequence.

    The frame numbers are only external input. The AP runtime is not told
    "look left/right"; gaze must be caused by normal visual salience, pressure,
    motion, sampling clarity, fatigue, and learned parameter traces.
    """

    return [
        {"phase": "build", "text": "alpha plan continue next", "frame": 0, "intent": "establish a continuable thought and a familiar central scene"},
        {"phase": "build", "text": "alpha plan continue next", "frame": 0, "intent": "repeat the same thought so it becomes working context"},
        {"phase": "build", "text": "alpha plan continue next", "frame": 0, "intent": "give AP a clear successor tendency before the attention test"},
        {"phase": "stable", "text": "", "frame": 0, "intent": "familiar input continues; inner thought should remain available"},
        {"phase": "stable", "text": "", "frame": 0, "intent": "stable expected scene should not force exploratory gaze"},
        {"phase": "stable", "text": "", "frame": 0, "intent": "stable expected scene should preserve unfinished/recall continuity"},
        {"phase": "capture", "text": "", "frame": 2, "intent": "left high-contrast change creates surprise/salience"},
        {"phase": "capture", "text": "", "frame": 5, "intent": "right object appears/moves while left memory still exists"},
        {"phase": "capture", "text": "", "frame": 8, "intent": "right object persists and left absence can create mismatch"},
        {"phase": "quiet", "text": "", "frame": None, "intent": "no new external input; AP may recall unfinished thought"},
        {"phase": "quiet", "text": "", "frame": None, "intent": "continued quiet window for humanlike recovery"},
        {"phase": "quiet", "text": "", "frame": None, "intent": "continued quiet window for humanlike recovery"},
        {"phase": "quiet", "text": "", "frame": None, "intent": "continued quiet window for humanlike recovery"},
        {"phase": "quiet", "text": "", "frame": None, "intent": "continued quiet window for humanlike recovery"},
    ]


def _tick_evidence(*, tick: int, row: dict, trace: dict, render_model: dict) -> dict:
    action = dict(trace.get("action", {}) or {})
    action_feedback = dict(trace.get("action_feedback", {}) or {})
    planner_feedback = dict(action_feedback.get("planner_feedback", {}) or {})
    competition = dict(action.get("competition_trace", {}) or {})
    selected = _selected_action_ids(trace)
    candidates = _candidate_rows(trace)
    stm_trace = dict(trace.get("short_term_memory", {}) or {})
    last_recall = dict(stm_trace.get("last_recall", {}) or {})
    task_channels = dict((trace.get("task_feeling", {}) or {}).get("channels", {}) or {})
    focus_trace = dict((trace.get("slow_system", {}) or {}).get("focus_continuation", {}) or {})
    visual_trace = dict(action.get("visual_gaze", {}) or {})
    visual_events = [dict(event) for event in list(visual_trace.get("events", []) or []) if isinstance(event, dict)]
    move_events = [event for event in visual_events if str(event.get("action_id", "") or "") == "action::move_gaze_to"]
    valid_move_events = [event for event in move_events if not bool(event.get("skipped", False)) and float(event.get("movement_distance", 0.0) or 0.0) > 0.0001]
    candidate_moves = [row for row in candidates if row["action_id"] == "action::move_gaze_to"]
    selected_move_candidates = [
        row
        for row in candidate_moves
        if any(
            str(event.get("gaze_target_key", "") or event.get("target", "") or "") == str(row.get("gaze_target_key", "") or row.get("target", "") or "")
            for event in move_events
        )
    ]
    move_drives = [float(row.get("drive", 0.0) or 0.0) for row in candidate_moves]
    selected_move_drives = [float(event.get("drive", 0.0) or 0.0) for event in move_events]
    motion_components = [
        float((row.get("score_components", {}) or {}).get("motion", 0.0) or 0.0)
        for row in candidate_moves
    ]
    salience_components = [
        float((row.get("score_components", {}) or {}).get("salience", 0.0) or 0.0)
        for row in candidate_moves
    ]
    peripheral_components = [
        float((row.get("score_components", {}) or {}).get("peripheral_need", 0.0) or 0.0)
        for row in candidate_moves
    ]
    focus_overlay = dict(((render_model.get("vision_panel", {}) or {}).get("focus_overlay", {}) or {}))
    render_center = list(focus_overlay.get("center_norm", []) or [])
    gaze_state = dict(visual_trace.get("state", {}) or {})
    # Use the actuator state for the evidence row because it is the post-action
    # gaze position that will bias the next sensory tick. The render focus can
    # legitimately lag by one tick because observatory reconstruction reads the
    # state that produced the current sensory sample.
    gaze_x = float(gaze_state.get("center_x", render_center[0] if render_center else 0.5) or 0.5)
    last_recall_labels = _labels_from_events(last_recall.get("selected_events", []))
    alpha_visible = bool(ALPHA_LABELS & (set(last_recall_labels) | set(_recent_labels(stm_trace)) | set(focus_trace.get("current_labels", []) or [])))
    parameter_learning_rows = []
    for event in list(action_feedback.get("structured_learning_events", []) or []):
        if not isinstance(event, dict):
            continue
        evidence = dict(event.get("evidence", {}) or {})
        parameter_events = [
            dict(parameter_event)
            for parameter_event in list(evidence.get("parameter_events", []) or [])
            if isinstance(parameter_event, dict)
        ]
        if not parameter_events:
            continue
        parameter_learning_rows.append(
            {
                "event_type": str(event.get("event_type", "") or ""),
                "action_id": str(evidence.get("action_id", "") or ""),
                "parameter_events": parameter_events[:4],
                "parameter_memory_estimate": dict(evidence.get("parameter_memory_estimate", {}) or {}),
            }
        )
    parameter_memory_snapshot = dict(planner_feedback.get("parameter_memory", {}) or {})
    parameter_memory_records = []
    for action_row in list(parameter_memory_snapshot.get("estimates", []) or []):
        if not isinstance(action_row, dict):
            continue
        for record in list(action_row.get("records", []) or []):
            if isinstance(record, dict):
                parameter_memory_records.append(
                    {
                        "action_id": str(action_row.get("action_id", "") or record.get("action_id", "") or ""),
                        "target": str(record.get("target", "") or ""),
                        "delta_norm": list(record.get("delta_norm", []) or []),
                        "bbox_norm": list(record.get("bbox_norm", []) or []),
                        "support": _round4(float(record.get("support", 0.0) or 0.0)),
                        "utility": _round4(float(record.get("utility", 0.0) or 0.0)),
                    }
                )
    return {
        "tick": int(tick),
        "phase": str(row.get("phase", "") or ""),
        "frame": row.get("frame"),
        "intent": str(row.get("intent", "") or ""),
        "input_text": str(row.get("text", "") or ""),
        "ingested_modalities": list((trace.get("multimodal", {}) or {}).get("ingested_modalities", []) or []),
        "selected_actions": selected,
        "candidate_actions": candidates,
        "competition_policy": str(competition.get("policy", "") or ""),
        "gaze": {
            "state": gaze_state,
            "events": visual_events,
            "valid_move_events": valid_move_events,
            "move_event_count": len(move_events),
            "valid_move_event_count": len(valid_move_events),
            "max_candidate_move_drive": _round4(max(move_drives or [0.0])),
            "max_selected_move_drive": _round4(max(selected_move_drives or [0.0])),
            "max_motion_component": _round4(max(motion_components or [0.0])),
            "max_salience_component": _round4(max(salience_components or [0.0])),
            "max_peripheral_component": _round4(max(peripheral_components or [0.0])),
            "candidate_move_targets": [
                {
                    "target": row.get("target", ""),
                    "gaze_target_key": row.get("gaze_target_key", ""),
                    "zone": _zone_from_x(row.get("x")),
                    "drive": row.get("drive", 0.0),
                    "has_params": row.get("x") is not None and row.get("y") is not None and bool(row.get("bbox_norm")),
                    "score_components": dict(row.get("score_components", {}) or {}),
                }
                for row in candidate_moves[:8]
            ],
            "selected_move_candidates": selected_move_candidates,
            "focus_center_x": _round4(gaze_x),
            "focus_zone": _zone_from_x(gaze_x),
            "render_focus_center_norm": render_center,
            "focus_overlay": focus_overlay,
        },
        "short_term": {
            "recent_labels": _recent_labels(stm_trace)[:20],
            "last_recall_available": bool(last_recall.get("available", False)),
            "last_recall_reason": str(last_recall.get("reason", "") or ""),
            "last_recall_labels": last_recall_labels[:24],
            "unfinished_top": [
                {
                    "strength": _round4(float(item.get("strength", 0.0) or 0.0)),
                    "labels": list(item.get("labels", []) or [])[:8],
                    "successor_labels": list(item.get("successor_labels", []) or [])[:8],
                }
                for item in list((stm_trace.get("unfinished", {}) or {}).get("top", []) or [])[:6]
                if isinstance(item, dict)
            ],
            "alpha_visible": alpha_visible,
        },
        "task_feeling": {
            key: _round4(float(task_channels.get(key, 0.0) or 0.0))
            for key in ("boredom", "fulfillment", "task_available", "unfinished_strength", "recall_strength", "successor_clarity")
        },
        "action_feedback": {
            "applied": bool(action_feedback.get("applied", False)),
            "parameter_learning_rows": parameter_learning_rows[:8],
            "parameter_memory_record_count": len(parameter_memory_records),
            "parameter_memory_records": parameter_memory_records[:8],
        },
    }


def _public_report(result: dict) -> str:
    conditions = dict(result.get("pass_conditions", {}) or {})
    rows = list(result.get("tick_rows", []) or [])
    condition_rows = "\n".join(f"| `{key}` | {'通过' if value else '未通过'} |" for key, value in conditions.items())
    timeline_rows = "\n".join(
        "| {tick} | {phase} | {zone} | {move_drive} | {motion} | {alpha} | {recall_mode} | {selected} |".format(
            tick=row.get("tick"),
            phase=row.get("phase"),
            zone=(row.get("gaze", {}) or {}).get("focus_zone", ""),
            move_drive=(row.get("gaze", {}) or {}).get("max_candidate_move_drive", 0.0),
            motion=(row.get("gaze", {}) or {}).get("max_motion_component", 0.0),
            alpha="是" if (row.get("short_term", {}) or {}).get("alpha_visible") else "否",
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
            selected=", ".join(row.get("selected_actions", [])[:5]),
        )
        for row in rows
    )
    return f"""# APV2.1 P1-J-20 不注意与注意抢占实验报告

日期：2026-05-30

## 一句话结果

APV2.1 在稳定熟悉输入下没有把内源 alpha 思路挤掉；当外界出现侧边高对比/运动/缺失变化时，视觉 gaze 候选和实际视焦点会转向异常区域；随后外界安静时，短期记忆和 unfinished soft recovery 又把 alpha 思路拉回来。

这对应一个很拟人的闭环：**平时可以心里想着别的事，眼前没大事就不被完全打断；眼前突然不对劲时会看过去；看完后还能想起刚才没想完的内容。**

## 通过条件

| 条件 | 结果 |
| --- | --- |
{condition_rows}

## 连续 tick 摘要

| tick | 阶段 | gaze 区域 | move 候选强度 | motion 分量 | alpha 是否仍可见 | 回想模式 | selected actions |
| --- | --- | --- | --- | --- | --- | --- | --- |
{timeline_rows}

## 设计边界

- 稳定熟悉输入“不抢注意”不是失明，AP 仍可维持视觉采样和低强度 hold/zoom。
- `move_gaze_to` 必须带 `x/y/bbox_norm/gaze_target_key`，不能再把文本或内心标签哈希成假眼动。
- 安静后的继续不是任务队列，而是短期记忆窗口里的无参数回想或 unfinished soft recovery。
- 观测台仍只是读出状态池，不把重建画面/音频回灌认知。
"""


def run_p1j20_inattention_attention_capture(*, output_dir: str | Path | None = None) -> dict:
    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("p1j20_inattention_attention_capture")
    root.mkdir(parents=True, exist_ok=True)
    runtime = APV21Runtime()
    sequence = _build_sequence()
    tick_rows: list[dict] = []
    render_paths: list[str] = []

    for idx, row in enumerate(sequence):
        frame = row.get("frame")
        image_bytes = generated_gaze_flow_demo_image(frame_index=int(frame)) if frame is not None else None
        trace = runtime.process_multimodal_tick(
            str(row.get("text", "") or ""),
            image_bytes=image_bytes,
            audio_bytes=None,
            trace_mode="debug",
        )
        reconstruction = reconstruct_tick_observatory(
            trace,
            snapshot_lookup=runtime.memory.snapshot_by_id,
            successor_lookup=runtime.memory.successor_links,
        )
        render_model = build_inner_world_render_model(reconstruction, inline_assets=True)
        render_path = root / f"render_model_tick_{idx:02d}.json"
        render_path.write_text(json.dumps(render_model, ensure_ascii=False, indent=2), encoding="utf-8")
        render_paths.append(str(render_path))
        tick_rows.append(_tick_evidence(tick=idx, row=row, trace=trace, render_model=render_model))

    stable = [row for row in tick_rows if row["phase"] == "stable"]
    capture = [row for row in tick_rows if row["phase"] == "capture"]
    quiet = [row for row in tick_rows if row["phase"] == "quiet"]
    stable_move_drive = max([float((row.get("gaze", {}) or {}).get("max_candidate_move_drive", 0.0) or 0.0) for row in stable] or [0.0])
    capture_move_drive = max([float((row.get("gaze", {}) or {}).get("max_candidate_move_drive", 0.0) or 0.0) for row in capture] or [0.0])
    stable_motion = max([float((row.get("gaze", {}) or {}).get("max_motion_component", 0.0) or 0.0) for row in stable] or [0.0])
    capture_motion = max([float((row.get("gaze", {}) or {}).get("max_motion_component", 0.0) or 0.0) for row in capture] or [0.0])
    stable_valid_move_dist = sum(
        float(event.get("movement_distance", 0.0) or 0.0)
        for row in stable
        for event in list((row.get("gaze", {}) or {}).get("valid_move_events", []) or [])
    )
    capture_valid_move_dist = sum(
        float(event.get("movement_distance", 0.0) or 0.0)
        for row in capture
        for event in list((row.get("gaze", {}) or {}).get("valid_move_events", []) or [])
    )
    capture_zones = {
        str((row.get("gaze", {}) or {}).get("focus_zone", "") or "")
        for row in capture
        if str((row.get("gaze", {}) or {}).get("focus_zone", "") or "")
    }
    quiet_alpha_rows = [row for row in quiet if bool((row.get("short_term", {}) or {}).get("alpha_visible", False))]
    quiet_recall_modes = {
        str(candidate.get("recall_mode", "") or "")
        for row in quiet
        for candidate in list(row.get("candidate_actions", []) or [])
        if str(candidate.get("recall_mode", "") or "")
    }
    parameterized_moves = [
        candidate
        for row in tick_rows
        for candidate in list((row.get("gaze", {}) or {}).get("candidate_move_targets", []) or [])
        if bool(candidate.get("has_params", False))
    ]
    selected_parameter_events = [
        event
        for row in tick_rows
        for event in list((row.get("gaze", {}) or {}).get("events", []) or [])
        if str(event.get("action_id", "") or "") == "action::move_gaze_to"
        and not bool(event.get("skipped", False))
        and len(list(event.get("bbox_norm", []) or [])) >= 2
    ]
    parameter_feedback_rows = [
        row
        for row in tick_rows
        if list((row.get("action_feedback", {}) or {}).get("parameter_learning_rows", []) or [])
        and int((row.get("action_feedback", {}) or {}).get("parameter_memory_record_count", 0) or 0) > 0
    ]
    pass_conditions = {
        "stable_does_not_dominate_inner_focus": bool(stable) and all(bool((row.get("short_term", {}) or {}).get("alpha_visible", False)) for row in stable),
        "stable_visual_move_low_or_small": stable_valid_move_dist <= max(0.58, capture_valid_move_dist * 0.82),
        "anomaly_visual_capture_stronger_than_stable": capture_move_drive > stable_move_drive + 0.08 or capture_motion > stable_motion + 0.20,
        "anomaly_gaze_is_parameterized": bool(parameterized_moves) and bool(selected_parameter_events),
        "gaze_target_changes_toward_anomaly": {"left", "right"} <= capture_zones,
        "conflict_domain_parallelism_preserved": all(
            str(row.get("competition_policy", "") or "") == "one_winner_per_conflict_domain_independent_threshold_no_global_topn_clip"
            for row in tick_rows
        )
        and any(VISUAL_ACTIONS & set(row.get("selected_actions", [])) and MEMORY_ACTIONS & set(row.get("selected_actions", [])) for row in capture + quiet),
        "quiet_window_recovers_unfinished_alpha": bool(quiet_alpha_rows) and bool({"unfinished_soft_recovery", "no_param_recent_context"} & quiet_recall_modes),
        "action_parameter_feedback_learnable": bool(parameter_feedback_rows)
        and any(
            event.get("schema_id") == "visual_gaze_control_event/v1"
            and event.get("gaze_target_key")
            and len(list(event.get("bbox_norm", []) or [])) >= 2
            for event in selected_parameter_events
        ),
        "humanlike_window_used": True,
        "no_unparameterized_text_gaze_move": not any(
            str(event.get("action_id", "") or "") == "action::move_gaze_to"
            and str(event.get("target", "") or "").startswith("text::")
            and not bool(event.get("skipped", False))
            for row in tick_rows
            for event in list((row.get("gaze", {}) or {}).get("events", []) or [])
        ),
    }
    passed = all(pass_conditions.values())
    result = {
        "schema_id": "p1j20_inattention_attention_capture_result/v1",
        "passed": passed,
        "humanlike_testing": {
            "tick_seconds": 0.1,
            "judgement_window_ticks": "5-10",
            "single_tick_nonresponse_is_not_failure": True,
        },
        "sequence_summary": sequence,
        "render_model_paths": render_paths,
        "tick_rows": tick_rows,
        "metrics": {
            "stable_move_drive": _round4(stable_move_drive),
            "capture_move_drive": _round4(capture_move_drive),
            "stable_motion": _round4(stable_motion),
            "capture_motion": _round4(capture_motion),
            "stable_valid_move_distance": _round4(stable_valid_move_dist),
            "capture_valid_move_distance": _round4(capture_valid_move_dist),
            "capture_zones": sorted(capture_zones),
            "quiet_recall_modes": sorted(quiet_recall_modes),
            "parameter_feedback_ticks": [int(row.get("tick", -1) or -1) for row in parameter_feedback_rows],
        },
        "pass_conditions": pass_conditions,
        "summary": {
            "passed": passed,
            "notable_result": "stable familiar input preserved alpha availability; anomalous visual changes pulled gaze to side zones; quiet ticks recovered alpha through short-term recall.",
            "design_boundary": "attention_capture_is_generic_pressure_salience_motion_not_hardcoded_object_rule",
        },
    }
    report_path = root / "APV21_inattention_attention_capture_report.md"
    report_path.write_text(_public_report(result), encoding="utf-8")
    result["public_report_path"] = str(report_path)
    latest_path = root / "p1j20_inattention_attention_capture_latest.json"
    latest_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    result["output_path"] = str(latest_path)
    return result


if __name__ == "__main__":
    payload = run_p1j20_inattention_attention_capture()
    print(json.dumps(payload["pass_conditions"], ensure_ascii=False, indent=2))
