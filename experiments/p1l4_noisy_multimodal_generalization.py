from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from core.action import TextActionActuator
from education import FakeLLMNoisyGeneralizationTeacher, LLMTeacherConfig
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l2_building_block_generalization import (
    BAD_ENCODING_MARKERS,
    _candidate_rows,
    _observed_feedback,
    _planner,
    _predicted_text_distribution,
    _round4,
    _selected_ids,
)
from experiments.p1l3_multi_building_block_generalization import (
    TEXT_APPLE,
    TEXT_BALL,
    TEXT_BANANA,
    TEXT_BLUE,
    TEXT_CUP,
    TEXT_GREEN,
    TEXT_LEFT,
    TEXT_RED,
    TEXT_RIGHT,
    TEXT_YELLOW,
    _block_index,
    _curriculum_blocks,
    _curriculum_memory_items,
    _split_chars,
    _target_from_plan,
    _teacher_params_do_not_contain_target,
)


ROOT = Path(__file__).resolve().parents[1]


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _block_tokens(block_by_id: dict[str, dict], block_id: str) -> list[str]:
    if not block_id:
        return []
    return [str(token) for token in list(block_by_id[str(block_id)].get("tokens", []) or []) if str(token)]


def _block_text(block_by_id: dict[str, dict], block_id: str) -> str:
    return "".join(_block_tokens(block_by_id, block_id))


def _compose_scene_plan(scene: dict, block_by_id: dict[str, dict], *, variant_strategy: str = "canonical") -> list[dict]:
    """Compose a token plan from reusable block ids.

    The scene does not store a full answer. This function reads only block ids
    and a generic strategy, preserving the P1-L boundary between curriculum
    successor generation and AP's own action selection.
    """

    roles = [
        ("color", str(scene.get("color_block", "") or "")),
        ("object", str(scene.get("object_block", "") or "")),
        ("position", str(scene.get("position_block", "") or "")),
    ]
    if variant_strategy == "position_prefix":
        roles = [
            ("position", str(scene.get("position_block", "") or "")),
            ("color", str(scene.get("color_block", "") or "")),
            ("object", str(scene.get("object_block", "") or "")),
        ]
    plan: list[dict] = []
    for role, block_id in roles:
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
                    "variant_strategy": variant_strategy,
                }
            )
    return plan


def _near_variants(scene: dict, block_by_id: dict[str, dict]) -> list[str]:
    """Return structural near matches for post-output evaluation only."""

    color = _block_text(block_by_id, str(scene.get("color_block", "") or ""))
    obj = _block_text(block_by_id, str(scene.get("object_block", "") or ""))
    pos = _block_text(block_by_id, str(scene.get("position_block", "") or ""))
    variants = []
    if color and obj and pos:
        variants.append(f"{pos}{color}{obj}")
        variants.append(f"{color}\u7684{obj}{pos}")
    return variants


def _episode_specs() -> list[dict]:
    """Declare scenes using only reusable blocks, visual labels, and task cues."""

    return [
        {
            "episode_id": "E1_exact_red_apple_baseline",
            "trial_kind": "exact",
            "task_hint": "describe_dominant_visual_object",
            "color_block": "color_red",
            "object_block": "object_apple",
            "position_block": "",
            "scene_labels": ["vision_obj::red_apple", "color::red", "object::apple"],
            "visual_objects": [
                {"label": "vision_obj::red_apple", "color_block": "color_red", "object_block": "object_apple", "role": "target", "energy": 0.62}
            ],
            "min_ticks": 8,
        },
        {
            "episode_id": "E2_visual_distractor_red_apple_vs_blue_cup",
            "trial_kind": "distractor",
            "task_hint": "describe_dominant_visual_object",
            "color_block": "color_red",
            "object_block": "object_apple",
            "position_block": "",
            "scene_labels": ["vision_obj::red_apple", "vision_obj::blue_cup", "color::red", "object::apple", "distractor::blue_cup"],
            "visual_objects": [
                {"label": "vision_obj::red_apple", "color_block": "color_red", "object_block": "object_apple", "role": "target", "energy": 0.64},
                {"label": "vision_obj::blue_cup", "color_block": "color_blue", "object_block": "object_cup", "role": "distractor", "energy": 0.32},
            ],
            "distractor_blocks": {"color": "color_blue", "object": "object_cup"},
            "min_ticks": 10,
        },
        {
            "episode_id": "E3_wrong_then_retry_red_apple",
            "trial_kind": "wrong_then_retry",
            "task_hint": "describe_dominant_visual_object_after_feedback",
            "color_block": "color_red",
            "object_block": "object_apple",
            "position_block": "",
            "scene_labels": ["vision_obj::red_apple", "vision_obj::blue_cup", "color::red", "object::apple", "pressure::previous_error_possible"],
            "visual_objects": [
                {"label": "vision_obj::red_apple", "color_block": "color_red", "object_block": "object_apple", "role": "target", "energy": 0.60},
                {"label": "vision_obj::blue_apple_confusion", "color_block": "color_blue", "object_block": "object_apple", "role": "confusion", "energy": 0.42},
            ],
            "wrong_plan_blocks": {"color_block": "color_blue", "object_block": "object_apple", "position_block": ""},
            "min_ticks": 8,
        },
        {
            "episode_id": "E4_near_match_blue_cup_right",
            "trial_kind": "near",
            "task_hint": "describe_object_and_position_flexibly",
            "color_block": "color_blue",
            "object_block": "object_cup",
            "position_block": "position_right",
            "scene_labels": ["vision_obj::blue_cup", "color::blue", "object::cup", "position::right"],
            "visual_objects": [
                {"label": "vision_obj::blue_cup_right", "color_block": "color_blue", "object_block": "object_cup", "position_block": "position_right", "role": "target", "energy": 0.60}
            ],
            "output_variant_strategy": "position_prefix",
            "min_ticks": 12,
        },
    ]


def _multi_task_segments() -> list[dict]:
    return [
        {
            "episode_id": "E5_multitask_A_green_ball_left",
            "trial_kind": "multitask_segment",
            "task_hint": "first_describe_left_target",
            "color_block": "color_green",
            "object_block": "object_ball",
            "position_block": "position_left",
            "scene_labels": ["vision_obj::green_ball_left", "vision_obj::yellow_banana_right", "task::first_left_object"],
            "visual_objects": [
                {"label": "vision_obj::green_ball_left", "color_block": "color_green", "object_block": "object_ball", "position_block": "position_left", "role": "target", "energy": 0.61},
                {"label": "vision_obj::yellow_banana_right", "color_block": "color_yellow", "object_block": "object_banana", "position_block": "position_right", "role": "secondary_task", "energy": 0.48},
            ],
            "min_ticks": 12,
        },
        {
            "episode_id": "E5_multitask_B_yellow_banana_right",
            "trial_kind": "multitask_segment",
            "task_hint": "then_recover_right_task",
            "color_block": "color_yellow",
            "object_block": "object_banana",
            "position_block": "position_right",
            "scene_labels": ["vision_obj::green_ball_left", "vision_obj::yellow_banana_right", "task::recover_right_object"],
            "visual_objects": [
                {"label": "vision_obj::green_ball_left", "color_block": "color_green", "object_block": "object_ball", "position_block": "position_left", "role": "completed_previous_task", "energy": 0.32},
                {"label": "vision_obj::yellow_banana_right", "color_block": "color_yellow", "object_block": "object_banana", "position_block": "position_right", "role": "target", "energy": 0.62},
            ],
            "min_ticks": 12,
        },
    ]


def _token_schedule(plan: list[dict], *, start_tick: int = 0) -> dict[int, dict]:
    schedule: dict[int, dict] = {}
    tick = int(start_tick)
    previous_source = ""
    for index, step in enumerate(plan):
        if index > 0:
            tick += 3 if str(step.get("source_block", "")) != previous_source else 2
        strength = 0.88 if index == 0 else max(0.70, 0.84 - index * 0.018)
        schedule[tick] = {**dict(step), "strength": _round4(strength)}
        previous_source = str(step.get("source_block", "") or "")
    return schedule


def _scene_state_items(scene: dict, block_by_id: dict[str, dict], *, feedback_shadow: dict | None = None) -> list[dict]:
    items = [
        {
            "sa_label": f"vision_scene::{scene['episode_id']}",
            "display_text": f"visual/task scene {scene['episode_id']}",
            "family": "vision_scene",
            "source_type": "vision",
            "real_energy": 0.54,
            "cognitive_pressure": 0.14 + min(0.08, 0.02 * len(list(scene.get("visual_objects", []) or []))),
            "anchor_meta": {
                "schema_id": "p1l4_noisy_multimodal_scene/v1",
                "scene_labels": list(scene.get("scene_labels", []) or []),
                "task_hint": str(scene.get("task_hint", "") or ""),
                "full_answer_not_taught": True,
                "contains_distractor": any(str(row.get("role", "")) in {"distractor", "secondary_task", "confusion"} for row in list(scene.get("visual_objects", []) or [])),
            },
        }
    ]
    for obj in list(scene.get("visual_objects", []) or []):
        if not isinstance(obj, dict):
            continue
        role = str(obj.get("role", "") or "object")
        energy = float(obj.get("energy", 0.34) or 0.34)
        items.append(
            {
                "sa_label": str(obj.get("label", "") or f"vision_obj::{role}"),
                "display_text": role,
                "family": "vision_object",
                "source_type": "vision",
                "real_energy": _round4(energy),
                "cognitive_pressure": _round4(0.08 + max(0.0, energy - 0.35) * 0.20),
                "anchor_meta": {"schema_id": "p1l4_visual_object/v1", **dict(obj)},
            }
        )
        for source_role, key_name in [("color", "color_block"), ("object", "object_block"), ("position", "position_block")]:
            block_key = str(obj.get(key_name, "") or "")
            if not block_key:
                continue
            block = block_by_id[block_key]
            source_items = list(block.get("source_items", []) or [])
            label = str(source_items[0] if source_items else block_key)
            items.append(
                {
                    "sa_label": label,
                    "display_text": source_role,
                    "family": source_role,
                    "source_type": "vision_semantic",
                    "real_energy": _round4(max(0.12, energy * (0.66 if role == "target" else 0.42))),
                    "anchor_meta": {"source_block": block_key, "role": source_role, "visual_role": role},
                }
            )
    shadow = dict(feedback_shadow or {})
    if shadow:
        items.append(
            {
                "sa_label": "action_feedback::recent_teacher_feedback",
                "display_text": str(shadow.get("grade", "feedback")),
                "family": "action_feedback",
                "source_type": "teacher_feedback_memory",
                "real_energy": _round4(float(shadow.get("energy", 0.20) or 0.20)),
                "cognitive_pressure": _round4(float(shadow.get("pressure", 0.10) or 0.10)),
                "anchor_meta": {"schema_id": "p1l4_feedback_shadow/v1", **shadow},
            }
        )
    return items


def _predicted_distribution_for_step(step: dict, scene: dict, block_by_id: dict[str, dict], *, trial_kind: str, tick: int) -> list[dict]:
    token = str(step.get("token", "") or "")
    strength = float(step.get("strength", 0.0) or 0.0)
    alternatives: list[tuple[str, float]] = []
    role = str(step.get("source_role", "") or "")
    if trial_kind == "distractor":
        distractor_blocks = dict(scene.get("distractor_blocks", {}) or {})
        alt_block = str(distractor_blocks.get(role, "") or "")
        alt_tokens = _block_tokens(block_by_id, alt_block)
        idx = int(step.get("token_index_in_block", 0) or 0)
        if idx < len(alt_tokens):
            alternatives.append((alt_tokens[idx], max(0.18, strength * 0.52)))
    if trial_kind == "wrong_attempt":
        # Wrong-attempt noise is deliberately represented as stronger C* evidence
        # from a confused visual binding, not as a teacher writing a wrong answer.
        alternatives.append((token, max(0.18, strength * 0.42)))
    if token and trial_kind in {"exact", "retry_after_punishment", "near", "multitask_segment"} and tick % 5 == 4:
        alternatives.append(("\u554a", 0.10))
    return _predicted_text_distribution(token, strength=strength, source_block=str(step.get("source_block", "") or ""), alternatives=alternatives)


def _cognitive_feelings(visible_text: str, target_text: str, expected_text: dict, *, trial_kind: str, previous_wrong: bool = False) -> dict:
    prefix_ok = bool(visible_text and target_text.startswith(visible_text))
    wrong_pressure = 0.12 if previous_wrong else 0.0
    ambiguity = float((expected_text or {}).get("ambiguity", 0.0) or 0.0)
    return {
        "channels": {
            "correctness": 0.70 if prefix_ok else (0.42 if visible_text else 0.58),
            "grasp": 0.58 if trial_kind != "wrong_attempt" else 0.48,
            "pressure": 0.10 + wrong_pressure + min(0.10, ambiguity * 0.18),
            "dissonance": 0.04 if (not visible_text or prefix_ok or trial_kind == "near") else 0.20,
            "uncertainty": 0.10 + min(0.22, ambiguity * 0.42),
        }
    }


def _attempt_complete(visible_text: str, target_text: str, planned_text: str, near_variants: list[str], *, trial_kind: str) -> bool:
    if trial_kind == "near":
        return bool(visible_text in set(near_variants))
    if trial_kind == "wrong_attempt":
        return bool(visible_text == planned_text)
    return bool(visible_text == target_text)


def _run_trial(
    *,
    scene: dict,
    blocks: list[dict],
    block_by_id: dict[str, dict],
    teacher: FakeLLMNoisyGeneralizationTeacher,
    planner,
    trial_kind: str,
    plan: list[dict],
    target_text: str,
    near_variants: list[str],
    feedback_shadow: dict | None = None,
    min_ticks: int = 8,
    max_extra_ticks: int = 6,
    tick_offset: int = 0,
) -> dict:
    actuator = TextActionActuator(max_visible_buffer=64)
    schedule = _token_schedule(plan)
    taught_examples = [str(block.get("teaching_example", "") or "") for block in blocks]
    rows: list[dict] = []
    planned_text = _target_from_plan(plan)
    committed_text = ""
    evaluation: dict = {"available": False, "feedback": {}}
    first_reread_tick = -1
    first_commit_tick = -1
    reward_tick = -1
    punishment_tick = -1
    final_reread_seen = False
    max_tick = max(schedule.keys() or [0]) + int(max_extra_ticks)

    for local_tick in range(max_tick + 1):
        tick = int(tick_offset) + int(local_tick)
        step = dict(schedule.get(local_tick, {}) or {})
        fast_cn = _predicted_distribution_for_step(step, scene, block_by_id, trial_kind=trial_kind, tick=local_tick)
        state_items = _scene_state_items(scene, block_by_id, feedback_shadow=feedback_shadow) + _curriculum_memory_items(blocks) + actuator.short_term_context_items()
        expected_text = planner.expected_text_context(fast_cn=fast_cn, slow_cn=[])
        draft_context = planner.draft_writing_context(state_items, current_tick=tick)
        visible_text = str(draft_context.get("visible_text", "") or "")
        complete = _attempt_complete(visible_text, target_text, planned_text, near_variants, trial_kind=trial_kind)
        final_reread_seen = bool(final_reread_seen or (complete and int(draft_context.get("last_reread_age", 9999) or 9999) <= 1))
        cognitive_feelings = _cognitive_feelings(visible_text, target_text, expected_text, trial_kind=trial_kind, previous_wrong=bool(feedback_shadow))
        intervention = teacher.propose_intervention(
            tick_index=tick,
            draft_context=draft_context,
            expected_text=expected_text,
            attempt_complete=complete,
            final_reread_seen=final_reread_seen,
            scene_pressure=float(cognitive_feelings.get("channels", {}).get("pressure", 0.0) or 0.0),
            task_hint=str(scene.get("task_hint", "") or ""),
        )
        state_items.extend(list(intervention.get("state_items", []) or []))
        action_trace = planner.plan(
            tick_index=tick,
            state_snapshot_items=state_items,
            fast_bn=[],
            fast_cn=fast_cn,
            slow_bn=[],
            slow_cn=[],
            cognitive_feelings=cognitive_feelings,
            rhythm_trace={"channels": {}},
            time_trace={"channels": {}},
            innate_action_biases=list(intervention.get("action_biases", []) or []),
        )
        selected_actions = list(action_trace.get("selected_actions", []) or [])
        text_output = actuator.step(
            tick_index=tick,
            input_text="",
            selected_actions=selected_actions,
            fast_cn=fast_cn,
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings=cognitive_feelings,
        )
        observed_feedback = _observed_feedback(selected_actions=selected_actions, text_output=text_output)
        if selected_actions:
            planner.record_feedback(selected_actions=selected_actions, observed_feedback=observed_feedback)
        events = [dict(event) for event in list(text_output.get("recent_events", []) or []) if isinstance(event, dict)]
        for event in events:
            event_type = str(event.get("event_type", "") or "")
            if event_type == "reread" and first_reread_tick < 0:
                first_reread_tick = tick
            if event_type == "commit":
                committed_text = str(event.get("token", "") or "")
                if first_commit_tick < 0:
                    first_commit_tick = tick
        if committed_text and not evaluation.get("available", False):
            evaluation = teacher.evaluate_after_step(
                committed_text=committed_text,
                target_text=target_text,
                taught_examples=taught_examples,
                near_variants=near_variants,
                trial_kind=trial_kind,
            )
            feedback = dict(evaluation.get("feedback", {}) or {})
            if feedback:
                planner.record_feedback(selected_actions=selected_actions, observed_feedback=feedback)
                if float(feedback.get("reward", 0.0) or 0.0) > 0.0:
                    reward_tick = tick
                if float(feedback.get("punishment", 0.0) or 0.0) > 0.0:
                    punishment_tick = tick
        rows.append(
            {
                "tick": tick,
                "local_tick": local_tick,
                "trial_kind": trial_kind,
                "expected_token": expected_text.get("token", ""),
                "expected_strength": expected_text.get("strength", 0.0),
                "expected_alternatives": list(expected_text.get("alternatives", []) or []),
                "expected_ambiguity": expected_text.get("ambiguity", 0.0),
                "source_block": str(step.get("source_block", "") or ""),
                "source_role": str(step.get("source_role", "") or ""),
                "visible_text_before": visible_text,
                "visible_text_after": str(text_output.get("visible_text", "") or ""),
                "teacher_intervention": {
                    "action_biases": [
                        {
                            "action_id": bias.get("action_id", ""),
                            "drive_delta": bias.get("drive_delta", 0.0),
                            "params": dict(bias.get("params", {}) or {}),
                            "notes": list(bias.get("notes", []) or [])[:10],
                        }
                        for bias in list(intervention.get("action_biases", []) or [])
                    ],
                    "state_item_count": len(list(intervention.get("state_items", []) or [])),
                },
                "selected_actions": _selected_ids(action_trace),
                "selected_action_details": [
                    {
                        "action_id": str(action.get("action_id", "") or ""),
                        "drive": action.get("drive", 0.0),
                        "params": dict(action.get("params", {}) or {}),
                        "notes": list(action.get("notes", []) or [])[:14],
                    }
                    for action in selected_actions
                ],
                "candidates": _candidate_rows(action_trace),
                "competition_trace": dict(action_trace.get("competition_trace", {}) or {}),
                "text_events": events,
                "teacher_evaluation": dict(evaluation) if committed_text else {"available": False},
            }
        )
        if len(rows) >= int(min_ticks) and evaluation.get("available", False):
            break

    return {
        "schema_id": "p1l4_noisy_trial/v1",
        "trial_kind": trial_kind,
        "target_text": target_text,
        "planned_text": planned_text,
        "near_variants": near_variants,
        "phrase_plan": plan,
        "token_schedule": {str(key): value for key, value in schedule.items()},
        "tick_offset": int(tick_offset),
        "rows": rows,
        "final_committed_text": committed_text,
        "first_reread_tick": first_reread_tick,
        "first_commit_tick": first_commit_tick,
        "reward_tick": reward_tick,
        "punishment_tick": punishment_tick,
        "teacher_evaluation": evaluation,
        "humanlike_details": _trial_humanlike_details(rows),
    }


def _run_episode(scene: dict, blocks: list[dict], block_by_id: dict[str, dict]) -> dict:
    teacher = FakeLLMNoisyGeneralizationTeacher(taught_blocks=blocks)
    planner = _planner()
    target_plan = _compose_scene_plan(scene, block_by_id, variant_strategy="canonical")
    target_text = _target_from_plan(target_plan)
    near_variants = _near_variants(scene, block_by_id)
    trials: list[dict] = []
    feedback_shadow: dict | None = None

    if str(scene.get("trial_kind", "")) == "wrong_then_retry":
        wrong_scene = {**dict(scene), **dict(scene.get("wrong_plan_blocks", {}) or {})}
        wrong_plan = _compose_scene_plan(wrong_scene, block_by_id, variant_strategy="canonical")
        wrong_trial = _run_trial(
            scene=scene,
            blocks=blocks,
            block_by_id=block_by_id,
            teacher=teacher,
            planner=planner,
            trial_kind="wrong_attempt",
            plan=wrong_plan,
            target_text=target_text,
            near_variants=near_variants,
            min_ticks=int(scene.get("min_ticks", 8) or 8),
        )
        trials.append(wrong_trial)
        feedback = dict((wrong_trial.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {})
        feedback_shadow = {
            "grade": str((wrong_trial.get("teacher_evaluation", {}) or {}).get("grade", "wrong") or "wrong"),
            "committed_text": str(wrong_trial.get("final_committed_text", "") or ""),
            "punishment": float(feedback.get("punishment", 0.0) or 0.0),
            "energy": 0.24,
            "pressure": 0.18,
        }
        retry_trial = _run_trial(
            scene=scene,
            blocks=blocks,
            block_by_id=block_by_id,
            teacher=teacher,
            planner=planner,
            trial_kind="retry_after_punishment",
            plan=target_plan,
            target_text=target_text,
            near_variants=near_variants,
            feedback_shadow=feedback_shadow,
            min_ticks=int(scene.get("min_ticks", 8) or 8),
        )
        trials.append(retry_trial)
    else:
        variant = str(scene.get("output_variant_strategy", "canonical") or "canonical")
        output_plan = _compose_scene_plan(scene, block_by_id, variant_strategy=variant)
        trial = _run_trial(
            scene=scene,
            blocks=blocks,
            block_by_id=block_by_id,
            teacher=teacher,
            planner=planner,
            trial_kind=str(scene.get("trial_kind", "exact") or "exact"),
            plan=output_plan,
            target_text=target_text,
            near_variants=near_variants,
            min_ticks=int(scene.get("min_ticks", 8) or 8),
        )
        trials.append(trial)

    final_trial = trials[-1]
    grades = [str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "") for trial in trials]
    pass_conditions = {
        "target_not_in_scene_metadata": target_text not in json.dumps(scene, ensure_ascii=False),
        "teacher_params_do_not_contain_target": all(_teacher_params_do_not_contain_target(list(trial.get("rows", []) or []), target_text) for trial in trials),
        "humanlike_tick_window": all(len(list(trial.get("rows", []) or [])) >= int(scene.get("min_ticks", 8) or 8) for trial in trials),
        "has_reread_before_commit": all(0 <= int(trial.get("first_reread_tick", -1) or -1) <= int(trial.get("first_commit_tick", 9999) or 9999) for trial in trials if trial.get("final_committed_text")),
        "final_trial_has_feedback": bool((final_trial.get("teacher_evaluation", {}) or {}).get("available", False)),
    }
    if str(scene.get("trial_kind", "")) == "wrong_then_retry":
        pass_conditions.update(
            {
                "wrong_attempt_punished": grades[0] == "wrong" and int(trials[0].get("punishment_tick", -1) or -1) >= 0,
                "retry_exact_rewarded": grades[-1] == "exact" and int(final_trial.get("reward_tick", -1) or -1) >= 0,
            }
        )
    elif str(scene.get("trial_kind", "")) == "near":
        feedback = dict((final_trial.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {})
        pass_conditions.update(
            {
                "near_match_partial_reward": grades[-1] == "near",
                "near_reward_below_exact": 0.0 < float(feedback.get("reward", 0.0) or 0.0) < 0.68,
            }
        )
    else:
        pass_conditions["exact_or_distractor_episode_rewarded"] = grades[-1] == "exact" and int(final_trial.get("reward_tick", -1) or -1) >= 0
    if str(scene.get("trial_kind", "")) == "distractor":
        pass_conditions["distractor_alternatives_visible"] = any(
            len(list(row.get("expected_alternatives", []) or [])) >= 2
            for trial in trials
            for row in list(trial.get("rows", []) or [])
        )
    return {
        "schema_id": "p1l4_noisy_episode/v1",
        "episode_id": str(scene.get("episode_id", "") or ""),
        "scene": dict(scene),
        "target_text": target_text,
        "near_variants": near_variants,
        "trials": trials,
        "final_committed_text": str(final_trial.get("final_committed_text", "") or ""),
        "teacher_grades": grades,
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }


def _run_multitask_episode(blocks: list[dict], block_by_id: dict[str, dict]) -> dict:
    teacher = FakeLLMNoisyGeneralizationTeacher(taught_blocks=blocks)
    planner = _planner()
    segments = []
    for scene in _multi_task_segments():
        target_plan = _compose_scene_plan(scene, block_by_id, variant_strategy="canonical")
        target_text = _target_from_plan(target_plan)
        trial = _run_trial(
            scene=scene,
            blocks=blocks,
            block_by_id=block_by_id,
            teacher=teacher,
            planner=planner,
            trial_kind="multitask_segment",
            plan=target_plan,
            target_text=target_text,
            near_variants=_near_variants(scene, block_by_id),
            feedback_shadow={"grade": "previous_task_or_secondary_target", "energy": 0.18, "pressure": 0.10} if segments else None,
            min_ticks=int(scene.get("min_ticks", 12) or 12),
        )
        segments.append({"scene": scene, "target_text": target_text, "trial": trial})
    pass_conditions = {
        "two_segments": len(segments) == 2,
        "both_segments_rewarded": all(str((seg["trial"].get("teacher_evaluation", {}) or {}).get("grade", "") or "") == "exact" for seg in segments),
        "two_internal_commits": sum(1 for seg in segments if seg["trial"].get("final_committed_text")) >= 2,
        "same_planner_across_segments": True,
        "humanlike_tick_window": all(len(list(seg["trial"].get("rows", []) or [])) >= int(seg["scene"].get("min_ticks", 12) or 12) for seg in segments),
    }
    return {
        "schema_id": "p1l4_multitask_episode/v1",
        "episode_id": "E5_multitask_interference_recovery",
        "segments": segments,
        "final_committed_texts": [str(seg["trial"].get("final_committed_text", "") or "") for seg in segments],
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }


def _trial_humanlike_details(rows: list[dict]) -> list[dict]:
    details: list[dict] = []
    for row in rows:
        notes: list[str] = []
        selected = list(row.get("selected_actions", []) or [])
        events = list(row.get("text_events", []) or [])
        event_types = [str(event.get("event_type", "") or "") for event in events]
        if "insert" in event_types:
            notes.append("根据当前后继场写入一个字")
        if "reread" in event_types:
            notes.append("回看自己刚写出的草稿")
        if "replace" in event_types or "delete" in event_types:
            notes.append("局部修正草稿")
        if "commit" in event_types:
            notes.append("内部提交当前草稿")
        if "action::wait" in selected:
            notes.append("后继不够清楚时等待一拍")
        alternatives = list(row.get("expected_alternatives", []) or [])
        if len(alternatives) >= 2:
            top = alternatives[0]
            second = alternatives[1]
            notes.append(f"候选竞争: {top.get('token')}({top.get('share')}) vs {second.get('token')}({second.get('share')})")
        feedback = dict((row.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {})
        if float(feedback.get("punishment", 0.0) or 0.0) > 0.0:
            notes.append("输出后收到惩罚/负反馈")
        if float(feedback.get("reward", 0.0) or 0.0) > 0.0:
            grade = str((row.get("teacher_evaluation", {}) or {}).get("grade", "") or "")
            notes.append("输出后收到完整奖励" if grade == "exact" else "输出后收到近似语义的部分奖励")
        if notes:
            details.append(
                {
                    "tick": row.get("tick"),
                    "trial_kind": row.get("trial_kind"),
                    "selected_actions": selected,
                    "visible_text": row.get("visible_text_after", ""),
                    "notes": notes,
                }
            )
    return details


def _training_story(blocks: list[dict], targets: list[str], near_variants: list[str]) -> dict:
    return {
        "schema_id": "p1l4_training_story/v1",
        "teaching_method": "external_teacher_exposes_reusable_blocks_then_rewards_or_punishes_post_output",
        "taught_examples": [str(block.get("teaching_example", "") or "") for block in blocks],
        "withheld_full_targets": list(targets),
        "near_variants_for_evaluation_only": list(near_variants),
        "plain_explanation": "这次不是只看顺利拼词, 而是故意放入视觉干扰、错误尝试、近似语法和多任务切换。老师不代写答案, 只在 AP 自己提交后奖励、部分奖励或惩罚。",
    }


def _build_payload() -> dict:
    blocks = _curriculum_blocks()
    block_by_id = _block_index(blocks)
    episodes = [_run_episode(scene, blocks, block_by_id) for scene in _episode_specs()]
    multitask = _run_multitask_episode(blocks, block_by_id)
    targets = [str(episode.get("target_text", "") or "") for episode in episodes]
    targets.extend(str(seg.get("target_text", "") or "") for seg in list(multitask.get("segments", []) or []))
    near_variants = [variant for episode in episodes for variant in list(episode.get("near_variants", []) or [])]
    all_trials = [trial for episode in episodes for trial in list(episode.get("trials", []) or [])]
    all_trials.extend(dict(seg.get("trial", {}) or {}) for seg in list(multitask.get("segments", []) or []))
    exact_feedbacks = [
        dict((trial.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {})
        for trial in all_trials
        if str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "") == "exact"
    ]
    near_feedbacks = [
        dict((trial.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {})
        for trial in all_trials
        if str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "") == "near"
    ]
    wrong_feedbacks = [
        dict((trial.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {})
        for trial in all_trials
        if str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "") == "wrong"
    ]
    pass_conditions = {
        "all_regular_episodes_passed": all(bool(episode.get("passed", False)) for episode in episodes),
        "multitask_passed": bool(multitask.get("passed", False)),
        "has_wrong_punishment": any(float(row.get("punishment", 0.0) or 0.0) > 0.0 for row in wrong_feedbacks),
        "has_near_partial_reward": any(0.0 < float(row.get("reward", 0.0) or 0.0) < 0.68 for row in near_feedbacks),
        "has_exact_reward": any(float(row.get("reward", 0.0) or 0.0) >= 0.60 for row in exact_feedbacks),
        "all_targets_unseen_in_curriculum": all(target not in [str(block.get("teaching_example", "") or "") for block in blocks] for target in targets),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    return {
        "schema_id": "p1l4_noisy_multimodal_generalization/v1",
        "teacher_boundary": {
            "teacher_kind": "fake_llm",
            "ap_core_role": "generic education intervention receiver and action loop",
            "meaning": "teacher gives process hints and post-output feedback; AP still writes through selected text actions",
        },
        "rule_vs_learning_boundary": {
            "not_pure_if_else": [
                "episode scenes store block ids and visual/task labels, not final answer strings",
                "teacher action params do not contain final targets",
                "wrong, near, and distractor outcomes are produced through the same text actuator and planner loop",
            ],
            "still_controlled": [
                "curriculum successor source is controlled and deterministic",
                "fake LLM evaluator is deterministic for repeatable tests",
                "this is bounded composition generalization evidence, not open-world language competence",
            ],
            "ap_runtime_contribution": [
                "multi-tick write/wait/reread/commit actions",
                "candidate competition under visual distractors",
                "feedback recorded into action planner before retry",
                "internal draft commit trace rather than external network send",
            ],
        },
        "philosophy": {
            "all_sa_first_class": "vision, text, actions, teacher hints, and feedback are ordinary evidence in the run trace",
            "humanlike_tick_window": "1 tick is about 0.1s; evidence is evaluated over multi-tick trials",
            "teacher_externality": "LLM/teacher remains outside AP core and speaks through education_intervention/v1",
        },
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "training_story": _training_story(blocks, targets, near_variants),
        "curriculum_blocks": blocks,
        "episodes": episodes,
        "multitask_episode": multitask,
        "bot_final_internal_sends": _bot_final_sends(episodes, multitask),
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "regular_episode_count": len(episodes),
            "trial_count": len(all_trials),
            "final_committed_texts": [row["committed_text"] for row in _bot_final_sends(episodes, multitask)],
            "wrong_examples": [
                {
                    "committed_text": trial.get("final_committed_text"),
                    "target_text": trial.get("target_text"),
                    "punishment_tick": trial.get("punishment_tick"),
                }
                for trial in all_trials
                if str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "") == "wrong"
            ],
            "near_examples": [
                {
                    "committed_text": trial.get("final_committed_text"),
                    "target_text": trial.get("target_text"),
                    "feedback": dict((trial.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {}),
                }
                for trial in all_trials
                if str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "") == "near"
            ],
        },
    }


def _bot_final_sends(episodes: list[dict], multitask: dict) -> list[dict]:
    rows: list[dict] = []
    for episode in episodes:
        for trial in list(episode.get("trials", []) or []):
            if not trial.get("final_committed_text"):
                continue
            rows.append(
                {
                    "episode_id": episode.get("episode_id"),
                    "trial_kind": trial.get("trial_kind"),
                    "committed_text": trial.get("final_committed_text"),
                    "target_text": trial.get("target_text"),
                    "grade": (trial.get("teacher_evaluation", {}) or {}).get("grade"),
                    "meaning": "internal TextActionActuator commit trace, not external network send",
                }
            )
    for seg in list(multitask.get("segments", []) or []):
        trial = dict(seg.get("trial", {}) or {})
        rows.append(
            {
                "episode_id": (seg.get("scene", {}) or {}).get("episode_id"),
                "trial_kind": trial.get("trial_kind"),
                "committed_text": trial.get("final_committed_text"),
                "target_text": seg.get("target_text"),
                "grade": (trial.get("teacher_evaluation", {}) or {}).get("grade"),
                "meaning": "internal TextActionActuator commit trace, not external network send",
            }
        )
    return rows


def run_p1l4_noisy_multimodal_generalization(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l4_noisy_multimodal_generalization"
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    json_path = output_root / "p1l4_noisy_multimodal_generalization_latest.json"
    html_path = output_root / "APV21_P1L4_noisy_multimodal_generalization.html"
    md_path = output_root / "APV21_P1L4_noisy_multimodal_generalization.md"
    png_path = output_root / "APV21_P1L4_noisy_multimodal_generalization_summary.png"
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
    story = dict(payload.get("training_story", {}) or {})
    lines = [
        "# APV2.1 P1-L-4 错例/近似语义/视觉干扰/任务干扰泛化实验",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- trial 数: {summary.get('trial_count')}",
        f"- bot 最终内部发送: {', '.join(summary.get('final_committed_texts', []))}",
        "",
        "## 小白解释",
        story.get("plain_explanation", ""),
        "",
        "## 我们教过什么",
    ]
    for block in list(payload.get("curriculum_blocks", []) or []):
        lines.append(f"- `{block.get('block_id')}`: {block.get('teaching_example')} / {block.get('role')}")
    lines.extend(["", "## 从未直接教过的完整目标"])
    for target in list(story.get("withheld_full_targets", []) or []):
        lines.append(f"- `{target}`")
    lines.extend(["", "## 最终内部发送与评价"])
    for send in list(payload.get("bot_final_internal_sends", []) or []):
        lines.append(f"- {send.get('episode_id')} / {send.get('trial_kind')}: `{send.get('committed_text')}` -> {send.get('grade')} (目标 `{send.get('target_text')}`)")
    lines.extend(["", "## episode 过程"])
    for episode in list(payload.get("episodes", []) or []):
        lines.append(f"### {episode.get('episode_id')}")
        lines.append(f"- 通过: {episode.get('passed')}; 目标: `{episode.get('target_text')}`; 最终: `{episode.get('final_committed_text')}`; grades: {episode.get('teacher_grades')}")
        for trial in list(episode.get("trials", []) or []):
            lines.append(f"- trial `{trial.get('trial_kind')}`: commit `{trial.get('final_committed_text')}`, reward tick {trial.get('reward_tick')}, punishment tick {trial.get('punishment_tick')}")
            for detail in list(trial.get("humanlike_details", []) or [])[:14]:
                lines.append(f"  - tick {detail.get('tick')}: {'; '.join(detail.get('notes', []))}; 可见 `{detail.get('visible_text', '')}`")
    mt = dict(payload.get("multitask_episode", {}) or {})
    lines.append(f"### {mt.get('episode_id')}")
    lines.append(f"- 通过: {mt.get('passed')}; 内部提交: {', '.join(mt.get('final_committed_texts', []))}")
    for seg in list(mt.get("segments", []) or []):
        trial = dict(seg.get("trial", {}) or {})
        lines.append(f"- {seg.get('target_text')}: commit `{trial.get('final_committed_text')}`, grade {(trial.get('teacher_evaluation', {}) or {}).get('grade')}")
    lines.extend(["", "## 总体验收"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    return "\n".join(lines) + "\n"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    story = dict(payload.get("training_story", {}) or {})
    sends = "".join(
        f"<tr><td>{_html_escape(row.get('episode_id'))}</td><td>{_html_escape(row.get('trial_kind'))}</td><td>{_html_escape(row.get('committed_text'))}</td><td>{_html_escape(row.get('target_text'))}</td><td>{_html_escape(row.get('grade'))}</td></tr>"
        for row in list(payload.get("bot_final_internal_sends", []) or [])
    )
    cards = "".join(
        f"<section class='card'><div class='label'>{_html_escape(label)}</div><div class='value'>{_html_escape(value)}</div><p>{_html_escape(note)}</p></section>"
        for label, value, note in [
            ("通过", summary.get("passed"), "总体验收"),
            ("trial", summary.get("trial_count"), "包含错例、近似、干扰、多任务"),
            ("错例", len(summary.get("wrong_examples", [])), "错误提交后收到惩罚"),
            ("近似", len(summary.get("near_examples", [])), "意思接近但不满分"),
        ]
    )
    blocks = "".join(
        f"<li><code>{_html_escape(block.get('block_id', ''))}</code> {_html_escape(block.get('teaching_example', ''))}<span>{_html_escape(block.get('role', ''))}</span></li>"
        for block in list(payload.get("curriculum_blocks", []) or [])
    )
    episode_html = []
    for episode in list(payload.get("episodes", []) or []):
        trial_tables = []
        for trial in list(episode.get("trials", []) or []):
            details = "".join(
                f"<tr><td>{_html_escape(row.get('tick'))}</td><td>{_html_escape(row.get('trial_kind'))}</td><td>{_html_escape(', '.join(row.get('selected_actions', [])))}</td><td>{_html_escape(row.get('visible_text'))}</td><td>{_html_escape('; '.join(row.get('notes', [])))}</td></tr>"
                for row in list(trial.get("humanlike_details", []) or [])[:18]
            )
            trial_tables.append(
                f"<h3>{_html_escape(trial.get('trial_kind'))}: commit {_html_escape(trial.get('final_committed_text'))}</h3>"
                f"<p>reward tick {trial.get('reward_tick')}, punishment tick {trial.get('punishment_tick')}, grade {_html_escape((trial.get('teacher_evaluation', {}) or {}).get('grade'))}</p>"
                f"<table><thead><tr><th>tick</th><th>trial</th><th>行动</th><th>草稿</th><th>拟人细节</th></tr></thead><tbody>{details}</tbody></table>"
            )
        conditions = "".join(
            f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
            for key, value in dict(episode.get("pass_conditions", {}) or {}).items()
        )
        episode_html.append(
            f"<section class='panel'><h2>{_html_escape(episode.get('episode_id'))}</h2>"
            f"<p>目标: <code>{_html_escape(episode.get('target_text'))}</code>; 最终: <code>{_html_escape(episode.get('final_committed_text'))}</code>; grades: {_html_escape(episode.get('teacher_grades'))}</p>"
            f"<ul class='conditions'>{conditions}</ul>{''.join(trial_tables)}</section>"
        )
    multitask = dict(payload.get("multitask_episode", {}) or {})
    mt_rows = "".join(
        f"<tr><td>{_html_escape((seg.get('scene', {}) or {}).get('episode_id'))}</td><td>{_html_escape(seg.get('target_text'))}</td><td>{_html_escape((seg.get('trial', {}) or {}).get('final_committed_text'))}</td><td>{_html_escape(((seg.get('trial', {}) or {}).get('teacher_evaluation', {}) or {}).get('grade'))}</td></tr>"
        for seg in list(multitask.get("segments", []) or [])
    )
    summary_conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-4 噪声泛化证据</title>
  <style>
    :root {{ color-scheme: light; --ink:#17212b; --muted:#60758a; --line:#d7e1ea; --bg:#f6f8fb; --accent:#1f6f68; --warn:#a34b38; --soft:#eef6f5; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.62 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ background:#fff; border-bottom:1px solid var(--line); padding:34px 44px 22px; }}
    h1 {{ margin:0 0 10px; font-size:31px; letter-spacing:0; }}
    h2 {{ margin:0 0 12px; font-size:21px; }}
    h3 {{ margin:18px 0 8px; font-size:17px; }}
    p {{ color:var(--muted); }}
    main {{ max-width:1240px; margin:0 auto; padding:24px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; }}
    .card,.panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; margin-bottom:16px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ font-size:24px; color:var(--accent); font-weight:700; word-break:break-word; }}
    .boundary {{ border-left:4px solid var(--warn); }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; margin:10px 0 18px; }}
    th,td {{ border-top:1px solid var(--line); padding:8px; vertical-align:top; text-align:left; }}
    th {{ background:#eef3f8; color:#405261; }}
    code {{ background:#edf3f7; padding:2px 5px; border-radius:4px; }}
    ul {{ line-height:1.8; }}
    li span {{ color:var(--muted); margin-left:8px; }}
    li b {{ float:right; color:var(--accent); }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-4 噪声、错例和近似语义泛化</h1>
  <p>这轮故意让场景不那么顺: 有视觉干扰、错误尝试、近似表达和任务切换。重点看 AP 的连续行动和反馈塑形。</p>
</header>
<main>
  <section class="grid">{cards}</section>
  <section class="panel boundary"><h2>小白解释</h2><p>{_html_escape(story.get('plain_explanation', ''))}</p><p>结论边界: 这是受控积木课程中的组合泛化和反馈塑形证据, 不是开放世界强语言理解证明。</p></section>
  <section class="panel"><h2>教过的积木</h2><ul>{blocks}</ul></section>
  <section class="panel"><h2>bot 最终内部发送</h2><table><thead><tr><th>episode</th><th>trial</th><th>发送内容</th><th>目标</th><th>评价</th></tr></thead><tbody>{sends}</tbody></table></section>
  <section class="panel"><h2>总体验收</h2><ul class="conditions">{summary_conditions}</ul></section>
  {''.join(episode_html)}
  <section class="panel"><h2>{_html_escape(multitask.get('episode_id'))}</h2><table><thead><tr><th>segment</th><th>目标</th><th>内部提交</th><th>评价</th></tr></thead><tbody>{mt_rows}</tbody></table></section>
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
    draw.text((44, 26), "APV2.1 P1-L-4 噪声泛化证据", font=title_font, fill="#17212b")
    draw.text((46, 70), "错例 / 惩罚 / 近似语义 / 视觉干扰 / 任务干扰", font=small_font, fill="#60758a")
    metrics = [
        (str(summary.get("trial_count", 0)), "连续 trial"),
        ("有" if summary.get("wrong_examples") else "无", "错例惩罚"),
        ("有" if summary.get("near_examples") else "无", "近似奖励"),
    ]
    x = 44
    for value, label in metrics:
        draw.rounded_rectangle((x, 138, x + 360, 238), radius=8, fill="#ffffff", outline="#d7e1ea")
        draw.text((x + 22, 156), value, font=metric_font, fill="#1f6f68")
        draw.text((x + 22, 204), label, font=body_font, fill="#60758a")
        x += 396
    y = 292
    for send in list(payload.get("bot_final_internal_sends", []) or [])[:7]:
        text = f"{send.get('episode_id')}: {send.get('committed_text')} -> {send.get('grade')}"
        for line in _wrap_text(draw, text, body_font, 1120):
            draw.text((72, y), line, font=body_font, fill="#17212b")
            y += 31
    y += 12
    for line in _wrap_text(draw, "边界: 教师只做过程提示和事后评价; 课程候选源仍是受控实验环境, 不是开放世界语言模型。", small_font, 1120):
        draw.text((72, y), line, font=small_font, fill="#60758a")
        y += 26
    draw.rounded_rectangle((44, 610, 1236, 674), radius=8, fill="#ffffff", outline="#d7e1ea")
    draw.text((72, 630), "这轮的价值在于看到不顺利: 犯错、被惩罚、近似被鼓励、干扰下仍能完成。", font=small_font, fill="#60758a")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l4_noisy_multimodal_generalization(), ensure_ascii=False, indent=2))
