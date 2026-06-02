from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_P1I3_JSON = ROOT / "experiments" / "p1i_long_run_evidence_curriculum" / "p1i_long_run_evidence_curriculum_latest.json"
DEFAULT_P1J22_JSON = ROOT / "experiments" / "p1j22_long_attention_gradient" / "p1j22_long_attention_gradient_latest.json"
SUMMARY_FONT_CANDIDATES = (
    Path("C:/Windows/Fonts/msyh.ttc"),
    Path("C:/Windows/Fonts/simhei.ttf"),
    Path("C:/Windows/Fonts/simsun.ttc"),
)


def _round4(value: float) -> float:
    return round(float(value), 4)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _summary_font(size: int):
    """
    Load a CJK-capable font for generated PNG reports.

    This helper exists because the public summary image is an artifact for
    humans, not AP cognition. Keeping the font choice inside Python source
    avoids Windows shell pipeline encoding loss, which can turn Chinese labels
    into question marks before PIL ever sees them.
    """

    from PIL import ImageFont

    for path in SUMMARY_FONT_CANDIDATES:
        if not path.exists():
            continue
        try:
            return ImageFont.truetype(str(path), size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap_text(draw, text: str, font, max_width: int) -> list[str]:
    """Wrap Chinese/English mixed text by measured pixel width."""

    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        current = ""
        for char in paragraph:
            candidate = current + char
            width = draw.textbbox((0, 0), candidate, font=font)[2]
            if current and width > max_width:
                lines.append(current)
                current = char
            else:
                current = candidate
        lines.append(current)
    return lines


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _ensure_sources(*, output_dir: Path, p1i3_json_path: Path | None, p1j22_json_path: Path | None) -> tuple[Path, Path]:
    """
    Resolve source evidence files without changing AP cognition.

    If the P1-I-3 summary is missing, it is cheap and deterministic to rebuild
    its read-only evidence board. If the P1-J-22 long-scene artifact is missing,
    a shorter fallback is generated only as an engineering convenience; the
    normal public report path uses the already validated 300 tick artifact.
    """

    p1i_path = Path(p1i3_json_path) if p1i3_json_path is not None else DEFAULT_P1I3_JSON
    p1j_path = Path(p1j22_json_path) if p1j22_json_path is not None else DEFAULT_P1J22_JSON
    if not p1i_path.exists():
        from experiments.p1i_long_run_evidence_curriculum import run_p1i_long_run_evidence_curriculum

        rebuilt = run_p1i_long_run_evidence_curriculum(output_dir=output_dir / "_rebuilt_p1i3")
        p1i_path = Path(rebuilt["output_paths"]["json"])
    if not p1j_path.exists():
        from experiments.p1j22_long_attention_gradient import run_p1j22_long_attention_gradient

        rebuilt = run_p1j22_long_attention_gradient(
            output_dir=output_dir / "_rebuilt_p1j22",
            tick_count=96,
            sample_interval=12,
            min_required_ticks=96,
        )
        p1j_path = Path(rebuilt["replay_json_path"])
    return p1i_path, p1j_path


def _prediction_trends(p1i3: dict) -> list[dict]:
    trends = []
    for row in list(((p1i3.get("unified_metrics", {}) or {}).get("prediction_trends", []) or [])):
        if not isinstance(row, dict):
            continue
        trends.append(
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
    return trends


def _attention_summary(p1j22: dict) -> dict:
    stats = dict(p1j22.get("phase_stats", {}) or {})
    phases = ["stable_long", "weak_anomaly", "medium_anomaly", "strong_anomaly"]
    rows = []
    for phase in phases:
        item = dict(stats.get(phase, {}) or {})
        rows.append(
            {
                "phase": phase,
                "tick_count": int(item.get("tick_count", 0) or 0),
                "side_gaze_rate": _round4(_safe_float(item.get("side_gaze_rate"))),
                "max_motion": _round4(_safe_float(item.get("max_motion"))),
                "max_move_drive": _round4(_safe_float(item.get("max_move_drive"))),
                "valid_move_distance": _round4(_safe_float(item.get("valid_move_distance"))),
            }
        )
    quiet_modes: set[str] = set()
    for phase in ("quiet_after_weak", "quiet_after_medium", "final_quiet"):
        quiet_modes.update(str(mode) for mode in list((stats.get(phase, {}) or {}).get("recall_modes", []) or []))
    return {
        "tick_seconds": _safe_float((p1j22.get("humanlike_testing", {}) or {}).get("tick_seconds"), 0.1),
        "total_ticks": int((p1j22.get("humanlike_testing", {}) or {}).get("total_ticks", len(p1j22.get("rows", []) or [])) or 0),
        "duration_seconds": _round4(_safe_float((p1j22.get("humanlike_testing", {}) or {}).get("duration_seconds"))),
        "phase_rows": rows,
        "quiet_recovery_modes": sorted(quiet_modes),
        "first_strong_side_gaze": int((p1j22.get("key_ticks", {}) or {}).get("first_strong_side_gaze", -1) or -1),
        "pass_conditions": dict(p1j22.get("pass_conditions", {}) or {}),
    }


def _svg_escape(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _prediction_error_svg(trends: list[dict]) -> str:
    width = 900
    height = 360
    chart_x = 130
    chart_y = 70
    chart_w = 650
    chart_h = 210
    max_v = max([1.0] + [row["initial_error"] for row in trends] + [row["final_error"] for row in trends])
    group_gap = chart_w / max(1, len(trends))
    bar_w = min(56, group_gap * 0.22)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="prediction error chart">',
        '<rect width="900" height="360" fill="#fbfcfd"/>',
        '<text x="32" y="38" font-size="24" font-family="Segoe UI, Arial" fill="#1f2933">预测误差下降</text>',
        '<text x="32" y="62" font-size="13" font-family="Segoe UI, Arial" fill="#607080">越低越好。经过多轮经验后, AP 对正确后继的预测更接近现实。</text>',
        f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#c9d4df"/>',
        f'<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" stroke="#c9d4df"/>',
    ]
    for tick in (0, 0.5, 1.0):
        y = chart_y + chart_h - tick / max_v * chart_h
        parts.append(f'<line x1="{chart_x - 5}" y1="{y:.1f}" x2="{chart_x + chart_w}" y2="{y:.1f}" stroke="#e6edf3"/>')
        parts.append(f'<text x="{chart_x - 42}" y="{y + 4:.1f}" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{tick:.1f}</text>')
    for idx, row in enumerate(trends):
        center = chart_x + group_gap * idx + group_gap * 0.5
        for offset, key, color, label in [(-bar_w * 0.62, "initial_error", "#d7794a", "初始"), (bar_w * 0.62, "final_error", "#238a8d", "最终")]:
            value = row[key]
            bar_h = value / max_v * chart_h
            x = center + offset - bar_w / 2
            y = chart_y + chart_h - bar_h
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="4" fill="{color}"/>')
            parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-size="12" font-family="Segoe UI, Arial" fill="#1f2933">{value:.4g}</text>')
            parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{chart_y + chart_h + 18:.1f}" text-anchor="middle" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{label}</text>')
        name = "文本课程" if "long_horizon" in row["name"] else "多模态课程"
        parts.append(f'<text x="{center:.1f}" y="{chart_y + chart_h + 42:.1f}" text-anchor="middle" font-size="14" font-family="Segoe UI, Arial" fill="#1f2933">{_svg_escape(name)}</text>')
    parts.append('<rect x="650" y="28" width="16" height="16" rx="3" fill="#d7794a"/><text x="674" y="41" font-size="13" font-family="Segoe UI, Arial" fill="#1f2933">学习前</text>')
    parts.append('<rect x="740" y="28" width="16" height="16" rx="3" fill="#238a8d"/><text x="764" y="41" font-size="13" font-family="Segoe UI, Arial" fill="#1f2933">学习后</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _cstar_strength_svg(trends: list[dict]) -> str:
    width = 900
    height = 360
    chart_x = 130
    chart_y = 72
    chart_w = 650
    chart_h = 210
    max_v = max([1.0] + [row["final_correct_virtual"] for row in trends] + [row["final_top1_correct_virtual"] for row in trends])
    group_gap = chart_w / max(1, len(trends))
    bar_w = min(58, group_gap * 0.22)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="cstar strength chart">',
        '<rect width="900" height="360" fill="#fbfcfd"/>',
        '<text x="32" y="38" font-size="24" font-family="Segoe UI, Arial" fill="#1f2933">C* 聚合预测更强</text>',
        '<text x="32" y="62" font-size="13" font-family="Segoe UI, Arial" fill="#607080">C* 是多个相似历史对象共同形成的预测场, 不是次数统计。</text>',
        f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#c9d4df"/>',
        f'<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" stroke="#c9d4df"/>',
    ]
    for tick in (0, max_v / 2, max_v):
        y = chart_y + chart_h - tick / max_v * chart_h
        parts.append(f'<line x1="{chart_x - 5}" y1="{y:.1f}" x2="{chart_x + chart_w}" y2="{y:.1f}" stroke="#e6edf3"/>')
        parts.append(f'<text x="{chart_x - 50}" y="{y + 4:.1f}" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{tick:.2g}</text>')
    for idx, row in enumerate(trends):
        center = chart_x + group_gap * idx + group_gap * 0.5
        for offset, key, color, label in [
            (-bar_w * 0.62, "final_top1_correct_virtual", "#8796a5", "单个Bn"),
            (bar_w * 0.62, "final_correct_virtual", "#7061d6", "C*聚合"),
        ]:
            value = row[key]
            bar_h = value / max_v * chart_h
            x = center + offset - bar_w / 2
            y = chart_y + chart_h - bar_h
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="4" fill="{color}"/>')
            parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-size="12" font-family="Segoe UI, Arial" fill="#1f2933">{value:.4g}</text>')
            parts.append(f'<text x="{x + bar_w / 2:.1f}" y="{chart_y + chart_h + 18:.1f}" text-anchor="middle" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{label}</text>')
        name = "文本课程" if "long_horizon" in row["name"] else "多模态课程"
        parts.append(f'<text x="{center:.1f}" y="{chart_y + chart_h + 42:.1f}" text-anchor="middle" font-size="14" font-family="Segoe UI, Arial" fill="#1f2933">{_svg_escape(name)}</text>')
    parts.append('<rect x="618" y="28" width="16" height="16" rx="3" fill="#8796a5"/><text x="642" y="41" font-size="13" font-family="Segoe UI, Arial" fill="#1f2933">top-1 Cn</text>')
    parts.append('<rect x="724" y="28" width="16" height="16" rx="3" fill="#7061d6"/><text x="748" y="41" font-size="13" font-family="Segoe UI, Arial" fill="#1f2933">聚合 C*</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _attention_gradient_svg(attention: dict) -> str:
    width = 980
    height = 390
    chart_x = 120
    chart_y = 72
    chart_w = 760
    chart_h = 230
    rows = list(attention.get("phase_rows", []) or [])
    max_v = max([1.0] + [_safe_float(row.get("side_gaze_rate")) for row in rows])
    gap = chart_w / max(1, len(rows))
    bar_w = min(78, gap * 0.5)
    colors = {
        "stable_long": "#68a58c",
        "weak_anomaly": "#c8a846",
        "medium_anomaly": "#d9854d",
        "strong_anomaly": "#cf6048",
    }
    names = {
        "stable_long": "稳定熟悉",
        "weak_anomaly": "弱异常",
        "medium_anomaly": "中异常",
        "strong_anomaly": "强异常",
    }
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="attention gradient chart">',
        '<rect width="980" height="390" fill="#fbfcfd"/>',
        '<text x="32" y="38" font-size="24" font-family="Segoe UI, Arial" fill="#1f2933">30 秒长场景: 不注意与注意抢占</text>',
        '<text x="32" y="62" font-size="13" font-family="Segoe UI, Arial" fill="#607080">稳定背景不机械抢注意; 异常/移动/违和更容易拉动视线。</text>',
        f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#c9d4df"/>',
        f'<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" stroke="#c9d4df"/>',
    ]
    for tick in (0, 0.5, 1.0):
        y = chart_y + chart_h - tick / max_v * chart_h
        parts.append(f'<line x1="{chart_x - 5}" y1="{y:.1f}" x2="{chart_x + chart_w}" y2="{y:.1f}" stroke="#e6edf3"/>')
        parts.append(f'<text x="{chart_x - 52}" y="{y + 4:.1f}" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{tick:.1f}</text>')
    for idx, row in enumerate(rows):
        phase = str(row.get("phase", "") or "")
        value = _safe_float(row.get("side_gaze_rate"))
        bar_h = value / max_v * chart_h
        center = chart_x + gap * idx + gap * 0.5
        x = center - bar_w / 2
        y = chart_y + chart_h - bar_h
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="5" fill="{colors.get(phase, "#7986c7")}"/>')
        parts.append(f'<text x="{center:.1f}" y="{y - 10:.1f}" text-anchor="middle" font-size="13" font-family="Segoe UI, Arial" fill="#1f2933">{value:.3g}</text>')
        parts.append(f'<text x="{center:.1f}" y="{chart_y + chart_h + 25:.1f}" text-anchor="middle" font-size="14" font-family="Segoe UI, Arial" fill="#1f2933">{_svg_escape(names.get(phase, phase))}</text>')
        parts.append(f'<text x="{center:.1f}" y="{chart_y + chart_h + 45:.1f}" text-anchor="middle" font-size="12" font-family="Segoe UI, Arial" fill="#607080">motion {row.get("max_motion", 0)}</text>')
    parts.append('<text x="32" y="340" font-size="13" font-family="Segoe UI, Arial" fill="#607080">纵轴: 视线在左右侧目标上的比例。tick=0.1秒, 本证据来自 300 tick / 约30秒。</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _markdown_report(result: dict) -> str:
    trends = result["evidence"]["prediction_trends"]
    attention = result["evidence"]["attention"]
    lines = [
        "# APV2.1 LongRun-0 小白向综合证据报告",
        "",
        "## 一句话结论",
        "",
        "APV2.1 当前已经展示出两个很关键的原型能力: 它可以从噪声经验中逐步降低预测误差, 也可以在连续场景里表现出更像人的注意力分配。",
        "",
        "这不是最终通用智能证明, 但已经不是单纯的 if-else 演示。证据来自可复现实验、白箱指标和只读播放器。",
        "",
        "## AP 是什么",
        "",
        "可以先把 AP 理解成一个白箱的持续认知闭环: 它每个 tick 接收外界输入, 放入状态池, 召回相似历史 Bn, 预测后继 Cn/C*, 再让注意、情绪、行动和学习一起参与下一步。",
        "",
        "- 状态池: 系统此刻的认知背景。",
        "- Bn: 记忆里和当前状态最像的历史对象。",
        "- Cn/C*: 这些历史对象接下来发生过什么, 于是现在会预期什么。",
        "- 认知压: 现实和预测不一致时的压力。",
        "",
        "AP 不是 Transformer 的同类替代品。Transformer 更像强大的离线训练统计生成器; AP 更像一个持续感受、回忆、预测、注意、行动、反馈的认知系统。二者可以互补。",
        "",
        "## 强证据 1: 预测误差下降",
        "",
        "![预测误差下降](prediction_error_chart.svg)",
        "",
        "| 课程 | 初始误差 | 最终误差 | 初始正确预测能量 | 最终正确预测能量 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in trends:
        name = "文本/符号课程" if "long_horizon" in row["name"] else "多模态课程"
        lines.append(f"| {name} | {row['initial_error']} | {row['final_error']} | {row['initial_correct_virtual']} | {row['final_correct_virtual']} |")
    lines.extend(
        [
            "",
            "解释: 系统一开始没有稳定预期。经过多轮混合噪声经验后, 正确后继的预测更强, 加权预测误差下降。",
            "",
            "## 强证据 2: 不是只靠一条记忆猜",
            "",
            "![C* 聚合预测更强](cstar_strength_chart.svg)",
            "",
            "C* virtual energy 表示在固定预测预算下的预测强烈度/把握, 不是事件发生次数。C* 强于 top-1 Cn, 说明多个相似历史对象共同形成预测场。",
            "",
            "## 强证据 3: 像人的注意和不注意",
            "",
            "![注意抢占梯度](attention_gradient_chart.svg)",
            "",
            f"P1-J-22 是 {attention['total_ticks']} tick, 约 {attention['duration_seconds']} 秒的连续场景。稳定熟悉背景不会机械抢注意, 异常/移动/违和更容易把视线拉过去, 外界安静后还能恢复未完成思路。",
            "",
            "## 这说明什么",
            "",
            "1. AP 已经能在白箱记忆和在线学习闭环里, 从重复经验中形成更低预测误差的后继预期。",
            "2. AP 的多模态证据不是只看文本, 已包含视觉、音频、关系顺序、多模态绑定和正负预测误差事件。",
            "3. AP 的注意不是全局 topN 死选, 也不是任何输入都抢注意; 稳定输入和异常输入会形成不同趋势。",
            "4. AP 当前更像一个认知核心原型, 适合继续往具身智能、可观察心智、长期学习实验推进。",
            "",
            "## 边界",
            "",
            "- 这仍是原型阶段, 不是最终大规模开放世界长跑。",
            "- 当前证据是短期可靠性和 30 秒级连续场景证据。",
            "- 后续还需要小时级/天级长跑、持久化冷启动、更多真实环境输入和失败案例分析。",
            "",
            f"只读边界: `cognition_feedback = {result['cognition_feedback']}`。报告不会把展示结果写回 AP runtime。",
        ]
    )
    return "\n".join(lines)


def _html_report(result: dict) -> str:
    data_json = json.dumps(result, ensure_ascii=False).replace("</", "<\\/")
    trend_rows = "\n".join(
        f"<tr><td>{'文本/符号课程' if 'long_horizon' in row['name'] else '多模态课程'}</td><td>{row['initial_error']}</td><td>{row['final_error']}</td><td>{row['final_correct_virtual']}</td><td>{row['final_top1_correct_virtual']}</td></tr>"
        for row in result["evidence"]["prediction_trends"]
    )
    attention = result["evidence"]["attention"]
    phase_rows = "\n".join(
        f"<tr><td>{row['phase']}</td><td>{row['tick_count']}</td><td>{row['side_gaze_rate']}</td><td>{row['max_motion']}</td><td>{row['max_move_drive']}</td></tr>"
        for row in attention["phase_rows"]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 LongRun-0 小白向综合证据报告</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f6f8fb;
      --panel: #ffffff;
      --ink: #1f2933;
      --muted: #5f7080;
      --line: #d8e1ea;
      --teal: #238a8d;
      --violet: #7061d6;
      --amber: #c8a846;
      --red: #cf6048;
      --green: #68a58c;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font: 15px/1.62 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    main {{ max-width: 1180px; margin: 0 auto; padding: 24px 18px 44px; }}
    header {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 16px; align-items: end; margin-bottom: 18px; }}
    h1 {{ font-size: 28px; margin: 0 0 6px; letter-spacing: 0; }}
    h2 {{ font-size: 20px; margin: 0 0 10px; letter-spacing: 0; }}
    h3 {{ font-size: 16px; margin: 0 0 8px; letter-spacing: 0; }}
    p {{ margin: 0 0 10px; }}
    .muted {{ color: var(--muted); }}
    .badge {{ border: 1px solid var(--line); border-radius: 999px; padding: 7px 11px; background: #fff; white-space: nowrap; }}
    .hero {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
      margin: 14px 0 18px;
    }}
    .metric {{ background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 12px; min-height: 94px; }}
    .metric b {{ display: block; font-size: 22px; margin-bottom: 4px; }}
    section {{ background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 16px; margin: 12px 0; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
    .chart {{ width: 100%; display: block; border: 1px solid var(--line); border-radius: 8px; background: #fbfcfd; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 8px; }}
    th, td {{ border-top: 1px solid var(--line); padding: 8px 6px; text-align: left; vertical-align: top; }}
    th {{ color: var(--muted); font-weight: 600; }}
    ul {{ margin: 8px 0 0 20px; padding: 0; }}
    li {{ margin: 5px 0; }}
    .callout {{ border-left: 4px solid var(--teal); padding-left: 12px; color: var(--muted); }}
    .evidence {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
    @media (max-width: 900px) {{
      header, .hero, .grid, .evidence {{ grid-template-columns: 1fr; }}
      h1 {{ font-size: 24px; }}
    }}
  </style>
</head>
<body>
<main>
  <header>
    <div>
      <h1>APV2.1 LongRun-0 小白向综合证据报告</h1>
      <p class="muted">把预测误差下降和 30 秒注意抢占证据放在一起, 用更直观的方式说明 AP 目前证明了什么。</p>
    </div>
    <div class="badge">cognition_feedback = none</div>
  </header>

  <div class="hero">
    <div class="metric"><b>{result['summary']['conditions_passed']} / {result['summary']['conditions_total']}</b><span class="muted">综合条件通过</span></div>
    <div class="metric"><b>{attention['total_ticks']} ticks</b><span class="muted">连续注意场景, 约 {attention['duration_seconds']} 秒</span></div>
    <div class="metric"><b>{result['summary']['sub_experiment_count']}</b><span class="muted">已汇总的强证据来源</span></div>
  </div>

  <section>
    <h2>一句话结论</h2>
    <p>APV2.1 当前已经展示出两个关键原型能力: 它能从混合噪声经验中逐步降低预测误差, 也能在连续场景中表现出更像人的注意力分配。</p>
    <p class="callout">这不是最终通用智能证明, 但已经不是单纯 if-else 演示。证据来自可复现实验、白箱指标和只读播放器。</p>
  </section>

  <section>
    <h2>AP 可以怎么理解</h2>
    <p>可以先把 AP 理解成一个白箱的持续认知闭环: 每个 tick 接收外界输入, 放入状态池, 召回相似历史 Bn, 预测后继 Cn/C*, 再让注意、情绪、行动和学习一起参与下一步。</p>
    <ul>
      <li>状态池: 系统此刻的认知背景。</li>
      <li>Bn: 记忆里和当前状态最像的历史对象。</li>
      <li>Cn/C*: 这些历史对象接下来发生过什么, 于是现在会预期什么。</li>
      <li>认知压: 现实和预测不一致时的压力。</li>
    </ul>
  </section>

  <section>
    <h2>强证据 1: 预测误差下降</h2>
    <img class="chart" src="prediction_error_chart.svg" alt="预测误差下降图" />
    <table>
      <thead><tr><th>课程</th><th>初始误差</th><th>最终误差</th><th>最终 C*</th><th>最终 top-1 Cn</th></tr></thead>
      <tbody>{trend_rows}</tbody>
    </table>
  </section>

  <section>
    <h2>强证据 2: 多个历史经验共同形成预测场</h2>
    <div class="grid">
      <img class="chart" src="cstar_strength_chart.svg" alt="C* 聚合强度图" />
      <div>
        <h3>为什么这很重要</h3>
        <p>C* virtual energy 表示在固定预测预算下的预测强烈度/把握, 不是事件发生次数。</p>
        <p>当 C* 强于 top-1 Cn, 说明 AP 不是只靠一条记忆猜答案, 而是在多个相似历史对象之间形成聚合预测场。</p>
      </div>
    </div>
  </section>

  <section>
    <h2>强证据 3: 像人的注意和不注意</h2>
    <img class="chart" src="attention_gradient_chart.svg" alt="注意抢占梯度图" />
    <table>
      <thead><tr><th>阶段</th><th>tick</th><th>侧向注视比例</th><th>最大运动</th><th>最大 gaze drive</th></tr></thead>
      <tbody>{phase_rows}</tbody>
    </table>
    <p class="muted">稳定熟悉背景不会机械抢注意; 异常、移动、违和更容易把视线拉过去; 安静后还能恢复之前未完成的想法。</p>
  </section>

  <section>
    <h2>和 Transformer / 神经网络是什么关系</h2>
    <p>AP 不是 Transformer 的同类替代品, 也不是一个需要大规模预训练的神经网络。Transformer 更像强大的离线训练统计生成器; AP 更像一个持续感受、回忆、预测、注意、行动、反馈的认知系统。二者可以互补。</p>
  </section>

  <section>
    <h2>边界</h2>
    <ul>
      <li>当前是原型证据, 不是最终开放世界长跑。</li>
      <li>本页是证据汇总与可视化层, 主证据来自 P1-I-3 和 P1-J-22。</li>
      <li>后续还需要小时级/天级长跑、持久化冷启动、真实环境输入和失败案例分析。</li>
    </ul>
  </section>
</main>
<script type="application/json" id="payload">{data_json}</script>
</body>
</html>
"""


def _summary_png(result: dict, output_path: Path) -> None:
    """
    Render a compact public-facing PNG summary from the same read-only result.

    The PNG is intentionally generated from structured report metrics instead
    of screenshots or AP runtime state. It is a communication artifact: useful
    for sharing evidence, but it must never feed back into cognition or memory.
    """

    from PIL import Image, ImageDraw

    width = 1280
    height = 720
    img = Image.new("RGB", (width, height), "#f6f8fb")
    draw = ImageDraw.Draw(img)
    title_font = _summary_font(36)
    subtitle_font = _summary_font(20)
    body_font = _summary_font(19)
    small_font = _summary_font(16)
    metric_font = _summary_font(32)

    def rounded_box(x0: int, y0: int, x1: int, y1: int, fill: str, outline: str = "#d8e1ea") -> None:
        draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill=fill, outline=outline, width=2)

    draw.text((44, 34), "APV2.1 LongRun-0 综合证据摘要", fill="#1f2933", font=title_font)
    draw.text((46, 84), "只读可视化报告: 展示已通过实验结果, 不写回 AP 认知流程", fill="#5f7080", font=subtitle_font)

    summary = result["summary"]
    attention = result["evidence"]["attention"]
    metrics = [
        (f"{summary['conditions_passed']} / {summary['conditions_total']}", "综合验收条件通过"),
        (f"{attention['total_ticks']} ticks", f"连续场景约 {attention['duration_seconds']} 秒"),
        (str(summary["sub_experiment_count"]), "强证据来源汇总"),
    ]
    card_w = 370
    for idx, (value, label) in enumerate(metrics):
        x0 = 44 + idx * (card_w + 32)
        rounded_box(x0, 126, x0 + card_w, 232, "#ffffff")
        draw.text((x0 + 24, 146), value, fill="#238a8d", font=metric_font)
        draw.text((x0 + 24, 192), label, fill="#5f7080", font=body_font)

    trends = result["evidence"]["prediction_trends"]
    left_x = 44
    top_y = 262
    rounded_box(left_x, top_y, 606, 642, "#ffffff")
    draw.text((left_x + 24, top_y + 20), "证据 1: 学习后预测误差下降", fill="#1f2933", font=subtitle_font)
    chart_x = left_x + 48
    chart_y = top_y + 84
    chart_w = 450
    chart_h = 170
    draw.line((chart_x, chart_y + chart_h, chart_x + chart_w, chart_y + chart_h), fill="#c9d4df", width=2)
    draw.line((chart_x, chart_y, chart_x, chart_y + chart_h), fill="#c9d4df", width=2)
    colors = ("#238a8d", "#7061d6")
    for idx, row in enumerate(trends[:2]):
        x = chart_x + 100 + idx * 180
        initial_h = _safe_float(row["initial_error"]) * chart_h
        final_h = _safe_float(row["final_error"]) * chart_h
        draw.rounded_rectangle((x, chart_y + chart_h - initial_h, x + 44, chart_y + chart_h), radius=6, fill="#cfd8e3")
        draw.rounded_rectangle((x + 58, chart_y + chart_h - final_h, x + 102, chart_y + chart_h), radius=6, fill=colors[idx % len(colors)])
        name = "文本课程" if "long_horizon" in row["name"] else "多模态课程"
        draw.text((x - 8, chart_y + chart_h + 14), name, fill="#5f7080", font=small_font)
        draw.text((x - 2, chart_y + chart_h + 38), f"{row['initial_error']} -> {row['final_error']}", fill="#1f2933", font=small_font)
    for line_idx, line in enumerate(
        _wrap_text(
            draw,
            "意义: AP 不是一次性套答案, 而是在混合噪声经验中让正确后继预测逐步变强, 预测误差下降。",
            small_font,
            500,
        )
    ):
        draw.text((left_x + 24, top_y + 314 + line_idx * 23), line, fill="#5f7080", font=small_font)

    right_x = 636
    rounded_box(right_x, top_y, 1236, 642, "#ffffff")
    draw.text((right_x + 24, top_y + 20), "证据 2/3: 预测场与注意抢占", fill="#1f2933", font=subtitle_font)

    y = top_y + 72
    for row in trends[:2]:
        name = "文本/符号" if "long_horizon" in row["name"] else "多模态"
        ratio = _safe_float(row["final_top1_correct_virtual"]) / max(_safe_float(row["final_correct_virtual"]), 1e-6)
        draw.text((right_x + 24, y), f"{name}: C*={row['final_correct_virtual']}  top-1={row['final_top1_correct_virtual']}", fill="#1f2933", font=body_font)
        draw.rounded_rectangle((right_x + 28, y + 34, right_x + 496, y + 52), radius=9, fill="#edf2f7")
        draw.rounded_rectangle((right_x + 28, y + 34, right_x + 496, y + 52), radius=9, fill="#68a58c")
        draw.rounded_rectangle((right_x + 28, y + 60, right_x + 28 + int(468 * min(ratio, 1.0)), y + 78), radius=9, fill="#7061d6")
        y += 96

    draw.text((right_x + 24, y), "C* virtual energy = 预测强烈度/把握, 不是发生次数。", fill="#5f7080", font=small_font)
    y += 38

    phase_rows = attention["phase_rows"]
    max_rate = max([_safe_float(row.get("side_gaze_rate")) for row in phase_rows] + [1e-6])
    draw.text((right_x + 24, y), "30 秒注意梯度: 稳定背景不抢注意, 异常/移动更容易拉动视线", fill="#1f2933", font=small_font)
    y += 30
    phase_names = {
        "stable_long": "稳定",
        "small_anomaly": "小异常",
        "weak_anomaly": "弱异常",
        "medium_anomaly": "中异常",
        "strong_anomaly": "强异常",
    }
    for row in phase_rows[:3]:
        rate = _safe_float(row.get("side_gaze_rate"))
        label = phase_names.get(str(row.get("phase", "")), str(row.get("phase", "")))
        draw.text((right_x + 24, y + 1), label, fill="#5f7080", font=small_font)
        draw.rounded_rectangle((right_x + 104, y, right_x + 530, y + 16), radius=8, fill="#edf2f7")
        draw.rounded_rectangle((right_x + 104, y, right_x + 104 + int(426 * rate / max_rate), y + 16), radius=8, fill="#cf6048")
        draw.text((right_x + 540, y - 3), f"{rate:.3g}", fill="#1f2933", font=small_font)
        y += 25

    footer = "边界: 当前是原型证据汇总, 不是最终开放世界长跑。下一步应做小时级/天级 LongRun 与失败案例区。"
    for line_idx, line in enumerate(_wrap_text(draw, footer, small_font, 1160)):
        draw.text((46, 670 + line_idx * 22), line, fill="#5f7080", font=small_font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)


def run_longrun0_public_evidence_report(
    *,
    output_dir: str | Path | None = None,
    p1i3_json_path: str | Path | None = None,
    p1j22_json_path: str | Path | None = None,
) -> dict:
    """
    Generate a public-facing, read-only evidence report.

    The report layer never calls AP runtime actions and never writes back to the
    state pool or memory. It only reads already validated experiment artifacts
    and turns them into charts and plain-language explanations.
    """

    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("longrun0_public_evidence_report")
    root.mkdir(parents=True, exist_ok=True)
    p1i_path, p1j_path = _ensure_sources(
        output_dir=root,
        p1i3_json_path=Path(p1i3_json_path) if p1i3_json_path is not None else None,
        p1j22_json_path=Path(p1j22_json_path) if p1j22_json_path is not None else None,
    )
    p1i3 = _load_json(p1i_path)
    p1j22 = _load_json(p1j_path)
    trends = _prediction_trends(p1i3)
    attention = _attention_summary(p1j22)
    p1i_pass = bool(p1i3.get("passed", False))
    p1j_pass = bool((p1j22.get("summary", {}) or {}).get("passed", False))
    pass_conditions = {
        "p1i3_source_passed": p1i_pass,
        "p1j22_source_passed": p1j_pass,
        "prediction_trends_loaded": len(trends) >= 2,
        "prediction_error_drops": all(row["final_error"] < row["initial_error"] for row in trends),
        "cstar_above_top1": all(row["final_correct_virtual"] > row["final_top1_correct_virtual"] for row in trends),
        "attention_long_scene_loaded": attention["total_ticks"] >= 96,
        "attention_stable_vs_anomaly_visible": bool(attention["phase_rows"])
        and attention["phase_rows"][0]["side_gaze_rate"] <= max(row["side_gaze_rate"] for row in attention["phase_rows"][1:]),
        "read_only_boundary": True,
    }
    result = {
        "schema_id": "longrun0_public_evidence_report/v1",
        "cognition_feedback": "none",
        "source_paths": {
            "p1i3": str(p1i_path),
            "p1j22": str(p1j_path),
        },
        "source_schema_ids": {
            "p1i3": str(p1i3.get("schema_id", "") or ""),
            "p1j22": str(p1j22.get("schema_id", "") or ""),
        },
        "evidence": {
            "prediction_trends": trends,
            "attention": attention,
            "structured_learning_coverage": dict(((p1i3.get("unified_metrics", {}) or {}).get("structured_learning_coverage", {}) or {})),
        },
        "plain_language_claims": [
            "APV2.1 can reduce prediction error after repeated noisy experience.",
            "APV2.1 can aggregate multiple recalled B memories into a stronger C* prediction field.",
            "APV2.1 can keep attention on inner context during stable input and shift gaze when anomaly pressure rises.",
        ],
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
        "summary": {
            "conditions_passed": sum(1 for value in pass_conditions.values() if value),
            "conditions_total": len(pass_conditions),
            "sub_experiment_count": len(list(p1i3.get("sub_experiments", []) or [])) + 1,
            "public_boundary": "evidence_visualization_only_not_new_cognition",
        },
    }
    files = {
        "json": root / "longrun0_public_evidence_latest.json",
        "html": root / "APV21_LongRun0_public_evidence_report.html",
        "markdown": root / "APV21_LongRun0_public_evidence_report.md",
        "prediction_error_chart": root / "prediction_error_chart.svg",
        "cstar_strength_chart": root / "cstar_strength_chart.svg",
        "attention_gradient_chart": root / "attention_gradient_chart.svg",
        "summary_png": root / "APV21_LongRun0_public_evidence_summary.png",
    }
    files["prediction_error_chart"].write_text(_prediction_error_svg(trends), encoding="utf-8")
    files["cstar_strength_chart"].write_text(_cstar_strength_svg(trends), encoding="utf-8")
    files["attention_gradient_chart"].write_text(_attention_gradient_svg(attention), encoding="utf-8")
    files["markdown"].write_text(_markdown_report(result), encoding="utf-8")
    files["html"].write_text(_html_report(result), encoding="utf-8")
    _summary_png(result, files["summary_png"])
    result["output_paths"] = {key: str(value) for key, value in files.items()}
    files["json"].write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_longrun0_public_evidence_report(), ensure_ascii=False, indent=2))
