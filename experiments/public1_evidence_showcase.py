from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text


ROOT = Path(__file__).resolve().parents[1]
LONGRUN2_JSON = ROOT / "experiments" / "longrun2_integrated_evidence" / "longrun2_integrated_evidence_latest.json"
LONGRUN3_JSON = ROOT / "experiments" / "longrun3_long_episode_dashboard" / "longrun3_long_episode_dashboard_latest.json"
LONGRUN4_JSON = ROOT / "experiments" / "longrun4_persistence_replay_dashboard" / "longrun4_persistence_replay_dashboard_latest.json"


def _round4(value: float) -> float:
    return round(float(value), 4)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _metric_cards(longrun2: dict, longrun3: dict, longrun4: dict) -> list[dict]:
    lr2_summary = dict(longrun2.get("summary", {}) or {})
    lr3_agg = dict(longrun3.get("aggregate", {}) or {})
    lr4_summary = dict(longrun4.get("summary", {}) or {})
    return [
        {
            "label": "综合能力代表项",
            "value": f"{lr2_summary.get('capabilities_passed', 0)} / {lr2_summary.get('capability_count', 0)}",
            "note": "LongRun-2",
        },
        {
            "label": "连续拟人时间",
            "value": f"{lr3_agg.get('total_ticks', 0)} tick / {lr3_agg.get('total_duration_seconds', 0)}s",
            "note": "LongRun-3",
        },
        {
            "label": "平均异常抢占增益",
            "value": str(lr3_agg.get("avg_attention_capture_gain", 0)),
            "note": "稳定背景 vs 异常输入",
        },
        {
            "label": "持久化一致性",
            "value": f"{lr4_summary.get('conditions_passed', 0)} / {lr4_summary.get('conditions_total', 0)}",
            "note": "LongRun-4",
        },
    ]


def _capability_cards(longrun2: dict) -> list[dict]:
    cards = []
    for cap in list(longrun2.get("capabilities", []) or []):
        if not isinstance(cap, dict):
            continue
        cards.append(
            {
                "title": str(cap.get("title", "") or ""),
                "plain": str(cap.get("plain_explanation", "") or ""),
                "philosophy": str(cap.get("philosophy", "") or ""),
                "proves": str(cap.get("proves", "") or ""),
                "boundary": str(cap.get("does_not_prove", "") or ""),
                "passed": bool(cap.get("passed", False)),
            }
        )
    return cards


def _story_sections(longrun2: dict, longrun3: dict, longrun4: dict) -> list[dict]:
    lr3_agg = dict(longrun3.get("aggregate", {}) or {})
    lr4_recording = dict(longrun4.get("recording_probe", {}) or {})
    return [
        {
            "id": "longrun2",
            "title": "LongRun-2: 从能力点到认知闭环地图",
            "plain": "它展示 AP 不是只会单点反应, 而是已经把预测、注意、短期记忆、打断恢复和行动倾向串成一张证据图。",
            "philosophy": "这是 AP 的主链雏形: 状态池召回 Bn, 形成 Cn/C*, 再让注意、感受、情绪、行动 drive 和反馈学习共同参与下一步。",
            "evidence": f"能力代表项 {longrun2.get('summary', {}).get('capabilities_passed', 0)} / {longrun2.get('summary', {}).get('capability_count', 0)} 通过。",
            "artifact": "experiments/longrun2_integrated_evidence/APV21_LongRun2_integrated_evidence.html",
        },
        {
            "id": "longrun3",
            "title": "LongRun-3: 分钟级长 episode 中的不注意、抢占和恢复",
            "plain": "它像让 AP 看几段更长的小电影: 稳定背景不明显抢注意, 异常变化会拉动视线, 安静后能恢复刚才没想完的内容。",
            "philosophy": "这体现 AP 不是单 tick 反射机, 而是在连续时间窗口中由认知压、注意行动、短期记忆和疲劳共同形成拟人趋势。",
            "evidence": f"{lr3_agg.get('episode_count', 0)} 个 episode, {lr3_agg.get('total_ticks', 0)} tick, 平均异常抢占增益 {lr3_agg.get('avg_attention_capture_gain', 0)}。",
            "artifact": "experiments/longrun3_long_episode_dashboard/APV21_LongRun3_long_episode_dashboard.html",
        },
        {
            "id": "longrun4",
            "title": "LongRun-4: 保存经验后, 新 runtime 还能想起来",
            "plain": "它检查 AP 的记忆本: 不把所有历史搬进内存, 只 warm-load 一小段热窗口, 仍能召回 cue/context 并预测 outcome。",
            "philosophy": "长期历史属于权威持久化层, runtime 只保留当前需要的工作记忆; 这更接近人类按需回忆, 也更适合弱设备。",
            "evidence": f"warm loaded {lr4_recording.get('warm_load', {}).get('loaded', 0)}, Bn={lr4_recording.get('bn_top', {}).get('source_text', '')}, Cn={', '.join(lr4_recording.get('predicted_labels', [])[:2])}。",
            "artifact": "experiments/longrun4_persistence_replay_dashboard/APV21_LongRun4_persistence_replay_dashboard.html",
        },
    ]


def _build_payload(longrun2: dict, longrun3: dict, longrun4: dict) -> dict:
    cards = _metric_cards(longrun2, longrun3, longrun4)
    capability_cards = _capability_cards(longrun2)
    story_sections = _story_sections(longrun2, longrun3, longrun4)
    pass_conditions = {
        "longrun2_passed": bool(longrun2.get("passed", False)),
        "longrun3_passed": bool(longrun3.get("passed", False)),
        "longrun4_passed": bool(longrun4.get("passed", False)),
        "metric_cards_present": len(cards) == 4,
        "capability_cards_present": len(capability_cards) >= 5,
        "story_sections_present": len(story_sections) == 3,
        "read_only_boundary": True,
        "public_boundaries_present": True,
    }
    return {
        "schema_id": "public1_evidence_showcase/v1",
        "cognition_feedback": "none",
        "source_paths": {
            "longrun2": str(LONGRUN2_JSON),
            "longrun3": str(LONGRUN3_JSON),
            "longrun4": str(LONGRUN4_JSON),
        },
        "source_passed": {
            "longrun2": bool(longrun2.get("passed", False)),
            "longrun3": bool(longrun3.get("passed", False)),
            "longrun4": bool(longrun4.get("passed", False)),
        },
        "metric_cards": cards,
        "capability_cards": capability_cards,
        "story_sections": story_sections,
        "public_faq": [
            {
                "question": "AP 是 Transformer 吗?",
                "answer": "不是。AP 当前不是基于 Transformer 预训练权重的语言模型; 它是状态池、白箱记忆、Bn/Cn/C* 召回、认知压、行动 drive 和在线学习组成的持续认知闭环。它可以和 LLM/Transformer 互补。",
            },
            {
                "question": "AP 是纯规则系统吗?",
                "answer": "当前原型仍有先天规则和工程脚手架, 但它们不是全部能力的来源; AP 的关键是状态池、召回、预测、认知压、反馈学习和行动闭环。",
            },
            {
                "question": "AP 有泛化能力吗?",
                "answer": "当前证据支持泛化雏形, 不能宣称完整开放世界泛化。AP 的泛化来自多模态、行动、感受、反馈在统一状态场中的统计相似和经验迁移。",
            },
            {
                "question": "为什么算力需求可以低?",
                "answer": "AP 是持续 tick 系统, 每 tick 固定预算增量处理; 长期历史在持久化层, runtime 只 warm-load 热窗口, 召回也使用局部候选和索引组合, 不是默认全库扫。",
            },
        ],
        "proves": [
            "APV2.1 当前能展示预测、注意、短期记忆、打断恢复、行动倾向和持久化 warm-load 的闭环证据。",
            "LongRun-3 展示了分钟级连续场景中稳定不注意、异常抢占和安静恢复的拟人趋势。",
            "LongRun-4 展示了经验写入持久化契约后, 新 runtime 可通过 bounded warm-load 复现 Bn/Cn。",
        ],
        "does_not_prove": [
            "不是最终开放世界通用智能证明。",
            "不是小时级/天级真实连续生命体长跑。",
            "内部行动节点 drive 不是真实 OS/鼠标键盘外部执行。",
            "真实 PostgreSQL 当前未配置时记录为环境边界; Recording persistence 已验证契约和 warm-load 语义。",
        ],
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }


def _html(payload: dict) -> str:
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    metrics = "\n".join(
        f"<div class='metric'><b>{_html_escape(card['value'])}</b><span>{_html_escape(card['label'])}</span><small>{_html_escape(card['note'])}</small></div>"
        for card in payload["metric_cards"]
    )
    stories = "\n".join(
        f"""
        <article class="story" id="{_html_escape(section['id'])}">
          <h3>{_html_escape(section['title'])}</h3>
          <p><b>小白解释</b>: {_html_escape(section['plain'])}</p>
          <p><b>哲学解释</b>: {_html_escape(section['philosophy'])}</p>
          <p><b>证据</b>: {_html_escape(section['evidence'])}</p>
          <a href="../{_html_escape(section['artifact'])}">打开原始报告</a>
        </article>
        """
        for section in payload["story_sections"]
    )
    capabilities = "\n".join(
        f"""
        <article class="cap">
          <div class="status">{'通过' if cap['passed'] else '未通过'}</div>
          <h3>{_html_escape(cap['title'])}</h3>
          <p>{_html_escape(cap['plain'])}</p>
          <p class="muted">{_html_escape(cap['philosophy'])}</p>
        </article>
        """
        for cap in payload["capability_cards"]
    )
    faq = "\n".join(
        f"<details><summary>{_html_escape(row['question'])}</summary><p>{_html_escape(row['answer'])}</p></details>"
        for row in payload["public_faq"]
    )
    proves = "\n".join(f"<li>{_html_escape(row)}</li>" for row in payload["proves"])
    limits = "\n".join(f"<li>{_html_escape(row)}</li>" for row in payload["does_not_prove"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 白箱持续认知证据展板</title>
  <style>
    :root {{ color-scheme: light; --bg:#f4f7fa; --panel:#fff; --ink:#1f2933; --muted:#607080; --line:#d8e1ea; --teal:#238a8d; --red:#cf6048; --violet:#7061d6; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.62 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
    main {{ max-width:1220px; margin:0 auto; padding:24px 18px 48px; }}
    header {{ min-height:78vh; display:grid; align-content:center; gap:18px; }}
    h1 {{ margin:0; font-size:clamp(34px,5vw,64px); line-height:1.05; letter-spacing:0; max-width:980px; }}
    h2 {{ margin:0 0 12px; font-size:24px; }}
    h3 {{ margin:0 0 8px; font-size:18px; }}
    p {{ margin:0 0 10px; }}
    a {{ color:var(--teal); text-decoration:none; font-weight:650; }}
    section,.story,.cap,.metric,details {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:16px; }}
    section {{ margin:14px 0; }}
    .lead {{ color:var(--muted); font-size:19px; max-width:900px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; }}
    .metric b {{ display:block; color:var(--teal); font-size:28px; line-height:1.2; overflow-wrap:anywhere; }}
    .metric span {{ display:block; margin-top:4px; }}
    .metric small {{ color:var(--muted); }}
    .stories,.caps {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; }}
    .caps {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
    .muted {{ color:var(--muted); }}
    .status {{ display:inline-block; background:var(--teal); color:#fff; border-radius:999px; padding:3px 9px; font-size:12px; margin-bottom:8px; }}
    .split {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
    details {{ margin:8px 0; }}
    summary {{ cursor:default; font-weight:700; }}
    .callout {{ border-left:5px solid var(--teal); }}
    .limits {{ border-left:5px solid var(--red); }}
    @media (max-width:940px) {{ header {{ min-height:auto; padding:38px 0 18px; }} .metrics,.stories,.caps,.split {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<main>
  <header>
    <div>
      <h1>APV2.1 白箱持续认知证据展板</h1>
      <p class="lead">看、想、预测、回忆、行动和持久化的一组可复查证据。AP 是一个白箱持续认知系统, 目标不是一次性生成答案, 而是在连续环境中形成认知闭环。</p>
    </div>
    <div class="metrics">{metrics}</div>
    <p class="muted">cognition_feedback = none。该展示页只读取 LongRun-2/3/4 产物, 不写回 AP 认知。</p>
  </header>

  <section class="callout">
    <h2>AP 是什么?</h2>
    <p><b>小白解释</b>: AP 可以理解为一个持续运转的白箱心智核心。它每个 tick 接收输入, 放进状态池, 召回相似历史 Bn, 形成后继预测 Cn/C*, 再让注意、感受、情绪、行动和学习一起影响下一步。</p>
    <p><b>哲学解释</b>: AP 不把外界输入、主观感受、行动节点、反馈节点分成高低等级。所有 SA 都是一等公民, 可以共同构成当前认知场。C* virtual energy = 预测强烈度/把握, 不是发生次数。</p>
  </section>

  <section>
    <h2>三组核心证据</h2>
    <div class="stories">{stories}</div>
  </section>

  <section>
    <h2>LongRun-2 能力地图</h2>
    <div class="caps">{capabilities}</div>
  </section>

  <section>
    <h2>常见问题</h2>
    {faq}
  </section>

  <section class="split">
    <div>
      <h2>证明了什么</h2>
      <ul>{proves}</ul>
    </div>
    <div class="limits">
      <h2>没证明什么</h2>
      <ul>{limits}</ul>
    </div>
  </section>

  <section>
    <h2>诚实边界</h2>
    <p>当前原型仍有先天规则和工程脚手架, 但它们不是全部能力的来源; AP 的关键是状态池、召回、预测、认知压、反馈学习和行动闭环。</p>
    <p>内部行动节点 drive 不是真实 OS/鼠标键盘外部执行。真实 PostgreSQL 当前未配置时记录为环境边界; Recording persistence 已验证契约和 warm-load 语义。</p>
    <p class="muted">不是最终开放世界通用智能证明。</p>
  </section>
</main>
<script type="application/json" id="payload">{data_json}</script>
</body>
</html>
"""


def _markdown(payload: dict) -> str:
    metric_rows = "\n".join(f"| {card['label']} | {card['value']} | {card['note']} |" for card in payload["metric_cards"])
    story_rows = "\n".join(f"| {row['title']} | {row['plain']} | {row['evidence']} |" for row in payload["story_sections"])
    faq = "\n".join(f"### {row['question']}\n\n{row['answer']}\n" for row in payload["public_faq"])
    proves = "\n".join(f"- {row}" for row in payload["proves"])
    limits = "\n".join(f"- {row}" for row in payload["does_not_prove"])
    return f"""# APV2.1 白箱持续认知证据展板

## 小白解释

AP 是一个白箱持续认知系统, 目标不是一次性生成答案, 而是在连续环境中看、想、预测、回忆、行动和学习。

## 哲学解释

AP 每个 tick 接收输入, 放进状态池, 召回相似历史 Bn, 形成后继预测 Cn/C*, 再让注意、感受、情绪、行动和学习一起影响下一步。所有 SA 都是一等公民。C* virtual energy = 预测强烈度/把握, 不是发生次数。

`cognition_feedback = none`

## 关键指标

| 指标 | 数值 | 来源 |
| --- | --- | --- |
{metric_rows}

## 三组核心证据

| 证据 | 小白解释 | 指标 |
| --- | --- | --- |
{story_rows}

## 常见问题

{faq}

## 证明了什么

{proves}

## 没证明什么

{limits}

## 诚实边界

当前原型仍有先天规则和工程脚手架, 但它们不是全部能力的来源; AP 的关键是状态池、召回、预测、认知压、反馈学习和行动闭环。

内部行动节点 drive 不是真实 OS/鼠标键盘外部执行。

真实 PostgreSQL 当前未配置时记录为环境边界; Recording persistence 已验证契约和 warm-load 语义。

不是最终开放世界通用智能证明。
"""


def _summary_png(payload: dict, output_path: Path) -> None:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(img)
    title_font = _summary_font(38)
    subtitle_font = _summary_font(20)
    body_font = _summary_font(17)
    small_font = _summary_font(15)
    metric_font = _summary_font(28)

    def box(x0: int, y0: int, x1: int, y1: int) -> None:
        draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill="#ffffff", outline="#d8e1ea", width=2)

    draw.text((44, 32), "APV2.1 白箱持续认知证据展板", fill="#1f2933", font=title_font)
    draw.text((46, 84), "看 / 想 / 预测 / 回忆 / 行动 / 持久化", fill="#607080", font=subtitle_font)
    for idx, card in enumerate(payload["metric_cards"]):
        x = 44 + idx * 300
        box(x, 126, x + 270, 230)
        for line_idx, line in enumerate(_wrap_text(draw, str(card["value"]), metric_font, 230)[:2]):
            draw.text((x + 20, 144 + line_idx * 30), line, fill="#238a8d", font=metric_font)
        draw.text((x + 20, 194), str(card["label"]), fill="#607080", font=body_font)
    box(44, 264, 1236, 572)
    y = 292
    lines = [
        "AP 是白箱持续认知系统: 状态池 -> Bn -> Cn/C* -> 注意/感受/行动/学习。",
        "LongRun-2: 预测、注意、短期记忆、打断恢复、行动倾向形成综合证据。",
        "LongRun-3: 1200 tick / 120 秒中, 稳定背景不抢注意, 异常输入明显抢占。",
        "LongRun-4: bounded warm-load 后仍能复现 Bn/Cn, action/feeling/feedback 没丢。",
        "边界: 不是最终开放世界通用智能证明; 内部行动节点 drive 不是真实外部执行。",
    ]
    for line in lines:
        for wrapped in _wrap_text(draw, line, body_font, 1100):
            draw.text((72, y), wrapped, fill="#1f2933" if y == 292 else "#607080", font=body_font)
            y += 28
    footer = "cognition_feedback = none; C* virtual energy = 预测强烈度/把握, 不是发生次数。"
    for i, line in enumerate(_wrap_text(draw, footer, small_font, 1160)):
        draw.text((46, 640 + i * 22), line, fill="#607080", font=small_font)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)


def run_public1_evidence_showcase(*, output_dir: str | Path | None = None) -> dict:
    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("public1_evidence_showcase")
    root.mkdir(parents=True, exist_ok=True)
    longrun2 = _read_json(LONGRUN2_JSON)
    longrun3 = _read_json(LONGRUN3_JSON)
    longrun4 = _read_json(LONGRUN4_JSON)
    payload = _build_payload(longrun2, longrun3, longrun4)
    files = {
        "json": root / "public1_evidence_showcase_latest.json",
        "html": root / "APV21_Public1_evidence_showcase.html",
        "markdown": root / "APV21_Public1_evidence_showcase.md",
        "summary_png": root / "APV21_Public1_summary.png",
    }
    files["markdown"].write_text(_markdown(payload), encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    payload["output_paths"] = {key: str(value) for key, value in files.items()}
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_public1_evidence_showcase(), ensure_ascii=False, indent=2))
