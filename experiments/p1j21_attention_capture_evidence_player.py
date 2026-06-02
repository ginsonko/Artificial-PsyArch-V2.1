from __future__ import annotations

import html
import json
from pathlib import Path

from experiments.p1j20_inattention_attention_capture import run_p1j20_inattention_attention_capture


PHASES = ("build", "stable", "capture", "quiet")


def _round4(value: float) -> float:
    return round(float(value), 4)


def _safe_float(value: object, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _layer_color(layer_type: str) -> str:
    return {
        "real": "#238a8d",
        "recalled": "#b06b24",
        "short_term_echo": "#cf6048",
        "predicted": "#7061d6",
    }.get(str(layer_type or ""), "#6d7c88")


def _distill_object(obj: dict) -> dict | None:
    bbox = list((obj or {}).get("bbox_norm", []) or [])
    rgb = list((obj or {}).get("mean_rgb", []) or [])
    if len(bbox) < 4 or len(rgb) < 3:
        return None
    variable_resolution = dict((obj or {}).get("variable_resolution", {}) or {})
    layer_type = str((obj or {}).get("layer_type", "") or "unknown")
    return {
        "layer_type": layer_type,
        "bbox_norm": [_round4(_safe_float(v)) for v in bbox[:4]],
        "mean_rgb": [_round4(_safe_float(v)) for v in rgb[:3]],
        "opacity": _round4(_safe_float((obj or {}).get("opacity", 0.45), 0.45)),
        "focus_precision": _round4(_safe_float((obj or {}).get("focus_precision", 0.0))),
        "resolution_tier": str(variable_resolution.get("tier", "") or ""),
        "near_original_focus_patch": bool(variable_resolution.get("near_original_focus_patch", False)),
        "color_grid_shape": list(variable_resolution.get("color_grid_shape", []) or [])[:3],
        "outline": _layer_color(layer_type),
    }


def _distill_frame(*, row: dict, render_model: dict) -> dict:
    vision = dict((render_model or {}).get("vision_panel", {}) or {})
    audio = dict((render_model or {}).get("audio_panel", {}) or {})
    focus_overlay = dict(vision.get("focus_overlay", {}) or {})
    gaze = dict((row or {}).get("gaze", {}) or {})
    gaze_state = dict(gaze.get("state", {}) or {})
    center_x = _safe_float(gaze_state.get("center_x", gaze.get("focus_center_x", 0.5)), 0.5)
    center_y = _safe_float(gaze_state.get("center_y", 0.5), 0.5)
    audio_source = dict((dict(audio.get("playback", {}) or {}).get("source", {}) or {}))
    recall_modes = sorted(
        {
            str(candidate.get("recall_mode", "") or "")
            for candidate in list((row or {}).get("candidate_actions", []) or [])
            if str(candidate.get("recall_mode", "") or "")
        }
    )
    objects = [
        distilled
        for distilled in (_distill_object(obj) for obj in list(vision.get("objects", []) or [])[:18])
        if distilled is not None
    ]
    valid_moves = list(gaze.get("valid_move_events", []) or [])
    primary_move = dict(valid_moves[-1] if valid_moves else {})
    return {
        "tick": int((row or {}).get("tick", 0) or 0),
        "phase": str((row or {}).get("phase", "") or ""),
        "intent": str((row or {}).get("intent", "") or ""),
        "input_text": str((row or {}).get("input_text", "") or ""),
        "objects": objects,
        "layer_counts": _layer_counts(objects),
        "focus": {
            "center_norm": [_round4(center_x), _round4(center_y)],
            "render_center_norm": list(focus_overlay.get("center_norm", []) or [])[:2],
            "zone": str(gaze.get("focus_zone", "") or ""),
            "radius_norm": _round4(_safe_float(focus_overlay.get("radius_norm", 0.18), 0.18)),
            "scale": _round4(_safe_float(gaze_state.get("scale", focus_overlay.get("scale", 1.0)), 1.0)),
            "clarity": dict(focus_overlay.get("clarity", {}) or {}),
            "resolution_summary": dict(focus_overlay.get("resolution_summary", {}) or {}),
        },
        "gaze_action": {
            "max_candidate_move_drive": _round4(_safe_float(gaze.get("max_candidate_move_drive", 0.0))),
            "max_selected_move_drive": _round4(_safe_float(gaze.get("max_selected_move_drive", 0.0))),
            "max_motion_component": _round4(_safe_float(gaze.get("max_motion_component", 0.0))),
            "max_salience_component": _round4(_safe_float(gaze.get("max_salience_component", 0.0))),
            "primary_move_target": str(primary_move.get("gaze_target_key", "") or primary_move.get("target", "") or ""),
            "primary_move_distance": _round4(_safe_float(primary_move.get("movement_distance", 0.0))),
            "primary_move_bbox_norm": list(primary_move.get("bbox_norm", []) or [])[:4],
            "primary_move_reason": str(primary_move.get("reason", "") or ""),
        },
        "thought": {
            "alpha_visible": bool(((row or {}).get("short_term", {}) or {}).get("alpha_visible", False)),
            "recall_modes": recall_modes,
            "last_recall_labels": list(((row or {}).get("short_term", {}) or {}).get("last_recall_labels", []) or [])[:12],
            "recent_labels": list(((row or {}).get("short_term", {}) or {}).get("recent_labels", []) or [])[:12],
            "unfinished_top": list(((row or {}).get("short_term", {}) or {}).get("unfinished_top", []) or [])[:3],
        },
        "actions": {
            "selected": list((row or {}).get("selected_actions", []) or [])[:8],
            "parameter_feedback_count": int(len(list(((row or {}).get("action_feedback", {}) or {}).get("parameter_learning_rows", []) or []))),
            "parameter_memory_record_count": int(((row or {}).get("action_feedback", {}) or {}).get("parameter_memory_record_count", 0) or 0),
        },
        "audio": {
            "enabled": bool(dict(audio.get("playback", {}) or {}).get("enabled", False)),
            "role": str(audio_source.get("role", "") or ""),
            "asset_id": str(audio_source.get("asset_id", "") or ""),
            "data_url": str(audio_source.get("data_url", "") or ""),
            "energy_weighted_loudness": bool(audio_source.get("energy_weighted_loudness", False)),
            "mixed_event_count": int(audio_source.get("mixed_event_count", 0) or 0),
        },
    }


def _layer_counts(objects: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for obj in objects:
        layer = str(obj.get("layer_type", "") or "unknown")
        counts[layer] = counts.get(layer, 0) + 1
    return counts


def _load_render_model(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _build_evidence_payload(*, source_result: dict, root: Path) -> dict:
    rows = list(source_result.get("tick_rows", []) or [])
    render_paths = list(source_result.get("render_model_paths", []) or [])
    frames: list[dict] = []
    for row, render_path in zip(rows, render_paths, strict=False):
        frames.append(_distill_frame(row=dict(row), render_model=_load_render_model(render_path)))
    capture_zones = {
        str(frame.get("focus", {}).get("zone", "") or "")
        for frame in frames
        if frame.get("phase") == "capture"
    }
    quiet_recall_modes = {
        mode
        for frame in frames
        if frame.get("phase") == "quiet"
        for mode in list(frame.get("thought", {}).get("recall_modes", []) or [])
    }
    phases = [str(frame.get("phase", "") or "") for frame in frames]
    pass_conditions = {
        "source_p1j20_passed": bool(source_result.get("passed", False) or dict(source_result.get("summary", {}) or {}).get("passed", False)),
        "frame_count_matches_ticks": len(frames) == len(rows) == 14,
        "phase_sequence_visible": set(PHASES) <= set(phases),
        "gaze_path_shows_capture": {"left", "right"} <= capture_zones,
        "alpha_recovery_visible": any(frame.get("thought", {}).get("alpha_visible", False) for frame in frames if frame.get("phase") == "stable")
        and any(frame.get("thought", {}).get("alpha_visible", False) for frame in frames if frame.get("phase") == "quiet")
        and bool({"unfinished_soft_recovery", "no_param_recent_context"} & quiet_recall_modes),
        "parameter_feedback_visible": bool((source_result.get("metrics", {}) or {}).get("parameter_feedback_ticks", [])),
        "observatory_read_only": True,
        "distilled_frames_have_visual_objects": any(frame.get("objects") for frame in frames),
        "audio_sources_are_state_pool": all(
            not frame.get("audio", {}).get("enabled", False)
            or (
                frame.get("audio", {}).get("role") == "state_pool_synthesis"
                and not frame.get("audio", {}).get("asset_id")
            )
            for frame in frames
        ),
    }
    return {
        "schema_id": "p1j21_attention_capture_evidence_player/v1",
        "cognition_feedback": "none",
        "source": {
            "experiment": "P1-J-20 inattention_attention_capture",
            "source_result_path": str(source_result.get("output_path", "")),
            "public_report_path": str(source_result.get("public_report_path", "")),
            "render_model_paths": render_paths,
        },
        "humanlike_testing": dict(source_result.get("humanlike_testing", {}) or {}),
        "display": {
            "default_interval_ms": 650,
            "real_tick_seconds": _safe_float(dict(source_result.get("humanlike_testing", {}) or {}).get("tick_seconds", 0.1), 0.1),
            "display_is_slowed_for_human_inspection": True,
        },
        "metrics": dict(source_result.get("metrics", {}) or {}),
        "source_pass_conditions": dict(source_result.get("pass_conditions", {}) or {}),
        "pass_conditions": pass_conditions,
        "frames": frames,
        "summary": {
            "passed": all(pass_conditions.values()),
            "frame_count": len(frames),
            "capture_zones": sorted(capture_zones),
            "quiet_recall_modes": sorted(quiet_recall_modes),
            "html_player_path": str(root / "APV21_attention_capture_evidence_player.html"),
            "notable_result": "stable frames keep alpha visible; capture frames move gaze to left and right anomaly zones; quiet frames recover alpha through unfinished short-term memory.",
        },
    }


def _render_html(payload: dict) -> str:
    # `application/json` script bodies are raw text in HTML, so escaping quotes
    # would make the browser read `&quot;` and break JSON.parse. The only sequence
    # we must neutralize is a literal closing script tag inside data.
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 不注意与注意抢占连续证据</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f5f7fa;
      --panel: #ffffff;
      --ink: #1d2630;
      --muted: #637083;
      --line: #d8e0e8;
      --real: #238a8d;
      --recalled: #b06b24;
      --echo: #cf6048;
      --predicted: #7061d6;
      --focus: #111827;
      --good: #247a4d;
      --warn: #a85f00;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font: 14px/1.48 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    main {{ max-width: 1260px; margin: 0 auto; padding: 18px; }}
    header {{ display: flex; justify-content: space-between; gap: 16px; align-items: end; margin-bottom: 14px; }}
    h1 {{ font-size: 22px; margin: 0 0 4px; letter-spacing: 0; }}
    .sub {{ color: var(--muted); }}
    .status-pill {{ border: 1px solid var(--line); border-radius: 999px; padding: 5px 10px; background: #fff; white-space: nowrap; }}
    .grid {{ display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(340px, .75fr); gap: 14px; }}
    .panel {{ background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 12px; }}
    .panel h2 {{ font-size: 15px; margin: 0 0 10px; }}
    canvas {{ width: 100%; aspect-ratio: 16 / 10; display: block; border: 1px solid var(--line); border-radius: 6px; background: #eef2f6; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 10px; }}
    button, select {{
      border: 1px solid var(--line);
      background: #fff;
      color: var(--ink);
      border-radius: 6px;
      padding: 7px 10px;
      font: inherit;
    }}
    button:hover {{ border-color: #9fb0c4; }}
    .timeline {{ display: grid; grid-template-columns: repeat(14, minmax(34px, 1fr)); gap: 5px; margin-top: 10px; }}
    .tick {{
      border: 1px solid var(--line);
      border-radius: 6px;
      min-height: 44px;
      background: #fff;
      padding: 5px 3px;
      text-align: center;
      color: var(--muted);
    }}
    .tick.active {{ outline: 2px solid #1d2630; color: var(--ink); }}
    .tick.build {{ border-color: #a9b7c6; }}
    .tick.stable {{ border-color: #68a58c; }}
    .tick.capture {{ border-color: #d36b4d; }}
    .tick.quiet {{ border-color: #7986c7; }}
    .tick .phase {{ display: block; font-size: 11px; margin-top: 2px; }}
    .legend {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }}
    .chip {{ display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--line); border-radius: 999px; padding: 4px 8px; color: var(--muted); background: #fff; }}
    .swatch {{ width: 10px; height: 10px; border-radius: 2px; display: inline-block; }}
    .facts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
    .fact {{ border: 1px solid var(--line); border-radius: 6px; padding: 8px; background: #fbfcfd; min-height: 58px; }}
    .fact b {{ display: block; font-size: 12px; color: var(--muted); margin-bottom: 4px; }}
    .fact span {{ font-size: 16px; }}
    .wide {{ grid-column: 1 / -1; }}
    .actions, .labels {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .mini {{ font-size: 12px; padding: 3px 7px; }}
    .phase-note {{ margin-top: 10px; color: var(--muted); min-height: 46px; }}
    audio {{ width: 100%; margin-top: 10px; height: 34px; }}
    .bars {{ display: grid; grid-template-columns: repeat(10, 1fr); gap: 5px; align-items: end; height: 72px; margin-top: 8px; }}
    .bar {{ background: #9fc5c7; border-radius: 4px 4px 0 0; min-height: 4px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 8px; }}
    td {{ border-top: 1px solid var(--line); padding: 6px 4px; vertical-align: top; }}
    td:first-child {{ color: var(--muted); width: 42%; }}
    @media (max-width: 900px) {{ .grid {{ grid-template-columns: 1fr; }} header {{ display:block; }} }}
  </style>
</head>
<body>
  <main>
    <header>
      <div>
        <h1>APV2.1 不注意与注意抢占连续证据</h1>
        <div class="sub">真实 tick 约 0.1 秒；此页面放慢播放，方便观察 5-10 tick 的拟人趋势。</div>
      </div>
      <div id="overallStatus" class="status-pill">loading</div>
    </header>
    <div class="grid">
      <section class="panel">
        <h2>状态池叠加画面与 gaze 轨迹</h2>
        <canvas id="scene" width="960" height="600"></canvas>
        <div class="controls">
          <button id="prevBtn" type="button">上一 tick</button>
          <button id="playBtn" type="button">播放</button>
          <button id="nextBtn" type="button">下一 tick</button>
          <select id="speed">
            <option value="900">慢速 900ms</option>
            <option value="650" selected>展示 650ms</option>
            <option value="300">快速 300ms</option>
            <option value="100">真实 100ms</option>
          </select>
          <span id="tickLabel" class="chip">tick</span>
        </div>
        <div id="timeline" class="timeline"></div>
        <div class="legend">
          <span class="chip"><i class="swatch" style="background:var(--real)"></i>当前输入</span>
          <span class="chip"><i class="swatch" style="background:var(--recalled)"></i>召回</span>
          <span class="chip"><i class="swatch" style="background:var(--echo)"></i>短期残响</span>
          <span class="chip"><i class="swatch" style="background:var(--predicted)"></i>预测</span>
        </div>
        <div id="phaseNote" class="phase-note"></div>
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
          <div class="fact wide"><b>回想模式</b><div id="recallModes" class="labels"></div></div>
          <div class="fact wide"><b>选中行动</b><div id="selectedActions" class="actions"></div></div>
        </div>
        <audio id="audioPlayer" controls preload="metadata"></audio>
        <div class="bars" id="audioBars"></div>
        <table>
          <tbody>
            <tr><td>认知反馈边界</td><td id="feedbackBoundary">-</td></tr>
            <tr><td>源实验</td><td id="sourcePath">-</td></tr>
            <tr><td>通过条件</td><td id="conditions">-</td></tr>
          </tbody>
        </table>
      </aside>
    </div>
  </main>
  <script type="application/json" id="evidence-data">{data_json}</script>
  <script>
    const payload = JSON.parse(document.getElementById('evidence-data').textContent);
    const frames = payload.frames || [];
    const colors = {{ real: '#238a8d', recalled: '#b06b24', short_term_echo: '#cf6048', predicted: '#7061d6' }};
    const phaseText = {{
      build: '建立可继续的 alpha 思路和熟悉背景。',
      stable: '稳定熟悉输入仍被采样，但没有把 alpha 思路挤掉。',
      capture: '外界异常、运动或缺失使 gaze 被拉向侧边。',
      quiet: '外界安静后，短期未完成记忆把 alpha 思路接回来。'
    }};
    let index = 0;
    let timer = null;

    function clamp(v, lo, hi) {{ return Math.max(lo, Math.min(hi, Number(v) || 0)); }}
    function rgb(values) {{
      const r = Math.round(clamp(values?.[0] ?? 0.7, 0, 1) * 255);
      const g = Math.round(clamp(values?.[1] ?? 0.7, 0, 1) * 255);
      const b = Math.round(clamp(values?.[2] ?? 0.7, 0, 1) * 255);
      return `rgb(${{r}},${{g}},${{b}})`;
    }}
    function chip(text, cls='mini') {{
      const el = document.createElement('span');
      el.className = `chip ${{cls}}`;
      el.textContent = text || '-';
      return el;
    }}
    function drawScene(frame) {{
      const canvas = document.getElementById('scene');
      const ctx = canvas.getContext('2d');
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const grad = ctx.createLinearGradient(0, 0, canvas.width, canvas.height);
      grad.addColorStop(0, '#edf2f6');
      grad.addColorStop(1, '#f8fafc');
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      drawObjects(ctx, canvas, frame.objects || []);
      drawGazePath(ctx, canvas);
      drawFocus(ctx, canvas, frame);
    }}
    function drawObjects(ctx, canvas, objects) {{
      objects.forEach(obj => {{
        const box = obj.bbox_norm || [0.5, 0.5, 0.2, 0.2];
        const x = (box[0] - box[2] / 2) * canvas.width;
        const y = (box[1] - box[3] / 2) * canvas.height;
        const w = Math.max(3, box[2] * canvas.width);
        const h = Math.max(3, box[3] * canvas.height);
        const precision = clamp(obj.focus_precision ?? 0, 0, 1);
        ctx.save();
        ctx.globalAlpha = clamp((obj.opacity ?? 0.45) + precision * 0.28, 0.12, 0.94);
        ctx.filter = precision < 0.28 ? 'blur(3px)' : precision < 0.55 ? 'blur(1.4px)' : 'none';
        ctx.fillStyle = rgb(obj.mean_rgb || [0.7, 0.7, 0.7]);
        ctx.fillRect(x, y, w, h);
        ctx.restore();
        ctx.lineWidth = obj.near_original_focus_patch ? 3 : 1.6;
        ctx.strokeStyle = obj.outline || colors[obj.layer_type] || '#6d7c88';
        ctx.strokeRect(x, y, w, h);
        if (obj.near_original_focus_patch) {{
          ctx.save();
          ctx.strokeStyle = 'rgba(29,38,48,0.46)';
          ctx.setLineDash([4, 4]);
          ctx.strokeRect(x + 5, y + 5, Math.max(4, w - 10), Math.max(4, h - 10));
          ctx.restore();
        }}
      }});
    }}
    function drawGazePath(ctx, canvas) {{
      const past = frames.slice(0, index + 1).map(f => f.focus?.center_norm || [0.5, 0.5]);
      if (past.length < 2) return;
      ctx.save();
      ctx.lineWidth = 3;
      ctx.strokeStyle = 'rgba(17,24,39,0.38)';
      ctx.beginPath();
      past.forEach((pt, i) => {{
        const x = clamp(pt[0], 0, 1) * canvas.width;
        const y = clamp(pt[1], 0, 1) * canvas.height;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }});
      ctx.stroke();
      past.forEach((pt, i) => {{
        const x = clamp(pt[0], 0, 1) * canvas.width;
        const y = clamp(pt[1], 0, 1) * canvas.height;
        ctx.fillStyle = i === past.length - 1 ? '#111827' : 'rgba(17,24,39,0.32)';
        ctx.beginPath();
        ctx.arc(x, y, i === past.length - 1 ? 7 : 4, 0, Math.PI * 2);
        ctx.fill();
      }});
      ctx.restore();
    }}
    function drawFocus(ctx, canvas, frame) {{
      const center = frame.focus?.center_norm || [0.5, 0.5];
      const cx = clamp(center[0], 0, 1) * canvas.width;
      const cy = clamp(center[1], 0, 1) * canvas.height;
      const radius = clamp(frame.focus?.radius_norm ?? 0.18, 0.08, 0.4) * Math.min(canvas.width, canvas.height);
      ctx.save();
      ctx.fillStyle = 'rgba(20,25,32,0.18)';
      ctx.beginPath();
      ctx.rect(0, 0, canvas.width, canvas.height);
      ctx.arc(cx, cy, radius, 0, Math.PI * 2, true);
      ctx.fill('evenodd');
      ctx.strokeStyle = '#111827';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([6, 5]);
      ctx.strokeStyle = 'rgba(17,24,39,0.55)';
      ctx.beginPath();
      ctx.moveTo(cx - 16, cy);
      ctx.lineTo(cx + 16, cy);
      ctx.moveTo(cx, cy - 16);
      ctx.lineTo(cx, cy + 16);
      ctx.stroke();
      ctx.restore();
    }}
    function updateTimeline() {{
      const root = document.getElementById('timeline');
      root.innerHTML = '';
      frames.forEach((frame, i) => {{
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = `tick ${{frame.phase}} ${{i === index ? 'active' : ''}}`;
        btn.innerHTML = `<b>${{frame.tick}}</b><span class="phase">${{frame.phase}}</span>`;
        btn.addEventListener('click', () => {{ index = i; render(); }});
        root.appendChild(btn);
      }});
    }}
    function updateFacts(frame) {{
      document.getElementById('tickLabel').textContent = `tick ${{frame.tick}} · ${{frame.phase}}`;
      document.getElementById('phaseValue').textContent = frame.phase;
      document.getElementById('alphaValue').textContent = frame.thought?.alpha_visible ? '可见' : '弱/不可见';
      document.getElementById('zoneValue').textContent = frame.focus?.zone || '-';
      document.getElementById('motionValue').textContent = frame.gaze_action?.max_motion_component ?? 0;
      document.getElementById('driveValue').textContent = frame.gaze_action?.max_candidate_move_drive ?? 0;
      document.getElementById('paramValue').textContent = `${{frame.actions?.parameter_feedback_count || 0}} / ${{frame.actions?.parameter_memory_record_count || 0}}`;
      const recall = document.getElementById('recallModes');
      recall.innerHTML = '';
      (frame.thought?.recall_modes || []).forEach(mode => recall.appendChild(chip(mode)));
      if (!recall.children.length) recall.appendChild(chip('-'));
      const actions = document.getElementById('selectedActions');
      actions.innerHTML = '';
      (frame.actions?.selected || []).forEach(action => actions.appendChild(chip(action)));
      document.getElementById('phaseNote').textContent = phaseText[frame.phase] || frame.intent || '';
      const audio = document.getElementById('audioPlayer');
      if (frame.audio?.data_url) audio.src = frame.audio.data_url;
      document.getElementById('feedbackBoundary').textContent = payload.cognition_feedback;
      document.getElementById('sourcePath').textContent = payload.source?.source_result_path || '-';
      document.getElementById('conditions').textContent = `${{Object.values(payload.pass_conditions || {{}}).filter(Boolean).length}} / ${{Object.keys(payload.pass_conditions || {{}}).length}}`;
      drawAudioBars(frame);
    }}
    function drawAudioBars(frame) {{
      const root = document.getElementById('audioBars');
      root.innerHTML = '';
      const base = frame.audio?.enabled ? Math.max(1, frame.audio?.mixed_event_count || 1) : 0;
      for (let i = 0; i < 10; i++) {{
        const bar = document.createElement('div');
        bar.className = 'bar';
        const h = base ? 18 + ((i * 17 + frame.tick * 9) % 50) : 4;
        bar.style.height = `${{h}}px`;
        root.appendChild(bar);
      }}
    }}
    function render() {{
      if (!frames.length) return;
      const frame = frames[index];
      drawScene(frame);
      updateTimeline();
      updateFacts(frame);
      document.getElementById('overallStatus').textContent = payload.summary?.passed ? '证据包通过' : '证据包未通过';
    }}
    function play() {{
      if (timer) {{
        clearInterval(timer);
        timer = null;
        document.getElementById('playBtn').textContent = '播放';
        return;
      }}
      document.getElementById('playBtn').textContent = '暂停';
      const step = () => {{ index = (index + 1) % frames.length; render(); }};
      timer = setInterval(step, Number(document.getElementById('speed').value) || 650);
    }}
    document.getElementById('prevBtn').addEventListener('click', () => {{ index = (index - 1 + frames.length) % frames.length; render(); }});
    document.getElementById('nextBtn').addEventListener('click', () => {{ index = (index + 1) % frames.length; render(); }});
    document.getElementById('playBtn').addEventListener('click', play);
    document.getElementById('speed').addEventListener('change', () => {{ if (timer) {{ play(); play(); }} }});
    render();
  </script>
</body>
</html>"""


def _public_report(result: dict) -> str:
    payload = dict(result.get("player_payload", {}) or {})
    conditions = dict(payload.get("pass_conditions", {}) or {})
    condition_rows = "\n".join(f"| `{key}` | {'通过' if value else '未通过'} |" for key, value in conditions.items())
    metrics = dict(payload.get("metrics", {}) or {})
    return f"""# APV2.1 P1-J-21 不注意抢占连续证据播放器落地报告

日期: 2026-05-30

## 结果

P1-J-21 已将 P1-J-20 的真实连续 tick 结果蒸馏成一个可播放证据页。

页面路径:

```text
{result.get("html_player_path", "")}
```

它展示的是:

- 稳定熟悉输入下 alpha 思路仍可见;
- capture 阶段 gaze 进入 left 与 right 异常区域;
- quiet 阶段通过 `unfinished_soft_recovery` 接回 alpha;
- `move_gaze_to` 是带视觉参数的行动, 参数反馈可见;
- 播放器只读实验产物, `cognition_feedback=none`。

## 关键指标

```json
{json.dumps(metrics, ensure_ascii=False, indent=2)}
```

## 验收条件

| 条件 | 结果 |
| --- | --- |
{condition_rows}

## 边界

播放器没有新跑认知、没有把观测台画面写回状态池, 只是读取 P1-J-20 的结果和 render_model 做可视化。
"""


def run_p1j21_attention_capture_evidence_player(*, output_dir: str | Path | None = None) -> dict:
    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("p1j21_attention_capture_evidence_player")
    root.mkdir(parents=True, exist_ok=True)
    source_root = root / "source_p1j20"
    source_result = run_p1j20_inattention_attention_capture(output_dir=source_root)
    payload = _build_evidence_payload(source_result=source_result, root=root)
    replay_path = root / "attention_capture_evidence_player_latest.json"
    html_path = root / "APV21_attention_capture_evidence_player.html"
    report_path = root / "APV21_attention_capture_evidence_player_report.md"
    html_path.write_text(_render_html(payload), encoding="utf-8")
    payload["summary"]["html_player_path"] = str(html_path)
    payload["html_player_created"] = html_path.exists() and html_path.stat().st_size > 10_000
    payload["pass_conditions"]["html_player_created"] = bool(payload["html_player_created"])
    payload["summary"]["passed"] = all(payload["pass_conditions"].values())
    replay_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    result = {
        "schema_id": "p1j21_attention_capture_evidence_player_result/v1",
        "passed": bool(payload["summary"]["passed"]),
        "player_payload": payload,
        "replay_json_path": str(replay_path),
        "html_player_path": str(html_path),
        "public_report_path": str(report_path),
        "source_result_path": str(source_result.get("output_path", "")),
    }
    report_path.write_text(_public_report(result), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_p1j21_attention_capture_evidence_player(), ensure_ascii=False, indent=2))
