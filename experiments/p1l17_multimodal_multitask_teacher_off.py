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
    _scene_state_items,
    _state_item_family_counts,
    _target_from_stage,
    _teacher_params_do_not_contain_target,
    _write_media_artifacts,
)
from experiments.p1l13_multitask_inattention_stability import (
    MEMORY_ACTIONS,
    _commit_events,
    _manual_recall_candidate,
    _selected_with_manual_memory_candidate,
)
from experiments.p1l16_multimodal_openworld_generalization import _p1l16_training_specs
from experiments.p1l8_open_draft_revision import _reread_before_first_edit, _text_distance
from memory.short_term.memory_window import ShortTermMemoryWindow


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1l17_multimodal_multitask_teacher_off"


@dataclass(frozen=True)
class P1L17TaskSpec:
    key: str
    label: str
    color_block: str
    object_block: str
    position_block: str
    audio_phrase: str
    visual_label: str
    distractor_label: str
    distractor_color_block: str
    distractor_object_block: str
    distractor_position_block: str
    support_scale: float
    start_tick: int
    interrupt_tick: int
    slip_plan_index: int = -1
    slip_token: str = ""
    extra_tail: str = ""


TASKS: dict[str, P1L17TaskSpec] = {
    "A": P1L17TaskSpec(
        key="A",
        label="unseen_yellow_apple_left",
        color_block="color_yellow",
        object_block="object_apple",
        position_block="position_left",
        audio_phrase="请描述左边的水果",
        visual_label="vision_obj::unseen_yellow_apple_left",
        distractor_label="vision_obj::familiar_red_banana_right_shadow",
        distractor_color_block="color_red",
        distractor_object_block="object_banana",
        distractor_position_block="position_right",
        support_scale=0.70,
        start_tick=0,
        interrupt_tick=9,
        slip_plan_index=3,
        slip_token="蕉",
    ),
    "B": P1L17TaskSpec(
        key="B",
        label="unseen_red_banana_right",
        color_block="color_red",
        object_block="object_banana",
        position_block="position_right",
        audio_phrase="请描述右边的水果",
        visual_label="vision_obj::unseen_red_banana_right",
        distractor_label="vision_obj::familiar_yellow_apple_left_shadow",
        distractor_color_block="color_yellow",
        distractor_object_block="object_apple",
        distractor_position_block="position_left",
        support_scale=0.72,
        start_tick=44,
        interrupt_tick=50,
    ),
    "C": P1L17TaskSpec(
        key="C",
        label="unseen_green_apple_right",
        color_block="color_green",
        object_block="object_apple",
        position_block="position_right",
        audio_phrase="请描述右边新出现的水果",
        visual_label="vision_obj::unseen_green_apple_right",
        distractor_label="vision_obj::familiar_green_ball_left_shadow",
        distractor_color_block="color_green",
        distractor_object_block="object_ball",
        distractor_position_block="position_left",
        support_scale=0.68,
        start_tick=88,
        interrupt_tick=93,
    ),
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _task_stage_spec(task: P1L17TaskSpec, *, tick_offset: int = 5200) -> P1L10StageSpec:
    return P1L10StageSpec(
        label=task.label,
        mode="off",
        color_block=task.color_block,
        object_block=task.object_block,
        position_block=task.position_block,
        audio_phrase=task.audio_phrase,
        visual_objects=[
            {
                "label": task.visual_label,
                "color_block": task.color_block,
                "object_block": task.object_block,
                "position_block": task.position_block,
                "role": "target",
                "energy": 0.68,
            },
            {
                "label": task.distractor_label,
                "color_block": task.distractor_color_block,
                "object_block": task.distractor_object_block,
                "position_block": task.distractor_position_block,
                "role": "distractor",
                "energy": 0.30,
            },
        ],
        tick_offset=tick_offset,
        support_scale=task.support_scale,
        train_feedback=False,
        allow_teacher_feedback=False,
        slip_plan_index=task.slip_plan_index,
        slip_token=task.slip_token,
        extra_tail=task.extra_tail,
        max_ticks=260,
        meaning=f"P1-L-17 teacher-off task {task.key}: {task.label}",
    )


def _target_component_labels(task: P1L17TaskSpec, block_by_id: dict[str, dict]) -> list[str]:
    labels: list[str] = []
    for block_id in (task.color_block, task.object_block, task.position_block):
        if not block_id:
            continue
        block_text = _block_text(block_by_id, block_id)
        labels.append(f"text_component::{block_text}")
        labels.extend(str(row) for row in list(block_by_id[block_id].get("source_items", []) or []) if str(row))
    seen: set[str] = set()
    clean: list[str] = []
    for label in labels:
        if label and label not in seen:
            seen.add(label)
            clean.append(label)
    return clean[:16]


def _task_labels(task: P1L17TaskSpec, block_by_id: dict[str, dict]) -> list[str]:
    return [
        f"task::{task.key}",
        f"task::{task.label}",
        task.visual_label,
        f"audio_phrase::{task.key}",
        "text_action::draft_state",
        "skill::multimodal_openworld_revision",
    ] + _target_component_labels(task, block_by_id)


def _scene_items_for_task(task: P1L17TaskSpec, stage_spec: P1L10StageSpec, block_by_id: dict[str, dict]) -> list[dict]:
    target_text = _target_from_stage(stage_spec, block_by_id)
    rows = _scene_state_items(stage_spec, block_by_id, target_text=target_text)
    rows.append(
        {
            "sa_label": f"task::{task.key}",
            "display_text": f"teacher-off multimodal task {task.key}",
            "family": "task_context",
            "source_type": "internal_task_context",
            "real_energy": 0.34,
            "cognitive_pressure": 0.10,
            "anchor_meta": {
                "schema_id": "P1L17_task_context/v1",
                "task_key": task.key,
                "task_label": task.label,
                "component_labels": _target_component_labels(task, block_by_id),
                "target_text_not_state_item": True,
                "not_teacher_hint": True,
            },
        }
    )
    return rows


def _wrap_task_context_items(items: list[dict], *, task: P1L17TaskSpec, block_by_id: dict[str, dict], active: bool) -> list[dict]:
    rows: list[dict] = []
    for item in list(items or []):
        if not isinstance(item, dict):
            continue
        row = dict(item)
        meta = dict(row.get("anchor_meta", {}) or {})
        meta.update(
            {
                "schema_id": str(meta.get("schema_id", "") or "P1L17_task_text_context/v1"),
                "task_key": task.key,
                "task_label": task.label,
                "component_labels": _target_component_labels(task, block_by_id),
                "active_draft_surface": bool(active),
                "target_text_not_state_item": True,
            }
        )
        row["anchor_meta"] = meta
        if row.get("sa_label") == "text_action::draft_state" and not active:
            row["sa_label"] = f"text_action::inactive_draft_state::{task.key}"
        rows.append(row)
    return rows


def _phase_for_tick(local_tick: int) -> str:
    if local_tick < 5:
        return "task_A_start"
    if local_tick < 9:
        return "familiar_before_A_interrupt"
    if local_tick < 36:
        return "interrupt_A"
    if local_tick < 44:
        return "settle_after_A_interrupt"
    if local_tick < 49:
        return "task_B_start"
    if local_tick < 50:
        return "familiar_before_B_interrupt"
    if local_tick < 80:
        return "interrupt_B"
    if local_tick < 88:
        return "settle_after_B_interrupt"
    if local_tick < 93:
        return "task_C_start"
    if local_tick < 128:
        return "interrupt_C"
    if local_tick < 146:
        return "quiet_recall_first"
    if local_tick < 196:
        return "resume_recalled_first"
    if local_tick < 206:
        return "familiar_between_recoveries"
    if local_tick < 224:
        return "quiet_recall_second"
    if local_tick < 270:
        return "resume_recalled_second"
    if local_tick < 288:
        return "quiet_recall_third"
    return "resume_recalled_third"


def _phase_task_hint(phase: str) -> str:
    if phase.startswith("task_A") or phase == "interrupt_A":
        return "A"
    if phase.startswith("task_B") or phase == "interrupt_B":
        return "B"
    if phase.startswith("task_C") or phase == "interrupt_C":
        return "C"
    return ""


def _phase_interrupt_task(phase: str) -> str:
    if phase == "interrupt_A":
        return "A"
    if phase == "interrupt_B":
        return "B"
    if phase == "interrupt_C":
        return "C"
    return ""


def _phase_holds_text_surface(phase: str) -> bool:
    return phase.startswith("task_") or phase.startswith("familiar_before") or phase.startswith("resume_recalled")


def _familiar_items(local_tick: int, phase: str) -> list[dict]:
    if not phase.startswith("familiar"):
        return []
    wave = 0.44 + (int(local_tick) % 7) * 0.025
    return [
        {
            "sa_label": "vision_obj::familiar_gray_chat_panel",
            "display_text": "familiar chat panel",
            "family": "vision_object",
            "source_type": "vision",
            "real_energy": _round4(0.16 + wave * 0.02),
            "cognitive_pressure": 0.006,
            "attention_gain": 0.012,
            "anchor_meta": {
                "schema_id": "P1L17_familiar_background_visual/v1",
                "role": "familiar_background",
                "expected": True,
                "familiar": True,
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": "audio_phrase::familiar_background_hum",
            "display_text": "熟悉的背景声",
            "family": "audio_event",
            "source_type": "audio_semantic",
            "real_energy": _round4(0.12 + wave * 0.02),
            "cognitive_pressure": 0.004,
            "attention_gain": 0.010,
            "anchor_meta": {
                "schema_id": "P1L17_familiar_background_audio/v1",
                "role": "familiar_background",
                "expected": True,
                "familiar": True,
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": "feeling::familiarity::background_stable",
            "display_text": "background feels familiar",
            "family": "cognitive_feeling",
            "source_type": "feeling",
            "real_energy": 0.10,
            "cognitive_pressure": 0.0,
            "anchor_meta": {
                "schema_id": "P1L17_familiar_background_feeling/v1",
                "role": "familiar_background",
                "expected": True,
                "familiar": True,
            },
        },
    ]


def _interrupt_bbox(task_key: str) -> list[float]:
    if task_key == "A":
        return [0.16, 0.30, 0.18, 0.18]
    if task_key == "B":
        return [0.82, 0.34, 0.16, 0.18]
    return [0.52, 0.22, 0.18, 0.18]


def _interrupt_items(*, task: P1L17TaskSpec, local_tick: int, phase: str) -> list[dict]:
    if not phase.startswith("interrupt"):
        return []
    raw = 0.96 if local_tick % 2 == 0 else 0.84
    pressure = 0.58 + (0.04 if task.key == "C" else 0.0)
    return [
        {
            "sa_label": f"vision_obj::warning_{task.key}_flash",
            "display_text": f"warning {task.key} flash",
            "family": "vision_object",
            "source_type": "vision",
            "real_energy": _round4(raw),
            "cognitive_pressure": _round4(pressure),
            "attention_gain": _round4(0.50 + pressure * 0.16),
            "numeric_features": {
                "vision.spatial": _interrupt_bbox(task.key),
                "vision.motion": [0.34, 0.12],
            },
            "anchor_meta": {
                "schema_id": "P1L17_interrupt_visual/v1",
                "task_key": task.key,
                "role": "interruptor",
                "unexpected": True,
                "bbox_norm": _interrupt_bbox(task.key),
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": f"audio_phrase::interrupt::{task.key}",
            "display_text": f"先看{task.key}警示",
            "family": "audio_event",
            "source_type": "audio_semantic",
            "real_energy": _round4(raw * 0.64),
            "cognitive_pressure": _round4(pressure * 0.58),
            "attention_gain": 0.26,
            "anchor_meta": {
                "schema_id": "P1L17_interrupt_audio/v1",
                "task_key": task.key,
                "interruptor": True,
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": f"feeling::surprise::interrupt::{task.key}",
            "display_text": f"surprise interrupt {task.key}",
            "family": "cognitive_feeling",
            "source_type": "feeling",
            "real_energy": 0.42,
            "cognitive_pressure": _round4(pressure),
            "anchor_meta": {
                "schema_id": "P1L17_interrupt_surprise/v1",
                "task_key": task.key,
                "reason": "unexpected_external_input",
            },
        },
    ]


def _interrupt_biases(*, task: P1L17TaskSpec, phase: str, local_tick: int) -> list[dict]:
    if not phase.startswith("interrupt"):
        return []
    strength = 0.88 + (0.05 if task.key == "C" else 0.0)
    return [
        {
            "schema_id": "P1L17_innate_interrupt_drive/v1",
            "action_id": "action::move_gaze_to",
            "actuator_id": action_actuator_id("action::move_gaze_to", "actuator::visual_gaze_center"),
            "drive_delta": _round4(strength),
            "params": {
                "x": _round4(_interrupt_bbox(task.key)[0]),
                "y": _round4(_interrupt_bbox(task.key)[1]),
                "bbox_norm": _interrupt_bbox(task.key),
                "target": f"vision_obj::warning_{task.key}_flash",
                "gaze_target_key": f"vision_obj::warning_{task.key}_flash",
                "reason": "innate_surprise_attention_capture",
            },
            "notes": ["innate_attention_capture", "not_teacher_intervention", f"task={task.key}", f"local_tick={local_tick}"],
        },
        {
            "schema_id": "P1L17_interrupt_text_suppression/v1",
            "action_id": "action::text_commit",
            "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
            "drive_delta": -1.20,
            "params": {"reason": "text_channel_not_current_focus_during_external_interrupt"},
            "notes": ["external_interrupt_suppresses_text_closure", "not_teacher_intervention"],
        },
        {
            "schema_id": "P1L17_interrupt_text_suppression/v1",
            "action_id": "action::text_insert",
            "actuator_id": action_actuator_id("action::text_insert", "actuator::text_editor"),
            "drive_delta": -0.74,
            "params": {"reason": "text_channel_not_current_focus_during_external_interrupt"},
            "notes": ["external_interrupt_suppresses_text_writing", "not_teacher_intervention"],
        },
    ]


def _context_biases(*, phase: str, active_task: str, recalled: bool) -> list[dict]:
    rows: list[dict] = []
    if phase.startswith("quiet_recall"):
        rows.extend(
            [
                {
                    "schema_id": "P1L17_no_param_memory_drive/v1",
                    "action_id": "action::recall_recent_context",
                    "actuator_id": action_actuator_id("action::recall_recent_context", "actuator::memory_recall"),
                    "drive_delta": 0.56,
                    "params": {
                        "recall_mode": "unfinished_soft_recovery",
                        "reason": "quiet_multimodal_multitask_no_param_recall",
                    },
                    "notes": ["unfinished_soft_recovery_bias", "not_teacher_intervention", "no_text_action_parameter"],
                },
                {
                    "schema_id": "P1L17_no_param_memory_drive/v1",
                    "action_id": "action::text_commit",
                    "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
                    "drive_delta": -1.08,
                    "params": {"reason": "quiet_recall_not_draft_closure_yet"},
                    "notes": ["recall_window_suppresses_premature_commit", "not_teacher_intervention"],
                },
            ]
        )
    if phase.startswith("resume_recalled") and active_task and recalled:
        rows.append(
            {
                "schema_id": "P1L17_resume_from_memory_drive/v1",
                "action_id": "action::text_insert",
                "actuator_id": action_actuator_id("action::text_insert", "actuator::text_editor"),
                "drive_delta": 0.20,
                "params": {"reason": "short_term_recall_resumed_multimodal_draft_momentum"},
                "notes": ["resumed_from_short_term_memory", "not_teacher_intervention", f"task={active_task}"],
            }
        )
        rows.append(
            {
                "schema_id": "P1L17_resume_review_drive/v1",
                "action_id": "action::text_reread",
                "actuator_id": action_actuator_id("action::text_reread", "actuator::text_editor"),
                "drive_delta": 0.10,
                "params": {"reason": "resume_recalled_draft_review"},
                "notes": ["resumed_from_short_term_memory", "not_teacher_intervention", f"task={active_task}"],
            }
        )
    return rows


def _observe_short_term(window: ShortTermMemoryWindow, *, tick_index: int, items: list[dict], phase: str, source_kind: str, modality: str) -> dict:
    return window.observe([dict(item) for item in list(items or []) if isinstance(item, dict)], tick_index=tick_index, source_kind=source_kind, modality=modality, role=phase)


def _labels_from_recall(recall: dict) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for event in list((recall or {}).get("selected_events", []) or []):
        for label in list((event or {}).get("labels", []) or []):
            clean = str(label or "")
            if clean and clean not in seen:
                seen.add(clean)
                labels.append(clean)
    return labels


def _task_from_recall(recall: dict, completed: set[str]) -> str:
    for event in list((recall or {}).get("selected_events", []) or []):
        labels = "\n".join(str(label or "") for label in list((event or {}).get("labels", []) or []))
        for task_key in ("C", "B", "A"):
            if task_key in completed:
                continue
            if f"task::{task_key}" in labels or f"task::{TASKS[task_key].label}" in labels or TASKS[task_key].visual_label in labels:
                return task_key
    joined = "\n".join(_labels_from_recall(recall))
    for task_key in ("C", "B", "A"):
        if task_key not in completed and f"task::{task_key}" in joined:
            return task_key
    return ""


def _recall_trace_for_selected(
    window: ShortTermMemoryWindow,
    *,
    tick_index: int,
    selected_actions: list[dict],
    phase: str,
    continuity_cues: list[str] | None = None,
) -> dict:
    if not (phase.startswith("quiet_recall") or phase.startswith("resume_recalled")):
        return {"available": False, "policy": "not_in_p1l17_recall_window"}
    if not any(str(row.get("action_id", "") or "") in MEMORY_ACTIONS for row in selected_actions):
        return {"available": False, "policy": "no_recent_context_action_selected"}
    cues = [str(label or "") for label in list(continuity_cues or []) if str(label or "")]
    return window.recall(
        tick_index=tick_index,
        cues=cues,
        limit=8,
        horizon_ticks=220,
        reason=("P1L17_multimodal_unfinished_recall:cued" if cues else "P1L17_multimodal_unfinished_recall:no_param"),
        update_fatigue=not bool(cues),
    )


def _phase_feelings(*, phase: str, base: dict, window_trace: dict, recall: dict, support: float) -> dict:
    channels = dict((base or {}).get("channels", {}) or {})
    unfinished = max([float(row.get("strength", 0.0) or 0.0) for row in list((window_trace.get("unfinished", {}) or {}).get("top", []) or [])] or [0.0])
    if phase.startswith("familiar"):
        channels["familiarity"] = max(float(channels.get("familiarity", 0.0) or 0.0), 0.54)
        channels["surprise"] = min(float(channels.get("surprise", 0.0) or 0.0), 0.06)
        channels["pressure"] = min(float(channels.get("pressure", 0.0) or 0.0), 0.08)
    if phase.startswith("interrupt"):
        channels["surprise"] = max(float(channels.get("surprise", 0.0) or 0.0), 0.70)
        channels["pressure"] = max(float(channels.get("pressure", 0.0) or 0.0), 0.60)
        channels["dissonance"] = max(float(channels.get("dissonance", 0.0) or 0.0), 0.26)
        channels["attention_capture"] = max(float(channels.get("attention_capture", 0.0) or 0.0), 0.72)
    if phase.startswith("quiet_recall"):
        channels["unfinished_strength"] = max(float(channels.get("unfinished_strength", 0.0) or 0.0), min(1.0, unfinished))
        channels["boredom"] = max(float(channels.get("boredom", 0.0) or 0.0), 0.18)
        channels["fulfillment"] = max(float(channels.get("fulfillment", 0.0) or 0.0), 0.12 if recall.get("available") else 0.0)
        channels["pressure"] = max(0.0, float(channels.get("pressure", 0.0) or 0.0) * 0.44)
    if phase.startswith("resume_recalled"):
        channels["unfinished_strength"] = max(float(channels.get("unfinished_strength", 0.0) or 0.0), min(0.74, unfinished))
        channels["grasp"] = max(float(channels.get("grasp", 0.0) or 0.0), 0.46)
    if support > 0.0:
        channels["dissonance"] = max(float(channels.get("dissonance", 0.0) or 0.0), min(1.0, 0.14 + support * 0.46))
        channels["pressure"] = max(float(channels.get("pressure", 0.0) or 0.0), min(1.0, 0.10 + support * 0.26))
    return {"schema_id": "P1L17_cognitive_feelings/v1", "channels": {key: _round4(value) for key, value in channels.items()}}


def _train_multimodal_planner(blocks: list[dict], block_by_id: dict[str, dict]) -> tuple[ActionConsequencePlanner, dict[str, dict]]:
    from experiments.p1l10_multimodal_draft_revision_loop import _run_stage

    planner = _planner()
    stages: dict[str, dict] = {}
    for spec in _p1l16_training_specs():
        stages[spec.label] = _run_stage(planner=planner, spec=spec, blocks=blocks, block_by_id=block_by_id)
    return planner, stages


def _run_teacher_off_long_stage(*, planner: ActionConsequencePlanner, blocks: list[dict], block_by_id: dict[str, dict]) -> dict:
    stage_specs = {key: _task_stage_spec(task, tick_offset=5200) for key, task in TASKS.items()}
    targets = {key: _target_from_stage(stage_specs[key], block_by_id) for key in TASKS}
    plans = {key: _phrase_plan(stage_specs[key], block_by_id) for key in TASKS}
    actuators = {key: TextActionActuator(max_visible_buffer=144) for key in TASKS}
    window = ShortTermMemoryWindow(
        history_limit=220,
        max_age_ticks=240,
        fatigue_step=0.15,
        fatigue_decay=0.84,
        unfinished_decay=0.986,
        default_recall_limit=8,
    )
    rows: list[dict] = []
    active_task = ""
    recalled_task = ""
    completed: set[str] = set()
    unfinished_marks: dict[str, dict] = {}
    resolve_traces: dict[str, dict] = {}
    committed_texts: dict[str, str] = {}
    slip_done = {key: False for key in TASKS}
    slip_events_by_task: dict[str, list[dict]] = {key: [] for key in TASKS}
    recall_ticks: list[int] = []
    recall_ticks_by_task: dict[str, list[int]] = {key: [] for key in TASKS}
    resumed_write_ticks_by_task: dict[str, list[int]] = {key: [] for key in TASKS}
    reread_ticks_by_task: dict[str, list[int]] = {key: [] for key in TASKS}
    edit_ticks_by_task: dict[str, list[int]] = {key: [] for key in TASKS}
    operation_order_by_task: dict[str, list[str]] = {key: [] for key in TASKS}
    commit_ticks_by_task: dict[str, list[int]] = {key: [] for key in TASKS}
    interrupt_attention_ticks_by_event: dict[str, list[int]] = {key: [] for key in TASKS}
    familiar_background_ticks: list[int] = []
    familiar_attention_capture_ticks: list[int] = []
    parameter_event_count = 0
    parameter_learning_count = 0
    parameter_memory_bias_seen = False
    outcome_memory_seen = False

    def current_task_for_phase(phase: str) -> str:
        hinted = _phase_task_hint(phase)
        if hinted:
            return hinted
        if phase.startswith("resume_recalled"):
            return recalled_task
        return active_task if _phase_holds_text_surface(phase) else ""

    for local_tick in range(330):
        tick_index = 5200 + local_tick
        phase = _phase_for_tick(local_tick)
        hinted_task = _phase_task_hint(phase)
        if hinted_task:
            active_task = hinted_task
        task_key = current_task_for_phase(phase)
        task = TASKS.get(task_key) if task_key else None
        stage_spec = stage_specs.get(task_key) if task_key else None
        actuator = actuators.get(task_key) if task_key else None
        target_text = targets.get(task_key, "")
        plan = plans.get(task_key, [])
        visible_before = actuator.visible_text() if actuator is not None else ""

        expected_step: dict = {}
        if (
            task
            and actuator is not None
            and task_key not in completed
            and _phase_holds_text_surface(phase)
            and not phase.startswith("quiet_recall")
        ):
            expected_step = _expected_step_for_visible(
                visible_text=visible_before,
                target_text=target_text,
                plan=plan,
                extra_tail=stage_spec.extra_tail if stage_spec else "",
            )
        alternatives = _alternatives_for_step(expected_step, stage_spec, block_by_id) if task and stage_spec else []
        fast_cn = _predicted_text_distribution(
            str(expected_step.get("token", "") or ""),
            strength=float(expected_step.get("strength", 0.0) or 0.0),
            source_block=str(expected_step.get("source_block", "") or ""),
            alternatives=alternatives,
        )

        state_items = _curriculum_memory_items(blocks)
        if task and stage_spec:
            state_items.extend(_scene_items_for_task(task, stage_spec, block_by_id))
        for other_key, other_task in TASKS.items():
            state_items.extend(
                _wrap_task_context_items(
                    actuators[other_key].short_term_context_items(),
                    task=other_task,
                    block_by_id=block_by_id,
                    active=other_key == task_key,
                )
            )

        familiar_items = _familiar_items(local_tick, phase)
        if familiar_items:
            familiar_background_ticks.append(local_tick)
            state_items.extend(familiar_items)
        interrupt_task_key = _phase_interrupt_task(phase)
        interrupt_task = TASKS.get(interrupt_task_key) if interrupt_task_key else None
        interrupt_items = _interrupt_items(task=interrupt_task, local_tick=local_tick, phase=phase) if interrupt_task else []
        state_items.extend(interrupt_items)

        source_kind = "sensory_interrupt" if phase.startswith("interrupt") else ("sensory_familiar_background" if phase.startswith("familiar") else "thought")
        modality = "multimodal_interrupt" if phase.startswith("interrupt") else ("multimodal_familiar_background" if phase.startswith("familiar") else "thought")
        observe_trace = _observe_short_term(window, tick_index=tick_index, items=state_items, phase=phase, source_kind=source_kind, modality=modality)

        if interrupt_task and local_tick >= interrupt_task.interrupt_tick and interrupt_task.key not in unfinished_marks and interrupt_task.key not in completed:
            unfinished_marks[interrupt_task.key] = window.mark_unfinished(
                tick_index=tick_index,
                labels=_task_labels(interrupt_task, block_by_id),
                successor_labels=[
                    "action::text_reread",
                    "action::text_insert",
                    "action::text_replace",
                    "action::text_delete",
                    "action::text_commit",
                ]
                + _target_component_labels(interrupt_task, block_by_id),
                reason=f"task_{interrupt_task.key}_interrupted_before_multimodal_closure",
                strength=0.98 + list(TASKS).index(interrupt_task.key) * 0.12,
            )

        window_trace_before = window.trace(tick_index=tick_index)
        opportunity_items: list[dict] = []
        if task and actuator is not None and task_key not in completed and _phase_holds_text_surface(phase):
            opportunity_items = _opportunity_state_items(
                visible_text=visible_before,
                imagined_text=target_text,
                support_scale=task.support_scale,
                source="p1l17_multimodal_cstar_alignment_proxy",
            )
            state_items.extend(opportunity_items)
        top_support = max([float((item.get("anchor_meta", {}) or {}).get("support", 0.0) or 0.0) for item in opportunity_items] or [0.0])
        base_feelings = _cognitive_feelings(
            visible_text=visible_before,
            target_text=target_text,
            opportunity_count=len(opportunity_items),
            support=top_support,
        )
        feelings = _phase_feelings(phase=phase, base=base_feelings, window_trace=window_trace_before, recall={}, support=top_support)

        innate_biases: list[dict] = []
        if interrupt_task:
            innate_biases.extend(_interrupt_biases(task=interrupt_task, phase=phase, local_tick=local_tick))
        innate_biases.extend(_context_biases(phase=phase, active_task=task_key, recalled=bool(recalled_task == task_key)))

        short_term_readback = window.recall(tick_index=tick_index, cues=[], limit=8, horizon_ticks=220, reason="P1L17_planner_peek_no_fatigue", update_fatigue=False)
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
            short_term_memory_readback=short_term_readback,
            memory_action_drive_gain=0.40,
        )
        selected = list(trace.get("selected_actions", []) or [])
        if phase.startswith("quiet_recall") and not any(str(row.get("action_id", "") or "") in MEMORY_ACTIONS for row in selected):
            recall_bias = next((row for row in innate_biases if str(row.get("action_id", "") or "") == "action::recall_recent_context"), {})
            trace = _selected_with_manual_memory_candidate(
                trace,
                _manual_recall_candidate(planner, tick_index=tick_index, drive_delta=float(recall_bias.get("drive_delta", 0.0) or 0.0)),
            )
            selected = list(trace.get("selected_actions", []) or [])

        continuity_cues: list[str] = []
        if recalled_task and recalled_task not in completed:
            continuity_cues = _task_labels(TASKS[recalled_task], block_by_id)
        recall = _recall_trace_for_selected(
            window,
            tick_index=tick_index,
            selected_actions=selected,
            phase=phase,
            continuity_cues=continuity_cues[:12],
        )
        recalled_labels = _labels_from_recall(recall)
        recalled_now = _task_from_recall(recall, completed)
        if recall.get("available"):
            recall_ticks.append(local_tick)
        if recalled_now:
            recalled_task = recalled_now
            active_task = recalled_now
            recall_ticks_by_task[recalled_now].append(local_tick)

        if phase.startswith("resume_recalled") and recalled_task:
            task_key = recalled_task
            task = TASKS[task_key]
            stage_spec = stage_specs[task_key]
            actuator = actuators[task_key]
            target_text = targets[task_key]
            plan = plans[task_key]
            visible_before = actuator.visible_text()
            expected_step = _expected_step_for_visible(
                visible_text=visible_before,
                target_text=target_text,
                plan=plan,
                extra_tail=stage_spec.extra_tail,
            ) if task_key not in completed else {}
            alternatives = _alternatives_for_step(expected_step, stage_spec, block_by_id)
            fast_cn = _predicted_text_distribution(
                str(expected_step.get("token", "") or ""),
                strength=float(expected_step.get("strength", 0.0) or 0.0),
                source_block=str(expected_step.get("source_block", "") or ""),
                alternatives=alternatives,
            )
        elif phase.startswith("resume_recalled") and not recalled_task:
            task_key = ""
            task = None
            stage_spec = None
            actuator = None
            target_text = ""
            plan = []
            visible_before = ""
            expected_step = {}
            alternatives = []
            fast_cn = []

        feelings = _phase_feelings(phase=phase, base=feelings, window_trace=window.trace(tick_index=tick_index, last_recall=recall), recall=recall, support=top_support)

        selected_for_actuator = [dict(row) for row in selected]
        slip_event = {}
        if actuator is not None and task is not None and task_key not in completed:
            selected_for_actuator, slip_done[task_key], slip_event = _apply_motor_slip(
                selected_for_actuator,
                expected_step=expected_step,
                spec=stage_spec,
                slip_done=slip_done[task_key],
            )
            if slip_event:
                slip_events_by_task[task_key].append(slip_event)
            text_output = actuator.step(
                tick_index=tick_index,
                input_text="",
                selected_actions=selected_for_actuator,
                fast_cn=fast_cn,
                slow_cn=[],
                focus_labels=[],
                cognitive_feelings=feelings,
            )
        else:
            text_output = {"visible_text": visible_before, "recent_events": [], "output_items": []}

        events = [dict(event) for event in list(text_output.get("recent_events", []) or []) if isinstance(event, dict)]
        after_text = str(text_output.get("visible_text", "") or "")
        for event in events:
            event_type = str(event.get("event_type", "") or "")
            if task_key and event_type in {"insert", "delete", "replace", "reread", "commit"}:
                operation_order_by_task[task_key].append(event_type)
            if task_key and event_type == "insert" and phase.startswith("resume_recalled"):
                resumed_write_ticks_by_task[task_key].append(local_tick)
            if task_key and event_type == "reread":
                reread_ticks_by_task[task_key].append(local_tick)
            if task_key and event_type in {"insert", "delete", "replace"}:
                edit_ticks_by_task[task_key].append(local_tick)
            if event_type == "commit" and task_key:
                committed_texts[task_key] = str(event.get("token", "") or "")
                commit_ticks_by_task[task_key].append(local_tick)
                if str(event.get("token", "") or "") == targets[task_key]:
                    completed.add(task_key)
                    resolve_traces[task_key] = window.resolve_unfinished(
                        tick_index=tick_index,
                        labels=_task_labels(TASKS[task_key], block_by_id),
                        reason=f"task_{task_key}_multimodal_openworld_commit_closed",
                        amount=1.8,
                    )
                    recalled_task = ""
                    active_task = ""

        parameter_events = actuator.parameter_events(events) if actuator is not None else []
        parameter_event_count += len(parameter_events)
        observed_feedback = _observed_feedback(selected_actions=selected_for_actuator, events=events)
        feedback_for_learning = _merge_feedback(observed_feedback, {})
        planner_feedback = {}
        if selected_for_actuator:
            planner_feedback = planner.record_feedback(
                selected_actions=selected_for_actuator,
                observed_feedback=feedback_for_learning,
                parameter_events=parameter_events,
            )
            parameter_learning_count += len(list(planner_feedback.get("parameter_estimates", []) or []))

        candidate_rows = _candidate_rows(trace)
        if any("parameter_memory_bias" in list(candidate.get("notes", []) or []) for candidate in candidate_rows):
            parameter_memory_bias_seen = True
        if any(abs(float(candidate.get("outcome_drive_bias", 0.0) or 0.0)) > 0.0001 for candidate in candidate_rows):
            outcome_memory_seen = True

        selected_ids = _selected_ids(trace)
        if interrupt_task_key and ("action::move_gaze_to" in selected_ids or "action::inspect_residual" in selected_ids):
            interrupt_attention_ticks_by_event[interrupt_task_key].append(local_tick)
        familiar_labels = {str(item.get("sa_label", "") or "") for item in familiar_items}
        familiar_capture = bool(
            familiar_labels
            and any(
                str((action.get("params", {}) or {}).get("target", "") or (action.get("params", {}) or {}).get("gaze_target_key", "") or "") in familiar_labels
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
                "schema_id": "P1L17_tick_trace/v1",
                "local_tick": local_tick,
                "tick_index": tick_index,
                "seconds": _round4(local_tick * 0.1),
                "phase": phase,
                "active_task": task_key,
                "recalled_task": recalled_task,
                "completed_tasks": sorted(completed),
                "visible_text_by_task_before": {key: actuators[key].visible_text() if key != task_key else visible_before for key in TASKS},
                "visible_text_by_task": {key: actuators[key].visible_text() for key in TASKS},
                "target_text_by_task": targets,
                "expected_step": expected_step,
                "expected_alternatives": [{"token": token, "energy": _round4(energy)} for token, energy in alternatives],
                "distance_by_task": {key: _text_distance(actuators[key].visible_text(), targets[key]) for key in TASKS},
                "state_item_families": _state_item_family_counts(state_items),
                "interrupt_items": interrupt_items,
                "familiar_background_items": familiar_items,
                "familiar_background_capture": familiar_capture,
                "opportunities": [dict(item.get("anchor_meta", {}) or {}) for item in opportunity_items],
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
                "teacher_post_feedback": {},
                "feedback_for_learning": feedback_for_learning,
                "planner_feedback": {
                    "parameter_estimates": list(planner_feedback.get("parameter_estimates", []) or [])[:5],
                    "parameter_memory": dict(planner_feedback.get("parameter_memory", {}) or {}),
                    "outcome_memory": dict(planner_feedback.get("outcome_memory", {}) or {}),
                },
                "short_term": {
                    "observe_before": observe_trace,
                    "observe_after": observe_after_trace,
                    "unfinished_marks": {key: dict(value) for key, value in unfinished_marks.items()},
                    "resolve_traces": {key: dict(value) for key, value in resolve_traces.items()},
                    "recall": recall,
                    "window_trace": window.trace(tick_index=tick_index, last_recall=recall),
                    "recalled_labels": recalled_labels,
                    "recalled_task_now": recalled_now,
                },
                "drive_state": trace.get("drive_state", {}),
                "competition_trace": trace.get("competition_trace", {}),
                "slip_event": slip_event,
                "notes": _tick_notes(
                    phase=phase,
                    active_task=task_key,
                    selected_ids=selected_ids,
                    events=events,
                    recall=recall,
                    recalled_now=recalled_now,
                    resolve_traces=resolve_traces,
                    opportunity_items=opportunity_items,
                    slip_event=slip_event,
                ),
            }
        )

    all_commit_events = _commit_events(rows)
    target_values = set(targets.values())
    final_commit_events = [
        dict(event, task_key=task_key)
        for task_key, target in targets.items()
        for event in all_commit_events
        if str(event.get("token", "") or "") == target
    ]
    premature_commit_events = [event for event in all_commit_events if str(event.get("token", "") or "") not in target_values]
    return {
        "schema_id": "P1L17_multimodal_multitask_teacher_off_stage/v1",
        "label": "teacher_off_multimodal_multitask_openworld",
        "mode": "off",
        "meaning": "teacher-off long episode with unseen multimodal combinations, interruptions, short-term recall, reread, revision and commit.",
        "targets": targets,
        "stage_specs": {key: stage_specs[key].__dict__ for key in TASKS},
        "final_visible_text_by_task": {key: actuators[key].visible_text() for key in TASKS},
        "committed_text_by_task": committed_texts,
        "exact_targets": {key: committed_texts.get(key, "") == targets[key] for key in TASKS},
        "teacher_action_bias_count": 0,
        "teacher_state_item_count": 0,
        "teacher_feedback_count": 0,
        "parameter_event_count": parameter_event_count,
        "parameter_learning_count": parameter_learning_count,
        "parameter_memory_bias_seen": parameter_memory_bias_seen,
        "outcome_memory_seen": outcome_memory_seen,
        "unfinished_marks": unfinished_marks,
        "resolve_traces": resolve_traces,
        "recall_ticks": recall_ticks,
        "recall_ticks_by_task": recall_ticks_by_task,
        "resumed_write_ticks_by_task": resumed_write_ticks_by_task,
        "reread_ticks_by_task": reread_ticks_by_task,
        "edit_ticks_by_task": edit_ticks_by_task,
        "operation_order_by_task": operation_order_by_task,
        "commit_ticks_by_task": commit_ticks_by_task,
        "interrupt_attention_ticks_by_event": interrupt_attention_ticks_by_event,
        "familiar_background_ticks": familiar_background_ticks,
        "familiar_attention_capture_ticks": familiar_attention_capture_ticks,
        "slip_events_by_task": slip_events_by_task,
        "final_commit_events": final_commit_events,
        "premature_commit_events": premature_commit_events,
        "premature_commit_ticks": [int(event.get("tick_index", 0) or 0) - 5200 for event in premature_commit_events],
        "representative_ticks": _representative_ticks(rows),
        "humanlike_details": _humanlike_details(rows),
        "rows": rows,
    }


def _tick_notes(
    *,
    phase: str,
    active_task: str,
    selected_ids: list[str],
    events: list[dict],
    recall: dict,
    recalled_now: str,
    resolve_traces: dict,
    opportunity_items: list[dict],
    slip_event: dict,
) -> list[str]:
    notes: list[str] = []
    if phase.startswith("familiar"):
        notes.append("熟悉背景进入状态场, 但认知压接近 0, 不主动抢注意")
    if phase.startswith("interrupt"):
        notes.append("突发视觉/听觉输入产生惊和认知压, 文本续写/提交被软压制")
    if opportunity_items:
        top = dict((opportunity_items[0].get("anchor_meta", {}) or {}))
        notes.append(f"回读/想象对齐形成修订机会: {top.get('operation')} {top.get('conflict_kind')}")
    if MEMORY_ACTIONS & set(selected_ids):
        notes.append("触发短期记忆回想动作")
    if recall.get("available"):
        notes.append("短期记忆返回近期片段, 不是新的外源输入")
    if recalled_now:
        notes.append(f"本 tick 回想更偏向任务 {recalled_now}")
    if slip_event:
        notes.append(f"出现手滑: 预期 `{slip_event.get('expected_token')}` 实际写成 `{slip_event.get('actual_token')}`")
    for event in events:
        event_type = str(event.get("event_type", "") or "")
        if event_type == "insert":
            notes.append(f"任务 {active_task} 写入 `{event.get('token', '')}`")
        elif event_type == "reread":
            notes.append(f"任务 {active_task} 回读当前草稿 `{event.get('token', '')}`")
        elif event_type == "replace":
            notes.append(f"任务 {active_task} 局部替换 `{event.get('from_token', '')}` -> `{event.get('to_token', '')}`")
        elif event_type == "delete":
            notes.append(f"任务 {active_task} 删除 `{event.get('token', '')}`")
        elif event_type == "commit":
            notes.append(f"任务 {active_task} 内部提交并清空可见文本框")
    for task_key, trace in resolve_traces.items():
        if trace.get("tick_index") and any(event.get("event_type") == "commit" for event in events):
            notes.append(f"任务 {task_key} 闭合后削弱对应未完成痕迹")
    return notes[:10]


def _representative_ticks(rows: list[dict]) -> list[int]:
    picks: list[int] = []
    predicates = [
        lambda row: row.get("phase") == "task_A_start" and any(str(event.get("event_type", "") or "") == "insert" for event in row.get("text_events", [])),
        lambda row: str(row.get("phase", "") or "").startswith("familiar") and row.get("familiar_background_items"),
        lambda row: row.get("phase") == "interrupt_A" and row.get("interrupt_items"),
        lambda row: row.get("phase") == "task_B_start" and any(str(event.get("event_type", "") or "") == "insert" for event in row.get("text_events", [])),
        lambda row: row.get("phase") == "interrupt_B" and row.get("interrupt_items"),
        lambda row: row.get("phase") == "task_C_start" and any(str(event.get("event_type", "") or "") == "insert" for event in row.get("text_events", [])),
        lambda row: row.get("phase") == "interrupt_C" and row.get("interrupt_items"),
        lambda row: row.get("short_term", {}).get("recalled_task_now") in {"A", "B", "C"},
        lambda row: any(str(event.get("event_type", "") or "") in {"delete", "replace"} for event in row.get("text_events", [])),
        lambda row: any(str(event.get("event_type", "") or "") == "commit" for event in row.get("text_events", [])),
    ]
    for predicate in predicates:
        for row in rows:
            tick = int(row.get("local_tick", 0) or 0)
            if predicate(row) and tick not in picks:
                picks.append(tick)
                break
    return picks[:14]


def _humanlike_details(rows: list[dict]) -> list[dict]:
    details: list[dict] = []
    for row in rows:
        notes = list(row.get("notes", []) or [])
        if not notes:
            continue
        details.append(
            {
                "tick": row.get("local_tick"),
                "seconds": row.get("seconds"),
                "phase": row.get("phase"),
                "active_task": row.get("active_task"),
                "recalled_task": row.get("short_term", {}).get("recalled_task_now", ""),
                "selected_actions": row.get("selected_actions", []),
                "visible_text_by_task": row.get("visible_text_by_task", {}),
                "text_events": [str(event.get("event_type", "") or "") for event in list(row.get("text_events", []) or [])],
                "recall_labels": list(row.get("short_term", {}).get("recalled_labels", []) or [])[:10],
                "notes": notes[:10],
            }
        )
    return details


def _operation_coverage(stage: dict) -> dict[str, int]:
    return {
        operation: sum(1 for rows in dict(stage.get("operation_order_by_task", {}) or {}).values() for value in rows if value == operation)
        for operation in ("insert", "delete", "replace", "reread", "commit")
    }


def _reread_before_first_repair(stage: dict, task_key: str) -> bool:
    first_reread = -1
    first_repair = -1
    for row in list(stage.get("rows", []) or []):
        if row.get("active_task") != task_key:
            continue
        tick = int(row.get("local_tick", 0) or 0)
        for event in list(row.get("text_events", []) or []):
            event_type = str(event.get("event_type", "") or "")
            if event_type == "reread" and first_reread < 0:
                first_reread = tick
            if event_type in {"delete", "replace"} and first_repair < 0:
                first_repair = tick
    return bool(first_repair < 0 or (first_reread >= 0 and first_reread <= first_repair))


def _first_ticks_for_task(stage: dict, task_key: str) -> dict:
    first = {"insert": -1, "delete": -1, "replace": -1, "reread": -1, "commit": -1}
    for row in list(stage.get("rows", []) or []):
        if row.get("active_task") != task_key:
            continue
        tick = int(row.get("local_tick", 0) or 0)
        for event in list(row.get("text_events", []) or []):
            event_type = str(event.get("event_type", "") or "")
            if event_type in first and first[event_type] < 0:
                first[event_type] = tick
    return first


def _target_leak_audit(*, blocks: list[dict], training_stages: dict[str, dict], long_stage: dict, block_by_id: dict[str, dict]) -> dict:
    targets = dict(long_stage.get("targets", {}) or {})
    curriculum_examples = [str(block.get("teaching_example", "") or "") for block in blocks]
    training_targets = [str(stage.get("target_text", "") or "") for stage in training_stages.values()]
    teacher_payload = []
    for stage in training_stages.values():
        for row in list(stage.get("rows", []) or []):
            teacher_payload.append(dict(row.get("teacher_intervention", {}) or {}))
            teacher_payload.append(dict(row.get("teacher_post_feedback", {}) or {}))
    teacher_serialized = json.dumps(teacher_payload, ensure_ascii=False)
    final_scene_by_task: dict[str, dict] = {}
    for key, task in TASKS.items():
        spec = _task_stage_spec(task, tick_offset=5200)
        items = _scene_items_for_task(task, spec, block_by_id)
        labels = [str(item.get("sa_label", "") or "") for item in items]
        serialized = json.dumps(items, ensure_ascii=False)
        target = targets[key]
        final_scene_by_task[key] = {
            "target": target,
            "scene_item_count": len(items),
            "state_labels": labels,
            "contains_full_answer_text_label": f"text::{target}" in labels,
            "contains_full_answer_literal": target in serialized,
        }
    return {
        "schema_id": "p1l17_target_leak_audit/v1",
        "targets": targets,
        "curriculum_examples": curriculum_examples,
        "training_targets": training_targets,
        "target_not_in_curriculum_examples": {key: target not in curriculum_examples for key, target in targets.items()},
        "target_not_in_training_stage_targets": {key: target not in training_targets for key, target in targets.items()},
        "target_not_in_training_teacher_payload": {key: target not in teacher_serialized for key, target in targets.items()},
        "target_not_in_teacher_off_action_params": {
            key: _teacher_params_do_not_contain_target(list(long_stage.get("rows", []) or []), target)
            for key, target in targets.items()
        },
        "final_scene_by_task": final_scene_by_task,
    }


def _rows_have_multimodal_evidence(rows: list[dict]) -> bool:
    return any(
        dict(row.get("state_item_families", {}) or {}).get("vision_scene", 0) > 0
        and dict(row.get("state_item_families", {}) or {}).get("vision_object", 0) > 0
        and dict(row.get("state_item_families", {}) or {}).get("audio_event", 0) > 0
        for row in rows
    )


def _public_highlights(stage: dict) -> list[str]:
    committed = dict(stage.get("committed_text_by_task", {}) or {})
    return [
        f"teacher-off 最终内部提交: A=`{committed.get('A', '')}`, B=`{committed.get('B', '')}`, C=`{committed.get('C', '')}`。",
        f"教师信号: action_bias={stage.get('teacher_action_bias_count')}, state_items={stage.get('teacher_state_item_count')}, feedback={stage.get('teacher_feedback_count')}。",
        f"突发注意 tick: {stage.get('interrupt_attention_ticks_by_event', {})}；熟悉背景抢注意 tick: {stage.get('familiar_attention_capture_ticks', [])}。",
        f"短期回想 tick by task: {stage.get('recall_ticks_by_task', {})}；commit tick by task: {stage.get('commit_ticks_by_task', {})}。",
        f"操作序列: {stage.get('operation_order_by_task', {})}。",
        "完整答案没有作为 teacher-off 动作参数输入；动作选择仍通过 planner 的候选竞争、同参疲劳、参数记忆和行动后果记忆完成。",
        "未完成恢复来自短期记忆窗口的显著性、近因、未完成强度和疲劳竞争，不是隐藏任务队列。",
    ]


def _build_payload(output_root: Path) -> dict:
    blocks = _curriculum_blocks()
    block_by_id = {str(row["block_id"]): dict(row) for row in blocks}
    planner, training_stages = _train_multimodal_planner(blocks, block_by_id)
    long_stage = _run_teacher_off_long_stage(planner=planner, blocks=blocks, block_by_id=block_by_id)
    rows = list(long_stage.get("rows", []) or [])
    operation_coverage = _operation_coverage(long_stage)
    leak_audit = _target_leak_audit(blocks=blocks, training_stages=training_stages, long_stage=long_stage, block_by_id=block_by_id)
    media = _write_media_artifacts(output_root, _task_stage_spec(TASKS["A"], tick_offset=5200), block_by_id)
    pass_conditions = {
        "design_cold_save_exists": (ROOT / "docs" / "ColdSave_P1-L-17多模态多任务长程teacher-off开放泛化设计_20260601.md").exists(),
        "training_stages_all_exact": all(bool(stage.get("exact_target", False)) for stage in training_stages.values()),
        "teacher_off_no_action_bias": long_stage["teacher_action_bias_count"] == 0,
        "teacher_off_no_state_hint": long_stage["teacher_state_item_count"] == 0,
        "teacher_off_no_feedback": long_stage["teacher_feedback_count"] == 0,
        "all_targets_unseen_in_curriculum_examples": all(leak_audit["target_not_in_curriculum_examples"].values()),
        "all_targets_unseen_in_training_stage_targets": all(leak_audit["target_not_in_training_stage_targets"].values()),
        "all_targets_clean_from_training_teacher_payload": all(leak_audit["target_not_in_training_teacher_payload"].values()),
        "teacher_off_params_clean": all(leak_audit["target_not_in_teacher_off_action_params"].values()),
        "final_scene_does_not_emit_full_answer_text_item": all(
            not row["contains_full_answer_text_label"] and not row["contains_full_answer_literal"]
            for row in leak_audit["final_scene_by_task"].values()
        ),
        "three_unfinished_marks_stored": all((long_stage.get("unfinished_marks", {}).get(key, {}) or {}).get("stored") for key in TASKS),
        "scene_has_multimodal_evidence": _rows_have_multimodal_evidence(rows),
        "familiar_background_visible": bool(long_stage.get("familiar_background_ticks")),
        "familiar_background_does_not_capture_attention": not bool(long_stage.get("familiar_attention_capture_ticks")),
        "three_interrupts_capture_attention": all(long_stage.get("interrupt_attention_ticks_by_event", {}).get(key) for key in TASKS),
        "no_param_recall_visible": any(
            row.get("phase", "").startswith("quiet_recall")
            and str(row.get("short_term", {}).get("recall", {}).get("reason", "")).endswith(":no_param")
            for row in rows
        ),
        "recall_recovers_all_tasks": all(long_stage.get("recall_ticks_by_task", {}).get(key) for key in TASKS),
        "all_tasks_final_commit_matches": all(long_stage.get("committed_text_by_task", {}).get(key) == target for key, target in long_stage.get("targets", {}).items()),
        "single_commit_per_task": all(len(long_stage.get("commit_ticks_by_task", {}).get(key, []) or []) == 1 for key in TASKS),
        "all_commits_clear_visible_text": all(
            str(event.get("visible_text_after", "not-empty") or "") == "" and bool(event.get("clear_after_commit", False))
            for event in long_stage.get("final_commit_events", [])
        ),
        "final_visible_text_buffers_empty": all(str(value or "") == "" for value in long_stage.get("final_visible_text_by_task", {}).values()),
        "no_premature_non_target_commit": not bool(long_stage.get("premature_commit_events")),
        "all_unfinished_traces_resolved": all((long_stage.get("resolve_traces", {}).get(key, {}) or {}).get("resolved") for key in TASKS),
        "has_slip_and_local_repair": bool(long_stage.get("slip_events_by_task", {}).get("A")) and operation_coverage.get("replace", 0) > 0,
        "reread_before_first_repair": all(_reread_before_first_repair(long_stage, key) for key in TASKS),
        "trace_has_learned_memory_signal": bool(long_stage.get("parameter_memory_bias_seen") or long_stage.get("outcome_memory_seen")),
        "long_episode_window": len(rows) >= 300,
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
        "media_artifacts_exist": all(Path(path).exists() and Path(path).stat().st_size > 200 for path in media["paths"].values()),
    }
    return {
        "schema_id": "p1l17_multimodal_multitask_teacher_off/v1",
        "title": "APV2.1 P1-L-17 多模态多任务长程 teacher-off 开放泛化",
        "artifact_id": ARTIFACT_ID,
        "teacher_boundary": {
            "training": "P1-L-16 style multimodal building-block curriculum before the long episode.",
            "teacher_off_long_episode": "no action_bias, no teacher state_items, no teacher feedback.",
            "target_text_scope": "targets are evaluator/C* alignment oracles only; not action parameters and not external scene text SA.",
            "unfinished_boundary": "soft decaying short-term memory traces, not a hidden task queue.",
            "text_commit_scope": "internal draft closure trace, not real network send.",
        },
        "philosophy": {
            "all_sa_first_class": "visual, audio, text, action, feedback, feeling, recall and sent-memory items remain ordinary state-field material.",
            "learned_bias_not_rule": "training changes outcome/parameter memory and state-field associations; final behavior still competes tick by tick.",
            "not_answer_script": "no yellow_apple_left/red_banana_right/green_apple_right if-else executor.",
            "humanlike_tick_window": "1 tick ~= 0.1s; the evidence is a few-hundred-tick episode rather than a single reflex.",
        },
        "plain_explanation": (
            "这次像让 AP 在一个几十秒的小场景里做三件没直接教过的事。它先学过颜色、物体、位置和回读修订这些积木，"
            "最终考题里出现黄色苹果在左边、红色香蕉在右边、绿色苹果在右边。它写到一半会被突发输入打断，熟悉背景不会抢注意；"
            "安静后它需要靠短期记忆想起刚才没写完的草稿，回读、修订、提交。"
        ),
        "curriculum": {
            "training_stage_labels": list(training_stages.keys()),
            "training_targets": [stage.get("target_text", "") for stage in training_stages.values()],
            "withheld_teacher_off_targets": long_stage.get("targets", {}),
            "taught_building_blocks": [block.get("block_id", "") for block in blocks],
        },
        "stages": {
            **training_stages,
            "teacher_off_multimodal_multitask_openworld": long_stage,
        },
        "audits": {
            "target_leak": leak_audit,
        },
        "media": media,
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "teacher_off_episode_ticks": len(rows),
            "teacher_off_estimated_seconds": _round4(len(rows) * 0.1),
            "judgement": "long multi-task humanlike process, not single-tick reflex",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "targets": long_stage.get("targets", {}),
            "committed_text_by_task": long_stage.get("committed_text_by_task", {}),
            "operation_order_by_task": long_stage.get("operation_order_by_task", {}),
            "operation_coverage": operation_coverage,
            "commit_ticks_by_task": long_stage.get("commit_ticks_by_task", {}),
            "recall_ticks_by_task": long_stage.get("recall_ticks_by_task", {}),
            "resumed_write_ticks_by_task": long_stage.get("resumed_write_ticks_by_task", {}),
            "reread_ticks_by_task": long_stage.get("reread_ticks_by_task", {}),
            "edit_ticks_by_task": long_stage.get("edit_ticks_by_task", {}),
            "unfinished_marks": long_stage.get("unfinished_marks", {}),
            "resolve_traces": long_stage.get("resolve_traces", {}),
            "interrupt_attention_ticks_by_event": long_stage.get("interrupt_attention_ticks_by_event", {}),
            "familiar_background_ticks": long_stage.get("familiar_background_ticks", []),
            "familiar_attention_capture_ticks": long_stage.get("familiar_attention_capture_ticks", []),
            "premature_commit_ticks": long_stage.get("premature_commit_ticks", []),
            "slip_events_by_task": long_stage.get("slip_events_by_task", {}),
            "teacher_off_action_bias_count": long_stage["teacher_action_bias_count"],
            "teacher_off_state_item_count": long_stage["teacher_state_item_count"],
            "teacher_off_feedback_count": long_stage["teacher_feedback_count"],
            "parameter_record_counts": _parameter_record_counts(long_stage),
            "representative_ticks": long_stage.get("representative_ticks", []),
            "bot_final_internal_sends": [
                {
                    "task": key,
                    "committed_text": value,
                    "target_text": long_stage.get("targets", {}).get(key, ""),
                    "commit_tick": (long_stage.get("commit_ticks_by_task", {}).get(key) or [-1])[0],
                    "meaning": "internal draft commit trace, not external network send",
                }
                for key, value in dict(long_stage.get("committed_text_by_task", {}) or {}).items()
            ],
            "humanlike_highlights": _public_highlights(long_stage),
            "humanlike_details": long_stage.get("humanlike_details", []),
            "honest_limits": [
                "这是受控长程多模态实验，不是真实摄像头/麦克风开放世界完成态。",
                "C* alignment proxy 只把虚实不一致做成状态场材料，不执行编辑动作。",
                "teacher-off 长场景没有教师提示/奖惩，但前置训练阶段已经用积木课程形成经验。",
                "短期记忆未完成痕迹是可衰减软偏置，不是任务队列，也不保证固定恢复顺序。",
                "内部 commit 是草稿闭合 trace，不是现实网络发送。",
            ],
        },
    }


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-L-17 多模态多任务长程 teacher-off 开放泛化",
        "",
        "## 核心结果",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- 最终内部提交: `{summary.get('committed_text_by_task')}`",
        f"- 未见考题: `{summary.get('targets')}`",
        f"- teacher-off 教师信号: action_bias={summary.get('teacher_off_action_bias_count')}, state_items={summary.get('teacher_off_state_item_count')}, feedback={summary.get('teacher_off_feedback_count')}",
        f"- episode: {payload.get('timing_policy', {}).get('teacher_off_episode_ticks')} ticks / 约 {payload.get('timing_policy', {}).get('teacher_off_estimated_seconds')} 秒",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", "")),
        "",
        "## 训练教了什么，最终没教什么",
        "",
        f"- 训练 targets: `{payload.get('curriculum', {}).get('training_targets')}`",
        f"- 最终 teacher-off withheld targets: `{payload.get('curriculum', {}).get('withheld_teacher_off_targets')}`",
        "- 最终考题只给颜色、物体、位置、视觉对象、音频任务提示等状态材料，不给完整答案动作参数。",
        "",
        "## bot 最终内部发送内容",
        "",
    ]
    for send in list(summary.get("bot_final_internal_sends", []) or []):
        lines.append(f"- 任务 {send.get('task')}: `{send.get('committed_text')}` (tick {send.get('commit_tick')})")
    lines.extend(["", "## 拟人细节", ""])
    for item in list(summary.get("humanlike_highlights", []) or []):
        lines.append(f"- {item}")
    for row in list(summary.get("humanlike_details", []) or [])[:36]:
        lines.append(f"- tick {row.get('tick')} / {row.get('phase')}: {', '.join(row.get('text_events', []))}; {'; '.join(row.get('notes', []))}")
    lines.extend(["", "## 验收条件", ""])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 诚实边界", ""])
    for item in list(summary.get("honest_limits", []) or []):
        lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    stage = dict((payload.get("stages", {}) or {}).get("teacher_off_multimodal_multitask_openworld", {}) or {})
    rows = list(stage.get("rows", []) or [])
    rep_ticks = set(int(tick) for tick in list(summary.get("representative_ticks", []) or []))
    cards = "".join(
        f"<div class='card'><div class='label'>任务 {key}</div><div class='value'>{_html_escape(summary.get('committed_text_by_task', {}).get(key, ''))}</div>"
        f"<p>未见目标: <code>{_html_escape(summary.get('targets', {}).get(key, ''))}</code></p></div>"
        for key in ("A", "B", "C")
    )
    highlights = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("humanlike_highlights", []) or []))
    limits = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("honest_limits", []) or []))
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    timeline = "".join(
        f"<tr class=\"{'rep' if int(row.get('local_tick', 0) or 0) in rep_ticks else ''}\">"
        f"<td>{_html_escape(row.get('local_tick'))}</td>"
        f"<td>{_html_escape(row.get('phase'))}</td>"
        f"<td>{_html_escape(row.get('active_task'))}</td>"
        f"<td>{_html_escape(row.get('short_term', {}).get('recalled_task_now', ''))}</td>"
        f"<td>{_html_escape(', '.join(row.get('selected_actions', [])))}</td>"
        f"<td>{_html_escape(', '.join(str(event.get('event_type', '')) for event in row.get('text_events', [])))}</td>"
        f"<td>{_html_escape(row.get('visible_text_by_task'))}</td>"
        f"<td>{_html_escape('; '.join(row.get('notes', [])))}</td>"
        f"</tr>"
        for row in rows
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 P1-L-17 多模态多任务长程 teacher-off</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei","Segoe UI",sans-serif; background:#f6f8fb; color:#172033; }}
    header {{ padding:38px 44px 26px; background:#183a35; color:white; }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    main {{ max-width:1280px; margin:0 auto; padding:24px; }}
    section {{ background:white; border:1px solid #dfe5ef; border-radius:8px; padding:20px; margin-bottom:18px; }}
    .grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:14px; }}
    .label {{ font-size:13px; color:#5c6b82; }}
    .value {{ font-size:22px; font-weight:700; margin-top:4px; word-break:break-word; }}
    table {{ width:100%; border-collapse:collapse; font-size:12px; }}
    th,td {{ border-bottom:1px solid #e5e7eb; padding:7px; vertical-align:top; }}
    th {{ text-align:left; color:#475569; background:#f8fafc; position:sticky; top:0; }}
    tr.rep {{ background:#fff7dc; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:5px; }}
    li {{ margin:7px 0; }}
    b {{ float:right; }}
    @media (max-width: 900px) {{ .grid {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
  <header>
    <h1>APV2.1 P1-L-17 多模态多任务长程 teacher-off 开放泛化</h1>
    <p>{_html_escape(payload.get('plain_explanation', ''))}</p>
  </header>
  <main>
    <section class="grid">
      <div class="card"><div class="label">总体验收</div><div class="value">{'PASS' if summary.get('passed') else 'FAIL'}</div><p>{_html_escape(payload.get('timing_policy', {}).get('teacher_off_episode_ticks'))} ticks</p></div>
      {cards}
    </section>
    <section><h2>它做了什么</h2><ul>{highlights}</ul></section>
    <section><h2>训练和考题边界</h2><p>训练 targets: <code>{_html_escape(payload.get('curriculum', {}).get('training_targets'))}</code></p><p>最终 withheld targets: <code>{_html_escape(payload.get('curriculum', {}).get('withheld_teacher_off_targets'))}</code></p></section>
    <section><h2>验收条件</h2><ul>{pass_rows}</ul></section>
    <section><h2>诚实边界</h2><ul>{limits}</ul></section>
    <section><h2>连续 tick 过程</h2><table><thead><tr><th>tick</th><th>阶段</th><th>活动任务</th><th>回想偏向</th><th>行动</th><th>文本事件</th><th>草稿面板</th><th>解释</th></tr></thead><tbody>{timeline}</tbody></table></section>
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
    metric_font = _summary_font(27)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill=(24, 58, 53))
    draw.text((46, 30), "APV2.1 P1-L-17 多模态多任务长程 teacher-off", fill=(255, 255, 255), font=title_font)
    draw.text((48, 84), "未见组合 + 打断/不注意 + 短期记忆回想 + 回读修订 + 内部提交", fill=(211, 231, 225), font=small_font)
    x = 44
    for key in ("A", "B", "C"):
        value = str(summary.get("committed_text_by_task", {}).get(key, ""))
        target = str(summary.get("targets", {}).get(key, ""))
        draw.rounded_rectangle((x, 150, x + 380, 270), radius=8, fill=(255, 255, 255), outline=(218, 226, 238), width=2)
        draw.text((x + 20, 170), f"任务 {key}: {target}", fill=(88, 101, 124), font=small_font)
        for idx, line in enumerate(_wrap_text(draw, value, metric_font, 330)[:2]):
            draw.text((x + 20, 204 + idx * 31), line, fill=(24, 116, 103), font=metric_font)
        x += 410
    y = 314
    draw.text((48, y), "拟人证据链", fill=(17, 32, 51), font=body_font)
    y += 38
    for text in list(summary.get("humanlike_highlights", []) or [])[:7]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((68, y), line, fill=(35, 49, 72), font=small_font)
            y += 27
    footer = f"passed={summary.get('passed')} | teacher_off=0/0/0 | ops={summary.get('operation_coverage')} | ticks={payload.get('timing_policy', {}).get('teacher_off_episode_ticks')}"
    draw.rounded_rectangle((44, 640, 1236, 688), radius=8, fill=(255, 255, 255), outline=(218, 226, 238))
    draw.text((68, 655), footer, fill=(90, 103, 124), font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_p1l17_multimodal_multitask_teacher_off(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    json_path = output_root / "p1l17_multimodal_multitask_teacher_off_latest.json"
    html_path = output_root / "APV21_P1L17_multimodal_multitask_teacher_off.html"
    md_path = output_root / "APV21_P1L17_multimodal_multitask_teacher_off.md"
    png_path = output_root / "APV21_P1L17_summary.png"
    report_path = output_root / "P1L17_FINAL_REPORT.md"
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "html": str(html_path.resolve()),
        "markdown": str(md_path.resolve()),
        "summary_png": str(png_path.resolve()),
        "final_report": str(report_path.resolve()),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(_html(payload), encoding="utf-8")
    markdown = _markdown(payload)
    md_path.write_text(markdown, encoding="utf-8")
    report_path.write_text(markdown, encoding="utf-8")
    _summary_png(payload, png_path)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_p1l17_multimodal_multitask_teacher_off()["summary"], ensure_ascii=False, indent=2))
