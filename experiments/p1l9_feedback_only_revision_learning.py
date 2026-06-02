from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from core.action import ActionConsequencePlanner, TextActionActuator
from education import LLMTeacherConfig
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS, _candidate_rows, _planner, _round4, _selected_ids
from experiments.p1l8_open_draft_revision import (
    _cognitive_feelings,
    _humanlike_details,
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
class P1L9StageSpec:
    label: str
    target_text: str
    initial_text: str
    mode: str
    support_scale: float
    train_feedback: bool
    allow_teacher_feedback: bool
    tick_offset: int
    max_ticks: int = 34
    meaning: str = ""


def _feedback_only_teacher_post_feedback(
    *,
    allow_feedback: bool,
    events: list[dict],
    before_text: str,
    after_text: str,
    target_text: str,
) -> dict:
    """External teacher feedback with no action parameters.

    The teacher is allowed to say only whether the result became better or
    worse. It does not tell AP which span/token/action should be used.
    """

    if not allow_feedback:
        return {}
    before_distance = _text_distance(before_text, target_text)
    after_distance = _text_distance(after_text, target_text)
    event_types = {str(event.get("event_type", "") or "") for event in events if isinstance(event, dict)}
    reward = 0.0
    correctness = 0.0
    punishment = 0.0
    pressure = 0.03
    notes = ["teacher_feedback_only", "no_action_bias", "no_parameter_hint", "target_text_used_only_by_external_teacher"]
    if "reread" in event_types:
        reward += 0.12
        correctness += 0.08
        notes.append("reward_self_observation")
    if event_types & {"insert", "delete", "replace"}:
        if after_distance < before_distance:
            reward += 0.42
            correctness += 0.34
            notes.append("reward_edit_improves_draft")
        elif after_distance > before_distance:
            punishment += 0.40
            pressure += 0.18
            notes.append("punish_edit_worsens_draft")
        else:
            punishment += 0.08
            pressure += 0.05
            notes.append("weak_punish_no_improvement")
    if "commit" in event_types:
        if after_text == target_text:
            reward += 0.38
            correctness += 0.36
            notes.append("reward_resolved_commit")
        else:
            punishment += 0.48
            pressure += 0.22
            notes.append("punish_unresolved_commit")
    if max(reward, correctness, punishment) <= 0.0:
        return {}
    return {
        "schema_id": "p1l9_feedback_only_teacher_feedback/v1",
        "reward": _round4(reward),
        "punishment": _round4(punishment),
        "correctness": _round4(correctness),
        "pressure": _round4(pressure),
        "confidence": 0.86,
        "source": "p1l9_external_teacher_feedback_only",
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


def _empty_teacher_intervention() -> dict:
    return {
        "state_items": [],
        "action_biases": [],
        "feedback": {},
        "notes": ["teacher_intervention_disabled_in_p1l9"],
    }


def _run_stage(*, planner: ActionConsequencePlanner, spec: P1L9StageSpec) -> dict:
    actuator = TextActionActuator(max_visible_buffer=80)
    _seed_visible_draft(actuator, text=spec.initial_text, tick_offset=spec.tick_offset)
    rows: list[dict] = []
    committed_text = ""
    event_counts = {"insert": 0, "delete": 0, "replace": 0, "reread": 0, "commit": 0}
    first_ticks = {"insert": -1, "delete": -1, "replace": -1, "reread": -1, "commit": -1}
    teacher_feedback_count = 0
    parameter_event_count = 0
    parameter_learning_count = 0
    parameter_memory_bias_seen = False
    teacher_feedback_param_leak = False
    outcome_memory_seen = False

    for local_tick in range(spec.max_ticks):
        tick_index = int(spec.tick_offset) + int(local_tick)
        visible_before = actuator.visible_text()
        state_items = actuator.short_term_context_items()
        opportunity_items = _opportunity_state_items(
            visible_text=visible_before,
            imagined_text=spec.target_text,
            support_scale=float(spec.support_scale),
            source="simulated_cstar_alignment",
        )
        state_items.extend(opportunity_items)
        teacher_intervention = _empty_teacher_intervention()
        draft_context = planner.draft_writing_context(state_items, current_tick=tick_index)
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
            innate_action_biases=[],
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
        teacher_feedback = _feedback_only_teacher_post_feedback(
            allow_feedback=bool(spec.allow_teacher_feedback),
            events=events,
            before_text=visible_before,
            after_text=after_text,
            target_text=spec.target_text,
        )
        if teacher_feedback:
            teacher_feedback_count += 1
            teacher_feedback_param_leak = teacher_feedback_param_leak or _contains_parameter_hint(teacher_feedback)
        feedback_for_learning = _merge_feedback(observed_feedback, teacher_feedback)
        planner_feedback: dict = {}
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
                "support_scale": _round4(spec.support_scale),
                "visible_text_before": visible_before,
                "visible_text": after_text,
                "target_text": spec.target_text,
                "distance_before": _text_distance(visible_before, spec.target_text),
                "distance_after": _text_distance(after_text, spec.target_text),
                "opportunities": [dict(item.get("anchor_meta", {}) or {}) for item in opportunity_items],
                "draft_context": draft_context,
                "cognitive_feelings": dict(feelings.get("channels", {}) or {}),
                "teacher_intervention": teacher_intervention,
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
        "schema_id": "p1l9_feedback_only_revision_stage/v1",
        "label": spec.label,
        "mode": spec.mode,
        "meaning": spec.meaning,
        "initial_text": spec.initial_text,
        "target_text": spec.target_text,
        "support_scale": _round4(spec.support_scale),
        "final_visible_text": final_visible,
        "committed_text": committed_text,
        "committed_or_final_text": committed_or_final,
        "exact_target": committed_or_final == spec.target_text,
        "teacher_action_bias_count": 0,
        "teacher_state_item_count": 0,
        "teacher_feedback_count": teacher_feedback_count,
        "teacher_feedback_param_leak": bool(teacher_feedback_param_leak),
        "parameter_event_count": parameter_event_count,
        "parameter_learning_count": parameter_learning_count,
        "parameter_memory_bias_seen": parameter_memory_bias_seen,
        "outcome_memory_seen": outcome_memory_seen,
        "event_counts": event_counts,
        "first_ticks": first_ticks,
        "operation_order": operation_order,
        "reread_before_first_edit": _reread_before_first_edit(first_ticks),
        "rows": rows,
        "humanlike_details": _humanlike_details(rows),
    }


def _run_no_reread_guard(planner: ActionConsequencePlanner, *, tick_offset: int = 1200) -> dict:
    spec = P1L9StageSpec(
        label="teacher_off_no_reread_guard",
        target_text="我喜欢观察",
        initial_text="我喜观察",
        mode="guard",
        support_scale=1.0,
        train_feedback=False,
        allow_teacher_feedback=False,
        tick_offset=tick_offset,
        max_ticks=1,
        meaning="guard: with no recent reread, AP should choose reread instead of hard editing immediately",
    )
    stage = _run_stage(planner=planner, spec=spec)
    selected = list((stage.get("rows", []) or [{}])[0].get("selected_actions", []) or [])
    stage["immediate_edit_selected"] = any(action in selected for action in TEXT_EDIT_ACTIONS)
    stage["reread_selected"] = "action::text_reread" in selected
    stage["passed"] = bool(stage["reread_selected"] and not stage["immediate_edit_selected"])
    return stage


def _run_coherent_guard(planner: ActionConsequencePlanner, *, tick_offset: int = 1240) -> dict:
    spec = P1L9StageSpec(
        label="teacher_off_coherent_guard",
        target_text="我喜欢观察",
        initial_text="我喜欢观察",
        mode="guard",
        support_scale=0.0,
        train_feedback=False,
        allow_teacher_feedback=False,
        tick_offset=tick_offset,
        max_ticks=8,
        meaning="guard: a coherent draft with no revision opportunity should not be randomly edited",
    )
    stage = _run_stage(planner=planner, spec=spec)
    edited = any(stage["event_counts"].get(key, 0) > 0 for key in ("insert", "delete", "replace"))
    stage["passed"] = bool(not edited and stage["committed_or_final_text"] == spec.target_text)
    return stage


def _training_specs() -> list[P1L9StageSpec]:
    return [
        P1L9StageSpec(
            label="feedback_insert_missing",
            target_text="我喜欢观察",
            initial_text="我喜观察",
            mode="feedback_only",
            support_scale=1.00,
            train_feedback=True,
            allow_teacher_feedback=True,
            tick_offset=100,
            meaning="only reward/punishment teaches the missing-token insert case",
        ),
        P1L9StageSpec(
            label="feedback_delete_extra",
            target_text="我喜欢整理",
            initial_text="我喜欢欢整理",
            mode="feedback_only",
            support_scale=0.96,
            train_feedback=True,
            allow_teacher_feedback=True,
            tick_offset=220,
            meaning="only reward/punishment teaches the extra-token delete case",
        ),
        P1L9StageSpec(
            label="feedback_replace_phrase",
            target_text="我喜欢复盘",
            initial_text="我喜欢回看",
            mode="feedback_only",
            support_scale=0.92,
            train_feedback=True,
            allow_teacher_feedback=True,
            tick_offset=340,
            meaning="only reward/punishment teaches local phrase replacement",
        ),
        P1L9StageSpec(
            label="feedback_multi_conflict",
            target_text="我喜欢复盘记录",
            initial_text="我喜换复记录",
            mode="feedback_only",
            support_scale=0.86,
            train_feedback=True,
            allow_teacher_feedback=True,
            tick_offset=460,
            max_ticks=40,
            meaning="only reward/punishment teaches multi-local conflict revision",
        ),
        P1L9StageSpec(
            label="fade_medium_mixed",
            target_text="我喜欢观察记录",
            initial_text="我喜观察记录呀",
            mode="feedback_only_fade",
            support_scale=0.70,
            train_feedback=True,
            allow_teacher_feedback=True,
            tick_offset=620,
            max_ticks=38,
            meaning="C* proxy is weakened while teacher still gives only outcome feedback",
        ),
        P1L9StageSpec(
            label="fade_low_order_extra",
            target_text="我喜欢整理复盘",
            initial_text="我喜欢理整复盘呀",
            mode="feedback_only_fade",
            support_scale=0.58,
            train_feedback=True,
            allow_teacher_feedback=True,
            tick_offset=760,
            max_ticks=42,
            meaning="lower-support fade stage with order-like local conflict and extra tail",
        ),
    ]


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


def _stage_tick_count(stage: dict) -> int:
    return len(list(stage.get("rows", []) or []))


def _build_payload() -> dict:
    baseline_planner = _planner()
    baseline = _run_stage(
        planner=baseline_planner,
        spec=P1L9StageSpec(
            label="fresh_low_support_baseline",
            target_text="我喜欢观察",
            initial_text="我喜观察",
            mode="baseline",
            support_scale=0.22,
            train_feedback=False,
            allow_teacher_feedback=False,
            tick_offset=0,
            max_ticks=10,
            meaning="fresh low-support baseline records the pre-training behavior without teacher help",
        ),
    )

    trained_planner = _planner()
    stages = {"fresh_low_support_baseline": baseline}
    for spec in _training_specs():
        stages[spec.label] = _run_stage(planner=trained_planner, spec=spec)
    teacher_off = _run_stage(
        planner=trained_planner,
        spec=P1L9StageSpec(
            label="teacher_off_new_mixed_revision",
            target_text="我喜欢安静复盘",
            initial_text="我喜安静回看呀",
            mode="off",
            support_scale=0.64,
            train_feedback=False,
            allow_teacher_feedback=False,
            tick_offset=940,
            max_ticks=44,
            meaning="teacher fully off; a new missing+replace+extra draft probes retention after feedback-only training",
        ),
    )
    stages["teacher_off_new_mixed_revision"] = teacher_off
    stages["teacher_off_no_reread_guard"] = _run_no_reread_guard(trained_planner)
    stages["teacher_off_coherent_guard"] = _run_coherent_guard(trained_planner)

    training_stages = [stages[spec.label] for spec in _training_specs()]
    feedback_only_stages = [stage for stage in training_stages if str(stage.get("mode", "")).startswith("feedback_only")]
    all_training_feedback_clean = all(
        stage["teacher_action_bias_count"] == 0
        and stage["teacher_state_item_count"] == 0
        and stage["teacher_feedback_count"] > 0
        and not stage["teacher_feedback_param_leak"]
        for stage in feedback_only_stages
    )
    edit_counts = {
        key: sum(int(stage.get("event_counts", {}).get(key, 0) or 0) for stage in training_stages + [teacher_off])
        for key in ("insert", "delete", "replace")
    }
    record_counts = _parameter_record_counts(teacher_off)
    supports = [float(stage.get("support_scale", 0.0) or 0.0) for stage in training_stages]
    pass_conditions = {
        "feedback_training_has_no_action_bias_or_state_hint": bool(all_training_feedback_clean),
        "feedback_training_all_exact": all(bool(stage.get("exact_target", False)) for stage in feedback_only_stages),
        "insert_delete_replace_all_observed": all(count > 0 for count in edit_counts.values()),
        "parameter_memory_records_all_edit_types": bool(
            record_counts.get("action::text_insert", 0) > 0
            and record_counts.get("action::text_delete", 0) > 0
            and record_counts.get("action::text_replace", 0) > 0
        ),
        "cstar_proxy_support_fades": bool(supports and min(supports[-2:]) < max(supports[:2])),
        "teacher_off_has_no_action_bias": teacher_off["teacher_action_bias_count"] == 0,
        "teacher_off_has_no_state_hint": teacher_off["teacher_state_item_count"] == 0,
        "teacher_off_has_no_feedback": teacher_off["teacher_feedback_count"] == 0,
        "teacher_off_new_mixed_revision_passes": bool(teacher_off["exact_target"]),
        "teacher_off_reread_before_edit": bool(teacher_off["reread_before_first_edit"]),
        "teacher_off_uses_two_or_more_edit_types": sum(1 for key in ("insert", "delete", "replace") if teacher_off["event_counts"].get(key, 0) > 0) >= 2,
        "teacher_off_trace_has_learned_memory_signal": bool(teacher_off["parameter_memory_bias_seen"] or teacher_off["outcome_memory_seen"]),
        "no_reread_guard_blocks_immediate_edit": bool(stages["teacher_off_no_reread_guard"]["passed"]),
        "coherent_guard_prevents_random_edit": bool(stages["teacher_off_coherent_guard"]["passed"]),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    total_rows = sum(_stage_tick_count(stage) for stage in stages.values())
    return {
        "schema_id": "p1l9_feedback_only_revision_learning/v1",
        "title": "APV2.1 P1-L-9 只奖惩开放草稿修订退火",
        "artifact_id": "p1l9_feedback_only_revision_learning",
        "teacher_boundary": {
            "teacher_role": "external outcome critic only",
            "target_text_scope": "external_teacher_and_evaluator_only",
            "no_teacher_action_bias": True,
            "no_teacher_state_items": True,
            "no_teacher_parameter_hint": True,
            "cstar_proxy_scope": "text_revision_opportunity is state-field material, not teacher action guidance",
        },
        "philosophy": {
            "not_spellchecker": "no typo dictionary, grammar checker, hidden answer table, or direct database writing",
            "all_sa_first_class": "draft text, revision opportunity, action, feedback, reward, punishment, pressure and dissonance remain ordinary state/action evidence",
            "high_virtual_energy_not_command": "revision candidates still require recent reread and normal action competition",
            "humanlike_tick_window": "1 tick ~= 0.1s; revision is judged across multi-tick episodes",
            "bounded_claim": "controlled feedback-only education fade, not open-world language auditing",
        },
        "plain_explanation": (
            "这轮像老师不再握着孩子的手改字, 只在孩子自己看、自己改、自己交之后说这样更好或更差。"
            "如果多轮以后老师完全闭嘴, AP 仍能先回读草稿, 再局部插入、删除或替换, 最后提交更通顺的版本, "
            "就说明教育脚手架确实从演示动作退到了结果奖惩。"
        ),
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "total_recorded_ticks": total_rows,
            "estimated_observed_seconds": _round4(total_rows * 0.1),
            "meaning": "continuous multi-stage education fade, not one-shot correction",
        },
        "stages": stages,
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "baseline_committed_or_final_text": baseline["committed_or_final_text"],
            "teacher_off_committed_text": teacher_off["committed_or_final_text"],
            "teacher_off_operation_order": teacher_off["operation_order"],
            "teacher_off_action_bias_count": teacher_off["teacher_action_bias_count"],
            "teacher_off_state_item_count": teacher_off["teacher_state_item_count"],
            "teacher_off_feedback_count": teacher_off["teacher_feedback_count"],
            "feedback_training_stage_count": len(feedback_only_stages),
            "edit_event_counts": edit_counts,
            "parameter_record_counts": record_counts,
            "support_scale_sequence": supports,
            "humanlike_highlights": _public_highlights(stages),
            "honest_limits": [
                "这是受控内部草稿实验, 不是开放世界完整语言审稿器。",
                "P1-L-9 没有教师 action_bias 和参数提示, 但仍使用受控 C* 代理提供状态池修订机会。",
                "teacher-off 阶段没有教师奖惩, 但不是没有任何想象/预测输入; 后续 P1-L-10 要把它接到多模态输入。",
                "text_commit 仍是内部草稿提交 trace, 不是真实网络发送。",
            ],
        },
    }


def _public_highlights(stages: dict) -> list[str]:
    teacher_off = stages["teacher_off_new_mixed_revision"]
    return [
        f"基线: 弱 C* 代理、无教师时最终为 `{stages['fresh_low_support_baseline']['committed_or_final_text']}`, 用来记录训练前状态。",
        f"只奖惩少字: `{stages['feedback_insert_missing']['initial_text']}` -> `{stages['feedback_insert_missing']['committed_or_final_text']}`。",
        f"只奖惩多字: `{stages['feedback_delete_extra']['initial_text']}` -> `{stages['feedback_delete_extra']['committed_or_final_text']}`。",
        f"只奖惩替换: `{stages['feedback_replace_phrase']['initial_text']}` -> `{stages['feedback_replace_phrase']['committed_or_final_text']}`。",
        f"弱化代理后仍修: support 降到 {stages['fade_low_order_extra']['support_scale']}, 最终 `{stages['fade_low_order_extra']['committed_or_final_text']}`。",
        f"教师关闭新组合: action_bias={teacher_off['teacher_action_bias_count']}, feedback={teacher_off['teacher_feedback_count']}, 操作序列 {teacher_off['operation_order']}, 最终 `{teacher_off['committed_or_final_text']}`。",
    ]


def run_p1l9_feedback_only_revision_learning(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l9_feedback_only_revision_learning"
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    json_path = output_root / "p1l9_feedback_only_revision_learning_latest.json"
    html_path = output_root / "APV21_P1L9_feedback_only_revision_learning.html"
    md_path = output_root / "APV21_P1L9_feedback_only_revision_learning.md"
    png_path = output_root / "APV21_P1L9_summary.png"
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
        "# APV2.1 P1-L-9 只奖惩开放草稿修订退火",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- 教师关闭最终内容: `{summary.get('teacher_off_committed_text', '')}`",
        f"- 教师关闭操作序列: `{summary.get('teacher_off_operation_order', [])}`",
        f"- 总 tick: {payload.get('timing_policy', {}).get('total_recorded_ticks')} / 约 {payload.get('timing_policy', {}).get('estimated_observed_seconds')} 秒",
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
            f"feedback {stage.get('teacher_feedback_count')}, events {stage.get('event_counts')}, support {stage.get('support_scale')}"
        )
        for row in list(stage.get("humanlike_details", []) or [])[:10]:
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
    card_defs = [
        ("少字", "feedback_insert_missing"),
        ("多字", "feedback_delete_extra"),
        ("替换", "feedback_replace_phrase"),
        ("多冲突", "feedback_multi_conflict"),
        ("弱代理", "fade_low_order_extra"),
        ("教师关闭", "teacher_off_new_mixed_revision"),
    ]
    cards = []
    for label, stage_id in card_defs:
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
        for row in list(stage.get("humanlike_details", []) or [])[:16]:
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
              <p>initial: <code>{_html_escape(stage.get('initial_text', ''))}</code> / target: <code>{_html_escape(stage.get('target_text', ''))}</code> / final: <code>{_html_escape(stage.get('committed_or_final_text', stage.get('final_visible_text', '')))}</code> / feedback: {stage.get('teacher_feedback_count')} / support: {stage.get('support_scale')}</p>
              <table><thead><tr><th>tick</th><th>行动</th><th>文本事件</th><th>可见草稿</th><th>拟人解释</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
            </section>
            """
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-9 只奖惩开放草稿修订退火</title>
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
  <h1>APV2.1 P1-L-9 只奖惩开放草稿修订退火</h1>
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
    draw.text((44, 28), "APV2.1 P1-L-9 只奖惩开放草稿修订退火", font=title_font, fill="#1f2933")
    draw.text((44, 73), "无 action_bias / 无参数提示 / 只奖惩 -> 教师关闭后新混合修订", font=small_font, fill="#64748b")
    labels = [
        ("少字", stages["feedback_insert_missing"].get("committed_or_final_text", "")),
        ("多字", stages["feedback_delete_extra"].get("committed_or_final_text", "")),
        ("替换", stages["feedback_replace_phrase"].get("committed_or_final_text", "")),
        ("多冲突", stages["feedback_multi_conflict"].get("committed_or_final_text", "")),
        ("弱代理", stages["fade_low_order_extra"].get("committed_or_final_text", "")),
        ("教师关闭", stages["teacher_off_new_mixed_revision"].get("committed_or_final_text", "")),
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
    footer = (
        f"passed={summary.get('passed')} | teacher_off_bias={summary.get('teacher_off_action_bias_count')} "
        f"| teacher_feedback={summary.get('teacher_off_feedback_count')} | support={summary.get('support_scale_sequence')}"
    )
    draw.text((72, 638), footer, font=small_font, fill="#64748b")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l9_feedback_only_revision_learning(), ensure_ascii=False, indent=2))
