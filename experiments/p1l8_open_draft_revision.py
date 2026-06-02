from __future__ import annotations

import json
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
from experiments.p1l1_skill_scaffold_draft_commit import (
    BAD_ENCODING_MARKERS,
    _candidate_rows,
    _planner,
    _predicted_text_distribution,
    _round4,
    _selected_ids,
)


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class P1L8StageSpec:
    label: str
    target_text: str
    initial_text: str
    mode: str
    teacher_strength: float = 0.0
    train_feedback: bool = True
    allow_teacher_feedback: bool = True
    tick_offset: int = 0
    max_ticks: int = 28
    support_scale: float = 1.0
    meaning: str = ""


def _seed_visible_draft(actuator: TextActionActuator, *, text: str, tick_offset: int) -> None:
    for index, token in enumerate(str(text or "")):
        actuator.step(
            tick_index=tick_offset - 40 + index,
            input_text="",
            selected_actions=[
                {
                    "action_id": "action::text_insert",
                    "actuator_id": action_actuator_id("action::text_insert", "actuator::text_editor"),
                    "params": {"token": token, "cursor": index, "reason": "p1l8_seed_visible_draft"},
                }
            ],
            fast_cn=[],
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings={"channels": {}},
        )


def _first_unit_opportunities(*, visible_text: str, imagined_text: str, support_scale: float = 1.0) -> list[dict]:
    visible = list(str(visible_text or ""))
    imagined = list(str(imagined_text or ""))
    if visible == imagined:
        return []
    matcher = SequenceMatcher(a=visible, b=imagined, autojunk=False)
    rows = []
    order = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        support = max(0.18, min(1.0, float(support_scale) * (0.92 - order * 0.08)))
        if tag == "insert" and j1 < j2:
            rows.append(
                {
                    "operation": "insert",
                    "conflict_kind": "missing_token",
                    "cursor": int(i1),
                    "span": [int(i1), int(i1)],
                    "candidate_text": imagined[j1],
                    "from_text": "",
                    "visible_text": visible_text,
                    "support": _round4(support),
                }
            )
        elif tag == "delete" and i1 < i2:
            rows.append(
                {
                    "operation": "delete",
                    "conflict_kind": "extra_token",
                    "cursor": int(i1),
                    "span": [int(i1), int(i1 + 1)],
                    "candidate_text": "",
                    "from_text": visible[i1],
                    "visible_text": visible_text,
                    "support": _round4(support),
                }
            )
        elif tag == "replace" and i1 < i2 and j1 < j2:
            rows.append(
                {
                    "operation": "replace",
                    "conflict_kind": "local_conflict_or_order_error",
                    "cursor": int(i1),
                    "span": [int(i1), int(i1 + 1)],
                    "candidate_text": imagined[j1],
                    "from_text": visible[i1],
                    "visible_text": visible_text,
                    "support": _round4(support),
                }
            )
        elif tag == "replace" and i1 < i2:
            rows.append(
                {
                    "operation": "delete",
                    "conflict_kind": "replace_to_empty_extra_token",
                    "cursor": int(i1),
                    "span": [int(i1), int(i1 + 1)],
                    "candidate_text": "",
                    "from_text": visible[i1],
                    "visible_text": visible_text,
                    "support": _round4(support),
                }
            )
        elif tag == "replace" and j1 < j2:
            rows.append(
                {
                    "operation": "insert",
                    "conflict_kind": "replace_from_empty_missing_token",
                    "cursor": int(i1),
                    "span": [int(i1), int(i1)],
                    "candidate_text": imagined[j1],
                    "from_text": "",
                    "visible_text": visible_text,
                    "support": _round4(support),
                }
            )
        order += 1
    return rows[:4]


def _opportunity_state_items(*, visible_text: str, imagined_text: str, support_scale: float, source: str) -> list[dict]:
    rows = _first_unit_opportunities(visible_text=visible_text, imagined_text=imagined_text, support_scale=support_scale)
    items = []
    for index, row in enumerate(rows):
        support = _round4(float(row.get("support", 0.0) or 0.0))
        operation = str(row.get("operation", "") or "")
        conflict_kind = str(row.get("conflict_kind", "") or operation)
        items.append(
            {
                "sa_label": f"text_revision_opportunity::{operation}::{index}",
                "display_text": f"revision {operation}",
                "family": "text_revision_opportunity",
                "source_type": source,
                "real_energy": _round4(0.12 + support * 0.12),
                "virtual_energy": _round4(0.16 + support * 0.24),
                "cognitive_pressure": _round4(0.10 + support * 0.26),
                "anchor_meta": {
                    "schema_id": "text_revision_opportunity/v1",
                    **row,
                    "source": source,
                    "notes": [
                        "simulated_cstar_alignment_proxy",
                        "state_field_material_not_action_executor",
                        f"conflict_kind={conflict_kind}",
                    ],
                },
            }
        )
    return items


def _teacher_bias_for_opportunity(*, opportunity_items: list[dict], visible_length: int, last_reread_age: int, strength: float) -> list[dict]:
    if not opportunity_items:
        return []
    top = dict((opportunity_items[0].get("anchor_meta", {}) or {}))
    effective = max(0.0, min(1.0, float(strength)))
    if last_reread_age > 3:
        return [
            {
                "schema_id": "education_action_bias/v1",
                "skill_id": "skill::open_draft_revision",
                "step_id": "reread_before_open_revision",
                "action_id": "action::text_reread",
                "actuator_id": action_actuator_id("action::text_reread", "actuator::text_editor"),
                "drive_delta": _round4((0.42 + len(opportunity_items) * 0.05) * effective),
                "strength": _round4(effective),
                "params": {"span": [0, visible_length], "reason": "teacher_demo_reread_before_open_revision"},
                "notes": ["education_intervention_bias", "soft_drive_bias_only", "teacher_does_not_execute_actions"],
            }
        ]
    operation = str(top.get("operation", "") or "")
    params: dict[str, Any]
    if operation == "insert":
        params = {
            "cursor": int(top.get("cursor", 0) or 0),
            "token": str(top.get("candidate_text", "") or ""),
            "expected_token": str(top.get("candidate_text", "") or ""),
            "parameter_kind": "text_insert",
            "reason": "teacher_demo_missing_token_revision",
        }
    elif operation == "delete":
        params = {
            "span": list(top.get("span", [0, 1]) or [0, 1]),
            "from_token": str(top.get("from_text", "") or ""),
            "parameter_kind": "text_delete",
            "reason": "teacher_demo_extra_token_revision",
        }
    else:
        params = {
            "span": list(top.get("span", [0, 1]) or [0, 1]),
            "new_text": str(top.get("candidate_text", "") or ""),
            "expected_token": str(top.get("candidate_text", "") or ""),
            "from_token": str(top.get("from_text", "") or ""),
            "parameter_kind": "text_replace",
            "reason": "teacher_demo_local_conflict_revision",
        }
    action_id = f"action::text_{operation}"
    return [
        {
            "schema_id": "education_action_bias/v1",
            "skill_id": "skill::open_draft_revision",
            "step_id": f"demo_{operation}_after_reread",
            "action_id": action_id,
            "actuator_id": action_actuator_id(action_id, "actuator::text_editor"),
            "drive_delta": _round4((0.70 + float(top.get("support", 0.0) or 0.0) * 0.35) * effective),
            "strength": _round4(effective),
            "params": params,
            "notes": [
                "education_intervention_bias",
                "soft_drive_bias_only",
                "parameterized_action_hint",
                "teacher_does_not_execute_actions",
            ],
        }
    ]


def _teacher_intervention(
    *,
    tick_index: int,
    spec: P1L8StageSpec,
    opportunity_items: list[dict],
    draft_context: dict,
) -> dict:
    if spec.mode == "off":
        return normalize_education_intervention(
            {
                "source": "p1l8_teacher_off",
                "teacher_kind": "none",
                "goal": "teacher disabled; revision must use AP state field, action competition, and learned action parameters",
                "tick_index": int(tick_index),
                "state_items": [],
                "action_biases": [],
                "feedback": {},
                "notes": ["teacher_off_stage", "no_action_bias_no_teacher_feedback"],
            },
            tick_index=tick_index,
        )
    if spec.mode == "feedback_only":
        return normalize_education_intervention(
            {
                "source": "p1l8_feedback_only_teacher",
                "teacher_kind": "rule_feedback_only",
                "goal": "teacher gives only post-action reward/punishment, no action params",
                "tick_index": int(tick_index),
                "state_items": [
                    {
                        "sa_label": "education_hint::open_draft_revision_feedback_only",
                        "display_text": "teacher watches open draft revision",
                        "family": "education_intervention",
                        "source_type": "external_teacher",
                        "real_energy": 0.06,
                        "cognitive_pressure": 0.02,
                        "anchor_meta": {
                            "schema_id": "p1l8_feedback_only_state/v1",
                            "action_biases_allowed": False,
                            "target_text_teacher_side_only": spec.target_text,
                        },
                    }
                ],
                "action_biases": [],
                "feedback": {},
                "notes": ["feedback_only_stage", "no_action_bias_allowed"],
            },
            tick_index=tick_index,
        )
    strength = spec.teacher_strength
    biases = _teacher_bias_for_opportunity(
        opportunity_items=opportunity_items,
        visible_length=int(draft_context.get("visible_length", 0) or 0),
        last_reread_age=int(draft_context.get("last_reread_age", 9999) or 9999),
        strength=strength,
    )
    return normalize_education_intervention(
        {
            "source": "p1l8_rule_teacher",
            "teacher_kind": "rule_scaffold",
            "goal": "teach open draft revision rhythm: reread -> local insert/delete/replace -> reread -> commit",
            "tick_index": int(tick_index),
            "state_items": [
                {
                    "sa_label": "education_hint::open_draft_revision",
                    "display_text": "open draft revision scaffold",
                    "family": "education_intervention",
                    "source_type": "external_teacher",
                    "real_energy": _round4(0.12 + strength * 0.16),
                    "cognitive_pressure": _round4(0.04 + strength * 0.10),
                    "anchor_meta": {
                        "schema_id": "p1l8_scaffold_state/v1",
                        "skill_id": "skill::open_draft_revision",
                        "teacher_boundary": "external_teacher_not_ap_core",
                    },
                }
            ],
            "action_biases": biases,
            "feedback": {},
            "notes": [
                "external_teacher_scaffold",
                "teacher_does_not_execute_actions",
                "revision_content_from_current_cstar_proxy",
            ],
        },
        tick_index=tick_index,
    )


def _text_distance(left: str, right: str) -> int:
    left = str(left or "")
    right = str(right or "")
    distance = abs(len(left) - len(right))
    distance += sum(1 for a, b in zip(left, right) if a != b)
    return distance


def _merge_feedback(base: dict, extra: dict | None) -> dict:
    extra = dict(extra or {})
    if not extra:
        return dict(base or {})
    merged = dict(base or {})
    for key in ("reward", "punishment", "correctness", "pressure"):
        merged[key] = _round4(min(1.0, float(merged.get(key, 0.0) or 0.0) + float(extra.get(key, 0.0) or 0.0)))
    merged["confidence"] = _round4(max(float(merged.get("confidence", 0.0) or 0.0), float(extra.get("confidence", 0.0) or 0.0)))
    notes = list(merged.get("notes", []) or []) + list(extra.get("notes", []) or [])
    if notes:
        merged["notes"] = list(dict.fromkeys(str(note) for note in notes if str(note)))
    return merged


def _observed_feedback(*, selected_actions: list[dict], events: list[dict]) -> dict:
    ids = {str(row.get("action_id", "") or "") for row in selected_actions or [] if isinstance(row, dict)}
    event_types = {str(event.get("event_type", "") or "") for event in events if isinstance(event, dict)}
    reward = 0.06
    correctness = 0.10
    punishment = 0.0
    pressure = 0.05
    if "action::text_reread" in ids and "reread" in event_types:
        reward += 0.14
        correctness += 0.10
    if "action::text_insert" in ids and "insert" in event_types:
        reward += 0.14
        correctness += 0.12
    if "action::text_delete" in ids and "delete" in event_types:
        reward += 0.14
        correctness += 0.12
    if "action::text_replace" in ids and "replace" in event_types:
        reward += 0.15
        correctness += 0.13
    if "action::text_commit" in ids and "commit" in event_types:
        reward += 0.14
        correctness += 0.12
    if ids and not event_types:
        punishment += 0.12
        pressure += 0.08
    return {
        "schema_id": "p1l8_internal_action_feedback/v1",
        "reward": _round4(reward),
        "punishment": _round4(punishment),
        "correctness": _round4(correctness),
        "pressure": _round4(pressure),
        "confidence": 0.70,
        "notes": ["internal_draft_action_feedback"],
    }


def _teacher_post_feedback(
    *,
    mode: str,
    allow_feedback: bool,
    events: list[dict],
    before_text: str,
    after_text: str,
    target_text: str,
) -> dict:
    if not allow_feedback or mode == "off":
        return {}
    before_distance = _text_distance(before_text, target_text)
    after_distance = _text_distance(after_text, target_text)
    event_types = {str(event.get("event_type", "") or "") for event in events if isinstance(event, dict)}
    reward = 0.0
    correctness = 0.0
    punishment = 0.0
    pressure = 0.03
    notes = ["teacher_post_action_feedback", "target_text_used_only_by_external_teacher"]
    if "reread" in event_types:
        reward += 0.10
        correctness += 0.08
        notes.append("reward_reread_before_revision")
    if event_types & {"insert", "delete", "replace"}:
        if after_distance < before_distance:
            reward += 0.38
            correctness += 0.34
            notes.append("reward_edit_reduces_draft_conflict")
        elif after_distance > before_distance:
            punishment += 0.34
            pressure += 0.16
            notes.append("punish_edit_increases_conflict")
    if "commit" in event_types:
        if after_text == target_text:
            reward += 0.34
            correctness += 0.32
            notes.append("reward_commit_after_resolved_draft")
        else:
            punishment += 0.42
            pressure += 0.20
            notes.append("punish_commit_unresolved_draft")
    if max(reward, correctness, punishment) <= 0.0:
        return {}
    return {
        "schema_id": "p1l8_teacher_post_feedback/v1",
        "reward": _round4(reward),
        "punishment": _round4(punishment),
        "correctness": _round4(correctness),
        "pressure": _round4(pressure),
        "confidence": 0.84,
        "source": "p1l8_external_teacher",
        "notes": notes,
    }


def _cognitive_feelings(*, visible_text: str, target_text: str, opportunity_count: int, support: float) -> dict:
    distance = _text_distance(visible_text, target_text)
    unresolved = min(1.0, distance / max(1, len(target_text)))
    return {
        "channels": {
            "correctness": _round4(max(0.18, 0.76 - unresolved * 0.42)),
            "grasp": _round4(max(0.20, 0.68 - unresolved * 0.30)),
            "pressure": _round4(0.08 + unresolved * 0.22 + opportunity_count * 0.02),
            "dissonance": _round4(0.08 + unresolved * 0.38 + support * 0.18),
            "surprise": _round4(0.06 + unresolved * 0.20),
            "uncertainty": _round4(0.06 + min(0.24, opportunity_count * 0.04)),
        }
    }


def _run_stage(*, planner: ActionConsequencePlanner, spec: P1L8StageSpec) -> dict:
    actuator = TextActionActuator(max_visible_buffer=72)
    _seed_visible_draft(actuator, text=spec.initial_text, tick_offset=spec.tick_offset)
    rows = []
    committed_text = ""
    event_counts = {"insert": 0, "delete": 0, "replace": 0, "reread": 0, "commit": 0}
    first_ticks = {"insert": -1, "delete": -1, "replace": -1, "reread": -1, "commit": -1}
    teacher_action_bias_count = 0
    teacher_feedback_count = 0
    teacher_state_item_count = 0
    parameter_event_count = 0
    parameter_learning_count = 0
    parameter_memory_bias_seen = False
    action_bias_strength_sum = 0.0

    for local_tick in range(spec.max_ticks):
        tick_index = spec.tick_offset + local_tick
        visible_before = actuator.visible_text()
        state_items = actuator.short_term_context_items()
        opportunity_items = _opportunity_state_items(
            visible_text=visible_before,
            imagined_text=spec.target_text,
            support_scale=spec.support_scale,
            source="simulated_cstar_alignment",
        )
        state_items.extend(opportunity_items)
        draft_context = planner.draft_writing_context(state_items, current_tick=tick_index)
        intervention = _teacher_intervention(
            tick_index=tick_index,
            spec=spec,
            opportunity_items=opportunity_items,
            draft_context=draft_context,
        )
        action_biases = list(intervention.get("action_biases", []) or [])
        state_items.extend(list(intervention.get("state_items", []) or []))
        teacher_action_bias_count += len(action_biases)
        teacher_state_item_count += len(list(intervention.get("state_items", []) or []))
        action_bias_strength_sum += sum(abs(float(row.get("drive_delta", 0.0) or 0.0)) for row in action_biases)
        top_support = max([float((item.get("anchor_meta", {}) or {}).get("support", 0.0) or 0.0) for item in opportunity_items] or [0.0])
        feelings = _cognitive_feelings(
            visible_text=visible_before,
            target_text=spec.target_text,
            opportunity_count=len(opportunity_items),
            support=top_support,
        )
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
            innate_action_biases=action_biases,
        )
        selected = list(trace.get("selected_actions", []) or [])
        text_output = actuator.step(
            tick_index=tick_index,
            input_text="",
            selected_actions=selected,
            fast_cn=[],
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
        observed_feedback = _observed_feedback(selected_actions=selected, events=events)
        teacher_feedback = _teacher_post_feedback(
            mode=spec.mode,
            allow_feedback=bool(spec.allow_teacher_feedback),
            events=events,
            before_text=visible_before,
            after_text=after_text,
            target_text=spec.target_text,
        )
        if teacher_feedback:
            teacher_feedback_count += 1
        feedback_for_learning = _merge_feedback(observed_feedback, teacher_feedback)
        planner_feedback = {}
        if spec.train_feedback and selected:
            planner_feedback = planner.record_feedback(
                selected_actions=selected,
                observed_feedback=feedback_for_learning,
                parameter_events=parameter_events,
            )
            parameter_learning_count += len(list(planner_feedback.get("parameter_estimates", []) or []))

        candidate_rows = _candidate_rows(trace)
        if any("parameter_memory_bias" in list(candidate.get("notes", []) or []) for candidate in candidate_rows):
            parameter_memory_bias_seen = True
        rows.append(
            {
                "tick": local_tick,
                "tick_index": tick_index,
                "mode": spec.mode,
                "visible_text_before": visible_before,
                "visible_text": after_text,
                "target_text": spec.target_text,
                "distance_before": _text_distance(visible_before, spec.target_text),
                "distance_after": _text_distance(after_text, spec.target_text),
                "opportunities": [dict(item.get("anchor_meta", {}) or {}) for item in opportunity_items],
                "draft_context": draft_context,
                "cognitive_feelings": dict(feelings.get("channels", {}) or {}),
                "teacher_intervention": {
                    "state_items": list(intervention.get("state_items", []) or []),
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
                    for action in selected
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
            }
        )
        if committed_text == spec.target_text:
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
        "schema_id": "p1l8_open_draft_revision_stage/v1",
        "label": spec.label,
        "mode": spec.mode,
        "meaning": spec.meaning,
        "initial_text": spec.initial_text,
        "target_text": spec.target_text,
        "final_visible_text": final_visible,
        "committed_text": committed_text,
        "committed_or_final_text": committed_or_final,
        "exact_target": committed_or_final == spec.target_text,
        "teacher_action_bias_count": teacher_action_bias_count,
        "teacher_state_item_count": teacher_state_item_count,
        "teacher_feedback_count": teacher_feedback_count,
        "action_bias_strength_sum": _round4(action_bias_strength_sum),
        "parameter_event_count": parameter_event_count,
        "parameter_learning_count": parameter_learning_count,
        "parameter_memory_bias_seen": parameter_memory_bias_seen,
        "event_counts": event_counts,
        "first_ticks": first_ticks,
        "operation_order": operation_order,
        "reread_before_first_edit": _reread_before_first_edit(first_ticks),
        "rows": rows,
        "humanlike_details": _humanlike_details(rows),
    }


def _reread_before_first_edit(first_ticks: dict) -> bool:
    def _tick(key: str) -> int:
        try:
            return int(first_ticks.get(key, -1))
        except (TypeError, ValueError):
            return -1

    reread_tick = _tick("reread")
    edit_ticks = [_tick(key) for key in ("insert", "delete", "replace") if _tick(key) >= 0]
    return bool(reread_tick >= 0 and edit_ticks and reread_tick <= min(edit_ticks))


def _humanlike_details(rows: list[dict]) -> list[dict]:
    details = []
    for row in rows:
        selected = list(row.get("selected_actions", []) or [])
        events = [str(event.get("event_type", "") or "") for event in list(row.get("text_events", []) or [])]
        opportunities = list(row.get("opportunities", []) or [])
        notes = []
        if opportunities:
            top = dict(opportunities[0])
            notes.append(
                f"看到局部冲突: {top.get('operation')} span={top.get('span')} candidate={top.get('candidate_text')} support={top.get('support')}"
            )
        if "action::text_reread" in selected:
            notes.append("先回读自己的草稿, 让可见文本重新进入状态池")
        if "insert" in events:
            notes.append("少字图景触发带参插入")
        if "delete" in events:
            notes.append("多字/冗余图景触发带参删除")
        if "replace" in events:
            notes.append("局部冲突图景触发带参替换")
        if "commit" in events:
            notes.append("冲突收束后提交内部草稿")
        if any("parameter_memory_bias" in list(candidate.get("notes", []) or []) for candidate in list(row.get("candidates", []) or [])):
            notes.append("候选行动受到参数化行动记忆影响")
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


def _run_no_reread_guard(planner: ActionConsequencePlanner, *, tick_offset: int = 900) -> dict:
    actuator = TextActionActuator(max_visible_buffer=32)
    _seed_visible_draft(actuator, text="我喜观察", tick_offset=tick_offset)
    state_items = actuator.short_term_context_items()
    state_items.extend(_opportunity_state_items(visible_text=actuator.visible_text(), imagined_text="我喜欢观察", support_scale=1.0, source="simulated_cstar_alignment"))
    feelings = _cognitive_feelings(visible_text=actuator.visible_text(), target_text="我喜欢观察", opportunity_count=1, support=0.9)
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
        "schema_id": "p1l8_no_reread_guard/v1",
        "label": "teacher_off_no_reread_guard",
        "visible_text": actuator.visible_text(),
        "selected_actions": selected,
        "candidates": _candidate_rows(trace),
        "immediate_edit_selected": any(action in selected for action in ("action::text_insert", "action::text_delete", "action::text_replace")),
        "reread_selected": "action::text_reread" in selected,
        "passed": bool("action::text_reread" in selected and not any(action in selected for action in ("action::text_insert", "action::text_delete", "action::text_replace"))),
    }


def _run_coherent_guard(planner: ActionConsequencePlanner, *, tick_offset: int = 940) -> dict:
    spec = P1L8StageSpec(
        label="teacher_off_coherent_guard",
        target_text="我喜欢观察",
        initial_text="我喜欢观察",
        mode="off",
        train_feedback=False,
        allow_teacher_feedback=False,
        tick_offset=tick_offset,
        max_ticks=8,
        support_scale=0.0,
        meaning="already coherent draft has no revision opportunity and should not be randomly edited",
    )
    stage = _run_stage(planner=planner, spec=spec)
    edited = any(stage["event_counts"].get(key, 0) > 0 for key in ("insert", "delete", "replace"))
    stage["passed"] = bool(not edited and stage["committed_or_final_text"] == spec.target_text)
    return stage


def _build_payload() -> dict:
    trained_planner = _planner()
    stages = {
        "strong_missing_insert": _run_stage(
            planner=trained_planner,
            spec=P1L8StageSpec(
                label="strong_missing_insert",
                target_text="我喜欢观察",
                initial_text="我喜观察",
                mode="strong_scaffold",
                teacher_strength=0.90,
                tick_offset=100,
                meaning="strong teacher demonstrates reread then insert for a missing local token",
            ),
        ),
        "strong_extra_delete": _run_stage(
            planner=trained_planner,
            spec=P1L8StageSpec(
                label="strong_extra_delete",
                target_text="我喜欢整理",
                initial_text="我喜欢欢整理",
                mode="strong_scaffold",
                teacher_strength=0.84,
                tick_offset=220,
                meaning="strong teacher demonstrates reread then delete for an extra repeated local token",
            ),
        ),
        "weak_order_replace": _run_stage(
            planner=trained_planner,
            spec=P1L8StageSpec(
                label="weak_order_replace",
                target_text="我喜欢复盘",
                initial_text="我喜欢回看",
                mode="weak_scaffold",
                teacher_strength=0.42,
                tick_offset=360,
                meaning="weak teacher demonstrates local replacements for a phrase/order-like fragment conflict",
            ),
        ),
        "feedback_only_multi_conflict": _run_stage(
            planner=trained_planner,
            spec=P1L8StageSpec(
                label="feedback_only_multi_conflict",
                target_text="我喜欢复盘记录",
                initial_text="我喜换复记录",
                mode="feedback_only",
                train_feedback=True,
                allow_teacher_feedback=True,
                tick_offset=520,
                max_ticks=34,
                meaning="teacher gives only rewards/punishments while AP uses opportunities and learned edit parameters",
            ),
        ),
        "teacher_off_mixed_revision": _run_stage(
            planner=trained_planner,
            spec=P1L8StageSpec(
                label="teacher_off_mixed_revision",
                target_text="我喜欢观察记录",
                initial_text="我喜观察记录呀",
                mode="off",
                train_feedback=False,
                allow_teacher_feedback=False,
                tick_offset=700,
                max_ticks=30,
                meaning="teacher fully off; a new mixed missing+extra draft must be revised through AP's own action field",
            ),
        ),
    }
    no_reread_guard = _run_no_reread_guard(trained_planner)
    coherent_guard = _run_coherent_guard(trained_planner)
    stages["teacher_off_no_reread_guard"] = no_reread_guard
    stages["teacher_off_coherent_guard"] = coherent_guard
    teacher_off = stages["teacher_off_mixed_revision"]
    parameter_memory = dict(((teacher_off.get("rows", []) or [{}])[-1].get("drive_state", {}) or {}).get("parameter_memory", {}) or {})
    records_by_action = {
        str(estimate.get("action_id", "") or ""): list(estimate.get("records", []) or [])
        for estimate in list(parameter_memory.get("estimates", []) or [])
    }
    pass_conditions = {
        "strong_missing_insert_passes": bool(stages["strong_missing_insert"]["exact_target"] and stages["strong_missing_insert"]["event_counts"]["insert"] > 0),
        "strong_extra_delete_passes": bool(stages["strong_extra_delete"]["exact_target"] and stages["strong_extra_delete"]["event_counts"]["delete"] > 0),
        "weak_order_replace_passes": bool(stages["weak_order_replace"]["exact_target"] and stages["weak_order_replace"]["event_counts"]["replace"] > 0),
        "feedback_only_has_no_action_bias": stages["feedback_only_multi_conflict"]["teacher_action_bias_count"] == 0,
        "feedback_only_multi_conflict_passes": bool(stages["feedback_only_multi_conflict"]["exact_target"] and stages["feedback_only_multi_conflict"]["teacher_feedback_count"] > 0),
        "insert_delete_replace_enter_parameter_memory": bool(
            records_by_action.get("action::text_insert")
            and records_by_action.get("action::text_delete")
            and records_by_action.get("action::text_replace")
        ),
        "teacher_off_has_no_action_bias": teacher_off["teacher_action_bias_count"] == 0,
        "teacher_off_has_no_teacher_feedback": teacher_off["teacher_feedback_count"] == 0,
        "teacher_off_mixed_revision_passes": bool(teacher_off["exact_target"]),
        "teacher_off_uses_at_least_two_edit_types": sum(1 for key in ("insert", "delete", "replace") if teacher_off["event_counts"].get(key, 0) > 0) >= 2,
        "teacher_off_reread_before_edit": bool(teacher_off["reread_before_first_edit"]),
        "teacher_off_trace_shows_parameter_memory_bias": bool(teacher_off["parameter_memory_bias_seen"]),
        "no_reread_guard_blocks_immediate_edit": bool(no_reread_guard["passed"]),
        "coherent_guard_prevents_random_edit": bool(coherent_guard["passed"]),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    return {
        "schema_id": "p1l8_open_draft_revision/v1",
        "title": "APV2.1 P1-L-8 多错法开放草稿修订",
        "artifact_id": "p1l8_open_draft_revision",
        "teacher_boundary": {
            "ap_core_role": "planner + state field + text actuator + outcome memory + parameter memory",
            "target_text_scope": "external_teacher_and_evaluator_only",
            "cstar_proxy_scope": "simulated_cstar_alignment emits state-field opportunities, never executes edits",
            "teacher_off_contract": "no action bias and no teacher feedback",
        },
        "philosophy": {
            "not_spellchecker": "no typo dictionary, no grammar checker, no hidden direct correction executor",
            "not_high_virtual_hard_replace": "revision opportunity only creates candidates; recent reread and action competition still decide",
            "all_sa_first_class": "draft text, reread events, revision opportunities, actions, feedback, and feelings enter the same state-field story",
            "humanlike_tick_window": "1 tick ~= 0.1s; multi-error correction is evaluated across several ticks",
            "honest_proxy": "the better imagined text is represented by a controlled C* proxy in this experiment, not full open-world semantic writing",
        },
        "plain_explanation": (
            "这轮像观察一个孩子改草稿: 草稿里可能少了一个字、多写了一个字、顺序不顺, 或者几处地方都怪怪的。"
            "老师一开始只示范“先看一眼, 再局部改”, 后面逐步减少帮助, 最后完全关闭。"
            "我们看 AP 是否还能先回读自己的草稿, 再用插入、删除、替换这些带参数动作一点点修好。"
        ),
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "meaning": "humanlike behavior is judged across continuous multi-tick revision windows",
        },
        "stages": stages,
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "teacher_off_committed_text": teacher_off["committed_or_final_text"],
            "teacher_off_operation_order": teacher_off["operation_order"],
            "teacher_off_action_bias_count": teacher_off["teacher_action_bias_count"],
            "teacher_off_feedback_count": teacher_off["teacher_feedback_count"],
            "parameter_record_counts": {action: len(rows) for action, rows in records_by_action.items()},
            "humanlike_highlights": _public_highlights(stages),
            "honest_limits": [
                "这是受控内部草稿实验, 不是开放世界完整语言审稿器。",
                "simulated_cstar_alignment 是当前实验里的 C* 想象代理, 它只给状态池局部机会, 不直接执行修订。",
                "teacher-off 阶段没有教师 action_bias 和教师反馈, 但仍有受控 C* 代理输入; 后续还要测试更弱代理和真实多模态输入。",
                "text_commit 仍是内部草稿提交 trace, 不是真实网络发送。",
            ],
        },
    }


def _public_highlights(stages: dict) -> list[str]:
    off = stages["teacher_off_mixed_revision"]
    return [
        f"少字训练: `{stages['strong_missing_insert']['initial_text']}` 经过回读和 insert 修到 `{stages['strong_missing_insert']['committed_or_final_text']}`。",
        f"多字训练: `{stages['strong_extra_delete']['initial_text']}` 经过回读和 delete 修到 `{stages['strong_extra_delete']['committed_or_final_text']}`。",
        f"顺序/片段训练: `{stages['weak_order_replace']['initial_text']}` 通过多次局部 replace 修到 `{stages['weak_order_replace']['committed_or_final_text']}`。",
        f"只奖惩阶段 action_bias={stages['feedback_only_multi_conflict']['teacher_action_bias_count']}, 仍修到 `{stages['feedback_only_multi_conflict']['committed_or_final_text']}`。",
        f"教师关闭新组合: action_bias={off['teacher_action_bias_count']}, feedback={off['teacher_feedback_count']}, 操作序列 {off['operation_order']}, 最终 `{off['committed_or_final_text']}`。",
        f"保护项: 无回读 guard passed={stages['teacher_off_no_reread_guard']['passed']}; 通顺文本不乱改 passed={stages['teacher_off_coherent_guard']['passed']}。",
    ]


def run_p1l8_open_draft_revision(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l8_open_draft_revision"
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    json_path = output_root / "p1l8_open_draft_revision_latest.json"
    html_path = output_root / "APV21_P1L8_open_draft_revision.html"
    md_path = output_root / "APV21_P1L8_open_draft_revision.md"
    png_path = output_root / "APV21_P1L8_summary.png"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_markdown(payload), encoding="utf-8")
    html_path.write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, png_path)
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "html": str(html_path.resolve()),
        "markdown": str(md_path.resolve()),
        "summary_png": str(png_path.resolve()),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    stages = dict(payload.get("stages", {}) or {})
    lines = [
        "# APV2.1 P1-L-8 多错法开放草稿修订",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- 教师关闭最终内容: `{summary.get('teacher_off_committed_text', '')}`",
        f"- 教师关闭操作序列: `{summary.get('teacher_off_operation_order', [])}`",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", "")),
        "",
        "## 哲学解释",
    ]
    for key, value in dict(payload.get("philosophy", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 教师边界"])
    for key, value in dict(payload.get("teacher_boundary", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 拟人证据亮点"])
    for item in list(summary.get("humanlike_highlights", []) or []):
        lines.append(f"- {item}")
    lines.extend(["", "## 验收项"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 阶段 tick 摘要"])
    for stage_id, stage in stages.items():
        if not isinstance(stage, dict) or "rows" not in stage:
            continue
        lines.append(f"### {stage_id}")
        lines.append(
            f"- initial `{stage.get('initial_text', '')}`, target `{stage.get('target_text', '')}`, final `{stage.get('committed_or_final_text', stage.get('final_visible_text', ''))}`, "
            f"bias {stage.get('teacher_action_bias_count')}, feedback {stage.get('teacher_feedback_count')}, events {stage.get('event_counts')}"
        )
        for row in list(stage.get("humanlike_details", []) or [])[:12]:
            notes = "; ".join(list(row.get("notes", []) or []))
            lines.append(f"- tick {row.get('tick')}: `{row.get('visible_text', '')}`; {notes}")
    lines.extend(["", "## 诚实边界"])
    for item in list(summary.get("honest_limits", []) or []):
        lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    stages = dict(payload.get("stages", {}) or {})
    cards = []
    for label, stage_id in [
        ("少字插入", "strong_missing_insert"),
        ("多字删除", "strong_extra_delete"),
        ("片段替换", "weak_order_replace"),
        ("只奖惩", "feedback_only_multi_conflict"),
        ("教师关闭", "teacher_off_mixed_revision"),
        ("通顺保护", "teacher_off_coherent_guard"),
    ]:
        stage = dict(stages.get(stage_id, {}) or {})
        cards.append(
            f"<section class='card'><div class='label'>{_html_escape(label)}</div>"
            f"<div class='value'>{_html_escape(stage.get('committed_or_final_text', stage.get('final_visible_text', '')))}</div>"
            f"<p>{_html_escape(stage.get('meaning', ''))}</p></section>"
        )
    highlights = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("humanlike_highlights", []) or []))
    limits = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("honest_limits", []) or []))
    boundary = "".join(
        f"<li><code>{_html_escape(key)}</code>: {_html_escape(value)}</li>"
        for key, value in dict(payload.get("teacher_boundary", {}) or {}).items()
    )
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    stage_sections = []
    for stage_id, stage in stages.items():
        if not isinstance(stage, dict) or "rows" not in stage:
            continue
        rows = []
        for row in list(stage.get("humanlike_details", []) or [])[:18]:
            events = ", ".join(list(row.get("text_events", []) or []))
            notes = "; ".join(list(row.get("notes", []) or []))
            rows.append(
                "<tr>"
                f"<td>{_html_escape(row.get('tick', ''))}</td>"
                f"<td>{_html_escape(', '.join(row.get('selected_actions', [])))}</td>"
                f"<td>{_html_escape(events)}</td>"
                f"<td>{_html_escape(row.get('visible_text', ''))}</td>"
                f"<td>{_html_escape(notes)}</td>"
                "</tr>"
            )
        stage_sections.append(
            f"""
            <section class="panel">
              <h2>{_html_escape(stage_id)}</h2>
              <p>{_html_escape(stage.get('meaning', ''))}</p>
              <p>initial: <code>{_html_escape(stage.get('initial_text', ''))}</code> / target: <code>{_html_escape(stage.get('target_text', ''))}</code> / final: <code>{_html_escape(stage.get('committed_or_final_text', stage.get('final_visible_text', '')))}</code> / bias: {stage.get('teacher_action_bias_count')} / feedback: {stage.get('teacher_feedback_count')}</p>
              <table><thead><tr><th>tick</th><th>行动</th><th>文本事件</th><th>可见草稿</th><th>拟人解释</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
            </section>
            """
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-8 多错法开放草稿修订</title>
  <style>
    :root {{ color-scheme: light; --ink:#1f2933; --muted:#5f6f7e; --line:#d9e2ec; --bg:#f7f9fb; --accent:#245b62; --ok:#1f7a55; --warn:#a35f2d; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Segoe UI",Arial,sans-serif; color:var(--ink); background:var(--bg); }}
    header {{ padding:34px 44px 22px; background:#fff; border-bottom:1px solid var(--line); }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    p {{ color:var(--muted); line-height:1.75; }}
    main {{ max-width:1220px; margin:0 auto; padding:24px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:14px; }}
    .card,.panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; margin-bottom:16px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ font-size:22px; margin-top:6px; color:var(--accent); font-weight:700; word-break:break-all; }}
    h2 {{ font-size:20px; margin:0 0 12px; }}
    ul {{ line-height:1.8; }}
    li b {{ float:right; color:var(--ok); }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; background:#fff; }}
    th,td {{ border-top:1px solid var(--line); padding:9px 8px; vertical-align:top; text-align:left; }}
    th {{ color:#405261; background:#f0f4f8; }}
    code {{ background:#eef2f7; padding:2px 5px; border-radius:4px; }}
    .boundary {{ border-left:4px solid var(--warn); }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-8 多错法开放草稿修订</h1>
  <p>{_html_escape(payload.get('plain_explanation', ''))}</p>
</header>
<main>
  <section class="grid">{''.join(cards)}</section>
  <section class="panel"><h2>拟人证据亮点</h2><ul>{highlights}</ul></section>
  <section class="panel"><h2>教师边界</h2><ul>{boundary}</ul></section>
  <section class="panel"><h2>验收项</h2><ul>{conditions}</ul></section>
  <section class="panel boundary"><h2>诚实边界</h2><ul>{limits}</ul></section>
  {''.join(stage_sections)}
</main>
</body>
</html>"""


def _summary_png(payload: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(32)
    body_font = _summary_font(22)
    small_font = _summary_font(18)
    summary = dict(payload.get("summary", {}) or {})
    stages = dict(payload.get("stages", {}) or {})
    draw.rectangle((0, 0, 1280, 108), fill="#ffffff")
    draw.text((44, 28), "APV2.1 P1-L-8 多错法开放草稿修订", font=title_font, fill="#1f2933")
    draw.text((44, 73), "少字 / 多字 / 片段错 / 多处冲突 -> 回读后分步局部修订", font=small_font, fill="#64748b")
    labels = [
        ("少字", stages["strong_missing_insert"].get("committed_or_final_text", "")),
        ("多字", stages["strong_extra_delete"].get("committed_or_final_text", "")),
        ("片段", stages["weak_order_replace"].get("committed_or_final_text", "")),
        ("只奖惩", stages["feedback_only_multi_conflict"].get("committed_or_final_text", "")),
        ("教师关闭", stages["teacher_off_mixed_revision"].get("committed_or_final_text", "")),
        ("通顺保护", stages["teacher_off_coherent_guard"].get("committed_or_final_text", "")),
    ]
    x0, y0 = 44, 140
    card_w, card_h = 376, 86
    for index, (label, value) in enumerate(labels):
        col = index % 3
        row = index // 3
        x = x0 + col * (card_w + 18)
        y = y0 + row * (card_h + 18)
        draw.rounded_rectangle((x, y, x + card_w, y + card_h), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 14), str(label), font=small_font, fill="#64748b")
        draw.text((x + 18, y + 42), str(value) or "(none)", font=body_font, fill="#245b62")
    y = 350
    for text in list(summary.get("humanlike_highlights", []) or [])[:5]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((72, y), line, font=small_font, fill="#1f2933")
            y += 28
    draw.rounded_rectangle((44, 618, 1236, 676), radius=8, fill="#ffffff", outline="#d9e2ec")
    footer = f"passed={summary.get('passed')} | teacher_off_bias={summary.get('teacher_off_action_bias_count')} | teacher_feedback={summary.get('teacher_off_feedback_count')} | ops={summary.get('teacher_off_operation_order')}"
    draw.text((72, 638), footer, font=small_font, fill="#64748b")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l8_open_draft_revision(), ensure_ascii=False, indent=2))
