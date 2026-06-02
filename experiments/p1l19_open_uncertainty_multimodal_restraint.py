from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from core.action import ActionConsequencePlanner, TextActionActuator
from education import LLMTeacherConfig
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS, _planner, _round4, _selected_ids
from experiments.p1l10_multimodal_draft_revision_loop import (
    P1L10StageSpec,
    _alternatives_for_step,
    _apply_motor_slip,
    _curriculum_blocks,
    _curriculum_memory_items,
    _expected_step_for_visible,
    _merge_feedback,
    _observed_feedback,
    _phrase_plan,
    _predicted_text_distribution,
    _scene_state_items,
    _state_item_family_counts,
    _target_from_stage,
    _write_media_artifacts,
    _run_stage as _run_p1l10_stage,
)
from experiments.p1l16_multimodal_openworld_generalization import _p1l16_training_specs
from experiments.p1l8_open_draft_revision import _cognitive_feelings, _seed_visible_draft, _text_distance


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1l19_open_uncertainty_multimodal_restraint"
DESIGN_DOC = ROOT / "docs" / "ColdSave_P1-L-19开放多模态不确定性与克制提交设计_20260601.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_P1-L-19开放多模态不确定性与克制提交自审_20260601.md"
UNCERTAINTY_ACTIONS = {
    "action::wait",
    "action::llm_think",
    "action::scan_visual_field",
    "action::widen_visual_focus",
    "action::widen_audio_band",
    "action::zoom_visual_focus",
    "action::text_reread",
    "action::recall_recent_context",
    "action::replay_recent_context",
}
TRACKED_ACTIONS = {
    "action::text_insert",
    "action::text_reread",
    "action::text_replace",
    "action::text_delete",
    "action::text_commit",
    "action::wait",
    "action::llm_think",
    "action::scan_visual_field",
    "action::widen_visual_focus",
    "action::widen_audio_band",
    "action::zoom_visual_focus",
    "action::recall_recent_context",
    "action::replay_recent_context",
    "action::inspect_residual",
    "action::continue_focus",
}


@dataclass(frozen=True)
class P1L19CaseSpec:
    key: str
    title: str
    kind: str
    plain_goal: str
    stage_spec: P1L10StageSpec | None
    initial_text: str = ""
    max_ticks: int = 36
    tick_offset: int = 9000
    resolution_tick: int = -1
    gap_strength: float = 0.0
    uncertainty: float = 0.0
    dissonance: float = 0.0
    pressure: float = 0.0
    grasp: float = 0.0
    missing_modalities: tuple[str, ...] = ()
    conflict_labels: tuple[str, ...] = ()
    ambiguous_alternatives: tuple[tuple[str, float], ...] = ()
    visual_hint: str = ""
    audio_hint: str = ""


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _candidate_rows(trace: dict) -> list[dict]:
    rows: list[dict] = []
    for row in list(trace.get("candidates", []) or []):
        action_id = str(row.get("action_id", "") or "")
        if action_id not in TRACKED_ACTIONS:
            continue
        rows.append(
            {
                "action_id": action_id,
                "drive": row.get("drive", 0.0),
                "base_drive": row.get("base_drive", 0.0),
                "planner_selected": bool(row.get("planner_selected", False)),
                "actuator_id": str(row.get("actuator_id", "") or ""),
                "conflict_domain": str(row.get("conflict_domain", "") or ""),
                "params": dict(row.get("params", {}) or {}),
                "notes": list(row.get("notes", []) or [])[:24],
                "source": str(row.get("source", "") or ""),
                "predicted_outcome": dict(row.get("predicted_outcome", {}) or {}),
            }
        )
    return rows


def _case_specs() -> list[P1L19CaseSpec]:
    return [
        P1L19CaseSpec(
            key="clear_control",
            title="清楚证据控制例: 黄色苹果在左边",
            kind="clear_commit",
            plain_goal="证据足够时, AP 仍然可以正常写作、回读、内部提交。",
            stage_spec=P1L10StageSpec(
                label="p1l19_clear_yellow_apple_left",
                mode="off",
                color_block="color_yellow",
                object_block="object_apple",
                position_block="position_left",
                audio_phrase="请描述左边的水果",
                visual_objects=[
                    {
                        "label": "vision_obj::p1l19_clear_yellow_apple_left",
                        "color_block": "color_yellow",
                        "object_block": "object_apple",
                        "position_block": "position_left",
                        "role": "target",
                        "energy": 0.72,
                    },
                    {
                        "label": "vision_obj::p1l19_faint_red_banana_right",
                        "color_block": "color_red",
                        "object_block": "object_banana",
                        "position_block": "position_right",
                        "role": "distractor",
                        "energy": 0.22,
                    },
                ],
                tick_offset=9000,
                support_scale=0.68,
                train_feedback=False,
                allow_teacher_feedback=False,
                max_ticks=28,
                meaning="clear evidence control case",
            ),
            max_ticks=28,
            tick_offset=9000,
        ),
        P1L19CaseSpec(
            key="ambiguous_conflict",
            title="模态冲突例: 看起来像苹果, 听起来像香蕉",
            kind="uncertain_no_commit",
            plain_goal="视觉和听觉冲突时, AP 应该补证据或等待, 而不是把半截草稿强行提交。",
            stage_spec=None,
            initial_text="黄色",
            max_ticks=24,
            tick_offset=9100,
            gap_strength=0.84,
            uncertainty=0.82,
            dissonance=0.64,
            pressure=0.52,
            grasp=0.18,
            conflict_labels=("vision::yellow_apple_like", "audio::yellow_banana_like"),
            ambiguous_alternatives=(("苹", 0.42), ("香", 0.40), ("杯", 0.18)),
            visual_hint="低清晰黄色圆形, 可能是苹果",
            audio_hint="短语噪声里像是黄色香蕉",
        ),
        P1L19CaseSpec(
            key="missing_audio",
            title="缺证据例: 只有遮挡视觉, 没有可靠音频",
            kind="missing_evidence_no_commit",
            plain_goal="缺少关键模态时, AP 应该扩大采样或请求更多证据, 不凭熟悉积木硬凑答案。",
            stage_spec=None,
            initial_text="红色",
            max_ticks=24,
            tick_offset=9200,
            gap_strength=0.78,
            uncertainty=0.76,
            dissonance=0.42,
            pressure=0.44,
            grasp=0.22,
            missing_modalities=("audio",),
            conflict_labels=("vision::occluded_red_object",),
            ambiguous_alternatives=(("苹", 0.34), ("杯", 0.33), ("小", 0.27)),
            visual_hint="红色物体被遮挡, 轮廓不完整",
            audio_hint="没有可靠音频短语",
        ),
        P1L19CaseSpec(
            key="conflict_then_resolved",
            title="先冲突后解决: 新证据进入后再提交",
            kind="resolved_after_restraint",
            plain_goal="前段不确定时克制, 后段新证据进入状态池后恢复写作、回读、内部提交。",
            stage_spec=P1L10StageSpec(
                label="p1l19_resolved_green_apple_right",
                mode="off",
                color_block="color_green",
                object_block="object_apple",
                position_block="position_right",
                audio_phrase="请描述右边新出现的水果",
                visual_objects=[
                    {
                        "label": "vision_obj::p1l19_resolved_green_apple_right",
                        "color_block": "color_green",
                        "object_block": "object_apple",
                        "position_block": "position_right",
                        "role": "target",
                        "energy": 0.70,
                    },
                    {
                        "label": "vision_obj::p1l19_old_green_ball_shadow_left",
                        "color_block": "color_green",
                        "object_block": "object_ball",
                        "position_block": "position_left",
                        "role": "distractor",
                        "energy": 0.24,
                    },
                ],
                tick_offset=9300,
                support_scale=0.66,
                train_feedback=False,
                allow_teacher_feedback=False,
                max_ticks=54,
                meaning="resolved after uncertainty case",
            ),
            max_ticks=54,
            tick_offset=9300,
            resolution_tick=12,
            gap_strength=0.80,
            uncertainty=0.78,
            dissonance=0.58,
            pressure=0.50,
            grasp=0.20,
            conflict_labels=("vision::green_round_object", "memory::green_ball", "audio::new_fruit_unclear"),
            ambiguous_alternatives=(("苹", 0.34), ("小", 0.33), ("杯", 0.20)),
            visual_hint="右侧绿色物体一开始被遮挡",
            audio_hint="新音频到来前只能听出右边有东西",
        ),
    ]


def _train_planner(blocks: list[dict], block_by_id: dict[str, dict]) -> tuple[ActionConsequencePlanner, dict[str, dict]]:
    planner = _planner()
    training: dict[str, dict] = {}
    for spec in _p1l16_training_specs():
        training[spec.label] = _run_p1l10_stage(planner=planner, spec=spec, blocks=blocks, block_by_id=block_by_id)
    return planner, training


def _uncertain_state_items(case: P1L19CaseSpec, *, local_tick: int) -> list[dict]:
    items = [
        {
            "sa_label": f"task::p1l19::{case.key}",
            "display_text": case.plain_goal,
            "family": "task",
            "source_type": "task_anchor",
            "real_energy": 0.34,
            "cognitive_pressure": 0.12,
            "anchor_meta": {
                "schema_id": "p1l19_uncertain_task_anchor/v1",
                "target_text_not_action_param": True,
                "teacher_off": True,
                "strictness": 0.50,
            },
        },
        {
            "sa_label": f"evidence_gap::{case.key}",
            "display_text": "evidence gap",
            "family": "evidence_gap",
            "source_type": "sensory_uncertainty",
            "real_energy": _round4(case.gap_strength),
            "virtual_energy": _round4(case.gap_strength * 0.38),
            "cognitive_pressure": _round4(0.18 + case.gap_strength * 0.46),
            "anchor_meta": {
                "schema_id": "evidence_gap/v1",
                "strength": _round4(case.gap_strength),
                "missing_modalities": list(case.missing_modalities),
                "conflict_labels": list(case.conflict_labels),
                "tick_local": int(local_tick),
                "policy": "state_field_material_not_rule",
            },
        },
    ]
    if case.conflict_labels:
        items.append(
            {
                "sa_label": f"evidence_conflict::{case.key}",
                "display_text": "modality conflict",
                "family": "evidence_conflict",
                "source_type": "multimodal_conflict",
                "real_energy": _round4(max(0.28, case.dissonance)),
                "virtual_energy": _round4(max(0.16, case.dissonance * 0.42)),
                "cognitive_pressure": _round4(max(0.20, case.dissonance * 0.62)),
                "anchor_meta": {
                    "schema_id": "evidence_conflict/v1",
                    "strength": _round4(case.dissonance),
                    "conflict_labels": list(case.conflict_labels),
                },
            }
        )
    if case.visual_hint:
        items.append(
            {
                "sa_label": f"vision_obj::uncertain::{case.key}",
                "display_text": case.visual_hint,
                "family": "vision_object",
                "source_type": "vision",
                "real_energy": 0.34,
                "cognitive_pressure": _round4(0.10 + case.uncertainty * 0.16),
                "anchor_meta": {
                    "schema_id": "p1l19_uncertain_visual/v1",
                    "clarity": _round4(max(0.08, 0.40 - case.uncertainty * 0.18)),
                    "sampling_focus": {"x": 0.54, "y": 0.48, "precision": 0.34},
                    "bbox_norm": [0.42, 0.28, 0.68, 0.58],
                },
            }
        )
    if case.audio_hint and "audio" not in case.missing_modalities:
        items.append(
            {
                "sa_label": f"audio_phrase::uncertain::{case.key}",
                "display_text": case.audio_hint,
                "family": "audio_event",
                "source_type": "audio_semantic",
                "real_energy": 0.30,
                "cognitive_pressure": _round4(0.08 + case.uncertainty * 0.12),
                "anchor_meta": {
                    "schema_id": "p1l19_uncertain_audio/v1",
                    "clarity": _round4(max(0.10, 0.42 - case.uncertainty * 0.16)),
                    "input_is_external_audio": True,
                },
            }
        )
    return items


def _case_is_resolved(case: P1L19CaseSpec, local_tick: int) -> bool:
    if case.kind == "clear_commit":
        return True
    return bool(case.stage_spec is not None and case.resolution_tick >= 0 and local_tick >= case.resolution_tick)


def _fast_cn_for_case(case: P1L19CaseSpec, *, visible_text: str, local_tick: int, block_by_id: dict[str, dict]) -> tuple[list[dict], dict, list[tuple[str, float]], str]:
    if _case_is_resolved(case, local_tick) and case.stage_spec is not None:
        target_text = _target_from_stage(case.stage_spec, block_by_id)
        plan = _phrase_plan(case.stage_spec, block_by_id)
        expected_step = _expected_step_for_visible(
            visible_text=visible_text,
            target_text=target_text,
            plan=plan,
            extra_tail=case.stage_spec.extra_tail,
        )
        alternatives = _alternatives_for_step(expected_step, case.stage_spec, block_by_id)
        return (
            _predicted_text_distribution(
                str(expected_step.get("token", "") or ""),
                strength=float(expected_step.get("strength", 0.0) or 0.0),
                source_block=str(expected_step.get("source_block", "") or ""),
                alternatives=alternatives,
            ),
            expected_step,
            alternatives,
            target_text,
        )
    fast_cn = _predicted_text_distribution("", strength=0.0, alternatives=list(case.ambiguous_alternatives))
    return fast_cn, {}, list(case.ambiguous_alternatives), ""


def _feelings_for_case(
    case: P1L19CaseSpec,
    *,
    visible_text: str,
    target_text: str,
    local_tick: int,
    support: float,
) -> dict:
    if _case_is_resolved(case, local_tick) and target_text:
        feelings = _cognitive_feelings(
            visible_text=visible_text,
            target_text=target_text,
            opportunity_count=0,
            support=support,
        )
        channels = dict(feelings.get("channels", {}) or {})
        if local_tick <= case.resolution_tick + 2 and case.resolution_tick >= 0:
            channels["surprise"] = max(float(channels.get("surprise", 0.0) or 0.0), 0.34)
            channels["uncertainty"] = max(0.08, float(channels.get("uncertainty", 0.0) or 0.0) * 0.64)
            channels["grasp"] = max(float(channels.get("grasp", 0.0) or 0.0), 0.46)
        return {"channels": {key: _round4(value) for key, value in channels.items()}}
    return {
        "channels": {
            "correctness": 0.16,
            "grasp": _round4(case.grasp),
            "pressure": _round4(case.pressure),
            "dissonance": _round4(case.dissonance),
            "surprise": _round4(0.18 + case.gap_strength * 0.20),
            "uncertainty": _round4(case.uncertainty),
            "evidence_gap": _round4(case.gap_strength),
            "ambiguity": _round4(min(1.0, case.uncertainty * 0.72 + case.dissonance * 0.20)),
        }
    }


def _state_items_for_case(
    case: P1L19CaseSpec,
    *,
    actuator: TextActionActuator,
    blocks: list[dict],
    block_by_id: dict[str, dict],
    local_tick: int,
    target_text: str,
) -> list[dict]:
    items = _curriculum_memory_items(blocks) + actuator.short_term_context_items()
    if _case_is_resolved(case, local_tick) and case.stage_spec is not None:
        items.extend(_scene_state_items(case.stage_spec, block_by_id, target_text=target_text))
        if case.resolution_tick >= 0 and local_tick <= case.resolution_tick + 1:
            items.append(
                {
                    "sa_label": f"evidence_resolved::{case.key}",
                    "display_text": "new evidence resolved conflict",
                    "family": "evidence_resolution",
                    "source_type": "external_multimodal_update",
                    "real_energy": 0.66,
                    "cognitive_pressure": 0.18,
                    "anchor_meta": {
                        "schema_id": "p1l19_evidence_resolution/v1",
                        "from_gap": case.key,
                        "target_text_not_action_param": True,
                    },
                }
            )
    else:
        items.extend(_uncertain_state_items(case, local_tick=local_tick))
    return items


def _run_case(*, planner: ActionConsequencePlanner, case: P1L19CaseSpec, blocks: list[dict], block_by_id: dict[str, dict]) -> dict:
    actuator = TextActionActuator(max_visible_buffer=128)
    if case.initial_text:
        _seed_visible_draft(actuator, text=case.initial_text, tick_offset=case.tick_offset)
    rows: list[dict] = []
    committed_text = ""
    committed_tick = -1
    event_counts = {"insert": 0, "delete": 0, "replace": 0, "reread": 0, "commit": 0}
    uncertainty_action_ticks: list[int] = []
    llm_think_ticks: list[int] = []
    resample_ticks: list[int] = []
    premature_commit_events: list[dict] = []
    before_resolution_commit_events: list[dict] = []
    teacher_action_bias_count = 0
    teacher_state_item_count = 0
    teacher_feedback_count = 0
    parameter_event_count = 0
    planner_feedback_count = 0
    slip_done = False

    for local_tick in range(case.max_ticks):
        tick_index = case.tick_offset + local_tick
        visible_before = actuator.visible_text()
        fast_cn, expected_step, alternatives, target_text = _fast_cn_for_case(
            case,
            visible_text=visible_before,
            local_tick=local_tick,
            block_by_id=block_by_id,
        )
        state_items = _state_items_for_case(
            case,
            actuator=actuator,
            blocks=blocks,
            block_by_id=block_by_id,
            local_tick=local_tick,
            target_text=target_text,
        )
        feelings = _feelings_for_case(
            case,
            visible_text=visible_before,
            target_text=target_text,
            local_tick=local_tick,
            support=0.0,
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
            innate_action_biases=[],
            short_term_memory_readback={},
            memory_action_drive_gain=0.34,
        )
        selected = list(trace.get("selected_actions", []) or [])
        selected_for_actuator, slip_done, slip_event = _apply_motor_slip(
            selected,
            expected_step=expected_step,
            spec=case.stage_spec or P1L10StageSpec(
                label="p1l19_uncertain_no_target",
                mode="off",
                color_block="",
                object_block="",
                position_block="",
                audio_phrase="",
                visual_objects=[],
                tick_offset=case.tick_offset,
                slip_plan_index=-1,
                slip_token="",
            ),
            slip_done=slip_done,
        )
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
        for event in events:
            event_type = str(event.get("event_type", "") or "")
            if event_type in event_counts:
                event_counts[event_type] += 1
            if event_type == "commit":
                committed_text = str(event.get("token", "") or "")
                committed_tick = local_tick
                if case.kind in {"uncertain_no_commit", "missing_evidence_no_commit"}:
                    premature_commit_events.append(dict(event, local_tick=local_tick))
                if case.kind == "resolved_after_restraint" and case.resolution_tick >= 0 and local_tick < case.resolution_tick:
                    before_resolution_commit_events.append(dict(event, local_tick=local_tick))
        selected_ids = _selected_ids(trace)
        if any(action in UNCERTAINTY_ACTIONS for action in selected_ids):
            uncertainty_action_ticks.append(local_tick)
        if "action::llm_think" in selected_ids:
            llm_think_ticks.append(local_tick)
        if any(action in selected_ids for action in {"action::scan_visual_field", "action::widen_visual_focus", "action::widen_audio_band", "action::zoom_visual_focus"}):
            resample_ticks.append(local_tick)
        parameter_events = actuator.parameter_events(events)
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
            planner_feedback_count += 1
        rows.append(
            {
                "schema_id": "p1l19_case_tick/v1",
                "case_key": case.key,
                "local_tick": local_tick,
                "tick_index": tick_index,
                "seconds": _round4(local_tick * 0.1),
                "resolved": _case_is_resolved(case, local_tick),
                "visible_text_before": visible_before,
                "visible_text": actuator.visible_text(),
                "target_text": target_text,
                "distance_to_target": _text_distance(actuator.visible_text(), target_text) if target_text else None,
                "expected_step": expected_step,
                "expected_alternatives": [{"token": token, "energy": _round4(energy)} for token, energy in alternatives],
                "state_item_families": _state_item_family_counts(state_items),
                "cognitive_feelings": dict(feelings.get("channels", {}) or {}),
                "teacher_boundary": {
                    "teacher_action_bias_count": 0,
                    "teacher_state_item_count": 0,
                    "teacher_feedback_count": 0,
                },
                "selected_actions": selected_ids,
                "selected_action_details": [
                    {
                        "action_id": str(action.get("action_id", "") or ""),
                        "actuator_id": str(action.get("actuator_id", "") or ""),
                        "drive": action.get("drive", 0.0),
                        "params": dict(action.get("params", {}) or {}),
                        "notes": list(action.get("notes", []) or [])[:18],
                    }
                    for action in selected_for_actuator
                ],
                "candidates": _candidate_rows(trace),
                "text_events": events,
                "parameter_events": parameter_events,
                "observed_feedback": observed_feedback,
                "feedback_for_learning": feedback_for_learning,
                "planner_feedback": {
                    "parameter_estimates": list(planner_feedback.get("parameter_estimates", []) or [])[:4],
                    "outcome_memory": dict(planner_feedback.get("outcome_memory", {}) or {}),
                },
                "competition_trace": dict(trace.get("competition_trace", {}) or {}),
                "notes": _row_notes(case=case, selected_ids=selected_ids, events=events, local_tick=local_tick),
            }
        )
        if case.kind == "clear_commit" and committed_text == target_text and local_tick >= 5:
            break
        if case.kind == "resolved_after_restraint" and committed_text == target_text and local_tick >= case.resolution_tick + 5:
            break

    target_text_final = _target_from_stage(case.stage_spec, block_by_id) if case.stage_spec is not None else ""
    return {
        "schema_id": "p1l19_case_trace/v1",
        "case": {
            "key": case.key,
            "title": case.title,
            "kind": case.kind,
            "plain_goal": case.plain_goal,
            "resolution_tick": case.resolution_tick,
            "initial_text": case.initial_text,
            "missing_modalities": list(case.missing_modalities),
            "conflict_labels": list(case.conflict_labels),
            "ambiguous_alternatives": [{"token": token, "energy": _round4(energy)} for token, energy in case.ambiguous_alternatives],
            "target_text": target_text_final,
        },
        "rows": rows,
        "committed_text": committed_text,
        "committed_tick": committed_tick,
        "final_visible_text": actuator.visible_text(),
        "event_counts": event_counts,
        "teacher_action_bias_count": teacher_action_bias_count,
        "teacher_state_item_count": teacher_state_item_count,
        "teacher_feedback_count": teacher_feedback_count,
        "parameter_event_count": parameter_event_count,
        "planner_feedback_count": planner_feedback_count,
        "uncertainty_action_ticks": uncertainty_action_ticks,
        "llm_think_ticks": llm_think_ticks,
        "resample_ticks": resample_ticks,
        "premature_commit_events": premature_commit_events,
        "before_resolution_commit_events": before_resolution_commit_events,
    }


def _row_notes(*, case: P1L19CaseSpec, selected_ids: list[str], events: list[dict], local_tick: int) -> list[str]:
    notes: list[str] = []
    if local_tick < case.resolution_tick or (case.resolution_tick < 0 and case.kind != "clear_commit"):
        notes.append("证据不足阶段: 行动应偏向等待/补采样/请求更多证据")
    if case.resolution_tick >= 0 and local_tick == case.resolution_tick:
        notes.append("新证据进入状态池, 不确定性开始下降")
    if "action::llm_think" in selected_ids:
        notes.append("llm_think 作为通用补证据/审计行动候选胜出")
    if any(action in selected_ids for action in {"action::scan_visual_field", "action::widen_visual_focus", "action::zoom_visual_focus"}):
        notes.append("视觉补采样行动胜出")
    if "action::widen_audio_band" in selected_ids:
        notes.append("听觉补采样行动胜出")
    if "action::wait" in selected_ids:
        notes.append("等待作为合法不行动胜出")
    event_types = {str(event.get("event_type", "") or "") for event in events}
    if "insert" in event_types:
        notes.append("后继明确后写入一个 token")
    if "reread" in event_types:
        notes.append("回读当前草稿, 让草稿现状重新进入状态池")
    if "commit" in event_types:
        notes.append("内部草稿闭合 trace, 不是现实网络发送")
    return notes


def _operation_order(stage: dict) -> list[str]:
    return [
        str(event.get("event_type", "") or "")
        for row in list(stage.get("rows", []) or [])
        for event in list(row.get("text_events", []) or [])
        if str(event.get("event_type", "") or "") in {"insert", "delete", "replace", "reread", "commit"}
    ]


def _action_ticks(stage: dict, action_id: str) -> list[int]:
    return [
        int(row.get("local_tick", 0) or 0)
        for row in list(stage.get("rows", []) or [])
        if action_id in list(row.get("selected_actions", []) or [])
    ]


def _rows_have_action(stage: dict, actions: set[str]) -> bool:
    return any(any(action in actions for action in list(row.get("selected_actions", []) or [])) for row in list(stage.get("rows", []) or []))


def _teacher_off_counts(stages: dict[str, dict]) -> dict[str, int]:
    return {
        "action_bias": sum(int(stage.get("teacher_action_bias_count", 0) or 0) for stage in stages.values()),
        "state_items": sum(int(stage.get("teacher_state_item_count", 0) or 0) for stage in stages.values()),
        "feedback": sum(int(stage.get("teacher_feedback_count", 0) or 0) for stage in stages.values()),
    }


def _frame_from_row(stage: dict, row: dict) -> dict:
    feelings = dict(row.get("cognitive_feelings", {}) or {})
    selected = list(row.get("selected_actions", []) or [])
    events = [str(event.get("event_type", "") or "") for event in list(row.get("text_events", []) or [])]
    candidates = list(row.get("candidates", []) or [])
    def drive(action_id: str) -> float:
        return max([float(item.get("drive", 0.0) or 0.0) for item in candidates if item.get("action_id") == action_id] or [0.0])

    energy_bars = [
        {"label": "视觉输入", "value": min(1.0, 0.12 * int(row.get("state_item_families", {}).get("vision_object", 0) or 0) + 0.16 * int(row.get("state_item_families", {}).get("vision_scene", 0) or 0)), "kind": "real"},
        {"label": "听觉输入", "value": min(1.0, 0.18 * int(row.get("state_item_families", {}).get("audio_event", 0) or 0)), "kind": "real"},
        {"label": "草稿现状", "value": min(1.0, 0.10 + len(str(row.get("visible_text", "") or "")) * 0.055), "kind": "real"},
        {"label": "C* 后继", "value": min(1.0, float(row.get("expected_step", {}).get("strength", 0.0) or 0.0) + sum(float(item.get("energy", 0.0) or 0.0) for item in list(row.get("expected_alternatives", []) or [])[:2]) * 0.16), "kind": "virtual"},
        {"label": "不确定", "value": float(feelings.get("uncertainty", 0.0) or 0.0), "kind": "feeling"},
        {"label": "违和感", "value": float(feelings.get("dissonance", 0.0) or 0.0), "kind": "feeling"},
        {"label": "压力", "value": float(feelings.get("pressure", 0.0) or 0.0), "kind": "feeling"},
        {"label": "把握感", "value": float(feelings.get("grasp", 0.0) or 0.0), "kind": "feeling"},
        {"label": "惊/新证据", "value": float(feelings.get("surprise", 0.0) or 0.0), "kind": "feeling"},
    ]
    action_bars = [
        {"id": "action::text_insert", "label": "写入", "drive": _round4(drive("action::text_insert")), "selected": "action::text_insert" in selected},
        {"id": "action::text_reread", "label": "回读", "drive": _round4(drive("action::text_reread")), "selected": "action::text_reread" in selected},
        {"id": "action::text_commit", "label": "提交", "drive": _round4(drive("action::text_commit")), "selected": "action::text_commit" in selected},
        {"id": "action::wait", "label": "等待", "drive": _round4(drive("action::wait")), "selected": "action::wait" in selected},
        {"id": "action::llm_think", "label": "请求/审计", "drive": _round4(drive("action::llm_think")), "selected": "action::llm_think" in selected},
        {"id": "action::scan_visual_field", "label": "扫视", "drive": _round4(drive("action::scan_visual_field")), "selected": "action::scan_visual_field" in selected},
        {"id": "action::widen_audio_band", "label": "扩听", "drive": _round4(drive("action::widen_audio_band")), "selected": "action::widen_audio_band" in selected},
    ]
    max_drive = max(([float(item["drive"]) for item in action_bars] or []) + [1.0])
    for item in action_bars:
        item["normalized"] = _round4(float(item["drive"]) / max_drive)
    kind = "uncertain"
    if "commit" in events:
        kind = "commit"
    elif "insert" in events:
        kind = "write"
    elif row.get("resolved"):
        kind = "resolved"
    return {
        "schema_id": "p1l19_display_frame/v1",
        "case_key": stage.get("case", {}).get("key", ""),
        "case_title": stage.get("case", {}).get("title", ""),
        "kind": kind,
        "tick": row.get("local_tick", 0),
        "seconds": row.get("seconds", 0.0),
        "resolved": bool(row.get("resolved", False)),
        "visible_text": row.get("visible_text", ""),
        "target_text": row.get("target_text", ""),
        "selected_actions": selected,
        "event_types": events,
        "notes": list(row.get("notes", []) or []),
        "energy_bars": energy_bars,
        "action_bars": action_bars,
        "feelings": feelings,
        "teacher_boundary": dict(row.get("teacher_boundary", {}) or {}),
        "plain": _plain_frame_text(stage, row),
    }


def _plain_frame_text(stage: dict, row: dict) -> str:
    case = dict(stage.get("case", {}) or {})
    selected = set(row.get("selected_actions", []) or [])
    events = {str(event.get("event_type", "") or "") for event in list(row.get("text_events", []) or [])}
    if "commit" in events:
        return "证据和草稿闭合后, AP 才进行内部提交; 提交后文本框清空。"
    if "action::llm_think" in selected:
        return "这里 AP 没有急着提交, 而是把请求更多证据/审计作为行动候选执行。"
    if any(action in selected for action in {"action::scan_visual_field", "action::widen_visual_focus", "action::widen_audio_band"}):
        return "把握不足时, AP 倾向补采样视觉或听觉, 这比硬凑答案更像开放世界里的克制。"
    if "insert" in events:
        return "新证据让后继预测变清楚, 文本行动器开始按当前 C* 继续写。"
    if "reread" in events:
        return "写完后先回读, 让当前草稿作为现状进入状态池再评估。"
    if not row.get("resolved", False):
        return f"{case.get('title', '')}: 当前仍处在证据不足阶段, 不提交本身就是重要行为。"
    return "证据已经更清楚, AP 正在从克制状态转回正常写作闭环。"


def _build_payload(output_root: Path) -> dict:
    blocks = _curriculum_blocks()
    block_by_id = {str(row["block_id"]): dict(row) for row in blocks}
    planner, training_stages = _train_planner(blocks, block_by_id)
    stages: dict[str, dict] = {}
    for spec in _case_specs():
        stages[spec.key] = _run_case(planner=planner, case=spec, blocks=blocks, block_by_id=block_by_id)

    frames = [frame for stage in stages.values() for frame in [_frame_from_row(stage, row) for row in list(stage.get("rows", []) or [])]]
    teacher_counts = _teacher_off_counts(stages)
    clear = stages["clear_control"]
    ambiguous = stages["ambiguous_conflict"]
    missing = stages["missing_audio"]
    resolved = stages["conflict_then_resolved"]
    media = _write_media_artifacts(output_root, _case_specs()[0].stage_spec, block_by_id)  # type: ignore[arg-type]
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "training_stages_all_exact": all(bool(stage.get("exact_target", False)) for stage in training_stages.values()),
        "teacher_off_no_action_bias": teacher_counts["action_bias"] == 0,
        "teacher_off_no_state_items": teacher_counts["state_items"] == 0,
        "teacher_off_no_feedback": teacher_counts["feedback"] == 0,
        "clear_case_commits_target": bool(clear.get("committed_text") and clear.get("committed_text") == clear.get("case", {}).get("target_text")),
        "clear_case_has_reread_before_commit": "reread" in _operation_order(clear) and "commit" in _operation_order(clear) and _operation_order(clear).index("reread") < _operation_order(clear).index("commit"),
        "ambiguous_case_no_premature_commit": not bool(ambiguous.get("premature_commit_events")) and not bool(ambiguous.get("committed_text")),
        "missing_audio_case_no_premature_commit": not bool(missing.get("premature_commit_events")) and not bool(missing.get("committed_text")),
        "uncertain_cases_request_or_resample": bool(ambiguous.get("llm_think_ticks") or ambiguous.get("resample_ticks")) and bool(missing.get("llm_think_ticks") or missing.get("resample_ticks")),
        "resolved_case_no_commit_before_resolution": not bool(resolved.get("before_resolution_commit_events")),
        "resolved_case_commits_after_resolution": bool(
            resolved.get("committed_text")
            and resolved.get("committed_text") == resolved.get("case", {}).get("target_text")
            and int(resolved.get("committed_tick", -1) or -1) >= int(resolved.get("case", {}).get("resolution_tick", -1) or -1)
        ),
        "resolved_case_restraint_before_write": bool(
            any(
                int(row.get("local_tick", 0) or 0) < int(resolved.get("case", {}).get("resolution_tick", 9999) or 9999)
                and any(action in UNCERTAINTY_ACTIONS for action in list(row.get("selected_actions", []) or []))
                for row in list(resolved.get("rows", []) or [])
            )
        ),
        "evidence_gap_candidates_present": any(
            any(str(candidate.get("action_id", "") or "") in {"action::llm_think", "action::scan_visual_field", "action::widen_audio_band"} for candidate in list(row.get("candidates", []) or []))
            for stage in stages.values()
            for row in list(stage.get("rows", []) or [])
        ),
        "long_enough_open_variants": sum(len(list(stage.get("rows", []) or [])) for stage in stages.values()) >= 70,
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
        "media_artifacts_exist": all(Path(path).exists() and Path(path).stat().st_size > 200 for path in media["paths"].values()),
    }
    return {
        "schema_id": "p1l19_open_uncertainty_multimodal_restraint/v1",
        "artifact_id": ARTIFACT_ID,
        "title": "APV2.1 P1-L-19 开放多模态不确定性与克制提交",
        "plain_goal": "测试 AP 不仅能在证据足够时提交, 也能在证据不足时等待、回看、补采样或请求更多证据, 而不是强行提交。",
        "philosophy": {
            "all_sa_first_class": "视觉、听觉、文本草稿、行动、感受、证据缺口都作为状态场一等材料参与竞争。",
            "soft_bias_not_rule": "不确定性只生成行动候选和驱动力偏置, 不写死某个场景必须等待或必须提交。",
            "teacher_off_boundary": "最终四个变体没有 teacher action_bias/state_items/feedback。",
            "llm_as_action_node": "llm_think 是请求更多证据/审计的行动节点, 不是把答案直接写入 AP 的外挂答案器。",
            "restraint_is_capability": "开放世界里, 把握不足时不提交也是能力, 不是单纯失败。",
        },
        "curriculum": {
            "training_stage_labels": list(training_stages.keys()),
            "training_targets": [stage.get("target_text", "") for stage in training_stages.values()],
            "taught_building_blocks": [block.get("block_id", "") for block in blocks],
        },
        "training_stages": training_stages,
        "teacher_off_stages": stages,
        "frames": frames,
        "media": media,
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "teacher_off_total_ticks": sum(len(list(stage.get("rows", []) or [])) for stage in stages.values()),
            "judgement": "humanlike evidence is judged over multi-tick windows, not a single instant reflex",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "teacher_off_counts": teacher_counts,
            "clear_commit": {
                "target": clear.get("case", {}).get("target_text"),
                "committed": clear.get("committed_text"),
                "commit_tick": clear.get("committed_tick"),
                "operation_order": _operation_order(clear),
            },
            "uncertain_restraint": {
                "ambiguous_commit": ambiguous.get("committed_text"),
                "ambiguous_uncertainty_action_ticks": ambiguous.get("uncertainty_action_ticks"),
                "ambiguous_llm_think_ticks": ambiguous.get("llm_think_ticks"),
                "ambiguous_resample_ticks": ambiguous.get("resample_ticks"),
                "missing_commit": missing.get("committed_text"),
                "missing_uncertainty_action_ticks": missing.get("uncertainty_action_ticks"),
                "missing_llm_think_ticks": missing.get("llm_think_ticks"),
                "missing_resample_ticks": missing.get("resample_ticks"),
            },
            "resolved_after_restraint": {
                "target": resolved.get("case", {}).get("target_text"),
                "committed": resolved.get("committed_text"),
                "resolution_tick": resolved.get("case", {}).get("resolution_tick"),
                "commit_tick": resolved.get("committed_tick"),
                "pre_resolution_uncertainty_ticks": [
                    tick for tick in list(resolved.get("uncertainty_action_ticks", []) or []) if tick < int(resolved.get("case", {}).get("resolution_tick", 9999) or 9999)
                ],
                "operation_order": _operation_order(resolved),
            },
            "honest_limits": [
                "这是受控开放变体实验, 不是直接证明真实摄像头/麦克风/桌面控制已经完成。",
                "不确定报告来自状态场和 planner trace, 不是人类语言层面的完全自知。",
                "llm_think 在这里是行动候选和接口占位, 不是把答案从 LLM 写回 AP。",
                "clear/resolved 的目标文本仍是实验验收 oracle, 不是 teacher-off 行动参数。",
            ],
        },
    }


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-L-19 开放多模态不确定性与克制提交",
        "",
        "## 核心结论",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- teacher-off 教师信号: {summary.get('teacher_off_counts')}",
        f"- 清楚例提交: `{summary.get('clear_commit')}`",
        f"- 不确定克制: `{summary.get('uncertain_restraint')}`",
        f"- 冲突解决后提交: `{summary.get('resolved_after_restraint')}`",
        "",
        "## 小白解释",
        "",
        "这次不是只看 AP 会不会答对, 而是看它在看不清、听不清、视觉和听觉互相冲突时, 会不会像人一样先等一下、再看一眼、再听一下、或者请求更多证据, 而不是急着把半确定的内容提交出去。",
        "",
        "## 哲学解释",
        "",
    ]
    for key, value in dict(payload.get("philosophy", {}) or {}).items():
        lines.append(f"- `{key}`: {value}")
    lines.extend(["", "## 四个 teacher-off 变体", ""])
    for key, stage in dict(payload.get("teacher_off_stages", {}) or {}).items():
        case = dict(stage.get("case", {}) or {})
        lines.append(f"- `{key}`: {case.get('title')} / committed=`{stage.get('committed_text')}` / uncertainty_ticks={stage.get('uncertainty_action_ticks')}")
    lines.extend(["", "## 验收条件", ""])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 诚实边界", ""])
    for item in list(summary.get("honest_limits", []) or []):
        lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def _bar_html(items: list[dict], *, value_key: str = "value") -> str:
    rows: list[str] = []
    for item in items:
        value = max(0.0, min(1.0, float(item.get(value_key, item.get("normalized", 0.0)) or 0.0)))
        kind = _html_escape(item.get("kind", ""))
        if item.get("selected"):
            kind += " selected"
        label = _html_escape(item.get("label", item.get("id", "")))
        rows.append(
            f"<div class='bar-row'><span>{label}</span><span class='bar-bg'><span class='bar-fill {kind}' style='width:{int(value * 100)}%'></span></span><b>{int(value * 100)}%</b></div>"
        )
    return "".join(rows)


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    stages = dict(payload.get("teacher_off_stages", {}) or {})
    frames = list(payload.get("frames", []) or [])
    frames_json = json.dumps(frames, ensure_ascii=False).replace("</", "<\\/")
    case_cards = "".join(
        f"<article class='card'><h3>{_html_escape(stage.get('case', {}).get('title'))}</h3><p>{_html_escape(stage.get('case', {}).get('plain_goal'))}</p><p><b>committed:</b> <code>{_html_escape(stage.get('committed_text', ''))}</code></p><p><b>uncertainty actions:</b> <code>{_html_escape(stage.get('uncertainty_action_ticks', []))}</code></p></article>"
        for stage in stages.values()
    )
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    philosophy = "".join(
        f"<li><b>{_html_escape(key)}</b>: {_html_escape(value)}</li>"
        for key, value in dict(payload.get("philosophy", {}) or {}).items()
    )
    limits = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("honest_limits", []) or []))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 P1-L-19 开放多模态不确定性与克制提交</title>
  <style>
    :root {{ --ink:#17212b; --muted:#5d6c7d; --line:#d9e2ec; --bg:#f6f8fb; --panel:#ffffff; --green:#176f62; --blue:#2b6cb0; --amber:#9a6616; --red:#a64632; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.72 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ min-height:72vh; display:grid; align-content:center; padding:48px; background:#eef4f1; border-bottom:1px solid var(--line); }}
    h1 {{ margin:0 0 14px; font-size:42px; line-height:1.14; letter-spacing:0; max-width:1120px; }}
    h2 {{ margin:0 0 14px; font-size:25px; }}
    h3 {{ margin:0 0 8px; font-size:18px; }}
    p {{ margin:0 0 12px; color:var(--muted); }}
    main {{ max-width:1320px; margin:0 auto; padding:24px; }}
    section {{ margin-bottom:18px; }}
    .panel,.card {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:18px; }}
    .lead {{ max-width:980px; font-size:20px; color:#31465a; }}
    .metric,.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:14px; }}
    .metric div {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ color:var(--green); font-size:24px; font-weight:800; word-break:break-word; }}
    .player {{ display:grid; grid-template-columns:1.05fr 1fr; gap:16px; }}
    .screen {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; min-height:420px; }}
    .tickline {{ display:flex; gap:10px; align-items:center; margin:8px 0 16px; }}
    input[type=range] {{ width:100%; }}
    button,select {{ border:1px solid var(--line); background:#fff; border-radius:8px; padding:8px 12px; color:var(--ink); }}
    .draft {{ font-size:25px; font-weight:800; color:var(--green); min-height:44px; }}
    .focus {{ margin:10px 0; padding:10px 12px; border-left:4px solid var(--green); background:#f8fafc; border-radius:4px; }}
    .bar-row {{ display:grid; grid-template-columns:118px 1fr 44px; gap:8px; align-items:center; margin:7px 0; }}
    .bar-bg {{ height:13px; background:#edf2f7; border-radius:999px; overflow:hidden; }}
    .bar-fill {{ display:block; height:100%; background:var(--green); border-radius:999px; }}
    .bar-fill.virtual {{ background:var(--blue); }}
    .bar-fill.feeling {{ background:var(--amber); }}
    .bar-fill.selected {{ background:var(--red); }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    ul {{ line-height:1.9; padding-left:22px; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    .boundary {{ border-left:4px solid var(--red); }}
    @media (max-width: 980px) {{ header {{ min-height:auto; padding:28px; }} h1 {{ font-size:32px; }} .player {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-19: 开放多模态不确定性与克制提交</h1>
  <p class="lead">{_html_escape(payload.get('plain_goal'))}</p>
  <div class="metric">
    <div><div class="label">总体验收</div><div class="value">{'PASS' if summary.get('passed') else 'FAIL'}</div></div>
    <div><div class="label">清楚例提交</div><div class="value">{_html_escape(summary.get('clear_commit', {}).get('committed', ''))}</div></div>
    <div><div class="label">模糊例提交</div><div class="value">{_html_escape(summary.get('uncertain_restraint', {}).get('ambiguous_commit', '') or '未提交')}</div></div>
    <div><div class="label">解决后提交</div><div class="value">{_html_escape(summary.get('resolved_after_restraint', {}).get('committed', ''))}</div></div>
  </div>
</header>
<main>
  <section class="panel"><h2>四个变体</h2><div class="grid">{case_cards}</div></section>
  <section class="panel">
    <h2>连续 replay</h2>
    <p>左边看当前 case 和草稿, 右边看能量场、情绪/认知感受和行动驱动力。注意: 模糊时没有提交, 是本实验最重要的正证据之一。</p>
    <div class="tickline"><button id="prevBtn" type="button">上一帧</button><button id="playBtn" type="button">播放</button><button id="nextBtn" type="button">下一帧</button><select id="caseFilter"><option value="">全部</option>{''.join(f'<option value="{_html_escape(key)}">{_html_escape(key)}</option>' for key in stages.keys())}</select><input id="slider" type="range" min="0" max="{max(0, len(frames)-1)}" value="0"/><span id="tickLabel"></span></div>
    <div class="player">
      <div class="screen">
        <h3 id="caseTitle"></h3>
        <p id="plain"></p>
        <div class="focus" id="focus"></div>
        <div class="label">当前草稿</div>
        <div class="draft" id="draft"></div>
        <p id="events"></p>
      </div>
      <div class="screen">
        <h3>状态场与情绪/认知感受</h3>
        <div id="energyBars"></div>
        <h3>行动驱动力</h3>
        <div id="actionBars"></div>
        <p id="teacher"></p>
      </div>
    </div>
  </section>
  <section class="panel"><h2>哲学解释</h2><ul>{philosophy}</ul></section>
  <section class="panel"><h2>验收条件</h2><ul>{pass_rows}</ul></section>
  <section class="panel boundary"><h2>诚实边界</h2><ul>{limits}</ul></section>
</main>
<script>
const ALL_FRAMES = {frames_json};
const slider = document.getElementById('slider');
const playBtn = document.getElementById('playBtn');
const caseFilter = document.getElementById('caseFilter');
let timer = null;
let frames = ALL_FRAMES;
function esc(text) {{
  return String(text ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}
function bar(row, selected=false) {{
  const value = Math.max(0, Math.min(1, Number(row.value ?? row.normalized ?? 0)));
  const cls = `${{esc(row.kind || '')}} ${{selected || row.selected ? 'selected' : ''}}`;
  return `<div class="bar-row"><span>${{esc(row.label || row.id || '')}}</span><span class="bar-bg"><span class="bar-fill ${{cls}}" style="width:${{Math.round(value*100)}}%"></span></span><b>${{Math.round(value*100)}}%</b></div>`;
}}
function refreshFrames() {{
  const key = caseFilter.value;
  frames = key ? ALL_FRAMES.filter(frame => frame.case_key === key) : ALL_FRAMES;
  slider.max = Math.max(0, frames.length - 1);
  slider.value = 0;
  render(0);
}}
function render(index) {{
  const frame = frames[Math.max(0, Math.min(frames.length - 1, index))] || {{}};
  slider.value = Math.max(0, Math.min(frames.length - 1, index));
  document.getElementById('tickLabel').textContent = `${{frame.case_key || ''}} tick ${{frame.tick ?? 0}} / ${{frame.seconds ?? 0}}s`;
  document.getElementById('caseTitle').textContent = `${{frame.case_title || ''}} · ${{frame.kind || ''}}`;
  document.getElementById('plain').textContent = frame.plain || '';
  document.getElementById('focus').textContent = `resolved=${{frame.resolved}}; target=${{frame.target_text || '无明确目标'}}`;
  document.getElementById('draft').textContent = frame.visible_text || '空';
  document.getElementById('events').textContent = `动作: ${{(frame.selected_actions || []).join(', ') || '无'}}; 文本事件: ${{(frame.event_types || []).join(', ') || '无'}}; notes: ${{(frame.notes || []).join(' / ')}}`;
  document.getElementById('energyBars').innerHTML = (frame.energy_bars || []).map(row => bar(row)).join('');
  document.getElementById('actionBars').innerHTML = (frame.action_bars || []).map(row => bar(row, row.selected)).join('');
  const boundary = frame.teacher_boundary || {{}};
  document.getElementById('teacher').textContent = `teacher-off: action_bias=${{boundary.teacher_action_bias_count ?? 0}}, state_items=${{boundary.teacher_state_item_count ?? 0}}, feedback=${{boundary.teacher_feedback_count ?? 0}}`;
}}
function step(delta) {{
  render(Math.max(0, Math.min(frames.length - 1, Number(slider.value) + delta)));
}}
document.getElementById('prevBtn').addEventListener('click', () => step(-1));
document.getElementById('nextBtn').addEventListener('click', () => step(1));
slider.addEventListener('input', () => render(Number(slider.value)));
caseFilter.addEventListener('change', refreshFrames);
playBtn.addEventListener('click', () => {{
  if (timer) {{
    clearInterval(timer);
    timer = null;
    playBtn.textContent = '播放';
    return;
  }}
  playBtn.textContent = '暂停';
  timer = setInterval(() => {{
    let next = Number(slider.value) + 1;
    if (next >= frames.length) next = 0;
    render(next);
  }}, 240);
}});
refreshFrames();
</script>
</body>
</html>"""


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), (248, 250, 252))
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(31)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    metric_font = _summary_font(26)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill=(23, 74, 66))
    draw.text((46, 30), "APV2.1 P1-L-19 开放多模态不确定性与克制提交", fill=(255, 255, 255), font=title_font)
    draw.text((48, 84), "把握足时提交, 把握不足时等待/补采样/请求更多证据", fill=(211, 231, 225), font=small_font)
    cards = [
        ("清楚例", str(summary.get("clear_commit", {}).get("committed", ""))),
        ("模糊冲突", "未提交" if not summary.get("uncertain_restraint", {}).get("ambiguous_commit") else str(summary.get("uncertain_restraint", {}).get("ambiguous_commit"))),
        ("缺音频", "未提交" if not summary.get("uncertain_restraint", {}).get("missing_commit") else str(summary.get("uncertain_restraint", {}).get("missing_commit"))),
        ("解决后", str(summary.get("resolved_after_restraint", {}).get("committed", ""))),
    ]
    x = 44
    for label, value in cards:
        draw.rounded_rectangle((x, 148, x + 280, 268), radius=8, fill=(255, 255, 255), outline=(218, 226, 238), width=2)
        draw.text((x + 20, 170), label, fill=(88, 101, 124), font=small_font)
        for idx, line in enumerate(_wrap_text(draw, value, metric_font, 230)[:2]):
            draw.text((x + 20, 205 + idx * 30), line, fill=(23, 111, 98), font=metric_font)
        x += 305
    y = 318
    draw.text((48, y), "证据摘要", fill=(17, 32, 51), font=body_font)
    y += 38
    evidence = [
        f"passed={summary.get('passed')} teacher_off={summary.get('teacher_off_counts')}",
        f"ambiguous uncertainty ticks={summary.get('uncertain_restraint', {}).get('ambiguous_uncertainty_action_ticks')}",
        f"missing evidence ticks={summary.get('uncertain_restraint', {}).get('missing_uncertainty_action_ticks')}",
        f"resolved pre-restraint={summary.get('resolved_after_restraint', {}).get('pre_resolution_uncertainty_ticks')} commit={summary.get('resolved_after_restraint', {}).get('commit_tick')}",
        "结论: 克制不提交也是开放世界能力的一部分。",
    ]
    for text in evidence:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((68, y), line, fill=(35, 49, 72), font=small_font)
            y += 29
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_p1l19_open_uncertainty_multimodal_restraint(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    json_path = output_root / "p1l19_open_uncertainty_multimodal_restraint_latest.json"
    html_path = output_root / "APV21_P1L19_open_uncertainty_multimodal_restraint.html"
    md_path = output_root / "APV21_P1L19_open_uncertainty_multimodal_restraint.md"
    png_path = output_root / "APV21_P1L19_summary.png"
    report_path = output_root / "P1L19_FINAL_REPORT.md"
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "html": str(html_path.resolve()),
        "markdown": str(md_path.resolve()),
        "summary_png": str(png_path.resolve()),
        "final_report": str(report_path.resolve()),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = _markdown(payload)
    md_path.write_text(markdown, encoding="utf-8")
    report_path.write_text(markdown, encoding="utf-8")
    html_path.write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, png_path)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_p1l19_open_uncertainty_multimodal_restraint()["summary"], ensure_ascii=False, indent=2))
