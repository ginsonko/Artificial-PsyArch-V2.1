from __future__ import annotations

import base64
import json
import math
import struct
import tempfile
import wave
from dataclasses import dataclass
from difflib import SequenceMatcher
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from core.action import ActionConsequencePlanner, TextActionActuator
from core.action.registry import action_actuator_id
from education import LLMTeacherConfig
from education.intervention import normalize_education_intervention
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.observatory_multimodal_overlay_reconstruction import _audio_payload, _vision_payload
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS, _candidate_rows, _planner, _round4, _selected_ids
from experiments.p1l3_multi_building_block_generalization import (
    _block_index,
    _curriculum_blocks,
    _curriculum_memory_items,
    _split_chars,
)
from experiments.p1l8_open_draft_revision import (
    _cognitive_feelings,
    _merge_feedback,
    _observed_feedback,
    _opportunity_state_items,
    _reread_before_first_edit,
    _seed_visible_draft,
    _text_distance,
)


ROOT = Path(__file__).resolve().parents[1]
TEXT_EDIT_ACTIONS = {"action::text_insert", "action::text_delete", "action::text_replace"}
PARAMETER_KEYS = {"cursor", "span", "token", "new_text", "candidate_text", "from_text", "action_id", "actuator_id"}


@dataclass(frozen=True)
class P1L10StageSpec:
    label: str
    mode: str
    color_block: str
    object_block: str
    position_block: str
    audio_phrase: str
    visual_objects: list[dict]
    tick_offset: int
    support_scale: float = 0.82
    max_ticks: int = 64
    train_feedback: bool = True
    allow_teacher_feedback: bool = True
    teacher_strength: float = 0.0
    slip_plan_index: int = -1
    slip_token: str = ""
    extra_tail: str = ""
    meaning: str = ""


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _block_text(block_by_id: dict[str, dict], block_id: str) -> str:
    block = dict(block_by_id[str(block_id)])
    return "".join(str(token) for token in list(block.get("tokens", []) or []) if str(token))


def _target_from_stage(spec: P1L10StageSpec, block_by_id: dict[str, dict]) -> str:
    return "".join(
        _block_text(block_by_id, block_id)
        for block_id in (spec.color_block, spec.object_block, spec.position_block)
        if block_id
    )


def _phrase_plan(spec: P1L10StageSpec, block_by_id: dict[str, dict]) -> list[dict]:
    plan: list[dict] = []
    for role, block_id in [
        ("color", spec.color_block),
        ("object", spec.object_block),
        ("position", spec.position_block),
    ]:
        if not block_id:
            continue
        block = block_by_id[block_id]
        for index, token in enumerate(list(block.get("tokens", []) or [])):
            plan.append(
                {
                    "token": str(token),
                    "source_block": block_id,
                    "source_role": role,
                    "token_index_in_block": index,
                    "teaching_example": str(block.get("teaching_example", "") or ""),
                }
            )
    return plan


def _predicted_text_distribution(token: str, *, strength: float, source_block: str = "", alternatives: list[tuple[str, float]] | None = None) -> list[dict]:
    rows = []
    if token:
        rows.append((token, float(strength)))
    rows.extend(list(alternatives or []))
    return [
        {
            "predicted_items": [
                {
                    "sa_label": f"text::{item_token}",
                    "display_text": item_token,
                    "virtual_energy": _round4(energy),
                    "anchor_meta": {
                        "schema_id": "p1l10_multimodal_successor_token/v1",
                        "source_block": source_block,
                    },
                }
                for item_token, energy in rows
                if item_token
            ]
        }
    ]


def _expected_step_for_visible(
    *,
    visible_text: str,
    target_text: str,
    plan: list[dict],
    extra_tail: str,
) -> dict:
    visible = str(visible_text or "")
    target = str(target_text or "")
    if len(visible) < len(target):
        index = len(visible)
        if 0 <= index < len(plan):
            strength = max(0.66, 0.86 - index * 0.018)
            return {**dict(plan[index]), "plan_index": index, "strength": _round4(strength)}
    if visible == target and extra_tail:
        return {
            "token": str(extra_tail),
            "source_block": "habit_tail_extra",
            "source_role": "habit_tail",
            "token_index_in_block": 0,
            "plan_index": len(plan),
            "strength": 0.56,
        }
    return {}


def _revision_items_for_visible(*, visible_text: str, imagined_text: str, support_scale: float, source: str) -> list[dict]:
    visible = str(visible_text or "")
    imagined = str(imagined_text or "")
    if not visible or visible == imagined:
        return []
    if imagined.startswith(visible) and len(visible) < len(imagined):
        # A clean prefix is ordinary continuation pressure, not a revision
        # pressure. This keeps the experiment from turning C* proxy into a
        # scripted sentence editor while AP is still writing the sentence.
        return []
    return _opportunity_state_items(
        visible_text=visible,
        imagined_text=imagined,
        support_scale=float(support_scale),
        source=source,
    )


def _scene_state_items(spec: P1L10StageSpec, block_by_id: dict[str, dict], *, target_text: str) -> list[dict]:
    items: list[dict] = [
        {
            "sa_label": f"vision_scene::{spec.label}",
            "display_text": f"scene:{spec.label}",
            "family": "vision_scene",
            "source_type": "vision",
            "real_energy": 0.58,
            "cognitive_pressure": 0.16,
            "anchor_meta": {
                "schema_id": "p1l10_multimodal_scene/v1",
                "scene_label": spec.label,
                "contains_audio": True,
                "contains_visual": True,
                "full_answer_not_taught_by_teacher": True,
            },
        },
        {
            "sa_label": f"audio_phrase::{spec.label}",
            "display_text": spec.audio_phrase,
            "family": "audio_event",
            "source_type": "audio_semantic",
            "real_energy": 0.48,
            "cognitive_pressure": 0.14,
            "reconstruction_payload": _audio_payload("banana" if "banana" in spec.object_block else "apple"),
            "anchor_meta": {
                "schema_id": "p1l10_audio_phrase_state/v1",
                "phrase": spec.audio_phrase,
                "semantic_role": "task_cue",
                "input_is_external_audio": True,
                "inner_audio_must_reconstruct_from_state_pool": True,
            },
        },
        {
            "sa_label": f"task::describe_multimodal_scene::{spec.label}",
            "display_text": "describe current multimodal scene",
            "family": "task",
            "source_type": "task_anchor",
            "real_energy": 0.36,
            "cognitive_pressure": 0.10,
            "anchor_meta": {
                "schema_id": "p1l10_multimodal_task_anchor/v1",
                "target_labels": _target_component_labels(spec, block_by_id),
                "strictness": 0.62,
                "task_from_external_scene": True,
                "target_text_not_action_param": True,
            },
        },
    ]
    for obj in list(spec.visual_objects or []):
        if not isinstance(obj, dict):
            continue
        role = str(obj.get("role", "object") or "object")
        energy = float(obj.get("energy", 0.34) or 0.34)
        object_block = str(obj.get("object_block", "") or "")
        color_block = str(obj.get("color_block", "") or "")
        shape = "banana" if "banana" in object_block else "apple"
        rgb = _rgb_for_color_block(color_block)
        items.append(
            {
                "sa_label": str(obj.get("label", "") or f"vision_obj::{role}"),
                "display_text": role,
                "family": "vision_object",
                "source_type": "vision",
                "real_energy": _round4(energy),
                "cognitive_pressure": _round4(0.08 + max(0.0, energy - 0.35) * 0.20),
                "reconstruction_payload": _vision_payload(shape=shape, rgb=rgb),
                "anchor_meta": {"schema_id": "p1l10_visual_object/v1", **dict(obj)},
            }
        )
        for source_role, key_name in [("color", "color_block"), ("object", "object_block"), ("position", "position_block")]:
            block_id = str(obj.get(key_name, "") or "")
            if not block_id:
                continue
            block = block_by_id[block_id]
            source_items = list(block.get("source_items", []) or [])
            label = str(source_items[0] if source_items else block_id)
            items.append(
                {
                    "sa_label": label,
                    "display_text": source_role,
                    "family": source_role,
                    "source_type": "vision_semantic",
                    "real_energy": _round4(max(0.12, energy * (0.70 if role == "target" else 0.42))),
                    "anchor_meta": {
                        "schema_id": "p1l10_visual_semantic/v1",
                        "source_block": block_id,
                        "role": source_role,
                        "visual_role": role,
                    },
                }
            )
    return items


def _target_component_labels(spec: P1L10StageSpec, block_by_id: dict[str, dict]) -> list[str]:
    labels = []
    for block_id in (spec.color_block, spec.object_block, spec.position_block):
        if not block_id:
            continue
        text = _block_text(block_by_id, block_id)
        if text:
            labels.append(f"text::{text}")
        for source in list(block_by_id[block_id].get("source_items", []) or []):
            labels.append(str(source))
    seen: set[str] = set()
    clean = []
    for label in labels:
        if label and label not in seen:
            seen.add(label)
            clean.append(label)
    return clean[:12]


def _rgb_for_color_block(block_id: str) -> tuple[float, float, float]:
    if "red" in block_id:
        return (0.92, 0.12, 0.08)
    if "blue" in block_id:
        return (0.10, 0.28, 0.86)
    if "green" in block_id:
        return (0.12, 0.68, 0.28)
    if "yellow" in block_id:
        return (0.96, 0.78, 0.12)
    return (0.55, 0.58, 0.62)


def _teacher_intervention(
    *,
    tick_index: int,
    spec: P1L10StageSpec,
    target_text: str,
    visible_text: str,
    opportunity_items: list[dict],
    draft_context: dict,
) -> dict:
    if spec.mode in {"off", "feedback_only"}:
        return normalize_education_intervention(
            {
                "source": f"p1l10_teacher_{spec.mode}",
                "teacher_kind": "none" if spec.mode == "off" else "feedback_only",
                "goal": "teacher disabled or outcome-feedback-only",
                "state_items": [],
                "action_biases": [],
                "feedback": {},
                "notes": [f"{spec.mode}_stage", "no_action_bias", "no_state_hint"],
            },
            tick_index=tick_index,
        )

    strength = max(0.0, min(1.0, float(spec.teacher_strength)))
    visible_length = int(draft_context.get("visible_length", 0) or 0)
    last_event_type = str(draft_context.get("last_event_type", "") or "")
    last_insert_age = int(draft_context.get("last_insert_age", 9999) or 9999)
    last_replace_age = int(draft_context.get("last_replace_age", 9999) or 9999)
    last_delete_age = int(draft_context.get("last_delete_age", 9999) or 9999)
    last_reread_age = int(draft_context.get("last_reread_age", 9999) or 9999)
    final_ready = bool(visible_text == target_text and last_reread_age <= 3)
    biases: list[dict] = []
    just_changed = last_event_type in {"insert", "replace", "delete"} and min(last_insert_age, last_replace_age, last_delete_age) <= 2
    if visible_length > 0 and (just_changed or (opportunity_items and last_reread_age > 3)):
        biases.append(
            {
                "schema_id": "education_action_bias/v1",
                "skill_id": "skill::multimodal_draft_revision",
                "step_id": "review_current_multimodal_draft",
                "action_id": "action::text_reread",
                "actuator_id": action_actuator_id("action::text_reread", "actuator::text_editor"),
                "drive_delta": _round4((0.28 + min(0.18, visible_length * 0.025) + len(opportunity_items) * 0.06) * strength),
                "params": {"span": [0, visible_length], "reason": "teacher_process_review_current_draft"},
                "notes": ["process_hint_only", "teacher_does_not_supply_final_text"],
            }
        )
    if visible_text and not final_ready:
        biases.append(
            {
                "schema_id": "education_action_bias/v1",
                "skill_id": "skill::multimodal_draft_revision",
                "step_id": "discourage_unstable_commit",
                "action_id": "action::text_commit",
                "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
                "drive_delta": _round4(-0.82 * strength),
                "params": {"reason": "teacher_process_unstable_multimodal_draft"},
                "notes": ["negative_soft_bias_only", "no_target_text_param"],
            }
        )
    if final_ready:
        biases.append(
            {
                "schema_id": "education_action_bias/v1",
                "skill_id": "skill::multimodal_draft_revision",
                "step_id": "commit_after_reread",
                "action_id": "action::text_commit",
                "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
                "drive_delta": _round4(0.56 * strength),
                "params": {"target_channel": "internal_draft", "reason": "teacher_process_commit_after_reread"},
                "notes": ["commit_after_self_reread", "teacher_does_not_supply_final_text"],
            }
        )
    return normalize_education_intervention(
        {
            "source": "p1l10_external_teacher",
            "teacher_kind": "rule_scaffold",
            "goal": "teach multimodal draft rhythm without writing the answer",
            "state_items": [
                {
                    "sa_label": "education_hint::multimodal_draft_revision",
                    "display_text": "teacher watches multimodal draft",
                    "family": "education_intervention",
                    "source_type": "external_teacher",
                    "real_energy": _round4(0.10 + strength * 0.12),
                    "cognitive_pressure": _round4(0.04 + strength * 0.08),
                    "anchor_meta": {
                        "schema_id": "p1l10_process_teacher_state/v1",
                        "teacher_boundary": "external_process_hint_not_ap_core",
                        "does_not_write_answer": True,
                    },
                }
            ],
            "action_biases": biases,
            "feedback": {},
            "notes": ["external_teacher_scaffold", "soft_drive_bias_only", "teacher_does_not_execute_actions"],
        },
        tick_index=tick_index,
    )


def _teacher_post_feedback(
    *,
    allow_feedback: bool,
    events: list[dict],
    before_text: str,
    after_text: str,
    target_text: str,
) -> dict:
    if not allow_feedback:
        return {}
    before_distance = _text_distance(before_text, target_text)
    after_distance = _text_distance(after_text, target_text)
    event_types = {str(event.get("event_type", "") or "") for event in events if isinstance(event, dict)}
    reward = 0.0
    correctness = 0.0
    punishment = 0.0
    pressure = 0.03
    notes = ["teacher_post_feedback_only", "no_action_param", "target_text_external_evaluator_only"]
    if "reread" in event_types:
        reward += 0.10
        correctness += 0.07
        notes.append("reward_self_observation")
    if event_types & {"insert", "delete", "replace"}:
        if after_distance < before_distance:
            reward += 0.40
            correctness += 0.32
            notes.append("reward_edit_improves_multimodal_draft")
        elif after_distance > before_distance:
            punishment += 0.38
            pressure += 0.16
            notes.append("punish_edit_worsens_multimodal_draft")
        else:
            punishment += 0.06
            pressure += 0.04
            notes.append("weak_punish_no_improvement")
    if "commit" in event_types:
        if after_text == target_text:
            reward += 0.42
            correctness += 0.38
            notes.append("reward_resolved_multimodal_commit")
        else:
            punishment += 0.50
            pressure += 0.22
            notes.append("punish_unresolved_multimodal_commit")
    if max(reward, correctness, punishment) <= 0.0:
        return {}
    return {
        "schema_id": "p1l10_teacher_post_feedback/v1",
        "reward": _round4(reward),
        "punishment": _round4(punishment),
        "correctness": _round4(correctness),
        "pressure": _round4(pressure),
        "confidence": 0.85,
        "source": "p1l10_external_teacher_feedback",
        "notes": notes,
    }


def _contains_parameter_hint(value: Any) -> bool:
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key) in PARAMETER_KEYS:
                return True
            if _contains_parameter_hint(item):
                return True
    elif isinstance(value, list):
        return any(_contains_parameter_hint(item) for item in value)
    return False


def _teacher_params_do_not_contain_target(rows: list[dict], target: str) -> bool:
    target = str(target or "")
    if not target:
        return True
    for row in rows:
        intervention = dict(row.get("teacher_intervention", {}) or {})
        for bias in list(intervention.get("action_biases", []) or []):
            if target in json.dumps(dict(bias.get("params", {}) or {}), ensure_ascii=False):
                return False
        feedback = dict(row.get("teacher_post_feedback", {}) or {})
        if _contains_parameter_hint(feedback):
            return False
    return True


def _apply_motor_slip(selected_actions: list[dict], *, expected_step: dict, spec: P1L10StageSpec, slip_done: bool) -> tuple[list[dict], bool, dict]:
    if slip_done:
        return [dict(row) for row in selected_actions], True, {}
    plan_index = int(expected_step.get("plan_index", -1) or -1)
    expected = str(expected_step.get("token", "") or "")
    if plan_index != int(spec.slip_plan_index) or not expected or not spec.slip_token:
        return [dict(row) for row in selected_actions], slip_done, {}
    rows = []
    slip_event = {}
    for row in selected_actions:
        action = dict(row)
        if str(action.get("action_id", "") or "") == "action::text_insert":
            params = dict(action.get("params", {}) or {})
            if str(params.get("token", "") or "") == expected:
                params["token"] = spec.slip_token
                params["expected_token"] = expected
                params["motor_slip_from"] = expected
                params["reason"] = "p1l10_multimodal_motor_slip"
                action["params"] = params
                action["notes"] = list(action.get("notes", []) or []) + ["p1l10_motor_slip"]
                slip_event = {
                    "schema_id": "p1l10_motor_slip/v1",
                    "plan_index": plan_index,
                    "expected_token": expected,
                    "actual_token": spec.slip_token,
                }
                slip_done = True
        rows.append(action)
    return rows, slip_done, slip_event


def _run_stage(*, planner: ActionConsequencePlanner, spec: P1L10StageSpec, blocks: list[dict], block_by_id: dict[str, dict]) -> dict:
    target_text = _target_from_stage(spec, block_by_id)
    plan = _phrase_plan(spec, block_by_id)
    actuator = TextActionActuator(max_visible_buffer=96)
    rows: list[dict] = []
    committed_text = ""
    event_counts = {"insert": 0, "delete": 0, "replace": 0, "reread": 0, "commit": 0}
    first_ticks = {"insert": -1, "delete": -1, "replace": -1, "reread": -1, "commit": -1}
    teacher_action_bias_count = 0
    teacher_state_item_count = 0
    teacher_feedback_count = 0
    teacher_feedback_param_leak = False
    parameter_event_count = 0
    parameter_learning_count = 0
    parameter_memory_bias_seen = False
    outcome_memory_seen = False
    slip_done = False
    slip_events: list[dict] = []

    for local_tick in range(spec.max_ticks):
        tick_index = int(spec.tick_offset) + int(local_tick)
        visible_before = actuator.visible_text()
        expected_step = _expected_step_for_visible(
            visible_text=visible_before,
            target_text=target_text,
            plan=plan,
            extra_tail=spec.extra_tail,
        )
        alternatives = _alternatives_for_step(expected_step, spec, block_by_id)
        fast_cn = _predicted_text_distribution(
            str(expected_step.get("token", "") or ""),
            strength=float(expected_step.get("strength", 0.0) or 0.0),
            source_block=str(expected_step.get("source_block", "") or ""),
            alternatives=alternatives,
        )
        state_items = (
            _scene_state_items(spec, block_by_id, target_text=target_text)
            + _curriculum_memory_items(blocks)
            + actuator.short_term_context_items()
        )
        opportunity_items = _revision_items_for_visible(
            visible_text=visible_before,
            imagined_text=target_text,
            support_scale=spec.support_scale,
            source="multimodal_cstar_alignment_proxy",
        )
        state_items.extend(opportunity_items)
        draft_context = planner.draft_writing_context(state_items, current_tick=tick_index)
        intervention = _teacher_intervention(
            tick_index=tick_index,
            spec=spec,
            target_text=target_text,
            visible_text=visible_before,
            opportunity_items=opportunity_items,
            draft_context=draft_context,
        )
        action_biases = list(intervention.get("action_biases", []) or [])
        teacher_state_items = list(intervention.get("state_items", []) or [])
        teacher_action_bias_count += len(action_biases)
        teacher_state_item_count += len(teacher_state_items)
        state_items.extend(teacher_state_items)
        top_support = max([float((item.get("anchor_meta", {}) or {}).get("support", 0.0) or 0.0) for item in opportunity_items] or [0.0])
        feelings = _cognitive_feelings(
            visible_text=visible_before,
            target_text=target_text,
            opportunity_count=len(opportunity_items),
            support=top_support,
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
            innate_action_biases=action_biases,
        )
        selected = list(trace.get("selected_actions", []) or [])
        selected_for_actuator, slip_done, slip_event = _apply_motor_slip(
            selected,
            expected_step=expected_step,
            spec=spec,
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
        parameter_events = actuator.parameter_events(events)
        parameter_event_count += len(parameter_events)
        observed_feedback = _observed_feedback(selected_actions=selected_for_actuator, events=events)
        teacher_feedback = _teacher_post_feedback(
            allow_feedback=bool(spec.allow_teacher_feedback),
            events=events,
            before_text=visible_before,
            after_text=after_text,
            target_text=target_text,
        )
        if teacher_feedback:
            teacher_feedback_count += 1
            teacher_feedback_param_leak = teacher_feedback_param_leak or _contains_parameter_hint(teacher_feedback)
        feedback_for_learning = _merge_feedback(observed_feedback, teacher_feedback)
        planner_feedback = {}
        if spec.train_feedback and selected_for_actuator:
            planner_feedback = planner.record_feedback(
                selected_actions=selected_for_actuator,
                observed_feedback=feedback_for_learning,
                parameter_events=parameter_events,
            )
            parameter_learning_count += len(list(planner_feedback.get("parameter_estimates", []) or []))
        candidate_rows = _candidate_rows(trace)
        if any("parameter_memory_bias" in list(candidate.get("notes", []) or []) for candidate in candidate_rows):
            parameter_memory_bias_seen = True
        if any(
            abs(float(candidate.get("outcome_drive_bias", 0.0) or 0.0)) > 0.0001
            or any("outcome_memory" in str(note) for note in list(candidate.get("notes", []) or []))
            for candidate in candidate_rows
        ):
            outcome_memory_seen = True
        rows.append(
            {
                "tick": local_tick,
                "tick_index": tick_index,
                "mode": spec.mode,
                "visible_text_before": visible_before,
                "visible_text": after_text,
                "target_text": target_text,
                "expected_step": expected_step,
                "expected_alternatives": [{"token": token, "energy": _round4(energy)} for token, energy in alternatives],
                "distance_before": _text_distance(visible_before, target_text),
                "distance_after": _text_distance(after_text, target_text),
                "state_item_families": _state_item_family_counts(state_items),
                "opportunities": [dict(item.get("anchor_meta", {}) or {}) for item in opportunity_items],
                "draft_context": draft_context,
                "cognitive_feelings": dict(feelings.get("channels", {}) or {}),
                "teacher_intervention": {
                    "state_items": teacher_state_items,
                    "action_biases": [
                        {
                            "step_id": bias.get("step_id", ""),
                            "action_id": bias.get("action_id", ""),
                            "drive_delta": bias.get("drive_delta", 0.0),
                            "params": dict(bias.get("params", {}) or {}),
                            "notes": list(bias.get("notes", []) or [])[:12],
                        }
                        for bias in action_biases
                    ],
                },
                "selected_actions": _selected_ids(trace),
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
                "drive_state": trace.get("drive_state", {}),
                "slip_event": slip_event,
            }
        )
        if committed_text == target_text and local_tick >= 8:
            break

    final_visible = actuator.visible_text()
    committed_or_final = committed_text or final_visible
    operation_order = [
        event_type
        for row in rows
        for event in list(row.get("text_events", []) or [])
        for event_type in [str(event.get("event_type", "") or "")]
        if event_type in {"reread", "insert", "delete", "replace", "commit"}
    ]
    return {
        "schema_id": "p1l10_multimodal_draft_revision_stage/v1",
        "label": spec.label,
        "mode": spec.mode,
        "meaning": spec.meaning,
        "audio_phrase": spec.audio_phrase,
        "target_text": target_text,
        "phrase_plan": plan,
        "final_visible_text": final_visible,
        "committed_text": committed_text,
        "committed_or_final_text": committed_or_final,
        "exact_target": committed_or_final == target_text,
        "teacher_action_bias_count": teacher_action_bias_count,
        "teacher_state_item_count": teacher_state_item_count,
        "teacher_feedback_count": teacher_feedback_count,
        "teacher_feedback_param_leak": teacher_feedback_param_leak,
        "parameter_event_count": parameter_event_count,
        "parameter_learning_count": parameter_learning_count,
        "parameter_memory_bias_seen": parameter_memory_bias_seen,
        "outcome_memory_seen": outcome_memory_seen,
        "event_counts": event_counts,
        "first_ticks": first_ticks,
        "operation_order": operation_order,
        "reread_before_first_edit": _reread_before_first_edit(first_ticks),
        "reread_before_first_repair": _reread_before_first_repair(rows),
        "slip_events": slip_events,
        "rows": rows,
        "humanlike_details": _humanlike_details(rows),
    }


def _reread_before_first_repair(rows: list[dict]) -> bool:
    first_reread = -1
    first_repair = -1
    for row in rows:
        tick = int(row.get("tick", 0) or 0)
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


def _alternatives_for_step(expected_step: dict, spec: P1L10StageSpec, block_by_id: dict[str, dict]) -> list[tuple[str, float]]:
    role = str(expected_step.get("source_role", "") or "")
    token_index = int(expected_step.get("token_index_in_block", 0) or 0)
    alternatives: list[tuple[str, float]] = []
    for obj in spec.visual_objects:
        if not isinstance(obj, dict) or str(obj.get("role", "") or "") == "target":
            continue
        block_id = str(obj.get(f"{role}_block", "") or "")
        if not block_id or block_id not in block_by_id:
            continue
        tokens = [str(token) for token in list(block_by_id[block_id].get("tokens", []) or []) if str(token)]
        if token_index < len(tokens):
            alternatives.append((tokens[token_index], 0.18 + float(obj.get("energy", 0.28) or 0.28) * 0.24))
    return alternatives[:2]


def _state_item_family_counts(items: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        family = str(item.get("family", "") or item.get("source_type", "") or "unknown")
        counts[family] = counts.get(family, 0) + 1
    return counts


def _humanlike_details(rows: list[dict]) -> list[dict]:
    details = []
    for row in rows:
        selected = list(row.get("selected_actions", []) or [])
        events = [str(event.get("event_type", "") or "") for event in list(row.get("text_events", []) or [])]
        notes: list[str] = []
        expected_step = dict(row.get("expected_step", {}) or {})
        if expected_step.get("token"):
            notes.append(
                f"多模态后继倾向给出 `{expected_step.get('token')}` 来源 `{expected_step.get('source_block')}`"
            )
        if row.get("expected_alternatives"):
            notes.append(f"干扰候选仍在场: {row.get('expected_alternatives')}")
        if row.get("opportunities"):
            top = dict(list(row.get("opportunities", []) or [{}])[0])
            notes.append(
                f"回读后看到局部冲突 {top.get('operation')} span={top.get('span')} candidate={top.get('candidate_text')}"
            )
        if "action::text_reread" in selected or "reread" in events:
            notes.append("像人一样回看自己刚写出的草稿")
        if "insert" in events:
            notes.append("通过文本行动器写入一个 token")
        if "replace" in events:
            notes.append("发现虚实冲突后做局部替换")
        if "delete" in events:
            notes.append("删掉多余尾巴或局部冗余")
        if "commit" in events:
            notes.append("草稿稳定后做内部提交, 不是网络发送")
        if row.get("slip_event"):
            slip = dict(row.get("slip_event", {}) or {})
            notes.append(f"出现一次手滑: 预期 `{slip.get('expected_token')}` 实际写成 `{slip.get('actual_token')}`")
        if any("parameter_memory_bias" in list(candidate.get("notes", []) or []) for candidate in list(row.get("candidates", []) or [])):
            notes.append("行动参数记忆开始影响候选驱动力")
        if notes:
            details.append(
                {
                    "tick": row.get("tick", 0),
                    "selected_actions": selected,
                    "visible_text": row.get("visible_text", ""),
                    "text_events": events,
                    "notes": notes,
                }
            )
    return details


def _run_no_reread_guard(planner: ActionConsequencePlanner, blocks: list[dict], block_by_id: dict[str, dict], *, tick_offset: int = 1800) -> dict:
    spec = _teacher_off_spec(tick_offset=tick_offset)
    target = _target_from_stage(spec, block_by_id)
    actuator = TextActionActuator(max_visible_buffer=64)
    _seed_visible_draft(actuator, text=target.replace("蕉", "球"), tick_offset=tick_offset)
    state_items = _scene_state_items(spec, block_by_id, target_text=target) + _curriculum_memory_items(blocks) + actuator.short_term_context_items()
    state_items.extend(
        _revision_items_for_visible(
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
        "schema_id": "p1l10_no_reread_guard/v1",
        "label": "teacher_off_no_reread_guard",
        "visible_text": actuator.visible_text(),
        "target_text": target,
        "selected_actions": selected,
        "candidates": _candidate_rows(trace),
        "immediate_edit_selected": any(action in selected for action in TEXT_EDIT_ACTIONS),
        "reread_selected": "action::text_reread" in selected,
        "passed": bool("action::text_reread" in selected and not any(action in selected for action in TEXT_EDIT_ACTIONS)),
    }


def _run_coherent_guard(planner: ActionConsequencePlanner, blocks: list[dict], block_by_id: dict[str, dict], *, tick_offset: int = 1840) -> dict:
    spec = _teacher_off_spec(tick_offset=tick_offset)
    target = _target_from_stage(spec, block_by_id)
    clean_spec = P1L10StageSpec(
        **{
            **spec.__dict__,
            "label": "teacher_off_coherent_guard",
            "slip_plan_index": -1,
            "slip_token": "",
            "extra_tail": "",
            "max_ticks": 12,
            "train_feedback": False,
            "allow_teacher_feedback": False,
            "support_scale": 0.0,
        }
    )
    stage = _run_stage(planner=planner, spec=clean_spec, blocks=blocks, block_by_id=block_by_id)
    edited = any(stage["event_counts"].get(key, 0) > 0 for key in ("delete", "replace"))
    stage["passed"] = bool(not edited and stage["committed_or_final_text"] == target)
    return stage


def _training_specs() -> list[P1L10StageSpec]:
    return [
        P1L10StageSpec(
            label="strong_red_apple_left",
            mode="strong_scaffold",
            color_block="color_red",
            object_block="object_apple",
            position_block="position_left",
            audio_phrase="请描述左边的物体",
            visual_objects=[
                {"label": "vision_obj::red_apple_left", "color_block": "color_red", "object_block": "object_apple", "position_block": "position_left", "role": "target", "energy": 0.66},
                {"label": "vision_obj::blue_cup_right", "color_block": "color_blue", "object_block": "object_cup", "position_block": "position_right", "role": "distractor", "energy": 0.34},
            ],
            tick_offset=100,
            teacher_strength=0.82,
            support_scale=0.92,
            slip_plan_index=3,
            slip_token="杯",
            meaning="强辅助演示: 视觉和音频共同给出场景, AP 写草稿后回读并修正手滑。",
        ),
        P1L10StageSpec(
            label="feedback_blue_cup_right",
            mode="feedback_only",
            color_block="color_blue",
            object_block="object_cup",
            position_block="position_right",
            audio_phrase="请描述右边的物体",
            visual_objects=[
                {"label": "vision_obj::blue_cup_right", "color_block": "color_blue", "object_block": "object_cup", "position_block": "position_right", "role": "target", "energy": 0.64},
                {"label": "vision_obj::red_apple_left", "color_block": "color_red", "object_block": "object_apple", "position_block": "position_left", "role": "distractor", "energy": 0.35},
            ],
            tick_offset=320,
            support_scale=0.78,
            slip_plan_index=3,
            slip_token="果",
            meaning="只奖惩阶段: 老师不提示怎么改, 只在行动后评价更好或更差。",
        ),
        P1L10StageSpec(
            label="feedback_green_ball_left_tail",
            mode="feedback_only",
            color_block="color_green",
            object_block="object_ball",
            position_block="position_left",
            audio_phrase="请描述左边的小物体",
            visual_objects=[
                {"label": "vision_obj::green_ball_left", "color_block": "color_green", "object_block": "object_ball", "position_block": "position_left", "role": "target", "energy": 0.62},
                {"label": "vision_obj::yellow_banana_right", "color_block": "color_yellow", "object_block": "object_banana", "position_block": "position_right", "role": "distractor", "energy": 0.37},
            ],
            tick_offset=560,
            support_scale=0.70,
            extra_tail="呀",
            meaning="只奖惩阶段: 让多余尾音进入草稿, 训练回读后的删除/稳定提交。",
        ),
    ]


def _teacher_off_spec(*, tick_offset: int = 820) -> P1L10StageSpec:
    return P1L10StageSpec(
        label="teacher_off_yellow_banana_right",
        mode="off",
        color_block="color_yellow",
        object_block="object_banana",
        position_block="position_right",
        audio_phrase="请描述右边的水果",
        visual_objects=[
            {"label": "vision_obj::yellow_banana_right", "color_block": "color_yellow", "object_block": "object_banana", "position_block": "position_right", "role": "target", "energy": 0.66},
            {"label": "vision_obj::green_ball_left", "color_block": "color_green", "object_block": "object_ball", "position_block": "position_left", "role": "distractor", "energy": 0.39},
        ],
        tick_offset=tick_offset,
        support_scale=0.64,
        train_feedback=False,
        allow_teacher_feedback=False,
        slip_plan_index=3,
        slip_token="球",
        max_ticks=72,
        meaning="教师完全关闭的新多模态组合: 看右边黄色香蕉、听右边水果提示, 写出描述并自修手滑。",
    )


def _parameter_record_counts(stage: dict) -> dict[str, int]:
    rows = list(stage.get("rows", []) or [])
    if not rows:
        return {}
    parameter_memory = dict((rows[-1].get("drive_state", {}) or {}).get("parameter_memory", {}) or {})
    records_by_action = {
        str(estimate.get("action_id", "") or ""): list(estimate.get("records", []) or [])
        for estimate in list(parameter_memory.get("estimates", []) or [])
    }
    return {action: len(records) for action, records in records_by_action.items()}


def _build_payload(output_root: Path) -> dict:
    blocks = _curriculum_blocks()
    block_by_id = _block_index(blocks)
    planner = _planner()
    stages: dict[str, dict] = {}
    for spec in _training_specs():
        stages[spec.label] = _run_stage(planner=planner, spec=spec, blocks=blocks, block_by_id=block_by_id)
    teacher_off_spec = _teacher_off_spec()
    teacher_off = _run_stage(planner=planner, spec=teacher_off_spec, blocks=blocks, block_by_id=block_by_id)
    stages[teacher_off_spec.label] = teacher_off
    stages["teacher_off_no_reread_guard"] = _run_no_reread_guard(planner, blocks, block_by_id)
    stages["teacher_off_coherent_guard"] = _run_coherent_guard(planner, blocks, block_by_id)
    media = _write_media_artifacts(output_root, teacher_off_spec, block_by_id)
    training_stages = [stages[spec.label] for spec in _training_specs()]
    all_stage_rows = [row for stage in list(stages.values()) if isinstance(stage, dict) for row in list(stage.get("rows", []) or [])]
    teacher_off_rows = list(teacher_off.get("rows", []) or [])
    pass_conditions = {
        "training_stages_all_exact": all(bool(stage.get("exact_target", False)) for stage in training_stages),
        "teacher_feedback_param_clean": all(not bool(stage.get("teacher_feedback_param_leak", False)) for stage in training_stages),
        "teacher_params_do_not_contain_targets": all(
            _teacher_params_do_not_contain_target(list(stage.get("rows", []) or []), str(stage.get("target_text", "") or ""))
            for stage in list(stages.values())
            if isinstance(stage, dict) and "rows" in stage
        ),
        "teacher_off_no_action_bias": teacher_off["teacher_action_bias_count"] == 0,
        "teacher_off_no_state_hint": teacher_off["teacher_state_item_count"] == 0,
        "teacher_off_no_feedback": teacher_off["teacher_feedback_count"] == 0,
        "teacher_off_final_commit_matches": bool(teacher_off["committed_text"] == teacher_off["target_text"]),
        "teacher_off_reread_before_repair": bool(teacher_off["reread_before_first_repair"]),
        "teacher_off_has_local_revision": any(teacher_off["event_counts"].get(key, 0) > 0 for key in ("delete", "replace")),
        "teacher_off_has_multimodal_state": _rows_have_multimodal_state(teacher_off_rows),
        "teacher_off_has_motor_slip_and_repair": bool(teacher_off.get("slip_events")) and teacher_off["event_counts"].get("replace", 0) > 0,
        "text_actuator_events_present": sum(int(teacher_off["event_counts"].get(key, 0) or 0) for key in ("insert", "reread", "replace", "delete", "commit")) >= 4,
        "parameter_memory_seen": bool(teacher_off.get("parameter_memory_bias_seen") or teacher_off.get("outcome_memory_seen") or _parameter_record_counts(teacher_off)),
        "no_reread_guard_blocks_immediate_edit": bool(stages["teacher_off_no_reread_guard"]["passed"]),
        "coherent_guard_prevents_random_edit": bool(stages["teacher_off_coherent_guard"]["passed"]),
        "media_artifacts_exist": all(Path(path).exists() and Path(path).stat().st_size > 200 for path in media["paths"].values()),
        "inner_audio_not_source_replay": media["inner_audio_basis"] == "state_pool_energy_weighted_synthesis",
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    total_ticks = sum(len(list(stage.get("rows", []) or [])) for stage in list(stages.values()) if isinstance(stage, dict))
    return {
        "schema_id": "p1l10_multimodal_draft_revision_loop/v1",
        "title": "APV2.1 P1-L-10 多模态草稿修订闭环",
        "artifact_id": "p1l10_multimodal_draft_revision_loop",
        "teacher_boundary": {
            "teacher_role": "external process scaffold or outcome critic",
            "teacher_off_stage": "no action_bias, no teacher state_items, no teacher feedback",
            "target_text_scope": "external evaluator and controlled C* proxy only",
            "no_database_patch": True,
            "text_commit_scope": "internal draft closure trace, not real network send",
        },
        "philosophy": {
            "all_sa_first_class": "vision, audio, text, draft actions, feelings, reward and punishment enter the same state-field story",
            "not_spellchecker": "no typo dictionary, no grammar checker, no hidden answer module",
            "high_virtual_energy_not_command": "local revision still requires recent reread and normal action competition",
            "multimodal_boundary": "controlled semantic state items stand in for raw open-world recognition at this phase",
            "humanlike_tick_window": "1 tick ~= 0.1s; the evidence is the multi-tick look/listen/write/reread/revise/commit rhythm",
        },
        "plain_explanation": (
            "这次像是在教一个刚学会写字的小孩: 它先看到图, 又听到一句中文提示, 然后把颜色、物体、位置这些积木拼成一句话。"
            "中间它会手滑写错, 之后回看自己写出的草稿, 发现和当前想象/预测里的版本不一致, 再用局部修改把它修好。"
            "最后的提交只是内部草稿提交, 不是替你往外发消息。"
        ),
        "curriculum_blocks": blocks,
        "stages": stages,
        "media": media,
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "total_recorded_ticks": total_ticks,
            "estimated_observed_seconds": _round4(total_ticks * 0.1),
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "teacher_off_committed_text": teacher_off["committed_text"],
            "teacher_off_target_text": teacher_off["target_text"],
            "teacher_off_operation_order": teacher_off["operation_order"],
            "teacher_off_action_bias_count": teacher_off["teacher_action_bias_count"],
            "teacher_off_state_item_count": teacher_off["teacher_state_item_count"],
            "teacher_off_feedback_count": teacher_off["teacher_feedback_count"],
            "teacher_off_slip_events": teacher_off.get("slip_events", []),
            "edit_event_counts": {
                key: sum(int(stage.get("event_counts", {}).get(key, 0) or 0) for stage in training_stages + [teacher_off])
                for key in ("insert", "delete", "replace")
            },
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
                "这是受控多模态课程实验, 不是开放世界完整视觉识别或语音理解证明。",
                "当前仍使用 text_revision_opportunity 作为 C* 对齐代理, 它不是拼写检查器, 也不是老师直接改字。",
                "音频原始输入可播放, 内听音频是状态池能量加权重建, 不能等同于真实语音合成意识。",
                "text_commit 是内部草稿提交 trace, 不是现实网络发送。",
            ],
        },
    }


def _rows_have_multimodal_state(rows: list[dict]) -> bool:
    for row in rows:
        counts = dict(row.get("state_item_families", {}) or {})
        if counts.get("vision_scene", 0) > 0 and counts.get("audio_event", 0) > 0 and (counts.get("text_action", 0) > 0 or counts.get("text", 0) > 0):
            return True
    return False


def _public_highlights(stages: dict[str, dict]) -> list[str]:
    teacher_off = dict(stages.get("teacher_off_yellow_banana_right", {}) or {})
    return [
        f"多模态 teacher-off 最终内部提交 `{teacher_off.get('committed_text', '')}`, 目标 `{teacher_off.get('target_text', '')}`。",
        f"teacher-off 教师信号: action_bias={teacher_off.get('teacher_action_bias_count')}, state_items={teacher_off.get('teacher_state_item_count')}, feedback={teacher_off.get('teacher_feedback_count')}。",
        f"teacher-off 操作顺序: {teacher_off.get('operation_order', [])}。",
        "同一阶段状态场里同时出现视觉对象、音频提示、文字草稿和行动事件。",
        "手滑不是外部改库, 而是 text_insert 行动参数在执行时产生一次噪声, 之后由回读和局部替换修复。",
    ]


def _write_media_artifacts(output_root: Path, spec: P1L10StageSpec, block_by_id: dict[str, dict]) -> dict:
    scene_png = output_root / "p1l10_teacher_off_scene.png"
    original_audio = output_root / "p1l10_original_input_phrase.wav"
    inner_audio = output_root / "p1l10_state_pool_inner_audio.wav"
    _write_scene_png(scene_png, spec, block_by_id)
    original_samples = _speech_like_samples(spec.audio_phrase, phrase_index=2, amplitude=0.86)
    _write_wav(original_audio, original_samples)
    weights = _audio_weights_for_spec(spec)
    inner_samples = _inner_audio_samples(weights)
    _write_wav(inner_audio, inner_samples)
    return {
        "schema_id": "p1l10_media_artifacts/v1",
        "original_audio_phrase": spec.audio_phrase,
        "inner_audio_basis": "state_pool_energy_weighted_synthesis",
        "raw_audio_replay_used_for_inner_audio": False,
        "audio_weights": weights,
        "paths": {
            "scene_png": str(scene_png.resolve()),
            "original_audio_wav": str(original_audio.resolve()),
            "inner_audio_wav": str(inner_audio.resolve()),
        },
    }


def _write_scene_png(path: Path, spec: P1L10StageSpec, block_by_id: dict[str, dict]) -> None:
    from PIL import Image, ImageDraw

    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (960, 540), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 960, 70), fill="#ffffff")
    draw.text((32, 24), "P1-L-10 controlled multimodal input scene", fill="#1f2933")
    for obj in spec.visual_objects:
        if not isinstance(obj, dict):
            continue
        role = str(obj.get("role", "") or "")
        color = tuple(int(max(0.0, min(1.0, v)) * 255) for v in _rgb_for_color_block(str(obj.get("color_block", "") or "")))
        position_block = str(obj.get("position_block", "") or "")
        object_block = str(obj.get("object_block", "") or "")
        cx = 250 if "left" in position_block else 710
        cy = 295
        if "banana" in object_block:
            draw.arc((cx - 95, cy - 80, cx + 95, cy + 80), 25, 335, fill=color, width=34)
            draw.arc((cx - 78, cy - 56, cx + 78, cy + 56), 25, 335, fill="#f7f9fb", width=18)
        elif "cup" in object_block:
            draw.rounded_rectangle((cx - 58, cy - 66, cx + 58, cy + 70), radius=12, fill=color, outline="#1f2933", width=3)
            draw.arc((cx + 45, cy - 26, cx + 100, cy + 36), -80, 90, fill="#1f2933", width=8)
        elif "ball" in object_block:
            draw.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=color, outline="#1f2933", width=3)
        else:
            draw.ellipse((cx - 72, cy - 66, cx + 72, cy + 78), fill=color, outline="#1f2933", width=3)
            draw.rectangle((cx - 8, cy - 104, cx + 8, cy - 58), fill="#5b3a1f")
            draw.ellipse((cx + 2, cy - 112, cx + 52, cy - 72), fill="#2f8f4e")
        draw.text((cx - 92, cy + 108), role or "object", fill="#405261")
    draw.rectangle((24, 466, 936, 516), fill="#ffffff", outline="#d9e2ec")
    draw.text((44, 482), f"audio input phrase: {spec.audio_phrase}", fill="#405261")
    image.save(path)


def _sapi_wav_bytes(text: str) -> bytes | None:
    try:
        import win32com.client  # type: ignore
    except Exception:
        return None
    tmp_path = ""
    try:
        speaker = win32com.client.Dispatch("SAPI.SpVoice")
        voices = speaker.GetVoices()
        for idx in range(voices.Count):
            voice = voices.Item(idx)
            desc = str(voice.GetDescription() or "")
            if "Huihui" in desc or "Chinese" in desc or "中文" in desc:
                speaker.Voice = voice
                break
        stream = win32com.client.Dispatch("SAPI.SpFileStream")
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as handle:
            tmp_path = handle.name
        stream.Open(tmp_path, 3)
        speaker.AudioOutputStream = stream
        speaker.Rate = -1
        speaker.Volume = 95
        speaker.Speak(str(text))
        stream.Close()
        return Path(tmp_path).read_bytes()
    except Exception:
        return None
    finally:
        if tmp_path:
            try:
                Path(tmp_path).unlink(missing_ok=True)
            except Exception:
                pass


def _speech_like_samples(text: str, *, phrase_index: int, amplitude: float = 0.80, sample_rate: int = 16000) -> list[float]:
    sapi = _sapi_wav_bytes(text)
    if sapi:
        return _samples_from_wav_bytes(sapi)
    chars = [char for char in str(text or "") if char.strip()]
    if not chars:
        chars = ["a"]
    duration = max(0.9, min(2.4, 0.16 * len(chars) + 0.28))
    sample_count = int(sample_rate * duration)
    samples = [0.0] * sample_count
    base_freqs = [360.0, 430.0, 520.0, 610.0, 740.0]
    for idx, char in enumerate(chars):
        start = 0.08 + idx * 0.13
        length = 0.105 + (idx % 3) * 0.018
        freq = base_freqs[(ord(char) + phrase_index + idx) % len(base_freqs)]
        start_idx = int(start * sample_rate)
        end_idx = min(sample_count, start_idx + int(length * sample_rate))
        for sample_idx in range(start_idx, end_idx):
            local = (sample_idx - start_idx) / sample_rate
            env = math.sin(math.pi * local / max(length, 1e-6)) ** 1.6
            samples[sample_idx] += math.sin(math.tau * freq * local) * env * amplitude
            samples[sample_idx] += math.sin(math.tau * freq * 1.45 * local) * env * amplitude * 0.22
    return _normalize_samples(samples, peak=0.88)


def _samples_from_wav_bytes(data: bytes) -> list[float]:
    import io

    try:
        with wave.open(io.BytesIO(data), "rb") as wav:
            channels = wav.getnchannels()
            width = wav.getsampwidth()
            frames = wav.readframes(wav.getnframes())
            if width != 2:
                return _speech_like_samples("fallback", phrase_index=0)
            values = struct.unpack("<" + "h" * (len(frames) // 2), frames)
            if channels <= 1:
                return [max(-1.0, min(1.0, value / 32768.0)) for value in values]
            mono = []
            for idx in range(0, len(values), channels):
                mono.append(sum(values[idx : idx + channels]) / max(channels, 1) / 32768.0)
            return [max(-1.0, min(1.0, value)) for value in mono]
    except Exception:
        return _speech_like_samples("fallback", phrase_index=0)


def _audio_weights_for_spec(spec: P1L10StageSpec) -> dict:
    weights = {}
    for obj in spec.visual_objects:
        if not isinstance(obj, dict):
            continue
        object_block = str(obj.get("object_block", "") or "")
        role = str(obj.get("role", "") or "")
        key = "banana" if "banana" in object_block else ("apple" if "apple" in object_block else ("cup" if "cup" in object_block else "ball"))
        base = float(obj.get("energy", 0.2) or 0.2)
        weights[key] = max(weights.get(key, 0.0), base * (1.0 if role == "target" else 0.45))
    total = sum(weights.values()) or 1.0
    return {key: _round4(value / total) for key, value in weights.items()}


def _inner_audio_samples(weights: dict[str, float], *, sample_rate: int = 16000) -> list[float]:
    duration = 1.3
    sample_count = int(sample_rate * duration)
    samples = [0.0] * sample_count
    motif = {
        "banana": ([330.0, 392.0, 330.0], [0.10, 0.34, 0.58]),
        "apple": ([660.0, 880.0], [0.18, 0.54]),
        "cup": ([520.0, 520.0], [0.24, 0.62]),
        "ball": ([430.0], [0.42]),
    }
    for key, weight in weights.items():
        freqs, starts = motif.get(key, ([440.0], [0.3]))
        amp = 0.52 * max(0.05, float(weight))
        for freq, start in zip(freqs, starts):
            length = 0.18
            start_idx = int(start * sample_rate)
            end_idx = min(sample_count, start_idx + int(length * sample_rate))
            for idx in range(start_idx, end_idx):
                local = (idx - start_idx) / sample_rate
                env = math.sin(math.pi * local / length) ** 1.7
                samples[idx] += math.sin(math.tau * freq * local) * env * amp
    return _normalize_samples(samples, peak=0.84)


def _normalize_samples(samples: list[float], *, peak: float) -> list[float]:
    max_abs = max([abs(value) for value in samples] or [1.0])
    if max_abs <= 1e-9:
        return samples
    return [max(-1.0, min(1.0, value / max_abs * peak)) for value in samples]


def _write_wav(path: Path, samples: list[float], *, sample_rate: int = 16000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        frames = [struct.pack("<h", int(max(-1.0, min(1.0, sample)) * 32767.0)) for sample in samples]
        wav.writeframes(b"".join(frames))


def run_p1l10_multimodal_draft_revision_loop(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l10_multimodal_draft_revision_loop"
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    json_path = output_root / "p1l10_multimodal_draft_revision_loop_latest.json"
    html_path = output_root / "APV21_P1L10_multimodal_draft_revision_loop.html"
    md_path = output_root / "APV21_P1L10_multimodal_draft_revision_loop.md"
    png_path = output_root / "APV21_P1L10_summary.png"
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "html": str(html_path.resolve()),
        "markdown": str(md_path.resolve()),
        "summary_png": str(png_path.resolve()),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_markdown(payload), encoding="utf-8")
    html_path.write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, png_path)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-L-10 多模态草稿修订闭环",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- teacher-off 最终内部提交: `{summary.get('teacher_off_committed_text', '')}`",
        f"- teacher-off 目标: `{summary.get('teacher_off_target_text', '')}`",
        f"- 操作顺序: `{summary.get('teacher_off_operation_order', [])}`",
        f"- 总 tick: {payload.get('timing_policy', {}).get('total_recorded_ticks')} / 约 {payload.get('timing_policy', {}).get('estimated_observed_seconds')} 秒",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", "")),
        "",
        "## 教了什么",
        "",
        "课程只教颜色、物体、位置、语序、回读、修订、提交这些积木。完整 teacher-off 组合没有作为动作参数塞给 AP。",
        "",
        "## bot 最终发送内容",
    ]
    for send in list(summary.get("bot_final_internal_sends", []) or []):
        lines.append(f"- {send.get('stage')}: `{send.get('committed_text')}` (mode={send.get('mode')})")
    lines.extend(["", "## 拟人细节"])
    for item in list(summary.get("humanlike_highlights", []) or []):
        lines.append(f"- {item}")
    teacher_off = dict((payload.get("stages", {}) or {}).get("teacher_off_yellow_banana_right", {}) or {})
    for row in list(teacher_off.get("humanlike_details", []) or [])[:18]:
        lines.append(f"- tick {row.get('tick')}: `{row.get('visible_text')}`; {'; '.join(list(row.get('notes', []) or []))}")
    lines.extend(["", "## 哲学解释"])
    for key, value in dict(payload.get("philosophy", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 验收项"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 诚实边界"])
    for item in list(summary.get("honest_limits", []) or []):
        lines.append(f"- {item}")
    lines.extend(["", "## 媒体文件"])
    media = dict(payload.get("media", {}) or {})
    for key, path in dict(media.get("paths", {}) or {}).items():
        lines.append(f"- {key}: `{path}`")
    return "\n".join(lines) + "\n"


def _data_uri(path: str, mime: str) -> str:
    data = Path(path).read_bytes()
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    stages = dict(payload.get("stages", {}) or {})
    media = dict(payload.get("media", {}) or {})
    media_paths = dict(media.get("paths", {}) or {})
    scene_uri = _data_uri(media_paths["scene_png"], "image/png")
    original_audio_uri = _data_uri(media_paths["original_audio_wav"], "audio/wav")
    inner_audio_uri = _data_uri(media_paths["inner_audio_wav"], "audio/wav")
    cards = "".join(
        f"<section class='card'><div class='label'>{_html_escape(stage.get('label', stage_id))}</div>"
        f"<div class='value'>{_html_escape(stage.get('committed_or_final_text', stage.get('final_visible_text', '')))}</div>"
        f"<p>{_html_escape(stage.get('meaning', ''))}</p></section>"
        for stage_id, stage in stages.items()
        if isinstance(stage, dict) and "rows" in stage
    )
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    highlights = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("humanlike_highlights", []) or []))
    limits = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("honest_limits", []) or []))
    sends = "".join(
        f"<tr><td>{_html_escape(send.get('stage'))}</td><td>{_html_escape(send.get('mode'))}</td><td>{_html_escape(send.get('committed_text'))}</td><td>{_html_escape(send.get('target_text'))}</td></tr>"
        for send in list(summary.get("bot_final_internal_sends", []) or [])
    )
    stage_sections = []
    for stage_id, stage in stages.items():
        if not isinstance(stage, dict) or "rows" not in stage:
            continue
        detail_rows = "".join(
            f"<tr><td>{_html_escape(row.get('tick'))}</td><td>{_html_escape(', '.join(row.get('selected_actions', [])))}</td><td>{_html_escape(', '.join(row.get('text_events', [])))}</td><td>{_html_escape(row.get('visible_text'))}</td><td>{_html_escape('; '.join(row.get('notes', [])))}</td></tr>"
            for row in list(stage.get("humanlike_details", []) or [])[:20]
        )
        stage_sections.append(
            f"<section class='panel'><h2>{_html_escape(stage_id)}</h2>"
            f"<p>target <code>{_html_escape(stage.get('target_text', ''))}</code> / final <code>{_html_escape(stage.get('committed_or_final_text', ''))}</code> / teacher feedback {stage.get('teacher_feedback_count')}</p>"
            f"<table><thead><tr><th>tick</th><th>行动</th><th>文本事件</th><th>可见草稿</th><th>拟人解释</th></tr></thead><tbody>{detail_rows}</tbody></table></section>"
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-10 多模态草稿修订闭环</title>
  <style>
    :root {{ color-scheme: light; --ink:#17212b; --muted:#60758a; --line:#d7e1ea; --bg:#f6f8fb; --accent:#1f6f68; --warn:#a34b38; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.65 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ background:#fff; border-bottom:1px solid var(--line); padding:34px 44px 22px; }}
    h1 {{ margin:0 0 10px; font-size:31px; letter-spacing:0; }}
    h2 {{ margin:0 0 12px; font-size:21px; }}
    p {{ color:var(--muted); }}
    main {{ max-width:1240px; margin:0 auto; padding:24px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; }}
    .media {{ display:grid; grid-template-columns:1.2fr 1fr; gap:16px; }}
    .card,.panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; margin-bottom:16px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ font-size:22px; color:var(--accent); font-weight:700; word-break:break-word; }}
    img {{ width:100%; border:1px solid var(--line); border-radius:8px; }}
    audio {{ width:100%; margin:8px 0 16px; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; margin:10px 0 18px; }}
    th,td {{ border-top:1px solid var(--line); padding:8px; vertical-align:top; text-align:left; }}
    th {{ background:#eef3f8; color:#405261; }}
    code {{ background:#edf3f7; padding:2px 5px; border-radius:4px; }}
    ul {{ line-height:1.8; }}
    li b {{ float:right; color:var(--accent); }}
    .boundary {{ border-left:4px solid var(--warn); }}
    @media (max-width: 840px) {{ .media {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-10 多模态草稿修订闭环</h1>
  <p>{_html_escape(payload.get('plain_explanation', ''))}</p>
</header>
<main>
  <section class="media">
    <section class="panel"><h2>原始视觉输入</h2><img src="{scene_uri}" alt="P1-L-10 scene"/></section>
    <section class="panel"><h2>原始音频与内听重建</h2><p>原始输入: {_html_escape(media.get('original_audio_phrase'))}</p><audio controls src="{original_audio_uri}"></audio><p>状态池能量加权内听, 非原音频回放:</p><audio controls src="{inner_audio_uri}"></audio></section>
  </section>
  <section class="grid">{cards}</section>
  <section class="panel"><h2>bot 最终内部提交</h2><table><thead><tr><th>stage</th><th>mode</th><th>提交内容</th><th>目标</th></tr></thead><tbody>{sends}</tbody></table></section>
  <section class="panel"><h2>拟人证据亮点</h2><ul>{highlights}</ul></section>
  <section class="panel"><h2>验收项</h2><ul>{conditions}</ul></section>
  <section class="panel boundary"><h2>诚实边界</h2><ul>{limits}</ul></section>
  {''.join(stage_sections)}
</main>
</body>
</html>"""


def _summary_png(payload: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(31)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    metric_font = _summary_font(34)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 106), fill="#ffffff")
    draw.text((44, 26), "APV2.1 P1-L-10 多模态草稿修订闭环", font=title_font, fill="#17212b")
    draw.text((46, 70), "看图 / 听中文提示 / 写草稿 / 回读 / 局部修订 / 内部提交", font=small_font, fill="#60758a")
    metrics = [
        (str(summary.get("teacher_off_committed_text", "")), "teacher-off 内部提交"),
        (str(summary.get("teacher_off_operation_order", [])), "操作顺序"),
        ("PASS" if summary.get("passed") else "FAIL", "总体验收"),
    ]
    y = 140
    for value, label in metrics:
        draw.rounded_rectangle((44, y, 1236, y + 92), radius=8, fill="#ffffff", outline="#d7e1ea")
        draw.text((72, y + 14), label, font=small_font, fill="#60758a")
        wrapped = _wrap_text(draw, value, metric_font if len(value) <= 16 else body_font, 1050)
        draw.text((72, y + 42), wrapped[0] if wrapped else value, font=metric_font if len(value) <= 16 else body_font, fill="#1f6f68")
        y += 112
    y += 8
    for text in list(summary.get("humanlike_highlights", []) or [])[:5]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((72, y), line, font=small_font, fill="#17212b")
            y += 25
    draw.rounded_rectangle((44, 620, 1236, 674), radius=8, fill="#ffffff", outline="#d7e1ea")
    draw.text((72, 638), "边界: 受控多模态课程证据, 内部 commit 不是外部发送, 内听音频来自状态池重建。", font=small_font, fill="#60758a")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l10_multimodal_draft_revision_loop(), ensure_ascii=False, indent=2))
