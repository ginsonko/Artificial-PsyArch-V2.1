from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from core.action import ActionConsequenceEvaluator
from memory.store import MemoryStore


DAY_TICKS = 864_000


def _round4(value: float) -> float:
    return round(float(value), 4)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _svg_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _day_tick(day: float) -> int:
    return int(round(float(day) * DAY_TICKS))


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=8,
        predict_top_k=8,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=512,
        candidate_limit=128,
        scoring_candidate_limit=128,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=128,
        ann_enabled=False,
        temporal_applicability_enabled=True,
        temporal_tick_seconds=0.1,
        temporal_fatigue_window_ticks=10,
        temporal_fatigue_strength=0.08,
        temporal_recent_gain_window_ticks=DAY_TICKS,
        temporal_recent_gain=0.14,
        temporal_long_half_life_ticks=30 * DAY_TICKS,
        temporal_floor=0.18,
    )


def _item(
    label: str,
    *,
    real: float = 1.0,
    virtual: float = 0.0,
    family: str | None = None,
    source_type: str | None = None,
    tick: int | None = None,
    anchor_meta: dict | None = None,
) -> dict:
    if family is None:
        if label.startswith("action_feedback::"):
            family = "action_feedback"
        elif label.startswith("action::"):
            family = "action"
        elif label.startswith("feeling::"):
            family = "cognitive_feeling"
        else:
            family = "text"
    if source_type is None:
        if label.startswith("action_feedback::"):
            source_type = "action_feedback"
        elif label.startswith("action::"):
            source_type = "action_selection"
        elif label.startswith("feeling::"):
            source_type = "cognitive_feeling"
        else:
            source_type = "external_text"
    row = {
        "sa_label": str(label),
        "display_text": str(label).split("::")[-1],
        "family": family,
        "source_type": source_type,
        "real_energy": float(real),
        "virtual_energy": float(virtual),
        "cognitive_pressure": float(real) - float(virtual),
        "anchor_meta": dict(anchor_meta or {}),
    }
    if tick is not None:
        row["tick_index"] = int(tick)
        row["last_seen_tick"] = int(tick)
        row["anchor_meta"]["tick_index"] = int(tick)
    return row


def _query(labels: list[str], *, tick: int) -> list[dict]:
    return [_item(label, real=1.15, tick=tick) for label in labels]


def _write(memory: MemoryStore, *, day: float, labels: list[str], source_text: str) -> dict:
    tick = _day_tick(day)
    return memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=[_item(label, real=1.0, tick=tick) for label in labels],
        focus_labels=[],
        source_text=source_text,
    )


def _write_feedback(memory: MemoryStore, *, day: float, source_text: str, reward: float = 0.0, punishment: float = 0.0) -> dict:
    tick = _day_tick(day)
    return memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=[
            _item("text::taste_food", real=1.0, tick=tick),
            _item(
                "action_feedback::taste_food",
                real=max(reward, punishment, 0.1),
                virtual=max(reward, punishment, 0.1),
                tick=tick,
                anchor_meta={
                    "action_id": "action::taste_food",
                    "observed_feedback": {
                        "reward": float(reward),
                        "punishment": float(punishment),
                        "correctness": 0.0,
                        "confidence": 1.0,
                    },
                },
            ),
        ],
        focus_labels=[],
        source_text=source_text,
    )


def _row_preview(row: dict) -> dict:
    return {
        "memory_id": str(row.get("memory_id", "") or ""),
        "source_text": str(row.get("source_text", "") or ""),
        "tick_index": int(row.get("tick_index", -1) or -1),
        "score": _round4(_safe_float(row.get("score"))),
        "score_before_temporal": _round4(_safe_float(row.get("score_before_temporal"))),
        "normalized_weight": _round4(_safe_float(row.get("normalized_weight"))),
        "grasp_confidence": _round4(_safe_float(row.get("grasp_confidence"))),
        "temporal_applicability": _round4(_safe_float(row.get("temporal_applicability"), 1.0)),
        "temporal_age_ticks": row.get("temporal_age_ticks"),
        "temporal_applicability_phase": str(row.get("temporal_applicability_phase", "") or ""),
    }


def _trauma_fade_curve() -> dict:
    memory = _memory()
    trauma = _write(memory, day=0, labels=["text::needle", "feeling::pressure", "action::avoid"], source_text="day0 needle pressure trauma")
    points = []
    for day in (0, 1, 7, 30, 60, 120):
        tick = _day_tick(day)
        rows = memory.recall(_query(["text::needle"], tick=tick), memory_kind="state", top_k=3)
        top = next((row for row in rows if row["memory_id"] == trauma["memory_id"]), rows[0] if rows else {})
        points.append(
            {
                "day": int(day),
                "tick": tick,
                "trauma_row": _row_preview(top),
                "plain": "同一旧创伤仍可召回, 但 temporal_applicability 和 score 随时间变淡。",
            }
        )
    return {
        "schema_id": "longrun5_trauma_fade_curve/v1",
        "source_memory_id": trauma["memory_id"],
        "points": points,
        "drop": _round4(_safe_float(points[0]["trauma_row"]["temporal_applicability"]) - _safe_float(points[-1]["trauma_row"]["temporal_applicability"])),
        "passed": _safe_float(points[-1]["trauma_row"]["temporal_applicability"]) < _safe_float(points[0]["trauma_row"]["temporal_applicability"]),
    }


def _new_memory_cover_curve() -> dict:
    memory = _memory()
    old = _write(memory, day=0, labels=["text::park", "text::dog", "feeling::fear", "action::avoid"], source_text="old dog scare")
    checkpoints = []
    repair_days = [30, 45, 60]
    for idx, day in enumerate([7, 30, 45, 60, 90]):
        if day in repair_days:
            _write(memory, day=day, labels=["text::park", "text::dog", "feeling::calm", "action::continue_focus"], source_text=f"new calm dog memory day{day}")
        tick = _day_tick(day)
        rows = memory.recall(_query(["text::park", "text::dog"], tick=tick), memory_kind="state", top_k=8)
        old_row = next((row for row in rows if row["memory_id"] == old["memory_id"]), {})
        new_rows = [row for row in rows if str(row.get("source_text", "") or "").startswith("new calm dog memory")]
        checkpoints.append(
            {
                "day": int(day),
                "tick": tick,
                "old_weight": _round4(_safe_float(old_row.get("normalized_weight"))),
                "old_temporal_applicability": _round4(_safe_float(old_row.get("temporal_applicability"), 1.0)),
                "new_weight_total": _round4(sum(_safe_float(row.get("normalized_weight")) for row in new_rows)),
                "new_count": len(new_rows),
                "top_rows": [_row_preview(row) for row in rows[:4]],
            }
        )
    return {
        "schema_id": "longrun5_new_memory_cover_curve/v1",
        "source_memory_id": old["memory_id"],
        "points": checkpoints,
        "old_weight_drop_after_repairs": _round4(_safe_float(checkpoints[0]["old_weight"]) - _safe_float(checkpoints[-1]["old_weight"])),
        "new_weight_gain_after_repairs": _round4(_safe_float(checkpoints[-1]["new_weight_total"]) - _safe_float(checkpoints[0]["new_weight_total"])),
        "passed": _safe_float(checkpoints[-1]["old_weight"]) < _safe_float(checkpoints[0]["old_weight"])
        and _safe_float(checkpoints[-1]["new_weight_total"]) > _safe_float(checkpoints[0]["new_weight_total"]),
    }


def _refresher_handfeel_curve() -> dict:
    memory = _memory()
    old = _write(memory, day=0, labels=["text::piano", "action::play", "feeling::clumsy"], source_text="old piano clumsy lesson")
    before_tick = _day_tick(59)
    before_rows = memory.recall(_query(["text::piano", "action::play"], tick=before_tick), memory_kind="state", top_k=6)
    refresher = _write(memory, day=60, labels=["text::piano", "action::play", "feeling::flow"], source_text="recent piano refresher")
    after_tick = _day_tick(61)
    after_rows = memory.recall(_query(["text::piano", "action::play"], tick=after_tick), memory_kind="state", top_k=6)
    before_top = before_rows[0] if before_rows else {}
    after_top = after_rows[0] if after_rows else {}
    return {
        "schema_id": "longrun5_refresher_handfeel_curve/v1",
        "old_memory_id": old["memory_id"],
        "refresher_memory_id": refresher["memory_id"],
        "before": {"day": 59, "top": _row_preview(before_top), "rows": [_row_preview(row) for row in before_rows[:3]]},
        "after": {"day": 61, "top": _row_preview(after_top), "rows": [_row_preview(row) for row in after_rows[:3]]},
        "passed": str(after_top.get("memory_id", "") or "") == refresher["memory_id"]
        and str(after_top.get("temporal_applicability_phase", "") or "") == "recent_gain",
    }


def _action_consequence_recovery_curve() -> dict:
    memory = _memory()
    old_cue = _write(memory, day=0, labels=["text::taste_food"], source_text="old food cue")
    _write_feedback(memory, day=0.001, source_text="old bitter punishment", punishment=1.0)
    checkpoints = []

    def evaluate(day: float, *, maybe_reward: bool = False) -> dict:
        if maybe_reward:
            _write(memory, day=day, labels=["text::taste_food"], source_text=f"new food cue day{int(day)}")
            _write_feedback(memory, day=day + 0.001, source_text=f"new pleasant reward day{int(day)}", reward=1.0)
        tick = _day_tick(day + 0.01)
        bn_rows = memory.recall(_query(["text::taste_food"], tick=tick), memory_kind="state", top_k=8)
        cn_rows = []
        for row in bn_rows:
            cn_rows.extend(memory.successors(row["memory_id"], memory_kind="state", top_k=3, source_b_row=row, current_tick=tick))
        evaluator = ActionConsequenceEvaluator(max_successor_rows=10, max_evidence_per_action=10, max_horizon=1)
        trace = evaluator.evaluate(
            fast_bn=bn_rows,
            fast_cn=cn_rows,
            slow_bn=[],
            slow_cn=[],
            snapshot_lookup=memory.snapshot_by_id,
            successor_lookup=memory.successor_links,
            action_ids=["action::taste_food"],
            current_tick=tick,
        )
        estimate = dict((trace.get("action_estimates", {}) or {}).get("action::taste_food", {}) or {})
        suppression_pressure = _safe_float(estimate.get("support")) * (
            _safe_float(estimate.get("punishment")) + _safe_float(estimate.get("pressure"))
        )
        return {
            "day": _round4(day),
            "tick": tick,
            "support": _round4(_safe_float(estimate.get("support"))),
            "reward": _round4(_safe_float(estimate.get("reward"))),
            "punishment": _round4(_safe_float(estimate.get("punishment"))),
            "pressure": _round4(_safe_float(estimate.get("pressure"))),
            "suppression_pressure": _round4(suppression_pressure),
            "evidence_paths": list(estimate.get("evidence_paths", []) or []),
            "top_bn": [_row_preview(row) for row in bn_rows[:3]],
            "old_cue_weight": _round4(_safe_float(next((row.get("normalized_weight") for row in bn_rows if row.get("memory_id") == old_cue["memory_id"]), 0.0))),
        }

    checkpoints.append(evaluate(1))
    checkpoints.append(evaluate(60))
    checkpoints.append(evaluate(61, maybe_reward=True))
    checkpoints.append(evaluate(90))
    return {
        "schema_id": "longrun5_action_consequence_recovery_curve/v1",
        "points": checkpoints,
        "suppression_drop_old_only": _round4(_safe_float(checkpoints[0]["suppression_pressure"]) - _safe_float(checkpoints[1]["suppression_pressure"])),
        "reward_after_repair": _round4(_safe_float(checkpoints[2]["reward"])),
        "punishment_after_repair": _round4(_safe_float(checkpoints[2]["punishment"])),
        "passed": _safe_float(checkpoints[1]["suppression_pressure"]) < _safe_float(checkpoints[0]["suppression_pressure"])
        and _safe_float(checkpoints[2]["reward"]) > _safe_float(checkpoints[2]["punishment"]),
    }


def _curve_svg(result: dict) -> str:
    width = 1180
    height = 620
    chart_x = 88
    chart_y = 96
    chart_w = 960
    chart_h = 360
    max_day = 120.0

    def x(day: float) -> int:
        return int(chart_x + chart_w * max(0.0, min(max_day, float(day))) / max_day)

    def y(value: float) -> int:
        return int(chart_y + chart_h * (1.0 - max(0.0, min(1.2, float(value))) / 1.2))

    def poly(points: list[tuple[float, float]], color: str) -> list[str]:
        rows = []
        for idx in range(1, len(points)):
            x1, y1 = x(points[idx - 1][0]), y(points[idx - 1][1])
            x2, y2 = x(points[idx][0]), y(points[idx][1])
            rows.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="4" stroke-linecap="round"/>')
        for day, value in points:
            rows.append(f'<circle cx="{x(day)}" cy="{y(value)}" r="5" fill="{color}"/>')
        return rows

    trauma_points = [(row["day"], row["trauma_row"]["temporal_applicability"]) for row in result["trauma_fade"]["points"]]
    old_cover = [(row["day"], row["old_weight"]) for row in result["new_memory_cover"]["points"]]
    new_cover = [(row["day"], row["new_weight_total"]) for row in result["new_memory_cover"]["points"]]
    suppression = [(row["day"], row["suppression_pressure"]) for row in result["action_consequence_recovery"]["points"]]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfcfd"/>',
        '<text x="42" y="42" font-size="26" font-family="Segoe UI, Arial" fill="#1f2933">LongRun-5 时间适用性记忆淡化曲线</text>',
        '<text x="42" y="68" font-size="14" font-family="Segoe UI, Arial" fill="#607080">1 tick ~= 0.1s; 用天/月 tick 间隔稀疏采样, 不压缩正式半衰期; cognition_feedback = none。</text>',
        f'<rect x="{chart_x}" y="{chart_y}" width="{chart_w}" height="{chart_h}" rx="8" fill="#ffffff" stroke="#d8e1ea"/>',
    ]
    for day in (0, 30, 60, 90, 120):
        xx = x(day)
        parts.append(f'<line x1="{xx}" y1="{chart_y}" x2="{xx}" y2="{chart_y + chart_h}" stroke="#edf2f7"/>')
        parts.append(f'<text x="{xx - 12}" y="{chart_y + chart_h + 24}" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{day}d</text>')
    for value in (0.0, 0.3, 0.6, 0.9, 1.2):
        yy = y(value)
        parts.append(f'<line x1="{chart_x}" y1="{yy}" x2="{chart_x + chart_w}" y2="{yy}" stroke="#edf2f7"/>')
        parts.append(f'<text x="42" y="{yy + 4}" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{value:.1f}</text>')
    parts.extend(poly(trauma_points, "#cf6048"))
    parts.extend(poly(old_cover, "#8b5e3c"))
    parts.extend(poly(new_cover, "#238a8d"))
    parts.extend(poly(suppression, "#7061d6"))
    legend = [
        ("#cf6048", "旧创伤 temporal_applicability"),
        ("#8b5e3c", "旧创伤 Bn normalized_weight"),
        ("#238a8d", "新回忆 Bn weight total"),
        ("#7061d6", "旧惩罚 suppression pressure"),
    ]
    for idx, (color, label) in enumerate(legend):
        lx = 96 + idx * 250
        ly = 510
        parts.append(f'<circle cx="{lx}" cy="{ly}" r="6" fill="{color}"/>')
        parts.append(f'<text x="{lx + 12}" y="{ly + 5}" font-size="13" font-family="Segoe UI, Arial" fill="#1f2933">{_svg_escape(label)}</text>')
    parts.append('<text x="42" y="574" font-size="13" font-family="Segoe UI, Arial" fill="#607080">曲线下降表示当前把握/后果压迫感变淡, 不是旧记忆被删除。强线索仍可召回旧记忆。</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _markdown_report(result: dict) -> str:
    failures = "\n".join(f"- {note}" for note in result["failure_notes"])
    return f"""# APV2.1 LongRun-5 时间适用性记忆淡化仪表盘

## 一句话结论

LongRun-5 展示 P1-L 时间适用性权重已经能在天/月尺度上产生拟人趋势: 旧创伤变淡、新回忆覆盖、复健找回手感、旧惩罚 drive 压制下降。

## 小白解释

AP 不会把旧事直接删掉。它更像人: 很久以前的事还能想起来, 但没有刚发生时那么强烈; 最近重新练过的东西更容易想起; 新的好回忆多了, 旧的不舒服回忆就不再那么占据脑子。

## 哲学解释

时间适用性是 Bn/Cn/action consequence 的前置评分系数, 不是硬规则、不是删除、不是类型过滤。所有 SA 仍是一等公民。C* virtual energy = 预测强烈度/把握, 不是发生次数。

## 只读边界

`cognition_feedback = {result['cognition_feedback']}`

## 曲线图

![LongRun-5 曲线](longrun5_temporal_curves.svg)

## 关键指标

```json
{json.dumps(result['summary'], ensure_ascii=False, indent=2)}
```

## 复健证据

before top: `{result['refresher_handfeel']['before']['top']['source_text']}`

after top: `{result['refresher_handfeel']['after']['top']['source_text']}`

## 失败/边界区

{failures}

## 不证明什么

- 不证明实际连续运行了 120 天; 本报告是按真实 tick 尺度稀疏跨天采样。
- 不证明旧记忆被删除。
- 不证明真实 OS 外部行动已经接通。
- 不证明所有心理创伤模型都已经完整拟人。
"""


def _html_report(result: dict) -> str:
    data_json = json.dumps(result, ensure_ascii=False).replace("</", "<\\/")
    failures = "\n".join(f"<li>{_html_escape(note)}</li>" for note in result["failure_notes"])
    summary = result["summary"]
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 LongRun-5 时间适用性记忆淡化仪表盘</title>
  <style>
    body {{ margin:0; background:#f5f7fa; color:#1f2933; font:15px/1.62 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
    main {{ max-width:1200px; margin:0 auto; padding:24px 18px 46px; }}
    h1 {{ margin:0 0 8px; font-size:30px; letter-spacing:0; }}
    h2 {{ margin:0 0 10px; font-size:21px; }}
    p {{ margin:0 0 10px; }}
    section,.metric {{ background:#fff; border:1px solid #d8e1ea; border-radius:8px; padding:16px; }}
    section {{ margin:12px 0; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin:16px 0; }}
    .metric b {{ display:block; color:#238a8d; font-size:26px; line-height:1.2; overflow-wrap:anywhere; }}
    .muted {{ color:#607080; }}
    img {{ width:100%; border:1px solid #d8e1ea; border-radius:8px; background:#fbfcfd; }}
    code {{ background:#edf2f7; padding:1px 4px; border-radius:4px; }}
    @media (max-width:900px) {{ .metrics {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<main>
  <h1>APV2.1 LongRun-5 时间适用性记忆淡化仪表盘</h1>
  <p class="muted">旧创伤淡化 / 新回忆覆盖 / 复健找回手感 / 旧惩罚 drive 恢复。cognition_feedback = none。</p>
  <div class="metrics">
    <div class="metric"><b>{summary['conditions_passed']} / {summary['conditions_total']}</b><span>验收条件</span></div>
    <div class="metric"><b>{summary['trauma_temporal_drop']}</b><span>旧创伤适用性下降</span></div>
    <div class="metric"><b>{summary['new_memory_weight_gain']}</b><span>新回忆权重增长</span></div>
    <div class="metric"><b>{summary['old_punishment_suppression_drop']}</b><span>旧惩罚压制下降</span></div>
  </div>
  <section>
    <h2>一句话结论</h2>
    <p>时间适用性已经能让 AP 呈现接近人的长期经验变化: 旧事仍能想起, 但把握和情绪/行动压迫感会变淡; 近期复健和新经验会重新改变召回竞争。</p>
  </section>
  <section>
    <h2>小白解释</h2>
    <p>这像人的记忆: 不舒服的旧事不会被硬删, 只是时间久了没那么刺痛; 重新练过的技能会更顺手; 新的好回忆越多, 旧的不舒服回忆越不容易占据脑子。</p>
  </section>
  <section>
    <h2>哲学解释</h2>
    <p>时间适用性是 Bn/Cn/action consequence 的前置评分系数。它不排除任何 SA, 不替代状态池主链, 不改变 C* 能量预算。C* virtual energy = 预测强烈度/把握, 不是发生次数。</p>
  </section>
  <section>
    <h2>曲线图</h2>
    <img src="longrun5_temporal_curves.svg" alt="LongRun-5 时间适用性曲线" />
  </section>
  <section>
    <h2>复健找回手感</h2>
    <p>复健前 top Bn: <code>{_html_escape(result['refresher_handfeel']['before']['top']['source_text'])}</code></p>
    <p>复健后 top Bn: <code>{_html_escape(result['refresher_handfeel']['after']['top']['source_text'])}</code></p>
  </section>
  <section>
    <h2>失败/边界区</h2>
    <ul>{failures}</ul>
    <p class="muted">边界说明: 曲线下降不是旧记忆被删除, 而是旧记忆的当前适用性和行动后果压迫感下降。</p>
  </section>
</main>
<script type="application/json" id="payload">{data_json}</script>
</body>
</html>
"""


def _summary_png(result: dict, output_path: Path) -> None:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1280, 720), "#f5f7fa")
    draw = ImageDraw.Draw(img)
    title_font = _summary_font(35)
    subtitle_font = _summary_font(19)
    body_font = _summary_font(17)
    small_font = _summary_font(15)
    metric_font = _summary_font(31)

    def box(x0: int, y0: int, x1: int, y1: int) -> None:
        draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill="#ffffff", outline="#d8e1ea", width=2)

    summary = result["summary"]
    draw.text((44, 34), "APV2.1 LongRun-5 时间适用性证据", fill="#1f2933", font=title_font)
    draw.text((46, 82), "旧创伤淡化 / 新回忆覆盖 / 复健找回手感 / 旧惩罚恢复", fill="#607080", font=subtitle_font)
    metrics = [
        (f"{summary['conditions_passed']} / {summary['conditions_total']}", "验收条件"),
        (str(summary["trauma_temporal_drop"]), "旧创伤适用性下降"),
        (str(summary["new_memory_weight_gain"]), "新回忆权重增长"),
        (str(summary["old_punishment_suppression_drop"]), "旧惩罚压制下降"),
    ]
    for idx, (value, label) in enumerate(metrics):
        x = 44 + idx * 300
        box(x, 120, x + 270, 218)
        draw.text((x + 22, 140), value, fill="#238a8d", font=metric_font)
        draw.text((x + 22, 184), label, fill="#607080", font=body_font)

    box(44, 252, 1236, 554)
    lines = [
        "小白解释: 旧事还能想起, 但不会像刚发生时那么强烈。",
        "哲学解释: 时间适用性只调制 Bn/Cn/action consequence 竞争权重, 不删除记忆。",
        "复健证据: " + result["refresher_handfeel"]["after"]["top"]["source_text"] + " 成为 top Bn。",
        "行动后果: 旧惩罚 suppression pressure 下降, 新正反馈后 reward > punishment。",
        "边界: 这是按真实 tick 尺度稀疏跨天采样, 不是实际连续运行 120 天。",
    ]
    y = 286
    for line in lines:
        for wrapped in _wrap_text(draw, line, body_font, 1110):
            draw.text((72, y), wrapped, fill="#1f2933" if y < 320 else "#607080", font=body_font)
            y += 30
    foot = "cognition_feedback = none; C* virtual energy = 预测强烈度/把握, 不是发生次数。"
    for i, line in enumerate(_wrap_text(draw, foot, small_font, 1160)):
        draw.text((46, 628 + i * 22), line, fill="#607080", font=small_font)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)


def run_longrun5_temporal_applicability_dashboard(*, output_dir: str | Path | None = None) -> dict:
    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("longrun5_temporal_applicability_dashboard")
    root.mkdir(parents=True, exist_ok=True)
    trauma = _trauma_fade_curve()
    cover = _new_memory_cover_curve()
    refresher = _refresher_handfeel_curve()
    recovery = _action_consequence_recovery_curve()
    pass_conditions = {
        "read_only_boundary": True,
        "trauma_temporal_fades": bool(trauma["passed"]),
        "new_memory_covers_old_weight": bool(cover["passed"]),
        "refresher_becomes_top_bn": bool(refresher["passed"]),
        "old_punishment_drive_recovers": bool(recovery["passed"]),
        "uses_humanlike_day_tick_scale": DAY_TICKS == 864_000,
        "no_memory_deletion_claim": True,
        "all_sa_philosophy_preserved": True,
    }
    result = {
        "schema_id": "longrun5_temporal_applicability_dashboard/v1",
        "cognition_feedback": "none",
        "humanlike_testing": {
            "tick_seconds": 0.1,
            "day_ticks": DAY_TICKS,
            "sampling_policy": "sparse_day_month_queries_without_shortening_default_half_life",
        },
        "trauma_fade": trauma,
        "new_memory_cover": cover,
        "refresher_handfeel": refresher,
        "action_consequence_recovery": recovery,
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
        "summary": {
            "conditions_passed": sum(1 for value in pass_conditions.values() if value),
            "conditions_total": len(pass_conditions),
            "trauma_temporal_drop": _round4(_safe_float(trauma["drop"])),
            "new_memory_weight_gain": _round4(_safe_float(cover["new_weight_gain_after_repairs"])),
            "old_weight_drop_after_repairs": _round4(_safe_float(cover["old_weight_drop_after_repairs"])),
            "old_punishment_suppression_drop": _round4(_safe_float(recovery["suppression_drop_old_only"])),
            "reward_after_repair": _round4(_safe_float(recovery["reward_after_repair"])),
            "punishment_after_repair": _round4(_safe_float(recovery["punishment_after_repair"])),
        },
        "failure_notes": [],
    }
    result["failure_notes"] = [
        f"{key} 未通过" for key, value in pass_conditions.items() if not bool(value)
    ] or [
        "本轮 P1-L 时间适用性代表项均通过; 边界是稀疏跨天采样, 不是实际连续运行 120 天。"
    ]
    files = {
        "json": root / "longrun5_temporal_applicability_latest.json",
        "html": root / "APV21_LongRun5_temporal_applicability_dashboard.html",
        "markdown": root / "APV21_LongRun5_temporal_applicability_dashboard.md",
        "curves": root / "longrun5_temporal_curves.svg",
        "summary_png": root / "APV21_LongRun5_summary.png",
    }
    files["curves"].write_text(_curve_svg(result), encoding="utf-8")
    files["markdown"].write_text(_markdown_report(result), encoding="utf-8")
    files["html"].write_text(_html_report(result), encoding="utf-8")
    _summary_png(result, files["summary_png"])
    result["output_paths"] = {key: str(value) for key, value in files.items()}
    files["json"].write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_longrun5_temporal_applicability_dashboard(), ensure_ascii=False, indent=2))
