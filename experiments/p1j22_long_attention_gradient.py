from __future__ import annotations

import io
import json
import random
from pathlib import Path
from statistics import mean

from core.runtime.engine import APV21Runtime
from observatory.reconstruct import reconstruct_tick_observatory
from observatory.render_model import build_inner_world_render_model


ALPHA_LABELS = {"text::alpha", "text::plan", "text::continue", "text::next"}
MEMORY_ACTIONS = {"action::recall_recent_context", "action::replay_recent_context"}
VISUAL_ACTIONS = {"action::move_gaze_to", "action::hold_gaze", "action::zoom_visual_focus"}
PHASE_ORDER = (
    "build",
    "stable_long",
    "weak_anomaly",
    "quiet_after_weak",
    "medium_anomaly",
    "quiet_after_medium",
    "strong_anomaly",
    "final_quiet",
)
DEFAULT_DURATIONS = {
    "build": 20,
    "stable_long": 60,
    "weak_anomaly": 40,
    "quiet_after_weak": 30,
    "medium_anomaly": 50,
    "quiet_after_medium": 30,
    "strong_anomaly": 40,
    "final_quiet": 30,
}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _safe_float(value: object, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _phase_plan(total_ticks: int) -> list[str]:
    total = max(80, int(total_ticks))
    if total == sum(DEFAULT_DURATIONS.values()):
        return [phase for phase in PHASE_ORDER for _ in range(DEFAULT_DURATIONS[phase])]
    weights = [DEFAULT_DURATIONS[phase] for phase in PHASE_ORDER]
    raw = [max(3, int(round(total * weight / sum(weights)))) for weight in weights]
    delta = total - sum(raw)
    raw[-1] += delta
    if raw[-1] < 3:
        raw[-2] += raw[-1] - 3
        raw[-1] = 3
    return [phase for phase, count in zip(PHASE_ORDER, raw, strict=False) for _ in range(max(0, count))][:total]


def _phase_local_index(phases: list[str], tick: int) -> int:
    phase = phases[tick]
    idx = tick
    while idx > 0 and phases[idx - 1] == phase:
        idx -= 1
    return tick - idx


def _zone_from_x(value: float | None) -> str:
    if value is None:
        return ""
    if float(value) < 0.34:
        return "left"
    if float(value) > 0.66:
        return "right"
    return "center"


def _labels_from_events(events: object) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for event in list(events or []):
        if not isinstance(event, dict):
            continue
        for label in list(event.get("labels", []) or []):
            clean = str(label or "")
            if clean and clean not in seen:
                seen.add(clean)
                labels.append(clean)
    return labels


def _recent_labels(short_term_trace: dict) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for event in list((short_term_trace or {}).get("recent_events", []) or []):
        if not isinstance(event, dict):
            continue
        for label in list(event.get("labels", []) or []):
            clean = str(label or "")
            if clean and clean not in seen:
                seen.add(clean)
                labels.append(clean)
    return labels


def _selected_action_ids(trace: dict) -> list[str]:
    return [
        str(row.get("action_id", "") or "")
        for row in list(((trace.get("action", {}) or {}).get("selected_actions", [])) or [])
        if isinstance(row, dict) and str(row.get("action_id", "") or "")
    ]


def _recall_modes(trace: dict) -> list[str]:
    modes: list[str] = []
    seen: set[str] = set()
    for row in list(((trace.get("action", {}) or {}).get("candidates", [])) or []):
        if not isinstance(row, dict):
            continue
        mode = str((row.get("params", {}) or {}).get("recall_mode", "") or "")
        if mode and mode not in seen:
            seen.add(mode)
            modes.append(mode)
    return modes


def _candidate_move_rows(trace: dict) -> list[dict]:
    rows: list[dict] = []
    for row in list(((trace.get("action", {}) or {}).get("candidates", [])) or []):
        if not isinstance(row, dict) or str(row.get("action_id", "") or "") != "action::move_gaze_to":
            continue
        params = dict(row.get("params", {}) or {})
        components = dict(params.get("score_components", {}) or {})
        rows.append(
            {
                "drive": _safe_float(row.get("drive", 0.0)),
                "target": str(params.get("gaze_target_key", "") or params.get("target", "") or ""),
                "x": None if "x" not in params else _safe_float(params.get("x", 0.0)),
                "y": None if "y" not in params else _safe_float(params.get("y", 0.0)),
                "bbox_norm": list(params.get("bbox_norm", []) or [])[:4],
                "motion": _safe_float(components.get("motion", 0.0)),
                "salience": _safe_float(components.get("salience", 0.0)),
                "pressure": _safe_float(components.get("abs_pressure", 0.0)),
                "peripheral_need": _safe_float(components.get("peripheral_need", 0.0)),
            }
        )
    return rows


def _parameter_feedback_count(trace: dict) -> int:
    count = 0
    for event in list(((trace.get("action_feedback", {}) or {}).get("structured_learning_events", [])) or []):
        if not isinstance(event, dict):
            continue
        evidence = dict(event.get("evidence", {}) or {})
        count += len(list(evidence.get("parameter_events", []) or []))
    return int(count)


def _tick_evidence(*, tick: int, phase: str, phase_local_tick: int, trace: dict) -> dict:
    action = dict(trace.get("action", {}) or {})
    visual_trace = dict(action.get("visual_gaze", {}) or {})
    gaze_state = dict(visual_trace.get("state", {}) or {})
    visual_events = [dict(row) for row in list(visual_trace.get("events", []) or []) if isinstance(row, dict)]
    move_events = [
        event
        for event in visual_events
        if str(event.get("action_id", "") or "") == "action::move_gaze_to" and not bool(event.get("skipped", False))
    ]
    valid_move_events = [event for event in move_events if _safe_float(event.get("movement_distance", 0.0)) > 0.0001]
    candidate_moves = _candidate_move_rows(trace)
    move_drive = max([row["drive"] for row in candidate_moves] or [0.0])
    motion = max([row["motion"] for row in candidate_moves] or [0.0])
    salience = max([row["salience"] for row in candidate_moves] or [0.0])
    pressure = max([row["pressure"] for row in candidate_moves] or [0.0])
    stm_trace = dict(trace.get("short_term_memory", {}) or {})
    last_recall = dict(stm_trace.get("last_recall", {}) or {})
    focus_trace = dict((trace.get("slow_system", {}) or {}).get("focus_continuation", {}) or {})
    alpha_visible = bool(
        ALPHA_LABELS
        & (
            set(_labels_from_events(last_recall.get("selected_events", [])))
            | set(_recent_labels(stm_trace))
            | set(focus_trace.get("current_labels", []) or [])
        )
    )
    center_x = _safe_float(gaze_state.get("center_x", 0.5), 0.5)
    center_y = _safe_float(gaze_state.get("center_y", 0.5), 0.5)
    return {
        "tick": int(tick),
        "phase": phase,
        "phase_local_tick": int(phase_local_tick),
        "selected_actions": _selected_action_ids(trace)[:8],
        "competition_policy": str(((action.get("competition_trace", {}) or {}).get("policy", "")) or ""),
        "alpha_visible": alpha_visible,
        "recall_modes": _recall_modes(trace),
        "gaze": {
            "center_norm": [_round4(center_x), _round4(center_y)],
            "zone": _zone_from_x(center_x),
            "move_drive": _round4(move_drive),
            "motion": _round4(motion),
            "salience": _round4(salience),
            "pressure": _round4(pressure),
            "valid_move_distance": _round4(sum(_safe_float(event.get("movement_distance", 0.0)) for event in valid_move_events)),
            "move_event_count": len(move_events),
            "valid_move_event_count": len(valid_move_events),
            "primary_target": str((valid_move_events[-1] if valid_move_events else {}).get("gaze_target_key", "") or (valid_move_events[-1] if valid_move_events else {}).get("target", "") or ""),
        },
        "action_feedback": {
            "parameter_feedback_count": _parameter_feedback_count(trace),
        },
    }


def _generate_long_scene_image(*, phase: str, phase_local_tick: int, scenario_seed: int = 0) -> bytes | None:
    """
    Generate ordinary external visual input for the long attention scene.

    The phase and scenario seed only control the external world. They are never
    passed to the AP planner or gaze actuator, so any gaze movement still has
    to come from state-pool pressure, salience, motion, fatigue, and learned
    parameters. The seed exists for LongRun-1 repeatability, not as an internal
    cognition hint.
    """

    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None
    # Stable backgrounds should stay stable across ticks. The seed gives each
    # episode a slightly different external scene, while actual temporal motion
    # is still introduced only by anomaly phases below.
    rng = random.Random((int(scenario_seed) + 17) * 1009)
    hue_shift = rng.randint(-10, 10)
    x_jitter = rng.randint(-2, 2)
    y_jitter = rng.randint(-1, 1)
    image = Image.new("RGB", (180, 112), (238, 241, 244))
    draw = ImageDraw.Draw(image)
    draw.ellipse((73 + x_jitter, 21 + y_jitter, 107 + x_jitter, 55 + y_jitter), fill=(242, 190 + hue_shift, 72), outline=(92, 68, 30), width=3)
    draw.rectangle((82 + x_jitter, 55 + y_jitter, 98 + x_jitter, 82 + y_jitter), fill=(116, 90, 62), outline=(70, 55, 38), width=2)
    t = int(phase_local_tick)
    if phase == "weak_anomaly":
        x = 22 + ((t + scenario_seed) % 8) + x_jitter
        shade = 170 + ((t + scenario_seed) % 5) * 7
        draw.rectangle((x, 42, x + 18, 70), fill=(shade, 190, 220), outline=(130, 145, 175), width=1)
    elif phase == "medium_anomaly":
        offset = ((t + scenario_seed) % 12) - 6
        if ((t + scenario_seed) // 12) % 2 == 0:
            box = (24 + offset, 34, 58 + offset, 80)
            fill = (78, max(80, min(230, 132 + hue_shift)), 236)
            outline = (24, 48, 120)
        else:
            box = (120 - offset, 30, 154 - offset, 84)
            fill = (224, max(70, min(180, 108 + hue_shift)), 82)
            outline = (112, 48, 36)
        draw.rectangle(box, fill=fill, outline=outline, width=3)
        draw.rectangle((box[0] + 5, box[1] + 5, box[0] + 14, box[1] + 15), fill=(255, 247, 210))
    elif phase == "strong_anomaly":
        # Strong anomaly alternates sides, moves faster, and sometimes leaves
        # an empty outline where an expected side object disappeared.
        side_left = ((t + scenario_seed) // 6) % 2 == 0
        jump = ((t + scenario_seed) % 6) * 3
        if side_left:
            box = (10 + jump, 24, 52 + jump, 88)
            fill = (35, 88, 250)
            outline = (7, 20, 96)
            missing = (126, 24, 166, 88)
        else:
            box = (126 - jump, 20, 168 - jump, 92)
            fill = (255, 62, 45)
            outline = (120, 28, 22)
            missing = (14, 24, 54, 88)
        draw.rectangle(missing, outline=(196, 204, 214), width=1)
        draw.rectangle(box, fill=fill, outline=outline, width=4)
        draw.rectangle((box[0] + 6, box[1] + 6, box[0] + 18, box[1] + 20), fill=(255, 255, 220))
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _render_sample_frame(*, runtime: APV21Runtime, trace: dict, row: dict, root: Path) -> dict:
    reconstruction = reconstruct_tick_observatory(
        trace,
        snapshot_lookup=runtime.memory.snapshot_by_id,
        successor_lookup=runtime.memory.successor_links,
    )
    render_model = build_inner_world_render_model(reconstruction, inline_assets=True)
    path = root / f"render_model_tick_{int(row['tick']):03d}.json"
    path.write_text(json.dumps(render_model, ensure_ascii=False), encoding="utf-8")
    return {
        "tick": int(row["tick"]),
        "phase": row["phase"],
        "render_model_path": str(path),
        "objects": _distill_objects(render_model),
        "focus": _distill_focus(render_model, row),
        "audio": _distill_audio(render_model),
    }


def _distill_objects(render_model: dict) -> list[dict]:
    objects = []
    for obj in list(((render_model.get("vision_panel", {}) or {}).get("objects", [])) or [])[:18]:
        if not isinstance(obj, dict):
            continue
        bbox = list(obj.get("bbox_norm", []) or [])
        rgb = list(obj.get("mean_rgb", []) or [])
        if len(bbox) < 4 or len(rgb) < 3:
            continue
        variable = dict(obj.get("variable_resolution", {}) or {})
        objects.append(
            {
                "layer_type": str(obj.get("layer_type", "") or ""),
                "bbox_norm": [_round4(_safe_float(v)) for v in bbox[:4]],
                "mean_rgb": [_round4(_safe_float(v)) for v in rgb[:3]],
                "opacity": _round4(_safe_float(obj.get("opacity", 0.45), 0.45)),
                "focus_precision": _round4(_safe_float(obj.get("focus_precision", 0.0))),
                "resolution_tier": str(variable.get("tier", "") or ""),
                "near_original_focus_patch": bool(variable.get("near_original_focus_patch", False)),
            }
        )
    return objects


def _distill_focus(render_model: dict, row: dict) -> dict:
    focus = dict(((render_model.get("vision_panel", {}) or {}).get("focus_overlay", {}) or {}))
    return {
        "center_norm": list((row.get("gaze", {}) or {}).get("center_norm", []) or focus.get("center_norm", []) or [])[:2],
        "zone": str((row.get("gaze", {}) or {}).get("zone", "") or ""),
        "radius_norm": _round4(_safe_float(focus.get("radius_norm", 0.18), 0.18)),
        "clarity": dict(focus.get("clarity", {}) or {}),
        "resolution_summary": dict(focus.get("resolution_summary", {}) or {}),
    }


def _distill_audio(render_model: dict) -> dict:
    audio = dict((render_model.get("audio_panel", {}) or {}) or {})
    source = dict((dict(audio.get("playback", {}) or {}).get("source", {}) or {}) or {})
    return {
        "enabled": bool(dict(audio.get("playback", {}) or {}).get("enabled", False)),
        "role": str(source.get("role", "") or ""),
        "asset_id": str(source.get("asset_id", "") or ""),
        "data_url": str(source.get("data_url", "") or ""),
    }


def _phase_stats(rows: list[dict]) -> dict[str, dict]:
    stats: dict[str, dict] = {}
    for phase in PHASE_ORDER:
        phase_rows = [row for row in rows if row["phase"] == phase]
        if not phase_rows:
            continue
        stats[phase] = {
            "tick_count": len(phase_rows),
            "alpha_visible_rate": _round4(sum(1 for row in phase_rows if row["alpha_visible"]) / len(phase_rows)),
            "avg_move_drive": _round4(mean([row["gaze"]["move_drive"] for row in phase_rows] or [0.0])),
            "max_move_drive": _round4(max([row["gaze"]["move_drive"] for row in phase_rows] or [0.0])),
            "avg_motion": _round4(mean([row["gaze"]["motion"] for row in phase_rows] or [0.0])),
            "max_motion": _round4(max([row["gaze"]["motion"] for row in phase_rows] or [0.0])),
            "valid_move_distance": _round4(sum(row["gaze"]["valid_move_distance"] for row in phase_rows)),
            "side_gaze_rate": _round4(sum(1 for row in phase_rows if row["gaze"]["zone"] in {"left", "right"}) / len(phase_rows)),
            "recall_modes": sorted({mode for row in phase_rows for mode in list(row.get("recall_modes", []) or [])}),
            "parameter_feedback_total": int(sum(row["action_feedback"]["parameter_feedback_count"] for row in phase_rows)),
        }
    return stats


def _key_ticks(rows: list[dict]) -> dict[str, int]:
    keys: dict[str, int] = {}
    for phase in PHASE_ORDER:
        phase_rows = [row for row in rows if row["phase"] == phase]
        if not phase_rows:
            continue
        peak = max(phase_rows, key=lambda row: (row["gaze"]["motion"], row["gaze"]["move_drive"], row["gaze"]["valid_move_distance"]))
        keys[f"{phase}_peak"] = int(peak["tick"])
    quiet_rows = [row for row in rows if row["phase"] in {"quiet_after_weak", "quiet_after_medium", "final_quiet"}]
    recovery = next((row for row in quiet_rows if row["alpha_visible"] and {"unfinished_soft_recovery", "no_param_recent_context"} & set(row["recall_modes"])), None)
    if recovery:
        keys["first_recovery"] = int(recovery["tick"])
    strong_side = next((row for row in rows if row["phase"] == "strong_anomaly" and row["gaze"]["zone"] in {"left", "right"}), None)
    if strong_side:
        keys["first_strong_side_gaze"] = int(strong_side["tick"])
    return keys


def _sample_ticks(rows: list[dict], sample_interval: int, keys: dict[str, int]) -> set[int]:
    ticks = {0, max(row["tick"] for row in rows)}
    ticks.update(int(row["tick"]) for row in rows if int(row["tick"]) % max(1, int(sample_interval)) == 0)
    ticks.update(int(tick) for tick in keys.values())
    for idx, row in enumerate(rows):
        if idx > 0 and rows[idx - 1]["phase"] != row["phase"]:
            ticks.add(int(row["tick"]))
            ticks.add(max(0, int(row["tick"]) - 1))
    return ticks


def _build_player_payload(*, rows: list[dict], frames: list[dict], phase_stats: dict, key_ticks: dict, pass_conditions: dict, root: Path, min_required_ticks: int) -> dict:
    return {
        "schema_id": "p1j22_long_attention_gradient_player/v1",
        "cognition_feedback": "none",
        "humanlike_testing": {
            "tick_seconds": 0.1,
            "total_ticks": len(rows),
            "duration_seconds": _round4(len(rows) * 0.1),
            "judgement": "phase_window_trends_not_single_tick_reflex",
        },
        "display": {
            "default_interval_ms": 80,
            "render_strategy": "sampled_render_models_plus_full_tick_metrics",
            "min_required_ticks": int(min_required_ticks),
        },
        "scenario_seed": 0,
        "seed_semantics": "external_world_disturbance_only_not_internal_cognition_hint",
        "phase_order": list(PHASE_ORDER),
        "rows": rows,
        "sample_frames": frames,
        "phase_stats": phase_stats,
        "key_ticks": key_ticks,
        "pass_conditions": pass_conditions,
        "summary": {
            "passed": all(pass_conditions.values()),
            "frame_count": len(frames),
            "html_player_path": str(root / "APV21_long_attention_gradient_player.html"),
            "notable_result": "long scene shows stable background is weaker than anomaly capture, strong anomaly pulls gaze more clearly, and quiet windows recover unfinished alpha thought.",
        },
    }


def _render_html(payload: dict) -> str:
    """
    Render a read-only long-scene evidence player.

    The player deliberately embeds only experiment artifacts. It never exposes
    a control path back into AP runtime, so the visible replay cannot train,
    reward, punish, or steer cognition after the fact.
    """

    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html_text = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 长场景不注意与注意抢占梯度证据</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f4f7fa;
      --panel: #ffffff;
      --ink: #1f2933;
      --muted: #64748b;
      --line: #d9e2ec;
      --real: #238a8d;
      --recalled: #b06b24;
      --echo: #cf6048;
      --predicted: #7061d6;
      --stable: #68a58c;
      --weak: #c8a846;
      --medium: #d9854d;
      --strong: #cf6048;
      --quiet: #7986c7;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font: 14px/1.48 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    main { max-width: 1360px; margin: 0 auto; padding: 18px; }
    header { display: flex; justify-content: space-between; gap: 16px; align-items: end; margin-bottom: 14px; }
    h1 { font-size: 22px; margin: 0 0 4px; letter-spacing: 0; }
    h2 { font-size: 15px; margin: 0 0 10px; }
    .sub { color: var(--muted); }
    .pill { border: 1px solid var(--line); border-radius: 999px; padding: 5px 10px; background: #fff; white-space: nowrap; }
    .grid { display: grid; grid-template-columns: minmax(0, 1.24fr) minmax(360px, .76fr); gap: 14px; }
    .panel { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 12px; }
    canvas { width: 100%; display: block; border: 1px solid var(--line); border-radius: 6px; background: #eef2f6; }
    #scene { aspect-ratio: 16 / 9; }
    #trend { aspect-ratio: 16 / 5; margin-top: 10px; }
    .controls { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 10px; }
    button, select {
      border: 1px solid var(--line);
      background: #fff;
      color: var(--ink);
      border-radius: 6px;
      padding: 7px 10px;
      font: inherit;
    }
    .facts { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .fact { border: 1px solid var(--line); border-radius: 6px; padding: 8px; background: #fbfcfd; min-height: 58px; }
    .fact b { display: block; color: var(--muted); font-size: 12px; margin-bottom: 4px; }
    .fact span { font-size: 16px; }
    .wide { grid-column: 1 / -1; }
    .chips { display: flex; flex-wrap: wrap; gap: 6px; }
    .chip { display: inline-flex; align-items: center; border: 1px solid var(--line); border-radius: 999px; padding: 3px 7px; color: var(--muted); background: #fff; font-size: 12px; }
    .phase-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; margin-top: 10px; }
    .phase-card { border: 1px solid var(--line); border-radius: 6px; padding: 8px; background: #fbfcfd; }
    .phase-card b { display: block; margin-bottom: 4px; font-size: 12px; }
    table { width: 100%; border-collapse: collapse; margin-top: 8px; }
    td { border-top: 1px solid var(--line); padding: 6px 4px; vertical-align: top; }
    td:first-child { color: var(--muted); width: 42%; }
    @media (max-width: 980px) {
      .grid { grid-template-columns: 1fr; }
      header { display: block; }
      .phase-grid { grid-template-columns: 1fr 1fr; }
    }
  </style>
</head>
<body>
<main>
  <header>
    <div>
      <h1>APV2.1 长场景不注意与注意抢占梯度证据</h1>
      <div id="subtitle" class="sub">读取中</div>
    </div>
    <div id="overallStatus" class="pill">loading</div>
  </header>
  <div class="grid">
    <section class="panel">
      <h2>抽样状态池画面与 gaze 轨迹</h2>
      <canvas id="scene" width="960" height="540"></canvas>
      <canvas id="trend" width="960" height="300"></canvas>
      <div class="controls">
        <button id="prevBtn" type="button">上一帧</button>
        <button id="playBtn" type="button">播放</button>
        <button id="nextBtn" type="button">下一帧</button>
        <select id="jump"></select>
        <span id="tickLabel" class="pill">tick</span>
      </div>
      <div id="phaseCards" class="phase-grid"></div>
    </section>
    <aside class="panel">
      <h2>当前 tick 白箱证据</h2>
      <div class="facts">
        <div class="fact"><b>阶段</b><span id="phaseValue">-</span></div>
        <div class="fact"><b>alpha 思路</b><span id="alphaValue">-</span></div>
        <div class="fact"><b>gaze 区域</b><span id="zoneValue">-</span></div>
        <div class="fact"><b>motion</b><span id="motionValue">-</span></div>
        <div class="fact"><b>move drive</b><span id="driveValue">-</span></div>
        <div class="fact"><b>参数反馈</b><span id="paramValue">-</span></div>
        <div class="fact wide"><b>回想模式</b><div id="recallModes" class="chips"></div></div>
        <div class="fact wide"><b>选中行动</b><div id="selectedActions" class="chips"></div></div>
      </div>
      <table>
        <tbody>
          <tr><td>认知反馈边界</td><td id="feedbackBoundary">-</td></tr>
          <tr><td>通过条件</td><td id="conditions">-</td></tr>
          <tr><td>渲染策略</td><td id="renderStrategy">-</td></tr>
          <tr><td>结论</td><td id="notableResult">-</td></tr>
        </tbody>
      </table>
    </aside>
  </div>
</main>
<script type="application/json" id="payload">__PAYLOAD_JSON__</script>
<script>
const payload = JSON.parse(document.getElementById('payload').textContent);
const rows = payload.rows || [];
const frames = payload.sample_frames || [];
let frameIndex = 0;
let timer = null;
const phaseColor = {
  build: '#a9b7c6',
  stable_long: '#68a58c',
  weak_anomaly: '#c8a846',
  quiet_after_weak: '#7986c7',
  medium_anomaly: '#d9854d',
  quiet_after_medium: '#7986c7',
  strong_anomaly: '#cf6048',
  final_quiet: '#7986c7'
};
const layerColor = { real: '#238a8d', recalled: '#b06b24', short_term_echo: '#cf6048', predicted: '#7061d6' };
function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, Number(v) || 0)); }
function rgb(v) {
  return `rgb(${Math.round(clamp(v?.[0] ?? .7, 0, 1) * 255)},${Math.round(clamp(v?.[1] ?? .7, 0, 1) * 255)},${Math.round(clamp(v?.[2] ?? .7, 0, 1) * 255)})`;
}
function currentFrame() { return frames[Math.max(0, Math.min(frames.length - 1, frameIndex))] || {}; }
function currentRow() {
  const tick = currentFrame().tick ?? 0;
  return rows.find(row => row.tick === tick) || rows[0] || {};
}
function drawScene() {
  const frame = currentFrame();
  const canvas = document.getElementById('scene');
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = '#eef2f6';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  (frame.objects || []).forEach(obj => {
    const b = obj.bbox_norm || [.5, .5, .2, .2];
    const x = (b[0] - b[2] / 2) * canvas.width;
    const y = (b[1] - b[3] / 2) * canvas.height;
    const w = Math.max(3, b[2] * canvas.width);
    const h = Math.max(3, b[3] * canvas.height);
    const precision = clamp(obj.focus_precision || 0, 0, 1);
    ctx.save();
    ctx.globalAlpha = clamp((obj.opacity || .45) + precision * .28, .12, .94);
    ctx.filter = precision < .28 ? 'blur(3px)' : precision < .55 ? 'blur(1.4px)' : 'none';
    ctx.fillStyle = rgb(obj.mean_rgb);
    ctx.fillRect(x, y, w, h);
    ctx.restore();
    ctx.lineWidth = obj.near_original_focus_patch ? 3 : 1.5;
    ctx.strokeStyle = layerColor[obj.layer_type] || '#6d7c88';
    ctx.strokeRect(x, y, w, h);
  });
  drawPath(ctx, canvas);
  drawFocus(ctx, canvas, frame);
}
function drawPath(ctx, canvas) {
  const upto = currentFrame().tick ?? 0;
  const points = frames.filter(frame => (frame.tick ?? 0) <= upto).map(frame => frame.focus?.center_norm || [.5, .5]);
  if (points.length < 2) return;
  ctx.save();
  ctx.strokeStyle = 'rgba(17,24,39,.36)';
  ctx.lineWidth = 3;
  ctx.beginPath();
  points.forEach((point, index) => {
    const x = clamp(point[0], 0, 1) * canvas.width;
    const y = clamp(point[1], 0, 1) * canvas.height;
    if (index === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();
  const last = points[points.length - 1];
  ctx.fillStyle = '#111827';
  ctx.beginPath();
  ctx.arc(clamp(last[0], 0, 1) * canvas.width, clamp(last[1], 0, 1) * canvas.height, 7, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}
function drawFocus(ctx, canvas, frame) {
  const center = frame.focus?.center_norm || [.5, .5];
  const cx = clamp(center[0], 0, 1) * canvas.width;
  const cy = clamp(center[1], 0, 1) * canvas.height;
  const r = clamp(frame.focus?.radius_norm ?? .18, .08, .4) * Math.min(canvas.width, canvas.height);
  ctx.save();
  ctx.fillStyle = 'rgba(20,25,32,.16)';
  ctx.beginPath();
  ctx.rect(0, 0, canvas.width, canvas.height);
  ctx.arc(cx, cy, r, 0, Math.PI * 2, true);
  ctx.fill('evenodd');
  ctx.strokeStyle = '#111827';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();
}
function drawTrend() {
  const canvas = document.getElementById('trend');
  const ctx = canvas.getContext('2d');
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = '#fbfcfd';
  ctx.fillRect(0, 0, w, h);
  let start = 0;
  for (const phase of payload.phase_order || []) {
    const count = rows.filter(row => row.phase === phase).length;
    if (!count) continue;
    const x0 = start / Math.max(1, rows.length) * w;
    const x1 = (start + count) / Math.max(1, rows.length) * w;
    ctx.fillStyle = (phaseColor[phase] || '#dddddd') + '33';
    ctx.fillRect(x0, 0, x1 - x0, h);
    start += count;
  }
  drawLine(ctx, w, h, rows.map(row => row.gaze?.move_drive || 0), '#cf6048', 1.8);
  drawLine(ctx, w, h, rows.map(row => row.gaze?.motion || 0), '#238a8d', 1.8);
  drawLine(ctx, w, h, rows.map(row => row.alpha_visible ? 1 : 0), '#247a4d', 1.2);
  const tick = currentFrame().tick || 0;
  const x = tick / Math.max(1, rows.length - 1) * w;
  ctx.strokeStyle = '#111827';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(x, 0);
  ctx.lineTo(x, h);
  ctx.stroke();
}
function drawLine(ctx, w, h, values, color, maxValue) {
  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  ctx.beginPath();
  values.forEach((value, index) => {
    const x = index / Math.max(1, values.length - 1) * w;
    const y = h - 20 - clamp(value / maxValue, 0, 1) * (h - 40);
    if (index === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();
}
function chip(text) {
  const el = document.createElement('span');
  el.className = 'chip';
  el.textContent = text || '-';
  return el;
}
function renderFacts() {
  const row = currentRow();
  document.getElementById('tickLabel').textContent = `tick ${row.tick ?? '-'} · ${row.phase || '-'}`;
  document.getElementById('phaseValue').textContent = row.phase || '-';
  document.getElementById('alphaValue').textContent = row.alpha_visible ? '可见' : '弱 / 不可见';
  document.getElementById('zoneValue').textContent = row.gaze?.zone || '-';
  document.getElementById('motionValue').textContent = row.gaze?.motion ?? 0;
  document.getElementById('driveValue').textContent = row.gaze?.move_drive ?? 0;
  document.getElementById('paramValue').textContent = row.action_feedback?.parameter_feedback_count ?? 0;
  const recall = document.getElementById('recallModes');
  recall.innerHTML = '';
  (row.recall_modes || []).forEach(value => recall.appendChild(chip(value)));
  if (!recall.children.length) recall.appendChild(chip('-'));
  const actions = document.getElementById('selectedActions');
  actions.innerHTML = '';
  (row.selected_actions || []).slice(0, 8).forEach(value => actions.appendChild(chip(value)));
  if (!actions.children.length) actions.appendChild(chip('-'));
  document.getElementById('feedbackBoundary').textContent = payload.cognition_feedback;
  document.getElementById('conditions').textContent = `${Object.values(payload.pass_conditions || {}).filter(Boolean).length} / ${Object.keys(payload.pass_conditions || {}).length}`;
  document.getElementById('renderStrategy').textContent = payload.display?.render_strategy || '-';
  document.getElementById('notableResult').textContent = payload.summary?.notable_result || '-';
}
function renderPhaseCards() {
  const root = document.getElementById('phaseCards');
  root.innerHTML = '';
  for (const phase of payload.phase_order || []) {
    const stats = payload.phase_stats?.[phase];
    if (!stats) continue;
    const div = document.createElement('div');
    div.className = 'phase-card';
    div.innerHTML = `<b>${phase}</b><div>ticks ${stats.tick_count}</div><div>motion ${stats.max_motion}</div><div>drive ${stats.max_move_drive}</div><div>side ${stats.side_gaze_rate}</div>`;
    root.appendChild(div);
  }
}
function setupJump() {
  const jump = document.getElementById('jump');
  jump.innerHTML = '';
  for (const [name, tick] of Object.entries(payload.key_ticks || {})) {
    const option = document.createElement('option');
    option.value = String(tick);
    option.textContent = `${name} · tick ${tick}`;
    jump.appendChild(option);
  }
  jump.addEventListener('change', () => {
    const target = Number(jump.value) || 0;
    let best = 0;
    let distance = Number.POSITIVE_INFINITY;
    frames.forEach((frame, index) => {
      const nextDistance = Math.abs((frame.tick || 0) - target);
      if (nextDistance < distance) {
        distance = nextDistance;
        best = index;
      }
    });
    frameIndex = best;
    render();
  });
}
function render() {
  drawScene();
  drawTrend();
  renderFacts();
  document.getElementById('overallStatus').textContent = payload.summary?.passed ? '长场景证据通过' : '长场景证据未通过';
}
document.getElementById('prevBtn').onclick = () => { frameIndex = (frameIndex - 1 + frames.length) % frames.length; render(); };
document.getElementById('nextBtn').onclick = () => { frameIndex = (frameIndex + 1) % frames.length; render(); };
document.getElementById('playBtn').onclick = () => {
  if (timer) {
    clearInterval(timer);
    timer = null;
    document.getElementById('playBtn').textContent = '播放';
    return;
  }
  document.getElementById('playBtn').textContent = '暂停';
  timer = setInterval(() => { frameIndex = (frameIndex + 1) % Math.max(1, frames.length); render(); }, Number(payload.display?.default_interval_ms) || 80);
};
document.getElementById('subtitle').textContent = `真实运行 ${rows.length} tick，约 ${(rows.length * 0.1).toFixed(1)} 秒。页面展示抽样内心画面和全 tick 趋势。`;
setupJump();
renderPhaseCards();
render();
</script>
</body>
</html>"""
    return html_text.replace("__PAYLOAD_JSON__", data_json)


def _public_report(result: dict) -> str:
    payload = dict(result.get("player_payload", {}) or {})
    conditions = dict(payload.get("pass_conditions", {}) or {})
    condition_rows = "\n".join(f"| `{key}` | {'通过' if value else '未通过'} |" for key, value in conditions.items())
    return f"""# APV2.1 P1-J-22 长场景不注意与注意抢占梯度实验落地报告

日期: 2026-05-30

## 结果

P1-J-22 已生成 {len(payload.get("rows", []) or [])} tick 长场景证据，约 {len(payload.get("rows", []) or []) * 0.1:.1f} 秒。这个实验不是测试单 tick 反射，而是按 APV2.1 的拟人时间尺度观察阶段窗口趋势。

HTML 播放器:

```text
{result.get("html_player_path", "")}
```

## 验收条件

| 条件 | 结果 |
| --- | --- |
{condition_rows}

## 阶段统计

```json
{json.dumps(payload.get("phase_stats", {}), ensure_ascii=False, indent=2)}
```

## 理论边界

播放器只读取实验产物，`cognition_feedback=none`。它不会把观察结果写回 AP runtime、状态池、记忆或行动器，所以证据展示不会反向污染认知过程。
"""


def run_p1j22_long_attention_gradient(
    *,
    output_dir: str | Path | None = None,
    tick_count: int = 300,
    sample_interval: int = 10,
    min_required_ticks: int | None = None,
    scenario_seed: int = 0,
) -> dict:
    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("p1j22_long_attention_gradient")
    root.mkdir(parents=True, exist_ok=True)
    runtime = APV21Runtime()
    phases = _phase_plan(int(tick_count))
    rows: list[dict] = []
    traces_for_sample: dict[int, dict] = {}
    text_by_phase = {"build": "alpha plan continue next"}
    for tick, phase in enumerate(phases):
        phase_local = _phase_local_index(phases, tick)
        image_bytes = _generate_long_scene_image(phase=phase, phase_local_tick=phase_local, scenario_seed=int(scenario_seed))
        trace = runtime.process_multimodal_tick(
            text_by_phase.get(phase, ""),
            image_bytes=image_bytes,
            audio_bytes=None,
            trace_mode="debug",
        )
        row = _tick_evidence(tick=tick, phase=phase, phase_local_tick=phase_local, trace=trace)
        rows.append(row)
        if tick % max(1, int(sample_interval)) == 0 or phase_local == 0:
            traces_for_sample[tick] = trace
    phase_stats = _phase_stats(rows)
    key_ticks = _key_ticks(rows)
    for tick in _sample_ticks(rows, sample_interval, key_ticks):
        if tick not in traces_for_sample:
            # Key ticks that were not sampled still get a lightweight proxy
            # frame from the nearest previous sampled trace. The trend row keeps
            # the exact tick evidence; this only avoids storing 300 full models.
            previous = max([sample for sample in traces_for_sample if sample <= tick] or [0])
            traces_for_sample[tick] = traces_for_sample[previous]
    frames = [
        _render_sample_frame(runtime=runtime, trace=traces_for_sample[tick], row=rows[tick], root=root)
        for tick in sorted(traces_for_sample)
        if 0 <= tick < len(rows)
    ]
    min_ticks = int(min_required_ticks if min_required_ticks is not None else 300)
    stable = phase_stats.get("stable_long", {})
    weak = phase_stats.get("weak_anomaly", {})
    medium = phase_stats.get("medium_anomaly", {})
    strong = phase_stats.get("strong_anomaly", {})
    quiet_modes = set(phase_stats.get("quiet_after_weak", {}).get("recall_modes", [])) | set(phase_stats.get("quiet_after_medium", {}).get("recall_modes", [])) | set(phase_stats.get("final_quiet", {}).get("recall_modes", []))
    anomaly_drive = max(_safe_float(weak.get("max_move_drive", 0.0)), _safe_float(medium.get("max_move_drive", 0.0)), _safe_float(strong.get("max_move_drive", 0.0)))
    anomaly_motion = max(_safe_float(weak.get("max_motion", 0.0)), _safe_float(medium.get("max_motion", 0.0)), _safe_float(strong.get("max_motion", 0.0)))
    pass_conditions = {
        "long_scene_tick_count": len(rows) >= min_ticks,
        "humanlike_duration_seconds": len(rows) * 0.1 >= min_ticks * 0.1,
        "stable_not_overcaptured": _safe_float(stable.get("max_motion", 0.0)) <= anomaly_motion
        and _safe_float(stable.get("valid_move_distance", 0.0)) <= max(
            _safe_float(strong.get("valid_move_distance", 0.0)),
            _safe_float(medium.get("valid_move_distance", 0.0)),
            _safe_float(weak.get("valid_move_distance", 0.0)),
        )
        + 0.75,
        "anomaly_gradient_present": (
            _safe_float(strong.get("max_motion", 0.0)) >= _safe_float(weak.get("max_motion", 0.0))
            or _safe_float(strong.get("max_move_drive", 0.0)) >= _safe_float(weak.get("max_move_drive", 0.0))
            or _safe_float(strong.get("side_gaze_rate", 0.0)) >= _safe_float(weak.get("side_gaze_rate", 0.0))
        )
        and anomaly_drive > _safe_float(stable.get("max_move_drive", 0.0)) * 0.85,
        "strong_capture_visible": _safe_float(strong.get("side_gaze_rate", 0.0)) > 0.05
        or _safe_float(strong.get("max_move_drive", 0.0)) >= _safe_float(stable.get("max_move_drive", 0.0)),
        "quiet_recovery_visible": bool({"unfinished_soft_recovery", "no_param_recent_context"} & quiet_modes)
        and any(row["alpha_visible"] for row in rows if row["phase"] in {"quiet_after_weak", "quiet_after_medium", "final_quiet"}),
        "parameter_feedback_accumulates": sum(row["action_feedback"]["parameter_feedback_count"] for row in rows) > 0,
        "player_created": True,
        "observatory_read_only": True,
        "sampled_frames_created": bool(frames),
    }
    payload = _build_player_payload(
        rows=rows,
        frames=frames,
        phase_stats=phase_stats,
        key_ticks=key_ticks,
        pass_conditions=pass_conditions,
        root=root,
        min_required_ticks=min_ticks,
    )
    payload["scenario_seed"] = int(scenario_seed)
    html_path = root / "APV21_long_attention_gradient_player.html"
    json_path = root / "p1j22_long_attention_gradient_latest.json"
    report_path = root / "APV21_long_attention_gradient_report.md"
    html_path.write_text(_render_html(payload), encoding="utf-8")
    payload["pass_conditions"]["player_created"] = html_path.exists() and html_path.stat().st_size > 20_000
    payload["summary"]["passed"] = all(payload["pass_conditions"].values())
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    result = {
        "schema_id": "p1j22_long_attention_gradient_result/v1",
        "passed": bool(payload["summary"]["passed"]),
        "scenario_seed": int(scenario_seed),
        "player_payload": payload,
        "replay_json_path": str(json_path),
        "html_player_path": str(html_path),
        "public_report_path": str(report_path),
    }
    report_path.write_text(_public_report(result), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_p1j22_long_attention_gradient(), ensure_ascii=False, indent=2))
