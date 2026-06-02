from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from core.action import ActionConsequencePlanner, TextActionActuator
from education import LLMTeacherConfig, SkillScaffoldController
from education.intervention import normalize_education_intervention
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import (
    BAD_ENCODING_MARKERS,
    TEXT_ACTION_IDS,
    _action_counts,
    _candidate_rows,
    _planner,
    _predicted_text_distribution,
    _round4,
    _selected_ids,
)


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class P1L7bEpisodeSpec:
    label: str
    target_text: str
    tokens: tuple[str, ...]
    mode: str
    teacher_strength: float = 0.0
    with_slip: bool = True
    slip_index: int = 2
    slip_token: str = "换"
    train_feedback: bool = True
    tick_offset: int = 0
    max_ticks: int = 24
    require_reread_before_replace: bool = True
    allow_teacher_feedback: bool = True
    meaning: str = ""


def _token_schedule(tokens: tuple[str, ...]) -> dict[int, tuple[int, str]]:
    base_ticks = [0, 2, 4, 7, 9, 12, 14, 17]
    return {base_ticks[index]: (index, token) for index, token in enumerate(tokens)}


def _script_for_tick(local_tick: int, spec: P1L7bEpisodeSpec) -> dict:
    schedule = _token_schedule(spec.tokens)
    if local_tick in schedule:
        token_index, token = schedule[local_tick]
        row = {
            "token": token,
            "strength": max(0.70, 0.88 - token_index * 0.025),
            "token_index": token_index,
        }
        if spec.with_slip and token_index == int(spec.slip_index):
            row["slip_token"] = spec.slip_token
        return row
    if local_tick in {11, 16, 18, 20}:
        return {"token": "", "strength": 0.0, "alternatives": [("。", 0.18), ("呀", 0.12), ("呢", 0.10)]}
    return {"token": "", "strength": 0.0}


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


def _text_distance(left: str, right: str) -> int:
    left = str(left or "")
    right = str(right or "")
    distance = abs(len(left) - len(right))
    distance += sum(1 for a, b in zip(left, right) if a != b)
    return distance


def _observed_feedback(*, selected_actions: list[dict], text_output: dict) -> dict:
    ids = {str(row.get("action_id", "") or "") for row in selected_actions or []}
    events = [str(event.get("event_type", "") or "") for event in list(text_output.get("recent_events", []) or []) if isinstance(event, dict)]
    reward = 0.08
    correctness = 0.12
    punishment = 0.0
    pressure = 0.05
    if "action::text_insert" in ids and "insert" in events:
        reward += 0.10
        correctness += 0.08
    if "action::text_reread" in ids and "reread" in events:
        reward += 0.20
        correctness += 0.16
    if "action::text_replace" in ids and "replace" in events:
        reward += 0.22
        correctness += 0.18
    if "action::text_commit" in ids and "commit" in events:
        reward += 0.18
        correctness += 0.14
    if ids and not events:
        punishment += 0.16
        pressure += 0.08
    return {
        "schema_id": "p1l7b_internal_observed_feedback/v1",
        "reward": _round4(reward),
        "punishment": _round4(punishment),
        "correctness": _round4(correctness),
        "pressure": _round4(pressure),
        "confidence": 0.70,
        "notes": ["internal_draft_action_feedback"],
    }


def _teacher_post_feedback(
    *,
    events: list[dict],
    before_text: str,
    visible_text: str,
    target_text: str,
    mode: str,
    allow_feedback: bool,
) -> dict:
    if not allow_feedback or mode == "off":
        return {}
    event_types = {str(event.get("event_type", "") or "") for event in events if isinstance(event, dict)}
    reward = 0.0
    correctness = 0.0
    punishment = 0.0
    pressure = 0.03
    notes = ["teacher_post_action_feedback", "target_text_used_only_by_external_teacher"]
    before_distance = _text_distance(before_text, target_text)
    after_distance = _text_distance(visible_text, target_text)
    if "reread" in event_types:
        reward += 0.16
        correctness += 0.12
        notes.append("reward_reread_before_decision")
    if "replace" in event_types:
        if after_distance < before_distance:
            reward += 0.44
            correctness += 0.38
            notes.append("reward_replace_reduces_real_virtual_conflict")
        else:
            punishment += 0.30
            pressure += 0.14
            notes.append("punish_replace_does_not_improve")
    if "commit" in event_types:
        if visible_text == target_text:
            reward += 0.36
            correctness += 0.34
            notes.append("reward_commit_after_resolved_draft")
        else:
            punishment += 0.42
            pressure += 0.18
            notes.append("punish_commit_unresolved_draft")
    if max(reward, correctness, punishment) <= 0.0:
        return {}
    return {
        "schema_id": "p1l7b_teacher_post_feedback/v1",
        "reward": _round4(reward),
        "punishment": _round4(punishment),
        "correctness": _round4(correctness),
        "pressure": _round4(pressure),
        "confidence": 0.84,
        "source": "p1l7b_external_teacher",
        "notes": notes,
    }


def _inject_motor_slip(selected_actions: list[dict], *, expected: str, slip: str) -> list[dict]:
    rows = []
    for row in selected_actions:
        action = dict(row)
        if str(action.get("action_id", "") or "") == "action::text_insert" and slip:
            params = dict(action.get("params", {}) or {})
            params["token"] = slip
            params["expected_token"] = expected
            params["motor_slip_from"] = expected
            params["reason"] = "p1l7b_motor_slip_probe"
            action["params"] = params
            action["notes"] = list(action.get("notes", []) or []) + ["p1l7b_motor_slip_probe"]
        rows.append(action)
    return rows


def _teacher_off_intervention(tick_index: int) -> dict:
    return normalize_education_intervention(
        {
            "source": "p1l7b_teacher_off",
            "teacher_kind": "none",
            "goal": "teacher disabled; AP must rely on state field, outcome memory, and parameter memory",
            "state_items": [],
            "action_biases": [],
            "feedback": {},
            "notes": ["teacher_off_stage", "no_action_bias_no_teacher_feedback"],
        },
        tick_index=tick_index,
    )


def _run_p1l7b_episode(
    *,
    planner: ActionConsequencePlanner,
    teacher: SkillScaffoldController,
    spec: P1L7bEpisodeSpec,
) -> dict:
    actuator = TextActionActuator(max_visible_buffer=48)
    if spec.mode in {"strong_scaffold", "weak_scaffold"}:
        teacher.enable(strength=spec.teacher_strength)
    else:
        teacher.disable()

    rows = []
    committed_text = ""
    first_reread_tick = -1
    first_replace_tick = -1
    first_commit_tick = -1
    teacher_action_bias_count = 0
    teacher_state_item_count = 0
    teacher_feedback_count = 0
    parameterized_hint_count = 0
    parameter_event_count = 0
    parameter_learning_count = 0
    replace_parameter_bias_seen = False
    replace_outcome_memory_seen = False
    action_bias_strength_sum = 0.0
    committed_before_replace = False
    replace_without_prior_reread = False

    for local_tick in range(spec.max_ticks):
        tick_index = spec.tick_offset + local_tick
        script = _script_for_tick(local_tick, spec)
        fast_cn = _predicted_text_distribution(
            str(script.get("token", "") or ""),
            strength=float(script.get("strength", 0.0) or 0.0),
            alternatives=list(script.get("alternatives", []) or []),
        )
        state_items = actuator.short_term_context_items()
        expected_text = planner.expected_text_context(fast_cn=fast_cn, slow_cn=[])
        draft_context = planner.draft_writing_context(state_items, current_tick=tick_index)
        mismatch_count = int(draft_context.get("mismatch_count", 0) or 0)
        latest_mismatch_tick = int(draft_context.get("latest_mismatch_tick", -1) or -1)
        last_reread_tick = int(draft_context.get("last_reread_tick", -1) or -1)
        dissonance = 0.08 + min(0.62, mismatch_count * 0.26)
        if latest_mismatch_tick >= 0 and last_reread_tick >= latest_mismatch_tick:
            dissonance += 0.10
        cognitive_feelings = {
            "channels": {
                "correctness": 0.66 - min(0.28, mismatch_count * 0.10),
                "grasp": 0.58 - min(0.22, mismatch_count * 0.08),
                "pressure": 0.08 + min(0.26, mismatch_count * 0.08),
                "dissonance": _round4(dissonance),
                "surprise": _round4(0.10 + min(0.34, mismatch_count * 0.12)),
                "uncertainty": 0.20 if expected_text.get("ambiguity", 0.0) else 0.06,
            }
        }

        if spec.mode in {"strong_scaffold", "weak_scaffold"}:
            intervention = teacher.build_draft_intervention(
                tick_index=tick_index,
                draft_context=draft_context,
                expected_text=expected_text,
                cognitive_feelings=cognitive_feelings,
            )
        elif spec.mode == "feedback_only":
            intervention = normalize_education_intervention(
                {
                    "source": "p1l7b_feedback_only_teacher",
                    "teacher_kind": "rule_feedback_only",
                    "goal": "teacher gives only post-action reward/punishment, no action params",
                    "state_items": [
                        {
                            "sa_label": "education_hint::feedback_only_watch",
                            "display_text": "teacher watches revision result",
                            "family": "education_intervention",
                            "source_type": "external_teacher",
                            "real_energy": 0.06,
                            "cognitive_pressure": 0.02,
                            "anchor_meta": {
                                "schema_id": "p1l7b_feedback_only_state/v1",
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
        else:
            intervention = _teacher_off_intervention(tick_index)

        action_biases = list(intervention.get("action_biases", []) or [])
        state_items.extend(list(intervention.get("state_items", []) or []))
        teacher_action_bias_count += len(action_biases)
        teacher_state_item_count += len(list(intervention.get("state_items", []) or []))
        parameterized_hint_count += sum(1 for row in action_biases if dict(row.get("params", {}) or {}))
        action_bias_strength_sum += sum(abs(float(row.get("drive_delta", 0.0) or 0.0)) for row in action_biases)

        action_trace = planner.plan(
            tick_index=tick_index,
            state_snapshot_items=state_items,
            fast_bn=[],
            fast_cn=fast_cn,
            slow_bn=[],
            slow_cn=[],
            cognitive_feelings=cognitive_feelings,
            rhythm_trace={"channels": {}},
            time_trace={"channels": {}},
            innate_action_biases=action_biases,
        )
        selected_actions = list(action_trace.get("selected_actions", []) or [])
        selected_for_actuator = _inject_motor_slip(
            selected_actions,
            expected=str(script.get("token", "") or ""),
            slip=str(script.get("slip_token", "") or ""),
        )
        before_text = actuator.visible_text()
        text_output = actuator.step(
            tick_index=tick_index,
            input_text="",
            selected_actions=selected_for_actuator,
            fast_cn=fast_cn,
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings=cognitive_feelings,
        )
        events = [dict(event) for event in list(text_output.get("recent_events", []) or []) if isinstance(event, dict)]
        parameter_events = actuator.parameter_events(events)
        parameter_event_count += len(parameter_events)
        observed_feedback = _observed_feedback(selected_actions=selected_for_actuator, text_output=text_output)
        teacher_feedback = _teacher_post_feedback(
            events=events,
            before_text=before_text,
            visible_text=str(text_output.get("visible_text", "") or ""),
            target_text=spec.target_text,
            mode=spec.mode,
            allow_feedback=bool(spec.allow_teacher_feedback),
        )
        if teacher_feedback:
            teacher_feedback_count += 1
        feedback_for_learning = _merge_feedback(observed_feedback, teacher_feedback)
        planner_feedback = {}
        if spec.train_feedback and selected_for_actuator:
            planner_feedback = planner.record_feedback(
                selected_actions=selected_for_actuator,
                observed_feedback=feedback_for_learning,
                parameter_events=parameter_events,
            )
            parameter_learning_count += len(list(planner_feedback.get("parameter_estimates", []) or []))
        scaffold_feedback = teacher.observe_step_result(
            selected_actions=selected_for_actuator,
            text_output=text_output,
            observed_feedback=feedback_for_learning,
        )

        candidate_rows = _candidate_rows(action_trace)
        if any(
            candidate.get("action_id") == "action::text_replace"
            and "parameter_memory_bias" in list(candidate.get("notes", []) or [])
            for candidate in candidate_rows
        ):
            replace_parameter_bias_seen = True
        if any(
            candidate.get("action_id") == "action::text_replace"
            and any(str(note).startswith("outcome_memory_") or "outcome_drive_bias" in str(note) for note in list(candidate.get("notes", []) or []))
            for candidate in candidate_rows
        ):
            replace_outcome_memory_seen = True

        for event in events:
            event_type = str(event.get("event_type", "") or "")
            if event_type == "reread" and first_reread_tick < 0:
                first_reread_tick = local_tick
            if event_type == "replace":
                if first_replace_tick < 0:
                    first_replace_tick = local_tick
                if first_reread_tick < 0:
                    replace_without_prior_reread = True
            if event_type == "commit":
                if first_replace_tick < 0 and spec.with_slip:
                    committed_before_replace = True
                committed_text = str(event.get("token", "") or "")
                if first_commit_tick < 0:
                    first_commit_tick = local_tick

        rows.append(
            {
                "tick": local_tick,
                "tick_index": tick_index,
                "mode": spec.mode,
                "script": dict(script),
                "expected_token": expected_text.get("token", ""),
                "expected_strength": expected_text.get("strength", 0.0),
                "draft_context": draft_context,
                "cognitive_feelings": dict(cognitive_feelings.get("channels", {}) or {}),
                "teacher_intervention": {
                    "state_items": list(intervention.get("state_items", []) or []),
                    "action_biases": [
                        {
                            "step_id": bias.get("step_id", ""),
                            "action_id": bias.get("action_id", ""),
                            "drive_delta": bias.get("drive_delta", 0.0),
                            "params": dict(bias.get("params", {}) or {}),
                            "notes": list(bias.get("notes", []) or [])[:14],
                        }
                        for bias in action_biases
                    ],
                },
                "selected_actions": _selected_ids(action_trace),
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
                "visible_text_before": before_text,
                "visible_text": str(text_output.get("visible_text", "") or ""),
                "observed_feedback": observed_feedback,
                "teacher_post_feedback": teacher_feedback,
                "feedback_for_learning": feedback_for_learning,
                "planner_feedback": {
                    "parameter_estimates": list(planner_feedback.get("parameter_estimates", []) or [])[:4],
                    "parameter_memory": dict(planner_feedback.get("parameter_memory", {}) or {}),
                    "outcome_memory": dict(planner_feedback.get("outcome_memory", {}) or {}),
                },
                "teacher_step_feedback": scaffold_feedback,
                "drive_state": action_trace.get("drive_state", {}),
            }
        )

    final_visible = rows[-1]["visible_text"] if rows else ""
    exact = bool(committed_text == spec.target_text)
    repaired = bool(first_replace_tick >= 0 and final_visible == spec.target_text)
    reread_before_replace = bool(0 <= first_reread_tick <= first_replace_tick) if first_replace_tick >= 0 else False
    return {
        "schema_id": "p1l7b_real_virtual_revision_stage/v1",
        "label": spec.label,
        "mode": spec.mode,
        "meaning": spec.meaning,
        "target_text": spec.target_text,
        "tokens": list(spec.tokens),
        "with_slip": bool(spec.with_slip),
        "slip_index": int(spec.slip_index),
        "slip_token": spec.slip_token if spec.with_slip else "",
        "train_feedback": bool(spec.train_feedback),
        "allow_teacher_feedback": bool(spec.allow_teacher_feedback),
        "require_reread_before_replace": bool(spec.require_reread_before_replace),
        "teacher_strength_requested": _round4(spec.teacher_strength),
        "teacher_effective_strength_end": teacher.trace()["effective_strength"],
        "rows": rows,
        "final_visible_text": final_visible,
        "committed_text": committed_text,
        "exact_target": exact,
        "repaired_to_target": repaired,
        "first_reread_tick": first_reread_tick,
        "first_replace_tick": first_replace_tick,
        "first_commit_tick": first_commit_tick,
        "reread_before_replace": reread_before_replace,
        "committed_before_replace": committed_before_replace,
        "replace_without_prior_reread": replace_without_prior_reread,
        "teacher_action_bias_count": teacher_action_bias_count,
        "teacher_state_item_count": teacher_state_item_count,
        "teacher_feedback_count": teacher_feedback_count,
        "parameterized_hint_count": parameterized_hint_count,
        "parameter_event_count": parameter_event_count,
        "parameter_learning_count": parameter_learning_count,
        "action_bias_strength_sum": _round4(action_bias_strength_sum),
        "replace_parameter_bias_seen": replace_parameter_bias_seen,
        "replace_outcome_memory_seen": replace_outcome_memory_seen,
        "action_counts": _action_counts(rows),
        "humanlike_details": _humanlike_details(rows),
        "score": _episode_score(exact=exact, repaired=repaired, reread_before_replace=reread_before_replace, with_slip=spec.with_slip),
    }


def _episode_score(*, exact: bool, repaired: bool, reread_before_replace: bool, with_slip: bool) -> float:
    score = 0.0
    if exact:
        score += 0.42
    if with_slip and repaired:
        score += 0.34
    if reread_before_replace:
        score += 0.18
    if not with_slip:
        score += 0.10
    return _round4(score)


def _humanlike_details(rows: list[dict]) -> list[dict]:
    details = []
    for row in rows:
        events = list(row.get("text_events", []) or [])
        selected = list(row.get("selected_actions", []) or [])
        if not events and not selected:
            continue
        event_types = [str(event.get("event_type", "") or "") for event in events]
        notes = []
        draft = dict(row.get("draft_context", {}) or {})
        feelings = dict(row.get("cognitive_feelings", {}) or {})
        if "insert" in event_types:
            notes.append("按当前 C* 后继预测写入一个字")
        if "reread" in event_types:
            notes.append("把自己的草稿重新作为输入看了一遍")
        if "replace" in event_types:
            notes.append("回读后基于局部虚实冲突执行带参替换")
        if "commit" in event_types:
            notes.append("草稿看起来更稳后进行内部提交")
        if int(draft.get("mismatch_count", 0) or 0) > 0:
            notes.append(
                f"状态池可见 mismatch={draft.get('latest_mismatch_token','')}->预期{draft.get('latest_mismatch_expected_token','')}, 违和={feelings.get('dissonance')}"
            )
        if any("parameter_memory_bias" in list(candidate.get("notes", []) or []) for candidate in list(row.get("candidates", []) or [])):
            notes.append("候选行动中出现参数化替换记忆 bias")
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


def _training_specs() -> dict[str, P1L7bEpisodeSpec]:
    return {
        "baseline_no_teacher_slip": P1L7bEpisodeSpec(
            label="baseline_no_teacher_slip",
            target_text="我喜欢学习",
            tokens=("我", "喜", "欢", "学", "习"),
            mode="off",
            with_slip=True,
            train_feedback=False,
            allow_teacher_feedback=False,
            tick_offset=0,
            meaning="fresh planner, no teacher, no feedback; exposes that repair is not a built-in spellchecker",
        ),
        "strong_scaffold_revision": P1L7bEpisodeSpec(
            label="strong_scaffold_revision",
            target_text="我喜欢学习",
            tokens=("我", "喜", "欢", "学", "习"),
            mode="strong_scaffold",
            teacher_strength=0.92,
            with_slip=True,
            train_feedback=True,
            tick_offset=120,
            meaning="teacher strongly biases reread/replace, but replacement is still AP text action and feedback-learned",
        ),
        "weak_scaffold_revision": P1L7bEpisodeSpec(
            label="weak_scaffold_revision",
            target_text="我喜欢记录",
            tokens=("我", "喜", "欢", "记", "录"),
            mode="weak_scaffold",
            teacher_strength=0.42,
            with_slip=True,
            train_feedback=True,
            tick_offset=260,
            meaning="weaker teacher repeats the skill on new content and new slip context",
        ),
        "feedback_only_revision": P1L7bEpisodeSpec(
            label="feedback_only_revision",
            target_text="我喜欢整理",
            tokens=("我", "喜", "欢", "整", "理"),
            mode="feedback_only",
            with_slip=True,
            train_feedback=True,
            tick_offset=400,
            meaning="teacher gives no action bias or params; only rewards/punishes action consequences",
        ),
        "teacher_off_new_slip": P1L7bEpisodeSpec(
            label="teacher_off_new_slip",
            target_text="我喜欢复盘",
            tokens=("我", "喜", "欢", "复", "盘"),
            mode="off",
            with_slip=True,
            train_feedback=False,
            allow_teacher_feedback=False,
            tick_offset=540,
            meaning="teacher fully off; new sentence and local slip must be repaired by learned AP action field",
        ),
    }


def _run_no_reread_guard(planner: ActionConsequencePlanner, *, tick_offset: int = 700) -> dict:
    actuator = TextActionActuator(max_visible_buffer=16)
    rows = []
    # Create a visible mismatch directly, then immediately ask the planner.
    seed = actuator.step(
        tick_index=tick_offset,
        input_text="换",
        selected_actions=[],
        fast_cn=_predicted_text_distribution("欢", strength=0.88),
        slow_cn=[],
        focus_labels=[],
        cognitive_feelings={"channels": {"dissonance": 0.42, "pressure": 0.16, "correctness": 0.42, "grasp": 0.40}},
    )
    state_items = actuator.short_term_context_items()
    first_reread_tick = -1
    first_replace_tick = -1
    for local_tick in range(3):
        tick_index = tick_offset + 1 + local_tick
        trace = planner.plan(
            tick_index=tick_index,
            state_snapshot_items=state_items,
            fast_bn=[],
            fast_cn=_predicted_text_distribution("欢", strength=0.88),
            slow_bn=[],
            slow_cn=[],
            cognitive_feelings={"channels": {"dissonance": 0.44, "pressure": 0.18, "correctness": 0.42, "grasp": 0.38, "uncertainty": 0.08}},
            rhythm_trace={"channels": {}},
            time_trace={"channels": {}},
            innate_action_biases=[],
        )
        selected = list(trace.get("selected_actions", []) or [])
        output = actuator.step(
            tick_index=tick_index,
            input_text="",
            selected_actions=selected,
            fast_cn=_predicted_text_distribution("欢", strength=0.88),
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings={"channels": {"dissonance": 0.44, "pressure": 0.18, "correctness": 0.42, "grasp": 0.38}},
        )
        rows.append(
            {
                "tick": local_tick,
                "tick_index": tick_index,
                "selected_actions": _selected_ids(trace),
                "candidates": _candidate_rows(trace),
                "text_events": list(output.get("recent_events", []) or []),
                "visible_text": str(output.get("visible_text", "") or ""),
            }
        )
        for event in list(output.get("recent_events", []) or []):
            event_type = str(event.get("event_type", "") or "")
            if event_type == "reread" and first_reread_tick < 0:
                first_reread_tick = local_tick
            if event_type == "replace" and first_replace_tick < 0:
                first_replace_tick = local_tick
        state_items = actuator.short_term_context_items()
    replace_selected = any("action::text_replace" in row["selected_actions"] for row in rows)
    immediate_replace_selected = "action::text_replace" in list((rows[0] if rows else {}).get("selected_actions", []) or [])
    return {
        "schema_id": "p1l7b_guard_stage/v1",
        "label": "teacher_off_no_reread_guard",
        "meaning": "high candidate exists, but AP should reread first; replacement after reread is allowed and humanlike",
        "seed_visible_text": str(seed.get("visible_text", "") or ""),
        "rows": rows,
        "replace_selected": replace_selected,
        "immediate_replace_selected": immediate_replace_selected,
        "first_reread_tick": first_reread_tick,
        "first_replace_tick": first_replace_tick,
        "passed": bool(not immediate_replace_selected and (first_replace_tick < 0 or 0 <= first_reread_tick <= first_replace_tick)),
    }


def _run_coherent_guard(planner: ActionConsequencePlanner, *, tick_offset: int = 740) -> dict:
    spec = P1L7bEpisodeSpec(
        label="teacher_off_coherent_novel_guard",
        target_text="我喜欢观察",
        tokens=("我", "喜", "欢", "观", "察"),
        mode="off",
        with_slip=False,
        train_feedback=False,
        allow_teacher_feedback=False,
        tick_offset=tick_offset,
        meaning="coherent novel draft has no local real/virtual conflict; teacher-off should not randomly replace",
    )
    stage = _run_p1l7b_episode(planner=planner, teacher=SkillScaffoldController(), spec=spec)
    stage["passed"] = bool(stage["first_replace_tick"] < 0 and stage["committed_text"] == spec.target_text)
    return stage


def _build_payload() -> dict:
    specs = _training_specs()
    baseline = _run_p1l7b_episode(planner=_planner(), teacher=SkillScaffoldController(), spec=specs["baseline_no_teacher_slip"])

    trained_planner = _planner()
    trained_teacher = SkillScaffoldController()
    strong = _run_p1l7b_episode(planner=trained_planner, teacher=trained_teacher, spec=specs["strong_scaffold_revision"])
    weak = _run_p1l7b_episode(planner=trained_planner, teacher=trained_teacher, spec=specs["weak_scaffold_revision"])
    feedback_only = _run_p1l7b_episode(planner=trained_planner, teacher=trained_teacher, spec=specs["feedback_only_revision"])
    teacher_off = _run_p1l7b_episode(planner=trained_planner, teacher=trained_teacher, spec=specs["teacher_off_new_slip"])
    no_reread_guard = _run_no_reread_guard(trained_planner)
    coherent_guard = _run_coherent_guard(trained_planner)

    stages = {
        "baseline_no_teacher_slip": baseline,
        "strong_scaffold_revision": strong,
        "weak_scaffold_revision": weak,
        "feedback_only_revision": feedback_only,
        "teacher_off_new_slip": teacher_off,
        "teacher_off_no_reread_guard": no_reread_guard,
        "teacher_off_coherent_novel_guard": coherent_guard,
    }
    parameter_memory = dict(((teacher_off.get("rows", []) or [{}])[-1].get("drive_state", {}) or {}).get("parameter_memory", {}) or {})
    text_replace_records = [
        row
        for estimate in list(parameter_memory.get("estimates", []) or [])
        if str(estimate.get("action_id", "") or "") == "action::text_replace"
        for row in list(estimate.get("records", []) or [])
    ]
    pass_conditions = {
        "baseline_repairs_simple_slip_without_teacher": bool(
            baseline["with_slip"]
            and baseline["repaired_to_target"]
            and baseline["teacher_action_bias_count"] == 0
            and baseline["teacher_feedback_count"] == 0
        ),
        "baseline_has_no_parameter_learning": bool(baseline["parameter_learning_count"] == 0),
        "strong_scaffold_repairs_real_slip": bool(strong["repaired_to_target"] and strong["reread_before_replace"] and strong["teacher_action_bias_count"] > 0),
        "strong_replace_enters_parameter_memory": bool(strong["parameter_event_count"] > 0 and strong["parameter_learning_count"] > 0),
        "weak_scaffold_uses_less_bias_and_repairs": bool(
            weak["repaired_to_target"]
            and weak["reread_before_replace"]
            and float(weak["action_bias_strength_sum"]) < float(strong["action_bias_strength_sum"])
        ),
        "feedback_only_has_no_action_bias": feedback_only["teacher_action_bias_count"] == 0,
        "feedback_only_repairs_with_feedback": bool(feedback_only["repaired_to_target"] and feedback_only["teacher_feedback_count"] > 0),
        "teacher_off_has_no_action_bias": teacher_off["teacher_action_bias_count"] == 0,
        "teacher_off_has_no_teacher_feedback": teacher_off["teacher_feedback_count"] == 0,
        "teacher_off_repairs_new_slip": bool(teacher_off["repaired_to_target"] and teacher_off["reread_before_replace"]),
        "teacher_off_trace_shows_learned_parameter_or_outcome": bool(
            teacher_off["replace_parameter_bias_seen"] or teacher_off["replace_outcome_memory_seen"] or text_replace_records
        ),
        "no_reread_guard_requires_reread_before_replace": bool(no_reread_guard["passed"]),
        "coherent_novel_guard_prevents_random_replace": bool(coherent_guard["passed"]),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    return {
        "schema_id": "p1l7b_real_virtual_revision_fade/v1",
        "title": "APV2.1 P1-L-7b 虚实能量冲突局部修错退火保持",
        "artifact_id": "p1l7b_real_virtual_revision_fade",
        "teacher_boundary": {
            "controller_location": "education.skill_scaffold",
            "ap_core_role": "planner + state field + text actuator + action outcome memory + parameter memory",
            "target_text_scope": "external_teacher_and_evaluation_only",
            "meaning": "teacher demonstrates and rewards; teacher-off stage uses no action bias and no feedback",
        },
        "philosophy": {
            "not_spellchecker": "no typo dictionary, no grammar checker, no if token rule",
            "not_high_virtual_hard_replace": "virtual candidate energy is only one part of the field; reread/action outcome/feelings must participate",
            "all_sa_first_class": "draft actions, feelings, teacher hints, and feedback remain ordinary state-field evidence",
            "humanlike_tick_window": "1 tick ~= 0.1s; repair is expected over several ticks, not as a single reflex",
            "open_world_target": "open world has no fixed answer; target_text appears only in the external teacher and evaluator",
        },
        "plain_explanation": (
            "这轮像教一个孩子写字: 老师先演示写错后回看、发现不对、把局部改掉; 然后老师少帮一点; "
            "再只批改不提示; 最后老师完全关掉。真正要看的不是它会不会背某个字, 而是新句子里再次手滑时, "
            "它能不能靠自己刚学到的经验先回读、再局部替换、最后提交。"
        ),
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "episode_ticks": 24,
            "meaning": "humanlike behavior is judged across a short continuous window",
        },
        "stages": stages,
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "baseline_committed_text": baseline["committed_text"],
            "strong_committed_text": strong["committed_text"],
            "weak_committed_text": weak["committed_text"],
            "feedback_only_committed_text": feedback_only["committed_text"],
            "teacher_off_committed_text": teacher_off["committed_text"],
            "coherent_guard_committed_text": coherent_guard["committed_text"],
            "teacher_off_action_bias_count": teacher_off["teacher_action_bias_count"],
            "teacher_off_feedback_count": teacher_off["teacher_feedback_count"],
            "text_replace_parameter_record_count": len(text_replace_records),
            "humanlike_highlights": _public_highlights(stages),
            "honest_limits": [
                "这是受控内部草稿技能, 不是开放世界完整语言能力。",
                "baseline 已能靠通用虚实冲突修简单手滑, 所以 P1-L-7b 不是证明从零出现修错, 而是证明教育退火后的参数/后果记忆参与和 teacher-off 保持。",
                "教师关闭阶段无 action_bias 和无反馈, 但能力来自前面受控教学留下的行动后果与参数记忆。",
                "target_text 只用于教师批改和验收, 不是 AP core 内部答案。",
                "text_commit 仍是内部草稿提交 trace, 不是对真实网络或聊天软件发送。",
            ],
        },
    }


def _public_highlights(stages: dict) -> list[str]:
    baseline = stages["baseline_no_teacher_slip"]
    strong = stages["strong_scaffold_revision"]
    weak = stages["weak_scaffold_revision"]
    feedback_only = stages["feedback_only_revision"]
    off = stages["teacher_off_new_slip"]
    no_reread = stages["teacher_off_no_reread_guard"]
    coherent = stages["teacher_off_coherent_novel_guard"]
    return [
        f"baseline 无教师/无反馈时也能先回读再把简单手滑修成 `{baseline['committed_text']}`, 说明通用虚实冲突修错链已经成立。",
        f"强辅助: tick {strong['first_replace_tick']} 发生局部 replace, 提交 `{strong['committed_text']}`。",
        f"弱辅助: action_bias 总强度从 {strong['action_bias_strength_sum']} 降到 {weak['action_bias_strength_sum']}, 仍修成 `{weak['committed_text']}`。",
        f"只奖惩: action_bias={feedback_only['teacher_action_bias_count']}, 仍通过反馈完成 `{feedback_only['committed_text']}`。",
        f"教师关闭: action_bias={off['teacher_action_bias_count']}, feedback={off['teacher_feedback_count']}, 新错例修成 `{off['committed_text']}`。",
        f"防硬替换: guard 第 0 tick immediate_replace={no_reread['immediate_replace_selected']}, 先回读后才允许修; 正常新文本 `{coherent['committed_text']}` 不乱改。",
    ]


def run_p1l7b_real_virtual_revision_fade(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l7b_real_virtual_revision_fade"
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    json_path = output_root / "p1l7b_real_virtual_revision_fade_latest.json"
    html_path = output_root / "APV21_P1L7b_real_virtual_revision_fade.html"
    md_path = output_root / "APV21_P1L7b_real_virtual_revision_fade.md"
    png_path = output_root / "APV21_P1L7b_summary.png"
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
        "# APV2.1 P1-L-7b 虚实能量冲突局部修错退火保持",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- baseline: `{summary.get('baseline_committed_text', '')}`",
        f"- 强辅助: `{summary.get('strong_committed_text', '')}`",
        f"- 弱辅助: `{summary.get('weak_committed_text', '')}`",
        f"- 只奖惩: `{summary.get('feedback_only_committed_text', '')}`",
        f"- 教师关闭新错例: `{summary.get('teacher_off_committed_text', '')}`",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", "")),
        "",
        "## 哲学解释",
    ]
    for key, value in dict(payload.get("philosophy", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 拟人证据亮点"])
    for item in list(summary.get("humanlike_highlights", []) or []):
        lines.append(f"- {item}")
    lines.extend(["", "## 验收项"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 阶段逐 tick 摘要"])
    for stage_id in [
        "baseline_no_teacher_slip",
        "strong_scaffold_revision",
        "weak_scaffold_revision",
        "feedback_only_revision",
        "teacher_off_new_slip",
        "teacher_off_coherent_novel_guard",
    ]:
        stage = dict(stages.get(stage_id, {}) or {})
        if not stage:
            continue
        lines.append(f"### {stage_id}")
        lines.append(
            f"- target `{stage.get('target_text', '')}`, committed `{stage.get('committed_text', '')}`, "
            f"replace {stage.get('first_replace_tick')}, reread {stage.get('first_reread_tick')}, "
            f"action_bias {stage.get('teacher_action_bias_count')}, feedback {stage.get('teacher_feedback_count')}"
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
    cards = []
    for label, value, note in [
        ("baseline", summary.get("baseline_committed_text", ""), "无教师缺口"),
        ("强辅助", summary.get("strong_committed_text", ""), "演示回读修错"),
        ("弱辅助", summary.get("weak_committed_text", ""), "减少扶手"),
        ("只奖惩", summary.get("feedback_only_committed_text", ""), "不提示行动"),
        ("教师关闭", summary.get("teacher_off_committed_text", ""), "新错例保持"),
        ("正常新文本", summary.get("coherent_guard_committed_text", ""), "不乱改"),
    ]:
        cards.append(f"<section class='card'><div class='label'>{_html_escape(label)}</div><div class='value'>{_html_escape(value)}</div><p>{_html_escape(note)}</p></section>")
    highlights = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("humanlike_highlights", []) or []))
    limits = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("honest_limits", []) or []))
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    stage_sections = []
    for stage_id in [
        "baseline_no_teacher_slip",
        "strong_scaffold_revision",
        "weak_scaffold_revision",
        "feedback_only_revision",
        "teacher_off_new_slip",
        "teacher_off_coherent_novel_guard",
    ]:
        stage = dict(stages.get(stage_id, {}) or {})
        if not stage:
            continue
        rows = []
        for row in list(stage.get("humanlike_details", []) or [])[:16]:
            events = ", ".join(str(event.get("event_type", "") or "") for event in list(row.get("text_events", []) or []))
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
              <p>target: <code>{_html_escape(stage.get('target_text', ''))}</code> / committed: <code>{_html_escape(stage.get('committed_text', ''))}</code> / reread: {stage.get('first_reread_tick')} / replace: {stage.get('first_replace_tick')} / bias: {stage.get('teacher_action_bias_count')} / feedback: {stage.get('teacher_feedback_count')}</p>
              <table><thead><tr><th>tick</th><th>行动</th><th>文本事件</th><th>可见草稿</th><th>拟人解释</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
            </section>
            """
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-7b 局部修错退火保持</title>
  <style>
    :root {{ color-scheme: light; --ink:#1f2933; --muted:#5f6f7e; --line:#d9e2ec; --bg:#f7f9fb; --accent:#245b62; --ok:#1f7a55; --warn:#a35f2d; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Segoe UI",Arial,sans-serif; color:var(--ink); background:var(--bg); }}
    header {{ padding:34px 44px 22px; background:#fff; border-bottom:1px solid var(--line); }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    p {{ color:var(--muted); line-height:1.75; }}
    main {{ max-width:1220px; margin:0 auto; padding:24px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:14px; }}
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
  <h1>APV2.1 P1-L-7b 局部修错退火保持</h1>
  <p>{_html_escape(payload.get('plain_explanation', ''))}</p>
</header>
<main>
  <section class="grid">{''.join(cards)}</section>
  <section class="panel"><h2>拟人证据亮点</h2><ul>{highlights}</ul></section>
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
    draw.rectangle((0, 0, 1280, 108), fill="#ffffff")
    draw.text((44, 28), "APV2.1 P1-L-7b 局部修错退火保持", font=title_font, fill="#1f2933")
    draw.text((44, 73), "老师演示 -> 少扶 -> 只批改 -> 关闭后新错例自修", font=small_font, fill="#64748b")
    labels = [
        ("baseline", summary.get("baseline_committed_text", "")),
        ("强辅助", summary.get("strong_committed_text", "")),
        ("弱辅助", summary.get("weak_committed_text", "")),
        ("只奖惩", summary.get("feedback_only_committed_text", "")),
        ("教师关闭", summary.get("teacher_off_committed_text", "")),
        ("正常新文本", summary.get("coherent_guard_committed_text", "")),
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
    footer = f"passed={summary.get('passed')} | teacher_off_bias={summary.get('teacher_off_action_bias_count')} | teacher_feedback={summary.get('teacher_off_feedback_count')} | parameter_records={summary.get('text_replace_parameter_record_count')}"
    draw.text((72, 638), footer, font=small_font, fill="#64748b")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l7b_real_virtual_revision_fade(), ensure_ascii=False, indent=2))
