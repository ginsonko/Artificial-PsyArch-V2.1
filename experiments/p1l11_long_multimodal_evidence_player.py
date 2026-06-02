from __future__ import annotations

import base64
import json
import math
import struct
import wave
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from education import LLMTeacherConfig
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS, _round4
from experiments.p1l10_multimodal_draft_revision_loop import (
    run_p1l10_multimodal_draft_revision_loop,
    _samples_from_wav_bytes,
    _sapi_wav_bytes,
    _speech_like_samples,
    _write_wav,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1l11_long_multimodal_evidence_player"
STAGE_ORDER = [
    "strong_red_apple_left",
    "feedback_blue_cup_right",
    "feedback_green_ball_left_tail",
    "teacher_off_yellow_banana_right",
    "teacher_off_coherent_guard",
]
TEACHING_STAGE_IDS = {"strong_red_apple_left", "feedback_blue_cup_right", "feedback_green_ball_left_tail"}
TEACHER_OFF_STAGE_IDS = {"teacher_off_yellow_banana_right", "teacher_off_coherent_guard"}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _stage_public_name(stage_id: str) -> str:
    names = {
        "strong_red_apple_left": "强辅助教学: 红色苹果在左边",
        "feedback_blue_cup_right": "只奖惩教学: 蓝色杯子在右边",
        "feedback_green_ball_left_tail": "只奖惩教学: 多余尾音修订",
        "teacher_off_yellow_banana_right": "teacher-off 考题: 黄色香蕉在右边",
        "teacher_off_coherent_guard": "teacher-off 对照: 正确草稿不乱改",
    }
    return names.get(stage_id, stage_id)


def _stage_scene(stage_id: str) -> dict:
    scenes = {
        "strong_red_apple_left": {
            "target_side": "left",
            "target": {"side": "left", "color": "#e14d43", "object": "apple", "label": "红色苹果", "role": "target"},
            "distractor": {"side": "right", "color": "#4d78d8", "object": "cup", "label": "蓝色杯子", "role": "distractor"},
        },
        "feedback_blue_cup_right": {
            "target_side": "right",
            "target": {"side": "right", "color": "#4d78d8", "object": "cup", "label": "蓝色杯子", "role": "target"},
            "distractor": {"side": "left", "color": "#e14d43", "object": "apple", "label": "红色苹果", "role": "distractor"},
        },
        "feedback_green_ball_left_tail": {
            "target_side": "left",
            "target": {"side": "left", "color": "#37a668", "object": "ball", "label": "绿色小球", "role": "target"},
            "distractor": {"side": "right", "color": "#e2c044", "object": "banana", "label": "黄色香蕉", "role": "distractor"},
        },
        "teacher_off_yellow_banana_right": {
            "target_side": "right",
            "target": {"side": "right", "color": "#e2c044", "object": "banana", "label": "黄色香蕉", "role": "target"},
            "distractor": {"side": "left", "color": "#37a668", "object": "ball", "label": "绿色小球", "role": "distractor"},
        },
        "teacher_off_coherent_guard": {
            "target_side": "right",
            "target": {"side": "right", "color": "#e2c044", "object": "banana", "label": "黄色香蕉", "role": "target"},
            "distractor": {"side": "left", "color": "#37a668", "object": "ball", "label": "绿色小球", "role": "distractor"},
        },
    }
    return dict(scenes.get(stage_id, {"target_side": "center", "target": {}, "distractor": {}}))


def _event_types(row: dict) -> list[str]:
    return [
        str(event.get("event_type", "") or "")
        for event in list(row.get("text_events", []) or [])
        if isinstance(event, dict) and str(event.get("event_type", "") or "")
    ]


def _selected_action_ids(row: dict) -> list[str]:
    return [str(action) for action in list(row.get("selected_actions", []) or []) if str(action)]


def _max_candidate_drive(row: dict, action_id: str) -> float:
    drives = []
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
        ("action::replay_recent_context", "回想"),
    ]
    selected = set(_selected_action_ids(row))
    bars = []
    max_drive = max([_max_candidate_drive(row, action_id) for action_id, _ in tracked] or [1.0])
    scale = max(1.0, max_drive)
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


def _state_energy_bars(row: dict) -> list[dict]:
    counts = dict(row.get("state_item_families", {}) or {})
    feelings = dict(row.get("cognitive_feelings", {}) or {})
    expected = dict(row.get("expected_step", {}) or {})
    opportunities = list(row.get("opportunities", []) or [])
    alternatives = list(row.get("expected_alternatives", []) or [])
    visible = str(row.get("visible_text", "") or "")
    visual_energy = min(1.0, 0.28 + counts.get("vision_scene", 0) * 0.15 + counts.get("vision_object", 0) * 0.12)
    audio_energy = min(1.0, counts.get("audio_event", 0) * 0.48)
    draft_energy = min(1.0, 0.16 + min(0.36, len(visible) * 0.04) + counts.get("text_action", 0) * 0.025)
    prediction_energy = min(
        1.0,
        float(expected.get("strength", 0.0) or 0.0)
        + sum(float(item.get("energy", 0.0) or 0.0) for item in alternatives[:2]) * 0.25,
    )
    revision_energy = min(1.0, max([float(item.get("support", 0.0) or 0.0) for item in opportunities] or [0.0]))
    rows = [
        ("真实视觉输入", visual_energy, "real"),
        ("真实音频提示", audio_energy, "real"),
        ("当前草稿现状", draft_energy, "real"),
        ("C* 后继预测", prediction_energy, "virtual"),
        ("局部修订机会", revision_energy, "virtual"),
        ("违和感", float(feelings.get("dissonance", 0.0) or 0.0), "feeling"),
        ("把握感", float(feelings.get("grasp", 0.0) or 0.0), "feeling"),
        ("正确感", float(feelings.get("correctness", 0.0) or 0.0), "feeling"),
        ("压力", float(feelings.get("pressure", 0.0) or 0.0), "feeling"),
    ]
    return [{"label": label, "value": _round4(max(0.0, min(1.0, value))), "kind": kind} for label, value, kind in rows]


def _top_state_items(row: dict, stage_id: str) -> list[dict]:
    expected = dict(row.get("expected_step", {}) or {})
    opportunities = list(row.get("opportunities", []) or [])
    scene = _stage_scene(stage_id)
    items = [
        {"label": f"视觉场景::{scene.get('target', {}).get('label', '')}", "energy": 0.58, "kind": "real"},
        {"label": "音频提示::" + str(row.get("audio_phrase", "") or "中文任务提示"), "energy": 0.48, "kind": "real"},
    ]
    visible = str(row.get("visible_text", "") or "")
    if visible:
        items.append({"label": f"草稿现状::{visible}", "energy": min(0.85, 0.24 + len(visible) * 0.05), "kind": "real"})
    token = str(expected.get("token", "") or "")
    if token:
        items.append({"label": f"预测下一个字::{token}", "energy": float(expected.get("strength", 0.0) or 0.0), "kind": "virtual"})
    for opp in opportunities[:1]:
        if not isinstance(opp, dict):
            continue
        items.append(
            {
                "label": f"修订机会::{opp.get('operation')} {opp.get('from_text', '')}->{opp.get('candidate_text', '')}",
                "energy": float(opp.get("support", 0.0) or 0.0),
                "kind": "virtual",
            }
        )
    feelings = dict(row.get("cognitive_feelings", {}) or {})
    if float(feelings.get("dissonance", 0.0) or 0.0) > 0.12:
        items.append({"label": "认知感受::违和感", "energy": float(feelings.get("dissonance", 0.0) or 0.0), "kind": "feeling"})
    return [
        {"label": item["label"], "energy": _round4(item["energy"]), "kind": item["kind"]}
        for item in sorted(items, key=lambda item: float(item.get("energy", 0.0) or 0.0), reverse=True)[:8]
    ]


def _frame_focus(row: dict) -> dict:
    events = set(_event_types(row))
    selected = set(_selected_action_ids(row))
    if events & {"reread", "replace", "delete"} or "action::text_reread" in selected:
        return {"channel": "text", "label": "文本框/回读区", "clarity": 0.92}
    if "insert" in events or "action::text_insert" in selected:
        return {"channel": "text_output", "label": "文本输出动作", "clarity": 0.84}
    if "commit" in events or "action::text_commit" in selected:
        return {"channel": "commit", "label": "内部提交判断", "clarity": 0.86}
    return {"channel": "visual_audio", "label": "外界图像和声音", "clarity": 0.68}


def _frame_explanation(row: dict, stage_id: str) -> str:
    events = set(_event_types(row))
    slip = dict(row.get("slip_event", {}) or {})
    opportunities = list(row.get("opportunities", []) or [])
    expected = dict(row.get("expected_step", {}) or {})
    if slip:
        return f"这里发生一次手滑: 内在预测更偏向 `{slip.get('expected_token')}`, 但实际写成 `{slip.get('actual_token')}`。"
    if "replace" in events:
        top = dict(opportunities[0]) if opportunities else {}
        return f"它已经回读过草稿, 现在把现实中更强的 `{top.get('from_text', '')}` 和预测中更强的 `{top.get('candidate_text', '')}` 做局部替换。"
    if "delete" in events:
        return "它读到草稿里有多余尾巴, 删除动作获得更高驱动力。"
    if "reread" in events or "action::text_reread" in set(_selected_action_ids(row)):
        return "它停下来回看自己刚写的文本, 这一步让文本现状重新以外源输入的形式进入状态场。"
    if "commit" in events:
        return "草稿已经稳定, 近期回读后没有更强修订机会, 所以内在提交动作被触发。"
    if "insert" in events:
        token = str(expected.get("token", "") or "")
        return f"它按当前多模态状态场里最强的后继倾向继续写 `{token}`。"
    if stage_id in TEACHING_STAGE_IDS:
        return "这是教学/奖惩阶段, AP 正在把颜色、物体、位置和写作节奏这些积木绑定到行动后果里。"
    return "这是 teacher-off 或对照阶段, 没有教师动作提示, AP 只能靠已经形成的状态场和行动后果记忆继续。"


def _cstar_summary(row: dict) -> dict:
    expected = dict(row.get("expected_step", {}) or {})
    alternatives = list(row.get("expected_alternatives", []) or [])
    opportunities = list(row.get("opportunities", []) or [])
    return {
        "next_token": str(expected.get("token", "") or ""),
        "source_block": str(expected.get("source_block", "") or ""),
        "strength": _round4(float(expected.get("strength", 0.0) or 0.0)),
        "alternatives": alternatives[:3],
        "revision_opportunity": opportunities[:1],
    }


def _build_evidence_frames(source_payload: dict) -> list[dict]:
    stages = dict(source_payload.get("stages", {}) or {})
    frames: list[dict] = []
    episode_tick = 0
    for stage_id in STAGE_ORDER:
        stage = dict(stages.get(stage_id, {}) or {})
        if "rows" not in stage:
            continue
        for row in list(stage.get("rows", []) or []):
            if not isinstance(row, dict):
                continue
            frame = {
                "schema_id": "p1l11_display_only_evidence_frame/v1",
                "episode_tick": episode_tick,
                "seconds": _round4(episode_tick * 0.1),
                "stage_id": stage_id,
                "stage_name": _stage_public_name(stage_id),
                "stage_mode": str(stage.get("mode", "") or ""),
                "stage_kind": "teaching" if stage_id in TEACHING_STAGE_IDS else "teacher_off_or_control",
                "teacher_boundary": {
                    "teacher_action_bias_count": int(stage.get("teacher_action_bias_count", 0) or 0),
                    "teacher_state_item_count": int(stage.get("teacher_state_item_count", 0) or 0),
                    "teacher_feedback_count": int(stage.get("teacher_feedback_count", 0) or 0),
                },
                "audio_phrase": str(stage.get("audio_phrase", "") or ""),
                "scene": _stage_scene(stage_id),
                "visible_text_before": str(row.get("visible_text_before", "") or ""),
                "visible_text": str(row.get("visible_text", "") or ""),
                "target_text": str(stage.get("target_text", "") or row.get("target_text", "") or ""),
                "selected_actions": _selected_action_ids(row),
                "selected_action_details": list(row.get("selected_action_details", []) or [])[:8],
                "text_events": list(row.get("text_events", []) or []),
                "event_types": _event_types(row),
                "cstar": _cstar_summary(row),
                "state_energy_bars": _state_energy_bars(row),
                "action_drive_bars": _action_drive_bars(row),
                "top_state_items": _top_state_items(row, stage_id),
                "cognitive_feelings": dict(row.get("cognitive_feelings", {}) or {}),
                "focus": _frame_focus(row),
                "small_white_explanation": _frame_explanation(row, stage_id),
                "opportunities": list(row.get("opportunities", []) or [])[:2],
                "slip_event": dict(row.get("slip_event", {}) or {}),
                "source_row_tick": int(row.get("tick", 0) or 0),
                "display_only": True,
            }
            frames.append(frame)
            episode_tick += 1
    return frames


def _concat_audio_phrases(stages: dict[str, dict], output_root: Path) -> dict:
    sample_rate = 16000
    samples: list[float] = []
    phrases: list[str] = []
    sources: list[str] = []
    pause = [0.0] * int(sample_rate * 0.24)
    for index, stage_id in enumerate(STAGE_ORDER):
        stage = dict(stages.get(stage_id, {}) or {})
        phrase = str(stage.get("audio_phrase", "") or "")
        if not phrase or phrase in phrases:
            continue
        phrases.append(phrase)
        sapi = _sapi_wav_bytes(phrase)
        if sapi:
            phrase_samples = _samples_from_wav_bytes(sapi)
            sources.append("windows_sapi")
        else:
            phrase_samples = _speech_like_samples(phrase, phrase_index=index, amplitude=0.84, sample_rate=sample_rate)
            sources.append("speech_like_fallback")
        samples.extend(phrase_samples)
        samples.extend(pause)
    if not samples:
        samples = _speech_like_samples("请描述右边的水果", phrase_index=0, amplitude=0.84, sample_rate=sample_rate)
        phrases = ["请描述右边的水果"]
        sources = ["speech_like_fallback"]
    path = output_root / "p1l11_original_audio_episode.wav"
    _write_wav(path, samples, sample_rate=sample_rate)
    return {
        "path": str(path.resolve()),
        "phrases": phrases,
        "source_policy": sorted(set(sources)),
        "duration_seconds": _round4(len(samples) / sample_rate),
    }


def _object_weight_from_frame(frame: dict) -> dict[str, float]:
    scene = dict(frame.get("scene", {}) or {})
    target = dict(scene.get("target", {}) or {})
    distractor = dict(scene.get("distractor", {}) or {})
    cstar = dict(frame.get("cstar", {}) or {})
    revision = float((cstar.get("revision_opportunity", [{}]) or [{}])[0].get("support", 0.0) or 0.0) if cstar.get("revision_opportunity") else 0.0
    prediction = float(cstar.get("strength", 0.0) or 0.0)
    focus = dict(frame.get("focus", {}) or {})
    target_amp = 0.24 + prediction * 0.28 + revision * 0.16
    if str(focus.get("channel", "")).startswith("text"):
        target_amp *= 0.72
    distractor_amp = 0.10 + len(list(cstar.get("alternatives", []) or [])) * 0.055
    weights: dict[str, float] = {}
    if target.get("object"):
        weights[str(target["object"])] = target_amp
    if distractor.get("object"):
        weights[str(distractor["object"])] = distractor_amp
    if "replace" in list(frame.get("event_types", []) or []):
        weights["revision_click"] = max(weights.get("revision_click", 0.0), 0.38)
    if "commit" in list(frame.get("event_types", []) or []):
        weights["commit_tone"] = max(weights.get("commit_tone", 0.0), 0.42)
    return weights


def _write_inner_audio_timeline(frames: list[dict], output_root: Path) -> dict:
    sample_rate = 16000
    frame_duration = 0.1
    sample_count = max(1, int(len(frames) * frame_duration * sample_rate))
    samples = [0.0] * sample_count
    motifs = {
        "banana": 330.0,
        "apple": 660.0,
        "cup": 520.0,
        "ball": 430.0,
        "revision_click": 780.0,
        "commit_tone": 260.0,
    }
    weight_trace: list[dict] = []
    for frame_index, frame in enumerate(frames):
        weights = _object_weight_from_frame(frame)
        weight_trace.append({"tick": frame_index, **{key: _round4(value) for key, value in weights.items()}})
        start_idx = int(frame_index * frame_duration * sample_rate)
        end_idx = min(sample_count, start_idx + int(frame_duration * sample_rate))
        for key, weight in weights.items():
            freq = motifs.get(key, 440.0)
            amp = max(0.0, min(0.32, float(weight) * 0.23))
            for idx in range(start_idx, end_idx):
                local = (idx - start_idx) / sample_rate
                env = math.sin(math.pi * local / frame_duration) ** 1.4
                samples[idx] += math.sin(math.tau * freq * local) * env * amp
                samples[idx] += math.sin(math.tau * freq * 1.51 * local) * env * amp * 0.18
    peak = max([abs(sample) for sample in samples] or [1.0])
    if peak > 1e-9:
        samples = [max(-1.0, min(1.0, sample / peak * 0.82)) for sample in samples]
    path = output_root / "p1l11_state_pool_inner_audio_timeline.wav"
    _write_wav(path, samples, sample_rate=sample_rate)
    return {
        "path": str(path.resolve()),
        "basis": "state_pool_energy_weighted_timeline_synthesis",
        "raw_audio_replay_used": False,
        "duration_seconds": _round4(len(samples) / sample_rate),
        "weight_trace_sample": weight_trace[:: max(1, len(weight_trace) // 16)][:18],
    }


def _write_keyframe_png(frames: list[dict], output_root: Path) -> str:
    from PIL import Image, ImageDraw

    path = output_root / "p1l11_key_cognitive_frames.png"
    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    body_font = _summary_font(20)
    small_font = _summary_font(16)
    draw.rectangle((0, 0, 1280, 94), fill="#ffffff")
    draw.text((44, 24), "APV2.1 P1-L-11 长时多模态拟人证据播放器", font=title_font, fill="#17212b")
    draw.text((46, 62), "教学 -> 只奖惩 -> teacher-off 考题 -> 回读修订 -> 内部提交", font=small_font, fill="#60758a")
    selected = _representative_frames(frames)
    x_positions = [42, 354, 666, 978]
    for x, frame in zip(x_positions, selected[:4], strict=False):
        y = 126
        draw.rounded_rectangle((x, y, x + 260, y + 462), radius=8, fill="#ffffff", outline="#d7e1ea")
        draw.text((x + 16, y + 16), f"tick {frame.get('episode_tick')} / {frame.get('seconds')}s", font=small_font, fill="#60758a")
        draw.text((x + 16, y + 44), str(frame.get("stage_name", ""))[:18], font=small_font, fill="#17212b")
        draw.rounded_rectangle((x + 16, y + 86, x + 244, y + 210), radius=8, fill="#eef3f8", outline="#d7e1ea")
        scene = dict(frame.get("scene", {}) or {})
        target = dict(scene.get("target", {}) or {})
        distractor = dict(scene.get("distractor", {}) or {})
        _draw_object(draw, x + (68 if target.get("side") == "left" else 188), y + 148, target)
        _draw_object(draw, x + (68 if distractor.get("side") == "left" else 188), y + 148, distractor, alpha=True)
        draft = str(frame.get("visible_text", "") or "")
        draw.text((x + 16, y + 232), "草稿:", font=small_font, fill="#60758a")
        for line_idx, line in enumerate(_wrap_text(draw, draft or "(空)", body_font, 220)[:2]):
            draw.text((x + 16, y + 258 + line_idx * 27), line, font=body_font, fill="#1f6f68")
        yb = y + 326
        for bar in list(frame.get("state_energy_bars", []) or [])[:4]:
            value = float(bar.get("value", 0.0) or 0.0)
            draw.text((x + 16, yb), str(bar.get("label", ""))[:8], font=small_font, fill="#405261")
            draw.rectangle((x + 104, yb + 4, x + 238, yb + 16), fill="#edf3f7")
            draw.rectangle((x + 104, yb + 4, x + 104 + int(134 * value), yb + 16), fill="#1f6f68")
            yb += 26
        explanation = str(frame.get("small_white_explanation", ""))
        ty = y + 438
        for line in _wrap_text(draw, explanation, small_font, 220)[:3]:
            draw.text((x + 16, ty), line, font=small_font, fill="#405261")
            ty += 21
    draw.rounded_rectangle((44, 620, 1236, 674), radius=8, fill="#ffffff", outline="#d7e1ea")
    draw.text((72, 638), "注意: 这些重点画面是状态池/行动 trace 的观测台重建, 不是新增外置控制器。", font=small_font, fill="#60758a")
    image.save(path)
    return str(path.resolve())


def _draw_object(draw: Any, cx: int, cy: int, obj: dict, *, alpha: bool = False) -> None:
    color = str(obj.get("color", "#9aa6b2") or "#9aa6b2")
    outline = "#1f2933" if not alpha else "#92a2b1"
    if obj.get("object") == "banana":
        draw.arc((cx - 40, cy - 28, cx + 40, cy + 28), 20, 335, fill=color, width=15)
    elif obj.get("object") == "cup":
        draw.rounded_rectangle((cx - 28, cy - 34, cx + 28, cy + 30), radius=7, fill=color, outline=outline, width=2)
        draw.arc((cx + 20, cy - 12, cx + 50, cy + 18), -70, 90, fill=outline, width=4)
    elif obj.get("object") == "ball":
        draw.ellipse((cx - 32, cy - 32, cx + 32, cy + 32), fill=color, outline=outline, width=2)
    else:
        draw.ellipse((cx - 32, cy - 30, cx + 32, cy + 34), fill=color, outline=outline, width=2)
        draw.rectangle((cx - 4, cy - 50, cx + 4, cy - 28), fill="#77543a")


def _representative_frames(frames: list[dict]) -> list[dict]:
    wanted = []
    predicates = [
        lambda frame: frame.get("stage_id") == "strong_red_apple_left" and "insert" in frame.get("event_types", []),
        lambda frame: frame.get("stage_id") == "teacher_off_yellow_banana_right" and bool(frame.get("slip_event")),
        lambda frame: frame.get("stage_id") == "teacher_off_yellow_banana_right" and "replace" in frame.get("event_types", []),
        lambda frame: frame.get("stage_id") == "teacher_off_yellow_banana_right" and "commit" in frame.get("event_types", []),
    ]
    for predicate in predicates:
        found = next((frame for frame in frames if predicate(frame)), None)
        if found:
            wanted.append(found)
    return wanted or frames[:4]


def _build_media(frames: list[dict], source_payload: dict, output_root: Path) -> dict:
    stages = dict(source_payload.get("stages", {}) or {})
    original_audio = _concat_audio_phrases(stages, output_root)
    inner_audio = _write_inner_audio_timeline(frames, output_root)
    keyframe_png = _write_keyframe_png(frames, output_root)
    return {
        "schema_id": "p1l11_media/v1",
        "original_audio": original_audio,
        "inner_audio": inner_audio,
        "keyframe_png": keyframe_png,
    }


def _pass_conditions(source_payload: dict, frames: list[dict], media: dict) -> dict:
    stages = dict(source_payload.get("stages", {}) or {})
    teacher_off = dict(stages.get("teacher_off_yellow_banana_right", {}) or {})
    teacher_off_frames = [frame for frame in frames if frame.get("stage_id") == "teacher_off_yellow_banana_right"]
    frame_event_types = [event for frame in frames for event in list(frame.get("event_types", []) or [])]
    condition = {
        "source_p1l10_passed": bool((source_payload.get("summary", {}) or {}).get("passed")),
        "episode_has_100_plus_ticks": len(frames) >= 100,
        "teacher_off_final_commit_matches": teacher_off.get("committed_text") == teacher_off.get("target_text") == "黄色香蕉在右边",
        "teacher_off_no_action_bias": int(teacher_off.get("teacher_action_bias_count", 0)) == 0,
        "teacher_off_no_state_hint": int(teacher_off.get("teacher_state_item_count", 0)) == 0,
        "teacher_off_no_feedback": int(teacher_off.get("teacher_feedback_count", 0)) == 0,
        "teacher_off_has_slip_reread_replace_commit": bool(teacher_off.get("slip_events"))
        and "reread" in [event for frame in teacher_off_frames for event in list(frame.get("event_types", []) or [])]
        and "replace" in [event for frame in teacher_off_frames for event in list(frame.get("event_types", []) or [])]
        and "commit" in [event for frame in teacher_off_frames for event in list(frame.get("event_types", []) or [])],
        "frames_have_energy_field": all(frame.get("state_energy_bars") and frame.get("action_drive_bars") for frame in frames[: min(20, len(frames))]),
        "frames_have_cstar_and_revision_trace": any((frame.get("cstar", {}) or {}).get("next_token") for frame in frames)
        and any(frame.get("opportunities") for frame in frames),
        "media_artifacts_exist": all(
            Path(path).exists() and Path(path).stat().st_size > 200
            for path in [
                (media.get("original_audio", {}) or {}).get("path", ""),
                (media.get("inner_audio", {}) or {}).get("path", ""),
                media.get("keyframe_png", ""),
            ]
        ),
        "inner_audio_longer_than_p1l10": float((media.get("inner_audio", {}) or {}).get("duration_seconds", 0.0) or 0.0) >= 8.0,
        "inner_audio_not_raw_replay": bool((media.get("inner_audio", {}) or {}).get("raw_audio_replay_used") is False),
        "text_process_events_present": all(event in frame_event_types for event in ["insert", "reread", "replace", "commit"]),
    }
    return condition


def _build_payload(output_root: Path) -> dict:
    source_dir = output_root / "_source_p1l10"
    source_payload = run_p1l10_multimodal_draft_revision_loop(output_dir=source_dir)
    frames = _build_evidence_frames(source_payload)
    media = _build_media(frames, source_payload, output_root)
    pass_conditions = _pass_conditions(source_payload, frames, media)
    teacher_off = dict((source_payload.get("stages", {}) or {}).get("teacher_off_yellow_banana_right", {}) or {})
    payload = {
        "schema_id": "p1l11_long_multimodal_evidence_player/v1",
        "title": "APV2.1 P1-L-11 长时多模态拟人证据播放器",
        "artifact_id": ARTIFACT_ID,
        "source_experiment": {
            "artifact_id": "p1l10_multimodal_draft_revision_loop",
            "json": (source_payload.get("output_paths", {}) or {}).get("json", ""),
            "summary": source_payload.get("summary", {}),
        },
        "experiment_design": {
            "plain_goal": "让路人能看懂 AP 是怎样在连续 tick 中看图、听提示、写草稿、回读、修订并内部提交。",
            "taught_blocks": [
                "颜色积木: 红色、蓝色、绿色、黄色",
                "物体积木: 苹果、杯子、小球、香蕉",
                "位置积木: 在左边、在右边",
                "语序积木: 颜色 + 物体 + 位置",
                "行动节奏: 写入、回读、局部替换/删除、稳定后内部提交",
                "奖惩积木: 结果变好奖励, 结果变差惩罚, 反馈不携带行动参数",
            ],
            "teacher_off_exam": {
                "visual_input": "右边黄色香蕉, 左边绿色小球作为干扰",
                "audio_input": "请描述右边的水果",
                "full_answer_not_taught_as_action_param": True,
                "expected_internal_commit": "黄色香蕉在右边",
                "teacher_off_boundary": "action_bias=0, state_items=0, feedback=0",
            },
            "llm_or_teacher_role": "外部教师/LLM 可以在教学阶段做过程提示或结果奖惩; teacher-off 阶段关闭, 不替 AP 写答案。",
        },
        "philosophy": {
            "all_sa_first_class": "视觉、音频、文字、行动、感受、反馈都进入同一个状态场故事。",
            "cstar_energy": "C* 虚能量表示预测强烈度, 不是命令, 也不是标准答案。",
            "teacher_boundary": "教师是教育协议, 不是 AP 内部器官; 关闭时不能给动作参数、状态提示或奖惩。",
            "display_boundary": "证据播放器只读 trace, 不反过来控制 AP。",
            "audio_boundary": "内听音频是状态池能量加权合成, 不是原音频回放, 也不是高保真中文内心独白。",
        },
        "timing_policy": {
            "tick_seconds": 0.1,
            "episode_ticks": len(frames),
            "estimated_seconds": _round4(len(frames) * 0.1),
        },
        "frames": frames,
        "media": media,
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "teacher_off_final_commit": teacher_off.get("committed_text", ""),
            "teacher_off_target": teacher_off.get("target_text", ""),
            "teacher_off_operation_order": teacher_off.get("operation_order", []),
            "episode_stage_order": STAGE_ORDER,
            "representative_ticks": [frame.get("episode_tick") for frame in _representative_frames(frames)],
            "public_claim": "受控课程中出现多模态输入绑定、teacher-off 保留、回读自修订和白箱可审计的拟人过程。",
            "honest_limits": [
                "这不是开放世界完整视觉识别或语音理解证明。",
                "内听音频主要证明状态池能量可重建为听觉表征, 不保证人耳能听懂中文内容。",
                "完整答案只在外部评估/受控 C* 代理中出现, 不作为 teacher-off 行动参数。",
                "内部 commit 是草稿闭合 trace, 不是现实网络发送。",
            ],
        },
    }
    return payload


def run_p1l11_long_multimodal_evidence_player(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    json_path = output_root / "p1l11_long_multimodal_evidence_player_latest.json"
    html_path = output_root / "APV21_P1L11_long_multimodal_evidence_player.html"
    md_path = output_root / "APV21_P1L11_long_multimodal_evidence_player.md"
    png_path = output_root / "APV21_P1L11_summary.png"
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "html": str(html_path.resolve()),
        "markdown": str(md_path.resolve()),
        "summary_png": str(png_path.resolve()),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_markdown(payload), encoding="utf-8")
    html_path.write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, png_path)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    design = dict(payload.get("experiment_design", {}) or {})
    media = dict(payload.get("media", {}) or {})
    lines = [
        "# APV2.1 P1-L-11 长时多模态拟人证据播放器",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- episode: {payload.get('timing_policy', {}).get('episode_ticks')} tick / 约 {payload.get('timing_policy', {}).get('estimated_seconds')} 秒",
        f"- teacher-off 最终内部提交: `{summary.get('teacher_off_final_commit', '')}`",
        f"- teacher-off 目标: `{summary.get('teacher_off_target', '')}`",
        f"- 操作顺序: `{summary.get('teacher_off_operation_order', [])}`",
        "",
        "## 小白版: 这个实验在干什么",
        "",
        str(design.get("plain_goal", "")),
        "",
        "## 教了什么积木",
    ]
    for item in list(design.get("taught_blocks", []) or []):
        lines.append(f"- {item}")
    exam = dict(design.get("teacher_off_exam", {}) or {})
    lines.extend(
        [
            "",
            "## 最终考题",
            "",
            f"- 视觉输入: {exam.get('visual_input')}",
            f"- 音频输入: {exam.get('audio_input')}",
            f"- 期望内部提交: `{exam.get('expected_internal_commit')}`",
            f"- teacher-off 边界: {exam.get('teacher_off_boundary')}",
            f"- 完整答案没有作为行动参数传给 AP: {exam.get('full_answer_not_taught_as_action_param')}",
            "",
            "## 关键拟人过程",
        ]
    )
    for frame in _representative_frames(list(payload.get("frames", []) or [])):
        lines.append(
            f"- tick {frame.get('episode_tick')} ({frame.get('seconds')}s): `{frame.get('visible_text')}` - {frame.get('small_white_explanation')}"
        )
    lines.extend(["", "## 哲学解释"])
    for key, value in dict(payload.get("philosophy", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 验收项"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 诚实边界"])
    for item in list(summary.get("honest_limits", []) or []):
        lines.append(f"- {item}")
    lines.extend(["", "## 媒体文件"])
    lines.append(f"- 原始音频 episode: `{(media.get('original_audio', {}) or {}).get('path')}`")
    lines.append(f"- 状态池内听 timeline: `{(media.get('inner_audio', {}) or {}).get('path')}`")
    lines.append(f"- 关键帧摘要图: `{media.get('keyframe_png')}`")
    return "\n".join(lines) + "\n"


def _data_uri(path: str, mime: str) -> str:
    data = Path(path).read_bytes()
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    design = dict(payload.get("experiment_design", {}) or {})
    media = dict(payload.get("media", {}) or {})
    frames = list(payload.get("frames", []) or [])
    original_audio_uri = _data_uri((media.get("original_audio", {}) or {})["path"], "audio/wav")
    inner_audio_uri = _data_uri((media.get("inner_audio", {}) or {})["path"], "audio/wav")
    keyframe_uri = _data_uri(media["keyframe_png"], "image/png")
    frames_json = json.dumps(frames, ensure_ascii=False)
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    taught = "".join(f"<li>{_html_escape(item)}</li>" for item in list(design.get("taught_blocks", []) or []))
    limits = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("honest_limits", []) or []))
    philosophy = "".join(
        f"<li><b>{_html_escape(key)}</b>: {_html_escape(value)}</li>"
        for key, value in dict(payload.get("philosophy", {}) or {}).items()
    )
    representative = "".join(
        f"<tr><td>{frame.get('episode_tick')}</td><td>{_html_escape(frame.get('stage_name'))}</td><td>{_html_escape(frame.get('visible_text'))}</td><td>{_html_escape(frame.get('small_white_explanation'))}</td></tr>"
        for frame in _representative_frames(frames)
    )
    exam = dict(design.get("teacher_off_exam", {}) or {})
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-11 长时多模态拟人证据播放器</title>
  <style>
    :root {{ color-scheme: light; --ink:#17212b; --muted:#60758a; --line:#d7e1ea; --bg:#f6f8fb; --panel:#ffffff; --green:#1f6f68; --amber:#b7791f; --red:#a34b38; --blue:#2b6cb0; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.65 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ background:#fff; border-bottom:1px solid var(--line); padding:34px 44px 24px; }}
    h1 {{ margin:0 0 10px; font-size:32px; letter-spacing:0; }}
    h2 {{ margin:0 0 12px; font-size:22px; }}
    h3 {{ margin:0 0 8px; font-size:17px; }}
    p {{ color:var(--muted); margin:0 0 12px; }}
    main {{ max-width:1320px; margin:0 auto; padding:24px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:14px; margin-top:18px; }}
    .metric,.panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:16px; margin-bottom:16px; }}
    .metric .label {{ color:var(--muted); font-size:13px; }}
    .metric .value {{ color:var(--green); font-size:24px; font-weight:700; word-break:break-word; }}
    .two {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
    .three {{ display:grid; grid-template-columns:1.05fr 1fr 1fr; gap:16px; }}
    img {{ width:100%; border:1px solid var(--line); border-radius:8px; }}
    audio {{ width:100%; margin:8px 0 16px; }}
    ul {{ line-height:1.85; padding-left:22px; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    code {{ background:#edf3f7; padding:2px 5px; border-radius:4px; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; }}
    th,td {{ border-top:1px solid var(--line); padding:8px; text-align:left; vertical-align:top; }}
    th {{ background:#eef3f8; color:#405261; }}
    .player {{ display:grid; grid-template-columns:1.05fr 1fr; gap:16px; }}
    .screen {{ min-height:420px; background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    .scene {{ height:210px; border:1px solid var(--line); border-radius:8px; background:linear-gradient(#eef3f8,#f8fafc); position:relative; overflow:hidden; }}
    .object {{ position:absolute; width:88px; height:88px; top:72px; display:flex; align-items:center; justify-content:center; color:#17212b; font-weight:700; border:2px solid #1f2933; }}
    .object.left {{ left:72px; }}
    .object.right {{ right:72px; }}
    .object.apple,.object.ball {{ border-radius:50%; }}
    .object.cup {{ border-radius:10px 10px 18px 18px; }}
    .object.banana {{ width:130px; height:60px; border-radius:60% 20% 60% 20%; transform:rotate(-10deg); top:86px; }}
    .object.dim {{ opacity:.38; filter:blur(1.2px); }}
    .focus-ring {{ position:absolute; width:150px; height:120px; top:56px; border:3px solid var(--green); border-radius:50%; box-shadow:0 0 0 999px rgba(247,249,251,.24); pointer-events:none; }}
    .focus-ring.left {{ left:42px; }}
    .focus-ring.right {{ right:42px; }}
    .draft {{ margin-top:12px; padding:14px; background:#f8fafc; border:1px solid var(--line); border-radius:8px; min-height:68px; font-size:28px; color:var(--green); font-weight:700; word-break:break-word; }}
    .bar-row {{ display:grid; grid-template-columns:112px 1fr 46px; gap:8px; align-items:center; margin:7px 0; }}
    .bar-bg {{ height:13px; background:#edf3f7; border-radius:999px; overflow:hidden; }}
    .bar-fill {{ height:100%; background:var(--green); border-radius:999px; }}
    .bar-fill.virtual {{ background:var(--blue); }}
    .bar-fill.feeling {{ background:var(--amber); }}
    .bar-fill.selected {{ background:var(--red); }}
    .tickline {{ display:flex; gap:10px; align-items:center; margin:8px 0 16px; }}
    input[type=range] {{ width:100%; }}
    button {{ border:1px solid var(--line); background:#fff; border-radius:8px; padding:8px 12px; cursor:pointer; color:var(--ink); }}
    .note {{ color:var(--muted); }}
    .boundary {{ border-left:4px solid var(--red); }}
    @media (max-width: 980px) {{ .two,.three,.player {{ grid-template-columns:1fr; }} header {{ padding:24px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-11 长时多模态拟人证据播放器</h1>
  <p>{_html_escape(design.get('plain_goal', ''))}</p>
  <section class="metrics">
    <div class="metric"><div class="label">episode 时长</div><div class="value">{payload.get('timing_policy', {}).get('episode_ticks')} tick / {payload.get('timing_policy', {}).get('estimated_seconds')} 秒</div></div>
    <div class="metric"><div class="label">teacher-off 最终内部提交</div><div class="value">{_html_escape(summary.get('teacher_off_final_commit', ''))}</div></div>
    <div class="metric"><div class="label">总体验收</div><div class="value">{'PASS' if summary.get('passed') else 'FAIL'}</div></div>
  </section>
</header>
<main>
  <section class="three">
    <section class="panel"><h2>实验怎么设计</h2><p>{_html_escape(design.get('plain_goal', ''))}</p><ul>{taught}</ul></section>
    <section class="panel"><h2>最终考题</h2><p>视觉: {_html_escape(exam.get('visual_input'))}</p><p>音频: {_html_escape(exam.get('audio_input'))}</p><p>目标内部提交: <code>{_html_escape(exam.get('expected_internal_commit'))}</code></p><p>{_html_escape(exam.get('teacher_off_boundary'))}</p></section>
    <section class="panel"><h2>音频证据</h2><p>原始输入音频 episode</p><audio controls src="{original_audio_uri}"></audio><p>状态池能量加权内听 timeline, 非原音频回放</p><audio controls src="{inner_audio_uri}"></audio></section>
  </section>
  <section class="panel"><h2>关键帧摘要图</h2><img src="{keyframe_uri}" alt="P1-L-11 key frames"/></section>
  <section class="panel">
    <h2>连续 tick 证据播放器</h2>
    <div class="tickline"><button id="playBtn">播放</button><input id="tickSlider" type="range" min="0" max="{max(0, len(frames)-1)}" value="0"/><span id="tickLabel"></span></div>
    <div class="player">
      <div class="screen">
        <h3 id="stageName"></h3>
        <p id="frameExplain"></p>
        <div class="scene" id="scene"></div>
        <div class="draft" id="draft"></div>
        <p class="note" id="actions"></p>
      </div>
      <div class="screen">
        <h3>状态场 / 行动驱动力</h3>
        <div id="energyBars"></div>
        <h3>C* 与修订机会</h3>
        <div id="cstar"></div>
        <h3>行动候选</h3>
        <div id="actionBars"></div>
      </div>
    </div>
  </section>
  <section class="two">
    <section class="panel"><h2>代表性拟人细节</h2><table><thead><tr><th>tick</th><th>阶段</th><th>草稿</th><th>解释</th></tr></thead><tbody>{representative}</tbody></table></section>
    <section class="panel"><h2>验收项</h2><ul>{conditions}</ul></section>
  </section>
  <section class="panel"><h2>哲学解释</h2><ul>{philosophy}</ul></section>
  <section class="panel boundary"><h2>诚实边界</h2><ul>{limits}</ul></section>
</main>
<script>
const FRAMES = {frames_json};
const slider = document.getElementById('tickSlider');
const tickLabel = document.getElementById('tickLabel');
const playBtn = document.getElementById('playBtn');
let timer = null;
function esc(text) {{
  return String(text ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}
function bar(row, selected=false) {{
  const value = Math.max(0, Math.min(1, Number(row.value ?? row.normalized ?? 0)));
  const kind = selected ? 'selected' : esc(row.kind || '');
  return `<div class="bar-row"><span>${{esc(row.label || '')}}</span><span class="bar-bg"><span class="bar-fill ${{kind}}" style="width:${{Math.round(value*100)}}%"></span></span><span>${{Math.round(value*100)}}%</span></div>`;
}}
function drawScene(frame) {{
  const scene = frame.scene || {{}};
  const target = scene.target || {{}};
  const distractor = scene.distractor || {{}};
  const focusSide = scene.target_side || 'right';
  const objectHtml = [target, distractor].filter(o => o && o.object).map(o => {{
    const cls = `object ${{esc(o.side)}} ${{esc(o.object)}} ${{o.role === 'target' ? '' : 'dim'}}`;
    return `<div class="${{cls}}" style="background:${{esc(o.color || '#9aa6b2')}}">${{esc(o.label || '')}}</div>`;
  }}).join('');
  return objectHtml + `<div class="focus-ring ${{esc(focusSide)}}"></div>`;
}}
function render(index) {{
  const frame = FRAMES[Math.max(0, Math.min(FRAMES.length - 1, index))] || {{}};
  slider.value = frame.episode_tick || 0;
  tickLabel.textContent = `tick ${{frame.episode_tick}} / ${{frame.seconds}}s`;
  document.getElementById('stageName').textContent = frame.stage_name || '';
  document.getElementById('frameExplain').textContent = frame.small_white_explanation || '';
  document.getElementById('scene').innerHTML = drawScene(frame);
  document.getElementById('draft').textContent = frame.visible_text || '(空草稿)';
  document.getElementById('actions').textContent = `行动: ${{(frame.selected_actions || []).join(', ') || '无明显文本动作'}}`;
  document.getElementById('energyBars').innerHTML = (frame.state_energy_bars || []).map(row => bar(row)).join('');
  const cstar = frame.cstar || {{}};
  const opp = (cstar.revision_opportunity || [])[0] || {{}};
  document.getElementById('cstar').innerHTML = `<p>后继预测: <code>${{esc(cstar.next_token || '')}}</code> / 来源 ${{esc(cstar.source_block || '')}} / 强度 ${{esc(cstar.strength || 0)}}</p><p>修订机会: ${{esc(opp.operation || '无')}} ${{esc(opp.from_text || '')}} -> ${{esc(opp.candidate_text || '')}}</p>`;
  document.getElementById('actionBars').innerHTML = (frame.action_drive_bars || []).map(row => bar(row, row.selected)).join('');
}}
slider.addEventListener('input', () => render(Number(slider.value)));
playBtn.addEventListener('click', () => {{
  if (timer) {{
    clearInterval(timer); timer = null; playBtn.textContent = '播放'; return;
  }}
  playBtn.textContent = '暂停';
  timer = setInterval(() => {{
    let next = Number(slider.value) + 1;
    if (next >= FRAMES.length) {{ next = 0; }}
    render(next);
  }}, 180);
}});
render(0);
</script>
</body>
</html>"""


def _summary_png(payload: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(31)
    body_font = _summary_font(22)
    small_font = _summary_font(17)
    metric_font = _summary_font(34)
    summary = dict(payload.get("summary", {}) or {})
    timing = dict(payload.get("timing_policy", {}) or {})
    draw.rectangle((0, 0, 1280, 106), fill="#ffffff")
    draw.text((44, 26), "APV2.1 P1-L-11 长时多模态拟人证据播放器", font=title_font, fill="#17212b")
    draw.text((46, 70), "把看图、听音、写草稿、回读、修订、提交做成连续 tick 证据", font=small_font, fill="#60758a")
    metrics = [
        (f"{timing.get('episode_ticks')} tick / {timing.get('estimated_seconds')} 秒", "连续 episode"),
        (str(summary.get("teacher_off_final_commit", "")), "teacher-off 内部提交"),
        ("PASS" if summary.get("passed") else "FAIL", "总体验收"),
    ]
    y = 138
    for value, label in metrics:
        draw.rounded_rectangle((44, y, 1236, y + 92), radius=8, fill="#ffffff", outline="#d7e1ea")
        draw.text((72, y + 14), label, font=small_font, fill="#60758a")
        wrapped = _wrap_text(draw, value, metric_font if len(value) <= 16 else body_font, 1050)
        draw.text((72, y + 42), wrapped[0] if wrapped else value, font=metric_font if len(value) <= 16 else body_font, fill="#1f6f68")
        y += 112
    y += 8
    for text in [
        "教学只给积木和反馈, teacher-off 阶段 action_bias/state_items/feedback 全为 0。",
        "展示页可逐 tick 查看状态场能量、C* 后继预测、修订机会和行动驱动力。",
        "内听音频是状态池能量加权合成, 不是原始音频回放。",
        "结论限定在受控课程泛化和拟人草稿修订闭环。",
    ]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((72, y), line, font=small_font, fill="#17212b")
            y += 25
    draw.rounded_rectangle((44, 620, 1236, 674), radius=8, fill="#ffffff", outline="#d7e1ea")
    draw.text((72, 638), "输出文件包含 HTML 播放器、Markdown 报告、JSON trace、原始音频和内听 timeline。", font=small_font, fill="#60758a")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l11_long_multimodal_evidence_player(), ensure_ascii=False, indent=2))
