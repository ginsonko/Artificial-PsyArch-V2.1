from __future__ import annotations

import json
from pathlib import Path
from statistics import mean
from typing import Any

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1i_long_run_evidence_curriculum import run_p1i_long_run_evidence_curriculum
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


def _min(values: list[float]) -> float:
    return _round4(min(values)) if values else 0.0


def _max(values: list[float]) -> float:
    return _round4(max(values)) if values else 0.0


def _prediction_rows(p1i3: dict) -> list[dict]:
    rows = []
    for row in list(((p1i3.get("unified_metrics", {}) or {}).get("prediction_trends", []) or [])):
        if not isinstance(row, dict):
            continue
        rows.append(
            {
                "name": str(row.get("name", "") or ""),
                "initial_error": _round4(_safe_float(row.get("initial_error"))),
                "final_error": _round4(_safe_float(row.get("final_error"))),
                "first_half_error_avg": _round4(_safe_float(row.get("first_half_error_avg"))),
                "second_half_error_avg": _round4(_safe_float(row.get("second_half_error_avg"))),
                "initial_correct_virtual": _round4(_safe_float(row.get("initial_correct_virtual"))),
                "final_correct_virtual": _round4(_safe_float(row.get("final_correct_virtual"))),
                "final_top1_correct_virtual": _round4(_safe_float(row.get("final_top1_correct_virtual"))),
                "final_wrong_virtual": _round4(_safe_float(row.get("final_wrong_virtual"))),
            }
        )
    return rows


def _attention_episode_summary(*, episode_id: str, seed: int, result: dict) -> dict:
    payload = dict(result.get("player_payload", {}) or {})
    stats = dict(payload.get("phase_stats", {}) or {})
    stable = dict(stats.get("stable_long", {}) or {})
    anomaly_phases = ["weak_anomaly", "medium_anomaly", "strong_anomaly"]
    anomaly_rows = [dict(stats.get(phase, {}) or {}) for phase in anomaly_phases]
    side_rates = [_safe_float(row.get("side_gaze_rate")) for row in anomaly_rows]
    max_motion = max([_safe_float(row.get("max_motion")) for row in anomaly_rows] or [0.0])
    max_drive = max([_safe_float(row.get("max_move_drive")) for row in anomaly_rows] or [0.0])
    quiet_modes = set()
    for phase in ("quiet_after_weak", "quiet_after_medium", "final_quiet"):
        quiet_modes.update(str(mode) for mode in list((stats.get(phase, {}) or {}).get("recall_modes", []) or []))
    conditions = dict(payload.get("pass_conditions", {}) or {})
    failed = [key for key, value in conditions.items() if not value]
    return {
        "episode_id": episode_id,
        "scenario_seed": int(seed),
        "seed_semantics": str(payload.get("seed_semantics", "") or "external_world_disturbance_only_not_internal_cognition_hint"),
        "passed": bool(result.get("passed", False)),
        "cognition_feedback": str(payload.get("cognition_feedback", "") or ""),
        "tick_count": int((payload.get("humanlike_testing", {}) or {}).get("total_ticks", 0) or 0),
        "duration_seconds": _round4(_safe_float((payload.get("humanlike_testing", {}) or {}).get("duration_seconds"))),
        "stable_side_gaze_rate": _round4(_safe_float(stable.get("side_gaze_rate"))),
        "max_anomaly_side_gaze_rate": _max(side_rates),
        "avg_anomaly_side_gaze_rate": _avg(side_rates),
        "max_anomaly_motion": _round4(max_motion),
        "max_anomaly_move_drive": _round4(max_drive),
        "quiet_recovery_visible": bool({"unfinished_soft_recovery", "no_param_recent_context"} & quiet_modes),
        "first_strong_side_gaze": int((payload.get("key_ticks", {}) or {}).get("first_strong_side_gaze", -1) or -1),
        "sample_frame_count": len(list(payload.get("sample_frames", []) or [])),
        "html_player_path": str(result.get("html_player_path", "") or ""),
        "replay_json_path": str(result.get("replay_json_path", "") or ""),
        "failed_conditions": failed,
        "boundary_note": "本 episode 只改变外界场景扰动, AP 不知道 seed; 展示层不写回认知。",
    }


def _aggregate_attention(episodes: list[dict]) -> dict:
    return {
        "episode_count": len(episodes),
        "passed_count": sum(1 for row in episodes if row["passed"]),
        "total_ticks": sum(int(row["tick_count"]) for row in episodes),
        "total_duration_seconds": _round4(sum(_safe_float(row["duration_seconds"]) for row in episodes)),
        "stable_side_gaze_rate_avg": _avg([_safe_float(row["stable_side_gaze_rate"]) for row in episodes]),
        "max_anomaly_side_gaze_rate_avg": _avg([_safe_float(row["max_anomaly_side_gaze_rate"]) for row in episodes]),
        "max_anomaly_side_gaze_rate_min": _min([_safe_float(row["max_anomaly_side_gaze_rate"]) for row in episodes]),
        "quiet_recovery_episode_count": sum(1 for row in episodes if row["quiet_recovery_visible"]),
        "sample_frame_count": sum(int(row["sample_frame_count"]) for row in episodes),
    }


def _failure_notes(*, p1i3: dict, episodes: list[dict]) -> list[str]:
    notes: list[str] = []
    if not p1i3.get("passed", False):
        notes.append("P1-I-3 prediction baseline did not pass; inspect its sub_results before using this dashboard as evidence.")
    for row in episodes:
        if not row["passed"]:
            notes.append(f"{row['episode_id']} failed conditions: {', '.join(row['failed_conditions']) or 'unknown'}")
    if not notes:
        notes.append("本轮没有观察到验收失败; 这只代表当前配置下通过, 不代表开放世界最终证明。")
    return notes


def _svg_escape(text: str) -> str:
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _prediction_svg(rows: list[dict]) -> str:
    width = 900
    height = 360
    chart_x = 120
    chart_y = 76
    chart_w = 650
    chart_h = 205
    group_gap = chart_w / max(1, len(rows))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="900" height="360" fill="#fbfcfd"/>',
        '<text x="32" y="40" font-size="24" font-family="Segoe UI, Arial" fill="#1f2933">LongRun-1 预测误差基线</text>',
        '<text x="32" y="64" font-size="13" font-family="Segoe UI, Arial" fill="#607080">P1-I-3 当前为确定性课程基线; 多 seed 用在连续外界场景。</text>',
        f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#c9d4df"/>',
        f'<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" stroke="#c9d4df"/>',
    ]
    for idx, row in enumerate(rows):
        center = chart_x + group_gap * idx + group_gap * 0.5
        for off, key, color, label in [(-32, "initial_error", "#cfd8e3", "初始"), (32, "final_error", "#238a8d", "最终")]:
            value = _safe_float(row[key])
            bar_h = value * chart_h
            x = center + off - 22
            y = chart_y + chart_h - bar_h
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="44" height="{bar_h:.1f}" rx="5" fill="{color}"/>')
            parts.append(f'<text x="{x + 22:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-size="12" font-family="Segoe UI, Arial" fill="#1f2933">{value:.4g}</text>')
            parts.append(f'<text x="{x + 22:.1f}" y="{chart_y + chart_h + 18:.1f}" text-anchor="middle" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{label}</text>')
        name = "文本课程" if "long_horizon" in row["name"] else "多模态课程"
        parts.append(f'<text x="{center:.1f}" y="{chart_y + chart_h + 44:.1f}" text-anchor="middle" font-size="14" font-family="Segoe UI, Arial" fill="#1f2933">{_svg_escape(name)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _attention_svg(episodes: list[dict]) -> str:
    width = 980
    height = 390
    chart_x = 125
    chart_y = 78
    chart_w = 745
    chart_h = 220
    gap = chart_w / max(1, len(episodes))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="980" height="390" fill="#fbfcfd"/>',
        '<text x="32" y="40" font-size="24" font-family="Segoe UI, Arial" fill="#1f2933">LongRun-1 多 seed 注意证据</text>',
        '<text x="32" y="64" font-size="13" font-family="Segoe UI, Arial" fill="#607080">seed 只改变外界输入扰动; 稳定背景与异常抢占按 phase 窗口比较。</text>',
        f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#c9d4df"/>',
        f'<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" stroke="#c9d4df"/>',
    ]
    for idx, row in enumerate(episodes):
        center = chart_x + gap * idx + gap * 0.5
        for off, key, color, label in [
            (-30, "stable_side_gaze_rate", "#68a58c", "稳定"),
            (30, "max_anomaly_side_gaze_rate", "#cf6048", "异常"),
        ]:
            value = _safe_float(row[key])
            bar_h = min(1.0, value) * chart_h
            x = center + off - 20
            y = chart_y + chart_h - bar_h
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="40" height="{bar_h:.1f}" rx="5" fill="{color}"/>')
            parts.append(f'<text x="{x + 20:.1f}" y="{y - 7:.1f}" text-anchor="middle" font-size="12" font-family="Segoe UI, Arial" fill="#1f2933">{value:.3g}</text>')
            parts.append(f'<text x="{x + 20:.1f}" y="{chart_y + chart_h + 18:.1f}" text-anchor="middle" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{label}</text>')
        parts.append(f'<text x="{center:.1f}" y="{chart_y + chart_h + 44:.1f}" text-anchor="middle" font-size="14" font-family="Segoe UI, Arial" fill="#1f2933">seed {row["scenario_seed"]}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _markdown_report(result: dict) -> str:
    prediction_rows = "\n".join(
        f"| `{row['name']}` | {row['initial_error']} | {row['final_error']} | {row['final_correct_virtual']} | {row['final_top1_correct_virtual']} |"
        for row in result["prediction_baseline"]["trends"]
    )
    episode_rows = "\n".join(
        f"| {row['episode_id']} | {row['scenario_seed']} | {'通过' if row['passed'] else '未通过'} | {row['tick_count']} | {row['stable_side_gaze_rate']} | {row['max_anomaly_side_gaze_rate']} | {row['quiet_recovery_visible']} |"
        for row in result["attention_episodes"]
    )
    failures = "\n".join(f"- {note}" for note in result["failure_notes"])
    return f"""# APV2.1 LongRun-1 长期证据仪表盘

## 一句话结论

LongRun-1 把 LongRun-0 的单次报告推进为可持续更新的长期证据仪表盘: P1-I-3 作为预测误差基线, P1-J-22 在多个外界扰动 seed 下运行连续注意 episode。

这不是最终开放世界通用智能证明, 而是更长窗口、多外界扰动下的原型稳定证据。

## 只读边界

`cognition_feedback = {result['cognition_feedback']}`

仪表盘只读取实验产物, 不写回 AP runtime、状态池、记忆、行动器或学习层。

## 预测误差基线

![预测误差基线](longrun1_prediction_error_by_episode.svg)

| 课程 | 初始误差 | 最终误差 | 最终 C* | 最终 top-1 Cn |
| --- | ---: | ---: | ---: | ---: |
{prediction_rows}

C* virtual energy = 预测强烈度/把握, 不是发生次数。

## 多 seed 注意 episode

![多 seed 注意证据](longrun1_attention_by_seed.svg)

| episode | scenario_seed | 结果 | tick | 稳定侧向注视 | 异常最大侧向注视 | 安静恢复 |
| --- | ---: | --- | ---: | ---: | ---: | --- |
{episode_rows}

seed 只改变外界输入扰动, AP 不知道 seed, 仍按状态池、召回、注意、行动反馈闭环运行。

## 失败/边界区

{failures}

## 下一步

1. 将 episode 扩展到小时级, 保持定期采样。
2. 接入短期记忆/打断恢复/行动能动性代表项。
3. 接入持久化冷启动与 warm-load 一致性审计。
4. 保留失败案例区, 让长期证据可复查、可反驳、可迭代。
"""


def _html_report(result: dict) -> str:
    data_json = json.dumps(result, ensure_ascii=False).replace("</", "<\\/")
    episode_rows = "\n".join(
        f"<tr><td>{row['episode_id']}</td><td>{row['scenario_seed']}</td><td>{'通过' if row['passed'] else '未通过'}</td><td>{row['tick_count']}</td><td>{row['stable_side_gaze_rate']}</td><td>{row['max_anomaly_side_gaze_rate']}</td><td>{row['quiet_recovery_visible']}</td></tr>"
        for row in result["attention_episodes"]
    )
    failure_items = "\n".join(f"<li>{note}</li>" for note in result["failure_notes"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 LongRun-1 长期证据仪表盘</title>
  <style>
    body {{ margin:0; background:#f6f8fb; color:#1f2933; font:15px/1.6 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
    main {{ max-width:1180px; margin:0 auto; padding:24px 18px 44px; }}
    h1 {{ margin:0 0 6px; font-size:28px; }}
    h2 {{ margin:0 0 10px; font-size:20px; }}
    p {{ margin:0 0 10px; }}
    section,.metric {{ background:#fff; border:1px solid #d8e1ea; border-radius:8px; padding:16px; }}
    section {{ margin:12px 0; }}
    .muted {{ color:#607080; }}
    .hero {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin:16px 0; }}
    .metric b {{ display:block; font-size:24px; color:#238a8d; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
    img {{ width:100%; border:1px solid #d8e1ea; border-radius:8px; background:#fbfcfd; }}
    table {{ width:100%; border-collapse:collapse; }}
    th,td {{ border-top:1px solid #d8e1ea; padding:8px 6px; text-align:left; }}
    th {{ color:#607080; }}
    @media (max-width:900px) {{ .hero,.grid {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<main>
  <h1>APV2.1 LongRun-1 长期证据仪表盘</h1>
  <p class="muted">更长窗口、多外界扰动 seed、定期采样和失败边界区。cognition_feedback = none。</p>
  <div class="hero">
    <div class="metric"><b>{result['summary']['conditions_passed']} / {result['summary']['conditions_total']}</b><span>验收条件</span></div>
    <div class="metric"><b>{result['attention_aggregate']['episode_count']}</b><span>注意 episode</span></div>
    <div class="metric"><b>{result['attention_aggregate']['total_ticks']}</b><span>总 tick</span></div>
    <div class="metric"><b>{result['attention_aggregate']['total_duration_seconds']}s</b><span>拟人时间</span></div>
  </div>
  <section>
    <h2>结论</h2>
    <p>LongRun-1 展示的是当前 APV2.1 在预测误差基线和多 seed 连续注意场景中的原型稳定证据。它不是最终开放世界通用智能证明。</p>
  </section>
  <section class="grid">
    <div><h2>预测误差基线</h2><img src="longrun1_prediction_error_by_episode.svg" alt="预测误差基线" /><p class="muted">C* virtual energy = 预测强烈度/把握, 不是发生次数。</p></div>
    <div><h2>多 seed 注意证据</h2><img src="longrun1_attention_by_seed.svg" alt="多 seed 注意证据" /></div>
  </section>
  <section>
    <h2>episode 明细</h2>
    <table><thead><tr><th>episode</th><th>seed</th><th>结果</th><th>tick</th><th>稳定侧向</th><th>异常侧向</th><th>安静恢复</th></tr></thead><tbody>{episode_rows}</tbody></table>
  </section>
  <section>
    <h2>失败/边界区</h2>
    <ul>{failure_items}</ul>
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
    title_font = _summary_font(36)
    subtitle_font = _summary_font(20)
    body_font = _summary_font(18)
    small_font = _summary_font(16)
    metric_font = _summary_font(32)

    def box(x0: int, y0: int, x1: int, y1: int) -> None:
        draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill="#ffffff", outline="#d8e1ea", width=2)

    draw.text((44, 34), "APV2.1 LongRun-1 长期证据仪表盘", fill="#1f2933", font=title_font)
    draw.text((46, 84), "多 episode / 多外界扰动 seed / 只读采样 / 保留失败边界", fill="#607080", font=subtitle_font)
    metrics = [
        (f"{result['summary']['conditions_passed']} / {result['summary']['conditions_total']}", "验收条件通过"),
        (str(result["attention_aggregate"]["episode_count"]), "注意 episode"),
        (str(result["attention_aggregate"]["total_ticks"]), "总 tick"),
        (f"{result['attention_aggregate']['total_duration_seconds']}s", "拟人时间"),
    ]
    for idx, (value, label) in enumerate(metrics):
        x = 44 + idx * 300
        box(x, 126, x + 270, 226)
        draw.text((x + 22, 146), value, fill="#238a8d", font=metric_font)
        draw.text((x + 22, 190), label, fill="#607080", font=body_font)

    box(44, 260, 606, 628)
    draw.text((68, 286), "预测误差基线", fill="#1f2933", font=subtitle_font)
    chart_x, chart_y, chart_h = 92, 350, 150
    for idx, row in enumerate(result["prediction_baseline"]["trends"][:2]):
        x = chart_x + idx * 190
        initial = _safe_float(row["initial_error"]) * chart_h
        final = _safe_float(row["final_error"]) * chart_h
        draw.rounded_rectangle((x, chart_y + chart_h - initial, x + 44, chart_y + chart_h), radius=6, fill="#cfd8e3")
        draw.rounded_rectangle((x + 60, chart_y + chart_h - final, x + 104, chart_y + chart_h), radius=6, fill="#238a8d")
        label = "文本课程" if "long_horizon" in row["name"] else "多模态课程"
        draw.text((x - 6, chart_y + chart_h + 16), label, fill="#607080", font=small_font)
        draw.text((x - 4, chart_y + chart_h + 40), f"{row['initial_error']} -> {row['final_error']}", fill="#1f2933", font=small_font)
    for i, line in enumerate(_wrap_text(draw, "C* virtual energy = 预测强烈度/把握, 不是发生次数。", small_font, 500)):
        draw.text((68, 582 + i * 22), line, fill="#607080", font=small_font)

    box(636, 260, 1236, 628)
    draw.text((660, 286), "多 seed 注意证据", fill="#1f2933", font=subtitle_font)
    y = 340
    max_rate = max([_safe_float(row["max_anomaly_side_gaze_rate"]) for row in result["attention_episodes"]] + [1.0])
    for row in result["attention_episodes"]:
        draw.text((660, y), f"seed {row['scenario_seed']}", fill="#1f2933", font=body_font)
        draw.rounded_rectangle((760, y + 4, 1130, y + 20), radius=8, fill="#edf2f7")
        stable_w = int(370 * _safe_float(row["stable_side_gaze_rate"]) / max_rate)
        anomaly_w = int(370 * _safe_float(row["max_anomaly_side_gaze_rate"]) / max_rate)
        draw.rounded_rectangle((760, y + 4, 760 + stable_w, y + 20), radius=8, fill="#68a58c")
        draw.rounded_rectangle((760, y + 28, 760 + anomaly_w, y + 44), radius=8, fill="#cf6048")
        draw.text((1142, y + 18), f"{row['max_anomaly_side_gaze_rate']:.3g}", fill="#1f2933", font=small_font)
        y += 70
    boundary = "边界: seed 只改变外界输入; AP 不知道 seed; 本报告不是最终开放世界通用智能证明。"
    for i, line in enumerate(_wrap_text(draw, boundary, small_font, 520)):
        draw.text((660, 560 + i * 22), line, fill="#607080", font=small_font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)


def run_longrun1_evidence_dashboard(
    *,
    output_dir: str | Path | None = None,
    scenario_seeds: list[int] | tuple[int, ...] = (0, 1),
    tick_count: int = 180,
    sample_interval: int = 30,
    min_required_ticks: int | None = None,
) -> dict:
    """
    Build a read-only long-run evidence dashboard.

    LongRun-1 coordinates existing evidence sources. It does not add AP runtime
    actions and does not feed dashboard conclusions back into cognition.
    """

    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("longrun1_evidence_dashboard")
    root.mkdir(parents=True, exist_ok=True)
    p1i3 = run_p1i_long_run_evidence_curriculum(output_dir=root / "prediction_baseline")
    episodes: list[dict] = []
    for index, seed in enumerate(list(scenario_seeds)):
        episode_id = f"attention_seed_{int(seed)}"
        attention = run_p1j22_long_attention_gradient(
            output_dir=root / "attention_episodes" / episode_id,
            tick_count=int(tick_count),
            sample_interval=int(sample_interval),
            min_required_ticks=int(min_required_ticks if min_required_ticks is not None else tick_count),
            scenario_seed=int(seed),
        )
        episodes.append(_attention_episode_summary(episode_id=episode_id, seed=int(seed), result=attention))
    predictions = _prediction_rows(p1i3)
    attention_aggregate = _aggregate_attention(episodes)
    failure_notes = _failure_notes(p1i3=p1i3, episodes=episodes)
    pass_conditions = {
        "p1i3_prediction_baseline_passed": bool(p1i3.get("passed", False)),
        "at_least_two_attention_episodes": len(episodes) >= 2,
        "all_attention_episodes_passed": all(row["passed"] for row in episodes),
        "all_episodes_meet_tick_count": all(int(row["tick_count"]) >= int(min_required_ticks if min_required_ticks is not None else tick_count) for row in episodes),
        "attention_read_only_boundary": all(row["cognition_feedback"] == "none" for row in episodes),
        "stable_vs_anomaly_attention_visible": all(row["stable_side_gaze_rate"] <= row["max_anomaly_side_gaze_rate"] for row in episodes),
        "prediction_error_drops": all(row["final_error"] < row["initial_error"] for row in predictions),
        "cstar_above_top1": all(row["final_correct_virtual"] > row["final_top1_correct_virtual"] for row in predictions),
        "failure_or_boundary_notes_present": bool(failure_notes),
    }
    result = {
        "schema_id": "longrun1_evidence_dashboard/v1",
        "cognition_feedback": "none",
        "humanlike_testing": {
            "tick_seconds": 0.1,
            "judgement": "longer_episode_trends_not_single_tick_reflex",
        },
        "seed_semantics": "scenario_seed_changes_external_world_disturbance_only_not_internal_cognition_hint",
        "prediction_baseline": {
            "schema_id": str(p1i3.get("schema_id", "") or ""),
            "passed": bool(p1i3.get("passed", False)),
            "output_paths": dict(p1i3.get("output_paths", {}) or {}),
            "trends": predictions,
            "structured_learning_coverage": dict(((p1i3.get("unified_metrics", {}) or {}).get("structured_learning_coverage", {}) or {})),
        },
        "attention_episodes": episodes,
        "attention_aggregate": attention_aggregate,
        "failure_notes": failure_notes,
        "boundary_notes": [
            "LongRun-1 is a read-only dashboard, not a new AP cognition module.",
            "P1-I-3 is currently a deterministic prediction baseline; multi-seed evidence is applied to external continuous attention scenes.",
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
        "json": root / "longrun1_evidence_dashboard_latest.json",
        "html": root / "APV21_LongRun1_evidence_dashboard.html",
        "markdown": root / "APV21_LongRun1_evidence_dashboard.md",
        "prediction_chart": root / "longrun1_prediction_error_by_episode.svg",
        "attention_chart": root / "longrun1_attention_by_seed.svg",
        "summary_png": root / "APV21_LongRun1_summary.png",
    }
    files["prediction_chart"].write_text(_prediction_svg(predictions), encoding="utf-8")
    files["attention_chart"].write_text(_attention_svg(episodes), encoding="utf-8")
    files["markdown"].write_text(_markdown_report(result), encoding="utf-8")
    files["html"].write_text(_html_report(result), encoding="utf-8")
    _summary_png(result, files["summary_png"])
    result["output_paths"] = {key: str(value) for key, value in files.items()}
    files["json"].write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_longrun1_evidence_dashboard(), ensure_ascii=False, indent=2))
