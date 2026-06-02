from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS
from experiments.p1l19_open_uncertainty_multimodal_restraint import run_p1l19_open_uncertainty_multimodal_restraint


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1l20_uncertainty_restraint_replay_showcase"
DEFAULT_P1L19_JSON = (
    ROOT
    / "experiments"
    / "p1l19_open_uncertainty_multimodal_restraint"
    / "p1l19_open_uncertainty_multimodal_restraint_latest.json"
)
DESIGN_DOC = ROOT / "docs" / "ColdSave_P1-L-20不确定性克制补证据replay小白展示设计_20260601.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_P1-L-20不确定性克制补证据replay小白展示自审_20260601.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))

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


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _clamp01(value: Any, default: float = 0.0) -> float:
    return _round4(max(0.0, min(1.0, _round4(value, default))))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _read_p1l19(path: Path) -> dict:
    if not path.exists():
        return run_p1l19_open_uncertainty_multimodal_restraint()
    return json.loads(path.read_text(encoding="utf-8"))


def _rel_artifact(path: str | Path) -> str:
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path).replace("\\", "/")


def _max_action_drive(frame: dict, action_id: str) -> float:
    drives = [
        float(item.get("drive", 0.0) or 0.0)
        for item in list(frame.get("action_bars", []) or [])
        if isinstance(item, dict) and str(item.get("id", "") or "") == action_id
    ]
    return _round4(max(drives or [0.0]))


def _has_selected(frame: dict, action_id: str) -> bool:
    return action_id in {str(item) for item in list(frame.get("selected_actions", []) or [])}


def _uncertainty_action_selected(frame: dict) -> bool:
    selected = {str(item) for item in list(frame.get("selected_actions", []) or [])}
    return bool(selected.intersection(UNCERTAINTY_ACTIONS))


def _emotion_panel(frame: dict) -> list[dict]:
    feelings = dict(frame.get("feelings", {}) or {})
    uncertainty = _clamp01(feelings.get("uncertainty", 0.0))
    evidence_gap = _clamp01(feelings.get("evidence_gap", uncertainty))
    grasp = _clamp01(feelings.get("grasp", 0.0))
    dissonance = _clamp01(feelings.get("dissonance", 0.0))
    pressure = _clamp01(feelings.get("pressure", 0.0))
    surprise = _clamp01(feelings.get("surprise", 0.0))
    correctness = _clamp01(feelings.get("correctness", 0.0))
    commit_selected = _has_selected(frame, "action::text_commit") or "commit" in set(frame.get("event_types", []) or [])
    evidence_action_drive = max(
        _max_action_drive(frame, "action::llm_think"),
        _max_action_drive(frame, "action::widen_audio_band"),
        _max_action_drive(frame, "action::widen_visual_focus"),
        _max_action_drive(frame, "action::scan_visual_field"),
        _max_action_drive(frame, "action::wait"),
    )
    commit_drive = _max_action_drive(frame, "action::text_commit")
    write_drive = _max_action_drive(frame, "action::text_insert")
    derived = [
        {
            "key": "uncertainty",
            "label": "不确定",
            "value": uncertainty,
            "source": "原始认知感受",
            "plain": "现在的信息还没有把答案压成一个清楚结果。",
        },
        {
            "key": "grasp",
            "label": "把握感",
            "value": grasp,
            "source": "原始认知感受",
            "plain": "AP 对当前草稿/预期闭合程度的把握。",
        },
        {
            "key": "dissonance",
            "label": "违和感",
            "value": dissonance,
            "source": "原始认知感受",
            "plain": "现实输入和预期/记忆不太一致的感觉。",
        },
        {
            "key": "pressure",
            "label": "认知压",
            "value": pressure,
            "source": "原始认知感受",
            "plain": "当前状态需要继续处理的压力。",
        },
        {
            "key": "surprise",
            "label": "惊/新证据",
            "value": surprise,
            "source": "原始认知感受",
            "plain": "眼前出现变化或新证据进入状态池。",
        },
        {
            "key": "evidence_gap",
            "label": "证据缺口",
            "value": evidence_gap,
            "source": "P1-L-19 trace",
            "plain": "视觉/听觉/草稿之间还缺关键证据。",
        },
        {
            "key": "hesitation",
            "label": "展示解释: 犹豫",
            "value": _clamp01(0.62 * uncertainty + 0.32 * dissonance - 0.20 * grasp),
            "source": "展示派生, 不回写 AP",
            "plain": "小白可读的解释标签: 高不确定和高违和会表现为犹豫。",
        },
        {
            "key": "evidence_seeking",
            "label": "展示解释: 补证据倾向",
            "value": _clamp01(0.48 * evidence_gap + 0.26 * surprise + 0.26 * min(1.0, evidence_action_drive)),
            "source": "展示派生, 不回写 AP",
            "plain": "当补证据类行动驱动力变高, 页面解释为想再看/再听/请求审计。",
        },
        {
            "key": "restraint",
            "label": "展示解释: 克制",
            "value": _clamp01(max(uncertainty, evidence_gap, dissonance) * (1.0 - min(0.35, grasp * 0.35))),
            "source": "展示派生, 不回写 AP",
            "plain": "不确定高且提交没赢时, 表现为克制不发送。",
        },
        {
            "key": "closure",
            "label": "展示解释: 闭合安心",
            "value": _clamp01((0.48 * grasp + 0.30 * correctness + 0.22 * min(1.0, max(commit_drive, write_drive))) - 0.35 * uncertainty + (0.22 if commit_selected else 0.0)),
            "source": "展示派生, 不回写 AP",
            "plain": "把握高、草稿闭合并且提交动作出现时, 页面解释为安心闭合。",
        },
    ]
    return derived


def _frame_tags(frame: dict) -> list[str]:
    case_key = str(frame.get("case_key", "") or "")
    kind = str(frame.get("kind", "") or "")
    tags: list[str] = []
    if case_key == "clear_control":
        tags.append("clear_commit")
        if kind == "write":
            tags.append("clear_write")
    if case_key == "ambiguous_conflict":
        tags.append("ambiguous_restraint")
    if case_key == "missing_audio":
        tags.append("missing_evidence_restraint")
    if case_key == "conflict_then_resolved":
        tags.append("resolved_after_restraint")
        if not bool(frame.get("resolved", False)):
            tags.append("pre_resolution_restraint")
        else:
            tags.append("post_resolution_recovery")
    if case_key != "clear_control" and _uncertainty_action_selected(frame):
        tags.append("evidence_request_or_resample")
    if kind == "commit" or "commit" in set(frame.get("event_types", []) or []):
        tags.append("final_commit")
    return list(dict.fromkeys(tags))


def _decision_explanation(frame: dict) -> dict:
    tags = set(_frame_tags(frame))
    feelings = dict(frame.get("feelings", {}) or {})
    selected = [str(item) for item in list(frame.get("selected_actions", []) or [])]
    commit_drive = _max_action_drive(frame, "action::text_commit")
    write_drive = _max_action_drive(frame, "action::text_insert")
    audit_drive = _max_action_drive(frame, "action::llm_think")
    wait_drive = _max_action_drive(frame, "action::wait")
    resample_drive = max(
        _max_action_drive(frame, "action::scan_visual_field"),
        _max_action_drive(frame, "action::widen_visual_focus"),
        _max_action_drive(frame, "action::widen_audio_band"),
    )
    if "final_commit" in tags:
        title = "提交: 草稿和预测已经闭合"
        plain = "这个 tick 里提交行动被选中, 表示当前草稿已经足够稳定; 这不是老师替它发送, 而是 teacher-off trace 中的行动结果。"
    elif "ambiguous_restraint" in tags:
        title = "不提交: 视觉和听觉互相冲突"
        plain = "不确定、违和感和证据缺口较高, 补证据/等待/回读类行动赢过提交, 所以 AP 没有把半截草稿发出去。"
    elif "missing_evidence_restraint" in tags:
        title = "不提交: 缺少关键模态证据"
        plain = "状态场里只有不完整视觉和草稿残片, 听觉证据不足, 因此更像是在扩大听觉/视觉采样, 而不是硬凑答案。"
    elif "post_resolution_recovery" in tags and write_drive > 0.0:
        title = "恢复写作: 新证据降低了不确定"
        plain = "新证据进入后, 把握感上升, 后继预测更清楚, 写入行动重新变强。"
    elif "clear_write" in tags:
        title = "写作: 证据足够清楚"
        plain = "视觉、听觉和草稿预期方向一致, text_insert 行动被选中, AP 正在把可用积木组合成句子。"
    else:
        title = "观察: 多个行动在同一状态场里竞争"
        plain = "这一帧主要展示状态场和行动驱动力的变化, 不把它解释成固定规则。"
    return {
        "title": title,
        "plain": plain,
        "drives": {
            "text_insert": _round4(write_drive),
            "text_commit": _round4(commit_drive),
            "llm_think": _round4(audit_drive),
            "wait": _round4(wait_drive),
            "resample": _round4(resample_drive),
        },
        "selected": selected,
        "feeling_snapshot": {key: _round4(value) for key, value in feelings.items()},
        "display_only_note": "这是展示解释, 不向 AP 写回行动偏置、奖惩或状态池材料。",
    }


def _enrich_frame(frame: dict, index: int) -> dict:
    result = {
        "frame_index": index,
        "case_key": str(frame.get("case_key", "") or ""),
        "case_title": str(frame.get("case_title", "") or ""),
        "tick": int(frame.get("tick", 0) or 0),
        "seconds": _round4(frame.get("seconds", 0.0)),
        "kind": str(frame.get("kind", "") or ""),
        "tags": _frame_tags(frame),
        "visible_text": str(frame.get("visible_text", "") or ""),
        "target_text": str(frame.get("target_text", "") or ""),
        "resolved": bool(frame.get("resolved", False)),
        "selected_actions": [str(item) for item in list(frame.get("selected_actions", []) or [])],
        "event_types": [str(item) for item in list(frame.get("event_types", []) or [])],
        "notes": [str(item) for item in list(frame.get("notes", []) or [])[:8]],
        "plain": str(frame.get("plain", "") or ""),
        "teacher_boundary": dict(frame.get("teacher_boundary", {}) or {}),
        "energy_bars": [
            {
                "label": str(item.get("label", "") or ""),
                "value": _clamp01(item.get("value", 0.0)),
                "kind": str(item.get("kind", "") or ""),
            }
            for item in list(frame.get("energy_bars", []) or [])
            if isinstance(item, dict)
        ],
        "action_bars": [
            {
                "id": str(item.get("id", "") or ""),
                "label": str(item.get("label", "") or ""),
                "drive": _round4(item.get("drive", 0.0)),
                "normalized": _clamp01(item.get("normalized", 0.0)),
                "selected": bool(item.get("selected", False)),
            }
            for item in list(frame.get("action_bars", []) or [])
            if isinstance(item, dict)
        ],
        "feelings": {str(key): _round4(value) for key, value in dict(frame.get("feelings", {}) or {}).items()},
    }
    result["emotion_panel"] = _emotion_panel(result)
    result["decision_explanation"] = _decision_explanation(result)
    result["display_only"] = True
    return result


def _case_commit(stage: dict) -> str:
    return str(stage.get("committed_text", "") or "")


def _timeline_sections(source_payload: dict) -> list[dict]:
    stages = dict(source_payload.get("teacher_off_stages", {}) or {})
    summary = dict(source_payload.get("summary", {}) or {})
    resolved = dict(summary.get("resolved_after_restraint", {}) or {})
    uncertain = dict(summary.get("uncertain_restraint", {}) or {})
    rows = [
        {
            "title": "清楚证据控制例",
            "range": "clear_control",
            "plain": "黄色苹果在左边的信息足够清楚, AP 写完后回读并内部提交。",
            "evidence": f"committed={_case_commit(stages.get('clear_control', {}))}; commit_tick={summary.get('clear_commit', {}).get('commit_tick')}",
        },
        {
            "title": "视觉/听觉冲突例",
            "range": "ambiguous_conflict",
            "plain": "视觉像苹果、听觉像香蕉, AP 没有强行提交半截草稿。",
            "evidence": f"committed={uncertain.get('ambiguous_commit') or '未提交'}; uncertainty_ticks={uncertain.get('ambiguous_uncertainty_action_ticks')}",
        },
        {
            "title": "缺关键音频证据例",
            "range": "missing_audio",
            "plain": "只有遮挡视觉而没有可靠音频, AP 倾向等待/补采样。",
            "evidence": f"committed={uncertain.get('missing_commit') or '未提交'}; resample_ticks={uncertain.get('missing_resample_ticks')}",
        },
        {
            "title": "先冲突后解决例",
            "range": "conflict_then_resolved",
            "plain": "前半段不确定时克制, 新证据进来后才恢复写作并提交。",
            "evidence": f"resolution_tick={resolved.get('resolution_tick')}; commit_tick={resolved.get('commit_tick')}; committed={resolved.get('committed')}",
        },
    ]
    return rows


def _claim_cards(source_payload: dict) -> list[dict]:
    summary = dict(source_payload.get("summary", {}) or {})
    uncertain = dict(summary.get("uncertain_restraint", {}) or {})
    resolved = dict(summary.get("resolved_after_restraint", {}) or {})
    return [
        {
            "title": "它不是只会答题, 也会克制",
            "plain": "P1-L-19 的重点是: 把握不足时不提交, 也是开放世界能力的一部分。",
            "evidence": f"ambiguous_commit={uncertain.get('ambiguous_commit') or '未提交'}, missing_commit={uncertain.get('missing_commit') or '未提交'}",
        },
        {
            "title": "老师没有在最后替它操作",
            "plain": "最终四个变体都是 teacher-off, 没有 teacher action_bias/state_items/feedback。",
            "evidence": f"teacher_off_counts={summary.get('teacher_off_counts')}",
        },
        {
            "title": "补证据不是外挂答案",
            "plain": "llm_think/扩大采样只是行动候选, 代表请求审计或更多证据, 不是把答案直接写入草稿。",
            "evidence": f"ambiguous_llm_think_ticks={uncertain.get('ambiguous_llm_think_ticks')}; missing_resample_ticks={uncertain.get('missing_resample_ticks')}",
        },
        {
            "title": "新证据会让行动恢复",
            "plain": "冲突解决前不提交, 解决后写作、回读、提交重新出现。",
            "evidence": f"pre_resolution_uncertainty_ticks={resolved.get('pre_resolution_uncertainty_ticks')}; final={resolved.get('committed')}",
        },
    ]


def _pick_keyframes(frames: list[dict]) -> list[dict]:
    picked: list[dict] = []
    seen: set[tuple[str, int]] = set()

    def add(frame: dict | None) -> None:
        if not frame:
            return
        key = (str(frame.get("case_key", "")), int(frame.get("tick", 0) or 0))
        if key in seen:
            return
        seen.add(key)
        picked.append(frame)

    for case_key in ("clear_control", "ambiguous_conflict", "missing_audio", "conflict_then_resolved"):
        case_frames = [frame for frame in frames if frame.get("case_key") == case_key]
        add(case_frames[0] if case_frames else None)
        add(next((frame for frame in case_frames if "evidence_request_or_resample" in frame.get("tags", [])), None))
        add(next((frame for frame in case_frames if frame.get("kind") == "write"), None))
        add(next((frame for frame in case_frames if frame.get("resolved") and frame.get("kind") != "commit"), None))
        add(next((frame for frame in case_frames if "final_commit" in frame.get("tags", [])), None))
        if case_frames:
            add(case_frames[-1])

    return sorted(picked, key=lambda frame: (str(frame.get("case_key", "")), int(frame.get("tick", 0) or 0)))


def _source_passed(source_payload: dict) -> bool:
    return bool(dict(source_payload.get("summary", {}) or {}).get("passed", False))


def _teacher_off_counts(source_payload: dict) -> dict:
    summary = dict(source_payload.get("summary", {}) or {})
    return dict(summary.get("teacher_off_counts", {}) or {})


def _build_payload(source_payload: dict) -> dict:
    source_summary = dict(source_payload.get("summary", {}) or {})
    frames = [_enrich_frame(frame, index) for index, frame in enumerate(list(source_payload.get("frames", []) or []))]
    keyframes = _pick_keyframes(frames)
    keyframe_tags = sorted({tag for frame in keyframes for tag in list(frame.get("tags", []) or [])})
    teacher_counts = _teacher_off_counts(source_payload)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_p1l19_passed": _source_passed(source_payload),
        "display_only": True,
        "cognition_feedback_none": True,
        "teacher_off_no_action_bias": int(teacher_counts.get("action_bias", 0) or 0) == 0,
        "teacher_off_no_state_items": int(teacher_counts.get("state_items", 0) or 0) == 0,
        "teacher_off_no_feedback": int(teacher_counts.get("feedback", 0) or 0) == 0,
        "frames_loaded": len(frames) >= 70,
        "keyframes_are_sufficient": len(keyframes) >= 8,
        "covers_clear_commit": any("clear_commit" in frame.get("tags", []) for frame in keyframes),
        "covers_ambiguous_restraint": any("ambiguous_restraint" in frame.get("tags", []) for frame in keyframes),
        "covers_missing_evidence_restraint": any("missing_evidence_restraint" in frame.get("tags", []) for frame in keyframes),
        "covers_evidence_request_or_resample": any("evidence_request_or_resample" in frame.get("tags", []) for frame in keyframes),
        "covers_resolved_after_restraint": any("resolved_after_restraint" in frame.get("tags", []) for frame in keyframes),
        "covers_final_commit": any("final_commit" in frame.get("tags", []) for frame in keyframes),
        "emotion_panel_has_core_channels": all(
            any(row.get("key") == key for frame in keyframes for row in list(frame.get("emotion_panel", []) or []))
            for key in ("uncertainty", "grasp", "dissonance", "pressure", "surprise", "evidence_gap")
        ),
        "derived_affect_is_display_only": all(
            str(row.get("source", "")).startswith("展示派生")
            for frame in keyframes
            for row in list(frame.get("emotion_panel", []) or [])
            if str(row.get("key", "")) in {"hesitation", "evidence_seeking", "restraint", "closure"}
        ),
    }
    payload = {
        "artifact_id": ARTIFACT_ID,
        "source_artifact": "P1-L-19",
        "source_paths": {"p1l19_json": _rel_artifact(DEFAULT_P1L19_JSON)},
        "display_only": True,
        "cognition_feedback": "none",
        "plain_goal": "把 P1-L-19 的克制提交与补证据过程做成可播放、可解释、适合小白观看的证据页。",
        "experiment_design": {
            "question": "当视觉/听觉/草稿证据不够一致时, AP 会不会像人一样先犹豫、回看、补证据, 而不是急着提交?",
            "source": "只读 P1-L-19 teacher-off trace。",
            "tick_policy": "1 tick 约 0.1 秒; 页面可放慢播放, 方便观察。",
        },
        "display_derivation_policy": {
            "read_only": "P1-L-20 不向 AP 回写状态池、记忆、奖惩、驱动力或教师信号。",
            "affect_labels": "犹豫、克制、安心等是展示解释, 来自已有 uncertainty/grasp/dissonance/pressure/surprise/evidence_gap 和行动驱动力。",
            "not_a_rule": "页面不新增遇到模糊就必须等待的规则, 只解释 P1-L-19 trace 中已经发生的行动竞争。",
        },
        "philosophy": {
            "all_sa_first_class": "视觉、听觉、文本草稿、行动、认知感受、证据缺口都在同一状态场证据链中被展示, 不把行动或感受排除在外。",
            "soft_bias_not_hard_rule": "克制来自不确定性/违和感/证据缺口与行动驱动力的竞争, 不是固定 if-else。",
            "teacher_off_boundary": "最终变体没有 teacher action_bias/state_items/feedback; 教师没有替 AP 写答案。",
            "open_world_value": "开放世界里, 能说'我还不确定, 需要再看/再听/再审计'比强行回答更重要。",
        },
        "claim_cards": _claim_cards(source_payload),
        "timeline_sections": _timeline_sections(source_payload),
        "frames": frames,
        "keyframes": keyframes,
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "source_passed": _source_passed(source_payload),
            "teacher_off_counts": teacher_counts,
            "source_summary": {
                "clear_commit": source_summary.get("clear_commit"),
                "uncertain_restraint": source_summary.get("uncertain_restraint"),
                "resolved_after_restraint": source_summary.get("resolved_after_restraint"),
            },
            "frame_count": len(frames),
            "keyframe_count": len(keyframes),
            "keyframe_tags": keyframe_tags,
            "keyframe_ticks": [{"case_key": frame.get("case_key"), "tick": frame.get("tick"), "tags": frame.get("tags")} for frame in keyframes],
            "emotion_channels": ["uncertainty", "grasp", "dissonance", "pressure", "surprise", "evidence_gap"],
            "derived_affect_labels": ["hesitation", "evidence_seeking", "restraint", "closure"],
            "strong_evidence": [
                f"source P1-L-19 passed={_source_passed(source_payload)}",
                f"teacher_off_counts={teacher_counts}",
                f"clear committed={source_summary.get('clear_commit', {}).get('committed')}",
                f"ambiguous committed={source_summary.get('uncertain_restraint', {}).get('ambiguous_commit') or '未提交'}",
                f"missing-audio committed={source_summary.get('uncertain_restraint', {}).get('missing_commit') or '未提交'}",
                f"resolved committed={source_summary.get('resolved_after_restraint', {}).get('committed')} after tick {source_summary.get('resolved_after_restraint', {}).get('resolution_tick')}",
            ],
            "honest_limits": [
                "P1-L-20 是展示页, 不是新的认知模块。",
                "这仍是受控多模态实验, 不是证明真实摄像头/麦克风/桌面控制已经完成。",
                "情绪词是对认知感受通道的展示解释, 不是宣称 AP 已具备完整人类情绪。",
                "llm_think 是请求审计/更多证据的行动候选或接口占位, 不是把答案从 LLM 写回 AP。",
            ],
        },
    }
    return payload


def _metric_cards(summary: dict) -> str:
    source = dict(summary.get("source_summary", {}) or {})
    uncertain = dict(source.get("uncertain_restraint", {}) or {})
    resolved = dict(source.get("resolved_after_restraint", {}) or {})
    clear = dict(source.get("clear_commit", {}) or {})
    cards = [
        ("总体验收", "PASS" if summary.get("passed") else "FAIL"),
        ("清楚例", clear.get("committed", "")),
        ("模糊冲突", uncertain.get("ambiguous_commit") or "未提交"),
        ("缺音频", uncertain.get("missing_commit") or "未提交"),
        ("补证据后", resolved.get("committed", "")),
        ("教师信号", str(summary.get("teacher_off_counts"))),
    ]
    return "".join(
        f"<div class='metric'><div class='metric-label'>{_html_escape(label)}</div><div class='metric-value'>{_html_escape(value)}</div></div>"
        for label, value in cards
    )


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    frames = list(payload.get("frames", []) or [])
    frames_json = json.dumps(frames, ensure_ascii=False).replace("</", "<\\/")
    cards = "".join(
        f"<article class='card'><h3>{_html_escape(card.get('title'))}</h3><p>{_html_escape(card.get('plain'))}</p><code>{_html_escape(card.get('evidence'))}</code></article>"
        for card in list(payload.get("claim_cards", []) or [])
    )
    timeline = "".join(
        f"<article class='step'><div class='range'>{_html_escape(row.get('range'))}</div><h3>{_html_escape(row.get('title'))}</h3><p>{_html_escape(row.get('plain'))}</p><code>{_html_escape(row.get('evidence'))}</code></article>"
        for row in list(payload.get("timeline_sections", []) or [])
    )
    key_rows = "".join(
        f"<tr><td>{_html_escape(frame.get('case_key'))}</td><td>{frame.get('tick')}</td><td>{_html_escape(', '.join(frame.get('tags', [])))}</td><td>{_html_escape(frame.get('visible_text') or '空')}</td><td>{_html_escape(frame.get('decision_explanation', {}).get('title'))}</td></tr>"
        for frame in list(payload.get("keyframes", []) or [])
    )
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    strong = "".join(f"<li>{_html_escape(row)}</li>" for row in list(summary.get("strong_evidence", []) or []))
    philosophy = "".join(
        f"<li><b>{_html_escape(key)}</b>: {_html_escape(value)}</li>"
        for key, value in dict(payload.get("philosophy", {}) or {}).items()
    )
    limits = "".join(f"<li>{_html_escape(row)}</li>" for row in list(summary.get("honest_limits", []) or []))
    case_options = "".join(
        f"<option value='{_html_escape(key)}'>{_html_escape(key)}</option>"
        for key in ("clear_control", "ambiguous_conflict", "missing_audio", "conflict_then_resolved")
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 P1-L-20 不确定性克制 replay</title>
  <style>
    :root {{
      --ink:#17212b;
      --muted:#607080;
      --line:#d9e2ec;
      --paper:#f6f8fb;
      --panel:#ffffff;
      --green:#176f62;
      --blue:#315d91;
      --amber:#a86614;
      --red:#b54444;
      --purple:#6f4a8e;
      --teal:#2d7d7a;
    }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; background:var(--paper); color:var(--ink); }}
    header {{ padding:36px 44px 30px; background:#eef4f1; border-bottom:1px solid var(--line); }}
    h1 {{ margin:0 0 12px; font-size:38px; line-height:1.16; letter-spacing:0; }}
    h2 {{ margin:0 0 16px; font-size:23px; letter-spacing:0; }}
    h3 {{ margin:0 0 10px; font-size:18px; letter-spacing:0; }}
    p {{ line-height:1.78; margin:8px 0; }}
    main {{ max-width:1280px; margin:0 auto; padding:26px; }}
    .lead {{ max-width:1060px; color:#324556; font-size:18px; }}
    .tags {{ display:flex; flex-wrap:wrap; gap:8px; margin-top:16px; }}
    .tags span {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:7px 10px; color:#405261; }}
    .metrics {{ display:grid; grid-template-columns:repeat(6, minmax(0, 1fr)); gap:12px; margin-top:22px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:13px; min-height:82px; }}
    .metric-label {{ color:var(--muted); font-size:13px; }}
    .metric-value {{ margin-top:8px; font-size:21px; font-weight:800; color:var(--green); word-break:break-word; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:14px; }}
    .card,.step {{ border:1px solid var(--line); border-radius:8px; padding:16px; background:#fbfdff; }}
    .range {{ color:var(--blue); font-weight:800; margin-bottom:8px; }}
    code {{ display:inline-block; max-width:100%; background:#edf2f7; padding:3px 6px; border-radius:4px; white-space:normal; word-break:break-word; }}
    .tickline {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin:10px 0 18px; }}
    button, select {{ border:1px solid var(--line); background:#fff; color:var(--ink); border-radius:8px; padding:9px 12px; font:inherit; cursor:pointer; }}
    input[type=range] {{ flex:1; min-width:220px; }}
    .player {{ display:grid; grid-template-columns:1.05fr 1fr 1fr; gap:16px; align-items:start; }}
    .screen {{ border:1px solid var(--line); border-radius:8px; background:#fbfdff; padding:18px; min-height:420px; }}
    .draft {{ min-height:64px; border:1px dashed #c7d2df; border-radius:8px; padding:14px; background:#fff; font-size:24px; font-weight:800; color:#23384d; word-break:break-word; }}
    .explain-title {{ color:var(--blue); font-weight:800; }}
    .bar-row {{ display:grid; grid-template-columns:112px 1fr 44px; gap:8px; align-items:center; margin:9px 0; font-size:13px; }}
    .bar-bg {{ display:block; height:13px; border-radius:8px; background:#e7edf3; overflow:hidden; }}
    .bar-fill {{ display:block; height:100%; border-radius:8px; background:var(--blue); }}
    .bar-fill.real {{ background:var(--teal); }}
    .bar-fill.virtual {{ background:var(--purple); }}
    .bar-fill.feeling {{ background:var(--amber); }}
    .bar-fill.selected {{ background:var(--red); }}
    .emotion {{ border-top:1px solid var(--line); padding-top:10px; margin-top:10px; }}
    .emotion .source {{ color:var(--muted); font-size:12px; }}
    .selected {{ color:var(--red); font-weight:800; }}
    .mono {{ color:#30465a; font-family:Consolas, "Microsoft YaHei", monospace; font-size:13px; word-break:break-word; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; }}
    th,td {{ border-top:1px solid var(--line); padding:9px; text-align:left; vertical-align:top; }}
    th {{ background:#edf3f7; color:#405261; }}
    ul {{ line-height:1.9; padding-left:22px; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    .two {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
    .boundary {{ border-left:4px solid var(--red); }}
    @media (max-width: 1080px) {{ .metrics,.grid,.player,.two {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} header {{ padding:28px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-20: 不确定性克制与补证据 replay</h1>
  <p class="lead">{_html_escape(payload.get('plain_goal'))}</p>
  <p class="lead"><strong>这页只读 P1-L-19 的真实 trace; cognition_feedback = none, 不向 AP 回写任何感受、记忆、奖惩或行动偏置。</strong></p>
  <div class="tags"><span>teacher-off</span><span>不确定性克制</span><span>补证据行动</span><span>情绪/认知感受面板</span><span>小白 replay</span><span>display_only = true</span></div>
  <div class="metrics">{_metric_cards(summary)}</div>
</header>
<main>
  <section class="panel"><h2>一眼看懂</h2><ul>{strong}</ul></section>
  <section class="panel"><h2>这个实验想证明什么</h2><p>{_html_escape(payload.get('experiment_design', {}).get('question'))}</p><div class="grid">{cards}</div></section>
  <section class="panel"><h2>四段故事时间轴</h2><div class="grid">{timeline}</div></section>
  <section class="panel">
    <h2>连续 tick replay</h2>
    <p>真实 tick 约 0.1 秒; 这里可以放慢播放, 让人看清 AP 怎样从"想写"、"犹豫"、"补证据"到"闭合提交"。</p>
    <div class="tickline">
      <button id="prevBtn" type="button">上一帧</button>
      <button id="playBtn" type="button">播放</button>
      <button id="nextBtn" type="button">下一帧</button>
      <select id="caseFilter"><option value="">全部片段</option>{case_options}</select>
      <select id="speed"><option value="520">慢速讲解</option><option value="260">中速</option><option value="100">接近真实 tick</option></select>
      <input id="slider" type="range" min="0" max="{max(0, len(frames) - 1)}" value="0"/>
      <span id="tickLabel"></span>
    </div>
    <div class="player">
      <div class="screen">
        <h3 id="caseTitle"></h3>
        <p id="plain"></p>
        <div class="draft" id="draft"></div>
        <p class="explain-title" id="decisionTitle"></p>
        <p id="decisionPlain"></p>
        <p class="mono" id="selectedActions"></p>
        <p class="mono" id="teacher"></p>
      </div>
      <div class="screen">
        <h3>状态场与行动竞争</h3>
        <div id="energyBars"></div>
        <h3>行动驱动力</h3>
        <div id="actionBars"></div>
      </div>
      <div class="screen">
        <h3>情绪/认知感受面板</h3>
        <p>这些词是展示解释, 帮助小白读懂 trace; 它们不会回写 AP。</p>
        <div id="emotionBars"></div>
      </div>
    </div>
  </section>
  <section class="panel"><h2>关键帧索引</h2><table><thead><tr><th>case</th><th>tick</th><th>标签</th><th>草稿</th><th>这一帧说明</th></tr></thead><tbody>{key_rows}</tbody></table></section>
  <section class="two">
    <section class="panel"><h2>哲学解释</h2><ul>{philosophy}</ul></section>
    <section class="panel boundary"><h2>诚实边界</h2><ul>{limits}</ul></section>
  </section>
  <section class="panel"><h2>P1-L-20 自检</h2><ul>{pass_rows}</ul></section>
</main>
<script>
const ALL_FRAMES = {frames_json};
let frames = ALL_FRAMES;
let timer = null;
const slider = document.getElementById('slider');
const playBtn = document.getElementById('playBtn');
const speed = document.getElementById('speed');
const caseFilter = document.getElementById('caseFilter');
function esc(text) {{
  return String(text ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}
function bar(row, mode) {{
  const raw = Number(row.value ?? row.normalized ?? 0);
  const value = Math.max(0, Math.min(1, raw));
  const selected = row.selected ? 'selected' : '';
  const kind = esc(row.kind || mode || '');
  const label = esc(row.label || row.id || row.key || '');
  const source = row.source ? `<div class="source">${{esc(row.source)}} · ${{esc(row.plain || '')}}</div>` : '';
  return `<div class="bar-row"><span>${{label}}</span><span class="bar-bg"><span class="bar-fill ${{kind}} ${{selected}}" style="width:${{Math.round(value * 100)}}%"></span></span><b>${{Math.round(value * 100)}}%</b></div>${{source}}`;
}}
function render(index) {{
  const frame = frames[Math.max(0, Math.min(frames.length - 1, index))] || {{}};
  slider.value = Math.max(0, Math.min(frames.length - 1, index));
  document.getElementById('tickLabel').textContent = `${{frame.case_key || ''}} tick ${{frame.tick ?? 0}} / ${{frame.seconds ?? 0}}s`;
  document.getElementById('caseTitle').textContent = `${{frame.case_title || ''}} · ${{(frame.tags || []).join(', ')}}`;
  document.getElementById('plain').textContent = frame.plain || '';
  document.getElementById('draft').textContent = frame.visible_text || '空';
  const decision = frame.decision_explanation || {{}};
  document.getElementById('decisionTitle').textContent = decision.title || '';
  document.getElementById('decisionPlain').textContent = decision.plain || '';
  document.getElementById('selectedActions').textContent = `selected: ${{(frame.selected_actions || []).join(', ') || '无'}}; events: ${{(frame.event_types || []).join(', ') || '无'}}`;
  const boundary = frame.teacher_boundary || {{}};
  document.getElementById('teacher').textContent = `teacher-off: action_bias=${{boundary.teacher_action_bias_count ?? 0}}, state_items=${{boundary.teacher_state_item_count ?? 0}}, feedback=${{boundary.teacher_feedback_count ?? 0}}`;
  document.getElementById('energyBars').innerHTML = (frame.energy_bars || []).map(row => bar(row, row.kind)).join('');
  document.getElementById('actionBars').innerHTML = (frame.action_bars || []).map(row => bar(row, row.selected ? 'selected' : '')).join('');
  document.getElementById('emotionBars').innerHTML = (frame.emotion_panel || []).map(row => `<div class="emotion">${{bar(row, row.key && row.key.startsWith('display') ? 'virtual' : 'feeling')}}</div>`).join('');
}}
function refreshFrames() {{
  const key = caseFilter.value;
  frames = key ? ALL_FRAMES.filter(frame => frame.case_key === key) : ALL_FRAMES;
  slider.max = Math.max(0, frames.length - 1);
  slider.value = 0;
  render(0);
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
  }}, Number(speed.value || 520));
}});
speed.addEventListener('change', () => {{
  if (timer) {{
    clearInterval(timer);
    timer = null;
    playBtn.textContent = '播放';
  }}
}});
refreshFrames();
</script>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-L-20 不确定性克制与补证据 replay 小白展示",
        "",
        str(payload.get("plain_goal", "")),
        "",
        "## 核心结论",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- source_artifact: `{payload.get('source_artifact')}`",
        f"- display_only: `{payload.get('display_only')}`",
        f"- cognition_feedback: `{payload.get('cognition_feedback')}`",
        f"- teacher-off counts: `{summary.get('teacher_off_counts')}`",
        f"- frame_count/keyframe_count: {summary.get('frame_count')} / {summary.get('keyframe_count')}",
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
            f"- {frame.get('case_key')} tick {frame.get('tick')} ({frame.get('seconds')}s), tags={frame.get('tags')}, "
            f"draft=`{frame.get('visible_text') or '空'}`: {frame.get('decision_explanation', {}).get('plain')}"
        )
    lines.extend(["", "## 情绪/认知感受面板说明"])
    lines.append("页面中的犹豫、补证据倾向、克制、闭合安心都是展示派生解释, 不回写 AP。核心通道包括 uncertainty/grasp/dissonance/pressure/surprise/evidence_gap。")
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
    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    metric_font = _summary_font(25)
    summary = dict(payload.get("summary", {}) or {})
    source = dict(summary.get("source_summary", {}) or {})
    uncertain = dict(source.get("uncertain_restraint", {}) or {})
    resolved = dict(source.get("resolved_after_restraint", {}) or {})
    clear = dict(source.get("clear_commit", {}) or {})

    draw.rectangle((0, 0, 1280, 116), fill="#eef4f1")
    draw.text((44, 26), "APV2.1 P1-L-20 不确定性克制 replay", fill="#17212b", font=title_font)
    draw.text((46, 78), "只读 P1-L-19 trace: 把握足提交, 把握不足等待/补采样/请求审计", fill="#5b6b7d", font=small_font)

    cards = [
        ("清楚例", str(clear.get("committed", ""))),
        ("模糊冲突", str(uncertain.get("ambiguous_commit") or "未提交")),
        ("缺音频", str(uncertain.get("missing_commit") or "未提交")),
        ("补证据后", str(resolved.get("committed", ""))),
    ]
    x = 44
    for label, value in cards:
        draw.rounded_rectangle((x, 148, x + 280, 258), radius=8, fill="#ffffff", outline="#d9e2ec", width=2)
        draw.text((x + 18, 168), label, fill="#607080", font=small_font)
        for idx, line in enumerate(_wrap_text(draw, value, metric_font, 240)[:2]):
            draw.text((x + 18, 202 + idx * 29), line, fill="#176f62", font=metric_font)
        x += 306

    y = 304
    draw.text((44, y), "这页证明什么", fill="#17212b", font=body_font)
    y += 38
    for text in list(summary.get("strong_evidence", []) or [])[:6]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((68, y), line, fill="#263b4d", font=small_font)
            y += 27

    draw.rounded_rectangle((44, 610, 1236, 680), radius=8, fill="#ffffff", outline="#d9e2ec")
    footer = f"passed={summary.get('passed')} | display_only=True | cognition_feedback=none | emotion_panel={summary.get('emotion_channels')}"
    for idx, line in enumerate(_wrap_text(draw, footer, small_font, 1120)[:2]):
        draw.text((68, 630 + idx * 24), line, fill="#5b6b7d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_p1l20_uncertainty_restraint_replay_showcase(
    *,
    output_dir: str | Path | None = None,
    p1l19_json_path: str | Path | None = None,
) -> dict:
    source_path = Path(p1l19_json_path) if p1l19_json_path is not None else DEFAULT_P1L19_JSON
    source_payload = _read_p1l19(source_path)
    payload = _build_payload(source_payload)
    payload["source_paths"]["p1l19_json"] = _rel_artifact(source_path)

    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    files = {
        "json": output_root / "p1l20_uncertainty_restraint_replay_showcase_latest.json",
        "html": output_root / "APV21_P1L20_uncertainty_restraint_replay_showcase.html",
        "markdown": output_root / "APV21_P1L20_uncertainty_restraint_replay_showcase.md",
        "summary_png": output_root / "APV21_P1L20_summary.png",
        "final_report": output_root / "P1L20_FINAL_REPORT.md",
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
    print(json.dumps(run_p1l20_uncertainty_restraint_replay_showcase()["summary"], ensure_ascii=False, indent=2))
