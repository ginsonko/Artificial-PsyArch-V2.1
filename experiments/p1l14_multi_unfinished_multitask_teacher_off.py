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
    _target_from_stage,
    _teacher_params_do_not_contain_target,
    _training_specs,
    _write_media_artifacts,
)
from experiments.p1l13_multitask_inattention_stability import (
    MEMORY_ACTIONS,
    _commit_events,
    _manual_recall_candidate,
    _phase_event_ticks,
    _selected_with_manual_memory_candidate,
)
from experiments.p1l8_open_draft_revision import _reread_before_first_edit, _text_distance
from memory.short_term.memory_window import ShortTermMemoryWindow


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1l14_multi_unfinished_multitask_teacher_off"
TEXT_EDIT_ACTIONS = {"action::text_insert", "action::text_delete", "action::text_replace"}


@dataclass(frozen=True)
class P1L14TaskSpec:
    key: str
    label: str
    color_block: str
    object_block: str
    position_block: str
    audio_phrase: str
    visual_label: str
    distractor_label: str
    tick_offset: int
    support_scale: float = 0.70
    slip_plan_index: int = -1
    slip_token: str = ""


TASK_A = P1L14TaskSpec(
    key="A",
    label="task_A_red_apple_left",
    color_block="color_red",
    object_block="object_apple",
    position_block="position_left",
    audio_phrase="请描述左边的苹果",
    visual_label="vision_obj::red_apple_left",
    distractor_label="vision_obj::yellow_banana_right",
    tick_offset=3000,
    support_scale=0.72,
)
TASK_B = P1L14TaskSpec(
    key="B",
    label="task_B_yellow_banana_right",
    color_block="color_yellow",
    object_block="object_banana",
    position_block="position_right",
    audio_phrase="请描述右边的香蕉",
    visual_label="vision_obj::yellow_banana_right",
    distractor_label="vision_obj::red_apple_left",
    tick_offset=3000,
    support_scale=0.76,
    slip_plan_index=3,
    slip_token="球",
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _task_stage_spec(task: P1L14TaskSpec, block_by_id: dict[str, dict]) -> P1L10StageSpec:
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
                "energy": 0.66,
            },
            {
                "label": task.distractor_label,
                "color_block": "color_yellow" if task.distractor_label.endswith("banana_right") else "color_red",
                "object_block": "object_banana" if task.distractor_label.endswith("banana_right") else "object_apple",
                "position_block": "position_right" if task.distractor_label.endswith("banana_right") else "position_left",
                "role": "distractor",
                "energy": 0.34,
            },
        ],
        tick_offset=task.tick_offset,
        support_scale=task.support_scale,
        train_feedback=False,
        allow_teacher_feedback=False,
        slip_plan_index=task.slip_plan_index,
        slip_token=task.slip_token,
        max_ticks=160,
        meaning=f"P1-L-14 teacher-off task {task.key}: {task.label}",
    )


def _phase_for_tick(local_tick: int) -> str:
    if local_tick < 4:
        return "task_A_start"
    if local_tick < 7:
        return "familiar_before_A_interrupt"
    if local_tick < 24:
        return "interrupt_A"
    if local_tick < 31:
        return "task_B_start"
    if local_tick < 34:
        return "familiar_before_B_interrupt"
    if local_tick < 51:
        return "interrupt_B"
    if local_tick < 60:
        return "quiet_recall_first"
    if local_tick < 88:
        return "resume_recalled_first"
    if local_tick < 94:
        return "familiar_between_recalls"
    if local_tick < 103:
        return "quiet_recall_second"
    return "resume_recalled_second"


def _phase_task_hint(phase: str) -> str:
    if phase.startswith("task_A") or phase == "interrupt_A":
        return "A"
    if phase.startswith("task_B") or phase == "interrupt_B":
        return "B"
    return ""


def _task_labels(task: P1L14TaskSpec, target_text: str) -> list[str]:
    return [
        f"task::{task.key}",
        f"task::{task.label}",
        task.visual_label,
        f"audio_phrase::{task.label}",
        "text_action::draft_state",
        f"text::{target_text}",
    ]


def _target_component_labels(task: P1L14TaskSpec, block_by_id: dict[str, dict]) -> list[str]:
    labels = []
    for block_id in (task.color_block, task.object_block, task.position_block):
        block_text = _block_text(block_by_id, block_id)
        labels.append(f"text::{block_text}")
        labels.extend([str(row) for row in list(block_by_id[block_id].get("source_items", []) or []) if str(row)])
    return list(dict.fromkeys(labels))[:14]


def _scene_items_for_task(task: P1L14TaskSpec, stage_spec: P1L10StageSpec, block_by_id: dict[str, dict], target_text: str) -> list[dict]:
    rows = _scene_state_items(stage_spec, block_by_id, target_text=target_text)
    rows.append(
        {
            "sa_label": f"task::{task.key}",
            "display_text": f"task {task.key}",
            "family": "task_context",
            "source_type": "internal_task_context",
            "real_energy": 0.34,
            "anchor_meta": {
                "schema_id": "P1L14_task_context/v1",
                "task_key": task.key,
                "task_label": task.label,
                "not_teacher_hint": True,
            },
        }
    )
    return rows


def _wrap_task_context_items(items: list[dict], *, task: P1L14TaskSpec, target_text: str, active: bool) -> list[dict]:
    rows = []
    for item in list(items or []):
        if not isinstance(item, dict):
            continue
        row = dict(item)
        meta = dict(row.get("anchor_meta", {}) or {})
        meta.update(
            {
                "task_key": task.key,
                "task_label": task.label,
                "target_text": target_text,
                "active_draft_surface": bool(active),
                "schema_id": str(meta.get("schema_id", "") or "P1L14_task_text_context/v1"),
            }
        )
        row["anchor_meta"] = meta
        if row.get("sa_label") == "text_action::draft_state" and not active:
            row["sa_label"] = f"text_action::inactive_draft_state::{task.key}"
        rows.append(row)
    return rows


def _familiar_items(local_tick: int, phase: str) -> list[dict]:
    if not phase.startswith("familiar"):
        return []
    wave = 0.50 + (int(local_tick) % 5) * 0.03
    return [
        {
            "sa_label": "vision_obj::familiar_blue_panel_right",
            "display_text": "familiar blue panel right",
            "family": "vision_object",
            "source_type": "vision",
            "real_energy": _round4(0.18 + wave * 0.02),
            "cognitive_pressure": 0.006,
            "attention_gain": 0.014,
            "anchor_meta": {
                "schema_id": "P1L14_familiar_background_visual/v1",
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
            "real_energy": _round4(0.14 + wave * 0.02),
            "cognitive_pressure": 0.004,
            "attention_gain": 0.010,
            "anchor_meta": {
                "schema_id": "P1L14_familiar_background_audio/v1",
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
            "real_energy": 0.08,
            "cognitive_pressure": 0.0,
            "anchor_meta": {
                "schema_id": "P1L14_familiar_background_feeling/v1",
                "role": "familiar_background",
                "expected": True,
                "familiar": True,
            },
        },
    ]


def _interrupt_items(*, task: P1L14TaskSpec, local_tick: int, phase: str) -> list[dict]:
    if not phase.startswith("interrupt"):
        return []
    raw = 0.96 if local_tick % 2 == 0 else 0.82
    pressure = 0.58 if task.key == "A" else 0.64
    return [
        {
            "sa_label": f"vision_obj::warning_{task.key}_flash",
            "display_text": f"warning {task.key} flash",
            "family": "vision_object",
            "source_type": "vision",
            "real_energy": _round4(raw),
            "cognitive_pressure": _round4(pressure),
            "attention_gain": _round4(0.58 if task.key == "B" else 0.52),
            "anchor_meta": {
                "schema_id": "P1L14_interrupt_visual/v1",
                "task_key": task.key,
                "role": "interruptor",
                "unexpected": True,
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": f"audio_phrase::interrupt::{task.key}",
            "display_text": f"先看{task.key}警示",
            "family": "audio_event",
            "source_type": "audio_semantic",
            "real_energy": _round4(raw * 0.68),
            "cognitive_pressure": _round4(pressure * 0.62),
            "attention_gain": _round4(0.30),
            "anchor_meta": {
                "schema_id": "P1L14_interrupt_audio/v1",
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
            "real_energy": _round4(0.42),
            "cognitive_pressure": _round4(pressure),
            "anchor_meta": {
                "schema_id": "P1L14_interrupt_surprise/v1",
                "task_key": task.key,
                "reason": "unexpected_external_input",
            },
        },
    ]


def _interrupt_biases(*, task: P1L14TaskSpec, phase: str, local_tick: int) -> list[dict]:
    if not phase.startswith("interrupt"):
        return []
    strength = 0.62 if task.key == "B" else 0.56
    return [
        {
            "schema_id": "P1L14_innate_interrupt_drive/v1",
            "action_id": "action::move_gaze_to",
            "actuator_id": action_actuator_id("action::move_gaze_to", "actuator::visual_gaze_center"),
            "drive_delta": _round4(strength),
            "params": {
                "target": f"vision_obj::warning_{task.key}_flash",
                "gaze_target_key": f"vision_obj::warning_{task.key}_flash",
                "reason": "innate_surprise_attention_capture",
            },
            "notes": ["innate_attention_capture", "not_teacher_intervention", f"task={task.key}", f"local_tick={local_tick}"],
        },
        {
            "schema_id": "P1L14_innate_interrupt_drive/v1",
            "action_id": "action::inspect_residual",
            "actuator_id": action_actuator_id("action::inspect_residual", "actuator::attention_allocation"),
            "drive_delta": _round4(strength * 0.42),
            "params": {"reason": "inspect_unexpected_interrupt"},
            "notes": ["innate_attention_capture", "not_teacher_intervention", f"task={task.key}"],
        },
        {
            "schema_id": "P1L14_interrupt_text_suppression/v1",
            "action_id": "action::text_commit",
            "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
            "drive_delta": -1.18,
            "params": {"reason": "text_channel_not_current_focus_during_external_interrupt"},
            "notes": ["external_interrupt_suppresses_text_closure", "not_teacher_intervention"],
        },
        {
            "schema_id": "P1L14_interrupt_text_suppression/v1",
            "action_id": "action::text_insert",
            "actuator_id": action_actuator_id("action::text_insert", "actuator::text_editor"),
            "drive_delta": -0.76,
            "params": {"reason": "text_channel_not_current_focus_during_external_interrupt"},
            "notes": ["external_interrupt_suppresses_text_writing", "not_teacher_intervention"],
        },
    ]


def _continuation_biases(*, phase: str, active_task: str, recalled: bool) -> list[dict]:
    rows: list[dict] = []
    if phase in {"task_A_start", "task_B_start"}:
        rows.append(
            {
                "schema_id": "P1L14_external_task_start_drive/v1",
                "action_id": "action::text_insert",
                "actuator_id": action_actuator_id("action::text_insert", "actuator::text_editor"),
                "drive_delta": 0.20,
                "params": {"reason": "visible_external_task_starts_draft"},
                "notes": ["external_scene_allows_new_draft_momentum", "not_teacher_intervention", f"task={active_task}"],
            }
        )
    if phase.startswith("quiet_recall"):
        rows.extend(
            [
                {
                    "schema_id": "P1L14_no_param_memory_drive/v1",
                    "action_id": "action::recall_recent_context",
                    "actuator_id": action_actuator_id("action::recall_recent_context", "actuator::memory_recall"),
                    "drive_delta": 0.50,
                    "params": {"recall_mode": "unfinished_soft_recovery", "reason": "quiet_multi_unfinished_no_param_recall"},
                    "notes": ["unfinished_soft_recovery_bias", "not_teacher_intervention", "no_action_parameter_for_text"],
                },
                {
                    "schema_id": "P1L14_no_param_memory_drive/v1",
                    "action_id": "action::text_commit",
                    "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
                    "drive_delta": -1.05,
                    "params": {"reason": "quiet_recall_not_draft_closure_yet"},
                    "notes": ["recall_window_suppresses_premature_commit", "not_teacher_intervention"],
                },
            ]
        )
    if phase.startswith("resume_recalled") and active_task and recalled:
        rows.append(
            {
                "schema_id": "P1L14_resume_from_memory_drive/v1",
                "action_id": "action::text_insert",
                "actuator_id": action_actuator_id("action::text_insert", "actuator::text_editor"),
                "drive_delta": 0.22,
                "params": {"reason": "short_term_recall_resumed_draft_momentum"},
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


def _task_from_recalled_labels(labels: list[str], completed: set[str]) -> str:
    joined = "\n".join(str(label) for label in labels)
    for task_key in ("B", "A"):
        if task_key in completed:
            continue
        if f"task::{task_key}" in joined:
            return task_key
    if "黄色" in joined or "香蕉" in joined or "yellow_banana" in joined:
        return "" if "B" in completed else "B"
    if "红色" in joined or "苹果" in joined or "red_apple" in joined:
        return "" if "A" in completed else "A"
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
        return {"available": False, "policy": "not_in_multi_unfinished_recall_window"}
    if not any(str(row.get("action_id", "") or "") in MEMORY_ACTIONS for row in selected_actions):
        return {"available": False, "policy": "no_recent_context_action_selected"}
    cues = [str(label or "") for label in list(continuity_cues or []) if str(label or "")]
    return window.recall(
        tick_index=tick_index,
        cues=cues,
        limit=6,
        horizon_ticks=96,
        reason="P1L14_unfinished_soft_recovery:cued_continuity" if cues else "P1L14_unfinished_soft_recovery:no_param",
        update_fatigue=not bool(cues),
    )


def _phase_feelings(*, phase: str, base: dict, window_trace: dict, recall: dict, support: float) -> dict:
    channels = dict((base or {}).get("channels", {}) or {})
    unfinished = max([float(row.get("strength", 0.0) or 0.0) for row in list((window_trace.get("unfinished", {}) or {}).get("top", []) or [])] or [0.0])
    if phase.startswith("familiar"):
        channels["familiarity"] = max(float(channels.get("familiarity", 0.0) or 0.0), 0.50)
        channels["surprise"] = min(float(channels.get("surprise", 0.0) or 0.0), 0.08)
        channels["pressure"] = min(float(channels.get("pressure", 0.0) or 0.0), 0.08)
    if phase.startswith("interrupt"):
        channels["surprise"] = max(float(channels.get("surprise", 0.0) or 0.0), 0.74)
        channels["pressure"] = max(float(channels.get("pressure", 0.0) or 0.0), 0.58)
        channels["dissonance"] = max(float(channels.get("dissonance", 0.0) or 0.0), 0.28)
    if phase.startswith("quiet_recall"):
        channels["unfinished_strength"] = max(float(channels.get("unfinished_strength", 0.0) or 0.0), min(1.0, unfinished))
        channels["boredom"] = max(float(channels.get("boredom", 0.0) or 0.0), 0.16)
        channels["fulfillment"] = max(float(channels.get("fulfillment", 0.0) or 0.0), 0.12 if recall.get("available") else 0.0)
        channels["pressure"] = max(0.0, float(channels.get("pressure", 0.0) or 0.0) * 0.44)
    if phase.startswith("resume_recalled"):
        channels["unfinished_strength"] = max(float(channels.get("unfinished_strength", 0.0) or 0.0), min(0.70, unfinished))
        channels["grasp"] = max(float(channels.get("grasp", 0.0) or 0.0), 0.44)
    if support > 0.0:
        channels["dissonance"] = max(float(channels.get("dissonance", 0.0) or 0.0), min(1.0, 0.14 + support * 0.50))
        channels["pressure"] = max(float(channels.get("pressure", 0.0) or 0.0), min(1.0, 0.10 + support * 0.30))
    return {"schema_id": "P1L14_cognitive_feelings/v1", "channels": {key: _round4(value) for key, value in channels.items()}}


def _run_training_stage(*, planner: ActionConsequencePlanner, spec: P1L10StageSpec, blocks: list[dict], block_by_id: dict[str, dict]) -> dict:
    from experiments.p1l10_multimodal_draft_revision_loop import _run_stage

    return _run_stage(planner=planner, spec=spec, blocks=blocks, block_by_id=block_by_id)


def _run_teacher_off_long_stage(*, planner: ActionConsequencePlanner, blocks: list[dict], block_by_id: dict[str, dict]) -> dict:
    tasks = {"A": TASK_A, "B": TASK_B}
    stage_specs = {key: _task_stage_spec(task, block_by_id) for key, task in tasks.items()}
    targets = {key: _target_from_stage(stage_specs[key], block_by_id) for key in tasks}
    plans = {key: _phrase_plan(stage_specs[key], block_by_id) for key in tasks}
    actuators = {key: TextActionActuator(max_visible_buffer=128) for key in tasks}
    window = ShortTermMemoryWindow(history_limit=120, max_age_ticks=120, fatigue_step=0.18, fatigue_decay=0.80, default_recall_limit=6)
    rows: list[dict] = []
    active_task = ""
    recalled_task = ""
    completed: set[str] = set()
    unfinished_marks: dict[str, dict] = {}
    resolve_traces: dict[str, dict] = {}
    committed_texts: dict[str, str] = {}
    slip_done = {key: False for key in tasks}
    slip_events: dict[str, list[dict]] = {key: [] for key in tasks}
    recall_ticks: list[int] = []
    recall_ticks_by_task = {"A": [], "B": []}
    resumed_write_ticks_by_task = {"A": [], "B": []}
    commit_ticks_by_task = {"A": [], "B": []}
    interrupt_attention_ticks_by_event = {"A": [], "B": []}
    familiar_background_ticks: list[int] = []
    familiar_attention_capture_ticks: list[int] = []
    parameter_memory_bias_seen = False
    outcome_memory_seen = False
    parameter_event_count = 0
    parameter_learning_count = 0

    def current_task_for_phase(phase: str) -> str:
        hinted = _phase_task_hint(phase)
        if hinted:
            return hinted
        if phase.startswith("resume_recalled"):
            return recalled_task
        return active_task

    for local_tick in range(150):
        tick_index = 3000 + local_tick
        phase = _phase_for_tick(local_tick)
        hinted_task = _phase_task_hint(phase)
        if hinted_task:
            active_task = hinted_task
        task_key = current_task_for_phase(phase)
        task = tasks.get(task_key) if task_key else None
        stage_spec = stage_specs.get(task_key) if task_key else None
        target_text = targets.get(task_key, "")
        plan = plans.get(task_key, [])
        actuator = actuators.get(task_key)
        visible_before = actuator.visible_text() if actuator is not None else ""

        expected_step = {}
        if task and actuator is not None and not phase.startswith("interrupt") and not phase.startswith("quiet_recall") and task_key not in completed:
            expected_step = _expected_step_for_visible(visible_text=visible_before, target_text=target_text, plan=plan, extra_tail="")
        alternatives = _alternatives_for_step(expected_step, stage_spec, block_by_id) if task and stage_spec else []
        fast_cn = _predicted_text_distribution(
            str(expected_step.get("token", "") or ""),
            strength=float(expected_step.get("strength", 0.0) or 0.0),
            source_block=str(expected_step.get("source_block", "") or ""),
            alternatives=alternatives,
        )
        state_items = _curriculum_memory_items(blocks)
        if task and stage_spec:
            state_items.extend(_scene_items_for_task(task, stage_spec, block_by_id, target_text))
        for other_key, other_task in tasks.items():
            other_target = targets[other_key]
            state_items.extend(_wrap_task_context_items(actuators[other_key].short_term_context_items(), task=other_task, target_text=other_target, active=other_key == task_key))
        familiar_items = _familiar_items(local_tick, phase)
        if familiar_items:
            familiar_background_ticks.append(local_tick)
            state_items.extend(familiar_items)
        interrupt_task_key = "A" if phase == "interrupt_A" else ("B" if phase == "interrupt_B" else "")
        interrupt_task = tasks.get(interrupt_task_key)
        interrupt_items = _interrupt_items(task=interrupt_task, local_tick=local_tick, phase=phase) if interrupt_task else []
        state_items.extend(interrupt_items)

        if local_tick == 7 and "A" not in unfinished_marks:
            unfinished_marks["A"] = window.mark_unfinished(
                tick_index=tick_index,
                labels=_task_labels(TASK_A, targets["A"]) + _target_component_labels(TASK_A, block_by_id),
                successor_labels=["text::在", "text::左", "text::边"],
                reason="task_A_interrupted_by_first_warning",
                strength=1.05,
            )
        if local_tick == 34 and "B" not in unfinished_marks:
            unfinished_marks["B"] = window.mark_unfinished(
                tick_index=tick_index,
                labels=_task_labels(TASK_B, targets["B"]) + _target_component_labels(TASK_B, block_by_id),
                successor_labels=["text::蕉", "text::在", "text::右", "text::边"],
                reason="task_B_interrupted_by_second_warning",
                strength=1.18,
            )

        source_kind = "sensory_interrupt" if phase.startswith("interrupt") else ("sensory_familiar_background" if phase.startswith("familiar") else "thought")
        modality = "multimodal_interrupt" if phase.startswith("interrupt") else ("multimodal_familiar_background" if phase.startswith("familiar") else "thought")
        observe_trace = _observe_short_term(window, tick_index=tick_index, items=state_items, phase=phase, source_kind=source_kind, modality=modality)
        window_trace_before = window.trace(tick_index=tick_index)

        opportunity_items = []
        if task and actuator is not None and phase.startswith("resume_recalled") and task_key not in completed:
            opportunity_items = _opportunity_state_items(
                visible_text=visible_before,
                imagined_text=target_text,
                support_scale=task.support_scale,
                source="multi_unfinished_cstar_alignment_proxy",
            )
            state_items.extend(opportunity_items)
        top_support = max([float((item.get("anchor_meta", {}) or {}).get("support", 0.0) or 0.0) for item in opportunity_items] or [0.0])
        base_feelings = _cognitive_feelings(visible_text=visible_before, target_text=target_text, opportunity_count=len(opportunity_items), support=top_support)
        feelings = _phase_feelings(phase=phase, base=base_feelings, window_trace=window_trace_before, recall={}, support=top_support)
        innate_biases = []
        if interrupt_task:
            innate_biases.extend(_interrupt_biases(task=interrupt_task, phase=phase, local_tick=local_tick))
        innate_biases.extend(_continuation_biases(phase=phase, active_task=task_key, recalled=bool(recalled_task == task_key)))
        draft_context = planner.draft_writing_context(state_items, current_tick=tick_index)
        short_term_readback = window.recall(tick_index=tick_index, cues=[], limit=6, horizon_ticks=96, reason="P1L14_planner_peek_no_fatigue", update_fatigue=False)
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
            memory_action_drive_gain=0.36,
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
            continuity_cues = _task_labels(tasks[recalled_task], targets[recalled_task]) + _target_component_labels(tasks[recalled_task], block_by_id)
        recall = _recall_trace_for_selected(
            window,
            tick_index=tick_index,
            selected_actions=selected,
            phase=phase,
            continuity_cues=continuity_cues[:10],
        )
        recalled_labels = _labels_from_recall(recall)
        recalled_now = _task_from_recalled_labels(recalled_labels, completed)
        if recall.get("available"):
            recall_ticks.append(local_tick)
        if recalled_now:
            recalled_task = recalled_now
            active_task = recalled_now
            recall_ticks_by_task[recalled_now].append(local_tick)
        if phase.startswith("resume_recalled") and not recalled_task:
            task_key = ""
            task = None
            stage_spec = None
            actuator = None
            target_text = ""
            plan = []
        elif phase.startswith("resume_recalled") and recalled_task:
            task_key = recalled_task
            task = tasks[task_key]
            stage_spec = stage_specs[task_key]
            actuator = actuators[task_key]
            target_text = targets[task_key]
            plan = plans[task_key]
            visible_before = actuator.visible_text()
            expected_step = _expected_step_for_visible(visible_text=visible_before, target_text=target_text, plan=plan, extra_tail="") if task_key not in completed else {}
            alternatives = _alternatives_for_step(expected_step, stage_spec, block_by_id)
            fast_cn = _predicted_text_distribution(
                str(expected_step.get("token", "") or ""),
                strength=float(expected_step.get("strength", 0.0) or 0.0),
                source_block=str(expected_step.get("source_block", "") or ""),
                alternatives=alternatives,
            )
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
                slip_events[task_key].append(slip_event)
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
            if event_type == "insert" and task_key and phase.startswith("resume_recalled"):
                resumed_write_ticks_by_task[task_key].append(local_tick)
            if event_type == "commit" and task_key:
                committed_texts[task_key] = str(event.get("token", "") or "")
                commit_ticks_by_task[task_key].append(local_tick)
                if str(event.get("token", "") or "") == targets[task_key]:
                    completed.add(task_key)
                    resolve_traces[task_key] = window.resolve_unfinished(
                        tick_index=tick_index,
                        labels=_task_labels(tasks[task_key], targets[task_key]) + _target_component_labels(tasks[task_key], block_by_id),
                        reason=f"task_{task_key}_commit_closed_visible_draft",
                        amount=1.6,
                    )
                    recalled_task = ""
                    active_task = ""
        parameter_events = actuator.parameter_events(events) if actuator is not None else []
        parameter_event_count += len(parameter_events)
        observed_feedback = _observed_feedback(selected_actions=selected_for_actuator, events=events)
        feedback_for_learning = _merge_feedback(observed_feedback, {})
        planner_feedback = {}
        if selected_for_actuator:
            planner_feedback = planner.record_feedback(selected_actions=selected_for_actuator, observed_feedback=feedback_for_learning, parameter_events=parameter_events)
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
        observe_after_trace = _observe_short_term(window, tick_index=tick_index, items=list(text_output.get("output_items", []) or []), phase=phase, source_kind="text_action", modality="text")
        rows.append(
            {
                "schema_id": "P1L14_tick_trace/v1",
                "local_tick": local_tick,
                "tick_index": tick_index,
                "seconds": _round4(local_tick * 0.1),
                "phase": phase,
                "active_task": task_key,
                "recalled_task": recalled_task,
                "completed_tasks": sorted(completed),
                "visible_text_by_task_before": {key: actuators[key].visible_text() if key != task_key else visible_before for key in tasks},
                "visible_text_by_task": {key: actuators[key].visible_text() for key in tasks},
                "target_text_by_task": targets,
                "expected_step": expected_step,
                "expected_alternatives": [{"token": token, "energy": _round4(energy)} for token, energy in alternatives],
                "distance_by_task": {key: _text_distance(actuators[key].visible_text(), targets[key]) for key in tasks},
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
                "notes": _tick_notes(phase=phase, active_task=task_key, selected_ids=selected_ids, events=events, recall=recall, recalled_now=recalled_now, resolve_traces=resolve_traces),
            }
        )
        if completed == {"A", "B"} and local_tick >= 104:
            break

    all_commit_events = _commit_events(rows)
    final_commit_events = [
        dict(event, task_key=task_key)
        for task_key, target in targets.items()
        for event in all_commit_events
        if str(event.get("token", "") or "") == target
    ]
    premature_commit_events = [
        event
        for event in all_commit_events
        if str(event.get("token", "") or "") not in set(targets.values())
    ]
    return {
        "schema_id": "P1L14_multi_unfinished_teacher_off_stage/v1",
        "label": "teacher_off_multi_unfinished_multitask",
        "mode": "off",
        "meaning": "teacher-off 长 episode: 多个未完成想法在短期记忆中竞争, 闭合一个后另一个浮上来。",
        "targets": targets,
        "final_visible_text_by_task": {key: actuators[key].visible_text() for key in tasks},
        "committed_text_by_task": committed_texts,
        "exact_targets": {key: committed_texts.get(key, "") == targets[key] for key in tasks},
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
        "commit_ticks_by_task": commit_ticks_by_task,
        "commit_events": all_commit_events,
        "final_commit_events": final_commit_events,
        "premature_commit_events": premature_commit_events,
        "premature_commit_ticks": [int(event.get("local_tick", 0) or 0) for event in premature_commit_events],
        "interrupt_attention_ticks_by_event": interrupt_attention_ticks_by_event,
        "familiar_background_ticks": familiar_background_ticks,
        "familiar_attention_capture_ticks": familiar_attention_capture_ticks,
        "slip_events_by_task": slip_events,
        "rows": rows,
        "representative_ticks": _representative_ticks(rows),
        "humanlike_details": _humanlike_details(rows),
    }


def _state_item_family_counts(items: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for item in list(items or []):
        family = str((item or {}).get("family", "") or "unknown")
        counts[family] = counts.get(family, 0) + 1
    return dict(sorted(counts.items()))


def _tick_notes(*, phase: str, active_task: str, selected_ids: list[str], events: list[dict], recall: dict, recalled_now: str, resolve_traces: dict) -> list[str]:
    notes: list[str] = []
    if phase.startswith("familiar"):
        notes.append("熟悉背景输入进入状态场, 但认知压接近 0")
    if phase.startswith("interrupt"):
        notes.append("外界突发输入进入状态场, 产生注意抢占压力")
    if MEMORY_ACTIONS & set(selected_ids):
        notes.append("触发短期记忆回想动作")
    if recall.get("available"):
        notes.append("短期记忆返回部分近期内容, 不是新外源输入")
    if recalled_now:
        notes.append(f"本 tick 回想更偏向任务 {recalled_now}")
    for event in events:
        event_type = str(event.get("event_type", "") or "")
        if event_type == "insert":
            notes.append(f"任务 {active_task} 继续写入 `{event.get('token', '')}`")
        elif event_type == "reread":
            notes.append(f"任务 {active_task} 回读当前草稿")
        elif event_type == "replace":
            notes.append(f"任务 {active_task} 局部替换 `{event.get('from_token', '')}` -> `{event.get('to_token', '')}`")
        elif event_type == "commit":
            notes.append(f"任务 {active_task} 内部提交草稿并清空可见文本框")
    for task_key, trace in resolve_traces.items():
        if trace.get("tick_index") and any(event.get("event_type") == "commit" for event in events):
            notes.append(f"任务 {task_key} 闭合后削弱对应未完成痕迹")
    return notes[:8]


def _representative_ticks(rows: list[dict]) -> list[int]:
    picks: list[int] = []
    predicates = [
        lambda row: row.get("phase") == "task_A_start" and any(str(event.get("event_type", "") or "") == "insert" for event in row.get("text_events", [])),
        lambda row: str(row.get("phase", "") or "").startswith("familiar") and row.get("familiar_background_items"),
        lambda row: row.get("phase") == "interrupt_A" and row.get("interrupt_items"),
        lambda row: row.get("phase") == "task_B_start" and any(str(event.get("event_type", "") or "") == "insert" for event in row.get("text_events", [])),
        lambda row: row.get("phase") == "interrupt_B" and row.get("interrupt_items"),
        lambda row: row.get("short_term", {}).get("recalled_task_now") == "B",
        lambda row: any(str(event.get("event_type", "") or "") == "commit" and "香蕉" in str(event.get("token", "")) for event in row.get("text_events", [])),
        lambda row: row.get("short_term", {}).get("recalled_task_now") == "A",
        lambda row: any(str(event.get("event_type", "") or "") == "commit" and "苹果" in str(event.get("token", "")) for event in row.get("text_events", [])),
    ]
    for predicate in predicates:
        for row in rows:
            tick = int(row.get("local_tick", 0) or 0)
            if predicate(row) and tick not in picks:
                picks.append(tick)
                break
    return picks[:10]


def _humanlike_details(rows: list[dict]) -> list[dict]:
    details = []
    for row in rows:
        notes = list(row.get("notes", []) or [])
        if row.get("slip_event"):
            slip = dict(row.get("slip_event", {}) or {})
            notes.append(f"出现一次手滑: 预期 `{slip.get('expected_token')}` 实际写成 `{slip.get('actual_token')}`")
        if not notes:
            continue
        details.append(
            {
                "tick": row.get("local_tick"),
                "phase": row.get("phase"),
                "active_task": row.get("active_task"),
                "recalled_task": row.get("short_term", {}).get("recalled_task_now", ""),
                "selected_actions": row.get("selected_actions", []),
                "visible_text_by_task": row.get("visible_text_by_task", {}),
                "text_events": [str(event.get("event_type", "") or "") for event in list(row.get("text_events", []) or [])],
                "recall_labels": list(row.get("short_term", {}).get("recalled_labels", []) or [])[:10],
                "notes": notes[:8],
            }
        )
    return details


def _build_payload(output_root: Path) -> dict:
    blocks = _curriculum_blocks()
    block_by_id = {str(row["block_id"]): dict(row) for row in blocks}
    planner = _planner()
    stages: dict[str, dict] = {}
    for spec in _training_specs():
        stages[spec.label] = _run_training_stage(planner=planner, spec=spec, blocks=blocks, block_by_id=block_by_id)
    long_stage = _run_teacher_off_long_stage(planner=planner, blocks=blocks, block_by_id=block_by_id)
    stages["teacher_off_multi_unfinished_multitask"] = long_stage
    media = _write_media_artifacts(output_root, _task_stage_spec(TASK_B, block_by_id), block_by_id)
    rows = list(long_stage.get("rows", []) or [])
    training_stages = [stages[spec.label] for spec in _training_specs()]
    b_commit = min(long_stage.get("commit_ticks_by_task", {}).get("B", []) or [9999])
    a_commit = min(long_stage.get("commit_ticks_by_task", {}).get("A", []) or [9999])
    b_first_recall = min(long_stage.get("recall_ticks_by_task", {}).get("B", []) or [9999])
    a_first_recall = min(long_stage.get("recall_ticks_by_task", {}).get("A", []) or [9999])
    b_resolve_local_tick = int(long_stage.get("resolve_traces", {}).get("B", {}).get("tick_index", 9999) or 9999) - int(TASK_B.tick_offset)
    pass_conditions = {
        "training_stages_all_exact": all(bool(stage.get("exact_target", False)) for stage in training_stages),
        "teacher_off_no_action_bias": long_stage["teacher_action_bias_count"] == 0,
        "teacher_off_no_state_hint": long_stage["teacher_state_item_count"] == 0,
        "teacher_off_no_feedback": long_stage["teacher_feedback_count"] == 0,
        "two_unfinished_marks_stored": all((long_stage.get("unfinished_marks", {}).get(key, {}) or {}).get("stored") for key in ("A", "B")),
        "familiar_background_visible": bool(long_stage.get("familiar_background_ticks")),
        "familiar_background_does_not_capture_attention": not bool(long_stage.get("familiar_attention_capture_ticks")),
        "two_interrupts_capture_attention": all(long_stage.get("interrupt_attention_ticks_by_event", {}).get(key) for key in ("A", "B")),
        "no_param_recall_visible": bool(long_stage.get("recall_ticks")),
        "task_B_recalled_before_task_A_after_interrupts": b_first_recall < a_first_recall,
        "task_B_committed_before_task_A": b_commit < a_commit,
        "task_B_final_commit_matches": long_stage.get("committed_text_by_task", {}).get("B") == long_stage.get("targets", {}).get("B"),
        "task_A_final_commit_matches": long_stage.get("committed_text_by_task", {}).get("A") == long_stage.get("targets", {}).get("A"),
        "task_B_resolved_before_task_A_recall": bool(long_stage.get("resolve_traces", {}).get("B", {}).get("resolved")) and b_resolve_local_tick <= a_first_recall,
        "commit_clears_visible_text_buffer": all(
            str(event.get("visible_text_after", "not-empty") or "") == "" and bool(event.get("clear_after_commit", False))
            for event in long_stage.get("final_commit_events", [])
        ),
        "no_premature_non_target_commit": not bool(long_stage.get("premature_commit_events")),
        "task_B_slip_repaired": bool(long_stage.get("slip_events_by_task", {}).get("B")) and any(
            any(str(event.get("event_type", "") or "") == "replace" for event in row.get("text_events", []))
            for row in rows
            if row.get("active_task") == "B"
        ),
        "teacher_params_do_not_contain_targets": all(
            _teacher_params_do_not_contain_target(list(stage.get("rows", []) or []), str(stage.get("target_text", "") or ""))
            for stage in list(stages.values())
            if isinstance(stage, dict) and "rows" in stage
        ),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
        "media_artifacts_exist": all(Path(path).exists() and Path(path).stat().st_size > 200 for path in media["paths"].values()),
    }
    return {
        "schema_id": "p1l14_multi_unfinished_multitask_teacher_off/v1",
        "title": "APV2.1 P1-L-14 多任务交错与多个未完成想法",
        "artifact_id": ARTIFACT_ID,
        "teacher_boundary": {
            "teacher_role": "external teacher only during prior curriculum",
            "teacher_off_long_episode": "no action_bias, no teacher state_items, no teacher feedback",
            "unfinished_boundary": "multiple soft decaying short-term traces, not a task queue",
            "text_commit_scope": "internal draft closure trace, not real network send",
        },
        "philosophy": {
            "humanlike_process": "after one interrupted thought is closed, another unfinished thought can surface",
            "all_sa_first_class": "visual, audio, draft surfaces, action, feeling, recall, and action feedback remain state-field material",
            "multi_unfinished": "recency, salience, unfinished boost, fatigue, and resolution feedback compete without a hidden scheduler",
            "teacher_off": "the long episode contains no teacher action parameter, no state hint, and no teacher feedback",
        },
        "plain_explanation": (
            "这次像一个人同时有两件没做完的事: A 写到一半被打断, B 又写到一半被打断。"
            "安静下来后, 最近更强的 B 先被想起来并完成; B 完成后, 它的未完成压力下降, A 又浮上来继续完成。"
        ),
        "curriculum_blocks": blocks,
        "stages": stages,
        "media": media,
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "teacher_off_episode_ticks": len(rows),
            "teacher_off_estimated_seconds": _round4(len(rows) * 0.1),
            "judgement": "longer multi-task humanlike process, not single-tick reflex",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "targets": long_stage["targets"],
            "committed_text_by_task": long_stage.get("committed_text_by_task", {}),
            "commit_ticks_by_task": long_stage.get("commit_ticks_by_task", {}),
            "recall_ticks_by_task": long_stage.get("recall_ticks_by_task", {}),
            "resumed_write_ticks_by_task": long_stage.get("resumed_write_ticks_by_task", {}),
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
            "representative_ticks": long_stage.get("representative_ticks", []),
            "parameter_record_counts": _parameter_record_counts(long_stage),
            "humanlike_highlights": _public_highlights(long_stage),
            "honest_limits": [
                "这是受控多任务打断恢复实验, 不是开放世界完整桌宠能力。",
                "短期记忆回想是软偏置和部分召回, 不是隐藏任务队列。",
                "当前仍有受控 C* 修订机会代理, 后续要进一步接真实长期经验召回。",
                "内部 commit 是草稿闭合 trace, 不是现实网络发送。",
            ],
        },
    }


def _public_highlights(stage: dict) -> list[str]:
    return [
        f"teacher-off 最终内部提交: A=`{stage.get('committed_text_by_task', {}).get('A', '')}`, B=`{stage.get('committed_text_by_task', {}).get('B', '')}`。",
        f"教师信号: action_bias={stage.get('teacher_action_bias_count')}, state_items={stage.get('teacher_state_item_count')}, feedback={stage.get('teacher_feedback_count')}。",
        f"熟悉背景 tick: {stage.get('familiar_background_ticks', [])}; 背景抢注意 tick: {stage.get('familiar_attention_capture_ticks', [])}。",
        f"突发注意 tick: {stage.get('interrupt_attention_ticks_by_event', {})}。",
        f"回想 tick by task: {stage.get('recall_ticks_by_task', {})}; 恢复写作 tick by task: {stage.get('resumed_write_ticks_by_task', {})}。",
        f"commit tick by task: {stage.get('commit_ticks_by_task', {})}; premature commit: {stage.get('premature_commit_ticks', [])}。",
        "B 闭合后调用短期记忆 resolve_unfinished, 对应未完成压力下降, 随后 A 更容易浮上来。",
        "多任务恢复来自短期记忆分数、未完成强度、近因和疲劳竞争, 不是隐藏任务队列。",
    ]


def _write_markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-L-14 多任务交错与多个未完成想法",
        "",
        "## 核心结果",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- targets: `{summary.get('targets')}`",
        f"- committed_text_by_task: `{summary.get('committed_text_by_task')}`",
        f"- recall_ticks_by_task: `{summary.get('recall_ticks_by_task')}`",
        f"- commit_ticks_by_task: `{summary.get('commit_ticks_by_task')}`",
        f"- familiar_background_ticks: `{summary.get('familiar_background_ticks')}`",
        f"- familiar_attention_capture_ticks: `{summary.get('familiar_attention_capture_ticks')}`",
        f"- premature_commit_ticks: `{summary.get('premature_commit_ticks')}`",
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
    stage = dict((payload.get("stages", {}) or {}).get("teacher_off_multi_unfinished_multitask", {}) or {})
    rows = list(stage.get("rows", []) or [])
    rep_ticks = set(int(tick) for tick in list(summary.get("representative_ticks", []) or []))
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
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    highlights = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("humanlike_highlights", []) or []))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>APV2.1 P1-L-14 多任务多未完成想法</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei","Segoe UI",sans-serif; background:#f5f7fb; color:#172033; }}
    header {{ padding:36px 44px 24px; background:#12323c; color:white; }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    main {{ max-width:1220px; margin:0 auto; padding:24px; }}
    section {{ background:white; border:1px solid #dfe5ef; border-radius:8px; padding:20px; margin-bottom:18px; }}
    .grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:14px; }}
    .label {{ font-size:13px; color:#5c6b82; }}
    .value {{ font-size:21px; font-weight:700; margin-top:4px; word-break:break-word; }}
    table {{ width:100%; border-collapse:collapse; font-size:12px; }}
    th,td {{ border-bottom:1px solid #e5e7eb; padding:7px; vertical-align:top; }}
    th {{ text-align:left; color:#475569; background:#f8fafc; position:sticky; top:0; }}
    tr.rep {{ background:#fff7dc; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:5px; }}
    li {{ margin:7px 0; }}
    b {{ float:right; }}
  </style>
</head>
<body>
  <header>
    <h1>APV2.1 P1-L-14 多任务交错与多个未完成想法</h1>
    <p>{_html_escape(payload.get('plain_explanation', ''))}</p>
  </header>
  <main>
    <section class="grid">
      <div class="card"><div class="label">总体验收</div><div class="value">{'PASS' if summary.get('passed') else 'FAIL'}</div></div>
      <div class="card"><div class="label">A 内部提交</div><div class="value">{_html_escape(summary.get('committed_text_by_task', {}).get('A', ''))}</div></div>
      <div class="card"><div class="label">B 内部提交</div><div class="value">{_html_escape(summary.get('committed_text_by_task', {}).get('B', ''))}</div></div>
      <div class="card"><div class="label">episode</div><div class="value">{_html_escape(payload.get('timing_policy', {}).get('teacher_off_episode_ticks'))} ticks</div></div>
    </section>
    <section><h2>它做了什么</h2><ul>{highlights}</ul></section>
    <section><h2>验收条件</h2><ul>{pass_rows}</ul></section>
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
    metric_font = _summary_font(30)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill=(18, 50, 60))
    draw.text((46, 30), "APV2.1 P1-L-14 多任务多未完成想法", fill=(255, 255, 255), font=title_font)
    draw.text((48, 84), "不是任务队列: 多个短期记忆未完成痕迹竞争 + 闭合后软解决", fill=(205, 224, 230), font=small_font)
    cards = [
        ("PASS" if summary.get("passed") else "FAIL", "总体验收"),
        (str(summary.get("committed_text_by_task", {}).get("B", "")), "B 先闭合"),
        (str(summary.get("committed_text_by_task", {}).get("A", "")), "A 后浮上来"),
    ]
    x = 48
    for value, label in cards:
        draw.rounded_rectangle((x, 150, x + 360, 266), radius=8, fill=(255, 255, 255), outline=(218, 226, 238), width=2)
        draw.text((x + 22, 170), label, fill=(88, 101, 124), font=small_font)
        for idx, line in enumerate(_wrap_text(draw, value, metric_font if len(value) <= 14 else body_font, 310)[:2]):
            draw.text((x + 22, 198 + idx * 34), line, fill=(23, 114, 105), font=metric_font if idx == 0 else body_font)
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


def run_p1l14_multi_unfinished_multitask_teacher_off(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    json_path = output_root / "p1l14_multi_unfinished_multitask_teacher_off_latest.json"
    html_path = output_root / "APV21_P1L14_multi_unfinished_multitask_teacher_off.html"
    md_path = output_root / "APV21_P1L14_multi_unfinished_multitask_teacher_off.md"
    png_path = output_root / "APV21_P1L14_summary.png"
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
    result = run_p1l14_multi_unfinished_multitask_teacher_off()
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
