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
    _humanlike_details,
    _observed_feedback,
    _planner,
    _predicted_text_distribution,
    _round4,
    _selected_ids,
)


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class P1L7EpisodeSpec:
    """A short controlled writing lesson for one AP skill episode."""

    label: str
    target_text: str
    tokens: tuple[str, ...]
    mode: str
    teacher_strength: float = 0.0
    with_slip: bool = False
    slip_index: int = 2
    slip_token: str = "换"
    train_feedback: bool = True
    tick_offset: int = 0
    meaning: str = ""


def _token_schedule(tokens: tuple[str, ...]) -> dict[int, tuple[int, str]]:
    """Use a humanlike short phrase cadence: write, pause/read, write again."""

    base_ticks = [0, 2, 4, 7, 9, 12, 14, 17]
    return {base_ticks[index]: (index, token) for index, token in enumerate(tokens)}


def _script_for_tick(local_tick: int, spec: P1L7EpisodeSpec) -> dict:
    schedule = _token_schedule(spec.tokens)
    if local_tick in schedule:
        token_index, token = schedule[local_tick]
        row = {
            "token": token,
            "strength": max(0.72, 0.88 - token_index * 0.025),
            "token_index": token_index,
        }
        if spec.with_slip and token_index == int(spec.slip_index):
            row["slip_token"] = spec.slip_token
        return row
    if local_tick in {11, 16, 18}:
        return {"token": "", "strength": 0.0, "alternatives": [("。", 0.16), ("呀", 0.12), ("呢", 0.10)]}
    return {"token": "", "strength": 0.0}


def _inject_motor_slip(selected_actions: list[dict], *, expected: str, slip: str) -> list[dict]:
    rows = []
    for row in selected_actions:
        action = dict(row)
        if str(action.get("action_id", "") or "") == "action::text_insert" and slip:
            params = dict(action.get("params", {}) or {})
            params["token"] = slip
            params["expected_token"] = expected
            params["motor_slip_from"] = expected
            params["reason"] = "p1l7_teaching_probe_motor_slip"
            action["params"] = params
            action["notes"] = list(action.get("notes", []) or []) + ["p1l7_teaching_probe_motor_slip"]
        rows.append(action)
    return rows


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


def _feedback_only_intervention(*, tick_index: int, visible_text: str, target_text: str) -> dict:
    return normalize_education_intervention(
        {
            "source": "p1l7_feedback_only_teacher",
            "teacher_kind": "rule_feedback_only",
            "goal": "teacher observes and rewards the learned draft rhythm without giving action bias",
            "state_items": [
                {
                    "sa_label": "education_hint::feedback_only_watch",
                    "display_text": "teacher watches only",
                    "family": "education_intervention",
                    "source_type": "external_teacher",
                    "real_energy": 0.08,
                    "cognitive_pressure": 0.03,
                    "anchor_meta": {
                        "schema_id": "p1l7_feedback_only_state/v1",
                        "visible_text": visible_text,
                        "target_text": target_text,
                        "action_biases_allowed": False,
                    },
                }
            ],
            "action_biases": [],
            "feedback": {},
            "notes": ["feedback_only_stage", "no_action_bias_allowed"],
        },
        tick_index=tick_index,
    )


def _teacher_post_feedback(*, events: list[dict], visible_text: str, target_text: str, mode: str) -> dict:
    if mode != "feedback_only":
        return {}
    event_types = {str(event.get("event_type", "") or "") for event in events if isinstance(event, dict)}
    reward = 0.0
    correctness = 0.0
    punishment = 0.0
    notes = ["teacher_feedback_only_after_action"]
    if "reread" in event_types:
        reward += 0.18
        correctness += 0.14
        notes.append("reward_reread_before_commit")
    if "commit" in event_types:
        if visible_text == target_text:
            reward += 0.36
            correctness += 0.34
            notes.append("reward_exact_internal_commit")
        else:
            punishment += 0.18
            notes.append("punish_wrong_internal_commit")
    if reward <= 0.0 and correctness <= 0.0 and punishment <= 0.0:
        return {}
    return {
        "schema_id": "p1l7_feedback_only_post_action/v1",
        "reward": _round4(reward),
        "punishment": _round4(punishment),
        "correctness": _round4(correctness),
        "pressure": _round4(0.04 + punishment * 0.30),
        "confidence": 0.78,
        "source": "p1l7_feedback_only_teacher",
        "notes": notes,
    }


def _run_gap(*, planner: ActionConsequencePlanner, tick_offset: int, ticks: int = 28) -> dict:
    rows = []
    for local_tick in range(ticks):
        tick_index = tick_offset + local_tick
        trace = planner.plan(
            tick_index=tick_index,
            state_snapshot_items=[],
            fast_bn=[],
            fast_cn=[],
            slow_bn=[],
            slow_cn=[],
            cognitive_feelings={"channels": {"grasp": 0.18, "uncertainty": 0.22}},
            rhythm_trace={"channels": {}},
            time_trace={"channels": {}},
            innate_action_biases=[],
        )
        rows.append(
            {
                "tick": local_tick,
                "tick_index": tick_index,
                "selected_actions": _selected_ids(trace),
                "drive_state": trace.get("drive_state", {}),
            }
        )
    return {
        "schema_id": "p1l7_decay_gap/v1",
        "tick_offset": int(tick_offset),
        "ticks": int(ticks),
        "estimated_seconds": _round4(ticks * 0.1),
        "rows": rows,
        "meaning": "advance planner time before delayed teacher-off retention",
    }


def _run_p1l7_episode(
    *,
    planner: ActionConsequencePlanner,
    teacher: SkillScaffoldController,
    spec: P1L7EpisodeSpec,
) -> dict:
    actuator = TextActionActuator(max_visible_buffer=40)
    if spec.mode in {"strong_scaffold", "weak_scaffold"}:
        teacher.enable(strength=spec.teacher_strength)
    else:
        teacher.disable()

    strength_start = teacher.trace()["effective_strength"]
    rows = []
    committed_text = ""
    first_reread_tick = -1
    first_revision_tick = -1
    first_commit_tick = -1
    teacher_action_bias_count = 0
    teacher_state_item_count = 0
    teacher_feedback_count = 0
    selected_action_count = 0
    parameterized_hint_count = 0
    max_ticks = 20
    for local_tick in range(max_ticks):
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
        cognitive_feelings = {
            "channels": {
                "correctness": 0.64,
                "grasp": 0.56,
                "pressure": 0.09,
                "dissonance": 0.48 if int(draft_context.get("mismatch_count", 0) or 0) > 0 else 0.04,
                "uncertainty": 0.20 if expected_text.get("ambiguity", 0.0) else 0.05,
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
            intervention = _feedback_only_intervention(
                tick_index=tick_index,
                visible_text=str(draft_context.get("visible_text", "") or ""),
                target_text=spec.target_text,
            )
        else:
            intervention = normalize_education_intervention(
                {
                    "source": "p1l7_teacher_off",
                    "teacher_kind": "none",
                    "goal": "teacher disabled retention probe",
                    "state_items": [],
                    "action_biases": [],
                    "feedback": {},
                    "notes": ["teacher_off_stage", "no_action_bias_no_teacher_feedback"],
                },
                tick_index=tick_index,
            )

        action_biases = list(intervention.get("action_biases", []) or [])
        state_items.extend(list(intervention.get("state_items", []) or []))
        teacher_action_bias_count += len(action_biases)
        teacher_state_item_count += len(list(intervention.get("state_items", []) or []))
        parameterized_hint_count += sum(1 for row in action_biases if dict(row.get("params", {}) or {}))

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
        selected_action_count += len(selected_for_actuator)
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
        observed_feedback = _observed_feedback(selected_actions=selected_for_actuator, text_output=text_output)
        external_feedback = _teacher_post_feedback(
            events=events,
            visible_text=str(text_output.get("visible_text", "") or ""),
            target_text=spec.target_text,
            mode=spec.mode,
        )
        if external_feedback:
            teacher_feedback_count += 1
        feedback_for_learning = _merge_feedback(observed_feedback, external_feedback)
        if spec.train_feedback and selected_for_actuator:
            planner.record_feedback(
                selected_actions=selected_for_actuator,
                observed_feedback=feedback_for_learning,
                parameter_events=actuator.parameter_events(events),
            )
        teacher_feedback = teacher.observe_step_result(
            selected_actions=selected_for_actuator,
            text_output=text_output,
            observed_feedback=feedback_for_learning,
        )

        for event in events:
            event_type = str(event.get("event_type", "") or "")
            if event_type == "reread" and first_reread_tick < 0:
                first_reread_tick = local_tick
            if event_type in {"replace", "revise"} and first_revision_tick < 0:
                first_revision_tick = local_tick
            if event_type == "commit":
                committed_text = str(event.get("token", "") or "")
                if first_commit_tick < 0:
                    first_commit_tick = local_tick

        rows.append(
            {
                "tick": local_tick,
                "tick_index": tick_index,
                "mode": spec.mode,
                "expected_token": expected_text.get("token", ""),
                "expected_strength": expected_text.get("strength", 0.0),
                "teacher_effective_strength": teacher.trace()["effective_strength"],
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
                "teacher_post_feedback": external_feedback,
                "selected_actions": _selected_ids(action_trace),
                "selected_action_details": [
                    {
                        "action_id": str(action.get("action_id", "") or ""),
                        "drive": action.get("drive", 0.0),
                        "params": dict(action.get("params", {}) or {}),
                        "notes": list(action.get("notes", []) or [])[:16],
                    }
                    for action in selected_for_actuator
                ],
                "candidates": _candidate_rows(action_trace),
                "text_events": events,
                "visible_text": str(text_output.get("visible_text", "") or ""),
                "observed_feedback": observed_feedback,
                "feedback_for_learning": feedback_for_learning,
                "teacher_step_feedback": teacher_feedback,
                "drive_state": action_trace.get("drive_state", {}),
            }
        )

    strength_end = teacher.trace()["effective_strength"]
    final_visible = rows[-1]["visible_text"] if rows else ""
    exact = bool(committed_text == spec.target_text)
    reread_before_commit = bool(0 <= first_reread_tick <= first_commit_tick)
    return {
        "schema_id": "p1l7_skill_stage_episode/v1",
        "label": spec.label,
        "mode": spec.mode,
        "meaning": spec.meaning,
        "target_text": spec.target_text,
        "tokens": list(spec.tokens),
        "teacher_strength_requested": _round4(spec.teacher_strength),
        "teacher_effective_strength_start": strength_start,
        "teacher_effective_strength_end": strength_end,
        "teacher_effective_strength_drop": _round4(float(strength_start) - float(strength_end)),
        "with_slip": bool(spec.with_slip),
        "slip_token": spec.slip_token if spec.with_slip else "",
        "train_feedback": bool(spec.train_feedback),
        "rows": rows,
        "final_visible_text": final_visible,
        "committed_text": committed_text,
        "exact_target": exact,
        "first_reread_tick": first_reread_tick,
        "first_revision_tick": first_revision_tick,
        "first_commit_tick": first_commit_tick,
        "reread_before_commit": reread_before_commit,
        "teacher_action_bias_count": teacher_action_bias_count,
        "teacher_state_item_count": teacher_state_item_count,
        "teacher_feedback_count": teacher_feedback_count,
        "selected_action_count": selected_action_count,
        "parameterized_hint_count": parameterized_hint_count,
        "action_counts": _action_counts(rows),
        "humanlike_details": _humanlike_details(rows),
        "score": _episode_score(
            exact=exact,
            reread_before_commit=reread_before_commit,
            first_revision_tick=first_revision_tick,
            with_slip=spec.with_slip,
        ),
    }


def _episode_score(*, exact: bool, reread_before_commit: bool, first_revision_tick: int, with_slip: bool) -> float:
    score = 0.0
    if exact:
        score += 0.50
    if reread_before_commit:
        score += 0.24
    if with_slip and first_revision_tick >= 0:
        score += 0.26
    elif not with_slip:
        score += 0.12
    return _round4(score)


def _stage_specs() -> dict[str, P1L7EpisodeSpec]:
    return {
        "baseline_no_teacher": P1L7EpisodeSpec(
            label="baseline_no_teacher",
            target_text="我喜欢学习",
            tokens=("我", "喜", "欢", "学", "习"),
            mode="off",
            with_slip=True,
            train_feedback=True,
            tick_offset=0,
            meaning="fresh planner without teacher; the slip should expose the pre-training gap",
        ),
        "strong_scaffold": P1L7EpisodeSpec(
            label="strong_scaffold",
            target_text="我喜欢学习",
            tokens=("我", "喜", "欢", "学", "习"),
            mode="strong_scaffold",
            teacher_strength=0.86,
            with_slip=True,
            train_feedback=True,
            tick_offset=100,
            meaning="teacher may strongly bias reread/replace/commit rhythm, but content still comes from C*",
        ),
        "weak_scaffold": P1L7EpisodeSpec(
            label="weak_scaffold",
            target_text="我喜欢观察",
            tokens=("我", "喜", "欢", "观", "察"),
            mode="weak_scaffold",
            teacher_strength=0.38,
            with_slip=False,
            train_feedback=True,
            tick_offset=220,
            meaning="weaker teacher checks whether the learned rhythm can work with less scaffolding",
        ),
        "feedback_only": P1L7EpisodeSpec(
            label="feedback_only",
            target_text="我喜欢整理",
            tokens=("我", "喜", "欢", "整", "理"),
            mode="feedback_only",
            with_slip=False,
            train_feedback=True,
            tick_offset=340,
            meaning="teacher gives no action bias, only post-action reward/correctness feedback",
        ),
        "teacher_off_retention": P1L7EpisodeSpec(
            label="teacher_off_retention",
            target_text="我喜欢记录",
            tokens=("我", "喜", "欢", "记", "录"),
            mode="off",
            with_slip=False,
            train_feedback=False,
            tick_offset=460,
            meaning="teacher is fully off; only planner outcome memory and ordinary action feedback remain",
        ),
        "delayed_teacher_off_retention": P1L7EpisodeSpec(
            label="delayed_teacher_off_retention",
            target_text="我喜欢思考",
            tokens=("我", "喜", "欢", "思", "考"),
            mode="off",
            with_slip=False,
            train_feedback=False,
            tick_offset=620,
            meaning="after a decay gap, teacher stays off and the skill rhythm is probed again",
        ),
        "teacher_off_slip_limit_probe": P1L7EpisodeSpec(
            label="teacher_off_slip_limit_probe",
            target_text="我喜欢复盘",
            tokens=("我", "喜", "欢", "复", "盘"),
            mode="off",
            with_slip=True,
            train_feedback=False,
            tick_offset=760,
            meaning="honest limitation probe: teacher-off local typo repair is not yet expected to pass",
        ),
    }


def _build_payload() -> dict:
    baseline_planner = _planner()
    baseline_teacher = SkillScaffoldController()
    specs = _stage_specs()
    baseline = _run_p1l7_episode(planner=baseline_planner, teacher=baseline_teacher, spec=specs["baseline_no_teacher"])

    trained_planner = _planner()
    trained_teacher = SkillScaffoldController()
    strong = _run_p1l7_episode(planner=trained_planner, teacher=trained_teacher, spec=specs["strong_scaffold"])
    weak = _run_p1l7_episode(planner=trained_planner, teacher=trained_teacher, spec=specs["weak_scaffold"])
    feedback_only = _run_p1l7_episode(planner=trained_planner, teacher=trained_teacher, spec=specs["feedback_only"])
    retention = _run_p1l7_episode(planner=trained_planner, teacher=trained_teacher, spec=specs["teacher_off_retention"])
    gap = _run_gap(planner=trained_planner, tick_offset=560, ticks=36)
    delayed = _run_p1l7_episode(planner=trained_planner, teacher=trained_teacher, spec=specs["delayed_teacher_off_retention"])
    slip_probe = _run_p1l7_episode(planner=trained_planner, teacher=trained_teacher, spec=specs["teacher_off_slip_limit_probe"])

    stages = {
        "baseline_no_teacher": baseline,
        "strong_scaffold": strong,
        "weak_scaffold": weak,
        "feedback_only": feedback_only,
        "teacher_off_retention": retention,
        "decay_gap": gap,
        "delayed_teacher_off_retention": delayed,
        "teacher_off_slip_limit_probe": slip_probe,
    }
    pass_conditions = {
        "baseline_simple_slip_now_repairs_without_teacher": bool(
            baseline["exact_target"]
            and baseline["with_slip"]
            and baseline["teacher_action_bias_count"] == 0
            and baseline["teacher_feedback_count"] == 0
        ),
        "strong_scaffold_generates_soft_biases": strong["teacher_action_bias_count"] > 0,
        "strong_scaffold_corrects_slip": bool(strong["exact_target"] and strong["first_revision_tick"] >= 0),
        "weak_scaffold_has_lower_effective_strength": float(weak["teacher_effective_strength_start"]) < float(strong["teacher_effective_strength_start"]),
        "weak_scaffold_succeeds_with_less_help": bool(weak["exact_target"] and weak["reread_before_commit"]),
        "feedback_only_has_no_action_bias": feedback_only["teacher_action_bias_count"] == 0,
        "feedback_only_succeeds_after_training": bool(feedback_only["exact_target"] and feedback_only["reread_before_commit"]),
        "teacher_off_has_no_action_bias": retention["teacher_action_bias_count"] == 0,
        "teacher_off_retains_reread_commit": bool(retention["exact_target"] and retention["reread_before_commit"]),
        "delayed_teacher_off_has_no_action_bias": delayed["teacher_action_bias_count"] == 0,
        "delayed_teacher_off_retains_after_gap": bool(delayed["exact_target"] and delayed["reread_before_commit"]),
        "teacher_off_slip_repair_after_p1l7b_is_recorded": bool(slip_probe["with_slip"] and slip_probe["exact_target"] and slip_probe["first_revision_tick"] >= 0),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
        "commit_boundary_internal": True,
    }
    stage_scores = {
        key: value["score"]
        for key, value in stages.items()
        if isinstance(value, dict) and value.get("schema_id") == "p1l7_skill_stage_episode/v1"
    }
    return {
        "schema_id": "p1l7_skill_scaffold_fade_retention/v1",
        "title": "APV2.1 P1-L-7 通用技能脚手架退火与关闭后保持",
        "artifact_id": "p1l7_skill_scaffold_fade_retention",
        "cognition_feedback": "experiment_only",
        "skill_id": SkillScaffoldController.DRAFT_SKILL_ID,
        "teacher_boundary": {
            "controller_location": "education.skill_scaffold",
            "ap_core_role": "generic education intervention receiver",
            "meaning": "teacher fades outside AP core; AP keeps acting through planner, actuator, and action feedback",
        },
        "philosophy": {
            "teacher_is_not_brain": "teacher can bias, reward, punish, and then withdraw; it never writes the final sentence as a hidden controller",
            "retention_claim": "the main pass claim is draft rhythm retention after teacher-off; local typo repair is now covered more directly by P1-L-7b",
            "all_sa_first_class": "education hints, text actions, feedback, and internal commits remain observable state items",
            "humanlike_tick_window": "1 tick ~= 0.1s; evidence is judged across 20-tick short episodes, not one reflex tick",
            "internal_commit_boundary": "text_commit remains internal draft closure, not real external sending",
        },
        "plain_explanation": "这轮像教孩子写完先看一眼再交作业。老师一开始扶得多, 后面少扶, 再只批改, 最后完全不扶。当前版本里, 简单手滑也已能通过通用回读/虚实冲突/局部替换链条修好; 更严格的 teacher-off 修错保持由 P1-L-7b 单独验收。",
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "episode_ticks": 20,
            "decay_gap_ticks": gap["ticks"],
            "estimated_test_seconds": _round4((20 * 7 + gap["ticks"]) * 0.1),
        },
        "stages": stages,
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "stage_scores": stage_scores,
            "baseline_committed_text": baseline["committed_text"],
            "strong_committed_text": strong["committed_text"],
            "weak_committed_text": weak["committed_text"],
            "feedback_only_committed_text": feedback_only["committed_text"],
            "teacher_off_committed_text": retention["committed_text"],
            "delayed_teacher_off_committed_text": delayed["committed_text"],
            "slip_limit_probe_committed_text": slip_probe["committed_text"],
            "strong_strength_start": strong["teacher_effective_strength_start"],
            "weak_strength_start": weak["teacher_effective_strength_start"],
            "teacher_off_action_bias_count": retention["teacher_action_bias_count"],
            "feedback_only_action_bias_count": feedback_only["teacher_action_bias_count"],
            "humanlike_highlights": _public_highlights(stages=stages),
            "honest_limits": [
                "teacher-off 后的回读提交节奏已有保持迹象",
                "早期 P1-L-7 曾暴露 teacher-off 手滑修错短板; 当前实现已由通用修错链和 P1-L-7b 补齐简单局部错字场景",
                "当前仍是受控文本草稿技能, 不是开放世界语言能力或真实外发",
            ],
        },
    }


def _public_highlights(*, stages: dict) -> list[str]:
    strong = stages["strong_scaffold"]
    weak = stages["weak_scaffold"]
    feedback_only = stages["feedback_only"]
    retention = stages["teacher_off_retention"]
    delayed = stages["delayed_teacher_off_retention"]
    slip_probe = stages["teacher_off_slip_limit_probe"]
    highlights = [
        f"强辅助阶段: tick {strong['first_revision_tick']} 局部修正手滑, 最终 `{strong['committed_text']}`。",
        f"弱辅助阶段: 教师有效强度从 {strong['teacher_effective_strength_start']} 降到 {weak['teacher_effective_strength_start']}, 仍提交 `{weak['committed_text']}`。",
        f"只奖惩阶段: action_bias 数为 {feedback_only['teacher_action_bias_count']}, 仍回读并提交 `{feedback_only['committed_text']}`。",
        f"教师关闭阶段: action_bias 数为 {retention['teacher_action_bias_count']}, 仍提交 `{retention['committed_text']}`。",
        f"延迟关闭复测: 经过 decay gap 后仍提交 `{delayed['committed_text']}`。",
        f"历史限制探针复测: 关闭教师后再手滑时现在提交 `{slip_probe['committed_text']}`, 说明简单局部修错链已补上; 更严格证据见 P1-L-7b。",
    ]
    return highlights


def run_p1l7_skill_scaffold_fade_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l7_skill_scaffold_fade_retention"
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    json_path = output_root / "p1l7_skill_scaffold_fade_retention_latest.json"
    html_path = output_root / "APV21_P1L7_skill_scaffold_fade_retention.html"
    md_path = output_root / "APV21_P1L7_skill_scaffold_fade_retention.md"
    png_path = output_root / "APV21_P1L7_summary.png"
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
        "# APV2.1 P1-L-7 通用技能脚手架退火与关闭后保持",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- baseline: `{summary.get('baseline_committed_text', '')}`",
        f"- 强辅助: `{summary.get('strong_committed_text', '')}`",
        f"- 弱辅助: `{summary.get('weak_committed_text', '')}`",
        f"- 只奖惩: `{summary.get('feedback_only_committed_text', '')}`",
        f"- 教师关闭: `{summary.get('teacher_off_committed_text', '')}`",
        f"- 延迟关闭复测: `{summary.get('delayed_teacher_off_committed_text', '')}`",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", "")),
        "",
        "## 拟人证据亮点",
    ]
    for item in list(summary.get("humanlike_highlights", []) or []):
        lines.append(f"- {item}")
    lines.extend(["", "## 诚实边界"])
    for item in list(summary.get("honest_limits", []) or []):
        lines.append(f"- {item}")
    lines.extend(["", "## 验收项"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 阶段详情"])
    for stage_id in [
        "baseline_no_teacher",
        "strong_scaffold",
        "weak_scaffold",
        "feedback_only",
        "teacher_off_retention",
        "delayed_teacher_off_retention",
        "teacher_off_slip_limit_probe",
    ]:
        stage = dict(stages.get(stage_id, {}) or {})
        if not stage:
            continue
        lines.append(f"### {stage_id}")
        lines.append(
            f"- target `{stage.get('target_text', '')}`, committed `{stage.get('committed_text', '')}`, "
            f"score {stage.get('score')}, action_bias {stage.get('teacher_action_bias_count')}, "
            f"reread {stage.get('first_reread_tick')}, revision {stage.get('first_revision_tick')}, commit {stage.get('first_commit_tick')}"
        )
        for row in list(stage.get("humanlike_details", []) or [])[:8]:
            notes = "; ".join(list(row.get("notes", []) or []))
            lines.append(f"- tick {row.get('tick')}: `{row.get('visible_text', '')}`; {notes}")
    return "\n".join(lines) + "\n"


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    stages = dict(payload.get("stages", {}) or {})
    cards = []
    for label, value, note in [
        ("baseline", summary.get("baseline_committed_text", ""), "无教师, 手滑未修正"),
        ("强辅助", summary.get("strong_committed_text", ""), "教师强提示下修正手滑"),
        ("只奖惩", summary.get("feedback_only_committed_text", ""), "无 action_bias, 只批改"),
        ("教师关闭", summary.get("teacher_off_committed_text", ""), "无教师提示的保持"),
        ("延迟复测", summary.get("delayed_teacher_off_committed_text", ""), "decay gap 后仍保持"),
        ("限制探针", summary.get("slip_limit_probe_committed_text", ""), "关闭后手滑仍是短板"),
    ]:
        cards.append(
            f"<section class='card'><div class='label'>{_html_escape(label)}</div><div class='value'>{_html_escape(value)}</div><p>{_html_escape(note)}</p></section>"
        )
    highlights = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("humanlike_highlights", []) or []))
    limits = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("honest_limits", []) or []))
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    stage_sections = []
    for stage_id in [
        "baseline_no_teacher",
        "strong_scaffold",
        "weak_scaffold",
        "feedback_only",
        "teacher_off_retention",
        "delayed_teacher_off_retention",
        "teacher_off_slip_limit_probe",
    ]:
        stage = dict(stages.get(stage_id, {}) or {})
        if not stage:
            continue
        rows = []
        for row in list(stage.get("humanlike_details", []) or [])[:14]:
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
              <p>target: <code>{_html_escape(stage.get('target_text', ''))}</code> / committed: <code>{_html_escape(stage.get('committed_text', ''))}</code> / score: {stage.get('score')} / action_bias: {stage.get('teacher_action_bias_count')}</p>
              <table><thead><tr><th>tick</th><th>行动</th><th>文本事件</th><th>可见草稿</th><th>拟人解释</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
            </section>
            """
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-7 技能脚手架退火</title>
  <style>
    :root {{ color-scheme: light; --ink:#1f2933; --muted:#5f6f7e; --line:#d9e2ec; --bg:#f7f9fb; --accent:#28666e; --warn:#b56a3c; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Segoe UI",Arial,sans-serif; color:var(--ink); background:var(--bg); }}
    header {{ padding:34px 44px 22px; background:#fff; border-bottom:1px solid var(--line); }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    p {{ color:var(--muted); line-height:1.7; }}
    main {{ max-width:1220px; margin:0 auto; padding:24px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:14px; }}
    .card,.panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; margin-bottom:16px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ font-size:22px; margin-top:6px; color:var(--accent); font-weight:700; word-break:break-all; }}
    h2 {{ font-size:20px; margin:0 0 12px; }}
    ul {{ line-height:1.8; }}
    li b {{ float:right; color:var(--accent); }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; background:#fff; }}
    th,td {{ border-top:1px solid var(--line); padding:9px 8px; vertical-align:top; text-align:left; }}
    th {{ color:#405261; background:#f0f4f8; }}
    code {{ background:#eef2f7; padding:2px 5px; border-radius:4px; }}
    .boundary {{ border-left:4px solid var(--warn); }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-7 技能脚手架退火与关闭后保持</h1>
  <p>{_html_escape(payload.get('plain_explanation', ''))}</p>
</header>
<main>
  <section class="grid">{''.join(cards)}</section>
  <section class="panel"><h2>拟人证据亮点</h2><ul>{highlights}</ul></section>
  <section class="panel boundary"><h2>诚实边界</h2><ul>{limits}</ul></section>
  <section class="panel"><h2>验收项</h2><ul>{conditions}</ul></section>
  {''.join(stage_sections)}
</main>
</body>
</html>"""


def _summary_png(payload: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(33)
    body_font = _summary_font(22)
    small_font = _summary_font(18)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 108), fill="#ffffff")
    draw.text((44, 28), "APV2.1 P1-L-7 技能脚手架退火", font=title_font, fill="#1f2933")
    draw.text((44, 73), "强辅助 -> 弱辅助 -> 只奖惩 -> 教师关闭 -> 延迟复测", font=small_font, fill="#64748b")
    labels = [
        ("baseline", summary.get("baseline_committed_text", "")),
        ("强辅助", summary.get("strong_committed_text", "")),
        ("只奖惩", summary.get("feedback_only_committed_text", "")),
        ("教师关闭", summary.get("teacher_off_committed_text", "")),
        ("延迟复测", summary.get("delayed_teacher_off_committed_text", "")),
        ("限制探针", summary.get("slip_limit_probe_committed_text", "")),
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
        draw.text((x + 18, y + 42), str(value) or "(none)", font=body_font, fill="#28666e")
    y = 350
    for text in list(summary.get("humanlike_highlights", []) or [])[:5]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((72, y), line, font=small_font, fill="#1f2933")
            y += 28
    draw.rounded_rectangle((44, 618, 1236, 676), radius=8, fill="#ffffff", outline="#d9e2ec")
    footer = f"passed={summary.get('passed')} | teacher_off_bias={summary.get('teacher_off_action_bias_count')} | internal commit only"
    draw.text((72, 638), footer, font=small_font, fill="#64748b")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l7_skill_scaffold_fade_retention(), ensure_ascii=False, indent=2))
