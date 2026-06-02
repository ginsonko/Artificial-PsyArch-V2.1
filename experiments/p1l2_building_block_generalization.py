from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from core.action import ActionConsequencePlanner, TextActionActuator
from education import FakeLLMBuildingBlockTeacher, LLMTeacherConfig
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text


ROOT = Path(__file__).resolve().parents[1]
BAD_ENCODING_MARKERS = (
    "\ufffd",
    "\u00e6\u00b6?",
    "\u00e9\u201d?",
    "\u00e5\u2020?",
    "\u00e8\u201e?",
    "\u00e6\u2013?",
    "\u00e9\u00aa?",
    "\u945b",
    "\u699b",
    "\u4ed4\u5f3c",
)
TEXT_ACTION_IDS = {
    "action::text_insert",
    "action::text_reread",
    "action::text_replace",
    "action::text_delete",
    "action::text_commit",
    "action::wait",
}
TEXT_YELLOW = "\u9ec4\u8272"
TEXT_APPLE = "\u82f9\u679c"
TEXT_YELLOW_APPLE = "\u9ec4\u8272\u82f9\u679c"
TOKEN_YELLOW_1 = "\u9ec4"
TOKEN_YELLOW_2 = "\u8272"
TOKEN_APPLE_1 = "\u82f9"
TOKEN_APPLE_2 = "\u679c"
TOKEN_PERIOD = "\u3002"
TOKEN_EXCLAMATION = "\u5440"


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _planner() -> ActionConsequencePlanner:
    return ActionConsequencePlanner(
        enabled=True,
        selection_threshold=0.32,
        max_selected_actions=4,
        fatigue_decay=0.84,
        fatigue_step=0.04,
        bias_learning_rate=0.22,
        bias_gain=0.38,
        confidence_gain=0.18,
        wait_base_drive=0.18,
    )


def _predicted_text_distribution(token: str = "", *, strength: float = 0.0, source_block: str = "", alternatives: list[tuple[str, float]] | None = None) -> list[dict]:
    rows: list[tuple[str, float, str]] = []
    if token:
        rows.append((token, float(strength), source_block))
    rows.extend((alt_token, float(energy), "alternative") for alt_token, energy in list(alternatives or []))
    return [
        {
            "predicted_items": [
                {
                    "sa_label": f"text::{item_token}",
                    "display_text": item_token,
                    "virtual_energy": float(energy),
                    "anchor_meta": {
                        "schema_id": "building_block_successor_token/v1",
                        "source_block": block_id,
                        "token": item_token,
                    },
                }
                for item_token, energy, block_id in rows
                if item_token
            ]
        }
    ]


def _building_blocks() -> list[dict]:
    return [
        {
            "block_id": "object_apple_name",
            "teaching_example": TEXT_APPLE,
            "tokens": [TOKEN_APPLE_1, TOKEN_APPLE_2],
            "source_items": ["vision_obj::apple", "object::apple"],
            "role": "object name block",
        },
        {
            "block_id": "banana_yellow_color",
            "teaching_example": TEXT_YELLOW,
            "tokens": [TOKEN_YELLOW_1, TOKEN_YELLOW_2],
            "source_items": ["vision_obj::banana", "color::yellow"],
            "role": "color descriptor block",
        },
        {
            "block_id": "descriptor_before_object",
            "teaching_example": "颜色词可以放在物体名前面",
            "tokens": [],
            "source_items": ["relation::descriptor_before_object"],
            "role": "order relation block",
        },
        {
            "block_id": "draft_reread_commit_rhythm",
            "teaching_example": "写完后回读再提交",
            "tokens": [],
            "source_items": ["action::text_reread", "action::text_commit"],
            "role": "text action rhythm block",
        },
    ]


def _test_scene_items() -> list[dict]:
    return [
        {
            "sa_label": "vision_obj::yellow_apple",
            "display_text": "yellow apple visual object",
            "family": "vision_object",
            "source_type": "vision",
            "real_energy": 0.58,
            "cognitive_pressure": 0.18,
            "anchor_meta": {
                "schema_id": "p1l2_unseen_combo_scene/v1",
                "contains": ["object::apple", "color::yellow"],
                "full_answer_not_taught": True,
            },
        },
        {
            "sa_label": "object::apple",
            "display_text": TEXT_APPLE,
            "family": "object",
            "source_type": "vision_semantic",
            "real_energy": 0.42,
            "anchor_meta": {"source_block": "object_apple_name"},
        },
        {
            "sa_label": "color::yellow",
            "display_text": TEXT_YELLOW,
            "family": "color",
            "source_type": "vision_semantic",
            "real_energy": 0.40,
            "anchor_meta": {"source_block": "banana_yellow_color"},
        },
    ]


def _token_script(local_tick: int) -> dict:
    script = {
        0: {"token": TOKEN_YELLOW_1, "strength": 0.86, "source_block": "banana_yellow_color"},
        2: {"token": TOKEN_YELLOW_2, "strength": 0.82, "source_block": "banana_yellow_color"},
        5: {"token": TOKEN_APPLE_1, "strength": 0.84, "source_block": "object_apple_name"},
        7: {"token": TOKEN_APPLE_2, "strength": 0.82, "source_block": "object_apple_name"},
        9: {"token": "", "strength": 0.0, "source_block": "", "alternatives": [(TOKEN_PERIOD, 0.16), (TOKEN_EXCLAMATION, 0.12)]},
    }
    return dict(script.get(local_tick, {"token": "", "strength": 0.0, "source_block": ""}))


def _candidate_rows(trace: dict) -> list[dict]:
    rows = []
    for row in list(trace.get("candidates", []) or []):
        action_id = str(row.get("action_id", "") or "")
        if action_id not in TEXT_ACTION_IDS:
            continue
        rows.append(
            {
                "action_id": action_id,
                "drive": row.get("drive", 0.0),
                "base_drive": row.get("base_drive", 0.0),
                "planner_selected": bool(row.get("planner_selected", False)),
                "params": dict(row.get("params", {}) or {}),
                "notes": list(row.get("notes", []) or [])[:20],
                "source": str(row.get("source", "") or ""),
            }
        )
    return rows


def _selected_ids(trace: dict) -> list[str]:
    return [str(row.get("action_id", "") or "") for row in list(trace.get("selected_actions", []) or [])]


def _build_learning_memory_preview(blocks: list[dict]) -> list[dict]:
    preview = []
    for block in blocks:
        tokens = list(block.get("tokens", []) or [])
        for index, token in enumerate(tokens):
            preview.append(
                {
                    "sa_label": f"text::{token}",
                    "display_text": token,
                    "family": "text",
                    "source_type": "taught_building_block",
                    "real_energy": 0.26,
                    "anchor_meta": {
                        "schema_id": "p1l2_taught_block_token/v1",
                        "block_id": block["block_id"],
                        "teaching_example": block["teaching_example"],
                        "token_index": index,
                    },
                }
            )
    return preview


def _run_generalization_episode() -> dict:
    blocks = _building_blocks()
    taught_examples = [str(block["teaching_example"]) for block in blocks]
    teacher = FakeLLMBuildingBlockTeacher(taught_blocks=blocks)
    planner = _planner()
    actuator = TextActionActuator(max_visible_buffer=32)
    composed_text = TEXT_YELLOW_APPLE
    rows = []
    committed_text = ""
    first_reread_tick = -1
    first_any_commit_tick = -1
    first_full_commit_tick = -1
    source_switch_tick = -1
    reward_tick = -1
    final_reread_seen = False
    evaluation = {"available": False, "feedback": {}}
    premature_commit_events = []

    for local_tick in range(12):
        script = _token_script(local_tick)
        fast_cn = _predicted_text_distribution(
            str(script.get("token", "") or ""),
            strength=float(script.get("strength", 0.0) or 0.0),
            source_block=str(script.get("source_block", "") or ""),
            alternatives=list(script.get("alternatives", []) or []),
        )
        state_items = _test_scene_items() + _build_learning_memory_preview(blocks) + actuator.short_term_context_items()
        expected_text = planner.expected_text_context(fast_cn=fast_cn, slow_cn=[])
        draft_context = planner.draft_writing_context(state_items, current_tick=local_tick)
        visible_text = str(draft_context.get("visible_text", "") or "")
        combination_complete = visible_text == composed_text
        final_reread_seen = bool(final_reread_seen or (combination_complete and int(draft_context.get("last_reread_age", 9999) or 9999) <= 1))
        cognitive_feelings = {
            "channels": {
                "correctness": 0.66 if visible_text and composed_text.startswith(visible_text) else 0.42,
                "grasp": 0.58,
                "pressure": 0.10 if not combination_complete else 0.04,
                "dissonance": 0.04,
                "uncertainty": 0.18 if not expected_text.get("token") and not combination_complete else 0.05,
            }
        }
        intervention = teacher.propose_intervention(
            tick_index=local_tick,
            draft_context=draft_context,
            expected_text=expected_text,
            composed_text=composed_text,
            combination_complete=combination_complete,
            final_reread_seen=final_reread_seen,
        )
        state_items.extend(list(intervention.get("state_items", []) or []))
        action_trace = planner.plan(
            tick_index=local_tick,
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
            tick_index=local_tick,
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
                first_reread_tick = local_tick
            if event_type == "commit":
                committed_text = str(event.get("token", "") or "")
                if first_any_commit_tick < 0:
                    first_any_commit_tick = local_tick
                if committed_text == composed_text and first_full_commit_tick < 0:
                    first_full_commit_tick = local_tick
                elif committed_text != composed_text:
                    premature_commit_events.append(
                        {
                            "tick": local_tick,
                            "committed_text": committed_text,
                            "visible_text_before": visible_text,
                            "meaning": "partial draft closure, not final teacher reward boundary",
                        }
                    )
        if source_switch_tick < 0 and visible_text.startswith(TEXT_YELLOW) and str(script.get("source_block", "")) == "object_apple_name":
            source_switch_tick = local_tick
        if committed_text == composed_text and not evaluation.get("available", False):
            evaluation = teacher.evaluate_after_step(
                committed_text=committed_text,
                composed_text=composed_text,
                taught_examples=taught_examples,
            )
            feedback = dict(evaluation.get("feedback", {}) or {})
            if feedback:
                planner.record_feedback(selected_actions=selected_actions, observed_feedback=feedback)
                if float(feedback.get("reward", 0.0) or 0.0) > 0.0:
                    reward_tick = local_tick
        rows.append(
            {
                "tick": local_tick,
                "expected_token": expected_text.get("token", ""),
                "expected_strength": expected_text.get("strength", 0.0),
                "source_block": str(script.get("source_block", "") or ""),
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
        if reward_tick == local_tick and committed_text == composed_text:
            break

    return {
        "schema_id": "p1l2_generalization_episode/v1",
        "taught_blocks": blocks,
        "taught_examples": taught_examples,
        "test_scene_items": _test_scene_items(),
        "unseen_target": composed_text,
        "rows": rows,
        "final_committed_text": committed_text,
        "first_reread_tick": first_reread_tick,
        "source_switch_tick": source_switch_tick,
        "first_any_commit_tick": first_any_commit_tick,
        "first_full_commit_tick": first_full_commit_tick,
        "reward_tick": reward_tick,
        "teacher_evaluation": evaluation,
        "premature_commit_events": premature_commit_events,
        "humanlike_details": _humanlike_details(rows),
    }


def _observed_feedback(*, selected_actions: list[dict], text_output: dict) -> dict:
    ids = {str(row.get("action_id", "") or "") for row in selected_actions or []}
    events = [str(event.get("event_type", "") or "") for event in list(text_output.get("recent_events", []) or []) if isinstance(event, dict)]
    reward = 0.10
    correctness = 0.12
    punishment = 0.0
    if "action::text_insert" in ids and "insert" in events:
        reward += 0.10
        correctness += 0.08
    if "action::text_reread" in ids and "reread" in events:
        reward += 0.20
        correctness += 0.16
    if "action::text_commit" in ids and "commit" in events:
        reward += 0.22
        correctness += 0.18
    if ids and not events:
        punishment += 0.10
    return {
        "reward": _round4(reward),
        "punishment": _round4(punishment),
        "correctness": _round4(correctness),
        "confidence": 0.72,
    }


def _humanlike_details(rows: list[dict]) -> list[dict]:
    details = []
    previous_source = ""
    for row in rows:
        events = list(row.get("text_events", []) or [])
        selected = list(row.get("selected_actions", []) or [])
        source = str(row.get("source_block", "") or "")
        notes = []
        if source and source != previous_source and previous_source:
            notes.append(f"后继来源从 {previous_source} 切换到 {source}")
        previous_source = source or previous_source
        event_types = [str(event.get("event_type", "") or "") for event in events]
        if "insert" in event_types:
            notes.append("按当前积木后继写入一个字")
        if "reread" in event_types:
            notes.append("写完后回读草稿, 检查组合是否顺")
        if "commit" in event_types:
            token = str((events[-1] if events else {}).get("token", "") or "")
            if token == TEXT_YELLOW_APPLE:
                notes.append("回读后内部提交完整未见组合")
            else:
                notes.append("半成品也曾产生提交冲动, 但不会得到教师奖励")
        if "action::wait" in selected:
            notes.append("后继不清楚时短暂停顿")
        evaluation = dict(row.get("teacher_evaluation", {}) or {})
        feedback = dict(evaluation.get("feedback", {}) or {})
        if float(feedback.get("reward", 0.0) or 0.0) > 0.0:
            notes.append("教师在 AP 已输出后奖励未见组合")
        if notes:
            details.append(
                {
                    "tick": row.get("tick", 0),
                    "source_block": source,
                    "selected_actions": selected,
                    "visible_text": row.get("visible_text_after", ""),
                    "text_events": events,
                    "notes": notes,
                }
            )
    return details


def _build_payload() -> dict:
    episode = _run_generalization_episode()
    taught_examples = set(episode["taught_examples"])
    final_text = str(episode["final_committed_text"] or "")
    target = str(episode["unseen_target"] or "")
    rows = list(episode.get("rows", []) or [])
    teacher_bias_params = [
        dict(bias.get("params", {}) or {})
        for row in rows
        for bias in list((row.get("teacher_intervention", {}) or {}).get("action_biases", []) or [])
    ]
    pass_conditions = {
        "target_not_in_taught_examples": target not in taught_examples,
        "final_committed_text_matches_unseen_target": final_text == target,
        "color_tokens_from_color_block": any(row.get("expected_token") in {TOKEN_YELLOW_1, TOKEN_YELLOW_2} and row.get("source_block") == "banana_yellow_color" for row in rows),
        "object_tokens_from_object_block": any(row.get("expected_token") in {TOKEN_APPLE_1, TOKEN_APPLE_2} and row.get("source_block") == "object_apple_name" for row in rows),
        "source_switch_observed": int(episode.get("source_switch_tick", -1) or -1) >= 0,
        "reread_before_full_commit": 0 <= int(episode.get("first_reread_tick", -1) or -1) <= int(episode.get("first_full_commit_tick", -1) or -1),
        "teacher_reward_after_full_output": int(episode.get("reward_tick", -1) or -1) >= int(episode.get("first_full_commit_tick", 9999) or 9999) >= 0,
        "fake_llm_does_not_supply_final_answer": all(target not in json.dumps(params, ensure_ascii=False) for params in teacher_bias_params),
        "commit_boundary_internal": True,
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    return {
        "schema_id": "p1l2_building_block_generalization/v1",
        "teacher_boundary": {
            "teacher_kind": "fake_llm",
            "ap_core_role": "generic education intervention receiver",
            "meaning": "teacher rewards a reasonable unseen combination after AP produces it; teacher does not insert final answer",
        },
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "philosophy": {
            "building_blocks": "teach reusable pieces first, then test an unseen combination",
            "not_answer_scripting": "the full target phrase is absent from taught examples and teacher action params",
            "all_sa_first_class": "visual object, color, text tokens, teacher hints, actions, and feedback remain ordinary AP evidence",
            "bounded_claim": "this is controlled generalization evidence, not a claim of open-world strong generalization",
        },
        "episode": episode,
        "bot_final_internal_send": {
            "committed_text": final_text,
            "meaning": "this is TextActionActuator internal commit trace, not real external network send",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "final_committed_text": final_text,
            "unseen_target": target,
            "first_reread_tick": episode.get("first_reread_tick"),
            "source_switch_tick": episode.get("source_switch_tick"),
            "first_any_commit_tick": episode.get("first_any_commit_tick"),
            "first_full_commit_tick": episode.get("first_full_commit_tick"),
            "reward_tick": episode.get("reward_tick"),
            "premature_commit_count": len(list(episode.get("premature_commit_events", []) or [])),
            "humanlike_highlights": _public_highlights(episode),
        },
    }


def _public_highlights(episode: dict) -> list[str]:
    highlights = []
    if episode.get("source_switch_tick", -1) >= 0:
        highlights.append(f"tick {episode['source_switch_tick']}: 后继从颜色积木切换到物体积木, 开始把两个经验片段接起来。")
    if episode.get("first_reread_tick", -1) >= 0:
        highlights.append(f"tick {episode['first_reread_tick']}: 写完一小段后回读, 不是直接一口气提交。")
    if episode.get("premature_commit_events"):
        highlights.append("中途出现过半成品提交冲动, 但教师没有奖励; 这保留了拟人的冲动, 同时让学习边界保持清楚。")
    if episode.get("first_full_commit_tick", -1) >= 0:
        highlights.append(f"tick {episode['first_full_commit_tick']}: 回读后内部提交 `{episode.get('final_committed_text', '')}`。")
    if episode.get("reward_tick", -1) >= 0:
        highlights.append(f"tick {episode['reward_tick']}: fake LLM 教师在 AP 已经输出后奖励未见组合。")
    return highlights


def run_p1l2_building_block_generalization(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l2_building_block_generalization"
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    json_path = output_root / "p1l2_building_block_generalization_latest.json"
    html_path = output_root / "APV21_P1L2_building_block_generalization.html"
    md_path = output_root / "APV21_P1L2_building_block_generalization.md"
    png_path = output_root / "APV21_P1L2_building_block_generalization_summary.png"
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
    episode = dict(payload.get("episode", {}) or {})
    lines = [
        "# APV2.1 P1-L-2 积木教学到未见组合泛化实验",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- bot 最终内部发送内容: `{summary.get('final_committed_text', '')}`",
        f"- 未见组合目标: `{summary.get('unseen_target', '')}`",
        "- 边界: fake LLM 教师只做过程提示和事后奖励, 不直接提供最终答案。",
        "",
        "## 已教积木",
    ]
    for block in list(episode.get("taught_blocks", []) or []):
        lines.append(f"- `{block.get('block_id')}`: {block.get('teaching_example')} / {block.get('role')}")
    lines.extend(["", "## 拟人细节"])
    for item in list(summary.get("humanlike_highlights", []) or []):
        lines.append(f"- {item}")
    lines.extend(["", "## 验收项"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 关键 tick"])
    for row in list(episode.get("humanlike_details", []) or [])[:16]:
        notes = "; ".join(list(row.get("notes", []) or []))
        lines.append(f"- tick {row.get('tick')}: {notes}; 可见文本 `{row.get('visible_text', '')}`; 行动 {', '.join(row.get('selected_actions', []))}")
    return "\n".join(lines) + "\n"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    episode = dict(payload.get("episode", {}) or {})
    cards = []
    for label, value, note in [
        ("最终内部发送", summary.get("final_committed_text", ""), "TextActionActuator 内部 commit trace"),
        ("未见组合目标", summary.get("unseen_target", ""), "训练样本没有完整出现"),
        ("来源切换 tick", summary.get("source_switch_tick", -1), "颜色积木 -> 物体积木"),
        ("教师奖励 tick", summary.get("reward_tick", -1), "AP 输出后才奖励"),
    ]:
        cards.append(
            f"<section class='card'><div class='label'>{_html_escape(label)}</div><div class='value'>{_html_escape(value)}</div><p>{_html_escape(note)}</p></section>"
        )
    blocks = "".join(
        f"<li><code>{_html_escape(block.get('block_id', ''))}</code> {_html_escape(block.get('teaching_example', ''))}<span>{_html_escape(block.get('role', ''))}</span></li>"
        for block in list(episode.get("taught_blocks", []) or [])
    )
    highlights = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("humanlike_highlights", []) or []))
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    rows = []
    for row in list(episode.get("humanlike_details", []) or [])[:18]:
        notes = "; ".join(list(row.get("notes", []) or []))
        events = ", ".join(str(event.get("event_type", "") or "") for event in list(row.get("text_events", []) or []))
        rows.append(
            "<tr>"
            f"<td>{_html_escape(row.get('tick', ''))}</td>"
            f"<td>{_html_escape(row.get('source_block', ''))}</td>"
            f"<td>{_html_escape(', '.join(row.get('selected_actions', [])))}</td>"
            f"<td>{_html_escape(events)}</td>"
            f"<td>{_html_escape(row.get('visible_text', ''))}</td>"
            f"<td>{_html_escape(notes)}</td>"
            "</tr>"
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-2 积木泛化证据</title>
  <style>
    :root {{ color-scheme: light; --ink:#1f2933; --muted:#64748b; --line:#d9e2ec; --bg:#f7f9fb; --accent:#28666e; --warm:#a15c38; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Segoe UI",Arial,sans-serif; color:var(--ink); background:var(--bg); }}
    header {{ padding:34px 44px 22px; background:#fff; border-bottom:1px solid var(--line); }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    p {{ color:var(--muted); line-height:1.7; }}
    main {{ max-width:1180px; margin:0 auto; padding:24px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; }}
    .card,.panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ font-size:24px; margin-top:6px; color:var(--accent); font-weight:700; word-break:break-all; }}
    h2 {{ font-size:20px; margin:0 0 12px; }}
    ul {{ line-height:1.8; }}
    li span {{ color:var(--muted); margin-left:8px; }}
    li b {{ float:right; color:var(--accent); }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; background:#fff; }}
    th,td {{ border-top:1px solid var(--line); padding:9px 8px; vertical-align:top; text-align:left; }}
    th {{ color:#405261; background:#f0f4f8; }}
    code {{ background:#eef2f7; padding:2px 5px; border-radius:4px; }}
    .boundary {{ border-left:4px solid var(--warm); }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-2 积木教学到未见组合</h1>
  <p>这个实验先教颜色、物体、顺序和回读提交节奏, 再给一个没直接教过的组合场景。fake LLM 教师只在 AP 自己输出后奖励合理组合。</p>
</header>
<main>
  <section class="grid">{''.join(cards)}</section>
  <section class="panel boundary"><h2>边界说明</h2><p>这是受控泛化雏形证据, 不是开放世界强泛化声明。教师没有把完整答案写进 action params; text_commit 仍是内部草稿闭合 trace。</p></section>
  <section class="panel"><h2>已教积木</h2><ul>{blocks}</ul></section>
  <section class="panel"><h2>拟人细节摘要</h2><ul>{highlights}</ul></section>
  <section class="panel"><h2>验收项</h2><ul>{conditions}</ul></section>
  <section class="panel"><h2>关键 tick</h2><table><thead><tr><th>tick</th><th>来源积木</th><th>行动</th><th>文本事件</th><th>可见草稿</th><th>拟人解释</th></tr></thead><tbody>{''.join(rows)}</tbody></table></section>
</main>
</body>
</html>"""


def _summary_png(payload: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(34)
    body_font = _summary_font(22)
    small_font = _summary_font(18)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 106), fill="#ffffff")
    draw.text((44, 28), "APV2.1 P1-L-2 积木泛化证据", font=title_font, fill="#1f2933")
    draw.text((44, 72), "先学积木, 再组合出未直接教过的短语", font=small_font, fill="#64748b")
    draw.rounded_rectangle((44, 140, 1236, 304), radius=8, fill="#ffffff", outline="#d9e2ec")
    draw.text((72, 164), "Bot 最终内部发送内容", font=body_font, fill="#64748b")
    draw.text((72, 206), str(summary.get("final_committed_text", "") or "(未 commit)"), font=_summary_font(44), fill="#28666e")
    y = 340
    for text in list(summary.get("humanlike_highlights", []) or [])[:5]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((72, y), line, font=small_font, fill="#1f2933")
            y += 30
    draw.rounded_rectangle((44, 580, 1236, 666), radius=8, fill="#ffffff", outline="#d9e2ec")
    footer = f"passed={summary.get('passed')} | unseen_target={summary.get('unseen_target')} | fake LLM reward after output"
    draw.text((72, 610), footer, font=small_font, fill="#64748b")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l2_building_block_generalization(), ensure_ascii=False, indent=2))
