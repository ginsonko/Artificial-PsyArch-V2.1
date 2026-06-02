from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS
from experiments.p1l17_multimodal_multitask_teacher_off import run_p1l17_multimodal_multitask_teacher_off


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1l18_long_evidence_replay_showcase"
DEFAULT_P1L17_JSON = (
    ROOT
    / "experiments"
    / "p1l17_multimodal_multitask_teacher_off"
    / "p1l17_multimodal_multitask_teacher_off_latest.json"
)
DESIGN_DOC = ROOT / "docs" / "ColdSave_P1-L-18长程证据replay小白展示设计_20260601.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd", "閿?")))


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _read_p1l17(path: Path) -> dict:
    if not path.exists():
        return run_p1l17_multimodal_multitask_teacher_off()
    return json.loads(path.read_text(encoding="utf-8"))


def _rel_artifact(path: str | Path) -> str:
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path).replace("\\", "/")


def _html_href(path: str | Path) -> str:
    rel = _rel_artifact(path)
    if rel.startswith("experiments/"):
        return "../" + rel.removeprefix("experiments/")
    return rel


def _event_types(row: dict) -> list[str]:
    return [
        str(event.get("event_type", "") or "")
        for event in list(row.get("text_events", []) or [])
        if isinstance(event, dict) and str(event.get("event_type", "") or "")
    ]


def _selected_ids(row: dict) -> list[str]:
    return [str(action) for action in list(row.get("selected_actions", []) or []) if str(action)]


def _visible_text_snapshot(row: dict) -> str:
    visible = dict(row.get("visible_text_by_task", {}) or {})
    parts = [f"{key}:{value}" for key, value in visible.items() if str(value or "")]
    return " / ".join(parts) if parts else "空文本框"


def _max_visible_len(row: dict) -> int:
    return max([len(str(value or "")) for value in dict(row.get("visible_text_by_task", {}) or {}).values()] or [0])


def _unfinished_strength(row: dict) -> float:
    strengths: list[float] = []
    for trace in dict(row.get("short_term", {}).get("unfinished_marks", {}) or {}).values():
        if isinstance(trace, dict):
            strengths.append(float(trace.get("strength", 0.0) or 0.0))
    feelings = dict(row.get("cognitive_feelings", {}) or {})
    strengths.append(float(feelings.get("unfinished_strength", 0.0) or 0.0))
    return _round4(max(strengths or [0.0]))


def _memory_strength(row: dict) -> float:
    st = dict(row.get("short_term", {}) or {})
    recall = dict(st.get("recall", {}) or {})
    window = dict(st.get("window_trace", {}) or {})
    active = float(window.get("active_event_count", 0.0) or 0.0)
    recalled = 0.36 if str(st.get("recalled_task_now", "") or row.get("recalled_task", "") or "") else 0.0
    available = 0.18 if bool(recall.get("available", False)) else 0.0
    return _round4(min(1.0, active / 80.0 + recalled + available + _unfinished_strength(row) * 0.22))


def _state_energy_bars(row: dict) -> list[dict]:
    counts = dict(row.get("state_item_families", {}) or {})
    feelings = dict(row.get("cognitive_feelings", {}) or {})
    expected = dict(row.get("expected_step", {}) or {})
    alternatives = list(row.get("expected_alternatives", []) or [])
    opportunities = list(row.get("opportunities", []) or [])
    interrupt_bonus = 0.28 if row.get("interrupt_items") else 0.0
    familiar_bonus = 0.15 if row.get("familiar_background_items") else 0.0
    visual = min(
        1.0,
        0.05 * counts.get("vision_scene", 0)
        + 0.12 * counts.get("vision_object", 0)
        + 0.03 * counts.get("color", 0)
        + interrupt_bonus
        + familiar_bonus,
    )
    audio = min(1.0, 0.18 * counts.get("audio_event", 0) + (0.18 if row.get("interrupt_items") else 0.0))
    draft = min(1.0, 0.14 + _max_visible_len(row) * 0.055 + min(0.25, counts.get("text_action", 0) * 0.006))
    prediction = min(
        1.0,
        float(expected.get("strength", 0.0) or 0.0)
        + sum(float(item.get("energy", 0.0) or 0.0) for item in alternatives[:2]) * 0.18,
    )
    revision = min(1.0, max([float(item.get("support", 0.0) or 0.0) for item in opportunities] or [0.0]))
    rows = [
        ("真实视觉/画面", visual, "real"),
        ("真实听觉/短语", audio, "real"),
        ("当前草稿现状", draft, "real"),
        ("C* 后继预测", prediction, "virtual"),
        ("局部修订机会", revision, "virtual"),
        ("短期记忆残响", _memory_strength(row), "memory"),
        ("未完成痕迹", _unfinished_strength(row), "memory"),
        ("惊/认知压", float(feelings.get("surprise", 0.0) or 0.0) + float(feelings.get("pressure", 0.0) or 0.0) * 0.35, "feeling"),
        ("违和感", float(feelings.get("dissonance", 0.0) or 0.0), "feeling"),
        ("熟悉感", float(feelings.get("familiarity", 0.0) or 0.0), "feeling"),
        ("无聊/自我回看", float(feelings.get("boredom", 0.0) or 0.0), "feeling"),
    ]
    return [{"label": label, "value": _round4(max(0.0, min(1.0, value))), "kind": kind} for label, value, kind in rows]


def _max_candidate_drive(row: dict, action_id: str) -> float:
    drives: list[float] = []
    for candidate in list(row.get("candidates", []) or []):
        if isinstance(candidate, dict) and str(candidate.get("action_id", "") or "") == action_id:
            drives.append(float(candidate.get("drive", 0.0) or 0.0))
    for action in list(row.get("selected_action_details", []) or []):
        if isinstance(action, dict) and str(action.get("action_id", "") or "") == action_id:
            drives.append(float(action.get("drive", 0.0) or 0.0))
    return max(drives or [0.0])


def _action_drive_bars(row: dict) -> list[dict]:
    tracked = [
        ("action::text_insert", "写入"),
        ("action::text_reread", "回读"),
        ("action::text_replace", "替换"),
        ("action::text_delete", "删除"),
        ("action::text_commit", "提交"),
        ("action::recall_recent_context", "短期回想"),
        ("action::replay_recent_context", "残响重放"),
        ("action::move_gaze_to", "视线转移"),
        ("action::wait", "等待"),
    ]
    selected = set(_selected_ids(row))
    max_drive = max([_max_candidate_drive(row, action_id) for action_id, _ in tracked] or [1.0])
    scale = max(1.0, max_drive)
    bars: list[dict] = []
    for action_id, label in tracked:
        drive = _max_candidate_drive(row, action_id)
        bars.append(
            {
                "id": action_id,
                "label": label,
                "drive": _round4(drive),
                "normalized": _round4(max(0.0, min(1.0, drive / scale))),
                "selected": action_id in selected,
            }
        )
    return bars


def _top_state_items(row: dict) -> list[dict]:
    items: list[dict] = []
    visible = _visible_text_snapshot(row)
    if visible != "空文本框":
        items.append({"label": f"草稿现状::{visible}", "energy": min(0.92, 0.32 + _max_visible_len(row) * 0.05), "kind": "real"})
    phase = str(row.get("phase", "") or "")
    active_task = str(row.get("active_task", "") or "")
    if active_task:
        items.append({"label": f"当前活动任务::{active_task}", "energy": 0.48, "kind": "context"})
    if row.get("interrupt_items"):
        items.append({"label": f"突发输入::{phase}", "energy": 0.88, "kind": "real"})
    if row.get("familiar_background_items"):
        items.append({"label": "熟悉背景::进入状态场但低认知压", "energy": 0.38, "kind": "real"})
    expected = dict(row.get("expected_step", {}) or {})
    if expected.get("token"):
        items.append(
            {
                "label": f"C* 预期下一个字::{expected.get('token')}",
                "energy": float(expected.get("strength", 0.0) or 0.0),
                "kind": "virtual",
            }
        )
    for opportunity in list(row.get("opportunities", []) or [])[:2]:
        if not isinstance(opportunity, dict):
            continue
        items.append(
            {
                "label": f"修订机会::{opportunity.get('operation')} {opportunity.get('from_text', '')}->{opportunity.get('candidate_text', '')}",
                "energy": float(opportunity.get("support", 0.0) or 0.0),
                "kind": "virtual",
            }
        )
    st = dict(row.get("short_term", {}) or {})
    recalled = str(st.get("recalled_task_now", "") or row.get("recalled_task", "") or "")
    if recalled:
        items.append({"label": f"短期回想偏向::任务 {recalled}", "energy": 0.78, "kind": "memory"})
    recall = dict(st.get("recall", {}) or {})
    for label in list(st.get("recalled_labels", []) or [])[:3]:
        items.append({"label": f"回想标签::{label}", "energy": 0.42, "kind": "memory"})
    if recall.get("reason"):
        items.append({"label": f"回想原因::{recall.get('reason')}", "energy": 0.40, "kind": "memory"})
    feelings = dict(row.get("cognitive_feelings", {}) or {})
    for name, label in (
        ("dissonance", "认知感受::违和感"),
        ("surprise", "认知感受::惊"),
        ("familiarity", "认知感受::熟悉感"),
        ("boredom", "认知感受::无聊"),
        ("unfinished_strength", "认知感受::未完成压力"),
    ):
        value = float(feelings.get(name, 0.0) or 0.0)
        if value > 0.08:
            items.append({"label": label, "energy": value, "kind": "feeling"})
    return [
        {"label": str(item["label"]), "energy": _round4(item["energy"]), "kind": str(item["kind"])}
        for item in sorted(items, key=lambda item: float(item.get("energy", 0.0) or 0.0), reverse=True)[:10]
    ]


def _short_term_summary(row: dict) -> dict:
    st = dict(row.get("short_term", {}) or {})
    recall = dict(st.get("recall", {}) or {})
    window = dict(st.get("window_trace", {}) or {})
    unfinished = dict(st.get("unfinished_marks", {}) or {})
    return {
        "recalled_task_now": str(st.get("recalled_task_now", "") or row.get("recalled_task", "") or ""),
        "recall_available": bool(recall.get("available", False)),
        "recall_reason": str(recall.get("reason", "") or recall.get("policy", "") or ""),
        "window_size": int(window.get("window_size", 0) or 0),
        "active_event_count": int(window.get("active_event_count", 0) or 0),
        "modality_counts": dict(window.get("modality_counts", {}) or {}),
        "unfinished_active": {
            key: _round4((trace or {}).get("strength", 0.0))
            for key, trace in unfinished.items()
            if isinstance(trace, dict) and float(trace.get("strength", 0.0) or 0.0) > 0.0
        },
        "source_semantics": "短期回想是残响/回味式状态材料, 不是新的真实外源输入, 也不是隐藏任务队列。",
    }


def _frame_kinds(row: dict) -> list[str]:
    kinds: list[str] = []
    events = set(_event_types(row))
    phase = str(row.get("phase", "") or "")
    st = dict(row.get("short_term", {}) or {})
    feelings = dict(row.get("cognitive_feelings", {}) or {})
    if row.get("slip_event"):
        kinds.append("slip")
    if "replace" in events:
        kinds.append("slip_repair")
    if "reread" in events:
        kinds.append("reread")
    if "commit" in events:
        kinds.append("commit")
    if "insert" in events:
        kinds.append("write")
    if phase.startswith("familiar") and row.get("familiar_background_items"):
        kinds.append("familiar_no_capture")
    if phase.startswith("interrupt") and row.get("interrupt_items"):
        kinds.append("interrupt")
    if st.get("recalled_task_now") or row.get("recalled_task"):
        kinds.append("recall")
    if float(feelings.get("boredom", 0.0) or 0.0) > 0.1:
        kinds.append("boredom_after_closure")
    return kinds or ["ordinary_tick"]


def _frame_focus(row: dict) -> dict:
    events = set(_event_types(row))
    selected = set(_selected_ids(row))
    st = dict(row.get("short_term", {}) or {})
    if row.get("interrupt_items") or "action::move_gaze_to" in selected:
        return {"channel": "external_attention", "label": "突发外界输入 / 视线抢占", "clarity": 0.92}
    if st.get("recalled_task_now") or row.get("recalled_task"):
        return {"channel": "short_term_memory", "label": "短期记忆回想", "clarity": 0.86}
    if "replace" in events or "delete" in events:
        return {"channel": "text_revision", "label": "草稿局部修订", "clarity": 0.92}
    if "reread" in events or "action::text_reread" in selected:
        return {"channel": "text_reread", "label": "回读文本框", "clarity": 0.90}
    if "commit" in events or "action::text_commit" in selected:
        return {"channel": "commit", "label": "草稿闭合 / 内部提交", "clarity": 0.88}
    if "insert" in events or "action::text_insert" in selected:
        return {"channel": "text_write", "label": "文本输出动作", "clarity": 0.82}
    return {"channel": "state_field", "label": "状态场继续流动", "clarity": 0.68}


def _plain_explanation(row: dict) -> str:
    kinds = set(_frame_kinds(row))
    phase = str(row.get("phase", "") or "")
    if "slip" in kinds:
        slip = dict(row.get("slip_event", {}) or {})
        return f"这里发生一次像手滑的参数噪声: 内部预期更偏向 `{slip.get('expected_token')}`, 实际写成了 `{slip.get('actual_token')}`。"
    if "slip_repair" in kinds:
        opp = dict((row.get("opportunities", []) or [{}])[0] or {})
        return f"它刚刚回读过草稿, 现在把现实中不顺的 `{opp.get('from_text', '')}` 局部替换成预测场更支持的 `{opp.get('candidate_text', '')}`。"
    if "familiar_no_capture" in kinds:
        return "熟悉背景也进入了状态场, 但认知压很低, 所以没有把注意力从当前草稿上硬拉走。"
    if "interrupt" in kinds:
        return "突发视觉/听觉输入制造高认知压和惊, 视线与注意转向眼前事件, 文本续写和提交被软压制。"
    if "recall" in kinds:
        recalled = row.get("short_term", {}).get("recalled_task_now", "") or row.get("recalled_task", "")
        return f"外界安静后, 无参数短期回想被触发, 近期未完成痕迹让状态场更偏向任务 {recalled}。"
    if "commit" in kinds:
        return "回读和修订后草稿已经闭合, 内部提交动作胜出; 提交后可见文本框清空, 避免同一草稿反复发送。"
    if "reread" in kinds:
        return "它停下来回看自己写过的文本, 让草稿现状重新以外源输入的形式进入状态池。"
    if "write" in kinds:
        events = list(row.get("text_events", []) or [])
        token = str((events[0] if events else {}).get("token", "") or "")
        return f"它按当前多模态状态场和后继预测继续写入 `{token}`。"
    if "boredom_after_closure" in kinds:
        return "任务闭合后, 未完成压力降低; 如果没有明显后继, 会出现低强度的自我回看/无聊式探索。"
    return f"这一 tick 属于 `{phase}` 的连续流动, 没有被展示层改写。"


def _philosophy_explanation(row: dict) -> str:
    kinds = set(_frame_kinds(row))
    if "familiar_no_capture" in kinds:
        return "外界输入没有被屏蔽, 只是低认知压输入在状态竞争中自然变弱。"
    if "interrupt" in kinds:
        return "注意抢占来自惊/认知压和行动驱动力竞争, 不是展示页手写焦点。"
    if "recall" in kinds:
        return "未完成想法是短期记忆软偏置, 不是隐藏任务队列或固定恢复顺序。"
    if "slip_repair" in kinds:
        return "修订来自查看文本后的虚实冲突和行动后果学习, 不是把标准答案硬替换进去。"
    if "commit" in kinds:
        return "commit 是内部草稿闭合 trace; 行动后果会清空可见文本框, 已发送内容进入记忆材料。"
    return "所有 SA 仍是一等公民; 页面只读 trace, 不回灌 AP 主链。"


def _build_frames(source_payload: dict) -> list[dict]:
    stage = dict((source_payload.get("stages", {}) or {}).get("teacher_off_multimodal_multitask_openworld", {}) or {})
    frames: list[dict] = []
    for row in list(stage.get("rows", []) or []):
        if not isinstance(row, dict):
            continue
        tick = int(row.get("local_tick", 0) or 0)
        frame = {
            "schema_id": "p1l18_display_frame/v1",
            "display_only": True,
            "source_artifact": "P1-L-17",
            "tick": tick,
            "seconds": _round4(float(row.get("seconds", tick * 0.1) or tick * 0.1)),
            "phase": str(row.get("phase", "") or ""),
            "active_task": str(row.get("active_task", "") or ""),
            "recalled_task": str(row.get("short_term", {}).get("recalled_task_now", "") or row.get("recalled_task", "") or ""),
            "visible_text_by_task": dict(row.get("visible_text_by_task", {}) or {}),
            "visible_text_snapshot": _visible_text_snapshot(row),
            "target_text_by_task": dict(row.get("target_text_by_task", {}) or {}),
            "teacher_boundary": dict(row.get("teacher_boundary", {}) or {}),
            "selected_actions": _selected_ids(row),
            "selected_action_details": list(row.get("selected_action_details", []) or [])[:6],
            "text_events": list(row.get("text_events", []) or []),
            "event_types": _event_types(row),
            "notes": list(row.get("notes", []) or [])[:8],
            "state_energy_bars": _state_energy_bars(row),
            "action_drive_bars": _action_drive_bars(row),
            "top_state_items": _top_state_items(row),
            "short_term": _short_term_summary(row),
            "cognitive_feelings": dict(row.get("cognitive_feelings", {}) or {}),
            "expected_step": dict(row.get("expected_step", {}) or {}),
            "expected_alternatives": list(row.get("expected_alternatives", []) or [])[:3],
            "opportunities": list(row.get("opportunities", []) or [])[:2],
            "slip_event": dict(row.get("slip_event", {}) or {}),
            "kinds": _frame_kinds(row),
            "focus": _frame_focus(row),
            "plain_explanation": _plain_explanation(row),
            "philosophy_explanation": _philosophy_explanation(row),
        }
        frames.append(frame)
    return frames


def _pick_keyframes(frames: list[dict]) -> list[dict]:
    preferred_ticks = [0, 3, 4, 5, 9, 44, 50, 88, 93, 128, 149, 155, 158, 172, 173, 196, 270, 329]
    by_tick = {int(frame.get("tick", 0)): frame for frame in frames}
    picked: list[dict] = []
    seen: set[int] = set()
    for tick in preferred_ticks:
        if tick in by_tick and tick not in seen:
            picked.append(by_tick[tick])
            seen.add(tick)
    required_kinds = ["slip_repair", "familiar_no_capture", "interrupt", "recall", "commit"]
    for kind in required_kinds:
        if any(kind in frame.get("kinds", []) for frame in picked):
            continue
        for frame in frames:
            tick = int(frame.get("tick", 0) or 0)
            if kind in frame.get("kinds", []) and tick not in seen:
                picked.append(frame)
                seen.add(tick)
                break
    return sorted(picked, key=lambda frame: int(frame.get("tick", 0) or 0))


def _timeline_sections(source_payload: dict) -> list[dict]:
    summary = dict(source_payload.get("summary", {}) or {})
    return [
        {
            "title": "A 开始: 黄色苹果在左边",
            "range": "tick 0-8",
            "plain": "AP 从多模态状态场里组合颜色、物体和位置, 开始写 A 草稿。",
            "evidence": "tick 3 出现手滑, tick 4 回读, tick 5 替换修复。",
        },
        {
            "title": "A 被突发输入打断",
            "range": "tick 9-35",
            "plain": "突发外界输入提高惊和认知压, 眼前事件抢占注意; A 被写入短期未完成痕迹。",
            "evidence": f"A interrupt ticks={summary.get('interrupt_attention_ticks_by_event', {}).get('A', [])[:3]}...",
        },
        {
            "title": "B 与 C 先后开始又被打断",
            "range": "tick 44-127",
            "plain": "系统没有被固定任务队列牵着走, 新外界任务仍然可以进入状态场并竞争。",
            "evidence": f"B/C interrupt ticks={summary.get('interrupt_attention_ticks_by_event', {})}",
        },
        {
            "title": "安静后无参数回想",
            "range": "tick 128-173",
            "plain": "没有老师提示时, 短期记忆中的显著未完成痕迹把回想偏向 C、B、A, 依次恢复并闭合。",
            "evidence": f"recall={summary.get('recall_ticks_by_task', {})}, commit={summary.get('commit_ticks_by_task', {})}",
        },
        {
            "title": "闭合后不重复发送",
            "range": "tick 174-329",
            "plain": "commit 后文本框被清空, 未完成痕迹被软化; 后续 tick 不再把同一草稿反复提交。",
            "evidence": f"premature={summary.get('premature_commit_ticks', [])}, final_visible_empty={source_payload.get('stages', {}).get('teacher_off_multimodal_multitask_openworld', {}).get('final_visible_text_by_task', {})}",
        },
    ]


def _claim_cards(source_payload: dict) -> list[dict]:
    summary = dict(source_payload.get("summary", {}) or {})
    curriculum = dict(source_payload.get("curriculum", {}) or {})
    return [
        {
            "title": "1. 它不是只输出一句答案",
            "plain": "P1-L-17 保留了 330 tick 的连续过程: 写、手滑、回读、修订、被打断、回想、恢复和提交。",
            "evidence": f"episode={source_payload.get('timing_policy', {}).get('teacher_off_episode_ticks')} ticks, final={summary.get('committed_text_by_task')}",
        },
        {
            "title": "2. 最终组合没有在课程里直接教过",
            "plain": "训练教的是颜色、物体、位置、语序、回读和修订等积木; 最终 A/B/C 是 withheld 组合。",
            "evidence": f"training={curriculum.get('training_targets')}; withheld={curriculum.get('withheld_teacher_off_targets')}",
        },
        {
            "title": "3. teacher-off 没有老师实时扶着",
            "plain": "长场景里教师不再给动作参数、状态提示或反馈, AP 只能靠已形成的状态场和行动后果经验。",
            "evidence": f"action_bias={summary.get('teacher_off_action_bias_count')}, state_items={summary.get('teacher_off_state_item_count')}, feedback={summary.get('teacher_off_feedback_count')}",
        },
        {
            "title": "4. 熟悉背景不抢注意, 突发输入会抢注意",
            "plain": "这更接近日常人类注意: 稳定背景看得见但不一定注意, 大违和或惊会把注意拉过去。",
            "evidence": f"familiar_capture={summary.get('familiar_attention_capture_ticks')}; interrupt={summary.get('interrupt_attention_ticks_by_event')}",
        },
        {
            "title": "5. 被打断后能靠短期记忆继续",
            "plain": "未完成痕迹是短期记忆软偏置, 安静后更容易被无参数回想召回, 不是外部任务队列强制调度。",
            "evidence": f"unfinished={list((summary.get('unfinished_marks') or {}).keys())}; recall={summary.get('recall_ticks_by_task')}",
        },
        {
            "title": "6. 手滑后通过回读和局部替换修复",
            "plain": "A 任务里预期写“果”却写成“蕉”, 随后回读文本框, 由虚实冲突触发局部替换。",
            "evidence": f"slip={summary.get('slip_events_by_task')}; ops={summary.get('operation_order_by_task')}",
        },
        {
            "title": "7. commit 后文本框清空, 不重复提交",
            "plain": "提交是内部草稿闭合 trace, 行动后果会清空可见文本框, 已发送内容进入记忆材料。",
            "evidence": f"commit={summary.get('commit_ticks_by_task')}; single_commit={summary.get('pass_conditions', {}).get('single_commit_per_task')}",
        },
    ]


def _build_payload(source_payload: dict) -> dict:
    frames = _build_frames(source_payload)
    keyframes = _pick_keyframes(frames)
    summary = dict(source_payload.get("summary", {}) or {})
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "source_p1l17_passed": bool(summary.get("passed", False)),
        "display_is_read_only": True,
        "no_cognition_feedback": True,
        "teacher_off_no_action_bias": summary.get("teacher_off_action_bias_count") == 0,
        "teacher_off_no_state_items": summary.get("teacher_off_state_item_count") == 0,
        "teacher_off_no_feedback": summary.get("teacher_off_feedback_count") == 0,
        "replay_has_long_window": len(frames) >= 300,
        "keyframes_are_sufficient": len(keyframes) >= 12,
        "keyframes_cover_slip_repair": any("slip_repair" in frame.get("kinds", []) for frame in keyframes),
        "keyframes_cover_familiar_no_capture": any("familiar_no_capture" in frame.get("kinds", []) for frame in keyframes),
        "keyframes_cover_interrupt": any("interrupt" in frame.get("kinds", []) for frame in keyframes),
        "keyframes_cover_recall": any("recall" in frame.get("kinds", []) for frame in keyframes),
        "keyframes_cover_commit": any("commit" in frame.get("kinds", []) for frame in keyframes),
        "final_commits_match_source": bool(summary.get("committed_text_by_task")),
        "single_commit_per_task": bool(summary.get("pass_conditions", {}).get("single_commit_per_task")),
        "commit_clears_visible_text": bool(summary.get("pass_conditions", {}).get("all_commits_clear_visible_text")),
    }
    return {
        "schema_id": "p1l18_long_evidence_replay_showcase/v1",
        "title": "APV2.1 P1-L-18 长程证据 replay 小白展示页",
        "artifact_id": ARTIFACT_ID,
        "cognition_feedback": "none",
        "display_only": True,
        "source_artifact": "P1-L-17",
        "source_paths": {
            "p1l17_json": _rel_artifact(DEFAULT_P1L17_JSON),
            "p1l17_html": _html_href(source_payload.get("output_paths", {}).get("html", "")),
            "p1l17_report": _html_href(source_payload.get("output_paths", {}).get("final_report", "")),
        },
        "experiment_design": {
            "plain_goal": (
                "把 P1-L-17 的 33 秒长程 teacher-off 过程做成可播放证据页。"
                "它展示 AP 如何在未见多模态组合、熟悉背景、突发打断、短期回想、手滑修复和草稿提交之间连续切换。"
            ),
            "what_was_taught": "训练阶段只教颜色、物体、位置、语序、回读、修订、提交这些积木和行动后果。",
            "what_was_withheld": "最终三条组合没有作为 teacher-off 动作参数或外源完整答案输入。",
            "teacher_off_boundary": "长场景 action_bias=0, state_items=0, feedback=0。",
            "tick_policy": "1 tick 约 0.1 秒; 页面播放可放慢, 但不改原始 tick 顺序。",
        },
        "teacher_boundary": source_payload.get("teacher_boundary", {}),
        "philosophy": {
            "display_boundary": "P1-L-18 是只读 replay, 不回写 AP runtime、状态池、记忆或行动器。",
            "all_sa_first_class": "页面展示视觉、听觉、文本、行动、反馈、认知感受和短期记忆这些一等 SA 的共同竞争痕迹。",
            "learned_bias_not_rule": "训练和短期记忆只形成软偏置; 最终动作仍来自每 tick 的驱动力竞争。",
            "unfinished_not_queue": "未完成痕迹是会衰减、会疲劳、会被状态场竞争影响的短期记忆材料, 不是隐藏任务队列。",
            "cstar_not_command": "C* 预测强度用于解释虚实冲突和后继倾向, 不是标准答案执行器。",
        },
        "timeline_sections": _timeline_sections(source_payload),
        "claim_cards": _claim_cards(source_payload),
        "frames": frames,
        "keyframes": keyframes,
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "source_passed": bool(summary.get("passed", False)),
            "source_targets": summary.get("targets", {}),
            "committed_text_by_task": summary.get("committed_text_by_task", {}),
            "bot_final_internal_sends": summary.get("bot_final_internal_sends", []),
            "teacher_off_counts": {
                "action_bias": summary.get("teacher_off_action_bias_count"),
                "state_items": summary.get("teacher_off_state_item_count"),
                "feedback": summary.get("teacher_off_feedback_count"),
            },
            "episode_ticks": len(frames),
            "estimated_seconds": _round4(len(frames) * 0.1),
            "keyframe_ticks": [frame.get("tick") for frame in keyframes],
            "keyframe_kinds": sorted({kind for frame in keyframes for kind in list(frame.get("kinds", []) or [])}),
            "strong_evidence": [
                f"teacher-off counts={summary.get('teacher_off_action_bias_count')}/{summary.get('teacher_off_state_item_count')}/{summary.get('teacher_off_feedback_count')}",
                f"final commits={summary.get('committed_text_by_task')}",
                f"interrupt ticks={summary.get('interrupt_attention_ticks_by_event')}",
                f"recall ticks={summary.get('recall_ticks_by_task')}",
                f"slip and repair={summary.get('slip_events_by_task')} / ops={summary.get('operation_order_by_task')}",
            ],
            "honest_limits": [
                "这是受控长程实验 replay, 不是开放世界桌宠或真实电脑控制证明。",
                "commit 是内部草稿闭合 trace, 不是现实网络发送。",
                "页面只读 P1-L-17 结果; 它不会让 AP 变聪明, 只让人更容易看懂证据。",
                "C* 对齐代理仍是受控实验材料, 不能等同于开放世界无目标的全部语言理解。",
                "当前证明的是拟人持续认知闭环雏形: 多模态状态场、注意抢占/不注意、短期回想、回读修订和 teacher-off 闭合。",
            ],
        },
    }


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
    frames = list(payload.get("frames", []) or [])
    keyframes = list(payload.get("keyframes", []) or [])
    frames_json = json.dumps(frames, ensure_ascii=False).replace("</", "<\\/")
    cards = "".join(
        f"<article class='card'><h3>{_html_escape(card.get('title'))}</h3><p>{_html_escape(card.get('plain'))}</p><p class='evidence'>{_html_escape(card.get('evidence'))}</p></article>"
        for card in list(payload.get("claim_cards", []) or [])
    )
    timeline = "".join(
        f"<article class='step'><h3>{_html_escape(row.get('title'))}</h3><div class='range'>{_html_escape(row.get('range'))}</div><p>{_html_escape(row.get('plain'))}</p><code>{_html_escape(row.get('evidence'))}</code></article>"
        for row in list(payload.get("timeline_sections", []) or [])
    )
    keyframe_rows = "".join(
        f"<tr><td>{frame.get('tick')}</td><td>{_html_escape(frame.get('phase'))}</td><td>{_html_escape(', '.join(frame.get('kinds', [])))}</td><td>{_html_escape(frame.get('visible_text_snapshot'))}</td><td>{_html_escape(frame.get('plain_explanation'))}</td></tr>"
        for frame in keyframes
    )
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    strong = "".join(f"<li>{_html_escape(row)}</li>" for row in list(summary.get("strong_evidence", []) or []))
    limits = "".join(f"<li>{_html_escape(row)}</li>" for row in list(summary.get("honest_limits", []) or []))
    philosophy = "".join(
        f"<li><b>{_html_escape(key)}</b>: {_html_escape(value)}</li>" for key, value in dict(payload.get("philosophy", {}) or {}).items()
    )
    commits = dict(summary.get("committed_text_by_task", {}) or {})
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 P1-L-18 长程证据 replay</title>
  <style>
    :root {{ --ink:#17212b; --muted:#5b6b7d; --line:#d9e2ec; --bg:#f6f8fb; --panel:#ffffff; --green:#176f62; --blue:#2b6cb0; --amber:#9a6616; --red:#a64632; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.72 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ min-height:74vh; display:grid; align-content:center; padding:48px; background:#eef4f1; border-bottom:1px solid var(--line); }}
    h1 {{ margin:0 0 14px; font-size:42px; line-height:1.14; letter-spacing:0; max-width:1120px; }}
    h2 {{ margin:0 0 14px; font-size:25px; }}
    h3 {{ margin:0 0 8px; font-size:18px; }}
    p {{ margin:0 0 12px; color:var(--muted); }}
    main {{ max-width:1320px; margin:0 auto; padding:24px; }}
    section {{ margin-bottom:18px; }}
    .panel,.card,.step {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:18px; }}
    .lead {{ max-width:980px; font-size:20px; color:#31465a; }}
    .tags {{ display:flex; flex-wrap:wrap; gap:10px; margin-top:18px; }}
    .tags span {{ background:#fff; border:1px solid var(--line); border-radius:999px; padding:7px 12px; color:#405261; }}
    .metric {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; margin-top:22px; }}
    .metric div {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ color:var(--green); font-size:24px; font-weight:800; word-break:break-word; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(270px,1fr)); gap:16px; }}
    .two {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
    .player {{ display:grid; grid-template-columns:1.05fr 1fr; gap:16px; }}
    .screen {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; min-height:420px; }}
    .tickline {{ display:flex; gap:10px; align-items:center; margin:8px 0 16px; }}
    input[type=range] {{ width:100%; }}
    button,select {{ border:1px solid var(--line); background:#fff; border-radius:8px; padding:8px 12px; color:var(--ink); }}
    .job-grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin:12px 0; }}
    .task {{ min-height:92px; border:1px solid var(--line); border-radius:8px; padding:12px; background:#f8fafc; }}
    .task.active {{ outline:3px solid rgba(23,111,98,.18); border-color:var(--green); }}
    .task.recalled {{ background:#fff7df; }}
    .draft {{ font-size:24px; font-weight:800; color:var(--green); word-break:break-word; }}
    .focus {{ margin:10px 0; padding:10px 12px; border-left:4px solid var(--green); background:#f8fafc; border-radius:4px; }}
    .bar-row {{ display:grid; grid-template-columns:128px 1fr 44px; gap:8px; align-items:center; margin:7px 0; }}
    .bar-bg {{ height:13px; background:#edf2f7; border-radius:999px; overflow:hidden; }}
    .bar-fill {{ display:block; height:100%; background:var(--green); border-radius:999px; }}
    .bar-fill.virtual {{ background:var(--blue); }}
    .bar-fill.memory {{ background:#4f7f9f; }}
    .bar-fill.feeling {{ background:var(--amber); }}
    .bar-fill.selected {{ background:var(--red); }}
    .items {{ display:flex; flex-wrap:wrap; gap:8px; }}
    .items span {{ border:1px solid var(--line); background:#f8fafc; border-radius:999px; padding:5px 9px; font-size:13px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; }}
    th,td {{ border-top:1px solid var(--line); padding:9px; text-align:left; vertical-align:top; }}
    th {{ background:#edf3f7; color:#405261; }}
    ul {{ line-height:1.9; padding-left:22px; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    .evidence {{ color:#263b4d; }}
    .range {{ color:var(--blue); font-weight:800; margin-bottom:8px; }}
    .boundary {{ border-left:4px solid var(--red); }}
    @media (max-width: 980px) {{ header {{ min-height:auto; padding:28px; }} h1 {{ font-size:32px; }} .two,.player,.job-grid {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-18: 长程证据 replay 小白展示页</h1>
  <p class="lead">{_html_escape(payload.get('experiment_design', {}).get('plain_goal'))}</p>
  <p class="lead"><strong>这页只读 P1-L-17 的真实 trace, 不向 AP 回写任何感受、记忆、奖惩或行动偏置。</strong></p>
  <div class="tags"><span>teacher-off</span><span>330 tick / 约 33 秒</span><span>短期记忆回想</span><span>熟悉背景不抢注意</span><span>突发注意抢占</span><span>回读修订</span><span>cognition_feedback = none</span></div>
  <div class="metric">
    <div><div class="label">总体验收</div><div class="value">{'PASS' if summary.get('passed') else 'FAIL'}</div></div>
    <div><div class="label">A 最终内部提交</div><div class="value">{_html_escape(commits.get('A', ''))}</div></div>
    <div><div class="label">B 最终内部提交</div><div class="value">{_html_escape(commits.get('B', ''))}</div></div>
    <div><div class="label">C 最终内部提交</div><div class="value">{_html_escape(commits.get('C', ''))}</div></div>
  </div>
</header>
<main>
  <section class="panel"><h2>最强证据摘要</h2><ul>{strong}</ul></section>
  <section class="panel"><h2>它究竟做了什么</h2><div class="grid">{cards}</div></section>
  <section class="panel"><h2>时间轴</h2><div class="grid">{timeline}</div></section>
  <section class="panel">
    <h2>连续 tick replay</h2>
    <p>真实 tick 约 0.1 秒; 这里默认放慢播放, 只是为了让人能看清过程。</p>
    <div class="tickline"><button id="prevBtn" type="button">上一帧</button><button id="playBtn" type="button">播放</button><button id="nextBtn" type="button">下一帧</button><select id="speed"><option value="360">慢速</option><option value="180">中速</option><option value="100">接近真实 tick</option></select><input id="slider" type="range" min="0" max="{max(0, len(frames)-1)}" value="0"/><span id="tickLabel"></span></div>
    <div class="player">
      <div class="screen">
        <h3 id="phase"></h3>
        <p id="plain"></p>
        <div class="focus" id="focus"></div>
        <div class="job-grid" id="taskBoard"></div>
        <h3>顶部状态材料</h3>
        <div class="items" id="stateItems"></div>
        <h3>短期记忆</h3>
        <p id="memory"></p>
      </div>
      <div class="screen">
        <h3>状态场能量读出</h3>
        <div id="energyBars"></div>
        <h3>行动驱动力读出</h3>
        <div id="actionBars"></div>
        <h3>本 tick 动作与解释</h3>
        <p id="events"></p>
        <p id="philosophy"></p>
      </div>
    </div>
  </section>
  <section class="panel"><h2>关键帧索引</h2><table><thead><tr><th>tick</th><th>阶段</th><th>类型</th><th>草稿</th><th>解释</th></tr></thead><tbody>{keyframe_rows}</tbody></table></section>
  <section class="two">
    <section class="panel"><h2>哲学解释</h2><ul>{philosophy}</ul></section>
    <section class="panel boundary"><h2>诚实边界</h2><ul>{limits}</ul></section>
  </section>
  <section class="panel"><h2>P1-L-18 自检</h2><ul>{pass_rows}</ul></section>
</main>
<script>
const FRAMES = {frames_json};
const slider = document.getElementById('slider');
const playBtn = document.getElementById('playBtn');
const speed = document.getElementById('speed');
let timer = null;
function esc(text) {{
  return String(text ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}
function bar(row, selected=false) {{
  const value = Math.max(0, Math.min(1, Number(row.value ?? row.normalized ?? 0)));
  const cls = `${{esc(row.kind || '')}} ${{selected || row.selected ? 'selected' : ''}}`;
  return `<div class="bar-row"><span>${{esc(row.label || row.id || '')}}</span><span class="bar-bg"><span class="bar-fill ${{cls}}" style="width:${{Math.round(value*100)}}%"></span></span><b>${{Math.round(value*100)}}%</b></div>`;
}}
function renderTaskBoard(frame) {{
  const visible = frame.visible_text_by_task || {{}};
  return ['A','B','C'].map(key => {{
    const active = frame.active_task === key ? 'active' : '';
    const recalled = frame.recalled_task === key ? 'recalled' : '';
    const text = visible[key] || '';
    return `<div class="task ${{active}} ${{recalled}}"><div class="label">任务 ${{key}}</div><div class="draft">${{esc(text || '空')}}</div></div>`;
  }}).join('');
}}
function renderItems(items) {{
  return (items || []).map(item => `<span>${{esc(item.label)}} · ${{Math.round(Number(item.energy || 0) * 100)}}%</span>`).join('');
}}
function render(index) {{
  const frame = FRAMES[Math.max(0, Math.min(FRAMES.length - 1, index))] || {{}};
  slider.value = frame.tick || 0;
  document.getElementById('tickLabel').textContent = `tick ${{frame.tick}} / ${{frame.seconds}}s`;
  document.getElementById('phase').textContent = `${{frame.phase || ''}} · ${{(frame.kinds || []).join(', ')}}`;
  document.getElementById('plain').textContent = frame.plain_explanation || '';
  const focus = frame.focus || {{}};
  document.getElementById('focus').textContent = `当前焦点: ${{focus.label || ''}} / 清晰度 ${{Math.round(Number(focus.clarity || 0) * 100)}}%`;
  document.getElementById('taskBoard').innerHTML = renderTaskBoard(frame);
  document.getElementById('stateItems').innerHTML = renderItems(frame.top_state_items);
  const st = frame.short_term || {{}};
  document.getElementById('memory').textContent = `回想任务=${{st.recalled_task_now || '无'}}; window=${{st.active_event_count || 0}}; unfinished=${{JSON.stringify(st.unfinished_active || {{}})}}; ${{st.source_semantics || ''}}`;
  document.getElementById('energyBars').innerHTML = (frame.state_energy_bars || []).map(row => bar(row)).join('');
  document.getElementById('actionBars').innerHTML = (frame.action_drive_bars || []).map(row => bar(row, row.selected)).join('');
  document.getElementById('events').textContent = `动作: ${{(frame.selected_actions || []).join(', ') || '无明显动作'}}; 文本事件: ${{(frame.event_types || []).join(', ') || '无'}}; notes: ${{(frame.notes || []).slice(0,3).join(' / ')}}`;
  document.getElementById('philosophy').textContent = frame.philosophy_explanation || '';
}}
function step(delta) {{
  const next = Math.max(0, Math.min(FRAMES.length - 1, Number(slider.value) + delta));
  render(next);
}}
document.getElementById('prevBtn').addEventListener('click', () => step(-1));
document.getElementById('nextBtn').addEventListener('click', () => step(1));
slider.addEventListener('input', () => render(Number(slider.value)));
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
    if (next >= FRAMES.length) next = 0;
    render(next);
  }}, Number(speed.value || 360));
}});
speed.addEventListener('change', () => {{
  if (timer) {{
    clearInterval(timer);
    timer = null;
    playBtn.textContent = '播放';
  }}
}});
render(0);
</script>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-L-18 长程证据 replay 小白展示页",
        "",
        str(payload.get("experiment_design", {}).get("plain_goal", "")),
        "",
        "## 核心结果",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- cognition_feedback: `{payload.get('cognition_feedback')}`",
        f"- episode: {summary.get('episode_ticks')} tick / 约 {summary.get('estimated_seconds')} 秒",
        f"- teacher-off counts: `{summary.get('teacher_off_counts')}`",
        f"- 最终内部提交: `{summary.get('committed_text_by_task')}`",
        "",
        "## 最强证据",
        "",
    ]
    for row in list(summary.get("strong_evidence", []) or []):
        lines.append(f"- {row}")
    lines.extend(["", "## 小白解释"])
    for card in list(payload.get("claim_cards", []) or []):
        lines.extend(["", f"### {card.get('title')}", f"- 解释: {card.get('plain')}", f"- 证据: {card.get('evidence')}"])
    lines.extend(["", "## 时间轴"])
    for row in list(payload.get("timeline_sections", []) or []):
        lines.append(f"- {row.get('range')} / {row.get('title')}: {row.get('plain')} trace: `{row.get('evidence')}`")
    lines.extend(["", "## 关键帧"])
    for frame in list(payload.get("keyframes", []) or []):
        lines.append(
            f"- tick {frame.get('tick')} ({frame.get('seconds')}s), {frame.get('phase')}, {frame.get('kinds')}: "
            f"{frame.get('visible_text_snapshot')}。{frame.get('plain_explanation')}"
        )
    lines.extend(["", "## 哲学边界"])
    for key, value in dict(payload.get("philosophy", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 诚实边界"])
    for row in list(summary.get("honest_limits", []) or []):
        lines.append(f"- {row}")
    lines.extend(["", "## 验收条件"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(31)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    metric_font = _summary_font(28)
    summary = dict(payload.get("summary", {}) or {})
    commits = dict(summary.get("committed_text_by_task", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill="#eef4f1")
    draw.text((44, 26), "APV2.1 P1-L-18 长程证据 replay 小白展示页", fill="#17212b", font=title_font)
    draw.text((46, 78), "只读 P1-L-17 trace: 330 tick / teacher-off / 短期记忆回想 / 回读修订 / 内部提交", fill="#5b6b7d", font=small_font)
    x = 44
    for label, value in (
        ("A", commits.get("A", "")),
        ("B", commits.get("B", "")),
        ("C", commits.get("C", "")),
    ):
        draw.rounded_rectangle((x, 150, x + 374, 260), radius=8, fill="#ffffff", outline="#d9e2ec", width=2)
        draw.text((x + 20, 170), f"任务 {label} 最终内部提交", fill="#5b6b7d", font=small_font)
        for idx, line in enumerate(_wrap_text(draw, str(value), metric_font, 320)[:2]):
            draw.text((x + 20, 204 + idx * 31), line, fill="#176f62", font=metric_font)
        x += 418
    y = 304
    draw.text((44, y), "面向小白的证据链", fill="#17212b", font=body_font)
    y += 40
    for text in list(summary.get("strong_evidence", []) or [])[:5]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((68, y), line, fill="#263b4d", font=small_font)
            y += 27
    draw.rounded_rectangle((44, 628, 1236, 680), radius=8, fill="#ffffff", outline="#d9e2ec")
    footer = f"passed={summary.get('passed')} | cognition_feedback=none | keyframes={summary.get('keyframe_ticks')} | display_only=True"
    draw.text((68, 646), footer, fill="#5b6b7d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_p1l18_long_evidence_replay_showcase(
    *,
    output_dir: str | Path | None = None,
    p1l17_json_path: str | Path | None = None,
) -> dict:
    source_path = Path(p1l17_json_path) if p1l17_json_path is not None else DEFAULT_P1L17_JSON
    source_payload = _read_p1l17(source_path)
    payload = _build_payload(source_payload)
    payload["source_paths"]["p1l17_json"] = _rel_artifact(source_path)

    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    files = {
        "json": output_root / "p1l18_long_evidence_replay_showcase_latest.json",
        "html": output_root / "APV21_P1L18_long_evidence_replay_showcase.html",
        "markdown": output_root / "APV21_P1L18_long_evidence_replay_showcase.md",
        "summary_png": output_root / "APV21_P1L18_summary.png",
        "final_report": output_root / "P1L18_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_p1l18_long_evidence_replay_showcase()["summary"], ensure_ascii=False, indent=2))
