from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from core.action import ActionConsequencePlanner, TextActionActuator
from education import LLMTeacherConfig, SkillScaffoldController
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text


ROOT = Path(__file__).resolve().parents[1]
TEXT_ACTION_IDS = {
    "action::text_insert",
    "action::text_reread",
    "action::text_replace",
    "action::text_delete",
    "action::text_commit",
    "action::wait",
}
BAD_ENCODING_MARKERS = ("???", "娑?", "閿?", "鍐?", "鑴?", "鏂?", "楠?")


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


def _predicted_text_distribution(token: str = "", *, strength: float = 0.0, alternatives: list[tuple[str, float]] | None = None) -> list[dict]:
    rows: list[tuple[str, float]] = []
    if token:
        rows.append((token, float(strength)))
    rows.extend(list(alternatives or []))
    return [
        {
            "predicted_items": [
                {
                    "sa_label": f"text::{item_token}",
                    "display_text": item_token,
                    "virtual_energy": float(energy),
                }
                for item_token, energy in rows
                if item_token
            ]
        }
    ]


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
                "notes": list(row.get("notes", []) or [])[:26],
                "source": str(row.get("source", "") or ""),
            }
        )
    return rows


def _selected_ids(trace: dict) -> list[str]:
    return [str(row.get("action_id", "") or "") for row in list(trace.get("selected_actions", []) or [])]


def _script_for_tick(tick: int, *, with_slip: bool = True) -> dict:
    """Provide a learning environment, not a hard-coded reply.

    The environment supplies C* text predictions over time. The teacher may use
    only the currently strongest token. A deliberate one-token slip at tick 4
    creates the humanlike reread-and-revise opportunity.
    """

    if tick == 0:
        return {"token": "我", "strength": 0.86}
    if tick == 2:
        return {"token": "喜", "strength": 0.84}
    if tick == 4:
        return {"token": "欢", "strength": 0.83, "slip_token": "换" if with_slip else ""}
    if tick == 7:
        return {"token": "学", "strength": 0.82}
    if tick == 9:
        return {"token": "习", "strength": 0.80}
    if tick == 11:
        return {"token": "", "strength": 0.0, "alternatives": [("。", 0.18), ("呀", 0.16), ("呢", 0.14)]}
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
            params["reason"] = "teaching_probe_motor_slip"
            action["params"] = params
            action["notes"] = list(action.get("notes", []) or []) + ["teaching_probe_motor_slip"]
        rows.append(action)
    return rows


def _run_episode(
    *,
    planner: ActionConsequencePlanner,
    teacher: SkillScaffoldController,
    enabled: bool,
    label: str,
    tick_offset: int = 0,
    with_slip: bool = True,
    train_feedback: bool = True,
) -> dict:
    actuator = TextActionActuator(max_visible_buffer=32)
    if enabled:
        teacher.enable(strength=0.82)
    else:
        teacher.disable()
    rows = []
    committed_text = ""
    first_reread_tick = -1
    first_revision_tick = -1
    first_commit_tick = -1
    strength_start = teacher.trace()["effective_strength"]
    for local_tick in range(16):
        tick_index = tick_offset + local_tick
        script = _script_for_tick(local_tick, with_slip=with_slip)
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
                "correctness": 0.62,
                "grasp": 0.54,
                "pressure": 0.10,
                "dissonance": 0.42 if int(draft_context.get("mismatch_count", 0) or 0) > 0 else 0.04,
                "uncertainty": 0.18 if expected_text.get("ambiguity", 0.0) else 0.05,
            }
        }
        intervention = teacher.build_draft_intervention(
            tick_index=tick_index,
            draft_context=draft_context,
            expected_text=expected_text,
            cognitive_feelings=cognitive_feelings,
        )
        state_items.extend(list(intervention.get("state_items", []) or []))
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
            innate_action_biases=list(intervention.get("action_biases", []) or []),
        )
        selected_actions = list(action_trace.get("selected_actions", []) or [])
        selected_for_actuator = _inject_motor_slip(
            selected_actions,
            expected=str(script.get("token", "") or ""),
            slip=str(script.get("slip_token", "") or ""),
        )
        text_output = actuator.step(
            tick_index=tick_index,
            input_text="",
            selected_actions=selected_for_actuator,
            fast_cn=fast_cn,
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings=cognitive_feelings,
        )
        observed_feedback = _observed_feedback(selected_actions=selected_for_actuator, text_output=text_output)
        if train_feedback and selected_for_actuator:
            planner.record_feedback(selected_actions=selected_for_actuator, observed_feedback=observed_feedback)
        teacher_feedback = teacher.observe_step_result(
            selected_actions=selected_for_actuator,
            text_output=text_output,
            observed_feedback=observed_feedback,
        )
        events = [dict(event) for event in list(text_output.get("recent_events", []) or []) if isinstance(event, dict)]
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
                "expected_token": expected_text.get("token", ""),
                "expected_strength": expected_text.get("strength", 0.0),
                "teacher_enabled": bool(enabled),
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
                        for bias in list(intervention.get("action_biases", []) or [])
                    ],
                },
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
                "teacher_feedback": teacher_feedback,
            }
        )
    strength_end = teacher.trace()["effective_strength"]
    return {
        "label": label,
        "teacher_enabled": bool(enabled),
        "strength_start": strength_start,
        "strength_end": strength_end,
        "strength_drop": _round4(float(strength_start) - float(strength_end)),
        "rows": rows,
        "final_visible_text": rows[-1]["visible_text"] if rows else "",
        "committed_text": committed_text,
        "first_reread_tick": first_reread_tick,
        "first_revision_tick": first_revision_tick,
        "first_commit_tick": first_commit_tick,
        "action_counts": _action_counts(rows),
        "humanlike_details": _humanlike_details(rows),
    }


def _observed_feedback(*, selected_actions: list[dict], text_output: dict) -> dict:
    ids = {str(row.get("action_id", "") or "") for row in selected_actions or []}
    events = [str(event.get("event_type", "") or "") for event in list(text_output.get("recent_events", []) or []) if isinstance(event, dict)]
    reward = 0.12
    correctness = 0.16
    punishment = 0.0
    pressure = 0.05
    if "action::text_reread" in ids and "reread" in events:
        reward += 0.24
        correctness += 0.22
    if "action::text_replace" in ids and "replace" in events:
        reward += 0.28
        correctness += 0.26
    if "action::text_commit" in ids and "commit" in events:
        reward += 0.34
        correctness += 0.28
    if "action::text_insert" in ids and "insert" in events:
        reward += 0.12
        correctness += 0.10
    if ids and not events:
        punishment += 0.16
        pressure += 0.08
    return {
        "reward": _round4(reward),
        "punishment": _round4(punishment),
        "correctness": _round4(correctness),
        "pressure": _round4(pressure),
        "confidence": 0.72,
    }


def _action_counts(rows: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for row in rows:
        for action_id in list(row.get("selected_actions", []) or []):
            counts[str(action_id)] = counts.get(str(action_id), 0) + 1
    return counts


def _humanlike_details(rows: list[dict]) -> list[dict]:
    details = []
    for row in rows:
        events = list(row.get("text_events", []) or [])
        selected = list(row.get("selected_actions", []) or [])
        if not events and not selected:
            continue
        notes = []
        event_types = [str(event.get("event_type", "") or "") for event in events]
        if "insert" in event_types:
            notes.append("按当前后继预测写入一个字")
        if "reread" in event_types:
            notes.append("写完后回看自己的草稿")
        if "replace" in event_types or "revise" in event_types:
            notes.append("回读后发现局部不对并原地修正")
        if "commit" in event_types:
            notes.append("确认后进行内部提交")
        if "action::wait" in selected:
            notes.append("后继不清楚时停一下")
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


def _build_payload() -> dict:
    baseline_planner = _planner()
    baseline_teacher = SkillScaffoldController()
    baseline = _run_episode(
        planner=baseline_planner,
        teacher=baseline_teacher,
        enabled=False,
        label="baseline_without_teacher",
        tick_offset=0,
        with_slip=True,
        train_feedback=True,
    )

    trained_planner = _planner()
    trained_teacher = SkillScaffoldController()
    training = _run_episode(
        planner=trained_planner,
        teacher=trained_teacher,
        enabled=True,
        label="external_teacher_training",
        tick_offset=100,
        with_slip=True,
        train_feedback=True,
    )
    retention = _run_episode(
        planner=trained_planner,
        teacher=trained_teacher,
        enabled=False,
        label="teacher_off_retention",
        tick_offset=200,
        with_slip=False,
        train_feedback=False,
    )

    pass_conditions = {
        "external_teacher_generates_soft_biases": any(row["teacher_intervention"].get("action_biases") for row in training["rows"]),
        "insert_content_from_cstar": all(
            bias.get("params", {}).get("token", "") == row.get("expected_token", "")
            for row in training["rows"]
            for bias in list(row["teacher_intervention"].get("action_biases", []) or [])
            if bias.get("action_id") == "action::text_insert"
        ),
        "parameterized_replace_hint_visible": any(
            bias.get("action_id") == "action::text_replace" and "span" in bias.get("params", {}) and "new_text" in bias.get("params", {})
            for row in training["rows"]
            for bias in list(row["teacher_intervention"].get("action_biases", []) or [])
        ),
        "training_rereads_before_commit": 0 <= int(training["first_reread_tick"]) <= int(training["first_commit_tick"]),
        "training_revises_motor_slip": int(training["first_revision_tick"]) >= 0,
        "training_commits_internal_text": bool(training["committed_text"]),
        "strength_decays_after_success": float(training["strength_drop"]) > 0.0,
        "retention_commits_with_teacher_off": bool(retention["committed_text"]),
        "retention_has_reread": int(retention["first_reread_tick"]) >= 0,
        "teacher_off_has_no_biases": not any(row["teacher_intervention"].get("action_biases") for row in retention["rows"]),
        "retention_commit_beats_baseline": int(retention["first_commit_tick"]) >= 0
        and (
            int(baseline["first_commit_tick"]) < 0
            or int(retention["first_commit_tick"]) <= int(baseline["first_commit_tick"])
            or retention["action_counts"].get("action::text_commit", 0) > baseline["action_counts"].get("action::text_commit", 0)
        ),
        "final_text_visible_to_user": bool(training["committed_text"] or retention["committed_text"]),
        "commit_boundary_internal": True,
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    final_committed_text = str(retention["committed_text"] or training["committed_text"] or "")
    return {
        "schema_id": "p1l1_external_teacher_skill_scaffold_draft_commit/v2",
        "cognition_feedback": "experiment_only",
        "skill_id": SkillScaffoldController.DRAFT_SKILL_ID,
        "teacher_boundary": {
            "controller_location": "education.skill_scaffold",
            "ap_core_role": "generic education intervention receiver",
            "meaning": "teacher decides hints outside AP; AP consumes state_items/action_biases/feedback through normal cognition",
        },
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "humanlike_window_ticks": "5-10",
            "meaning": "writing, rereading, revision, and commit are judged as a short continuous episode, not a one-tick reflex",
        },
        "philosophy": {
            "soft_bias_only": "external teacher emits drive bias; planner and actuators still decide",
            "all_sa_first_class": "education_hint/action/text_action/feedback are observable SA, not excluded from the state field",
            "content_source": "insert and replace content comes from current C* expected token or recent mismatch record",
            "safety_boundary": "text_commit is internal draft closure in this prototype, not OS/network sending",
            "llm_teacher_role": "future LLM only acts as a detachable teacher using the same protocol",
        },
        "episodes": {
            "baseline_without_teacher": baseline,
            "external_teacher_training": training,
            "teacher_off_retention": retention,
        },
        "bot_final_internal_send": {
            "committed_text": final_committed_text,
            "source_episode": "teacher_off_retention" if retention["committed_text"] else "external_teacher_training",
            "meaning": "this is TextActionActuator internal commit trace, not real external network send",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "baseline_commit_tick": baseline["first_commit_tick"],
            "training_commit_tick": training["first_commit_tick"],
            "retention_commit_tick": retention["first_commit_tick"],
            "training_strength_drop": training["strength_drop"],
            "final_committed_text": final_committed_text,
            "humanlike_highlights": _public_highlights(training=training, retention=retention),
        },
    }


def _public_highlights(*, training: dict, retention: dict) -> list[str]:
    highlights = []
    if training.get("first_reread_tick", -1) >= 0:
        highlights.append(f"tick {training['first_reread_tick']}: 写完后先回读, 没有立刻发送。")
    if training.get("first_revision_tick", -1) >= 0:
        highlights.append(f"tick {training['first_revision_tick']}: 发现手滑字后局部 replace, 不是整句重写。")
    if training.get("first_commit_tick", -1) >= 0:
        highlights.append(f"tick {training['first_commit_tick']}: 回读确认后内部 commit。")
    if retention.get("committed_text"):
        highlights.append("关闭外部教师后仍能回读并 commit, 说明行动后果记忆留下了保持迹象。")
    return highlights


def run_p1l1_skill_scaffold_draft_commit(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l1_skill_scaffold_draft_commit"
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload()
    json_path = output_root / "p1l1_skill_scaffold_draft_commit_latest.json"
    html_path = output_root / "APV21_P1L1_skill_scaffold_draft_commit.html"
    md_path = output_root / "APV21_P1L1_skill_scaffold_draft_commit.md"
    png_path = output_root / "APV21_P1L1_skill_scaffold_summary.png"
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
    send = dict(payload.get("bot_final_internal_send", {}) or {})
    lines = [
        "# APV2.1 P1-L-1 外部教师教育协议: 草稿回读与内部提交实验",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- bot 最终内部发送内容: `{send.get('committed_text', '')}`",
        "- 边界: 这是内部 text_commit trace, 不是真实外部发送。",
        "- 教师边界: 技能脚手架位于 `education.skill_scaffold`, AP core 只接收通用 education_intervention。",
        "",
        "## 拟人细节",
    ]
    for item in list(summary.get("humanlike_highlights", []) or []):
        lines.append(f"- {item}")
    lines.extend(["", "## 验收项"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 关键 tick"])
    episode_titles = {
        "external_teacher_training": "外部教师开启: 成功教学流程",
        "teacher_off_retention": "教师关闭: 后天保持迹象",
        "baseline_without_teacher": "未教学对照",
    }
    ordered_episode_ids = ["external_teacher_training", "teacher_off_retention", "baseline_without_teacher"]
    episodes = dict(payload.get("episodes", {}) or {})
    for episode_id in ordered_episode_ids:
        episode = dict(episodes.get(episode_id, {}) or {})
        if not episode:
            continue
        lines.append(f"### {episode_titles.get(episode_id, episode_id)}")
        for row in list(episode.get("humanlike_details", []) or [])[:12]:
            notes = "; ".join(list(row.get("notes", []) or []))
            lines.append(f"- tick {row.get('tick')}: {notes}; 可见文本 `{row.get('visible_text', '')}`; 行动 {', '.join(row.get('selected_actions', []))}")
    return "\n".join(lines) + "\n"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    send = dict(payload.get("bot_final_internal_send", {}) or {})
    cards = []
    for label, value, note in [
        ("最终内部发送", send.get("committed_text", ""), "TextActionActuator 的内部 commit trace"),
        ("训练 commit tick", summary.get("training_commit_tick", -1), "外部教师扶着完成发送准备"),
        ("关闭后 commit tick", summary.get("retention_commit_tick", -1), "teacher off 后的保持迹象"),
        ("教师强度下降", summary.get("training_strength_drop", 0), "成功后 teacher hint 渐隐"),
    ]:
        cards.append(
            f"<section class='card'><div class='label'>{_html_escape(label)}</div><div class='value'>{_html_escape(value)}</div><p>{_html_escape(note)}</p></section>"
        )
    highlights = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("humanlike_highlights", []) or []))
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    episode_sections = []
    episode_titles = {
        "external_teacher_training": ("外部教师开启: 成功教学流程", "本轮主证据: 内容来自 C* 后继, 教师只扶回读、修订、commit 节奏。"),
        "teacher_off_retention": ("教师关闭: 后天保持迹象", "这里不再给 teacher bias, 只保留同一个 planner 的行动后果记忆。"),
        "baseline_without_teacher": ("未教学对照", "用于对比: 没有老师扶时, AP 可能更早 commit 或带着错字继续。"),
    }
    ordered_episode_ids = ["external_teacher_training", "teacher_off_retention", "baseline_without_teacher"]
    episodes = dict(payload.get("episodes", {}) or {})
    for episode_id in ordered_episode_ids:
        episode = dict(episodes.get(episode_id, {}) or {})
        if not episode:
            continue
        title, subtitle = episode_titles.get(episode_id, (episode_id, ""))
        rows = []
        for row in list(episode.get("humanlike_details", []) or [])[:18]:
            notes = "; ".join(list(row.get("notes", []) or []))
            events = ", ".join(str(event.get("event_type", "") or "") for event in list(row.get("text_events", []) or []))
            rows.append(
                "<tr>"
                f"<td>{_html_escape(row.get('tick', ''))}</td>"
                f"<td>{_html_escape(', '.join(row.get('selected_actions', [])))}</td>"
                f"<td>{_html_escape(events)}</td>"
                f"<td>{_html_escape(row.get('visible_text', ''))}</td>"
                f"<td>{_html_escape(notes)}</td>"
                "</tr>"
            )
        episode_sections.append(
            f"""
            <section class="panel">
              <h2>{_html_escape(title)}</h2>
              <p>{_html_escape(subtitle)}</p>
              <p>committed: <code>{_html_escape(episode.get('committed_text', ''))}</code>, reread tick: {episode.get('first_reread_tick')}, revision tick: {episode.get('first_revision_tick')}, commit tick: {episode.get('first_commit_tick')}</p>
              <table><thead><tr><th>tick</th><th>行动</th><th>文本事件</th><th>可见草稿</th><th>拟人解释</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
            </section>
            """
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-1 外部教师证据</title>
  <style>
    :root {{ color-scheme: light; --ink:#1f2933; --muted:#64748b; --line:#d9e2ec; --bg:#f7f9fb; --accent:#28666e; --warm:#b56a3c; }}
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
  <h1>APV2.1 P1-L-1 外部教师: 草稿回读再内部提交</h1>
  <p>这个页面展示 bot 最终内部发送了什么, 以及中间出现了哪些像人的写作细节。教师只给行动 drive 软偏置; 内容来自当前 C* 后继预测。</p>
</header>
<main>
  <section class="grid">{''.join(cards)}</section>
  <section class="panel boundary"><h2>安全与哲学边界</h2><p>text_commit 只是内部草稿闭合 trace, 不是真实 OS、网络或社交软件发送。外部教师位于 education 包; AP core 只接收 education_intervention 的状态项、行动软偏置和反馈。</p></section>
  <section class="panel"><h2>拟人细节摘要</h2><ul>{highlights}</ul></section>
  <section class="panel"><h2>验收项</h2><ul>{conditions}</ul></section>
  {''.join(episode_sections)}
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
    send = dict(payload.get("bot_final_internal_send", {}) or {})
    draw.rectangle((0, 0, 1280, 106), fill="#ffffff")
    draw.text((44, 28), "APV2.1 P1-L-1 外部教师证据", font=title_font, fill="#1f2933")
    draw.text((44, 72), "写一点、回读、局部修订、再内部 commit", font=small_font, fill="#64748b")
    draw.rounded_rectangle((44, 140, 1236, 300), radius=8, fill="#ffffff", outline="#d9e2ec")
    draw.text((72, 164), "Bot 最终内部发送内容", font=body_font, fill="#64748b")
    committed = str(send.get("committed_text", "") or "")
    draw.text((72, 205), committed or "(未 commit)", font=_summary_font(42), fill="#28666e")
    y = 336
    for text in list(summary.get("humanlike_highlights", []) or [])[:5]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((72, y), line, font=small_font, fill="#1f2933")
            y += 30
    draw.rounded_rectangle((44, 580, 1236, 666), radius=8, fill="#ffffff", outline="#d9e2ec")
    footer = f"passed={summary.get('passed')} | training_strength_drop={summary.get('training_strength_drop')} | internal commit only"
    draw.text((72, 610), footer, font=small_font, fill="#64748b")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l1_skill_scaffold_draft_commit(), ensure_ascii=False, indent=2))

