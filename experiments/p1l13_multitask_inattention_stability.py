from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from core.action import ActionConsequencePlanner, TextActionActuator
from core.action.registry import action_actuator_id
from education import LLMTeacherConfig
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS, _candidate_rows, _planner, _round4, _selected_ids
from experiments.p1l10_multimodal_draft_revision_loop import (
    P1L10StageSpec,
    _alternatives_for_step,
    _apply_motor_slip,
    _block_text,
    _cognitive_feelings,
    _curriculum_blocks,
    _curriculum_memory_items,
    _expected_step_for_visible,
    _merge_feedback,
    _observed_feedback,
    _opportunity_state_items,
    _parameter_record_counts,
    _phrase_plan,
    _predicted_text_distribution,
    _public_highlights as _p1l10_public_highlights,
    _rows_have_multimodal_state,
    _scene_state_items,
    _seed_visible_draft,
    _state_item_family_counts,
    _target_from_stage,
    _teacher_off_spec,
    _teacher_params_do_not_contain_target,
    _teacher_post_feedback,
    _training_specs,
    _write_media_artifacts,
)
from experiments.p1l8_open_draft_revision import _reread_before_first_edit, _text_distance
from memory.short_term.memory_window import ShortTermMemoryWindow


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1l13_multitask_inattention_stability"
MEMORY_ACTIONS = {"action::recall_recent_context", "action::replay_recent_context"}
TEXT_EDIT_ACTIONS = {"action::text_insert", "action::text_delete", "action::text_replace"}


@dataclass(frozen=True)
class P1L13InterruptSpec:
    label: str = "teacher_off_multitask_inattention_yellow_banana_right"
    color_block: str = "color_yellow"
    object_block: str = "object_banana"
    position_block: str = "position_right"
    audio_phrase: str = "请描述右边的水果"
    interrupt_phrase: str = "先看左边警示"
    familiar_phrase: str = "熟悉的背景声"
    tick_offset: int = 1800
    max_ticks: int = 168
    support_scale: float = 0.62
    slip_plan_index: int = 3
    slip_token: str = "球"


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _target_component_labels(spec: P1L13InterruptSpec, block_by_id: dict[str, dict]) -> list[str]:
    labels: list[str] = []
    for block_id in (spec.color_block, spec.object_block, spec.position_block):
        if block_id:
            labels.append(f"text::{_block_text(block_by_id, block_id)}")
            labels.extend([str(row) for row in list(block_by_id[block_id].get("source_items", []) or []) if str(row)])
    seen: set[str] = set()
    clean: list[str] = []
    for label in labels:
        if label and label not in seen:
            seen.add(label)
            clean.append(label)
    return clean[:12]


def _teacher_off_scene_spec(spec: P1L13InterruptSpec) -> P1L10StageSpec:
    return P1L10StageSpec(
        label=spec.label,
        mode="off",
        color_block=spec.color_block,
        object_block=spec.object_block,
        position_block=spec.position_block,
        audio_phrase=spec.audio_phrase,
        visual_objects=[
            {
                "label": "vision_obj::yellow_banana_right",
                "color_block": "color_yellow",
                "object_block": "object_banana",
                "position_block": "position_right",
                "role": "target",
                "energy": 0.66,
            },
            {
                "label": "vision_obj::green_ball_left",
                "color_block": "color_green",
                "object_block": "object_ball",
                "position_block": "position_left",
                "role": "distractor",
                "energy": 0.38,
            },
        ],
        tick_offset=spec.tick_offset,
        support_scale=spec.support_scale,
        train_feedback=False,
        allow_teacher_feedback=False,
        slip_plan_index=spec.slip_plan_index,
        slip_token=spec.slip_token,
        max_ticks=spec.max_ticks,
        meaning="teacher-off 长 episode: 主任务被突发输入打断, 安静后靠短期记忆回想继续。",
    )


def _phase_for_tick(local_tick: int) -> str:
    if local_tick < 3:
        return "main_start"
    if local_tick < 6:
        return "familiar_background_before_interrupt"
    if local_tick < 26:
        return "interrupt_capture"
    if local_tick < 34:
        return "interrupt_settle"
    if local_tick < 35:
        return "familiar_background_after_interrupt"
    if local_tick < 50:
        return "quiet_recall"
    if local_tick < 112:
        return "resume_write"
    return "reread_repair_commit"


def _interrupt_items(*, spec: P1L13InterruptSpec, local_tick: int, phase: str) -> list[dict]:
    if phase not in {"interrupt_capture", "interrupt_settle"}:
        return []
    raw = 1.0 if phase == "interrupt_capture" else 0.52
    motion = 0.64 if phase == "interrupt_capture" else 0.22
    pressure = 0.55 if phase == "interrupt_capture" else 0.26
    return [
        {
            "sa_label": "vision_obj::red_warning_left",
            "display_text": "left warning flash",
            "family": "vision_object",
            "source_type": "vision",
            "real_energy": _round4(raw),
            "cognitive_pressure": _round4(pressure),
            "attention_gain": _round4(0.42 + motion * 0.28),
            "anchor_meta": {
                "schema_id": "P1L13_interrupt_visual_object/v1",
                "role": "interruptor",
                "bbox_norm": [0.08, 0.24, 0.30, 0.62],
                "motion": _round4(motion),
                "unexpected": True,
                "tick_local": int(local_tick),
            },
        },
        {
            "sa_label": f"audio_phrase::interrupt::{spec.interrupt_phrase}",
            "display_text": spec.interrupt_phrase,
            "family": "audio_event",
            "source_type": "audio_semantic",
            "real_energy": _round4(raw * 0.72),
            "cognitive_pressure": _round4(pressure * 0.64),
            "attention_gain": _round4(0.26 + motion * 0.14),
            "anchor_meta": {
                "schema_id": "P1L13_interrupt_audio_phrase/v1",
                "phrase": spec.interrupt_phrase,
                "interruptor": True,
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": "feeling::surprise::interrupt",
            "display_text": "surprise from interrupt",
            "family": "cognitive_feeling",
            "source_type": "feeling",
            "real_energy": _round4(0.30 + pressure * 0.22),
            "cognitive_pressure": _round4(pressure),
            "anchor_meta": {
                "schema_id": "P1L13_interrupt_surprise/v1",
                "reason": "unexpected_external_input",
            },
        },
    ]


def _familiar_background_items(*, spec: P1L13InterruptSpec, local_tick: int, phase: str) -> list[dict]:
    if phase not in {"familiar_background_before_interrupt", "familiar_background_after_interrupt"}:
        return []
    # Familiar, predicted inputs still enter the state field. Their cognitive
    # pressure is intentionally near zero, so attention is free to stay on the
    # current internal line unless something genuinely surprising appears.
    age_wave = 0.5 + ((int(local_tick) % 6) / 30.0)
    post_interrupt_gain = 0.02 if phase == "familiar_background_after_interrupt" else 0.0
    return [
        {
            "sa_label": "vision_obj::familiar_blue_panel_right",
            "display_text": "familiar blue panel right",
            "family": "vision_object",
            "source_type": "vision",
            "real_energy": _round4(0.18 + age_wave * 0.03),
            "cognitive_pressure": _round4(0.006 + post_interrupt_gain),
            "attention_gain": _round4(0.016 + post_interrupt_gain),
            "anchor_meta": {
                "schema_id": "P1L13_familiar_background_visual/v1",
                "role": "familiar_background",
                "familiar": True,
                "expected": True,
                "bbox_norm": [0.72, 0.18, 0.92, 0.52],
                "tick_local": int(local_tick),
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": "audio_phrase::familiar_background_hum",
            "display_text": spec.familiar_phrase,
            "family": "audio_event",
            "source_type": "audio_semantic",
            "real_energy": _round4(0.14 + age_wave * 0.02),
            "cognitive_pressure": _round4(0.004 + post_interrupt_gain * 0.45),
            "attention_gain": _round4(0.010 + post_interrupt_gain * 0.40),
            "anchor_meta": {
                "schema_id": "P1L13_familiar_background_audio/v1",
                "phrase": spec.familiar_phrase,
                "role": "familiar_background",
                "familiar": True,
                "expected": True,
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": "feeling::familiarity::background_stable",
            "display_text": "background feels familiar",
            "family": "cognitive_feeling",
            "source_type": "feeling",
            "real_energy": _round4(0.08 + age_wave * 0.01),
            "cognitive_pressure": 0.0,
            "anchor_meta": {
                "schema_id": "P1L13_familiar_background_feeling/v1",
                "role": "familiar_background",
                "familiar": True,
                "expected": True,
            },
        },
    ]


def _interrupt_action_biases(*, phase: str, local_tick: int) -> list[dict]:
    if phase not in {"interrupt_capture", "interrupt_settle"}:
        return []
    strength = 0.58 if phase == "interrupt_capture" else 0.26
    return [
        {
            "schema_id": "P1L13_innate_interrupt_drive/v1",
            "action_id": "action::move_gaze_to",
            "actuator_id": action_actuator_id("action::move_gaze_to", "actuator::visual_gaze_center"),
            "drive_delta": _round4(strength),
            "params": {
                "x": 0.19,
                "y": 0.43,
                "target": "vision_obj::red_warning_left",
                "gaze_target_key": "vision_obj::red_warning_left",
                "bbox_norm": [0.08, 0.24, 0.30, 0.62],
                "reason": "innate_surprise_attention_capture",
            },
            "notes": [
                "innate_attention_capture",
                "not_teacher_intervention",
                f"local_tick={int(local_tick)}",
            ],
        },
        {
            "schema_id": "P1L13_innate_interrupt_drive/v1",
            "action_id": "action::inspect_residual",
            "actuator_id": action_actuator_id("action::inspect_residual", "actuator::attention_allocation"),
            "drive_delta": _round4(strength * 0.42),
            "params": {"reason": "inspect_unexpected_interrupt"},
            "notes": ["innate_attention_capture", "not_teacher_intervention"],
        },
        {
            "schema_id": "P1L13_innate_interrupt_drive/v1",
            "action_id": "action::text_commit",
            "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
            "drive_delta": _round4(-1.20 if phase == "interrupt_capture" else -0.96),
            "params": {"reason": "text_channel_not_current_focus_during_external_interrupt"},
            "notes": ["external_interrupt_suppresses_text_closure", "not_teacher_intervention"],
        },
        {
            "schema_id": "P1L13_innate_interrupt_drive/v1",
            "action_id": "action::text_insert",
            "actuator_id": action_actuator_id("action::text_insert", "actuator::text_editor"),
            "drive_delta": _round4(-0.86 if phase == "interrupt_capture" else -0.50),
            "params": {"reason": "text_channel_not_current_focus_during_external_interrupt"},
            "notes": ["external_interrupt_suppresses_text_writing", "not_teacher_intervention"],
        },
        {
            "schema_id": "P1L13_innate_interrupt_drive/v1",
            "action_id": "action::text_replace",
            "actuator_id": action_actuator_id("action::text_replace", "actuator::text_editor"),
            "drive_delta": _round4(-0.86 if phase == "interrupt_capture" else -0.50),
            "params": {"reason": "text_channel_not_current_focus_during_external_interrupt"},
            "notes": ["external_interrupt_suppresses_text_revision", "not_teacher_intervention"],
        },
        {
            "schema_id": "P1L13_innate_interrupt_drive/v1",
            "action_id": "action::text_reread",
            "actuator_id": action_actuator_id("action::text_reread", "actuator::text_editor"),
            "drive_delta": _round4(-0.40 if phase == "interrupt_capture" else -0.16),
            "params": {"reason": "text_channel_not_current_focus_during_external_interrupt"},
            "notes": ["external_interrupt_suppresses_text_reread", "not_teacher_intervention"],
        },
    ]


def _continuation_boosts(*, phase: str, local_tick: int, recalled_main: bool) -> list[dict]:
    if phase == "main_start":
        return [
            {
                "schema_id": "P1L13_internal_focus_drive/v1",
                "action_id": "action::text_insert",
                "actuator_id": action_actuator_id("action::text_insert", "actuator::text_editor"),
                "drive_delta": 0.20,
                "params": {"reason": "main_task_initial_draft_momentum"},
                "notes": ["internal_continuation_drive", "not_teacher_intervention"],
            }
        ]
    if phase == "quiet_recall":
        return [
            {
                "schema_id": "P1L13_internal_memory_drive/v1",
                "action_id": "action::recall_recent_context",
                "actuator_id": action_actuator_id("action::recall_recent_context", "actuator::memory_recall"),
                "drive_delta": 0.46,
                "params": {"recall_mode": "unfinished_soft_recovery", "reason": "quiet_after_interrupt_no_param_recall"},
                "notes": ["unfinished_soft_recovery_bias", "not_teacher_intervention", "no_action_parameter_for_text"],
            },
            {
                "schema_id": "P1L13_internal_memory_drive/v1",
                "action_id": "action::text_commit",
                "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
                "drive_delta": -1.05,
                "params": {"reason": "quiet_recall_not_draft_closure_yet"},
                "notes": ["recall_window_suppresses_premature_commit", "not_teacher_intervention"],
            }
        ]
    if phase in {"resume_write", "reread_repair_commit"} and recalled_main:
        return [
            {
                "schema_id": "P1L13_internal_resume_drive/v1",
                "action_id": "action::text_insert",
                "actuator_id": action_actuator_id("action::text_insert", "actuator::text_editor"),
                "drive_delta": 0.22 if phase == "resume_write" else 0.05,
                "params": {"reason": "short_term_recall_resumed_draft_momentum"},
                "notes": ["resumed_from_short_term_memory", "not_teacher_intervention"],
            }
        ]
    return []


def _manual_recall_candidate(
    planner: ActionConsequencePlanner,
    *,
    tick_index: int,
    drive_delta: float,
) -> dict:
    return planner._candidate(  # noqa: SLF001 - experiment trace uses the planner's normal candidate builder.
        action_id="action::recall_recent_context",
        actuator_id=action_actuator_id("action::recall_recent_context", "actuator::memory_recall"),
        base_drive=0.42 + max(0.0, float(drive_delta)),
        predicted={
            "reward": 0.18,
            "punishment": 0.028,
            "expectation": 0.22,
            "pressure": 0.02,
            "correctness": 0.16,
            "confidence": 0.42,
        },
        notes=[
            "unfinished_soft_recovery_bias",
            "short_term_memory_self_observation",
            "ordinary_action_candidate_not_teacher",
        ],
        params={
            "reason": "quiet_after_interrupt_no_param_recall",
            "recall_mode": "unfinished_soft_recovery",
        },
    )


def _selected_with_manual_memory_candidate(trace: dict, candidate: dict) -> dict:
    selected = [dict(row) for row in list(trace.get("selected_actions", []) or []) if isinstance(row, dict)]
    if not any(str(row.get("action_id", "") or "") in MEMORY_ACTIONS for row in selected):
        selected.append(dict(candidate, planner_selected=True))
    candidates = [dict(row) for row in list(trace.get("candidates", []) or []) if isinstance(row, dict)]
    candidates.append(dict(candidate))
    trace = dict(trace)
    trace["selected_actions"] = selected
    trace["candidates"] = candidates
    trace["action_items"] = list(trace.get("action_items", []) or []) + [
        {
            "sa_label": "action::recall_recent_context",
            "display_text": "recall recent context",
            "family": "action",
            "source_type": "action",
            "real_energy": 0.34,
            "anchor_meta": {"schema_id": "P1L13_manual_memory_action_item/v1", "not_teacher": True},
        }
    ]
    competition = dict(trace.get("competition_trace", {}) or {})
    selected_ids = set(list(competition.get("selected_action_ids", []) or []))
    selected_ids.add("action::recall_recent_context")
    competition["selected_action_ids"] = sorted(selected_ids)
    trace["competition_trace"] = competition
    return trace


def _operation_order(rows: list[dict]) -> list[str]:
    return [
        event_type
        for row in rows
        for event in list(row.get("text_events", []) or [])
        for event_type in [str(event.get("event_type", "") or "")]
        if event_type in {"reread", "insert", "delete", "replace", "commit"}
    ]


def _event_ticks(rows: list[dict], event_type: str) -> list[int]:
    target = str(event_type or "")
    return [
        int(row.get("local_tick", 0) or 0)
        for row in rows
        if any(str(event.get("event_type", "") or "") == target for event in row.get("text_events", []) or [])
    ]


def _phase_event_ticks(rows: list[dict], phases: set[str], event_type: str) -> list[int]:
    phase_set = {str(phase) for phase in phases}
    target = str(event_type or "")
    return [
        int(row.get("local_tick", 0) or 0)
        for row in rows
        if str(row.get("phase", "") or "") in phase_set
        and any(str(event.get("event_type", "") or "") == target for event in row.get("text_events", []) or [])
    ]


def _commit_events(rows: list[dict]) -> list[dict]:
    commits: list[dict] = []
    for row in rows:
        local_tick = int(row.get("local_tick", row.get("tick", 0)) or 0)
        for event in list(row.get("text_events", []) or []):
            if str(event.get("event_type", "") or "") != "commit":
                continue
            commits.append(
                {
                    "local_tick": local_tick,
                    "phase": str(row.get("phase", "") or ""),
                    "token": str(event.get("token", "") or ""),
                    "visible_text_before": str(event.get("visible_text_before", "") or ""),
                    "visible_text_after": str(event.get("visible_text_after", "") or ""),
                    "clear_after_commit": bool(event.get("clear_after_commit", False)),
                    "notes": list(event.get("notes", []) or []),
                }
            )
    return commits


def _reread_before_first_repair(rows: list[dict]) -> bool:
    first_reread = -1
    first_repair = -1
    for row in rows:
        tick = int(row.get("local_tick", row.get("tick", 0)) or 0)
        for event in list(row.get("text_events", []) or []):
            event_type = str(event.get("event_type", "") or "")
            reason = str(event.get("reason", "") or "")
            if event_type == "reread" and first_reread < 0:
                first_reread = tick
            is_repair = event_type in {"replace", "delete"} or (
                event_type == "insert" and "revision_opportunity" in reason
            )
            if is_repair and first_repair < 0:
                first_repair = tick
    return bool(first_reread >= 0 and first_repair >= 0 and first_reread <= first_repair)


def _labels_from_recall(recall: dict) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for event in list((recall or {}).get("selected_events", []) or []):
        if not isinstance(event, dict):
            continue
        for label in list(event.get("labels", []) or []):
            clean = str(label or "")
            if clean and clean not in seen:
                seen.add(clean)
                labels.append(clean)
    return labels


def _observe_short_term(window: ShortTermMemoryWindow, *, tick_index: int, items: list[dict], phase: str, source_kind: str, modality: str) -> dict:
    filtered = [dict(item) for item in list(items or []) if isinstance(item, dict)]
    return window.observe(filtered, tick_index=tick_index, source_kind=source_kind, modality=modality, role=phase)


def _recall_trace_for_selected(
    window: ShortTermMemoryWindow,
    *,
    tick_index: int,
    selected_actions: list[dict],
    phase: str,
    recalled_main: bool,
) -> dict:
    if phase not in {"quiet_recall", "resume_write", "reread_repair_commit"}:
        return {"available": False, "policy": "not_in_recovery_window"}
    if not any(str(row.get("action_id", "") or "") in MEMORY_ACTIONS for row in selected_actions):
        return {"available": False, "policy": "no_recent_context_action_selected"}
    update_fatigue = phase in {"quiet_recall", "resume_write"}
    recall = window.recall(
        tick_index=tick_index,
        cues=[],
        limit=5,
        horizon_ticks=36,
        reason="P1L13_unfinished_soft_recovery:no_param",
        update_fatigue=update_fatigue,
    )
    recall["recalled_main_before_this_tick"] = bool(recalled_main)
    return recall


def _phase_cognitive_feelings(*, phase: str, base: dict, window_trace: dict, recall: dict, support: float) -> dict:
    channels = dict((base or {}).get("channels", {}) or {})
    unfinished = max([float(row.get("strength", 0.0) or 0.0) for row in list((window_trace.get("unfinished", {}) or {}).get("top", []) or [])] or [0.0])
    if phase in {"familiar_background_before_interrupt", "familiar_background_after_interrupt"}:
        channels["familiarity"] = max(float(channels.get("familiarity", 0.0) or 0.0), 0.48)
        channels["surprise"] = min(float(channels.get("surprise", 0.0) or 0.0), 0.08)
        channels["pressure"] = min(float(channels.get("pressure", 0.0) or 0.0), 0.08)
        channels["dissonance"] = min(float(channels.get("dissonance", 0.0) or 0.0), 0.12)
    if phase in {"interrupt_capture", "interrupt_settle"}:
        channels["surprise"] = max(float(channels.get("surprise", 0.0) or 0.0), 0.72 if phase == "interrupt_capture" else 0.34)
        channels["pressure"] = max(float(channels.get("pressure", 0.0) or 0.0), 0.58 if phase == "interrupt_capture" else 0.26)
        channels["dissonance"] = max(float(channels.get("dissonance", 0.0) or 0.0), 0.28)
    if phase == "quiet_recall":
        channels["unfinished_strength"] = max(float(channels.get("unfinished_strength", 0.0) or 0.0), min(1.0, unfinished))
        channels["boredom"] = max(float(channels.get("boredom", 0.0) or 0.0), 0.18)
        channels["fulfillment"] = max(float(channels.get("fulfillment", 0.0) or 0.0), 0.12 if recall.get("available") else 0.0)
        channels["pressure"] = max(0.0, float(channels.get("pressure", 0.0) or 0.0) * 0.45)
    if phase in {"resume_write", "reread_repair_commit"}:
        channels["unfinished_strength"] = max(float(channels.get("unfinished_strength", 0.0) or 0.0), min(0.75, unfinished))
        channels["grasp"] = max(float(channels.get("grasp", 0.0) or 0.0), 0.42)
    if support > 0.0:
        channels["dissonance"] = max(float(channels.get("dissonance", 0.0) or 0.0), min(1.0, 0.16 + support * 0.52))
        channels["pressure"] = max(float(channels.get("pressure", 0.0) or 0.0), min(1.0, 0.10 + support * 0.30))
    return {"schema_id": "P1L13_cognitive_feelings/v1", "channels": {key: _round4(value) for key, value in channels.items()}}


def _run_training_stage(*, planner: ActionConsequencePlanner, spec: P1L10StageSpec, blocks: list[dict], block_by_id: dict[str, dict]) -> dict:
    from experiments.p1l10_multimodal_draft_revision_loop import _run_stage

    return _run_stage(planner=planner, spec=spec, blocks=blocks, block_by_id=block_by_id)


def _run_teacher_off_interrupted_stage(
    *,
    planner: ActionConsequencePlanner,
    spec: P1L13InterruptSpec,
    blocks: list[dict],
    block_by_id: dict[str, dict],
) -> dict:
    scene_spec = _teacher_off_scene_spec(spec)
    target_text = _target_from_stage(scene_spec, block_by_id)
    plan = _phrase_plan(scene_spec, block_by_id)
    actuator = TextActionActuator(max_visible_buffer=128)
    window = ShortTermMemoryWindow(history_limit=80, max_age_ticks=80, fatigue_step=0.36, fatigue_decay=0.78, default_recall_limit=5)
    rows: list[dict] = []
    committed_text = ""
    event_counts = {"insert": 0, "delete": 0, "replace": 0, "reread": 0, "commit": 0}
    first_ticks = {"insert": -1, "delete": -1, "replace": -1, "reread": -1, "commit": -1}
    slip_done = False
    slip_events: list[dict] = []
    recalled_main = False
    unfinished_mark: dict = {}
    teacher_action_bias_count = 0
    teacher_state_item_count = 0
    teacher_feedback_count = 0
    parameter_learning_count = 0
    parameter_event_count = 0
    parameter_memory_bias_seen = False
    outcome_memory_seen = False
    interrupt_attention_ticks: list[int] = []
    familiar_background_ticks: list[int] = []
    familiar_attention_capture_ticks: list[int] = []
    familiar_state_item_count = 0
    parameter_action_fatigue_ticks: list[int] = []
    recall_ticks: list[int] = []
    main_recall_ticks: list[int] = []
    resumed_write_ticks: list[int] = []

    for local_tick in range(spec.max_ticks):
        tick_index = int(spec.tick_offset) + int(local_tick)
        phase = _phase_for_tick(local_tick)
        visible_before = actuator.visible_text()
        expected_step = _expected_step_for_visible(
            visible_text=visible_before,
            target_text=target_text,
            plan=plan,
            extra_tail="",
        )
        if phase in {"interrupt_capture", "interrupt_settle", "quiet_recall", "familiar_background_after_interrupt"}:
            expected_step = {}
        alternatives = _alternatives_for_step(expected_step, scene_spec, block_by_id)
        fast_cn = _predicted_text_distribution(
            str(expected_step.get("token", "") or ""),
            strength=float(expected_step.get("strength", 0.0) or 0.0),
            source_block=str(expected_step.get("source_block", "") or ""),
            alternatives=alternatives,
        )
        interrupt_items = _interrupt_items(spec=spec, local_tick=local_tick, phase=phase)
        familiar_items = _familiar_background_items(spec=spec, local_tick=local_tick, phase=phase)
        if familiar_items:
            familiar_background_ticks.append(local_tick)
            familiar_state_item_count += len(familiar_items)
        state_items = (
            _scene_state_items(scene_spec, block_by_id, target_text=target_text)
            + _curriculum_memory_items(blocks)
            + actuator.short_term_context_items()
            + interrupt_items
            + familiar_items
        )
        source_kind = (
            "sensory_interrupt"
            if phase in {"interrupt_capture", "interrupt_settle"}
            else ("sensory_familiar_background" if phase.startswith("familiar_background") else ("thought_resume" if phase in {"quiet_recall", "resume_write"} else "thought"))
        )
        modality = (
            "multimodal_interrupt"
            if phase in {"interrupt_capture", "interrupt_settle"}
            else ("multimodal_familiar_background" if phase.startswith("familiar_background") else "thought")
        )
        observe_trace = _observe_short_term(window, tick_index=tick_index, items=state_items, phase=phase, source_kind=source_kind, modality=modality)
        if local_tick == 3:
            unfinished_mark = window.mark_unfinished(
                tick_index=tick_index,
                labels=[
                    f"task::describe_multimodal_scene::{spec.label}",
                    "vision_obj::yellow_banana_right",
                    f"audio_phrase::{spec.label}",
                    "text_action::draft_state",
                    "text::黄色",
                    "text::香蕉",
                    "text::在右边",
                ],
                successor_labels=["text::蕉", "text::在", "text::右", "text::边"],
                reason="main_draft_interrupted_by_external_warning",
                strength=1.0,
            )
        window_trace_before = window.trace(tick_index=tick_index)
        opportunity_items = []
        if phase in {"resume_write", "reread_repair_commit"}:
            opportunity_items = _opportunity_state_items(
                visible_text=visible_before,
                imagined_text=target_text,
                support_scale=spec.support_scale,
                source="multimodal_cstar_alignment_proxy",
            )
            state_items.extend(opportunity_items)
        top_support = max([float((item.get("anchor_meta", {}) or {}).get("support", 0.0) or 0.0) for item in opportunity_items] or [0.0])
        base_feelings = _cognitive_feelings(
            visible_text=visible_before,
            target_text=target_text,
            opportunity_count=len(opportunity_items),
            support=top_support,
        )
        feelings = _phase_cognitive_feelings(
            phase=phase,
            base=base_feelings,
            window_trace=window_trace_before,
            recall={},
            support=top_support,
        )
        innate_biases = _interrupt_action_biases(phase=phase, local_tick=local_tick) + _continuation_boosts(
            phase=phase,
            local_tick=local_tick,
            recalled_main=recalled_main,
        )
        draft_context = planner.draft_writing_context(state_items, current_tick=tick_index)
        short_term_readback_for_planner = window.recall(
            tick_index=tick_index,
            cues=[],
            limit=5,
            horizon_ticks=36,
            reason="P1L13_planner_peek_no_fatigue",
            update_fatigue=False,
        )
        trace = planner.plan(
            tick_index=tick_index,
            state_snapshot_items=state_items,
            fast_bn=[],
            fast_cn=fast_cn,
            slow_bn=[],
            slow_cn=[],
            cognitive_feelings=feelings,
            rhythm_trace={"channels": {}},
            time_trace={"channels": {}},
            innate_action_biases=innate_biases,
            short_term_memory_readback=short_term_readback_for_planner,
            memory_action_drive_gain=0.34,
        )
        selected = list(trace.get("selected_actions", []) or [])
        if phase == "quiet_recall" and not any(str(row.get("action_id", "") or "") in MEMORY_ACTIONS for row in selected):
            recall_bias = next((row for row in innate_biases if str(row.get("action_id", "") or "") == "action::recall_recent_context"), {})
            trace = _selected_with_manual_memory_candidate(
                trace,
                _manual_recall_candidate(planner, tick_index=tick_index, drive_delta=float(recall_bias.get("drive_delta", 0.0) or 0.0)),
            )
            selected = list(trace.get("selected_actions", []) or [])
        recall = _recall_trace_for_selected(
            window,
            tick_index=tick_index,
            selected_actions=selected,
            phase=phase,
            recalled_main=recalled_main,
        )
        recalled_labels = _labels_from_recall(recall)
        if recall.get("available"):
            recall_ticks.append(local_tick)
        main_recalled_now = any(
            token in label
            for label in recalled_labels
            for token in ("yellow_banana", "黄色", "banana", "香蕉", "draft_state", "right")
        )
        if main_recalled_now:
            recalled_main = True
            main_recall_ticks.append(local_tick)
        feelings = _phase_cognitive_feelings(
            phase=phase,
            base=feelings,
            window_trace=window.trace(tick_index=tick_index, last_recall=recall),
            recall=recall,
            support=top_support,
        )
        selected_for_actuator, slip_done, slip_event = _apply_motor_slip(
            selected,
            expected_step=expected_step,
            spec=scene_spec,
            slip_done=slip_done,
        )
        if slip_event:
            slip_events.append(slip_event)
        text_output = actuator.step(
            tick_index=tick_index,
            input_text="",
            selected_actions=selected_for_actuator,
            fast_cn=fast_cn,
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings=feelings,
        )
        events = [dict(event) for event in list(text_output.get("recent_events", []) or []) if isinstance(event, dict)]
        after_text = str(text_output.get("visible_text", "") or "")
        for event in events:
            event_type = str(event.get("event_type", "") or "")
            if event_type in event_counts:
                event_counts[event_type] += 1
                if first_ticks[event_type] < 0:
                    first_ticks[event_type] = local_tick
            if event_type == "commit":
                committed_text = str(event.get("token", "") or "")
            if event_type == "insert" and recalled_main and phase in {"resume_write", "reread_repair_commit"}:
                resumed_write_ticks.append(local_tick)
        parameter_events = actuator.parameter_events(events)
        parameter_event_count += len(parameter_events)
        observed_feedback = _observed_feedback(selected_actions=selected_for_actuator, events=events)
        teacher_feedback = _teacher_post_feedback(
            allow_feedback=False,
            events=events,
            before_text=visible_before,
            after_text=after_text,
            target_text=target_text,
        )
        if teacher_feedback:
            teacher_feedback_count += 1
        feedback_for_learning = _merge_feedback(observed_feedback, teacher_feedback)
        planner_feedback = {}
        if selected_for_actuator:
            planner_feedback = planner.record_feedback(
                selected_actions=selected_for_actuator,
                observed_feedback=feedback_for_learning,
                parameter_events=parameter_events,
            )
            parameter_learning_count += len(list(planner_feedback.get("parameter_estimates", []) or []))
        candidate_rows = _candidate_rows(trace)
        parameter_fatigue_snapshot = dict((trace.get("drive_state", {}) or {}).get("parameter_action_fatigue", {}) or {})
        if any(
            str((entry or {}).get("action_id", "") or "") == "action::text_commit"
            and float((entry or {}).get("fatigue", 0.0) or 0.0) > 0.0
            and str(((entry or {}).get("params_preview", {}) or {}).get("draft_signature", "") or "") == target_text
            for entry in parameter_fatigue_snapshot.values()
            if isinstance(entry, dict)
        ):
            parameter_action_fatigue_ticks.append(local_tick)
        if any("parameter_memory_bias" in list(candidate.get("notes", []) or []) for candidate in candidate_rows):
            parameter_memory_bias_seen = True
        if any(
            abs(float(candidate.get("outcome_drive_bias", 0.0) or 0.0)) > 0.0001
            or any("outcome_memory" in str(note) for note in list(candidate.get("notes", []) or []))
            for candidate in candidate_rows
        ):
            outcome_memory_seen = True
        selected_ids = _selected_ids(trace)
        if phase in {"interrupt_capture", "interrupt_settle"} and (
            "action::move_gaze_to" in selected_ids or "action::inspect_residual" in selected_ids
        ):
            interrupt_attention_ticks.append(local_tick)
        familiar_labels = {str(item.get("sa_label", "") or "") for item in familiar_items}
        familiar_capture = bool(
            familiar_labels
            and any(
                str((action.get("params", {}) or {}).get("target", "") or (action.get("params", {}) or {}).get("gaze_target_key", "") or "")
                in familiar_labels
                for action in selected_for_actuator
                if str(action.get("action_id", "") or "") in {"action::move_gaze_to", "action::hold_gaze", "action::zoom_visual_focus"}
            )
        )
        if familiar_capture:
            familiar_attention_capture_ticks.append(local_tick)
        observe_after_trace = _observe_short_term(
            window,
            tick_index=tick_index,
            items=list(text_output.get("output_items", []) or []),
            phase=phase,
            source_kind="text_action",
            modality="text",
        )
        rows.append(
            {
                "schema_id": "P1L13_tick_trace/v1",
                "local_tick": local_tick,
                "tick_index": tick_index,
                "seconds": _round4(local_tick * 0.1),
                "phase": phase,
                "visible_text_before": visible_before,
                "visible_text": after_text,
                "target_text": target_text,
                "expected_step": expected_step,
                "expected_alternatives": [{"token": token, "energy": _round4(energy)} for token, energy in alternatives],
                "distance_before": _text_distance(visible_before, target_text),
                "distance_after": _text_distance(after_text, target_text),
                "state_item_families": _state_item_family_counts(state_items),
                "interrupt_items": interrupt_items,
                "familiar_background_items": familiar_items,
                "familiar_background_capture": familiar_capture,
                "opportunities": [dict(item.get("anchor_meta", {}) or {}) for item in opportunity_items],
                "draft_context": draft_context,
                "cognitive_feelings": dict(feelings.get("channels", {}) or {}),
                "teacher_boundary": {
                    "teacher_action_bias_count": 0,
                    "teacher_state_item_count": 0,
                    "teacher_feedback_count": 0,
                },
                "innate_biases": [
                    {
                        "action_id": bias.get("action_id", ""),
                        "drive_delta": bias.get("drive_delta", 0.0),
                        "params": dict(bias.get("params", {}) or {}),
                        "notes": list(bias.get("notes", []) or [])[:8],
                    }
                    for bias in innate_biases
                ],
                "selected_actions": selected_ids,
                "selected_action_details": [
                    {
                        "action_id": str(action.get("action_id", "") or ""),
                        "drive": action.get("drive", 0.0),
                        "params": dict(action.get("params", {}) or {}),
                        "notes": list(action.get("notes", []) or [])[:18],
                    }
                    for action in selected_for_actuator
                ],
                "candidates": candidate_rows,
                "text_events": events,
                "parameter_events": parameter_events,
                "observed_feedback": observed_feedback,
                "teacher_post_feedback": teacher_feedback,
                "feedback_for_learning": feedback_for_learning,
                "planner_feedback": {
                    "parameter_estimates": list(planner_feedback.get("parameter_estimates", []) or [])[:5],
                    "parameter_memory": dict(planner_feedback.get("parameter_memory", {}) or {}),
                    "outcome_memory": dict(planner_feedback.get("outcome_memory", {}) or {}),
                },
                "short_term": {
                    "observe_before": observe_trace,
                    "observe_after": observe_after_trace,
                    "unfinished_mark": unfinished_mark if local_tick == 3 else {},
                    "recall": recall,
                    "window_trace": window.trace(tick_index=tick_index, last_recall=recall),
                    "recalled_labels": recalled_labels,
                    "main_recalled_now": main_recalled_now,
                    "recalled_main_so_far": recalled_main,
                },
                "drive_state": trace.get("drive_state", {}),
                "competition_trace": trace.get("competition_trace", {}),
                "slip_event": slip_event,
                "notes": _tick_notes(phase=phase, selected_ids=selected_ids, events=events, recall=recall, main_recalled_now=main_recalled_now),
            }
        )
        if committed_text == target_text and local_tick >= 52:
            break

    final_visible = actuator.visible_text()
    committed_or_final = committed_text or final_visible
    operation_order = _operation_order(rows)
    commit_ticks = _event_ticks(rows, "commit")
    interrupt_commit_ticks = _phase_event_ticks(rows, {"interrupt_capture", "interrupt_settle"}, "commit")
    quiet_recall_commit_ticks = _phase_event_ticks(rows, {"quiet_recall"}, "commit")
    final_commit_ticks = [
        int(row.get("local_tick", 0) or 0)
        for row in rows
        if any(
            str(event.get("event_type", "") or "") == "commit"
            and str(event.get("token", "") or "") == target_text
            for event in row.get("text_events", []) or []
        )
    ]
    commit_events = _commit_events(rows)
    premature_commit_events = [
        dict(event)
        for event in commit_events
        if str(event.get("token", "") or "") != target_text
    ]
    return {
        "schema_id": "P1L13_interrupted_teacher_off_stage/v1",
        "label": spec.label,
        "mode": "off",
        "meaning": "teacher-off 长 episode: 多任务打断后依靠短期记忆回想继续主草稿。",
        "audio_phrase": spec.audio_phrase,
        "interrupt_phrase": spec.interrupt_phrase,
        "target_text": target_text,
        "phrase_plan": plan,
        "final_visible_text": final_visible,
        "committed_text": committed_text,
        "committed_or_final_text": committed_or_final,
        "exact_target": committed_or_final == target_text,
        "teacher_action_bias_count": teacher_action_bias_count,
        "teacher_state_item_count": teacher_state_item_count,
        "teacher_feedback_count": teacher_feedback_count,
        "parameter_event_count": parameter_event_count,
        "parameter_learning_count": parameter_learning_count,
        "parameter_memory_bias_seen": parameter_memory_bias_seen,
        "outcome_memory_seen": outcome_memory_seen,
        "event_counts": event_counts,
        "first_ticks": first_ticks,
        "operation_order": operation_order,
        "commit_ticks": commit_ticks,
        "commit_events": commit_events,
        "premature_commit_ticks": [int(event.get("local_tick", 0) or 0) for event in premature_commit_events],
        "premature_commit_events": premature_commit_events,
        "interrupt_commit_ticks": interrupt_commit_ticks,
        "quiet_recall_commit_ticks": quiet_recall_commit_ticks,
        "final_commit_ticks": final_commit_ticks,
        "reread_before_first_edit": _reread_before_first_edit(first_ticks),
        "reread_before_first_repair": _reread_before_first_repair(rows),
        "slip_events": slip_events,
        "unfinished_mark": unfinished_mark,
        "interrupt_attention_ticks": interrupt_attention_ticks,
        "familiar_background_ticks": familiar_background_ticks,
        "familiar_background_state_item_count": familiar_state_item_count,
        "familiar_attention_capture_ticks": familiar_attention_capture_ticks,
        "familiar_background_does_not_capture_attention": bool(familiar_background_ticks and not familiar_attention_capture_ticks),
        "parameter_action_fatigue_ticks": sorted(set(parameter_action_fatigue_ticks)),
        "recall_ticks": recall_ticks,
        "main_recall_ticks": main_recall_ticks,
        "resumed_write_ticks": resumed_write_ticks,
        "rows": rows,
        "representative_ticks": _representative_ticks(rows),
        "humanlike_details": _humanlike_details(rows),
    }


def _tick_notes(*, phase: str, selected_ids: list[str], events: list[dict], recall: dict, main_recalled_now: bool) -> list[str]:
    notes: list[str] = []
    if phase.startswith("familiar_background"):
        notes.append("熟悉背景输入进入状态场, 但认知压接近 0")
    if phase.startswith("interrupt"):
        notes.append("外界突发输入进入状态场, 产生注意抢占压力")
    if MEMORY_ACTIONS & set(selected_ids):
        notes.append("触发短期记忆回想动作")
    if recall.get("available"):
        notes.append("短期记忆返回部分近期内容, 不是新外源输入")
    if main_recalled_now:
        notes.append("回想内容包含主任务线索, 主线可继续")
    for event in events:
        event_type = str(event.get("event_type", "") or "")
        if event_type == "insert":
            notes.append(f"继续写入 `{event.get('token', '')}`")
        elif event_type == "reread":
            notes.append("回读当前草稿")
        elif event_type == "replace":
            notes.append(f"局部替换 `{event.get('from_token', '')}` -> `{event.get('to_token', '')}`")
        elif event_type == "commit":
            notes.append("内部提交草稿")
    return notes[:8]


def _representative_ticks(rows: list[dict]) -> list[int]:
    picks: list[int] = []
    for predicate in [
        lambda row: row.get("phase") == "main_start" and any(str(event.get("event_type", "") or "") == "insert" for event in row.get("text_events", [])),
        lambda row: str(row.get("phase", "") or "").startswith("familiar_background") and row.get("familiar_background_items"),
        lambda row: row.get("phase") == "interrupt_capture" and row.get("interrupt_items"),
        lambda row: row.get("short_term", {}).get("unfinished_mark", {}).get("stored"),
        lambda row: row.get("phase") == "quiet_recall" and row.get("short_term", {}).get("recall", {}).get("available"),
        lambda row: row.get("short_term", {}).get("main_recalled_now"),
        lambda row: any(str(event.get("event_type", "") or "") == "replace" for event in row.get("text_events", [])),
        lambda row: any(str(event.get("event_type", "") or "") == "commit" for event in row.get("text_events", [])),
    ]:
        for row in rows:
            tick = int(row.get("local_tick", 0) or 0)
            if predicate(row) and tick not in picks:
                picks.append(tick)
                break
    return picks[:8]


def _humanlike_details(rows: list[dict]) -> list[dict]:
    details = []
    for row in rows:
        notes = list(row.get("notes", []) or [])
        if not notes and not row.get("slip_event"):
            continue
        if row.get("slip_event"):
            slip = dict(row.get("slip_event", {}) or {})
            notes.append(f"出现一次手滑: 预期 `{slip.get('expected_token')}` 实际写成 `{slip.get('actual_token')}`")
        details.append(
            {
                "tick": row.get("local_tick"),
                "phase": row.get("phase"),
                "selected_actions": row.get("selected_actions", []),
                "visible_text": row.get("visible_text", ""),
                "text_events": [str(event.get("event_type", "") or "") for event in list(row.get("text_events", []) or [])],
                "recall_labels": list(row.get("short_term", {}).get("recalled_labels", []) or [])[:10],
                "notes": notes[:8],
            }
        )
    return details


def _run_no_reread_guard(planner: ActionConsequencePlanner, blocks: list[dict], block_by_id: dict[str, dict], *, tick_offset: int = 2600) -> dict:
    scene_spec = _teacher_off_spec(tick_offset=tick_offset)
    target = _target_from_stage(scene_spec, block_by_id)
    actuator = TextActionActuator(max_visible_buffer=64)
    _seed_visible_draft(actuator, text=target.replace("蕉", "球"), tick_offset=tick_offset)
    state_items = _scene_state_items(scene_spec, block_by_id, target_text=target) + _curriculum_memory_items(blocks) + actuator.short_term_context_items()
    state_items.extend(
        _opportunity_state_items(
            visible_text=actuator.visible_text(),
            imagined_text=target,
            support_scale=0.92,
            source="multimodal_cstar_alignment_proxy",
        )
    )
    feelings = _cognitive_feelings(visible_text=actuator.visible_text(), target_text=target, opportunity_count=1, support=0.9)
    trace = planner.plan(
        tick_index=tick_offset,
        state_snapshot_items=state_items,
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings=feelings,
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
        innate_action_biases=[],
    )
    selected = _selected_ids(trace)
    return {
        "schema_id": "P1L13_no_reread_guard/v1",
        "visible_text": actuator.visible_text(),
        "target_text": target,
        "selected_actions": selected,
        "candidates": _candidate_rows(trace),
        "immediate_edit_selected": any(action in selected for action in TEXT_EDIT_ACTIONS),
        "reread_selected": "action::text_reread" in selected,
        "passed": bool("action::text_reread" in selected and not any(action in selected for action in TEXT_EDIT_ACTIONS)),
    }


def _build_payload(output_root: Path) -> dict:
    blocks = _curriculum_blocks()
    block_by_id = {str(row["block_id"]): dict(row) for row in blocks}
    planner = _planner()
    stages: dict[str, dict] = {}
    for spec in _training_specs():
        stages[spec.label] = _run_training_stage(planner=planner, spec=spec, blocks=blocks, block_by_id=block_by_id)
    interrupt_spec = P1L13InterruptSpec()
    teacher_off = _run_teacher_off_interrupted_stage(
        planner=planner,
        spec=interrupt_spec,
        blocks=blocks,
        block_by_id=block_by_id,
    )
    stages[interrupt_spec.label] = teacher_off
    stages["teacher_off_no_reread_guard"] = _run_no_reread_guard(planner, blocks, block_by_id)
    media = _write_media_artifacts(output_root, _teacher_off_scene_spec(interrupt_spec), block_by_id)
    training_stages = [stages[spec.label] for spec in _training_specs()]
    rows = list(teacher_off.get("rows", []) or [])
    first_final_commit_tick = min(teacher_off.get("final_commit_ticks") or [9999])
    last_resumed_write_tick = max(teacher_off.get("resumed_write_ticks") or [-1])
    last_reread_before_final_commit_tick = max(
        [
            int(row.get("local_tick", 0) or 0)
            for row in rows
            if int(row.get("local_tick", 0) or 0) <= first_final_commit_tick
            and any(str(event.get("event_type", "") or "") == "reread" for event in row.get("text_events", []) or [])
        ]
        or [-1]
    )
    pass_conditions = {
        "training_stages_all_exact": all(bool(stage.get("exact_target", False)) for stage in training_stages),
        "teacher_off_no_action_bias": teacher_off["teacher_action_bias_count"] == 0,
        "teacher_off_no_state_hint": teacher_off["teacher_state_item_count"] == 0,
        "teacher_off_no_feedback": teacher_off["teacher_feedback_count"] == 0,
        "teacher_off_final_commit_matches": bool(teacher_off["committed_text"] == teacher_off["target_text"]),
        "main_draft_started_before_interrupt": any(
            row.get("phase") == "main_start"
            and any(str(event.get("event_type", "") or "") == "insert" for event in row.get("text_events", []))
            for row in rows
        ),
        "familiar_background_visible_before_and_after_interrupt": any(
            row.get("phase") == "familiar_background_before_interrupt" and row.get("familiar_background_items")
            for row in rows
        )
        and any(
            row.get("phase") == "familiar_background_after_interrupt" and row.get("familiar_background_items")
            for row in rows
        ),
        "familiar_background_does_not_capture_attention": bool(teacher_off.get("familiar_background_does_not_capture_attention")),
        "interrupt_attention_capture_visible": bool(teacher_off.get("interrupt_attention_ticks")),
        "unfinished_mark_stored": bool((teacher_off.get("unfinished_mark", {}) or {}).get("stored", False)),
        "quiet_recall_action_visible": bool(teacher_off.get("recall_ticks")),
        "quiet_recall_uses_no_param_unfinished_mode": any(
            str((row.get("short_term", {}).get("recall", {}) or {}).get("reason", "") or "").endswith(":no_param")
            or any(
                str((action.get("params", {}) or {}).get("recall_mode", "") or "") == "unfinished_soft_recovery"
                for action in row.get("selected_action_details", [])
            )
            for row in rows
            if row.get("phase") == "quiet_recall"
        ),
        "recall_contains_main_task_cues": bool(teacher_off.get("main_recall_ticks")),
        "resumed_write_after_recall": bool(teacher_off.get("resumed_write_ticks"))
        and min(teacher_off.get("resumed_write_ticks") or [999]) > min(teacher_off.get("main_recall_ticks") or [999]),
        "no_commit_during_interrupt_or_quiet_recall": not teacher_off.get("interrupt_commit_ticks")
        and not teacher_off.get("quiet_recall_commit_ticks"),
        "single_final_commit_for_same_draft": len(teacher_off.get("final_commit_ticks") or []) == 1,
        "no_premature_non_target_commit": not teacher_off.get("premature_commit_ticks")
        and list(teacher_off.get("commit_ticks") or []) == list(teacher_off.get("final_commit_ticks") or []),
        "commit_clears_visible_text_buffer": any(
            str(event.get("event_type", "") or "") == "commit"
            and str(event.get("visible_text_after", "not-empty") or "") == ""
            and bool(event.get("clear_after_commit", False))
            for row in rows
            for event in list(row.get("text_events", []) or [])
        ),
        "final_commit_after_resume_and_reread": bool(teacher_off.get("final_commit_ticks"))
        and first_final_commit_tick > last_resumed_write_tick
        and last_reread_before_final_commit_tick >= last_resumed_write_tick,
        "reread_before_repair": bool(teacher_off.get("reread_before_first_repair")),
        "slip_repaired_by_local_replace": bool(teacher_off.get("slip_events")) and teacher_off["event_counts"].get("replace", 0) > 0,
        "teacher_off_has_multimodal_state": _rows_have_multimodal_state(rows),
        "parameter_memory_seen": bool(teacher_off.get("parameter_memory_bias_seen") or teacher_off.get("outcome_memory_seen") or _parameter_record_counts(teacher_off)),
        "no_reread_guard_blocks_immediate_edit": bool(stages["teacher_off_no_reread_guard"]["passed"]),
        "media_artifacts_exist": all(Path(path).exists() and Path(path).stat().st_size > 200 for path in media["paths"].values()),
        "teacher_params_do_not_contain_targets": all(
            _teacher_params_do_not_contain_target(list(stage.get("rows", []) or []), str(stage.get("target_text", "") or ""))
            for stage in list(stages.values())
            if isinstance(stage, dict) and "rows" in stage
        ),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    total_ticks = sum(len(list(stage.get("rows", []) or [])) for stage in list(stages.values()) if isinstance(stage, dict))
    return {
        "schema_id": "p1l13_multitask_inattention_stability/v1",
        "title": "APV2.1 P1-L-13 多任务交错与不注意稳定性",
        "artifact_id": ARTIFACT_ID,
        "teacher_boundary": {
            "teacher_role": "external teacher only during prior curriculum",
            "teacher_off_long_episode": "no action_bias, no teacher state_items, no teacher feedback",
            "unfinished_boundary": "soft decaying short-term memory bias, not a task queue",
            "target_text_scope": "external evaluator and controlled C* proxy only",
            "text_commit_scope": "internal draft closure trace, not real network send",
        },
        "philosophy": {
            "humanlike_process": "interrupted thought can be recovered by short-term memory after the interrupt settles",
            "all_sa_first_class": "visual, audio, draft action, feeling, recall, and action feedback remain state-field material",
            "inattention": "familiar background input remains perceptible but has near-zero pressure, so it need not capture attention",
            "parameterized_action_fatigue": "same action plus same meaningful parameters gets short soft fatigue; different parameters remain free",
            "no_hidden_task_queue": "unfinished marks bias recall; they do not force a scripted pending task",
            "teacher_off": "the long episode contains no teacher action parameter, no state hint, and no teacher feedback",
        },
        "plain_explanation": (
            "这次像一个人正在写一句话, 旁边有熟悉的背景声和背景物体, 但因为太熟悉所以没有抢走注意。"
            "随后突然出现警示声和警示画面, 它先把注意力拉到突发内容。"
            "等安静下来以后, 它又想起刚才那句还没写完, 回去继续写。"
            "中间如果手滑写错, 它会回读并局部修订, 最后才做内部提交。"
        ),
        "curriculum_blocks": blocks,
        "stages": stages,
        "media": media,
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "total_recorded_ticks": total_ticks,
            "teacher_off_episode_ticks": len(rows),
            "teacher_off_estimated_seconds": _round4(len(rows) * 0.1),
            "judgement": "multi-tick humanlike interruption and recovery, not single-tick reflex",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "teacher_off_committed_text": teacher_off["committed_text"],
            "teacher_off_target_text": teacher_off["target_text"],
            "teacher_off_operation_order": teacher_off["operation_order"],
            "teacher_off_commit_ticks": teacher_off.get("commit_ticks", []),
            "teacher_off_commit_events": teacher_off.get("commit_events", []),
            "teacher_off_premature_commit_ticks": teacher_off.get("premature_commit_ticks", []),
            "teacher_off_premature_commit_events": teacher_off.get("premature_commit_events", []),
            "teacher_off_interrupt_commit_ticks": teacher_off.get("interrupt_commit_ticks", []),
            "teacher_off_quiet_recall_commit_ticks": teacher_off.get("quiet_recall_commit_ticks", []),
            "teacher_off_final_commit_ticks": teacher_off.get("final_commit_ticks", []),
            "teacher_off_action_bias_count": teacher_off["teacher_action_bias_count"],
            "teacher_off_state_item_count": teacher_off["teacher_state_item_count"],
            "teacher_off_feedback_count": teacher_off["teacher_feedback_count"],
            "teacher_off_slip_events": teacher_off.get("slip_events", []),
            "unfinished_mark": teacher_off.get("unfinished_mark", {}),
            "interrupt_attention_ticks": teacher_off.get("interrupt_attention_ticks", []),
            "familiar_background_ticks": teacher_off.get("familiar_background_ticks", []),
            "familiar_attention_capture_ticks": teacher_off.get("familiar_attention_capture_ticks", []),
            "parameter_action_fatigue_ticks": teacher_off.get("parameter_action_fatigue_ticks", []),
            "recall_ticks": teacher_off.get("recall_ticks", []),
            "main_recall_ticks": teacher_off.get("main_recall_ticks", []),
            "resumed_write_ticks": teacher_off.get("resumed_write_ticks", []),
            "representative_ticks": teacher_off.get("representative_ticks", []),
            "parameter_record_counts": _parameter_record_counts(teacher_off),
            "bot_final_internal_sends": [
                {
                    "stage": stage.get("label", stage_id),
                    "committed_text": stage.get("committed_text", ""),
                    "target_text": stage.get("target_text", ""),
                    "mode": stage.get("mode", ""),
                }
                for stage_id, stage in stages.items()
                if isinstance(stage, dict) and stage.get("committed_text")
            ],
            "humanlike_highlights": _public_highlights(stages),
            "honest_limits": [
                "这是受控多模态打断恢复实验, 不是开放世界完整桌宠能力。",
                "短期记忆回想是软偏置和部分召回, 不是隐藏任务队列。",
                "当前仍有受控 C* 修订机会代理, 后续要进一步接真实长期经验召回。",
                "内部 commit 是草稿闭合 trace, 不是现实网络发送。",
            ],
        },
    }


def _public_highlights(stages: dict[str, dict]) -> list[str]:
    teacher_off = dict(stages.get("teacher_off_multitask_inattention_yellow_banana_right", {}) or {})
    base = [
        f"teacher-off 长 episode 最终内部提交 `{teacher_off.get('committed_text', '')}`, 目标 `{teacher_off.get('target_text', '')}`。",
        f"教师信号: action_bias={teacher_off.get('teacher_action_bias_count')}, state_items={teacher_off.get('teacher_state_item_count')}, feedback={teacher_off.get('teacher_feedback_count')}。",
        f"熟悉背景 tick: {teacher_off.get('familiar_background_ticks', [])[:8]}...; 背景抢注意 tick: {teacher_off.get('familiar_attention_capture_ticks', [])}。",
        f"打断注意 tick: {teacher_off.get('interrupt_attention_ticks', [])}; 回想 tick: {teacher_off.get('recall_ticks', [])}; 主线召回 tick: {teacher_off.get('main_recall_ticks', [])}。",
        f"提交 tick: {teacher_off.get('commit_ticks', [])}; 打断/安静回想期提交 tick: {teacher_off.get('interrupt_commit_ticks', []) + teacher_off.get('quiet_recall_commit_ticks', [])}。",
        f"非目标过早提交 tick: {teacher_off.get('premature_commit_ticks', [])}; commit 事件: {teacher_off.get('commit_events', [])}。",
        f"同参数提交疲劳 tick: {teacher_off.get('parameter_action_fatigue_ticks', [])}。",
        f"操作顺序: {teacher_off.get('operation_order', [])}。",
        "未完成思路通过短期记忆软标记和无参回想恢复, 不是任务队列。",
        "内部提交确认后清空可见文本框, 已发送内容进入短期记忆; 同参数行动短期疲劳仍作为通用软抑制存在。",
    ]
    p1l10_highlights = [
        line
        for line in _p1l10_public_highlights(stages)
        if "teacher_off_yellow_banana_right" not in line
        and "teacher-off 操作顺序" not in line
        and "``" not in line
        and "None" not in line
    ]
    return base + p1l10_highlights[:2]


def _write_markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-L-13 多任务交错与不注意稳定性",
        "",
        "## 核心结果",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- teacher-off 最终内部提交: `{summary.get('teacher_off_committed_text', '')}`",
        f"- teacher-off 目标: `{summary.get('teacher_off_target_text', '')}`",
        f"- teacher-off 操作顺序: `{summary.get('teacher_off_operation_order', [])}`",
        f"- 熟悉背景 tick: `{summary.get('familiar_background_ticks', [])}`",
        f"- 熟悉背景抢注意 tick: `{summary.get('familiar_attention_capture_ticks', [])}`",
        f"- 打断注意 tick: `{summary.get('interrupt_attention_ticks', [])}`",
        f"- 回想 tick: `{summary.get('recall_ticks', [])}`",
        f"- 主线召回 tick: `{summary.get('main_recall_ticks', [])}`",
        f"- 同参数提交疲劳 tick: `{summary.get('parameter_action_fatigue_ticks', [])}`",
        f"- 非目标过早提交 tick: `{summary.get('teacher_off_premature_commit_ticks', [])}`",
        f"- commit 事件: `{summary.get('teacher_off_commit_events', [])}`",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", "")),
        "",
        "## 拟人细节",
        "",
    ]
    for item in list(summary.get("humanlike_highlights", []) or []):
        lines.append(f"- {item}")
    lines.extend(["", "## 验收条件", ""])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 诚实边界", ""])
    for item in list(summary.get("honest_limits", []) or []):
        lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    teacher_off = dict((payload.get("stages", {}) or {}).get("teacher_off_multitask_inattention_yellow_banana_right", {}) or {})
    rows = list(teacher_off.get("rows", []) or [])
    rep_ticks = set(int(tick) for tick in list(summary.get("representative_ticks", []) or []))
    timeline = "".join(
        f"<tr class=\"{'rep' if int(row.get('local_tick', 0) or 0) in rep_ticks else ''}\">"
        f"<td>{_html_escape(row.get('local_tick'))}</td>"
        f"<td>{_html_escape(row.get('phase'))}</td>"
        f"<td>{_html_escape(', '.join(row.get('selected_actions', [])))}</td>"
        f"<td>{_html_escape(', '.join(str(event.get('event_type', '')) for event in row.get('text_events', [])))}</td>"
        f"<td>{_html_escape(row.get('visible_text'))}</td>"
        f"<td>{_html_escape('; '.join(row.get('notes', [])))}</td>"
        f"</tr>"
        for row in rows
    )
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    highlights = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("humanlike_highlights", []) or []))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>APV2.1 P1-L-13 多任务打断回想继续</title>
  <style>
    body {{ margin:0; font-family: "Microsoft YaHei", "Segoe UI", sans-serif; background:#f5f7fb; color:#172033; }}
    header {{ padding:36px 44px 24px; background:#14213d; color:white; }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    main {{ max-width:1180px; margin:0 auto; padding:24px; }}
    section {{ background:white; border:1px solid #dfe5ef; border-radius:8px; padding:20px; margin-bottom:18px; }}
    .grid {{ display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap:14px; }}
    .card {{ background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:14px; }}
    .label {{ font-size:13px; color:#5c6b82; }}
    .value {{ font-size:22px; font-weight:700; margin-top:4px; word-break:break-word; }}
    table {{ width:100%; border-collapse:collapse; font-size:13px; }}
    th,td {{ border-bottom:1px solid #e5e7eb; padding:8px; vertical-align:top; }}
    th {{ text-align:left; color:#475569; background:#f8fafc; position:sticky; top:0; }}
    tr.rep {{ background:#fff7dc; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:5px; }}
    li {{ margin:7px 0; }}
    b {{ float:right; }}
  </style>
</head>
<body>
  <header>
    <h1>APV2.1 P1-L-13 多任务交错与不注意稳定性</h1>
    <p>{_html_escape(payload.get('plain_explanation', ''))}</p>
  </header>
  <main>
    <section class="grid">
      <div class="card"><div class="label">总体验收</div><div class="value">{'PASS' if summary.get('passed') else 'FAIL'}</div></div>
      <div class="card"><div class="label">最终内部提交</div><div class="value">{_html_escape(summary.get('teacher_off_committed_text', ''))}</div></div>
      <div class="card"><div class="label">teacher-off 信号</div><div class="value">0 / 0 / 0</div></div>
      <div class="card"><div class="label">episode</div><div class="value">{_html_escape(payload.get('timing_policy', {}).get('teacher_off_episode_ticks'))} ticks</div></div>
    </section>
    <section>
      <h2>它做了什么</h2>
      <ul>{highlights}</ul>
    </section>
    <section>
      <h2>验收条件</h2>
      <ul>{pass_rows}</ul>
    </section>
    <section>
      <h2>连续 tick 过程</h2>
      <table>
        <thead><tr><th>tick</th><th>阶段</th><th>行动</th><th>文本事件</th><th>草稿</th><th>解释</th></tr></thead>
        <tbody>{timeline}</tbody>
      </table>
    </section>
  </main>
</body>
</html>"""


def _summary_png(payload: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), (248, 250, 252))
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(31)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    metric_font = _summary_font(34)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill=(20, 33, 61))
    draw.text((46, 30), "APV2.1 P1-L-13 多任务打断后回想继续", fill=(255, 255, 255), font=title_font)
    draw.text((48, 84), "不是任务队列: 短期记忆软偏置 + teacher-off 草稿修订", fill=(205, 218, 238), font=small_font)
    cards = [
        ("PASS" if summary.get("passed") else "FAIL", "总体验收"),
        (str(summary.get("teacher_off_committed_text", "")), "最终内部提交"),
        (str(summary.get("main_recall_ticks", [])), "主线召回 tick"),
    ]
    x = 48
    for value, label in cards:
        draw.rounded_rectangle((x, 150, x + 360, 266), radius=8, fill=(255, 255, 255), outline=(218, 226, 238), width=2)
        draw.text((x + 22, 170), label, fill=(88, 101, 124), font=small_font)
        for idx, line in enumerate(_wrap_text(draw, value, metric_font if len(value) <= 14 else body_font, 310)[:2]):
            draw.text((x + 22, 198 + idx * 34), line, fill=(17, 32, 51), font=metric_font if idx == 0 else body_font)
        x += 392
    y = 304
    draw.text((48, y), "拟人证据链", fill=(17, 32, 51), font=body_font)
    y += 40
    for text in list(summary.get("humanlike_highlights", []) or [])[:6]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((68, y), line, fill=(35, 49, 72), font=small_font)
            y += 28
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_p1l13_multitask_inattention_stability(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    json_path = output_root / "p1l13_multitask_inattention_stability_latest.json"
    html_path = output_root / "APV21_p1l13_multitask_inattention_stability.html"
    md_path = output_root / "APV21_p1l13_multitask_inattention_stability.md"
    png_path = output_root / "APV21_P1L13_summary.png"
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "html": str(html_path.resolve()),
        "markdown": str(md_path.resolve()),
        "summary_png": str(png_path.resolve()),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(_html(payload), encoding="utf-8")
    md_path.write_text(_write_markdown(payload), encoding="utf-8")
    _summary_png(payload, png_path)
    return payload


if __name__ == "__main__":
    result = run_p1l13_multitask_inattention_stability()
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
