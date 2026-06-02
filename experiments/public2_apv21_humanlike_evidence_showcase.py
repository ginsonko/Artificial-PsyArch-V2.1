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
LONGRUN5_JSON = ROOT / "experiments" / "longrun5_temporal_applicability_dashboard" / "longrun5_temporal_applicability_latest.json"


BAD_ENCODING_MARKERS = ("???", "涓", "锟")


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _artifact_href(folder: str, filename: str) -> str:
    return f"../{folder}/{filename}"


def _source_passed(*sources: dict) -> bool:
    return all(bool(source.get("passed", False)) for source in sources)


def _source_feedback_none(*sources: dict) -> bool:
    return all(str(source.get("cognition_feedback", "")) == "none" for source in sources)


def _metric_cards(longrun2: dict, longrun3: dict, longrun4: dict, longrun5: dict) -> list[dict]:
    lr2 = dict(longrun2.get("summary", {}) or {})
    lr3 = dict(longrun3.get("aggregate", {}) or {})
    lr4 = dict(longrun4.get("summary", {}) or {})
    lr5 = dict(longrun5.get("summary", {}) or {})
    return [
        {
            "label": "综合能力代表项",
            "value": f"{lr2.get('capabilities_passed', 0)} / {lr2.get('capability_count', 0)}",
            "note": "LongRun-2: 预测、短期记忆、行动倾向、草稿闭合",
            "source": "LongRun-2",
        },
        {
            "label": "连续拟人时间",
            "value": f"{lr3.get('total_ticks', 0)} tick / {lr3.get('total_duration_seconds', 0)}s",
            "note": "LongRun-3: 分钟级长 episode",
            "source": "LongRun-3",
        },
        {
            "label": "平均异常抢占增益",
            "value": str(lr3.get("avg_attention_capture_gain", 0)),
            "note": "稳定熟悉背景 vs 异常输入",
            "source": "LongRun-3",
        },
        {
            "label": "持久化一致性",
            "value": f"{lr4.get('conditions_passed', 0)} / {lr4.get('conditions_total', 0)}",
            "note": "LongRun-4: bounded warm-load 与 replay",
            "source": "LongRun-4",
        },
        {
            "label": "旧创伤适用性下降",
            "value": str(lr5.get("trauma_temporal_drop", 0)),
            "note": "LongRun-5: 时间抚平创伤",
            "source": "LongRun-5",
        },
    ]


def _capability_cards(longrun2: dict) -> list[dict]:
    cards = []
    for cap in list(longrun2.get("capabilities", []) or []):
        if not isinstance(cap, dict):
            continue
        cards.append(
            {
                "id": str(cap.get("capability_id", "") or ""),
                "title": str(cap.get("title", "") or ""),
                "plain": str(cap.get("plain_explanation", "") or ""),
                "philosophy": str(cap.get("philosophy", "") or ""),
                "boundary": str(cap.get("does_not_prove", "") or ""),
                "passed": bool(cap.get("passed", False)),
                "metrics": dict(cap.get("metrics", {}) or {}),
            }
        )
    return cards


def _evidence_stories(longrun2: dict, longrun3: dict, longrun4: dict, longrun5: dict) -> list[dict]:
    lr2 = dict(longrun2.get("summary", {}) or {})
    lr3 = dict(longrun3.get("aggregate", {}) or {})
    lr4_recording = dict(longrun4.get("recording_probe", {}) or {})
    lr4_postgres = dict(longrun4.get("postgres", {}) or {})
    lr5 = dict(longrun5.get("summary", {}) or {})
    refresher = dict(longrun5.get("refresher_handfeel", {}) or {})
    before = dict((refresher.get("before", {}) or {}).get("top", {}) or {})
    after = dict((refresher.get("after", {}) or {}).get("top", {}) or {})
    return [
        {
            "id": "loop",
            "title": "证据一: 预测、注意、短期记忆和行动倾向开始闭环",
            "plain": "可以把它理解成 AP 已经不只是看见输入后吐一个结果, 而是会在状态池里形成预期、注意、短期回想和行动倾向的组合反应。",
            "philosophy": "这对应 AP 的主链: 状态池召回 Bn, 形成 Cn/C*, 再让认知压、感受、行动 drive 和反馈学习共同塑形下一步。所有 SA 都是一等公民。",
            "evidence": f"LongRun-2 代表能力 {lr2.get('capabilities_passed', 0)} / {lr2.get('capability_count', 0)} 通过。",
            "artifact": _artifact_href("longrun2_integrated_evidence", "APV21_LongRun2_integrated_evidence.html"),
        },
        {
            "id": "attention",
            "title": "证据二: 熟悉环境不抢注意, 异常会把视线拉过去",
            "plain": "稳定、熟悉、没有明显认知压的背景可以被放在后面; 当画面出现意外变化时, 注意力更容易被抢占, 安静后又能继续之前的思路。",
            "philosophy": "这不是单 tick 反射, 而是 1 tick ~= 0.1s 的连续窗口趋势。人类也是在 5-10 tick 甚至更长时间里逐步形成注意转移。",
            "evidence": f"{lr3.get('episode_count', 0)} 个 episode, {lr3.get('total_ticks', 0)} tick, 平均异常抢占增益 {lr3.get('avg_attention_capture_gain', 0)}。",
            "artifact": _artifact_href("longrun3_long_episode_dashboard", "APV21_LongRun3_long_episode_dashboard.html"),
        },
        {
            "id": "persistence",
            "title": "证据三: 经验保存后, 新 runtime 还能 warm-load 想起来",
            "plain": "AP 不需要把全部历史塞进内存。它可以从权威持久化层加载有限热窗口, 重新召回 cue/context, 并继续预测 outcome。",
            "philosophy": "长期历史属于持久化层, runtime 保留当前工作窗口。这样更接近人类按需回忆, 也更适合弱设备和大规模数据。",
            "evidence": f"warm loaded={dict(lr4_recording.get('warm_load', {}) or {}).get('loaded', 0)}, PostgreSQL 状态={lr4_postgres.get('real_postgres_status', '')}。",
            "artifact": _artifact_href("longrun4_persistence_replay_dashboard", "APV21_LongRun4_persistence_replay_dashboard.html"),
        },
        {
            "id": "time",
            "title": "证据四: 时间抚平创伤, 新回忆覆盖, 复健找回手感",
            "plain": "旧记忆没有被删掉, 只是随着时间和新经验参与竞争时影响力变淡。最近复健过的经验更容易被想起, 像人类找回手感。",
            "philosophy": "时间适用性是 Bn/Cn/action consequence 的前置评分系数, 不是硬过滤。它调制把握、情绪和行动后果压力, 但不破坏所有 SA 一等公民的状态场哲学。",
            "evidence": f"旧创伤适用性下降 {lr5.get('trauma_temporal_drop', 0)}, 新回忆权重增长 {lr5.get('new_memory_weight_gain', 0)}, 旧惩罚压制下降 {lr5.get('old_punishment_suppression_drop', 0)}, 复健后 top Bn: {after.get('source_text', '') or 'recent refresher'}。",
            "artifact": _artifact_href("longrun5_temporal_applicability_dashboard", "APV21_LongRun5_temporal_applicability_dashboard.html"),
            "extra": {
                "before_top": before.get("source_text", ""),
                "after_top": after.get("source_text", ""),
                "old_punishment_suppression_drop": lr5.get("old_punishment_suppression_drop", 0),
            },
        },
    ]


def _faq() -> list[dict]:
    return [
        {
            "question": "AP 是什么?",
            "answer": "AP 是一个白箱持续认知闭环系统。它每个 tick 接收输入, 放进状态池, 召回相似历史 Bn, 形成后继预测 Cn/C*, 再让注意、认知感受、情绪、行动 drive 和反馈学习共同影响下一步。",
        },
        {
            "question": "AP 是不是 Transformer?",
            "answer": "不是 Transformer。AP 当前不是靠预训练权重一次性生成答案的语言模型, 而是用状态池、白箱记忆、预测、认知压、行动和反馈形成持续认知。它可以和 Transformer/LLM 互补, 例如让 LLM 做语言辅助或教师。",
        },
        {
            "question": "AP 是不是纯规则系统?",
            "answer": "不是纯规则系统。当前原型仍有先天规则和工程脚手架, 但关键能力来自状态池、召回、预测、认知压、行动后果学习和长期经验竞争。规则更像本能、接口和教育脚手架, 不是全部结果的手写 if-else。",
        },
        {
            "question": "AP 有没有泛化能力?",
            "answer": "当前证据支持泛化雏形, 不是最终开放世界泛化证明。AP 的泛化来自多模态、行动、感受、反馈在统一状态场中的统计相似和经验迁移, 需要在稳定任务环境中持续学习和验证。",
        },
        {
            "question": "低算力为什么可能成立?",
            "answer": "AP 是持续 tick 系统, 每 tick 只做固定预算的增量处理。状态池保留当前认知结果, 长期历史在持久化层, runtime 只 warm-load 有界热窗口, 召回也以局部候选和索引组合为主, 不默认全库扫描。",
        },
        {
            "question": "Public-2 会不会反过来影响 AP?",
            "answer": "不会。Public-2 是只读证据展板, 固定 cognition_feedback = none, 不写回 runtime、状态池、记忆、行动器或学习层。",
        },
    ]


def _proves() -> list[str]:
    return [
        "APV2.1 已有一组可复查的白箱证据, 展示预测、注意、短期记忆、打断恢复、行动倾向、持久化 replay 和时间适用性调制可以组合成认知闭环雏形。",
        "稳定熟悉背景不一定抢注意, 异常输入更容易抢占; 这支持拟人的不注意/注意抢占梯度, 而不是机械单 tick 反射。",
        "旧记忆不会被删除, 但时间、新经验和后果反馈会改变它对当前认知与行动 drive 的影响力。",
        "Public-2 自身不改变 AP, 只是把 LongRun-2/3/4/5 的已通过证据整理成公开可读形式。",
    ]


def _does_not_prove() -> list[str]:
    return [
        "不是最终开放世界通用智能证明。",
        "不是小时级/天级真实连续生命体长跑; LongRun-5 是按真实 tick 尺度做天/月稀疏采样。",
        "内部行动节点 drive, 不是真实 OS/鼠标键盘外部执行。",
        "真实 PostgreSQL 未配置时是环境边界; Recording persistence 已验证持久化契约和 bounded warm-load 语义。",
        "当前原型仍有先天规则和工程脚手架, 不能说成已经完全无脚手架自发展。",
    ]


def _build_payload(longrun2: dict, longrun3: dict, longrun4: dict, longrun5: dict) -> dict:
    metrics = _metric_cards(longrun2, longrun3, longrun4, longrun5)
    capabilities = _capability_cards(longrun2)
    stories = _evidence_stories(longrun2, longrun3, longrun4, longrun5)
    source_passed = {
        "longrun2": bool(longrun2.get("passed", False)),
        "longrun3": bool(longrun3.get("passed", False)),
        "longrun4": bool(longrun4.get("passed", False)),
        "longrun5": bool(longrun5.get("passed", False)),
    }
    source_feedback = {
        "longrun2": str(longrun2.get("cognition_feedback", "")),
        "longrun3": str(longrun3.get("cognition_feedback", "")),
        "longrun4": str(longrun4.get("cognition_feedback", "")),
        "longrun5": str(longrun5.get("cognition_feedback", "")),
    }
    pass_conditions = {
        "longrun_sources_passed": all(source_passed.values()),
        "longrun_sources_read_only": all(value == "none" for value in source_feedback.values()),
        "metric_cards_present": len(metrics) == 5,
        "capability_cards_present": len(capabilities) >= 5,
        "story_sections_present": len(stories) == 4,
        "longrun5_temporal_metrics_present": all(
            key in dict(longrun5.get("summary", {}) or {})
            for key in ("trauma_temporal_drop", "new_memory_weight_gain", "old_punishment_suppression_drop")
        ),
        "public_boundaries_present": True,
        "cognition_feedback_none": True,
    }
    return {
        "schema_id": "public2_apv21_humanlike_evidence_showcase/v1",
        "cognition_feedback": "none",
        "source_paths": {
            "longrun2": str(LONGRUN2_JSON),
            "longrun3": str(LONGRUN3_JSON),
            "longrun4": str(LONGRUN4_JSON),
            "longrun5": str(LONGRUN5_JSON),
        },
        "source_passed": source_passed,
        "source_cognition_feedback": source_feedback,
        "metric_cards": metrics,
        "capability_cards": capabilities,
        "story_sections": stories,
        "public_faq": _faq(),
        "proves": _proves(),
        "does_not_prove": _does_not_prove(),
        "core_philosophy": [
            "1 tick ~= 0.1s, 拟人行为看趋势窗口, 不是单 tick 反射。",
            "C* virtual energy = 预测强烈度/把握, 不是发生次数。",
            "所有 SA 都是一等公民: 外界输入、行动、感受、情绪、反馈和控制节点都可进入统一状态场。",
            "state_field_items 是主 Bn 召回视图; trace 只是解释和审计, 不硬排除。",
        ],
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }


def _evidence_map_svg(payload: dict) -> str:
    # The SVG is a report asset only. It visualizes the evidence chain without
    # feeding anything back into AP cognition.
    width = 1200
    height = 680
    colors = ["#238a8d", "#4f7cac", "#b1782c", "#cf6048"]
    stories = payload["story_sections"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfcfd"/>',
        '<text x="44" y="48" font-size="28" font-family="Segoe UI, Arial" fill="#1f2933">APV2.1 四类拟人证据地图</text>',
        '<text x="44" y="78" font-size="15" font-family="Segoe UI, Arial" fill="#607080">只读展示: cognition_feedback = none; 证据来自 LongRun-2/3/4/5。</text>',
    ]
    x0 = 70
    y0 = 126
    box_w = 250
    box_h = 260
    gap = 34
    for idx, story in enumerate(stories):
        x = x0 + idx * (box_w + gap)
        color = colors[idx % len(colors)]
        parts.append(f'<rect x="{x}" y="{y0}" width="{box_w}" height="{box_h}" rx="12" fill="#ffffff" stroke="{color}" stroke-width="3"/>')
        parts.append(f'<circle cx="{x + 28}" cy="{y0 + 32}" r="13" fill="{color}"/>')
        parts.append(f'<text x="{x + 23}" y="{y0 + 38}" font-size="16" font-family="Segoe UI, Arial" fill="#ffffff">{idx + 1}</text>')
        title = str(story["title"]).replace("证据一: ", "").replace("证据二: ", "").replace("证据三: ", "").replace("证据四: ", "")
        title_lines = _svg_wrap(title, 14)
        for line_idx, line in enumerate(title_lines[:3]):
            parts.append(f'<text x="{x + 52}" y="{y0 + 32 + line_idx * 21}" font-size="16" font-weight="700" font-family="Segoe UI, Arial" fill="#1f2933">{_html_escape(line)}</text>')
        for line_idx, line in enumerate(_svg_wrap(str(story["plain"]), 18)[:5]):
            parts.append(f'<text x="{x + 20}" y="{y0 + 108 + line_idx * 24}" font-size="14" font-family="Segoe UI, Arial" fill="#607080">{_html_escape(line)}</text>')
        parts.append(f'<text x="{x + 20}" y="{y0 + 236}" font-size="13" font-family="Segoe UI, Arial" fill="{color}">{_html_escape(story["artifact"].split("/")[1])}</text>')
        if idx < len(stories) - 1:
            ax = x + box_w
            ay = y0 + box_h // 2
            nx = x + box_w + gap
            parts.append(f'<line x1="{ax + 4}" y1="{ay}" x2="{nx - 18}" y2="{ay}" stroke="#b7c3ce" stroke-width="3" stroke-linecap="round"/>')
            parts.append(f'<path d="M {nx - 18} {ay - 7} L {nx - 4} {ay} L {nx - 18} {ay + 7}" fill="none" stroke="#b7c3ce" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    footer = "C* virtual energy = 预测强烈度/把握, 不是发生次数; 所有 SA 都是一等公民。"
    parts.append('<rect x="70" y="452" width="1060" height="132" rx="12" fill="#ffffff" stroke="#d8e1ea"/>')
    for line_idx, line in enumerate(_svg_wrap(footer, 58)[:3]):
        parts.append(f'<text x="96" y="{492 + line_idx * 30}" font-size="18" font-family="Segoe UI, Arial" fill="#1f2933">{_html_escape(line)}</text>')
    parts.append('<text x="96" y="560" font-size="14" font-family="Segoe UI, Arial" fill="#607080">边界: 不是最终开放世界通用智能证明; 内部行动节点 drive, 不是真实 OS/鼠标键盘外部执行。</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _svg_wrap(text: str, width: int) -> list[str]:
    rows: list[str] = []
    current = ""
    for char in str(text):
        if len(current) >= width and char not in " ,，。":
            rows.append(current)
            current = char
        else:
            current += char
    if current:
        rows.append(current)
    return rows


def _html(payload: dict) -> str:
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    metrics = "\n".join(
        f"""
        <article class="metric">
          <b>{_html_escape(card["value"])}</b>
          <span>{_html_escape(card["label"])}</span>
          <small>{_html_escape(card["note"])}</small>
        </article>
        """
        for card in payload["metric_cards"]
    )
    stories = "\n".join(
        f"""
        <article class="story" id="{_html_escape(story["id"])}">
          <h3>{_html_escape(story["title"])}</h3>
          <p><strong>小白解释</strong>: {_html_escape(story["plain"])}</p>
          <p><strong>哲学解释</strong>: {_html_escape(story["philosophy"])}</p>
          <p><strong>证据</strong>: {_html_escape(story["evidence"])}</p>
          <a href="{_html_escape(story["artifact"])}">打开原始仪表盘</a>
        </article>
        """
        for story in payload["story_sections"]
    )
    capabilities = "\n".join(
        f"""
        <article class="cap">
          <span class="status">{'通过' if cap["passed"] else '未通过'}</span>
          <h3>{_html_escape(cap["title"])}</h3>
          <p>{_html_escape(cap["plain"])}</p>
          <p class="muted">{_html_escape(cap["philosophy"])}</p>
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
    philosophy = "\n".join(f"<li>{_html_escape(row)}</li>" for row in payload["core_philosophy"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 拟人认知证据总展板</title>
  <style>
    :root {{
      color-scheme: light;
      --bg:#f4f7fa; --panel:#ffffff; --ink:#1f2933; --muted:#607080;
      --line:#d8e1ea; --teal:#238a8d; --blue:#4f7cac; --amber:#b1782c; --red:#cf6048;
    }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.62 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
    main {{ max-width:1240px; margin:0 auto; padding:24px 18px 48px; }}
    header {{ min-height:76vh; display:grid; align-content:center; gap:18px; }}
    h1 {{ margin:0; max-width:960px; font-size:clamp(34px,5vw,66px); line-height:1.05; letter-spacing:0; }}
    h2 {{ margin:0 0 12px; font-size:24px; }}
    h3 {{ margin:0 0 8px; font-size:18px; line-height:1.25; }}
    p {{ margin:0 0 10px; }}
    a {{ color:var(--teal); text-decoration:none; font-weight:700; }}
    img {{ display:block; width:100%; border:1px solid var(--line); border-radius:8px; background:#fbfcfd; }}
    section,.metric,.story,.cap,details {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:16px; }}
    section {{ margin:14px 0; }}
    .lead {{ color:var(--muted); font-size:19px; max-width:900px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:10px; }}
    .metric b {{ display:block; color:var(--teal); font-size:27px; line-height:1.2; overflow-wrap:anywhere; }}
    .metric span {{ display:block; margin-top:4px; font-weight:700; }}
    .metric small,.muted {{ color:var(--muted); }}
    .stories {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; }}
    .caps {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; }}
    .split {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
    .status {{ display:inline-block; margin-bottom:8px; border-radius:999px; padding:3px 9px; background:var(--teal); color:white; font-size:12px; }}
    .callout {{ border-left:5px solid var(--teal); }}
    .limits {{ border-left:5px solid var(--red); }}
    .philosophy {{ border-left:5px solid var(--blue); }}
    details {{ margin:8px 0; }}
    summary {{ font-weight:700; }}
    code {{ background:#edf2f7; padding:1px 4px; border-radius:4px; }}
    @media (max-width:1040px) {{ .metrics {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
    @media (max-width:820px) {{ header {{ min-height:auto; padding:38px 0 18px; }} .metrics,.stories,.caps,.split {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<main>
  <header>
    <div>
      <h1>APV2.1 拟人认知证据总展板</h1>
      <p class="lead">一组只读、可复查的白箱证据: 预测、注意、短期记忆、行动倾向、持久化 replay, 以及时间抚平创伤 / 新回忆覆盖 / 复健找回手感。</p>
    </div>
    <div class="metrics">{metrics}</div>
    <p class="muted">cognition_feedback = none。Public-2 只读取 LongRun-2/3/4/5 产物, 不写回 AP runtime、状态池、记忆、行动器或学习层。</p>
  </header>

  <section class="callout">
    <h2>AP 是什么</h2>
    <p><strong>小白解释</strong>: AP 不是只会一次性回答问题的模型, 更像一个持续运行的白箱心智核心。它会把当前看到、听到、想到、感到、准备做的事放进同一个状态场, 再用经验预测下一步。</p>
    <p><strong>哲学解释</strong>: AP 的主链是状态池 -> Bn -> Cn/C* -> 注意/认知感受/情绪/行动 drive/反馈学习。C* virtual energy = 预测强烈度/把握, 不是发生次数。所有 SA 都是一等公民。</p>
  </section>

  <section class="philosophy">
    <h2>哲学基线</h2>
    <ul>{philosophy}</ul>
  </section>

  <section>
    <h2>四类拟人证据</h2>
    <div class="stories">{stories}</div>
  </section>

  <section>
    <h2>证据地图</h2>
    <img src="public2_evidence_map.svg" alt="APV2.1 四类拟人证据地图" />
  </section>

  <section>
    <h2>LongRun-2 能力地图</h2>
    <div class="caps">{capabilities}</div>
  </section>

  <section>
    <h2>小白常见问题</h2>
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
    <h2>公开展示边界</h2>
    <p>这不是最终开放世界通用智能证明。当前原型仍有先天规则和工程脚手架, 但它们不是全部能力来源; AP 的关键是状态池、召回、预测、认知压、反馈学习和行动闭环。</p>
    <p>内部行动节点 drive, 不是真实 OS/鼠标键盘外部执行。真实 PostgreSQL 未配置时是环境边界; Recording persistence 已验证持久化契约和 bounded warm-load 语义。</p>
  </section>
</main>
<script type="application/json" id="payload">{data_json}</script>
</body>
</html>
"""


def _markdown(payload: dict) -> str:
    metrics = "\n".join(f"| {row['source']} | {row['label']} | {row['value']} | {row['note']} |" for row in payload["metric_cards"])
    stories = "\n".join(f"| {row['title']} | {row['plain']} | {row['evidence']} |" for row in payload["story_sections"])
    faq = "\n".join(f"### {row['question']}\n\n{row['answer']}\n" for row in payload["public_faq"])
    proves = "\n".join(f"- {row}" for row in payload["proves"])
    limits = "\n".join(f"- {row}" for row in payload["does_not_prove"])
    philosophy = "\n".join(f"- {row}" for row in payload["core_philosophy"])
    return f"""# APV2.1 拟人认知证据总展板

## 一句话结论

Public-2 把 LongRun-2/3/4/5 的已通过证据整合成一份面向路人的只读总展板: APV2.1 当前已经能展示预测、注意、短期记忆、行动倾向、持久化 replay 和时间适用性调制的拟人认知闭环雏形。

`cognition_feedback = none`

## 小白解释

AP 不是只会一次性回答问题的模型, 更像一个持续运行的白箱心智核心。它会把当前看到、听到、想到、感到、准备做的事放进同一个状态场, 再用经验预测下一步。

## 哲学解释

AP 的主链是状态池 -> Bn -> Cn/C* -> 注意/认知感受/情绪/行动 drive/反馈学习。C* virtual energy = 预测强烈度/把握, 不是发生次数。所有 SA 都是一等公民。

## 哲学基线

{philosophy}

## 关键指标

| 来源 | 指标 | 数值 | 说明 |
| --- | --- | --- | --- |
{metrics}

## 四类拟人证据

| 证据 | 小白解释 | 指标 |
| --- | --- | --- |
{stories}

## 证据地图

![Public-2 证据地图](public2_evidence_map.svg)

## 小白常见问题

{faq}

## 证明了什么

{proves}

## 没证明什么

{limits}

## 公开展示边界

这不是最终开放世界通用智能证明。当前原型仍有先天规则和工程脚手架, 但它们不是全部能力来源; AP 的关键是状态池、召回、预测、认知压、反馈学习和行动闭环。

内部行动节点 drive, 不是真实 OS/鼠标键盘外部执行。真实 PostgreSQL 未配置时是环境边界; Recording persistence 已验证持久化契约和 bounded warm-load 语义。
"""


def _summary_png(payload: dict, output_path: Path) -> None:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1280, 720), "#f4f7fa")
    draw = ImageDraw.Draw(img)
    title_font = _summary_font(38)
    subtitle_font = _summary_font(20)
    body_font = _summary_font(17)
    small_font = _summary_font(15)
    metric_font = _summary_font(28)

    def box(x0: int, y0: int, x1: int, y1: int, outline: str = "#d8e1ea") -> None:
        draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill="#ffffff", outline=outline, width=2)

    draw.text((44, 32), "APV2.1 拟人认知证据总展板", fill="#1f2933", font=title_font)
    draw.text((46, 84), "预测 / 注意 / 短期记忆 / 行动倾向 / 持久化 / 时间适用性", fill="#607080", font=subtitle_font)

    for idx, card in enumerate(payload["metric_cards"][:5]):
        x = 44 + idx * 240
        box(x, 124, x + 220, 230)
        for line_idx, line in enumerate(_wrap_text(draw, str(card["value"]), metric_font, 180)[:2]):
            draw.text((x + 18, 142 + line_idx * 30), line, fill="#238a8d", font=metric_font)
        for line_idx, line in enumerate(_wrap_text(draw, str(card["label"]), small_font, 180)[:2]):
            draw.text((x + 18, 194 + line_idx * 19), line, fill="#607080", font=small_font)

    box(44, 264, 1236, 574)
    lines = [
        "小白解释: AP 不是一次性生成答案, 而是持续运行的白箱认知闭环。",
        "哲学解释: 状态池 -> Bn -> Cn/C* -> 注意/感受/行动 drive/反馈学习。",
        "LongRun-5 新增证据: 时间抚平创伤、新回忆覆盖、复健找回手感、旧惩罚 drive 恢复。",
        "C* virtual energy = 预测强烈度/把握, 不是发生次数。所有 SA 都是一等公民。",
        "边界: 不是最终开放世界通用智能证明; 内部行动节点 drive, 不是真实 OS/鼠标键盘外部执行。",
    ]
    y = 296
    for line in lines:
        for wrapped in _wrap_text(draw, line, body_font, 1100):
            draw.text((72, y), wrapped, fill="#1f2933" if y < 330 else "#607080", font=body_font)
            y += 30

    foot = "cognition_feedback = none; Public-2 只读取 LongRun-2/3/4/5, 不写回 AP runtime。"
    for i, line in enumerate(_wrap_text(draw, foot, small_font, 1160)):
        draw.text((46, 640 + i * 22), line, fill="#607080", font=small_font)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)


def run_public2_apv21_humanlike_evidence_showcase(*, output_dir: str | Path | None = None) -> dict:
    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("public2_apv21_humanlike_evidence_showcase")
    root.mkdir(parents=True, exist_ok=True)
    longrun2 = _read_json(LONGRUN2_JSON)
    longrun3 = _read_json(LONGRUN3_JSON)
    longrun4 = _read_json(LONGRUN4_JSON)
    longrun5 = _read_json(LONGRUN5_JSON)
    payload = _build_payload(longrun2, longrun3, longrun4, longrun5)
    files = {
        "json": root / "public2_apv21_humanlike_evidence_latest.json",
        "html": root / "APV21_Public2_humanlike_evidence_showcase.html",
        "markdown": root / "APV21_Public2_humanlike_evidence_showcase.md",
        "evidence_map": root / "public2_evidence_map.svg",
        "summary_png": root / "APV21_Public2_summary.png",
    }
    files["evidence_map"].write_text(_evidence_map_svg(payload), encoding="utf-8")
    files["markdown"].write_text(_markdown(payload), encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    payload["output_paths"] = {key: str(value) for key, value in files.items()}
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_public2_apv21_humanlike_evidence_showcase(), ensure_ascii=False, indent=2))
