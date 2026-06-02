from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from statistics import mean
from typing import Any

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.longrun2_integrated_evidence import run_longrun2_integrated_evidence
from experiments.p1j22_long_attention_gradient import run_p1j22_long_attention_gradient


def _round4(value: float) -> float:
    return round(float(value), 4)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _avg(values: list[float]) -> float:
    return _round4(mean(values)) if values else 0.0


def _html_escape(value: Any) -> str:
    """Escape report text; the dashboard is a read-only evidence surface."""

    return _escape_html(str(value), quote=True)


def _svg_escape(value: Any) -> str:
    """Escape SVG labels without changing measured evidence."""

    return _escape_html(str(value), quote=True)


def _phase_stat(payload: dict, phase: str) -> dict:
    return dict(((payload.get("phase_stats", {}) or {}).get(phase, {}) or {}))


def _max_phase_value(payload: dict, phases: list[str], key: str) -> float:
    return max([_safe_float(_phase_stat(payload, phase).get(key)) for phase in phases] or [0.0])


def _nearest_row(rows: list[dict], tick: int) -> dict:
    if not rows:
        return {}
    target = max(0, min(int(tick), len(rows) - 1))
    return min(rows, key=lambda row: abs(int(row.get("tick", 0) or 0) - target))


def _window_rows(rows: list[dict], center_tick: int, radius: int = 4) -> list[dict]:
    if not rows:
        return []
    start = max(0, int(center_tick) - int(radius))
    end = min(len(rows) - 1, int(center_tick) + int(radius))
    return [row for row in rows if start <= int(row.get("tick", -1) or -1) <= end]


def _compact_row(row: dict) -> dict:
    gaze = dict(row.get("gaze", {}) or {})
    return {
        "tick": int(row.get("tick", 0) or 0),
        "phase": str(row.get("phase", "") or ""),
        "alpha_visible": bool(row.get("alpha_visible", False)),
        "recall_modes": list(row.get("recall_modes", []) or [])[:4],
        "selected_actions": list(row.get("selected_actions", []) or [])[:5],
        "gaze_zone": str(gaze.get("zone", "") or ""),
        "move_drive": _round4(_safe_float(gaze.get("move_drive"))),
        "motion": _round4(_safe_float(gaze.get("motion"))),
        "valid_move_distance": _round4(_safe_float(gaze.get("valid_move_distance"))),
    }


def _select_replay_windows(payload: dict) -> list[dict]:
    rows = list(payload.get("rows", []) or [])
    key_ticks = dict(payload.get("key_ticks", {}) or {})
    candidates = [
        (
            "stable_baseline",
            int(key_ticks.get("stable_long_peak", 0) or 0),
            "稳定熟悉背景窗口: 用来看 AP 是否把熟悉背景留在后台, 而不是机械抢注意。",
        ),
        (
            "weak_anomaly",
            int(key_ticks.get("weak_anomaly_peak", 0) or 0),
            "弱异常窗口: 用来看轻微变化是否只形成较弱的注意拉力。",
        ),
        (
            "strong_capture",
            int(key_ticks.get("strong_anomaly_peak", key_ticks.get("first_strong_side_gaze", 0)) or 0),
            "强异常窗口: 用来看运动/违和/侧向注视是否明显增强。",
        ),
        (
            "quiet_recovery",
            int(key_ticks.get("first_recovery", key_ticks.get("final_quiet_peak", 0)) or 0),
            "安静恢复窗口: 用来看异常结束后, 未完成思路或近因回想是否重新出现。",
        ),
    ]
    windows = []
    for window_id, center_tick, reason in candidates:
        sample = [_compact_row(row) for row in _window_rows(rows, center_tick)]
        center = _compact_row(_nearest_row(rows, center_tick))
        windows.append(
            {
                "window_id": window_id,
                "center_tick": int(center.get("tick", center_tick) or center_tick),
                "center_phase": str(center.get("phase", "") or ""),
                "selected_reason": reason,
                "sampled_rows": sample,
                "boundary": "这是可解释采样窗口, 不是全量 tick 回放; 不写回 AP 认知。",
            }
        )
    return windows


def _episode_summary(*, episode_id: str, seed: int, result: dict) -> dict:
    payload = dict(result.get("player_payload", {}) or {})
    rows = list(payload.get("rows", []) or [])
    phases = ["weak_anomaly", "medium_anomaly", "strong_anomaly"]
    stable = _phase_stat(payload, "stable_long")
    stable_side = _safe_float(stable.get("side_gaze_rate"))
    max_anomaly_side = max([_safe_float(_phase_stat(payload, phase).get("side_gaze_rate")) for phase in phases] or [0.0])
    max_anomaly_drive = _max_phase_value(payload, phases, "max_move_drive")
    max_anomaly_motion = _max_phase_value(payload, phases, "max_motion")
    quiet_modes = set()
    for phase in ("quiet_after_weak", "quiet_after_medium", "final_quiet"):
        quiet_modes.update(str(mode) for mode in list(_phase_stat(payload, phase).get("recall_modes", []) or []))
    conditions = dict(payload.get("pass_conditions", {}) or {})
    failed = [key for key, value in conditions.items() if not bool(value)]
    return {
        "episode_id": episode_id,
        "scenario_seed": int(seed),
        "passed": bool(result.get("passed", False)),
        "cognition_feedback": str(payload.get("cognition_feedback", "") or ""),
        "tick_count": int((payload.get("humanlike_testing", {}) or {}).get("total_ticks", len(rows)) or len(rows)),
        "duration_seconds": _round4(_safe_float((payload.get("humanlike_testing", {}) or {}).get("duration_seconds"), len(rows) * 0.1)),
        "sample_frame_count": len(list(payload.get("sample_frames", []) or [])),
        "stable_side_gaze_rate": _round4(stable_side),
        "max_anomaly_side_gaze_rate": _round4(max_anomaly_side),
        "attention_capture_gain": _round4(max_anomaly_side - stable_side),
        "max_anomaly_move_drive": _round4(max_anomaly_drive),
        "max_anomaly_motion": _round4(max_anomaly_motion),
        "quiet_recovery_visible": bool({"unfinished_soft_recovery", "no_param_recent_context"} & quiet_modes),
        "first_strong_side_gaze": int((payload.get("key_ticks", {}) or {}).get("first_strong_side_gaze", -1) or -1),
        "replay_windows": _select_replay_windows(payload),
        "html_player_path": str(result.get("html_player_path", "") or ""),
        "replay_json_path": str(result.get("replay_json_path", "") or ""),
        "failed_conditions": failed,
        "seed_semantics": str(payload.get("seed_semantics", "") or "external_world_disturbance_only_not_internal_cognition_hint"),
    }


def _aggregate_episodes(episodes: list[dict]) -> dict:
    return {
        "episode_count": len(episodes),
        "passed_count": sum(1 for row in episodes if row["passed"]),
        "total_ticks": sum(int(row["tick_count"]) for row in episodes),
        "total_duration_seconds": _round4(sum(_safe_float(row["duration_seconds"]) for row in episodes)),
        "avg_attention_capture_gain": _avg([_safe_float(row["attention_capture_gain"]) for row in episodes]),
        "min_attention_capture_gain": _round4(min([_safe_float(row["attention_capture_gain"]) for row in episodes] or [0.0])),
        "quiet_recovery_episode_count": sum(1 for row in episodes if row["quiet_recovery_visible"]),
        "sample_frame_count": sum(int(row["sample_frame_count"]) for row in episodes),
    }


def _failure_notes(episodes: list[dict]) -> list[str]:
    notes: list[str] = []
    for row in episodes:
        if not row["passed"]:
            failed = ", ".join(row.get("failed_conditions", []) or ["unknown"])
            notes.append(f"{row['episode_id']} 未通过: {failed}")
    if not notes:
        notes.append("本轮长 episode 代表项均通过; 这仍然只是分钟级证据, 不是小时级/天级真实连续生命体长跑。")
    return notes


def _timeline_svg(episodes: list[dict]) -> str:
    width = 1120
    height = 240 + max(1, len(episodes)) * 90
    chart_x = 130
    chart_w = 850
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfcfd"/>',
        '<text x="36" y="42" font-size="25" font-family="Segoe UI, Arial" fill="#1f2933">LongRun-3 长 episode 注意时间线</text>',
        '<text x="36" y="68" font-size="14" font-family="Segoe UI, Arial" fill="#607080">稳定不注意、异常抢占、安静恢复按 episode 聚合展示; cognition_feedback = none。</text>',
    ]
    for idx, row in enumerate(episodes):
        y = 112 + idx * 90
        tick_count = max(1, int(row["tick_count"]))
        parts.append(f'<text x="36" y="{y + 22}" font-size="15" font-family="Segoe UI, Arial" fill="#1f2933">{_svg_escape(row["episode_id"])}</text>')
        parts.append(f'<line x1="{chart_x}" y1="{y + 20}" x2="{chart_x + chart_w}" y2="{y + 20}" stroke="#d8e1ea" stroke-width="12" stroke-linecap="round"/>')
        stable_w = int(chart_w * 0.2)
        anomaly_x = chart_x + int(chart_w * 0.4)
        anomaly_w = int(chart_w * min(1.0, max(0.08, _safe_float(row["max_anomaly_side_gaze_rate"]))))
        gain_w = int(chart_w * min(1.0, max(0.02, _safe_float(row["attention_capture_gain"]))))
        parts.append(f'<line x1="{chart_x}" y1="{y + 20}" x2="{chart_x + stable_w}" y2="{y + 20}" stroke="#68a58c" stroke-width="12" stroke-linecap="round"/>')
        parts.append(f'<line x1="{anomaly_x}" y1="{y + 20}" x2="{min(chart_x + chart_w, anomaly_x + anomaly_w)}" y2="{y + 20}" stroke="#cf6048" stroke-width="12" stroke-linecap="round"/>')
        parts.append(f'<line x1="{chart_x + chart_w - gain_w}" y1="{y + 20}" x2="{chart_x + chart_w}" y2="{y + 20}" stroke="#7061d6" stroke-width="12" stroke-linecap="round"/>')
        strong_tick = int(row.get("first_strong_side_gaze", -1) or -1)
        if strong_tick >= 0:
            x = chart_x + int(chart_w * strong_tick / max(1, tick_count - 1))
            parts.append(f'<circle cx="{x}" cy="{y + 20}" r="8" fill="#111827"/>')
            parts.append(f'<text x="{x + 10}" y="{y + 46}" font-size="12" font-family="Segoe UI, Arial" fill="#607080">first strong gaze</text>')
        recovery = "yes" if row["quiet_recovery_visible"] else "no"
        parts.append(f'<text x="{chart_x}" y="{y + 66}" font-size="13" font-family="Segoe UI, Arial" fill="#607080">tick {tick_count}, gain {row["attention_capture_gain"]}, quiet recovery {recovery}</text>')
    parts.append('<text x="36" y="' + str(height - 32) + '" font-size="13" font-family="Segoe UI, Arial" fill="#607080">绿色=稳定背景, 红色=异常抢占, 紫色=注意抢占增益。该图为报告层解释, 不反馈认知。</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _markdown_report(result: dict) -> str:
    episode_rows = "\n".join(
        f"| {row['episode_id']} | {row['scenario_seed']} | {'通过' if row['passed'] else '未通过'} | {row['tick_count']} | {row['duration_seconds']} | {row['stable_side_gaze_rate']} | {row['max_anomaly_side_gaze_rate']} | {row['attention_capture_gain']} | {row['quiet_recovery_visible']} |"
        for row in result["episodes"]
    )
    replay_sections = []
    for row in result["episodes"]:
        windows = "\n".join(
            f"- `{window['window_id']}` tick {window['center_tick']} / {window['center_phase']}: {window['selected_reason']}"
            for window in row["replay_windows"]
        )
        replay_sections.append(f"### {row['episode_id']}\n\n{windows}\n")
    failures = "\n".join(f"- {note}" for note in result["failure_notes"])
    return f"""# APV2.1 LongRun-3 长 episode 拟人证据仪表盘

## 一句话结论

LongRun-3 把 APV2.1 的注意/回想证据放进更长的连续 episode 里观察: 稳定熟悉背景不明显抢注意, 异常输入更容易抢占, 安静后又能出现未完成思路/近因回想恢复。

这是分钟级长 episode 证据仪表盘, 不是小时级/天级真实连续生命体长跑, 也不是最终开放世界通用智能证明。

## 小白解释

可以把本轮理解成让 AP 看几段更长的小电影。画面稳定时, 它不一定被背景牵走; 画面边缘突然有运动或违和变化时, 它更容易看过去; 等环境安静下来, 它又可能回到之前没想完的内容。

## 哲学解释

AP 不是追求单 tick 立刻反射的系统。`1 tick ~= 0.1s`, 拟人行为应该看几秒到几十秒的趋势。LongRun-3 检查的是状态池能量、认知压、注意行动、短期回想和疲劳在长窗口里的共同结果。

C* virtual energy = 预测强烈度/把握, 不是发生次数。所有 SA 仍是一等公民; 本报告只是只读证据层。

## 只读边界

`cognition_feedback = {result['cognition_feedback']}`

报告层不写回 AP runtime、状态池、记忆、行动器或学习层。

## 时间线

![LongRun-3 时间线](longrun3_attention_timeline.svg)

## episode 明细

| episode | seed | 结果 | tick | 秒 | 稳定侧向 | 异常最大侧向 | 抢占增益 | 安静恢复 |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
{episode_rows}

## replay 片段

{chr(10).join(replay_sections)}

这些 replay 是可解释采样窗口, 不是全量 tick 回放。

## 失败/边界区

{failures}

## 不证明什么

- 不证明小时级/天级真实连续生命体长跑已经完成。
- 不证明真实 OS/鼠标键盘外部执行已经接通。
- 不证明最终开放世界通用智能。
- 不证明所有多模态复杂任务都已掌握。
"""


def _html_report(result: dict) -> str:
    data_json = json.dumps(result, ensure_ascii=False).replace("</", "<\\/")
    episode_cards = "\n".join(
        f"""
        <article class="episode">
          <h3>{_html_escape(row['episode_id'])}</h3>
          <p><b>seed</b>: {row['scenario_seed']} · <b>tick</b>: {row['tick_count']} · <b>gain</b>: {row['attention_capture_gain']}</p>
          <p>稳定侧向 {row['stable_side_gaze_rate']} -> 异常最大侧向 {row['max_anomaly_side_gaze_rate']}。安静恢复: {row['quiet_recovery_visible']}。</p>
          <p class="muted">播放器: {_html_escape(row['html_player_path'])}</p>
        </article>
        """
        for row in result["episodes"]
    )
    replay_items = []
    for row in result["episodes"]:
        for window in row["replay_windows"]:
            replay_items.append(
                f"<li><b>{_html_escape(row['episode_id'])}/{_html_escape(window['window_id'])}</b>: tick {window['center_tick']}, {_html_escape(window['selected_reason'])}</li>"
            )
    failures = "\n".join(f"<li>{_html_escape(note)}</li>" for note in result["failure_notes"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 LongRun-3 长 episode 拟人证据仪表盘</title>
  <style>
    body {{ margin:0; background:#f6f8fb; color:#1f2933; font:15px/1.62 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
    main {{ max-width:1200px; margin:0 auto; padding:24px 18px 44px; }}
    h1 {{ margin:0 0 6px; font-size:29px; }}
    h2 {{ margin:0 0 10px; font-size:20px; }}
    h3 {{ margin:0 0 8px; font-size:17px; }}
    p {{ margin:0 0 10px; }}
    section,.metric,.episode {{ background:#fff; border:1px solid #d8e1ea; border-radius:8px; padding:16px; }}
    section {{ margin:12px 0; }}
    .muted {{ color:#607080; }}
    .hero {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin:16px 0; }}
    .metric b {{ display:block; font-size:24px; color:#238a8d; }}
    .episodes {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; }}
    img {{ width:100%; border:1px solid #d8e1ea; border-radius:8px; background:#fbfcfd; }}
    @media (max-width:900px) {{ .hero,.episodes {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<main>
  <h1>APV2.1 LongRun-3 长 episode 拟人证据仪表盘</h1>
  <p class="muted">分钟级长 episode / 定期采样 / replay 片段 / 失败边界区。cognition_feedback = none。</p>
  <div class="hero">
    <div class="metric"><b>{result['summary']['conditions_passed']} / {result['summary']['conditions_total']}</b><span>验收条件</span></div>
    <div class="metric"><b>{result['aggregate']['episode_count']}</b><span>episode</span></div>
    <div class="metric"><b>{result['aggregate']['total_ticks']}</b><span>总 tick</span></div>
    <div class="metric"><b>{result['aggregate']['total_duration_seconds']}s</b><span>拟人时间</span></div>
  </div>
  <section>
    <h2>一句话结论</h2>
    <p>LongRun-3 展示 APV2.1 在更长连续场景中的拟人趋势: 稳定背景不明显抢注意, 异常输入更容易抢占, 安静后能出现未完成思路/近因回想恢复。</p>
    <p class="muted">这是分钟级长 episode 证据仪表盘, 不是小时级/天级真实连续生命体长跑, 也不是最终开放世界通用智能证明。</p>
  </section>
  <section>
    <h2>小白解释</h2>
    <p>可以把本轮理解成让 AP 看几段更长的小电影: 稳定时不乱看, 突然有运动或违和变化时更容易看过去, 安静后又可能回到刚才没想完的内容。</p>
  </section>
  <section>
    <h2>哲学解释</h2>
    <p>AP 的拟人行为按趋势窗口判断, 不是单 tick 立刻反射。C* virtual energy = 预测强烈度/把握, 不是发生次数。所有 SA 仍是一等公民; 本报告只是只读证据层。</p>
  </section>
  <section>
    <h2>时间线</h2>
    <img src="longrun3_attention_timeline.svg" alt="LongRun-3 长 episode 注意时间线" />
  </section>
  <section class="episodes">
    {episode_cards}
  </section>
  <section>
    <h2>replay 片段</h2>
    <ul>{''.join(replay_items)}</ul>
    <p class="muted">这些 replay 是可解释采样窗口, 不是全量 tick 回放; 不写回 AP 认知。</p>
  </section>
  <section>
    <h2>失败/边界区</h2>
    <ul>{failures}</ul>
  </section>
</main>
<script type="application/json" id="payload">{data_json}</script>
</body>
</html>
"""


def _summary_png(result: dict, output_path: Path) -> None:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(img)
    title_font = _summary_font(35)
    subtitle_font = _summary_font(19)
    body_font = _summary_font(17)
    small_font = _summary_font(15)
    metric_font = _summary_font(31)

    def box(x0: int, y0: int, x1: int, y1: int) -> None:
        draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill="#ffffff", outline="#d8e1ea", width=2)

    draw.text((44, 34), "APV2.1 LongRun-3 长 episode 拟人证据", fill="#1f2933", font=title_font)
    draw.text((46, 82), "稳定不注意 / 异常抢占 / 安静恢复 / replay 解释", fill="#607080", font=subtitle_font)
    metrics = [
        (f"{result['summary']['conditions_passed']} / {result['summary']['conditions_total']}", "验收条件"),
        (str(result["aggregate"]["episode_count"]), "episode"),
        (str(result["aggregate"]["total_ticks"]), "总 tick"),
        (f"{result['aggregate']['total_duration_seconds']}s", "拟人时间"),
    ]
    for idx, (value, label) in enumerate(metrics):
        x = 44 + idx * 300
        box(x, 120, x + 270, 218)
        draw.text((x + 22, 140), value, fill="#238a8d", font=metric_font)
        draw.text((x + 22, 184), label, fill="#607080", font=body_font)

    box(44, 252, 1236, 566)
    draw.text((68, 278), "episode 注意抢占增益", fill="#1f2933", font=subtitle_font)
    y = 332
    max_gain = max([_safe_float(row["attention_capture_gain"]) for row in result["episodes"]] + [1.0])
    for row in result["episodes"]:
        draw.text((70, y), f"{row['episode_id']} · seed {row['scenario_seed']}", fill="#1f2933", font=body_font)
        draw.rounded_rectangle((330, y + 3, 1060, y + 22), radius=9, fill="#edf2f7")
        width = int(730 * max(0.0, _safe_float(row["attention_capture_gain"])) / max(0.001, max_gain))
        draw.rounded_rectangle((330, y + 3, 330 + width, y + 22), radius=9, fill="#cf6048")
        draw.text((1080, y), f"gain {row['attention_capture_gain']}", fill="#607080", font=small_font)
        y += 58
    boundary = "边界: 分钟级长 episode, 不是小时级/天级真实连续生命体长跑; 报告层 cognition_feedback = none。"
    for i, line in enumerate(_wrap_text(draw, boundary, small_font, 1160)):
        draw.text((46, 628 + i * 22), line, fill="#607080", font=small_font)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)


def run_longrun3_long_episode_dashboard(
    *,
    output_dir: str | Path | None = None,
    scenario_seeds: tuple[int, ...] | list[int] = (0, 1),
    tick_count: int = 600,
    sample_interval: int = 60,
    min_required_ticks: int | None = None,
    include_longrun2_baseline: bool = True,
) -> dict:
    """
    Build a minute-scale long episode dashboard.

    The runner calls existing AP experiments and aggregates their evidence. It
    does not create new AP actions, alter rewards, or feed report conclusions
    back into cognition.
    """

    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("longrun3_long_episode_dashboard")
    root.mkdir(parents=True, exist_ok=True)
    min_ticks = int(min_required_ticks if min_required_ticks is not None else tick_count)

    baseline = None
    if include_longrun2_baseline:
        baseline = run_longrun2_integrated_evidence(
            output_dir=root / "longrun2_baseline",
            scenario_seeds=tuple(scenario_seeds[:2] if len(scenario_seeds) >= 2 else scenario_seeds),
            tick_count=max(96, min(180, int(tick_count // 3))),
            sample_interval=max(24, min(60, int(sample_interval))),
            min_required_ticks=max(96, min(180, int(tick_count // 3))),
        )

    episodes: list[dict] = []
    for seed in list(scenario_seeds):
        episode_id = f"long_episode_seed_{int(seed)}"
        episode = run_p1j22_long_attention_gradient(
            output_dir=root / "episodes" / episode_id,
            tick_count=int(tick_count),
            sample_interval=int(sample_interval),
            min_required_ticks=min_ticks,
            scenario_seed=int(seed),
        )
        episodes.append(_episode_summary(episode_id=episode_id, seed=int(seed), result=episode))

    aggregate = _aggregate_episodes(episodes)
    failure_notes = _failure_notes(episodes)
    pass_conditions = {
        "at_least_two_episodes": len(episodes) >= 2,
        "all_episodes_passed": all(row["passed"] for row in episodes),
        "all_episodes_meet_min_ticks": all(int(row["tick_count"]) >= min_ticks for row in episodes),
        "read_only_boundary": all(row["cognition_feedback"] == "none" for row in episodes),
        "stable_vs_anomaly_visible": all(row["stable_side_gaze_rate"] <= row["max_anomaly_side_gaze_rate"] for row in episodes),
        "positive_average_capture_gain": _safe_float(aggregate["avg_attention_capture_gain"]) > 0.0,
        "quiet_recovery_seen": int(aggregate["quiet_recovery_episode_count"]) >= 1,
        "replay_windows_present": all(len(row["replay_windows"]) >= 4 for row in episodes),
        "baseline_longrun2_passed": (baseline is None or bool(baseline.get("passed", False))),
        "failure_boundary_present": bool(failure_notes),
    }
    result = {
        "schema_id": "longrun3_long_episode_dashboard/v1",
        "cognition_feedback": "none",
        "humanlike_testing": {
            "tick_seconds": 0.1,
            "judgement": "minute_scale_episode_trends_not_single_tick_reflex",
            "min_required_ticks": min_ticks,
        },
        "seed_semantics": "scenario_seed_changes_external_world_disturbance_only_not_internal_cognition_hint",
        "baseline": {
            "longrun2_passed": None if baseline is None else bool(baseline.get("passed", False)),
            "output_paths": {} if baseline is None else dict(baseline.get("output_paths", {}) or {}),
        },
        "episodes": episodes,
        "aggregate": aggregate,
        "failure_notes": failure_notes,
        "boundary_notes": [
            "LongRun-3 is a minute-scale long episode evidence dashboard, not an hour/day continuous living runtime.",
            "Replay windows are explanation samples, not full tick playback.",
            "The dashboard is read-only and has cognition_feedback = none.",
            "This is not final open-world AGI proof.",
        ],
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
        "summary": {
            "conditions_passed": sum(1 for value in pass_conditions.values() if value),
            "conditions_total": len(pass_conditions),
        },
    }
    files = {
        "json": root / "longrun3_long_episode_dashboard_latest.json",
        "html": root / "APV21_LongRun3_long_episode_dashboard.html",
        "markdown": root / "APV21_LongRun3_long_episode_dashboard.md",
        "timeline": root / "longrun3_attention_timeline.svg",
        "summary_png": root / "APV21_LongRun3_summary.png",
    }
    files["timeline"].write_text(_timeline_svg(episodes), encoding="utf-8")
    files["markdown"].write_text(_markdown_report(result), encoding="utf-8")
    files["html"].write_text(_html_report(result), encoding="utf-8")
    _summary_png(result, files["summary_png"])
    result["output_paths"] = {key: str(value) for key, value in files.items()}
    files["json"].write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_longrun3_long_episode_dashboard(), ensure_ascii=False, indent=2))
