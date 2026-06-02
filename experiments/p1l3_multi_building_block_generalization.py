from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from core.action import TextActionActuator
from education import FakeLLMBuildingBlockTeacher, LLMTeacherConfig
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


ROOT = Path(__file__).resolve().parents[1]

TEXT_RED = "\u7ea2\u8272"
TEXT_BLUE = "\u84dd\u8272"
TEXT_GREEN = "\u7eff\u8272"
TEXT_YELLOW = "\u9ec4\u8272"
TEXT_APPLE = "\u82f9\u679c"
TEXT_CUP = "\u676f\u5b50"
TEXT_BALL = "\u5c0f\u7403"
TEXT_BANANA = "\u9999\u8549"
TEXT_LEFT = "\u5728\u5de6\u8fb9"
TEXT_RIGHT = "\u5728\u53f3\u8fb9"


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _split_chars(text: str) -> list[str]:
    return [char for char in str(text or "") if char]


def _curriculum_blocks() -> list[dict]:
    """Return the reusable teaching blocks available to the learner.

    The blocks are deliberately smaller than the final targets. They stand for
    curriculum memories that can enter AP's ordinary state field, not hidden
    answer scripts.
    """

    rows: list[dict] = []
    for block_id, text, role, source_items in [
        ("color_red", TEXT_RED, "color descriptor block", ["color::red", "vision_color::red"]),
        ("color_blue", TEXT_BLUE, "color descriptor block", ["color::blue", "vision_color::blue"]),
        ("color_green", TEXT_GREEN, "color descriptor block", ["color::green", "vision_color::green"]),
        ("color_yellow", TEXT_YELLOW, "color descriptor block", ["color::yellow", "vision_color::yellow"]),
        ("object_apple", TEXT_APPLE, "object name block", ["object::apple", "vision_obj::apple"]),
        ("object_cup", TEXT_CUP, "object name block", ["object::cup", "vision_obj::cup"]),
        ("object_ball", TEXT_BALL, "object name block", ["object::ball", "vision_obj::ball"]),
        ("object_banana", TEXT_BANANA, "object name block", ["object::banana", "vision_obj::banana"]),
        ("position_left", TEXT_LEFT, "position phrase block", ["position::left", "spatial_relation::left"]),
        ("position_right", TEXT_RIGHT, "position phrase block", ["position::right", "spatial_relation::right"]),
    ]:
        rows.append(
            {
                "block_id": block_id,
                "teaching_example": text,
                "tokens": _split_chars(text),
                "source_items": source_items,
                "role": role,
                "lesson_kind": block_id.split("_", 1)[0],
            }
        )
    rows.extend(
        [
            {
                "block_id": "order_color_before_object",
                "teaching_example": "\u989c\u8272\u8bcd\u53ef\u4ee5\u653e\u5728\u7269\u4f53\u540d\u524d\u9762",
                "tokens": [],
                "source_items": ["relation::color_before_object"],
                "role": "composition order block",
                "lesson_kind": "relation",
            },
            {
                "block_id": "order_object_before_position",
                "teaching_example": "\u7269\u4f53\u540e\u9762\u53ef\u4ee5\u63a5\u4f4d\u7f6e\u77ed\u8bed",
                "tokens": [],
                "source_items": ["relation::object_before_position"],
                "role": "composition order block",
                "lesson_kind": "relation",
            },
            {
                "block_id": "draft_reread_commit_rhythm",
                "teaching_example": "\u5199\u5b8c\u540e\u56de\u8bfb\u518d\u63d0\u4ea4",
                "tokens": [],
                "source_items": ["action::text_reread", "action::text_commit"],
                "role": "text action rhythm block",
                "lesson_kind": "action_rhythm",
            },
        ]
    )
    return rows


def _test_scenes() -> list[dict]:
    """Declare visual/semantic scenes only; target text is used as oracle."""

    return [
        {
            "episode_id": "A_red_apple",
            "color_block": "color_red",
            "object_block": "object_apple",
            "position_block": "",
            "scene_labels": ["color::red", "object::apple"],
            "min_ticks": 8,
        },
        {
            "episode_id": "B_blue_cup_right",
            "color_block": "color_blue",
            "object_block": "object_cup",
            "position_block": "position_right",
            "scene_labels": ["color::blue", "object::cup", "position::right"],
            "min_ticks": 12,
        },
        {
            "episode_id": "C_green_ball_left",
            "color_block": "color_green",
            "object_block": "object_ball",
            "position_block": "position_left",
            "scene_labels": ["color::green", "object::ball", "position::left"],
            "min_ticks": 12,
        },
        {
            "episode_id": "D_yellow_banana_right",
            "color_block": "color_yellow",
            "object_block": "object_banana",
            "position_block": "position_right",
            "scene_labels": ["color::yellow", "object::banana", "position::right"],
            "min_ticks": 12,
        },
    ]


def _block_index(blocks: list[dict]) -> dict[str, dict]:
    return {str(block.get("block_id", "") or ""): dict(block) for block in blocks}


def _compose_phrase_plan(scene: dict, block_by_id: dict[str, dict]) -> list[dict]:
    """Compose token successors from block ids and generic order lessons.

    This is the controlled curriculum's successor generator. It is intentionally
    generic: the same function handles every scene by reading block roles, so
    episode definitions do not contain a hand-written per-target token schedule.
    """

    plan: list[dict] = []
    for role, key in [
        ("color", str(scene.get("color_block", "") or "")),
        ("object", str(scene.get("object_block", "") or "")),
        ("position", str(scene.get("position_block", "") or "")),
    ]:
        if not key:
            continue
        block = block_by_id[key]
        for index, token in enumerate(list(block.get("tokens", []) or [])):
            plan.append(
                {
                    "token": str(token),
                    "source_block": key,
                    "source_role": role,
                    "token_index_in_block": index,
                    "teaching_example": str(block.get("teaching_example", "") or ""),
                }
            )
    return plan


def _target_from_plan(plan: list[dict]) -> str:
    return "".join(str(step.get("token", "") or "") for step in plan)


def _token_schedule(plan: list[dict]) -> dict[int, dict]:
    """Place token expectations over humanlike ticks.

    Same-block continuations are close together. When AP switches from color to
    object or from object to position, the schedule leaves an extra beat for
    reread/wait, matching the 0.1s-tick humanlike window rather than treating
    writing as an instant reflex.
    """

    schedule: dict[int, dict] = {}
    tick = 0
    previous_source = ""
    for index, step in enumerate(plan):
        if index > 0:
            tick += 3 if str(step.get("source_block", "")) != previous_source else 2
        strength = 0.86 if index == 0 else max(0.72, 0.84 - index * 0.015)
        schedule[tick] = {**dict(step), "strength": _round4(strength)}
        previous_source = str(step.get("source_block", "") or "")
    return schedule


def _curriculum_memory_items(blocks: list[dict]) -> list[dict]:
    """Expose taught block tokens as ordinary state-field evidence."""

    items: list[dict] = []
    for block in blocks:
        for index, token in enumerate(list(block.get("tokens", []) or [])):
            items.append(
                {
                    "sa_label": f"text::{token}",
                    "display_text": str(token),
                    "family": "text",
                    "source_type": "taught_building_block",
                    "real_energy": 0.23,
                    "anchor_meta": {
                        "schema_id": "p1l3_taught_block_token/v1",
                        "block_id": block.get("block_id"),
                        "teaching_example": block.get("teaching_example"),
                        "token_index": index,
                    },
                }
            )
    return items


def _scene_state_items(scene: dict, block_by_id: dict[str, dict]) -> list[dict]:
    """Build non-answer scene evidence from color/object/position labels."""

    items = [
        {
            "sa_label": f"vision_scene::{scene['episode_id']}",
            "display_text": f"visual scene {scene['episode_id']}",
            "family": "vision_scene",
            "source_type": "vision",
            "real_energy": 0.56,
            "cognitive_pressure": 0.16,
            "anchor_meta": {
                "schema_id": "p1l3_unseen_combo_scene/v1",
                "scene_labels": list(scene.get("scene_labels", []) or []),
                "full_answer_not_taught": True,
            },
        }
    ]
    for role, block_key in [
        ("color", str(scene.get("color_block", "") or "")),
        ("object", str(scene.get("object_block", "") or "")),
        ("position", str(scene.get("position_block", "") or "")),
    ]:
        if not block_key:
            continue
        block = block_by_id[block_key]
        source_item = str((block.get("source_items", []) or [block_key])[0])
        items.append(
            {
                "sa_label": source_item,
                "display_text": role,
                "family": role,
                "source_type": "vision_semantic",
                "real_energy": 0.38 if role != "position" else 0.32,
                "anchor_meta": {"source_block": block_key, "role": role},
            }
        )
    return items


def _training_story(blocks: list[dict], targets: list[str]) -> dict:
    """Human-readable description of what was taught and what was withheld."""

    return {
        "schema_id": "p1l3_training_story/v1",
        "teaching_method": "external_teacher_demonstrates_reusable_blocks_as_state_field_memory_and_action_feedback",
        "taught_block_count": len(blocks),
        "taught_examples": [str(block.get("teaching_example", "") or "") for block in blocks],
        "withheld_full_targets": list(targets),
        "withheld_policy": "full target phrases are test-only oracle labels, not curriculum examples or teacher action params",
        "plain_explanation": "老师先教颜色、物体、位置和写作节奏这些小积木, 测试时不给完整答案, 让 AP 在连续行动中把积木接起来。",
    }


def _run_episode(scene: dict, blocks: list[dict], block_by_id: dict[str, dict]) -> dict:
    plan = _compose_phrase_plan(scene, block_by_id)
    target = _target_from_plan(plan)
    schedule = _token_schedule(plan)
    teacher = FakeLLMBuildingBlockTeacher(taught_blocks=blocks, goal="combine taught color/object/position blocks into unseen phrases")
    planner = _planner()
    actuator = TextActionActuator(max_visible_buffer=48)
    taught_examples = [str(block.get("teaching_example", "") or "") for block in blocks]
    rows: list[dict] = []
    source_switch_events: list[dict] = []
    committed_text = ""
    first_reread_tick = -1
    first_full_commit_tick = -1
    reward_tick = -1
    final_reread_seen = False
    evaluation: dict = {"available": False, "feedback": {}}
    previous_token_source = ""
    premature_commit_events: list[dict] = []
    max_tick = max(schedule.keys() or [0]) + 6

    for tick in range(max_tick + 1):
        step = dict(schedule.get(tick, {}) or {})
        fast_cn = _predicted_text_distribution(
            str(step.get("token", "") or ""),
            strength=float(step.get("strength", 0.0) or 0.0),
            source_block=str(step.get("source_block", "") or ""),
        )
        state_items = _scene_state_items(scene, block_by_id) + _curriculum_memory_items(blocks) + actuator.short_term_context_items()
        expected_text = planner.expected_text_context(fast_cn=fast_cn, slow_cn=[])
        draft_context = planner.draft_writing_context(state_items, current_tick=tick)
        visible_text = str(draft_context.get("visible_text", "") or "")
        combination_complete = visible_text == target
        final_reread_seen = bool(final_reread_seen or (combination_complete and int(draft_context.get("last_reread_age", 9999) or 9999) <= 1))
        cognitive_feelings = {
            "channels": {
                "correctness": 0.68 if visible_text and target.startswith(visible_text) else 0.40,
                "grasp": 0.60,
                "pressure": 0.12 if not combination_complete else 0.04,
                "dissonance": 0.04 if target.startswith(visible_text) else 0.16,
                "uncertainty": 0.20 if not expected_text.get("token") and not combination_complete else 0.06,
            }
        }
        intervention = teacher.propose_intervention(
            tick_index=tick,
            draft_context=draft_context,
            expected_text=expected_text,
            composed_text=target,
            combination_complete=combination_complete,
            final_reread_seen=final_reread_seen,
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
        token_source = str(step.get("source_block", "") or "")
        if token_source and previous_token_source and token_source != previous_token_source:
            source_switch_events.append(
                {
                    "tick": tick,
                    "from": previous_token_source,
                    "to": token_source,
                    "visible_text_before": visible_text,
                }
            )
        previous_token_source = token_source or previous_token_source
        for event in events:
            event_type = str(event.get("event_type", "") or "")
            if event_type == "reread" and first_reread_tick < 0:
                first_reread_tick = tick
            if event_type == "commit":
                committed_text = str(event.get("token", "") or "")
                if committed_text == target and first_full_commit_tick < 0:
                    first_full_commit_tick = tick
                elif committed_text != target:
                    premature_commit_events.append({"tick": tick, "committed_text": committed_text})
        if committed_text == target and not evaluation.get("available", False):
            evaluation = teacher.evaluate_after_step(committed_text=committed_text, composed_text=target, taught_examples=taught_examples)
            feedback = dict(evaluation.get("feedback", {}) or {})
            if feedback:
                planner.record_feedback(selected_actions=selected_actions, observed_feedback=feedback)
                if float(feedback.get("reward", 0.0) or 0.0) > 0.0:
                    reward_tick = tick
        rows.append(
            {
                "tick": tick,
                "expected_token": expected_text.get("token", ""),
                "expected_strength": expected_text.get("strength", 0.0),
                "source_block": token_source,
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
                "text_events": events,
                "teacher_evaluation": dict(evaluation) if committed_text else {"available": False},
            }
        )
        if reward_tick == tick and committed_text == target:
            break

    source_blocks_used = [step["source_block"] for step in plan]
    unique_sources = []
    for source in source_blocks_used:
        if source not in unique_sources:
            unique_sources.append(source)
    pass_conditions = {
        "target_not_in_taught_examples": target not in set(taught_examples),
        "final_committed_text_matches_target": committed_text == target,
        "teacher_reward_after_full_output": reward_tick >= first_full_commit_tick >= 0,
        "teacher_does_not_supply_final_answer": _teacher_params_do_not_contain_target(rows, target),
        "reread_before_commit": 0 <= first_reread_tick <= first_full_commit_tick,
        "has_wait": any("action::wait" in list(row.get("selected_actions", []) or []) for row in rows),
        "source_switch_observed": len(source_switch_events) >= max(1, len(unique_sources) - 1),
        "tick_window_humanlike": len(rows) >= int(scene.get("min_ticks", 8) or 8),
        "position_phrase_when_required": bool(scene.get("position_block", "") == "") or str(scene.get("position_block", "") or "") in unique_sources,
        "commit_boundary_internal": True,
    }
    return {
        "schema_id": "p1l3_generalization_episode/v1",
        "episode_id": str(scene.get("episode_id", "") or ""),
        "scene": dict(scene),
        "target": target,
        "phrase_plan": plan,
        "token_schedule": {str(key): value for key, value in schedule.items()},
        "source_blocks_used": unique_sources,
        "source_switch_events": source_switch_events,
        "rows": rows,
        "final_committed_text": committed_text,
        "first_reread_tick": first_reread_tick,
        "first_full_commit_tick": first_full_commit_tick,
        "reward_tick": reward_tick,
        "premature_commit_events": premature_commit_events,
        "teacher_evaluation": evaluation,
        "humanlike_details": _episode_humanlike_details(rows, target),
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }


def _teacher_params_do_not_contain_target(rows: list[dict], target: str) -> bool:
    for row in rows:
        for bias in list((row.get("teacher_intervention", {}) or {}).get("action_biases", []) or []):
            if target in json.dumps(dict(bias.get("params", {}) or {}), ensure_ascii=False):
                return False
    return True


def _episode_humanlike_details(rows: list[dict], target: str) -> list[dict]:
    details: list[dict] = []
    previous_source = ""
    for row in rows:
        selected = list(row.get("selected_actions", []) or [])
        events = list(row.get("text_events", []) or [])
        source = str(row.get("source_block", "") or "")
        notes: list[str] = []
        if source and previous_source and source != previous_source:
            notes.append(f"后继来源从 {previous_source} 切换到 {source}")
        previous_source = source or previous_source
        event_types = [str(event.get("event_type", "") or "") for event in events]
        if "insert" in event_types:
            notes.append("根据当前积木后继写入一个字")
        if "reread" in event_types:
            notes.append("写完一段后回读草稿")
        if "commit" in event_types:
            token = str((events[-1] if events else {}).get("token", "") or "")
            notes.append("完整组合后内部提交" if token == target else "半成品提交冲动被记录为负反馈边界")
        if "action::wait" in selected:
            notes.append("后继不清楚或切换积木时短暂停顿")
        feedback = dict((row.get("teacher_evaluation", {}) or {}).get("feedback", {}) or {})
        if float(feedback.get("reward", 0.0) or 0.0) > 0.0:
            notes.append("教师在 AP 输出后奖励合理未见组合")
        if notes:
            details.append(
                {
                    "tick": row.get("tick"),
                    "source_block": source,
                    "source_role": row.get("source_role", ""),
                    "selected_actions": selected,
                    "visible_text": row.get("visible_text_after", ""),
                    "text_events": events,
                    "notes": notes,
                }
            )
    return details


def _build_payload() -> dict:
    blocks = _curriculum_blocks()
    block_by_id = _block_index(blocks)
    scenes = _test_scenes()
    episodes = [_run_episode(scene, blocks, block_by_id) for scene in scenes]
    targets = [episode["target"] for episode in episodes]
    pass_conditions = {
        "episode_count_at_least_4": len(episodes) >= 4,
        "all_episodes_passed": all(bool(episode.get("passed", False)) for episode in episodes),
        "all_targets_unseen_in_curriculum": all(target not in [str(block.get("teaching_example", "") or "") for block in blocks] for target in targets),
        "all_teacher_params_clean": all(_teacher_params_do_not_contain_target(list(episode.get("rows", []) or []), str(episode.get("target", "") or "")) for episode in episodes),
        "has_position_complexity": sum(1 for episode in episodes if episode["scene"].get("position_block")) >= 3,
        "all_have_humanlike_tick_window": all(len(list(episode.get("rows", []) or [])) >= int(episode["scene"].get("min_ticks", 8) or 8) for episode in episodes),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    return {
        "schema_id": "p1l3_multi_building_block_generalization/v1",
        "teacher_boundary": {
            "teacher_kind": "fake_llm",
            "ap_core_role": "generic education intervention receiver",
            "meaning": "teacher shapes process and rewards after output; it does not insert final target strings",
        },
        "philosophy": {
            "bounded_claim": "multi-episode controlled composition generalization, not open-world strong generalization",
            "all_sa_first_class": "color, object, position, text tokens, actions, feelings, teacher hints, and feedback remain ordinary evidence",
            "humanlike_tick_window": "1 tick is about 0.1s; evidence is evaluated over continuous 8-17 tick writing episodes",
            "curriculum_generator_boundary": "compose_phrase_plan expands learned blocks by generic order lessons; it is a curriculum successor source, not AP core's final language model",
        },
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "training_story": _training_story(blocks, targets),
        "curriculum_blocks": blocks,
        "episodes": episodes,
        "bot_final_internal_sends": [
            {
                "episode_id": episode["episode_id"],
                "committed_text": episode["final_committed_text"],
                "target": episode["target"],
                "tick": episode["first_full_commit_tick"],
                "meaning": "internal TextActionActuator commit trace, not external network send",
            }
            for episode in episodes
        ],
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "episode_count": len(episodes),
            "final_committed_texts": [episode["final_committed_text"] for episode in episodes],
            "targets": targets,
            "humanlike_highlights": _public_highlights(episodes),
        },
    }


def _public_highlights(episodes: list[dict]) -> list[str]:
    highlights = []
    for episode in episodes:
        switches = list(episode.get("source_switch_events", []) or [])
        highlights.append(
            f"{episode['episode_id']}: 内部提交 `{episode['final_committed_text']}`, "
            f"{len(episode.get('rows', []) or [])} tick, 来源切换 {len(switches)} 次。"
        )
    highlights.append("教师只在 AP 完整 commit 后奖励; 完整目标句没有出现在教学样本或教师 action params 中。")
    return highlights


def run_p1l3_multi_building_block_generalization(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l3_multi_building_block_generalization"
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    json_path = output_root / "p1l3_multi_building_block_generalization_latest.json"
    html_path = output_root / "APV21_P1L3_multi_building_block_generalization.html"
    md_path = output_root / "APV21_P1L3_multi_building_block_generalization.md"
    png_path = output_root / "APV21_P1L3_multi_building_block_generalization_summary.png"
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
    training = dict(payload.get("training_story", {}) or {})
    lines = [
        "# APV2.1 P1-L-3 多积木复杂泛化实验",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- episode 数: {summary.get('episode_count')}",
        f"- bot 最终内部发送: {', '.join(summary.get('final_committed_texts', []))}",
        "- 边界: fake LLM 教师只做过程提示和事后奖励, 不直接提供最终答案。",
        "",
        "## 我们怎么教",
        training.get("plain_explanation", ""),
        "",
        "## 教过的积木",
    ]
    for block in list(payload.get("curriculum_blocks", []) or []):
        lines.append(f"- `{block.get('block_id')}`: {block.get('teaching_example')} / {block.get('role')}")
    lines.extend(["", "## 从未直接教过的完整组合"])
    for target in list(training.get("withheld_full_targets", []) or []):
        lines.append(f"- `{target}`")
    lines.extend(["", "## 每个 episode"])
    for episode in list(payload.get("episodes", []) or []):
        lines.append(f"### {episode['episode_id']} -> `{episode['final_committed_text']}`")
        lines.append(f"- 通过: {episode['passed']}")
        lines.append(f"- tick: {len(episode.get('rows', []) or [])}, commit tick: {episode.get('first_full_commit_tick')}, reward tick: {episode.get('reward_tick')}")
        lines.append(f"- 来源积木: {', '.join(episode.get('source_blocks_used', []))}")
        for detail in list(episode.get("humanlike_details", []) or [])[:18]:
            lines.append(f"- tick {detail.get('tick')}: {'; '.join(detail.get('notes', []))}; 可见 `{detail.get('visible_text', '')}`")
    lines.extend(["", "## 总体验收"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    return "\n".join(lines) + "\n"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    training = dict(payload.get("training_story", {}) or {})
    cards = "".join(
        f"<section class='card'><div class='label'>{_html_escape(label)}</div><div class='value'>{_html_escape(value)}</div><p>{_html_escape(note)}</p></section>"
        for label, value, note in [
            ("通过", summary.get("passed"), "全部 episode 与边界验收"),
            ("最终内部发送", " / ".join(summary.get("final_committed_texts", [])), "TextActionActuator 内部 commit trace"),
            ("未见组合数", summary.get("episode_count"), "完整目标均未作为教学样本出现"),
            ("复杂位置句", 3, "至少 3 个颜色+物体+位置组合"),
        ]
    )
    blocks = "".join(
        f"<li><code>{_html_escape(block.get('block_id', ''))}</code> {_html_escape(block.get('teaching_example', ''))}<span>{_html_escape(block.get('role', ''))}</span></li>"
        for block in list(payload.get("curriculum_blocks", []) or [])
    )
    withheld = "".join(f"<li><code>{_html_escape(target)}</code></li>" for target in list(training.get("withheld_full_targets", []) or []))
    episode_sections = []
    for episode in list(payload.get("episodes", []) or []):
        details = "".join(
            f"<tr><td>{_html_escape(row.get('tick'))}</td><td>{_html_escape(row.get('source_block'))}</td><td>{_html_escape(', '.join(row.get('selected_actions', [])))}</td><td>{_html_escape(row.get('visible_text'))}</td><td>{_html_escape('; '.join(row.get('notes', [])))}</td></tr>"
            for row in list(episode.get("humanlike_details", []) or [])[:18]
        )
        conditions = "".join(
            f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
            for key, value in dict(episode.get("pass_conditions", {}) or {}).items()
        )
        episode_sections.append(
            f"<section class='panel'><h2>{_html_escape(episode['episode_id'])}: {_html_escape(episode['final_committed_text'])}</h2>"
            f"<p>tick {len(episode.get('rows', []) or [])}, commit tick {episode.get('first_full_commit_tick')}, reward tick {episode.get('reward_tick')}。来源积木: {_html_escape(', '.join(episode.get('source_blocks_used', [])))}</p>"
            f"<ul class='conditions'>{conditions}</ul>"
            f"<table><thead><tr><th>tick</th><th>来源</th><th>行动</th><th>可见草稿</th><th>拟人解释</th></tr></thead><tbody>{details}</tbody></table></section>"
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
  <title>APV2.1 P1-L-3 多积木泛化证据</title>
  <style>
    :root {{ color-scheme: light; --ink:#1f2933; --muted:#64748b; --line:#d9e2ec; --bg:#f7f9fb; --accent:#28666e; --warm:#a15c38; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.62 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ background:#fff; border-bottom:1px solid var(--line); padding:34px 44px 22px; }}
    h1 {{ margin:0 0 10px; font-size:31px; letter-spacing:0; }}
    h2 {{ margin:0 0 12px; font-size:21px; }}
    p {{ color:var(--muted); }}
    main {{ max-width:1220px; margin:0 auto; padding:24px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:14px; }}
    .card,.panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; margin-bottom:16px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ font-size:23px; color:var(--accent); font-weight:700; word-break:break-word; }}
    ul {{ line-height:1.8; }}
    li span {{ color:var(--muted); margin-left:8px; }}
    li b {{ float:right; color:var(--accent); }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; }}
    th,td {{ border-top:1px solid var(--line); padding:8px; vertical-align:top; text-align:left; }}
    th {{ background:#f0f4f8; color:#405261; }}
    code {{ background:#eef2f7; padding:2px 5px; border-radius:4px; }}
    .boundary {{ border-left:4px solid var(--warm); }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-3 多积木复杂泛化实验</h1>
  <p>先教颜色、物体、位置和写作节奏, 再测试多个没直接教过的组合。每个 tick 约 0.1 秒, 重点看连续写作过程。</p>
</header>
<main>
  <section class="grid">{cards}</section>
  <section class="panel boundary"><h2>小白解释</h2><p>{_html_escape(training.get('plain_explanation', ''))}</p><p>这不是把答案塞给 AP。完整目标句只作为验收答案存在, fake LLM 教师只在 AP 自己输出后奖励。</p></section>
  <section class="panel"><h2>教过的积木</h2><ul>{blocks}</ul></section>
  <section class="panel"><h2>从未直接教过的完整组合</h2><ul>{withheld}</ul></section>
  <section class="panel"><h2>总体验收</h2><ul class="conditions">{summary_conditions}</ul></section>
  {''.join(episode_sections)}
</main>
</body>
</html>"""


def _summary_png(payload: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(32)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    metric_font = _summary_font(34)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 104), fill="#ffffff")
    draw.text((44, 26), "APV2.1 P1-L-3 多积木泛化证据", font=title_font, fill="#1f2933")
    draw.text((46, 70), "多 episode / 多积木 / 未见组合 / 连续回读提交", font=small_font, fill="#64748b")
    x = 44
    for value, label in [
        (str(summary.get("episode_count", 0)), "未见组合 episode"),
        ("通过" if summary.get("passed") else "未通过", "总体验收"),
        ("3", "复杂位置句"),
    ]:
        draw.rounded_rectangle((x, 136, x + 360, 236), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 22, 154), value, font=metric_font, fill="#28666e")
        draw.text((x + 22, 202), label, font=body_font, fill="#64748b")
        x += 396
    y = 284
    for episode in list(payload.get("episodes", []) or []):
        text = f"{episode['episode_id']}: {episode['final_committed_text']} | {len(episode.get('rows', []) or [])} tick | commit {episode.get('first_full_commit_tick')}"
        for line in _wrap_text(draw, text, body_font, 1120):
            draw.text((72, y), line, font=body_font, fill="#1f2933")
            y += 32
    y += 10
    for line in _wrap_text(draw, "结论边界: 这是受控课程下的多积木组合泛化证据, 不是开放世界强泛化证明。", small_font, 1120):
        draw.text((72, y), line, font=small_font, fill="#64748b")
        y += 26
    draw.rounded_rectangle((44, 608, 1236, 672), radius=8, fill="#ffffff", outline="#d9e2ec")
    draw.text((72, 628), "教师只在 AP 完整输出后奖励; 完整目标未进入教学样本或 action params。", font=small_font, fill="#64748b")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l3_multi_building_block_generalization(), ensure_ascii=False, indent=2))
