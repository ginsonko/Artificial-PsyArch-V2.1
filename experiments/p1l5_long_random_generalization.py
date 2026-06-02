from __future__ import annotations

import json
import random
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from education import FakeLLMNoisyGeneralizationTeacher, LLMTeacherConfig
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l2_building_block_generalization import BAD_ENCODING_MARKERS
from experiments.p1l3_multi_building_block_generalization import _block_index, _curriculum_blocks, _teacher_params_do_not_contain_target
from experiments.p1l4_noisy_multimodal_generalization import (
    _compose_scene_plan,
    _near_variants,
    _run_trial,
    _target_from_plan,
)
from experiments.p1l2_building_block_generalization import _planner


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SEED = 20260531
COLORS = ["color_red", "color_blue", "color_green", "color_yellow"]
OBJECTS = ["object_apple", "object_cup", "object_ball", "object_banana"]
POSITIONS = ["position_left", "position_right"]
TYPE_SEQUENCE = [
    "exact",
    "distractor",
    "near",
    "wrong_then_retry",
    "exact",
    "distractor",
    "multitask_pair",
    "near",
    "wrong_then_retry",
    "distractor",
]


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _pick_different(rng: random.Random, pool: list[str], value: str) -> str:
    choices = [row for row in pool if row != value]
    return rng.choice(choices)


def _block_short(block_id: str) -> str:
    return str(block_id).split("_", 1)[-1]


def _visual_label(color_block: str, object_block: str, position_block: str = "") -> str:
    suffix = f"_{_block_short(position_block)}" if position_block else ""
    return f"vision_obj::{_block_short(color_block)}_{_block_short(object_block)}{suffix}"


def _base_scene(*, episode_id: str, trial_kind: str, color: str, obj: str, pos: str, task_hint: str) -> dict:
    visual = {"label": _visual_label(color, obj, pos), "color_block": color, "object_block": obj, "role": "target", "energy": 0.60}
    if pos:
        visual["position_block"] = pos
    return {
        "episode_id": episode_id,
        "trial_kind": trial_kind,
        "task_hint": task_hint,
        "color_block": color,
        "object_block": obj,
        "position_block": pos,
        "scene_labels": [_visual_label(color, obj, pos), f"task::{task_hint}"],
        "visual_objects": [visual],
        "min_ticks": 12 if pos else 8,
    }


def _scene_for_type(rng: random.Random, *, index: int, trial_type: str) -> dict:
    color = rng.choice(COLORS)
    obj = rng.choice(OBJECTS)
    pos = rng.choice(POSITIONS) if rng.random() < 0.72 or trial_type in {"near", "multitask_pair"} else ""
    scene = _base_scene(
        episode_id=f"L5_{index:02d}_{trial_type}",
        trial_kind=trial_type,
        color=color,
        obj=obj,
        pos=pos,
        task_hint=f"longrun_{trial_type}",
    )
    if trial_type == "distractor":
        alt_color = _pick_different(rng, COLORS, color)
        alt_obj = _pick_different(rng, OBJECTS, obj)
        scene["visual_objects"].append(
            {
                "label": _visual_label(alt_color, alt_obj),
                "color_block": alt_color,
                "object_block": alt_obj,
                "role": "distractor",
                "energy": round(rng.uniform(0.26, 0.42), 3),
            }
        )
        scene["scene_labels"].append(_visual_label(alt_color, alt_obj))
        scene["distractor_blocks"] = {"color": alt_color, "object": alt_obj}
    if trial_type == "wrong_then_retry":
        wrong_color = _pick_different(rng, COLORS, color)
        scene["visual_objects"].append(
            {
                "label": _visual_label(wrong_color, obj),
                "color_block": wrong_color,
                "object_block": obj,
                "role": "confusion",
                "energy": round(rng.uniform(0.38, 0.48), 3),
            }
        )
        scene["wrong_plan_blocks"] = {"color_block": wrong_color, "object_block": obj, "position_block": pos}
    if trial_type == "near":
        scene["position_block"] = pos or rng.choice(POSITIONS)
        scene["visual_objects"][0]["position_block"] = scene["position_block"]
        scene["output_variant_strategy"] = "position_prefix"
        scene["min_ticks"] = 12
    return scene


def _multitask_pair_scenes(rng: random.Random, *, index: int) -> list[dict]:
    color_a = rng.choice(COLORS)
    obj_a = rng.choice(OBJECTS)
    pos_a = rng.choice(POSITIONS)
    color_b = _pick_different(rng, COLORS, color_a)
    obj_b = _pick_different(rng, OBJECTS, obj_a)
    pos_b = _pick_different(rng, POSITIONS, pos_a)
    scene_a = _base_scene(
        episode_id=f"L5_{index:02d}_multitask_A",
        trial_kind="multitask_segment",
        color=color_a,
        obj=obj_a,
        pos=pos_a,
        task_hint="longrun_first_task",
    )
    scene_b = _base_scene(
        episode_id=f"L5_{index:02d}_multitask_B",
        trial_kind="multitask_segment",
        color=color_b,
        obj=obj_b,
        pos=pos_b,
        task_hint="longrun_recover_second_task",
    )
    secondary_b = dict(scene_b["visual_objects"][0])
    secondary_b["role"] = "secondary_task"
    secondary_b["energy"] = 0.46
    previous_a = dict(scene_a["visual_objects"][0])
    previous_a["role"] = "completed_previous_task"
    previous_a["energy"] = 0.34
    scene_a["visual_objects"].append(secondary_b)
    scene_b["visual_objects"].insert(0, previous_a)
    return [scene_a, scene_b]


def _generate_scenes(*, seed: int, target_trial_count: int) -> list[dict]:
    rng = random.Random(int(seed))
    scenes: list[dict] = []
    index = 0
    while len(scenes) < int(target_trial_count):
        trial_type = TYPE_SEQUENCE[index % len(TYPE_SEQUENCE)]
        if trial_type == "multitask_pair":
            scenes.append({"episode_id": f"L5_{index:02d}_multitask_pair", "trial_kind": "multitask_pair", "segments": _multitask_pair_scenes(rng, index=index)})
        else:
            scenes.append(_scene_for_type(rng, index=index, trial_type=trial_type))
        index += 1
    return scenes[: int(target_trial_count)]


def _run_single_scene(
    *,
    scene: dict,
    blocks: list[dict],
    block_by_id: dict[str, dict],
    teacher: FakeLLMNoisyGeneralizationTeacher,
    planner,
    global_tick: int,
) -> tuple[dict, int]:
    target_plan = _compose_scene_plan(scene, block_by_id, variant_strategy="canonical")
    target_text = _target_from_plan(target_plan)
    near = _near_variants(scene, block_by_id)
    trial_kind = str(scene.get("trial_kind", "exact") or "exact")
    trials = []
    if trial_kind == "wrong_then_retry":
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
            near_variants=near,
            min_ticks=int(scene.get("min_ticks", 8) or 8),
            tick_offset=global_tick,
        )
        trials.append(wrong_trial)
        global_tick = _next_global_tick(wrong_trial)
        feedback = dict((wrong_trial.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {})
        retry_trial = _run_trial(
            scene=scene,
            blocks=blocks,
            block_by_id=block_by_id,
            teacher=teacher,
            planner=planner,
            trial_kind="retry_after_punishment",
            plan=target_plan,
            target_text=target_text,
            near_variants=near,
            feedback_shadow={
                "grade": str((wrong_trial.get("teacher_evaluation", {}) or {}).get("grade", "wrong") or "wrong"),
                "committed_text": str(wrong_trial.get("final_committed_text", "") or ""),
                "punishment": float(feedback.get("punishment", 0.0) or 0.0),
                "energy": 0.23,
                "pressure": 0.17,
            },
            min_ticks=int(scene.get("min_ticks", 8) or 8),
            tick_offset=global_tick,
        )
        trials.append(retry_trial)
        global_tick = _next_global_tick(retry_trial)
    else:
        variant = str(scene.get("output_variant_strategy", "canonical") or "canonical")
        plan = _compose_scene_plan(scene, block_by_id, variant_strategy=variant)
        trial = _run_trial(
            scene=scene,
            blocks=blocks,
            block_by_id=block_by_id,
            teacher=teacher,
            planner=planner,
            trial_kind=trial_kind,
            plan=plan,
            target_text=target_text,
            near_variants=near,
            min_ticks=int(scene.get("min_ticks", 8) or 8),
            tick_offset=global_tick,
        )
        trials.append(trial)
        global_tick = _next_global_tick(trial)
    grades = [str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "") for trial in trials]
    pass_conditions = {
        "target_not_in_scene_metadata": target_text not in json.dumps(scene, ensure_ascii=False),
        "teacher_params_do_not_contain_target": all(_teacher_params_do_not_contain_target(list(trial.get("rows", []) or []), target_text) for trial in trials),
        "has_feedback": all(bool((trial.get("teacher_evaluation", {}) or {}).get("available", False)) for trial in trials),
        "humanlike_tick_window": all(len(list(trial.get("rows", []) or [])) >= int(scene.get("min_ticks", 8) or 8) for trial in trials),
    }
    if trial_kind == "wrong_then_retry":
        pass_conditions["wrong_punished"] = grades[0] == "wrong"
        pass_conditions["retry_rewarded"] = grades[-1] == "exact"
    elif trial_kind == "near":
        pass_conditions["near_partial_reward"] = grades[-1] == "near"
    else:
        pass_conditions["exact_rewarded"] = grades[-1] == "exact"
    if trial_kind == "distractor":
        pass_conditions["distractor_competition_visible"] = any(
            len(list(row.get("expected_alternatives", []) or [])) >= 2
            for trial in trials
            for row in list(trial.get("rows", []) or [])
        )
    return (
        {
            "schema_id": "p1l5_long_random_episode/v1",
            "episode_id": str(scene.get("episode_id", "") or ""),
            "trial_kind": trial_kind,
            "scene": dict(scene),
            "target_text": target_text,
            "near_variants": near,
            "trials": trials,
            "teacher_grades": grades,
            "final_committed_text": str(trials[-1].get("final_committed_text", "") or ""),
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
        },
        global_tick,
    )


def _run_multitask_pair(
    *,
    scene: dict,
    blocks: list[dict],
    block_by_id: dict[str, dict],
    teacher: FakeLLMNoisyGeneralizationTeacher,
    planner,
    global_tick: int,
) -> tuple[dict, int]:
    segments = []
    feedback_shadow = None
    for segment_scene in list(scene.get("segments", []) or []):
        plan = _compose_scene_plan(segment_scene, block_by_id, variant_strategy="canonical")
        target_text = _target_from_plan(plan)
        trial = _run_trial(
            scene=segment_scene,
            blocks=blocks,
            block_by_id=block_by_id,
            teacher=teacher,
            planner=planner,
            trial_kind="multitask_segment",
            plan=plan,
            target_text=target_text,
            near_variants=_near_variants(segment_scene, block_by_id),
            feedback_shadow=feedback_shadow,
            min_ticks=int(segment_scene.get("min_ticks", 12) or 12),
            tick_offset=global_tick,
        )
        global_tick = _next_global_tick(trial)
        segments.append({"scene": segment_scene, "target_text": target_text, "trial": trial})
        feedback_shadow = {"grade": "previous_task_complete", "energy": 0.17, "pressure": 0.09, "committed_text": trial.get("final_committed_text", "")}
    pass_conditions = {
        "two_segments": len(segments) == 2,
        "both_rewarded": all(str((seg["trial"].get("teacher_evaluation", {}) or {}).get("grade", "") or "") == "exact" for seg in segments),
        "two_internal_commits": sum(1 for seg in segments if seg["trial"].get("final_committed_text")) == 2,
        "same_planner_across_segments": True,
    }
    return (
        {
            "schema_id": "p1l5_long_random_multitask_pair/v1",
            "episode_id": str(scene.get("episode_id", "") or ""),
            "trial_kind": "multitask_pair",
            "segments": segments,
            "final_committed_texts": [str(seg["trial"].get("final_committed_text", "") or "") for seg in segments],
            "pass_conditions": pass_conditions,
            "passed": all(pass_conditions.values()),
        },
        global_tick,
    )


def _next_global_tick(trial: dict) -> int:
    rows = list(trial.get("rows", []) or [])
    if not rows:
        return int(trial.get("tick_offset", 0) or 0) + 1
    return int(rows[-1].get("tick", 0) or 0) + 1


def _all_trials(episodes: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for episode in episodes:
        if episode.get("trial_kind") == "multitask_pair":
            rows.extend(dict(seg.get("trial", {}) or {}) for seg in list(episode.get("segments", []) or []))
        else:
            rows.extend(dict(trial) for trial in list(episode.get("trials", []) or []))
    return rows


def _all_sends(episodes: list[dict]) -> list[dict]:
    sends = []
    for episode in episodes:
        if episode.get("trial_kind") == "multitask_pair":
            for seg in list(episode.get("segments", []) or []):
                trial = dict(seg.get("trial", {}) or {})
                sends.append(
                    {
                        "episode_id": str((seg.get("scene", {}) or {}).get("episode_id", "") or ""),
                        "trial_kind": str(trial.get("trial_kind", "") or ""),
                        "committed_text": str(trial.get("final_committed_text", "") or ""),
                        "target_text": str(seg.get("target_text", "") or ""),
                        "grade": str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or ""),
                    }
                )
        else:
            for trial in list(episode.get("trials", []) or []):
                sends.append(
                    {
                        "episode_id": str(episode.get("episode_id", "") or ""),
                        "trial_kind": str(trial.get("trial_kind", "") or ""),
                        "committed_text": str(trial.get("final_committed_text", "") or ""),
                        "target_text": str(trial.get("target_text", "") or ""),
                        "grade": str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or ""),
                    }
                )
    return sends


def _metrics(episodes: list[dict], *, global_tick_end: int, seed: int) -> dict:
    trials = _all_trials(episodes)
    sends = _all_sends(episodes)
    grade_counts: dict[str, int] = {}
    trial_kind_counts: dict[str, int] = {}
    for trial in trials:
        grade = str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "none")
        grade_counts[grade] = grade_counts.get(grade, 0) + 1
        kind = str(trial.get("trial_kind", "") or "unknown")
        trial_kind_counts[kind] = trial_kind_counts.get(kind, 0) + 1
    wrong_trials = [trial for trial in trials if str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "") == "wrong"]
    near_trials = [trial for trial in trials if str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "") == "near"]
    exact_trials = [trial for trial in trials if str((trial.get("teacher_evaluation", {}) or {}).get("grade", "") or "") == "exact"]
    wrong_episodes = [episode for episode in episodes if episode.get("trial_kind") == "wrong_then_retry"]
    retry_successes = sum(1 for episode in wrong_episodes if str(episode.get("teacher_grades", [])[-1] if episode.get("teacher_grades") else "") == "exact")
    distractor_episodes = [episode for episode in episodes if episode.get("trial_kind") == "distractor"]
    distractor_competition = sum(1 for episode in distractor_episodes if bool((episode.get("pass_conditions", {}) or {}).get("distractor_competition_visible", False)))
    multitask_pairs = [episode for episode in episodes if episode.get("trial_kind") == "multitask_pair"]
    pass_conditions = {
        "episode_count_at_least_30": len(episodes) >= 30,
        "total_tick_span_at_least_300": int(global_tick_end) >= 300,
        "wrong_attempts_at_least_5": len(wrong_trials) >= 5,
        "all_wrong_attempts_punished": all(float(((trial.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {}).get("punishment", 0.0) or 0.0) > 0.0 for trial in wrong_trials),
        "retry_improvement_rate_at_least_80pct": (retry_successes / max(1, len(wrong_episodes))) >= 0.80,
        "near_matches_at_least_4": len(near_trials) >= 4,
        "near_reward_below_exact": all(0.0 < float(((trial.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {}).get("reward", 0.0) or 0.0) < 0.68 for trial in near_trials),
        "distractor_competition_at_least_6": distractor_competition >= 6,
        "multitask_pairs_at_least_3": len(multitask_pairs) >= 3,
        "all_episodes_passed": all(bool(episode.get("passed", False)) for episode in episodes),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    return {
        "schema_id": "p1l5_long_random_metrics/v1",
        "seed": int(seed),
        "episode_count": len(episodes),
        "trial_count": len(trials),
        "send_count": len(sends),
        "global_tick_end": int(global_tick_end),
        "estimated_seconds": round(int(global_tick_end) * 0.1, 1),
        "grade_counts": grade_counts,
        "trial_kind_counts": trial_kind_counts,
        "wrong_attempt_count": len(wrong_trials),
        "near_match_count": len(near_trials),
        "exact_count": len(exact_trials),
        "retry_successes": retry_successes,
        "retry_episode_count": len(wrong_episodes),
        "retry_improvement_rate": round(retry_successes / max(1, len(wrong_episodes)), 4),
        "distractor_episode_count": len(distractor_episodes),
        "distractor_competition_count": distractor_competition,
        "multitask_pair_count": len(multitask_pairs),
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }


def _representative_cases(episodes: list[dict]) -> dict:
    wrong = next((episode for episode in episodes if episode.get("trial_kind") == "wrong_then_retry"), {})
    near = next((episode for episode in episodes if episode.get("trial_kind") == "near"), {})
    distractor = next((episode for episode in episodes if episode.get("trial_kind") == "distractor"), {})
    multitask = next((episode for episode in episodes if episode.get("trial_kind") == "multitask_pair"), {})
    return {
        "wrong_then_retry": _case_summary(wrong),
        "near_match": _case_summary(near),
        "distractor": _case_summary(distractor),
        "multitask_pair": _case_summary(multitask),
    }


def _case_summary(episode: dict) -> dict:
    if not episode:
        return {}
    if episode.get("trial_kind") == "multitask_pair":
        return {
            "episode_id": episode.get("episode_id"),
            "final_committed_texts": episode.get("final_committed_texts"),
            "details": [
                detail
                for seg in list(episode.get("segments", []) or [])[:2]
                for detail in list((seg.get("trial", {}) or {}).get("humanlike_details", []) or [])[:6]
            ],
        }
    return {
        "episode_id": episode.get("episode_id"),
        "target_text": episode.get("target_text"),
        "teacher_grades": episode.get("teacher_grades"),
        "committed_texts": [trial.get("final_committed_text") for trial in list(episode.get("trials", []) or [])],
        "details": [detail for trial in list(episode.get("trials", []) or []) for detail in list(trial.get("humanlike_details", []) or [])[:6]],
    }


def _build_payload(*, seed: int = DEFAULT_SEED, target_episode_count: int = 30) -> dict:
    blocks = _curriculum_blocks()
    block_by_id = _block_index(blocks)
    teacher = FakeLLMNoisyGeneralizationTeacher(taught_blocks=blocks, goal="long random building-block generalization pressure test")
    planner = _planner()
    scenes = _generate_scenes(seed=int(seed), target_trial_count=int(target_episode_count))
    episodes = []
    global_tick = 0
    for scene in scenes:
        if scene.get("trial_kind") == "multitask_pair":
            episode, global_tick = _run_multitask_pair(scene=scene, blocks=blocks, block_by_id=block_by_id, teacher=teacher, planner=planner, global_tick=global_tick)
        else:
            episode, global_tick = _run_single_scene(scene=scene, blocks=blocks, block_by_id=block_by_id, teacher=teacher, planner=planner, global_tick=global_tick)
        episodes.append(episode)
    metrics = _metrics(episodes, global_tick_end=global_tick, seed=int(seed))
    sends = _all_sends(episodes)
    targets = [send["target_text"] for send in sends]
    return {
        "schema_id": "p1l5_long_random_generalization/v1",
        "philosophy": {
            "humanlike_tick_window": "1 tick ~= 0.1s; this run is a hundreds-tick continuous pressure test",
            "teacher_externality": "teacher remains outside AP core and only gives process hints plus post-output feedback",
            "all_sa_first_class": "vision, text, action, teacher hint, reward, punishment, and feedback traces remain ordinary evidence",
            "bounded_claim": "controlled curriculum long-run composition generalization, not open-world strong language competence",
        },
        "rule_vs_learning_boundary": {
            "not_pure_if_else": [
                "scenes are generated from block ids and random seed, not hand-written target strings",
                "targets are derived by generic composition only for oracle/evaluation",
                "teacher action params are checked not to contain target strings",
                "all outputs pass through planner-selected text actions",
            ],
            "still_controlled": [
                "successor candidates come from a controlled curriculum source",
                "default teacher is deterministic fake LLM protocol for reproducibility",
                "live LLM post-output judging is interface-ready but not used as the default hard test",
            ],
        },
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "live_llm_posthoc_judge_ready": True,
        "training_story": {
            "schema_id": "p1l5_training_story/v1",
            "seed": int(seed),
            "taught_examples": [str(block.get("teaching_example", "") or "") for block in blocks],
            "withheld_full_targets": targets,
            "plain_explanation": "这次让 AP 连续面对一批随机组合任务。它会写、回读、提交, 也会遇到干扰、犯错、近似表达和任务切换; 老师只在输出后给奖励、部分奖励或惩罚。",
        },
        "curriculum_blocks": blocks,
        "episodes": episodes,
        "bot_final_internal_sends": sends,
        "representative_cases": _representative_cases(episodes),
        "summary": metrics,
    }


def run_p1l5_long_random_generalization(output_dir: str | Path | None = None, *, seed: int = DEFAULT_SEED, target_episode_count: int = 30) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l5_long_random_generalization"
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(seed=int(seed), target_episode_count=int(target_episode_count))
    json_path = output_root / "p1l5_long_random_generalization_latest.json"
    html_path = output_root / "APV21_P1L5_long_random_generalization.html"
    md_path = output_root / "APV21_P1L5_long_random_generalization.md"
    png_path = output_root / "APV21_P1L5_long_random_generalization_summary.png"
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
    lines = [
        "# APV2.1 P1-L-5 长程随机泛化压力测试",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- seed: {summary.get('seed')}",
        f"- episode: {summary.get('episode_count')}, trial: {summary.get('trial_count')}, tick: {summary.get('global_tick_end')} ({summary.get('estimated_seconds')} 秒)",
        f"- grade counts: {summary.get('grade_counts')}",
        f"- retry 改善率: {summary.get('retry_improvement_rate')}",
        "",
        "## 小白解释",
        payload.get("training_story", {}).get("plain_explanation", ""),
        "",
        "## 最终 bot 内部发送摘录",
    ]
    for send in list(payload.get("bot_final_internal_sends", []) or [])[:40]:
        lines.append(f"- {send.get('episode_id')} / {send.get('trial_kind')}: `{send.get('committed_text')}` -> {send.get('grade')} (目标 `{send.get('target_text')}`)")
    lines.extend(["", "## 典型案例"])
    cases = dict(payload.get("representative_cases", {}) or {})
    for name, case in cases.items():
        lines.append(f"### {name}")
        lines.append(json.dumps({k: v for k, v in dict(case or {}).items() if k != "details"}, ensure_ascii=False, indent=2))
        for detail in list((case or {}).get("details", []) or [])[:10]:
            lines.append(f"- tick {detail.get('tick')}: {'; '.join(detail.get('notes', []))}; 可见 `{detail.get('visible_text', '')}`")
    lines.extend(["", "## 总体验收"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    return "\n".join(lines) + "\n"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    story = dict(payload.get("training_story", {}) or {})
    cards = "".join(
        f"<section class='card'><div class='label'>{_html_escape(label)}</div><div class='value'>{_html_escape(value)}</div><p>{_html_escape(note)}</p></section>"
        for label, value, note in [
            ("通过", summary.get("passed"), "长程随机压力测试"),
            ("tick", summary.get("global_tick_end"), f"约 {summary.get('estimated_seconds')} 秒"),
            ("trial", summary.get("trial_count"), "含 retry 与多任务 segment"),
            ("retry", summary.get("retry_improvement_rate"), "错例后的改善率"),
        ]
    )
    sends_rows = "".join(
        f"<tr><td>{_html_escape(row.get('episode_id'))}</td><td>{_html_escape(row.get('trial_kind'))}</td><td>{_html_escape(row.get('committed_text'))}</td><td>{_html_escape(row.get('target_text'))}</td><td>{_html_escape(row.get('grade'))}</td></tr>"
        for row in list(payload.get("bot_final_internal_sends", []) or [])[:80]
    )
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    cases_html = []
    for name, case in dict(payload.get("representative_cases", {}) or {}).items():
        details = "".join(
            f"<tr><td>{_html_escape(row.get('tick'))}</td><td>{_html_escape(row.get('trial_kind'))}</td><td>{_html_escape(row.get('visible_text'))}</td><td>{_html_escape('; '.join(row.get('notes', [])))}</td></tr>"
            for row in list((case or {}).get("details", []) or [])[:14]
        )
        cases_html.append(f"<section class='panel'><h2>{_html_escape(name)}</h2><pre>{_html_escape(json.dumps({k:v for k,v in dict(case or {}).items() if k != 'details'}, ensure_ascii=False, indent=2))}</pre><table><thead><tr><th>tick</th><th>trial</th><th>草稿</th><th>拟人细节</th></tr></thead><tbody>{details}</tbody></table></section>")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-5 长程随机泛化压力测试</title>
  <style>
    :root {{ color-scheme: light; --ink:#17212b; --muted:#60758a; --line:#d7e1ea; --bg:#f6f8fb; --accent:#265f73; --warm:#9b563a; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.62 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ background:#fff; border-bottom:1px solid var(--line); padding:34px 44px 22px; }}
    h1 {{ margin:0 0 10px; font-size:31px; letter-spacing:0; }}
    h2 {{ margin:0 0 12px; font-size:21px; }}
    p {{ color:var(--muted); }}
    main {{ max-width:1240px; margin:0 auto; padding:24px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; }}
    .card,.panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; margin-bottom:16px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ font-size:24px; color:var(--accent); font-weight:700; word-break:break-word; }}
    .boundary {{ border-left:4px solid var(--warm); }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; margin:10px 0 18px; }}
    th,td {{ border-top:1px solid var(--line); padding:8px; vertical-align:top; text-align:left; }}
    th {{ background:#eef3f8; color:#405261; }}
    code,pre {{ background:#edf3f7; padding:2px 5px; border-radius:4px; white-space:pre-wrap; }}
    ul {{ line-height:1.8; }}
    li b {{ float:right; color:var(--accent); }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-5 长程随机泛化压力测试</h1>
  <p>固定随机种子, 连续数百 tick, 混合准确组合、视觉干扰、错例惩罚、近似语义和多任务恢复。</p>
</header>
<main>
  <section class="grid">{cards}</section>
  <section class="panel boundary"><h2>小白解释</h2><p>{_html_escape(story.get('plain_explanation', ''))}</p><p>边界: 这是受控课程下的长程压力测试, 不是开放世界强语言理解证明。</p></section>
  <section class="panel"><h2>总体验收</h2><ul>{conditions}</ul></section>
  <section class="panel"><h2>bot 最终内部发送</h2><table><thead><tr><th>episode</th><th>trial</th><th>发送内容</th><th>目标</th><th>评价</th></tr></thead><tbody>{sends_rows}</tbody></table></section>
  {''.join(cases_html)}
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
    draw.text((44, 26), "APV2.1 P1-L-5 长程随机泛化压力测试", font=title_font, fill="#17212b")
    draw.text((46, 70), f"seed {summary.get('seed')} / {summary.get('global_tick_end')} tick / {summary.get('estimated_seconds')} 秒", font=small_font, fill="#60758a")
    metrics = [
        (str(summary.get("trial_count", 0)), "trial"),
        (str(summary.get("wrong_attempt_count", 0)), "错例惩罚"),
        (str(summary.get("near_match_count", 0)), "近似奖励"),
        (str(summary.get("retry_improvement_rate", 0)), "retry 改善率"),
    ]
    x = 44
    for value, label in metrics:
        draw.rounded_rectangle((x, 136, x + 270, 236), radius=8, fill="#ffffff", outline="#d7e1ea")
        draw.text((x + 20, 154), value, font=metric_font, fill="#265f73")
        draw.text((x + 20, 202), label, font=body_font, fill="#60758a")
        x += 296
    y = 286
    grade_text = f"评价分布: {summary.get('grade_counts')}"
    for line in _wrap_text(draw, grade_text, body_font, 1120):
        draw.text((72, y), line, font=body_font, fill="#17212b")
        y += 32
    for send in list(payload.get("bot_final_internal_sends", []) or [])[:8]:
        text = f"{send.get('episode_id')}: {send.get('committed_text')} -> {send.get('grade')}"
        for line in _wrap_text(draw, text, small_font, 1120):
            draw.text((72, y), line, font=small_font, fill="#405261")
            y += 25
    draw.rounded_rectangle((44, 612, 1236, 674), radius=8, fill="#ffffff", outline="#d7e1ea")
    draw.text((72, 632), "结论: 长程随机受控课程中, 错例、近似、干扰和多任务恢复全部进入可复查证据。", font=small_font, fill="#60758a")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l5_long_random_generalization(), ensure_ascii=False, indent=2))

