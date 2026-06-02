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
from experiments.p1l8_open_draft_revision import (
    _cognitive_feelings,
    _merge_feedback,
    _observed_feedback,
    _opportunity_state_items,
    _reread_before_first_edit,
    _text_distance,
)
from experiments.p1l9_feedback_only_revision_learning import _training_specs, _run_stage as _run_p1l9_stage
from experiments.p1l9_feedback_only_revision_learning import P1L9StageSpec
from experiments.p1l10_multimodal_draft_revision_loop import _curriculum_blocks, _curriculum_memory_items, _seed_visible_draft
from experiments.p1l14_multi_unfinished_multitask_teacher_off import (
    MEMORY_ACTIONS,
    _commit_events,
    _manual_recall_candidate,
    _selected_with_manual_memory_candidate,
    _state_item_family_counts,
)
from memory.short_term.memory_window import ShortTermMemoryWindow


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1l15_multi_error_multitask_revision_teacher_off"
TEXT_EDIT_ACTIONS = {"action::text_insert", "action::text_delete", "action::text_replace"}


@dataclass(frozen=True)
class P1L15TaskSpec:
    key: str
    label: str
    target_text: str
    initial_text: str
    scene_label: str
    audio_phrase: str
    error_kind: str
    support_scale: float
    unfinished_strength: float
    seed_tick: int
    mark_tick: int


TASKS: dict[str, P1L15TaskSpec] = {
    "A": P1L15TaskSpec(
        key="A",
        label="red_apple_left_missing_replace",
        target_text="红色苹果在左边",
        initial_text="红苹果在右边",
        scene_label="vision_obj::red_apple_left",
        audio_phrase="请描述左边的红色苹果",
        error_kind="少字 + 位置词局部替换",
        support_scale=0.74,
        unfinished_strength=0.98,
        seed_tick=0,
        mark_tick=1,
    ),
    "B": P1L15TaskSpec(
        key="B",
        label="yellow_banana_right_extra_replace",
        target_text="黄色香蕉在右边",
        initial_text="黄色香蕉球在左边呀",
        scene_label="vision_obj::yellow_banana_right",
        audio_phrase="请描述右边的黄色香蕉",
        error_kind="多字 + 位置词替换 + 尾部冗余",
        support_scale=0.78,
        unfinished_strength=1.16,
        seed_tick=24,
        mark_tick=25,
    ),
    "C": P1L15TaskSpec(
        key="C",
        label="green_ball_left_order_extra",
        target_text="绿色球在左边",
        initial_text="球绿色在右边呀",
        scene_label="vision_obj::green_ball_left",
        audio_phrase="请描述左边的绿色球",
        error_kind="顺序错 + 位置词替换 + 尾部冗余",
        support_scale=0.70,
        unfinished_strength=1.24,
        seed_tick=50,
        mark_tick=51,
    ),
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _phase_for_tick(local_tick: int) -> str:
    if local_tick < 1:
        return "task_A_draft_seen"
    if local_tick < 21:
        return "interrupt_A"
    if local_tick < 24:
        return "familiar_after_A"
    if local_tick < 25:
        return "task_B_draft_seen"
    if local_tick < 45:
        return "interrupt_B"
    if local_tick < 50:
        return "familiar_after_B"
    if local_tick < 51:
        return "task_C_draft_seen"
    if local_tick < 72:
        return "interrupt_C"
    if local_tick < 84:
        return "quiet_recall_first"
    if local_tick < 134:
        return "resume_recalled_first"
    if local_tick < 140:
        return "familiar_between_recalls"
    if local_tick < 152:
        return "quiet_recall_second"
    if local_tick < 202:
        return "resume_recalled_second"
    if local_tick < 214:
        return "quiet_recall_third"
    return "resume_recalled_third"


def _phase_seed_task(phase: str) -> str:
    if phase == "task_A_draft_seen":
        return "A"
    if phase == "task_B_draft_seen":
        return "B"
    if phase == "task_C_draft_seen":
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
    return phase.startswith("task_") or phase.startswith("resume_recalled")


def _task_labels(task: P1L15TaskSpec) -> list[str]:
    return [
        f"task::{task.key}",
        f"task::{task.label}",
        task.scene_label,
        f"audio_phrase::{task.audio_phrase}",
        f"text::{task.target_text}",
        f"text_draft::{task.initial_text}",
        "text_action::draft_state",
        "skill::open_draft_revision",
    ]


def _task_context_items(task: P1L15TaskSpec, *, active: bool) -> list[dict]:
    energy = 0.38 if active else 0.16
    return [
        {
            "sa_label": f"task::{task.key}",
            "display_text": f"task {task.key}: {task.audio_phrase}",
            "family": "task_context",
            "source_type": "task_anchor",
            "real_energy": energy,
            "anchor_meta": {
                "schema_id": "P1L15_task_context/v1",
                "task_key": task.key,
                "task_label": task.label,
                "target_text": task.target_text,
                "target_labels": [f"text::{task.target_text}", task.scene_label],
                "strictness": 0.58,
                "active_draft_surface": bool(active),
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": task.scene_label,
            "display_text": task.scene_label,
            "family": "vision_object",
            "source_type": "vision",
            "real_energy": 0.44 if active else 0.18,
            "anchor_meta": {
                "schema_id": "P1L15_scene_object/v1",
                "task_key": task.key,
                "expected_text": task.target_text,
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": f"audio_phrase::{task.audio_phrase}",
            "display_text": task.audio_phrase,
            "family": "audio_event",
            "source_type": "audio_semantic",
            "real_energy": 0.30 if active else 0.13,
            "anchor_meta": {
                "schema_id": "P1L15_audio_prompt/v1",
                "task_key": task.key,
                "phrase": task.audio_phrase,
                "not_teacher_hint": True,
            },
        },
    ]


def _wrap_task_context_items(items: list[dict], *, task: P1L15TaskSpec, active: bool) -> list[dict]:
    rows: list[dict] = []
    for item in list(items or []):
        if not isinstance(item, dict):
            continue
        row = dict(item)
        meta = dict(row.get("anchor_meta", {}) or {})
        meta.update(
            {
                "schema_id": str(meta.get("schema_id", "") or "P1L15_task_text_context/v1"),
                "task_key": task.key,
                "task_label": task.label,
                "target_text": task.target_text,
                "target_labels": [f"text::{task.target_text}", task.scene_label],
                "active_draft_surface": bool(active),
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
    wave = 0.42 + (int(local_tick) % 7) * 0.025
    return [
        {
            "sa_label": "vision_obj::familiar_gray_toolbar",
            "display_text": "familiar gray toolbar",
            "family": "vision_object",
            "source_type": "vision",
            "real_energy": _round4(0.17 + wave * 0.02),
            "cognitive_pressure": 0.005,
            "attention_gain": 0.012,
            "anchor_meta": {
                "schema_id": "P1L15_familiar_background/v1",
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
                "schema_id": "P1L15_familiar_audio/v1",
                "role": "familiar_background",
                "expected": True,
                "familiar": True,
                "not_teacher_hint": True,
            },
        },
        {
            "sa_label": "feeling::familiarity::stable_background",
            "display_text": "familiar background",
            "family": "cognitive_feeling",
            "source_type": "feeling",
            "real_energy": 0.16,
            "cognitive_pressure": -0.025,
            "anchor_meta": {
                "schema_id": "P1L15_familiarity_feeling/v1",
                "meaning": "expected input should not pull attention away",
            },
        },
    ]


def _interrupt_items(*, task: P1L15TaskSpec, local_tick: int) -> list[dict]:
    raw = 0.92 if int(local_tick) % 2 == 0 else 0.82
    pressure = 0.56 + (0.04 if task.key == "C" else 0.0)
    return [
        {
            "sa_label": f"vision_obj::warning_{task.key}_flash",
            "display_text": f"warning {task.key} flash",
            "family": "vision_object",
            "source_type": "vision",
            "real_energy": _round4(raw),
            "cognitive_pressure": _round4(pressure),
            "attention_gain": _round4(0.52 + pressure * 0.16),
            "numeric_features": {
                "vision.spatial": _interrupt_bbox(task.key),
                "vision.focus": [0.20, 0.54],
                "vision.motion": [0.34, 0.10],
            },
            "anchor_meta": {
                "schema_id": "P1L15_interrupt_visual/v1",
                "task_key": task.key,
                "role": "interruptor",
                "unexpected": True,
                "not_teacher_hint": True,
                "bbox_norm": _interrupt_bbox(task.key),
                "sampling_focus": {"precision": 0.20, "distance": 0.54, "gain": 0.10},
                "salience": _round4(raw),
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
                "schema_id": "P1L15_interrupt_audio/v1",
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
            "real_energy": 0.40,
            "cognitive_pressure": _round4(pressure),
            "anchor_meta": {
                "schema_id": "P1L15_interrupt_surprise/v1",
                "task_key": task.key,
                "reason": "unexpected_external_input",
            },
        },
    ]


def _interrupt_biases(*, task: P1L15TaskSpec, local_tick: int) -> list[dict]:
    strength = 0.88 + (0.06 if task.key == "C" else 0.0)
    return [
        {
            "schema_id": "P1L15_innate_interrupt_drive/v1",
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
            "schema_id": "P1L15_interrupt_text_suppression/v1",
            "action_id": "action::text_commit",
            "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
            "drive_delta": -1.18,
            "params": {"reason": "text_channel_not_current_focus_during_external_interrupt"},
            "notes": ["external_interrupt_suppresses_text_closure", "not_teacher_intervention"],
        },
        {
            "schema_id": "P1L15_interrupt_text_suppression/v1",
            "action_id": "action::text_insert",
            "actuator_id": action_actuator_id("action::text_insert", "actuator::text_editor"),
            "drive_delta": -0.72,
            "params": {"reason": "text_channel_not_current_focus_during_external_interrupt"},
            "notes": ["external_interrupt_suppresses_text_writing", "not_teacher_intervention"],
        },
    ]


def _interrupt_bbox(task_key: str) -> list[float]:
    if str(task_key) == "A":
        return [0.18, 0.30, 0.13, 0.15]
    if str(task_key) == "B":
        return [0.82, 0.34, 0.13, 0.15]
    return [0.52, 0.20, 0.14, 0.14]


def _context_biases(*, phase: str, active_task: str, recalled: bool) -> list[dict]:
    rows: list[dict] = []
    if phase.startswith("quiet_recall"):
        rows.extend(
            [
                {
                    "schema_id": "P1L15_no_param_memory_drive/v1",
                    "action_id": "action::recall_recent_context",
                    "actuator_id": action_actuator_id("action::recall_recent_context", "actuator::memory_recall"),
                    "drive_delta": 0.54,
                    "params": {"recall_mode": "unfinished_soft_recovery", "reason": "quiet_multi_error_no_param_recall"},
                    "notes": ["unfinished_soft_recovery_bias", "not_teacher_intervention", "no_text_action_parameter"],
                },
                {
                    "schema_id": "P1L15_no_param_memory_drive/v1",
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
                "schema_id": "P1L15_resume_from_memory_drive/v1",
                "action_id": "action::text_reread",
                "actuator_id": action_actuator_id("action::text_reread", "actuator::text_editor"),
                "drive_delta": 0.18,
                "params": {"reason": "short_term_recall_resumed_draft_review"},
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
        event_tick = int((event or {}).get("tick_index", 0) or 0)
        task_order = sorted(
            [key for key in TASKS if key not in completed],
            key=lambda key: (abs(event_tick - (4000 + TASKS[key].mark_tick)), -TASKS[key].mark_tick),
        )
        for task_key in task_order:
            if task_key in completed:
                continue
            task = TASKS[task_key]
            if f"task::{task.key}" in labels or f"task::{task.label}" in labels or task.target_text in labels or task.initial_text in labels:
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
        return {"available": False, "policy": "not_in_multi_error_recall_window"}
    if not any(str(row.get("action_id", "") or "") in MEMORY_ACTIONS for row in selected_actions):
        return {"available": False, "policy": "no_recent_context_action_selected"}
    cues = [str(label or "") for label in list(continuity_cues or []) if str(label or "")]
    return window.recall(
        tick_index=tick_index,
        cues=cues,
        limit=7,
        horizon_ticks=150,
        reason=("P1L15_multi_error_recall:cued" if cues else "P1L15_multi_error_recall:no_param"),
    )


def _phase_feelings(*, phase: str, base: dict, window_trace: dict, recall: dict, support: float) -> dict:
    channels = dict((base or {}).get("channels", {}) or {})
    unfinished = max([float(row.get("strength", 0.0) or 0.0) for row in list((window_trace.get("unfinished", {}) or {}).get("top", []) or [])] or [0.0])
    if phase.startswith("familiar"):
        channels["familiarity"] = max(float(channels.get("familiarity", 0.0) or 0.0), 0.52)
        channels["pressure"] = min(float(channels.get("pressure", 0.0) or 0.0), 0.08)
        channels["surprise"] = min(float(channels.get("surprise", 0.0) or 0.0), 0.06)
    if phase.startswith("interrupt"):
        channels["surprise"] = max(float(channels.get("surprise", 0.0) or 0.0), 0.64)
        channels["pressure"] = max(float(channels.get("pressure", 0.0) or 0.0), 0.58)
        channels["dissonance"] = max(float(channels.get("dissonance", 0.0) or 0.0), 0.24)
        channels["attention_capture"] = max(float(channels.get("attention_capture", 0.0) or 0.0), 0.70)
    if phase.startswith("quiet_recall"):
        channels["unfinished_strength"] = max(float(channels.get("unfinished_strength", 0.0) or 0.0), min(1.0, unfinished))
        channels["boredom"] = max(float(channels.get("boredom", 0.0) or 0.0), 0.18)
        channels["fulfillment"] = max(float(channels.get("fulfillment", 0.0) or 0.0), 0.10 if recall.get("available") else 0.0)
        channels["pressure"] = max(0.0, float(channels.get("pressure", 0.0) or 0.0) * 0.46)
    if phase.startswith("resume_recalled"):
        channels["unfinished_strength"] = max(float(channels.get("unfinished_strength", 0.0) or 0.0), min(0.72, unfinished))
        channels["grasp"] = max(float(channels.get("grasp", 0.0) or 0.0), 0.44)
    if support > 0.0:
        channels["dissonance"] = max(float(channels.get("dissonance", 0.0) or 0.0), min(1.0, 0.14 + support * 0.46))
    return {"channels": {key: _round4(value) for key, value in channels.items()}}


def _train_revision_planner() -> tuple[ActionConsequencePlanner, dict[str, dict]]:
    planner = _planner()
    stages: dict[str, dict] = {}
    for spec in _training_specs():
        stages[spec.label] = _run_p1l9_stage(planner=planner, spec=spec)
    return planner, stages


def _seed_task_if_needed(actuators: dict[str, TextActionActuator], seeded: set[str], task: P1L15TaskSpec) -> None:
    if task.key in seeded:
        return
    _seed_visible_draft(actuators[task.key], text=task.initial_text, tick_offset=4000 + task.seed_tick)
    seeded.add(task.key)


def _run_teacher_off_long_stage(*, planner: ActionConsequencePlanner) -> dict:
    actuators = {key: TextActionActuator(max_visible_buffer=128) for key in TASKS}
    window = ShortTermMemoryWindow(
        history_limit=180,
        max_age_ticks=180,
        fatigue_step=0.16,
        fatigue_decay=0.82,
        unfinished_decay=0.982,
        default_recall_limit=7,
    )
    rows: list[dict] = []
    seeded: set[str] = set()
    completed: set[str] = set()
    active_task = ""
    recalled_task = ""
    unfinished_marks: dict[str, dict] = {}
    resolve_traces: dict[str, dict] = {}
    committed_texts: dict[str, str] = {}
    recall_ticks: list[int] = []
    recall_ticks_by_task = {key: [] for key in TASKS}
    reread_ticks_by_task = {key: [] for key in TASKS}
    edit_ticks_by_task = {key: [] for key in TASKS}
    operation_order_by_task = {key: [] for key in TASKS}
    commit_ticks_by_task = {key: [] for key in TASKS}
    interrupt_attention_ticks_by_event = {key: [] for key in TASKS}
    familiar_background_ticks: list[int] = []
    familiar_attention_capture_ticks: list[int] = []
    parameter_event_count = 0
    parameter_learning_count = 0
    parameter_memory_bias_seen = False
    outcome_memory_seen = False

    def current_task_for_phase(phase: str) -> str:
        seed_task = _phase_seed_task(phase)
        if seed_task:
            return seed_task
        interrupt_task = _phase_interrupt_task(phase)
        if interrupt_task:
            return interrupt_task
        if phase.startswith("resume_recalled"):
            return recalled_task
        return active_task if _phase_holds_text_surface(phase) else ""

    for local_tick in range(270):
        tick_index = 4000 + local_tick
        phase = _phase_for_tick(local_tick)
        seed_task_key = _phase_seed_task(phase)
        if seed_task_key:
            _seed_task_if_needed(actuators, seeded, TASKS[seed_task_key])
            active_task = seed_task_key
        task_key = current_task_for_phase(phase)
        task = TASKS.get(task_key) if task_key else None
        actuator = actuators.get(task_key) if task_key else None
        visible_before = actuator.visible_text() if actuator is not None else ""

        state_items = _curriculum_memory_items(_curriculum_blocks())
        for key, candidate_task in TASKS.items():
            state_items.extend(_task_context_items(candidate_task, active=key == task_key))
            state_items.extend(_wrap_task_context_items(actuators[key].short_term_context_items(), task=candidate_task, active=key == task_key))

        familiar_items = _familiar_items(local_tick, phase)
        if familiar_items:
            familiar_background_ticks.append(local_tick)
            state_items.extend(familiar_items)
        interrupt_task_key = _phase_interrupt_task(phase)
        interrupt_task = TASKS.get(interrupt_task_key) if interrupt_task_key else None
        interrupt_items = _interrupt_items(task=interrupt_task, local_tick=local_tick) if interrupt_task else []
        state_items.extend(interrupt_items)

        source_kind = "sensory_interrupt" if phase.startswith("interrupt") else ("sensory_familiar_background" if phase.startswith("familiar") else "thought")
        modality = "multimodal_interrupt" if phase.startswith("interrupt") else ("multimodal_familiar_background" if phase.startswith("familiar") else "thought")
        observe_trace = _observe_short_term(window, tick_index=tick_index, items=state_items, phase=phase, source_kind=source_kind, modality=modality)

        if task and local_tick >= task.mark_tick and task.key not in unfinished_marks and task.key not in completed:
            unfinished_marks[task.key] = window.mark_unfinished(
                tick_index=tick_index,
                labels=_task_labels(task),
                successor_labels=[f"text::{task.target_text}", "action::text_reread", "action::text_replace", "action::text_commit"],
                reason=f"task_{task.key}_interrupted_before_revision",
                strength=task.unfinished_strength,
            )

        window_trace_before = window.trace(tick_index=tick_index)
        opportunity_items: list[dict] = []
        if task and actuator is not None and task.key not in completed and _phase_holds_text_surface(phase):
            opportunity_items = _opportunity_state_items(
                visible_text=visible_before,
                imagined_text=task.target_text,
                support_scale=task.support_scale,
                source="multi_error_cstar_alignment_proxy",
            )
            state_items.extend(opportunity_items)
        top_support = max([float((item.get("anchor_meta", {}) or {}).get("support", 0.0) or 0.0) for item in opportunity_items] or [0.0])
        base_feelings = _cognitive_feelings(
            visible_text=visible_before,
            target_text=task.target_text if task else "",
            opportunity_count=len(opportunity_items),
            support=top_support,
        )
        feelings = _phase_feelings(phase=phase, base=base_feelings, window_trace=window_trace_before, recall={}, support=top_support)
        innate_biases: list[dict] = []
        if interrupt_task:
            innate_biases.extend(_interrupt_biases(task=interrupt_task, local_tick=local_tick))
        innate_biases.extend(_context_biases(phase=phase, active_task=task_key, recalled=bool(recalled_task == task_key)))

        short_term_readback = window.recall(tick_index=tick_index, cues=[], limit=7, horizon_ticks=150, reason="P1L15_planner_peek_no_fatigue", update_fatigue=False)
        trace = planner.plan(
            tick_index=tick_index,
            state_snapshot_items=state_items,
            fast_bn=[],
            fast_cn=[],
            slow_bn=[],
            slow_cn=[],
            cognitive_feelings=feelings,
            rhythm_trace={"channels": {}},
            time_trace={"channels": {}},
            innate_action_biases=innate_biases,
            short_term_memory_readback=short_term_readback,
            memory_action_drive_gain=0.38,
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
            continuity_cues = _task_labels(TASKS[recalled_task])
        recall = _recall_trace_for_selected(
            window,
            tick_index=tick_index,
            selected_actions=selected,
            phase=phase,
            continuity_cues=continuity_cues[:10],
        )
        recalled_labels = _labels_from_recall(recall)
        recalled_now = _task_from_recall(recall, completed)
        if recall.get("available"):
            recall_ticks.append(local_tick)
        if recalled_now:
            recalled_task = recalled_now
            active_task = recalled_now
            task_key = recalled_now
            task = TASKS[task_key]
            actuator = actuators[task_key]
            visible_before = actuator.visible_text()
            recall_ticks_by_task[task_key].append(local_tick)
        if phase.startswith("resume_recalled") and recalled_task:
            task_key = recalled_task
            task = TASKS[task_key]
            actuator = actuators[task_key]
            visible_before = actuator.visible_text()
        elif phase.startswith("resume_recalled") and not recalled_task:
            task_key = ""
            task = None
            actuator = None
            visible_before = ""
        feelings = _phase_feelings(phase=phase, base=feelings, window_trace=window.trace(tick_index=tick_index, last_recall=recall), recall=recall, support=top_support)

        selected_for_actuator = [dict(row) for row in selected]
        if actuator is not None and task is not None and task.key not in completed:
            text_output = actuator.step(
                tick_index=tick_index,
                input_text="",
                selected_actions=selected_for_actuator,
                fast_cn=[],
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
            if task_key and event_type in {"reread", "insert", "delete", "replace", "commit"}:
                operation_order_by_task[task_key].append(event_type)
            if task_key and event_type == "reread":
                reread_ticks_by_task[task_key].append(local_tick)
            if task_key and event_type in {"insert", "delete", "replace"}:
                edit_ticks_by_task[task_key].append(local_tick)
            if event_type == "commit" and task_key:
                committed_texts[task_key] = str(event.get("token", "") or "")
                commit_ticks_by_task[task_key].append(local_tick)
                if str(event.get("token", "") or "") == TASKS[task_key].target_text:
                    completed.add(task_key)
                    resolve_traces[task_key] = window.resolve_unfinished(
                        tick_index=tick_index,
                        labels=_task_labels(TASKS[task_key]),
                        reason=f"task_{task_key}_multi_error_revision_closed",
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
                "schema_id": "P1L15_tick_trace/v1",
                "local_tick": local_tick,
                "tick_index": tick_index,
                "seconds": _round4(local_tick * 0.1),
                "phase": phase,
                "active_task": task_key,
                "recalled_task": recalled_task,
                "completed_tasks": sorted(completed),
                "visible_text_by_task_before": {key: actuators[key].visible_text() if key != task_key else visible_before for key in TASKS},
                "visible_text_by_task": {key: actuators[key].visible_text() for key in TASKS},
                "target_text_by_task": {key: spec.target_text for key, spec in TASKS.items()},
                "initial_text_by_task": {key: spec.initial_text for key, spec in TASKS.items()},
                "distance_by_task": {key: _text_distance(actuators[key].visible_text(), TASKS[key].target_text) for key in TASKS},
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
                "notes": _tick_notes(phase=phase, active_task=task_key, selected_ids=selected_ids, events=events, recall=recall, recalled_now=recalled_now, resolve_traces=resolve_traces, opportunity_items=opportunity_items),
            }
        )
        if completed == set(TASKS) and local_tick >= 170:
            break

    all_commit_events = _commit_events(rows)
    target_values = {spec.target_text for spec in TASKS.values()}
    final_commit_events = [
        dict(event, task_key=task_key)
        for task_key, spec in TASKS.items()
        for event in all_commit_events
        if str(event.get("token", "") or "") == spec.target_text
    ]
    premature_commit_events = [event for event in all_commit_events if str(event.get("token", "") or "") not in target_values]
    return {
        "schema_id": "P1L15_multi_error_multitask_teacher_off_stage/v1",
        "label": "teacher_off_multi_error_multitask_revision",
        "mode": "off",
        "meaning": "teacher-off 长 episode: 多个未完成草稿、多种错法、短期记忆回想、回读、局部修订和内部提交。",
        "targets": {key: spec.target_text for key, spec in TASKS.items()},
        "initial_text_by_task": {key: spec.initial_text for key, spec in TASKS.items()},
        "error_kind_by_task": {key: spec.error_kind for key, spec in TASKS.items()},
        "final_visible_text_by_task": {key: actuators[key].visible_text() for key in TASKS},
        "committed_text_by_task": committed_texts,
        "exact_targets": {key: committed_texts.get(key, "") == spec.target_text for key, spec in TASKS.items()},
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
        "reread_ticks_by_task": reread_ticks_by_task,
        "edit_ticks_by_task": edit_ticks_by_task,
        "operation_order_by_task": operation_order_by_task,
        "commit_ticks_by_task": commit_ticks_by_task,
        "interrupt_attention_ticks_by_event": interrupt_attention_ticks_by_event,
        "familiar_background_ticks": familiar_background_ticks,
        "familiar_attention_capture_ticks": familiar_attention_capture_ticks,
        "final_commit_events": final_commit_events,
        "premature_commit_events": premature_commit_events,
        "premature_commit_ticks": [int(event.get("tick_index", 0) or 0) - 4000 for event in premature_commit_events],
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
) -> list[str]:
    notes: list[str] = []
    if phase.startswith("familiar"):
        notes.append("熟悉背景进入状态场, 但认知压接近 0")
    if phase.startswith("interrupt"):
        notes.append("突发输入产生注意抢占, 暂时压住文本提交/续写")
    if opportunity_items:
        top = dict((opportunity_items[0].get("anchor_meta", {}) or {}))
        notes.append(f"虚实不一致形成修订机会: {top.get('operation')} {top.get('conflict_kind')}")
    if MEMORY_ACTIONS & set(selected_ids):
        notes.append("触发短期记忆回想动作")
    if recall.get("available"):
        notes.append("短期记忆返回近期片段, 不是新外源输入")
    if recalled_now:
        notes.append(f"本 tick 回想更偏向任务 {recalled_now}")
    for event in events:
        event_type = str(event.get("event_type", "") or "")
        if event_type == "reread":
            notes.append(f"任务 {active_task} 回读当前草稿")
        elif event_type == "insert":
            notes.append(f"任务 {active_task} 插入 `{event.get('token', '')}`")
        elif event_type == "delete":
            notes.append(f"任务 {active_task} 删除 `{event.get('token', '')}`")
        elif event_type == "replace":
            notes.append(f"任务 {active_task} 替换 `{event.get('from_token', '')}` -> `{event.get('to_token', '')}`")
        elif event_type == "commit":
            notes.append(f"任务 {active_task} 内部提交并清空可见文本框")
    for task_key, trace in resolve_traces.items():
        if trace.get("tick_index") and any(event.get("event_type") == "commit" for event in events):
            notes.append(f"任务 {task_key} 闭合后削弱未完成痕迹")
    return notes[:9]


def _representative_ticks(rows: list[dict]) -> list[int]:
    picks: list[int] = []
    predicates = [
        lambda row: row.get("phase") == "task_A_draft_seen" and row.get("visible_text_by_task", {}).get("A"),
        lambda row: row.get("phase") == "interrupt_A" and row.get("interrupt_items"),
        lambda row: row.get("phase") == "task_B_draft_seen" and row.get("visible_text_by_task", {}).get("B"),
        lambda row: row.get("phase") == "interrupt_B" and row.get("interrupt_items"),
        lambda row: row.get("phase") == "task_C_draft_seen" and row.get("visible_text_by_task", {}).get("C"),
        lambda row: row.get("phase") == "interrupt_C" and row.get("interrupt_items"),
        lambda row: row.get("short_term", {}).get("recalled_task_now") in {"A", "B", "C"},
        lambda row: any(str(event.get("event_type", "") or "") in {"insert", "delete", "replace"} for event in row.get("text_events", [])),
        lambda row: any(str(event.get("event_type", "") or "") == "commit" for event in row.get("text_events", [])),
    ]
    for predicate in predicates:
        for row in rows:
            tick = int(row.get("local_tick", 0) or 0)
            if predicate(row) and tick not in picks:
                picks.append(tick)
                break
    return picks[:12]


def _humanlike_details(rows: list[dict]) -> list[dict]:
    details = []
    for row in rows:
        notes = list(row.get("notes", []) or [])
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


def _parameter_record_counts_from_stage(stage: dict) -> dict[str, int]:
    rows = list(stage.get("rows", []) or [])
    if not rows:
        return {}
    parameter_memory = dict((rows[-1].get("drive_state", {}) or {}).get("parameter_memory", {}) or {})
    records_by_action = {
        str(estimate.get("action_id", "") or ""): list(estimate.get("records", []) or [])
        for estimate in list(parameter_memory.get("estimates", []) or [])
    }
    return {action: len(records) for action, records in records_by_action.items()}


def _operation_coverage(stage: dict) -> dict[str, int]:
    return {
        operation: sum(1 for rows in dict(stage.get("operation_order_by_task", {}) or {}).values() for value in rows if value == operation)
        for operation in ("insert", "delete", "replace", "reread", "commit")
    }


def _build_payload(output_root: Path) -> dict:
    planner, training_stages = _train_revision_planner()
    long_stage = _run_teacher_off_long_stage(planner=planner)
    rows = list(long_stage.get("rows", []) or [])
    operation_coverage = _operation_coverage(long_stage)
    parameter_counts = _parameter_record_counts_from_stage(long_stage)
    pass_conditions = {
        "training_feedback_only_stages_all_exact": all(bool(stage.get("exact_target", False)) for stage in training_stages.values()),
        "teacher_off_no_action_bias": long_stage["teacher_action_bias_count"] == 0,
        "teacher_off_no_state_hint": long_stage["teacher_state_item_count"] == 0,
        "teacher_off_no_feedback": long_stage["teacher_feedback_count"] == 0,
        "three_unfinished_marks_stored": all((long_stage.get("unfinished_marks", {}).get(key, {}) or {}).get("stored") for key in TASKS),
        "all_tasks_final_commit_matches": all(long_stage.get("committed_text_by_task", {}).get(key) == task.target_text for key, task in TASKS.items()),
        "all_tasks_reread_before_first_edit": all(_reread_before_first_edit(_first_ticks_for_task(long_stage, key)) for key in TASKS),
        "insert_delete_replace_all_observed": all(operation_coverage.get(operation, 0) > 0 for operation in ("insert", "delete", "replace")),
        "no_premature_non_target_commit": not bool(long_stage.get("premature_commit_events")),
        "commit_clears_visible_text_buffer": all(
            str(event.get("visible_text_after", "not-empty") or "") == "" and bool(event.get("clear_after_commit", False))
            for event in long_stage.get("final_commit_events", [])
        ),
        "familiar_background_does_not_capture_attention": bool(long_stage.get("familiar_background_ticks")) and not bool(long_stage.get("familiar_attention_capture_ticks")),
        "interrupts_capture_attention": all(long_stage.get("interrupt_attention_ticks_by_event", {}).get(key) for key in TASKS),
        "no_param_recall_visible": any(
            row.get("phase", "").startswith("quiet_recall")
            and str(row.get("short_term", {}).get("recall", {}).get("reason", "")).endswith(":no_param")
            for row in rows
        ),
        "recall_recovers_at_least_two_tasks": sum(1 for ticks in long_stage.get("recall_ticks_by_task", {}).values() if ticks) >= 2,
        "trace_has_learned_memory_signal": bool(long_stage.get("parameter_memory_bias_seen") or long_stage.get("outcome_memory_seen")),
        "parameter_records_all_edit_types": all(parameter_counts.get(f"action::text_{operation}", 0) > 0 for operation in ("insert", "delete", "replace")),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    return {
        "schema_id": "p1l15_multi_error_multitask_revision_teacher_off/v1",
        "title": "APV2.1 P1-L-15 多任务多错法草稿修订 teacher-off 长场景",
        "artifact_id": ARTIFACT_ID,
        "teacher_boundary": {
            "training": "P1-L-9 style feedback-only curriculum is used before the long episode",
            "teacher_off_long_episode": "no action_bias, no teacher state_items, no teacher feedback",
            "target_text_scope": "controlled evaluator and C* alignment proxy only; not an action executor",
            "unfinished_boundary": "soft short-term-memory bias, not a hidden task queue",
            "text_commit_scope": "internal draft closure trace, not real network send",
        },
        "philosophy": {
            "all_sa_first_class": "draft surfaces, visual/audio prompts, feelings, actions, feedback, recall and sent-memory traces remain ordinary state-field material",
            "not_spellchecker": "no typo dictionary, no grammar checker, no direct database rewrite",
            "learned_bias_not_rule": "prior feedback changes outcome/parameter memory; teacher-off behavior still competes tick by tick",
            "humanlike_tick_window": "1 tick ~= 0.1s; this is judged over a multi-second episode",
        },
        "plain_explanation": (
            "这轮像一个人同时有三份写得不太对的草稿: 有的少字, 有的多字, 有的位置词错, 有的顺序不顺。"
            "老师先只用奖惩教过“回读后再修”的经验, 最终长场景里老师完全关闭。AP 被几次突发输入打断后, "
            "需要自己想起没做完的草稿, 看一眼当前文本, 觉得哪里和想象中的更好版本不一致, 再用已学过的带参编辑动作修好并提交。"
        ),
        "curriculum": {
            "training_stage_labels": list(training_stages.keys()),
            "teacher_mode": "feedback_only_before_long_episode",
            "taught_operations": ["reread", "insert", "delete", "replace", "commit"],
            "not_taught_as_final_answers": [task.target_text for task in TASKS.values()],
        },
        "stages": {
            **training_stages,
            "teacher_off_multi_error_multitask_revision": long_stage,
        },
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
            "initial_text_by_task": long_stage.get("initial_text_by_task", {}),
            "error_kind_by_task": long_stage.get("error_kind_by_task", {}),
            "committed_text_by_task": long_stage.get("committed_text_by_task", {}),
            "operation_order_by_task": long_stage.get("operation_order_by_task", {}),
            "operation_coverage": operation_coverage,
            "commit_ticks_by_task": long_stage.get("commit_ticks_by_task", {}),
            "recall_ticks_by_task": long_stage.get("recall_ticks_by_task", {}),
            "reread_ticks_by_task": long_stage.get("reread_ticks_by_task", {}),
            "edit_ticks_by_task": long_stage.get("edit_ticks_by_task", {}),
            "unfinished_marks": long_stage.get("unfinished_marks", {}),
            "resolve_traces": long_stage.get("resolve_traces", {}),
            "interrupt_attention_ticks_by_event": long_stage.get("interrupt_attention_ticks_by_event", {}),
            "familiar_background_ticks": long_stage.get("familiar_background_ticks", []),
            "familiar_attention_capture_ticks": long_stage.get("familiar_attention_capture_ticks", []),
            "premature_commit_ticks": long_stage.get("premature_commit_ticks", []),
            "teacher_off_action_bias_count": long_stage["teacher_action_bias_count"],
            "teacher_off_state_item_count": long_stage["teacher_state_item_count"],
            "teacher_off_feedback_count": long_stage["teacher_feedback_count"],
            "parameter_record_counts": parameter_counts,
            "representative_ticks": long_stage.get("representative_ticks", []),
            "humanlike_highlights": _public_highlights(long_stage),
            "honest_limits": [
                "这是受控长场景实验, 不是开放世界桌宠完成态。",
                "C* alignment proxy 只把虚实不一致做成状态场材料, 不执行编辑。",
                "teacher-off 长场景无教师提示/奖惩, 但此前训练阶段已用只奖惩形成经验。",
                "短期记忆中的未完成痕迹是可衰减的回想偏置, 不是任务队列, 也不会强制固定顺序执行。",
                "内部 commit 是草稿闭合 trace, 不是现实网络发送。",
            ],
        },
    }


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


def _public_highlights(stage: dict) -> list[str]:
    committed = dict(stage.get("committed_text_by_task", {}) or {})
    return [
        f"teacher-off 最终内部提交: A=`{committed.get('A', '')}`, B=`{committed.get('B', '')}`, C=`{committed.get('C', '')}`。",
        f"初始错稿: {stage.get('initial_text_by_task', {})}。",
        f"错法覆盖: {stage.get('error_kind_by_task', {})}。",
        f"操作序列: {stage.get('operation_order_by_task', {})}。",
        f"熟悉背景 tick: {stage.get('familiar_background_ticks', [])}; 背景抢注意 tick: {stage.get('familiar_attention_capture_ticks', [])}。",
        f"突发注意 tick: {stage.get('interrupt_attention_ticks_by_event', {})}。",
        f"回想 tick by task: {stage.get('recall_ticks_by_task', {})}; commit tick by task: {stage.get('commit_ticks_by_task', {})}。",
        "修订来自回读后的 text_revision_opportunity、参数记忆、行动后果记忆和同参疲劳共同竞争, 不是固定答案脚本。",
    ]


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-L-15 多任务多错法草稿修订 teacher-off 长场景",
        "",
        "## 核心结果",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- 初始错稿: `{summary.get('initial_text_by_task')}`",
        f"- 目标文本: `{summary.get('targets')}`",
        f"- 最终内部提交: `{summary.get('committed_text_by_task')}`",
        f"- 操作序列: `{summary.get('operation_order_by_task')}`",
        f"- teacher-off 教师信号: action_bias={summary.get('teacher_off_action_bias_count')}, state_items={summary.get('teacher_off_state_item_count')}, feedback={summary.get('teacher_off_feedback_count')}",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", "")),
        "",
        "## 教育设计",
        "",
        "- 训练阶段沿用 P1-L-9: 教师只在行动之后给奖惩, 不给 text_insert/text_delete/text_replace 参数。",
        "- 长场景阶段 teacher-off: 教师完全关闭, 没有 action_bias、state_items 或 feedback。",
        "- 考题不是训练原句: 三份错稿组合了少字、多字、位置词错误、顺序不顺、尾部冗余。",
        "- 短期记忆中的未完成痕迹只提供回想偏置, 不是任务队列; 它会衰减、疲劳, 也可能被新的输入压过。",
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
    stage = dict((payload.get("stages", {}) or {}).get("teacher_off_multi_error_multitask_revision", {}) or {})
    rows = list(stage.get("rows", []) or [])
    rep_ticks = set(int(tick) for tick in list(summary.get("representative_ticks", []) or []))
    cards = "".join(
        f"<div class='card'><div class='label'>任务 {key}</div><div class='value'>{_html_escape(summary.get('committed_text_by_task', {}).get(key, ''))}</div>"
        f"<p>初始: <code>{_html_escape(summary.get('initial_text_by_task', {}).get(key, ''))}</code></p>"
        f"<p>{_html_escape(summary.get('error_kind_by_task', {}).get(key, ''))}</p></div>"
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
  <title>APV2.1 P1-L-15 多任务多错法草稿修订</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei","Segoe UI",sans-serif; background:#f6f8fb; color:#172033; }}
    header {{ padding:38px 44px 26px; background:#173531; color:white; }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    main {{ max-width:1240px; margin:0 auto; padding:24px; }}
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
  </style>
</head>
<body>
  <header>
    <h1>APV2.1 P1-L-15 多任务多错法草稿修订</h1>
    <p>{_html_escape(payload.get('plain_explanation', ''))}</p>
  </header>
  <main>
    <section class="grid">
      <div class="card"><div class="label">总体验收</div><div class="value">{'PASS' if summary.get('passed') else 'FAIL'}</div><p>teacher-off long episode</p></div>
      {cards}
    </section>
    <section><h2>它证明了什么</h2><ul>{highlights}</ul></section>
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
    metric_font = _summary_font(28)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill=(23, 53, 49))
    draw.text((46, 30), "APV2.1 P1-L-15 多任务多错法草稿修订", fill=(255, 255, 255), font=title_font)
    draw.text((48, 84), "teacher-off: 回想未完成草稿 -> 回读 -> 局部修订 -> 内部提交", fill=(211, 231, 225), font=small_font)
    x = 44
    for key in ("A", "B", "C"):
        value = str(summary.get("committed_text_by_task", {}).get(key, ""))
        initial = str(summary.get("initial_text_by_task", {}).get(key, ""))
        draw.rounded_rectangle((x, 150, x + 380, 270), radius=8, fill=(255, 255, 255), outline=(218, 226, 238), width=2)
        draw.text((x + 20, 170), f"任务 {key}: {initial}", fill=(88, 101, 124), font=small_font)
        for idx, line in enumerate(_wrap_text(draw, value, metric_font, 330)[:2]):
            draw.text((x + 20, 202 + idx * 32), line, fill=(24, 116, 103), font=metric_font)
        x += 410
    y = 316
    draw.text((48, y), "拟人证据链", fill=(17, 32, 51), font=body_font)
    y += 38
    for text in list(summary.get("humanlike_highlights", []) or [])[:7]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((68, y), line, fill=(35, 49, 72), font=small_font)
            y += 27
    footer = f"passed={summary.get('passed')} | teacher_off_bias={summary.get('teacher_off_action_bias_count')} | ops={summary.get('operation_coverage')}"
    draw.rounded_rectangle((44, 640, 1236, 688), radius=8, fill=(255, 255, 255), outline=(218, 226, 238))
    draw.text((68, 655), footer, fill=(90, 103, 124), font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_p1l15_multi_error_multitask_revision_teacher_off(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    json_path = output_root / "p1l15_multi_error_multitask_revision_teacher_off_latest.json"
    html_path = output_root / "APV21_P1L15_multi_error_multitask_revision_teacher_off.html"
    md_path = output_root / "APV21_P1L15_multi_error_multitask_revision_teacher_off.md"
    png_path = output_root / "APV21_P1L15_summary.png"
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "html": str(html_path.resolve()),
        "markdown": str(md_path.resolve()),
        "summary_png": str(png_path.resolve()),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(_html(payload), encoding="utf-8")
    md_path.write_text(_markdown(payload), encoding="utf-8")
    _summary_png(payload, png_path)
    return payload


if __name__ == "__main__":
    print(json.dumps(run_p1l15_multi_error_multitask_revision_teacher_off()["summary"], ensure_ascii=False, indent=2))
