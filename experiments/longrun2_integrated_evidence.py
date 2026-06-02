from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable
from html import escape as _escape_html

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.longrun1_evidence_dashboard import run_longrun1_evidence_dashboard
from experiments.needle_action_tendency_closure import run_needle_action_tendency_closure_experiment
from experiments.p1j16_short_term_memory_window import run_p1j16_short_term_memory_window
from experiments.p1j18_continuous_interruption_recovery import run_p1j18_continuous_interruption_recovery
from experiments.runtime_spontaneous_commit_satisfaction import run_runtime_spontaneous_commit_satisfaction_experiment


def _round4(value: float) -> float:
    return round(float(value), 4)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _all_conditions_passed(payload: dict) -> bool:
    if "pass_conditions" in payload:
        return all(bool(value) for value in dict(payload.get("pass_conditions", {}) or {}).values())
    summary = dict(payload.get("summary", {}) or {})
    if "pass_conditions" in summary:
        return all(bool(value) for value in dict(summary.get("pass_conditions", {}) or {}).values())
    return bool(summary.get("passed", payload.get("passed", False)))


def _failed_conditions(payload: dict) -> list[str]:
    conditions = dict(payload.get("pass_conditions", {}) or {})
    if not conditions:
        conditions = dict((payload.get("summary", {}) or {}).get("pass_conditions", {}) or {})
    return [str(key) for key, value in conditions.items() if not bool(value)]


def _write_json(path: Path, payload: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _html_escape(value: Any) -> str:
    """Escape report text without changing the underlying evidence payload."""

    return _escape_html(str(value), quote=True)


def _svg_escape(value: Any) -> str:
    """Escape SVG text nodes; the SVG is a read-only evidence view, not cognition."""

    return _escape_html(str(value), quote=True)


def _capability(
    *,
    capability_id: str,
    title: str,
    plain_explanation: str,
    philosophy: str,
    proves: str,
    does_not_prove: str,
    passed: bool,
    metrics: dict,
    artifact_paths: dict | None = None,
    failed_conditions: list[str] | None = None,
) -> dict:
    return {
        "capability_id": capability_id,
        "title": title,
        "plain_explanation": plain_explanation,
        "philosophy": philosophy,
        "proves": proves,
        "does_not_prove": does_not_prove,
        "passed": bool(passed),
        "metrics": dict(metrics or {}),
        "artifact_paths": dict(artifact_paths or {}),
        "failed_conditions": list(failed_conditions or []),
    }


def _summarize_longrun1(payload: dict) -> dict:
    aggregate = dict(payload.get("attention_aggregate", {}) or {})
    return _capability(
        capability_id="prediction_and_attention",
        title="预测误差与注意分配",
        plain_explanation="AP 在多轮经验后预测误差下降; 在连续场景中, 熟悉稳定背景不抢注意, 异常输入更容易抢占视线。",
        philosophy="这对应 AP 的快系统预测场和注意竞争: 不是每个输入都必须立刻反应, 而是在状态池能量、认知压和行动反馈中形成趋势。",
        proves="当前短期长期混合证据中, AP 能形成更稳的后继预测, 并表现出拟人的注意/不注意梯度。",
        does_not_prove="不是最终开放世界通用智能证明, 也不是同一 runtime 的小时级连续生命体长跑。",
        passed=bool(payload.get("passed", False)),
        metrics={
            "conditions": f"{(payload.get('summary', {}) or {}).get('conditions_passed', 0)}/{(payload.get('summary', {}) or {}).get('conditions_total', 0)}",
            "attention_episode_count": int(aggregate.get("episode_count", 0) or 0),
            "total_ticks": int(aggregate.get("total_ticks", 0) or 0),
            "total_duration_seconds": _round4(_safe_float(aggregate.get("total_duration_seconds"))),
            "stable_side_gaze_rate_avg": _round4(_safe_float(aggregate.get("stable_side_gaze_rate_avg"))),
            "max_anomaly_side_gaze_rate_avg": _round4(_safe_float(aggregate.get("max_anomaly_side_gaze_rate_avg"))),
        },
        artifact_paths=dict(payload.get("output_paths", {}) or {}),
        failed_conditions=_failed_conditions(payload),
    )


def _summarize_p1j16(payload: dict, artifact_path: Path) -> dict:
    first = dict(payload.get("first_recall", {}) or {})
    cued = dict(payload.get("cued_recall", {}) or {})
    return _capability(
        capability_id="short_term_memory",
        title="短期记忆与回想",
        plain_explanation="AP 可以从近几 tick 的显著内容里回想一部分, 也能用线索把较早但相关的内容拉回来, 并且重复回想会有疲劳。",
        philosophy="短期记忆是近时残留和回想窗口, 与长期 Bn/Cn 记忆互补; 它不是全量历史回放, 也不是数据库缓存替代品。",
        proves="当前实现支持多模态短期窗口、无参数显著回想、线索偏置回想和疲劳抑制。",
        does_not_prove="不证明长期人生记忆已成熟, 也不证明任意复杂任务都能靠短期记忆解决。",
        passed=_all_conditions_passed(payload),
        metrics={
            "first_selected_items": len(list(first.get("selected_items", []) or [])),
            "first_candidate_count": int(first.get("candidate_count", 0) or 0),
            "cued_selected_events": len(list(cued.get("selected_events", []) or [])),
            "runtime_window_size": int((payload.get("runtime_short_term_memory", {}) or {}).get("window_size", 0) or 0),
        },
        artifact_paths={"json": str(artifact_path)},
        failed_conditions=_failed_conditions(payload),
    )


def _summarize_p1j18(payload: dict, artifact_path: Path) -> dict:
    summary = dict(payload.get("summary", {}) or {})
    return _capability(
        capability_id="interruption_recovery",
        title="打断后的回想与继续",
        plain_explanation="AP 在想 alpha 思路时被 alarm 打断; 安静下来后, 它能通过短期记忆和未完成偏置恢复 alpha。",
        philosophy="未完成思路不是硬任务队列, 而是软的、会衰减的工作记忆偏置。新任务结束后, 旧思路更容易重新进入注意。",
        proves="当前 runtime trace 和机制 probe 都显示打断、未完成标记、无参数恢复、情绪/任务感受参与。",
        does_not_prove="不证明任何复杂计划都能自动恢复, 也不是固定脚本强制继续。",
        passed=bool(summary.get("passed", False)),
        metrics={
            "first_runtime_recovery_tick": int(summary.get("first_runtime_recovery_tick", -1) or -1),
            "design_boundary": str(summary.get("design_boundary", "") or ""),
        },
        artifact_paths={"json": str(artifact_path)},
        failed_conditions=_failed_conditions(payload),
    )


def _summarize_needle(payload: dict, artifact_path: Path) -> dict:
    summary = dict(payload.get("summary", {}) or {})
    reset_masses = dict(payload.get("reset_masses", {}) or {})
    before = dict((payload.get("before_feedback", {}) or {}).get("avoid", {}) or {})
    after = dict((payload.get("after_feedback", {}) or {}).get("avoid", {}) or {})
    return _capability(
        capability_id="protective_action_tendency",
        title="压力/疼痛预测到躲避行动倾向",
        plain_explanation="看到针头后, AP 不只是识别针头, 还会形成疼/压力/躲避的预测场, 并把躲避行动节点转成更高 drive。",
        philosophy="行动 SA 是一等公民。历史后继中的 action::avoid 可以作为 C* 预测 payload 进入状态池, 再由通用 planner 转成行动倾向。",
        proves="当前证据显示 action SA 进入 C*, planner 产生 avoid/withdraw 候选, 成功反馈后 avoid drive 进一步提高。",
        does_not_prove="本轮是内部行动节点 drive 与反馈闭环证据, 不是真实外部执行。",
        passed=bool(summary.get("passed", False)),
        metrics={
            "pain_virtual": _round4(_safe_float(reset_masses.get("pain_virtual"))),
            "avoid_virtual": _round4(_safe_float(reset_masses.get("avoid_virtual"))),
            "avoid_drive_before": _round4(_safe_float(before.get("drive"))),
            "avoid_drive_after": _round4(_safe_float(after.get("drive"))),
        },
        artifact_paths={"json": str(artifact_path)},
        failed_conditions=_failed_conditions(payload),
    )


def _summarize_commit(payload: dict, artifact_path: Path) -> dict:
    summary = dict(payload.get("summary", {}) or {})
    return _capability(
        capability_id="draft_satisfaction_commit",
        title="草稿满意度与自主提交倾向",
        plain_explanation="AP 写完草稿后, commit 不是固定按钮, 而是一个行动候选。习惯、任务锚、后继偏置和风险都会改变它的 drive。",
        philosophy="发送/提交应是行动竞争的一部分: 满意度、习惯、期待结果、惩罚风险共同塑形行动倾向, 而不是外部任务接口硬命令。",
        proves="当前证据显示习惯会提高 commit drive, 强后继会让继续写更有竞争力, 风险会压低或要求审查 commit。",
        does_not_prove="本轮 commit 是内部草稿闭合证据, 不是真实发消息或 OS 外部执行。",
        passed=bool(summary.get("passed", False)),
        metrics={
            "baseline_commit_drive": _round4(_safe_float(summary.get("baseline_commit_drive"))),
            "habit_commit_drive": _round4(_safe_float(summary.get("habit_commit_drive"))),
            "continuation_insert_drive": _round4(_safe_float(summary.get("continuation_insert_drive"))),
            "continuation_commit_drive": _round4(_safe_float(summary.get("continuation_commit_drive"))),
            "risky_commit_drive": _round4(_safe_float(summary.get("risky_commit_drive"))),
        },
        artifact_paths={"json": str(artifact_path)},
        failed_conditions=_failed_conditions(payload),
    )


def _failure_notes(capabilities: list[dict]) -> list[str]:
    notes = []
    for row in capabilities:
        if row["passed"]:
            continue
        failed = ", ".join(row.get("failed_conditions", []) or ["unknown"])
        notes.append(f"{row['title']} 未通过: {failed}")
    if not notes:
        notes.append("本轮所有代表项均通过; 这只代表当前配置下的综合原型证据, 不是最终开放世界通用智能证明。")
    return notes


def _capability_map_svg(capabilities: list[dict]) -> str:
    width = 1100
    height = 520
    x0 = 70
    y0 = 92
    card_w = 185
    card_h = 230
    gap = 25
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="1100" height="520" fill="#fbfcfd"/>',
        '<text x="40" y="42" font-size="26" font-family="Segoe UI, Arial" fill="#1f2933">LongRun-2 综合拟人证据地图</text>',
        '<text x="40" y="68" font-size="14" font-family="Segoe UI, Arial" fill="#607080">从预测、注意、短期记忆、打断恢复到行动能动性, 均为只读证据聚合。</text>',
    ]
    for idx, row in enumerate(capabilities):
        x = x0 + idx * (card_w + gap)
        status = "#238a8d" if row["passed"] else "#cf6048"
        parts.append(f'<rect x="{x}" y="{y0}" width="{card_w}" height="{card_h}" rx="10" fill="#ffffff" stroke="#d8e1ea" stroke-width="2"/>')
        parts.append(f'<circle cx="{x + 28}" cy="{y0 + 30}" r="9" fill="{status}"/>')
        title = _svg_escape(row["title"])
        parts.append(f'<text x="{x + 46}" y="{y0 + 36}" font-size="14" font-family="Segoe UI, Arial" fill="#1f2933">{title}</text>')
        y = y0 + 68
        for line in _split_for_svg(str(row["plain_explanation"]), 11):
            parts.append(f'<text x="{x + 16}" y="{y}" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{_svg_escape(line)}</text>')
            y += 18
            if y > y0 + card_h - 22:
                break
        if idx < len(capabilities) - 1:
            x1 = x + card_w
            y1 = y0 + card_h / 2
            x2 = x + card_w + gap
            parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2 - 8}" y2="{y1}" stroke="#9fb1c1" stroke-width="2"/>')
            parts.append(f'<path d="M{x2 - 8},{y1 - 5} L{x2},{y1} L{x2 - 8},{y1 + 5}" fill="none" stroke="#9fb1c1" stroke-width="2"/>')
    parts.append('<text x="40" y="450" font-size="14" font-family="Segoe UI, Arial" fill="#607080">边界: 不是同一 runtime 的小时级连续生命体长跑; 不是最终开放世界通用智能证明。</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _split_for_svg(text: str, limit: int) -> list[str]:
    rows: list[str] = []
    current = ""
    for char in text:
        current += char
        if len(current) >= limit:
            rows.append(current)
            current = ""
    if current:
        rows.append(current)
    return rows


def _markdown_report(result: dict) -> str:
    rows = []
    for cap in result["capabilities"]:
        rows.append(f"| {cap['title']} | {'通过' if cap['passed'] else '未通过'} | {cap['proves']} | {cap['does_not_prove']} |")
    capability_rows = "\n".join(rows)
    sections = []
    for cap in result["capabilities"]:
        metric_text = json.dumps(cap["metrics"], ensure_ascii=False, indent=2)
        sections.append(
            f"""### {cap['title']}

小白解释: {cap['plain_explanation']}

哲学解释: {cap['philosophy']}

证明了什么: {cap['proves']}

不证明什么: {cap['does_not_prove']}

```json
{metric_text}
```
"""
        )
    failures = "\n".join(f"- {note}" for note in result["failure_notes"])
    return f"""# APV2.1 LongRun-2 综合拟人证据仪表盘

## 一句话结论

LongRun-2 把 APV2.1 当前最关键的拟人证据串成了一张综合地图: 它能学习预测, 能分配注意, 能回想短期内容, 能在打断后恢复未完成思路, 也能把压力/满意度/奖惩经验转成行动倾向。

这不是同一 runtime 的小时级连续生命体长跑, 也不是最终开放世界通用智能证明。它是当前版本的综合原型证据仪表盘。

## 给小白的 AP 解释

AP 可以先理解成一个白箱持续认知闭环: 每个 tick 接收外界输入, 放入状态池, 召回相似历史 Bn, 形成后继预测 Cn/C*, 再让注意、感受、情绪、行动和学习一起影响下一步。

C* virtual energy = 预测强烈度/把握, 不是发生次数。

## 只读边界

`cognition_feedback = {result['cognition_feedback']}`

本报告只读取实验产物, 不写回 AP runtime、状态池、记忆、行动器或学习层。

## 能力地图

![综合拟人证据地图](longrun2_capability_map.svg)

| 能力 | 结果 | 证明了什么 | 不证明什么 |
| --- | --- | --- | --- |
{capability_rows}

## 分模块解释

{chr(10).join(sections)}

## 失败/边界区

{failures}

## 重要边界

- 本轮行动证据是内部行动节点 drive 和安全门/反馈闭环证据, 不是真实外部执行。
- 短期记忆是近几 tick 的显著残留/回想窗口, 与长期 Bn/Cn 记忆互补。
- LongRun-2 是综合证据仪表盘, 不是同一 runtime 的小时级连续生命体长跑。
"""


def _html_report(result: dict) -> str:
    data_json = json.dumps(result, ensure_ascii=False).replace("</", "<\\/")
    cap_cards = "\n".join(
        f"""
        <article class="cap">
          <div class="status {'ok' if cap['passed'] else 'bad'}">{'通过' if cap['passed'] else '未通过'}</div>
          <h3>{_html_escape(cap['title'])}</h3>
          <p><b>小白解释</b>: {_html_escape(cap['plain_explanation'])}</p>
          <p><b>哲学解释</b>: {_html_escape(cap['philosophy'])}</p>
          <p><b>证明了什么</b>: {_html_escape(cap['proves'])}</p>
          <p><b>不证明什么</b>: {_html_escape(cap['does_not_prove'])}</p>
        </article>
        """
        for cap in result["capabilities"]
    )
    failures = "\n".join(f"<li>{_html_escape(note)}</li>" for note in result["failure_notes"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 LongRun-2 综合拟人证据仪表盘</title>
  <style>
    body {{ margin:0; background:#f6f8fb; color:#1f2933; font:15px/1.62 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
    main {{ max-width:1200px; margin:0 auto; padding:24px 18px 44px; }}
    h1 {{ margin:0 0 6px; font-size:29px; }}
    h2 {{ margin:0 0 10px; font-size:20px; }}
    h3 {{ margin:0 0 8px; font-size:17px; }}
    p {{ margin:0 0 10px; }}
    section,.cap,.metric {{ background:#fff; border:1px solid #d8e1ea; border-radius:8px; padding:16px; }}
    section {{ margin:12px 0; }}
    .muted {{ color:#607080; }}
    .hero {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin:16px 0; }}
    .metric b {{ display:block; font-size:24px; color:#238a8d; }}
    .caps {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; }}
    .status {{ display:inline-block; border-radius:999px; padding:3px 9px; font-size:12px; color:#fff; margin-bottom:8px; }}
    .ok {{ background:#238a8d; }}
    .bad {{ background:#cf6048; }}
    img {{ width:100%; border:1px solid #d8e1ea; border-radius:8px; background:#fbfcfd; }}
    @media (max-width:900px) {{ .hero,.caps {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<main>
  <h1>APV2.1 LongRun-2 综合拟人证据仪表盘</h1>
  <p class="muted">预测、注意、短期记忆、打断恢复、行动能动性。cognition_feedback = none。</p>
  <div class="hero">
    <div class="metric"><b>{result['summary']['conditions_passed']} / {result['summary']['conditions_total']}</b><span>验收条件</span></div>
    <div class="metric"><b>{result['summary']['capabilities_passed']} / {result['summary']['capability_count']}</b><span>能力代表项</span></div>
    <div class="metric"><b>{result['summary']['total_attention_ticks']}</b><span>注意 tick</span></div>
    <div class="metric"><b>{result['summary']['read_only']}</b><span>只读边界</span></div>
  </div>
  <section>
    <h2>一句话结论</h2>
    <p>LongRun-2 展示了 APV2.1 当前的综合拟人证据: 它能学习预测、分配注意、回想短期内容、在打断后恢复未完成思路, 并把压力/满意度/奖惩经验转成行动倾向。</p>
    <p class="muted">这不是同一 runtime 的小时级连续生命体长跑, 也不是最终开放世界通用智能证明。</p>
  </section>
  <section>
    <h2>给小白的 AP 解释</h2>
    <p>AP 是一个白箱持续认知闭环: 输入进入状态池, 状态池召回相似历史 Bn, 再形成后继预测 Cn/C*。注意、感受、情绪、行动和学习会一起影响下一步。</p>
    <p>C* virtual energy = 预测强烈度/把握, 不是发生次数。</p>
  </section>
  <section>
    <h2>能力地图</h2>
    <img src="longrun2_capability_map.svg" alt="LongRun-2 综合拟人证据地图" />
  </section>
  <section class="caps">
    {cap_cards}
  </section>
  <section>
    <h2>失败/边界区</h2>
    <ul>{failures}</ul>
    <p class="muted">本轮行动证据是内部行动节点 drive 和安全门/反馈闭环证据, 不是真实外部执行。</p>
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

    draw.text((44, 34), "APV2.1 LongRun-2 综合拟人证据", fill="#1f2933", font=title_font)
    draw.text((46, 82), "预测 / 注意 / 短期记忆 / 打断恢复 / 行动能动性", fill="#607080", font=subtitle_font)
    metrics = [
        (f"{result['summary']['conditions_passed']} / {result['summary']['conditions_total']}", "验收条件"),
        (f"{result['summary']['capabilities_passed']} / {result['summary']['capability_count']}", "能力代表项"),
        (str(result["summary"]["total_attention_ticks"]), "注意 tick"),
        ("none", "cognition_feedback"),
    ]
    for idx, (value, label) in enumerate(metrics):
        x = 44 + idx * 300
        box(x, 120, x + 270, 218)
        draw.text((x + 22, 140), value, fill="#238a8d", font=metric_font)
        draw.text((x + 22, 184), label, fill="#607080", font=body_font)

    x0, y0 = 44, 250
    card_w, card_h = 225, 250
    for idx, cap in enumerate(result["capabilities"]):
        x = x0 + idx * (card_w + 15)
        box(x, y0, x + card_w, y0 + card_h)
        color = "#238a8d" if cap["passed"] else "#cf6048"
        draw.ellipse((x + 18, y0 + 20, x + 34, y0 + 36), fill=color)
        draw.text((x + 44, y0 + 18), cap["title"], fill="#1f2933", font=body_font)
        y = y0 + 58
        for line in _wrap_text(draw, cap["plain_explanation"], small_font, card_w - 34)[:7]:
            draw.text((x + 18, y), line, fill="#607080", font=small_font)
            y += 21
    boundary = "边界: 不是同一 runtime 的小时级连续生命体长跑; 不是最终开放世界通用智能证明; 行动证据是内部 drive。"
    for i, line in enumerate(_wrap_text(draw, boundary, small_font, 1160)):
        draw.text((46, 650 + i * 22), line, fill="#607080", font=small_font)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)


def run_longrun2_integrated_evidence(
    *,
    output_dir: str | Path | None = None,
    scenario_seeds: tuple[int, ...] | list[int] = (0, 1),
    tick_count: int = 120,
    sample_interval: int = 30,
    min_required_ticks: int | None = None,
) -> dict:
    """
    Build the LongRun-2 integrated evidence dashboard.

    This is a read-only evidence aggregator. It calls existing experiments and
    preserves their outputs instead of creating new AP cognition behavior.
    """

    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("longrun2_integrated_evidence")
    root.mkdir(parents=True, exist_ok=True)

    longrun1 = run_longrun1_evidence_dashboard(
        output_dir=root / "longrun1_base",
        scenario_seeds=tuple(scenario_seeds),
        tick_count=int(tick_count),
        sample_interval=int(sample_interval),
        min_required_ticks=int(min_required_ticks if min_required_ticks is not None else tick_count),
    )
    p1j16 = run_p1j16_short_term_memory_window(output_dir=root / "p1j16_short_term_memory")
    p1j16_path = root / "p1j16_short_term_memory" / "p1j16_short_term_memory_window_result.json"

    p1j18 = run_p1j18_continuous_interruption_recovery(output_dir=root / "p1j18_interruption_recovery")
    p1j18_path = root / "p1j18_interruption_recovery" / "p1j18_continuous_interruption_recovery_latest.json"

    needle_path = root / "needle_action_tendency_closure.json"
    needle = run_needle_action_tendency_closure_experiment(output_path=needle_path)

    commit_path = root / "runtime_spontaneous_commit_satisfaction.json"
    commit = run_runtime_spontaneous_commit_satisfaction_experiment(output_path=commit_path)

    capabilities = [
        _summarize_longrun1(longrun1),
        _summarize_p1j16(p1j16, p1j16_path),
        _summarize_p1j18(p1j18, p1j18_path),
        _summarize_needle(needle, needle_path),
        _summarize_commit(commit, commit_path),
    ]
    failure_notes = _failure_notes(capabilities)
    pass_conditions = {
        "longrun1_base_passed": capabilities[0]["passed"],
        "short_term_memory_passed": capabilities[1]["passed"],
        "interruption_recovery_passed": capabilities[2]["passed"],
        "protective_action_tendency_passed": capabilities[3]["passed"],
        "draft_satisfaction_commit_passed": capabilities[4]["passed"],
        "read_only_boundary": True,
        "capability_explanations_present": all(cap["plain_explanation"] and cap["philosophy"] for cap in capabilities),
        "failure_boundary_present": bool(failure_notes),
    }
    result = {
        "schema_id": "longrun2_integrated_evidence/v1",
        "cognition_feedback": "none",
        "humanlike_testing": {
            "tick_seconds": 0.1,
            "judgement": "representative_trend_evidence_not_single_tick_reflex",
        },
        "scope_boundary": "integrated_evidence_dashboard_not_single_runtime_hour_scale_life_run",
        "capabilities": capabilities,
        "failure_notes": failure_notes,
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
        "summary": {
            "conditions_passed": sum(1 for value in pass_conditions.values() if value),
            "conditions_total": len(pass_conditions),
            "capability_count": len(capabilities),
            "capabilities_passed": sum(1 for cap in capabilities if cap["passed"]),
            "total_attention_ticks": int(((longrun1.get("attention_aggregate", {}) or {}).get("total_ticks", 0) or 0)),
            "read_only": "none",
        },
    }
    files = {
        "json": root / "longrun2_integrated_evidence_latest.json",
        "html": root / "APV21_LongRun2_integrated_evidence.html",
        "markdown": root / "APV21_LongRun2_integrated_evidence.md",
        "capability_map": root / "longrun2_capability_map.svg",
        "summary_png": root / "APV21_LongRun2_summary.png",
    }
    files["capability_map"].write_text(_capability_map_svg(capabilities), encoding="utf-8")
    files["markdown"].write_text(_markdown_report(result), encoding="utf-8")
    files["html"].write_text(_html_report(result), encoding="utf-8")
    _summary_png(result, files["summary_png"])
    result["output_paths"] = {key: str(value) for key, value in files.items()}
    files["json"].write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_longrun2_integrated_evidence(), ensure_ascii=False, indent=2))
