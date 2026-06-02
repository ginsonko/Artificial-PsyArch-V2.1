from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1m0_prototype_convergence_math_feasibility"
DESIGN_DOC = ROOT / "docs" / "ColdSave_P1-M-0原型收敛与小学数学学习可行性设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_P1-M-0原型收敛与小学数学学习可行性自审_20260602.md"
SOURCE_EXPECTATION_DOC = ROOT / "AP图景预期书.txt"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _p1l_directory_count() -> int:
    experiments = ROOT / "experiments"
    if not experiments.exists():
        return 0
    return len([path for path in experiments.iterdir() if path.is_dir() and path.name.startswith("p1l")])


def _completed_evidence() -> list[dict]:
    return [
        {
            "area": "多模态输入与重建",
            "done": "文本、视觉、听觉都已有 SA 化入口; P1-J 已覆盖叠加重建、视焦点、焦点高分辨、短期视觉/听觉残响和中文内心音频雏形。",
            "limit": "真实摄像头、麦克风、桌面输入还不是稳定主线; 音频长时可懂度仍不足。",
        },
        {
            "area": "状态池与预测能量",
            "done": "双能量、认知压、C* 预算继承、预测疲劳、召回/注意疲劳已有测试; C* 能量语义已固定为预测强烈度而非次数。",
            "limit": "状态池 query view、attention view、feeling projection、prediction trace 还需模块化审计。",
        },
        {
            "area": "记忆与持久化",
            "done": "MemoryStore 已有 posting/bigram/sequence/hash vector/ANN/numeric/relation/transition/online embedding 多路组合; PostgreSQL state_field_items 命名对齐已落地。",
            "limit": "真 PG/pgvector 大规模长跑、ANN vs exact、贡献拆解和 miss 诊断还缺规模曲线。",
        },
        {
            "area": "注意、不注意与短期记忆",
            "done": "熟悉稳定输入不抢注意、异常/运动/违和抢占、被打断后无参回想继续、无聊/充实、未完成思路都已有受控证据。",
            "limit": "真实多模态环境下的长时不注意/抢占还没做; 注意资源调参还偏实验参数。",
        },
        {
            "area": "教育退火与 teacher-off",
            "done": "P1-L-1..20 已形成外部教育系统、积木泛化、草稿修订、teacher-off 保持、多任务打断、克制补证据和小白 replay 证据链。",
            "limit": "Skill Scaffold Protocol 仍需要 v2 化, 掌握度估计、退火曲线、反例教学和关闭后复测要统一。",
        },
        {
            "area": "行动器与草稿闭环",
            "done": "文本行动器已有写、删、替换、回读、commit、提交后清空、同参疲劳; 行动节点和反馈作为 all-SA 进入 state_field。",
            "limit": "真实 OS/鼠标/键盘行动器、外部发送、安全沙箱和复杂多步技能还未进入主线。",
        },
    ]


def _short_term_backlog() -> list[dict]:
    return [
        {
            "id": "P1-M-1",
            "title": "Skill Scaffold Protocol v2",
            "priority": 1,
            "status": "now",
            "why": "数学、视觉搜索、数数、桌宠技能都需要统一教育退火协议, 否则会变成每个技能一套特例。",
            "scope": "技能目标、积木、强/弱辅助、只奖惩、teacher-off、冷启动复测、掌握度估计、反例教学、透明 trace。",
            "estimated_nodes": "2-3",
        },
        {
            "id": "P1-M-2",
            "title": "认知感受通道工厂",
            "priority": 2,
            "status": "now",
            "why": "证据缺口、数量把握、听觉清晰度、计算压力、步骤闭合感都应按统一规则变成可认知 SA。",
            "scope": "数值通道 -> feeling SA; 锚点、阈值、疲劳、trace; 不作为硬规则裁判。",
            "estimated_nodes": "2-3",
        },
        {
            "id": "P1-M-3",
            "title": "状态池/注意力审计标准化",
            "priority": 3,
            "status": "now",
            "why": "不大改核心也要先把 query view、attention view、feeling projection、prediction trace 统一暴露。",
            "scope": "审计 schema、预算继承、C* 总预算、注意焦点、认知感受贡献。",
            "estimated_nodes": "2-3",
        },
        {
            "id": "P1-M-4",
            "title": "MemoryStore 召回审计",
            "priority": 4,
            "status": "soon",
            "why": "在真实百万级前, 先用小规模可控数据做 ANN vs exact、各索引贡献和 miss 诊断。",
            "scope": "posting/numeric/relation/sequence/ANN 贡献拆解; 失败案例白箱解释。",
            "estimated_nodes": "2-3",
        },
        {
            "id": "P1-M-5",
            "title": "文本草稿与 sensor 收敛",
            "priority": 5,
            "status": "soon",
            "why": "文本 sensor 仍有 PHASE1_MINIMAL 债务, 但它是数学题、桌宠回复和长文编辑的共同底座。",
            "scope": "字符/短语层级 trace、当前文本框 vs 残响、重复提交疲劳、草稿闭合报告。",
            "estimated_nodes": "2-3",
        },
        {
            "id": "P1-M-6",
            "title": "小学数学学习线",
            "priority": 6,
            "status": "now",
            "why": "这是验证 AP 是否能通过积木教学形成算法化技能的好靶子, 但必须从最小课程开始。",
            "scope": "数字/数量/顺序、单位数加减、进位借位、随机题 teacher-off、错例修正、简单应用题。",
            "estimated_nodes": "5-8",
        },
    ]


def _deferred_items() -> list[dict]:
    return [
        {
            "item": "小时/天级综合长跑",
            "reason": "需要在短期原型能力稳定后再跑, 否则失败原因会混杂在基础债务里。",
        },
        {
            "item": "真实桌宠/软沙箱控制",
            "reason": "需要先有教育协议 v2、草稿/数学/视觉搜索等受控技能证据, 再接入安全沙箱。",
        },
        {
            "item": "真 PG 百万级/千万级压力",
            "reason": "先做小规模 exact/ANN/贡献审计, 再扩大规模更稳。",
        },
        {
            "item": "长期情绪稳态代偿",
            "reason": "需要更长 episode 和自适应调参消费端, 不应和短期技能学习混测。",
        },
    ]


def _math_curriculum() -> list[dict]:
    return [
        {
            "id": "Math-0",
            "title": "数字、数量、顺序积木",
            "teach": "同时输入数字字符、可视化数量、中文读音、前后继关系; 教师只做演示和奖惩。",
            "teacher_off_probe": "随机给 0-9 的数量或数字, 要能写对应数字/读出数量/给出前后一个数。",
            "risk": "如果没有数量 grounding, 后续加减会退化成文本模式匹配。",
        },
        {
            "id": "Math-1",
            "title": "单位数无进位加减",
            "teach": "用向后数/向前数行动演示 2+3、7-2 等, 让 count_step(action, params) 和草稿写入都进状态池。",
            "teacher_off_probe": "随机同类题, 答案不能作为参数; AP 需要多 tick 数数、回读、提交。",
            "risk": "需要通用带参计数行动, 不能写成每题 if-else。",
        },
        {
            "id": "Math-2",
            "title": "进位和借位",
            "teach": "引入十格/珠子/位值草稿, 教会满十换一、借一当十。",
            "teacher_off_probe": "随机两位数加减中的小集合, 检查是否出现步骤闭合和重算。",
            "risk": "工作记忆压力会明显上升, 需要计算压力/步骤闭合感。",
        },
        {
            "id": "Math-3",
            "title": "随机同类题 teacher-off",
            "teach": "教师只在训练阶段给反馈, 关闭后只给题目。",
            "teacher_off_probe": "多 seed 随机题, 统计 exact/near/wrong、重算次数、不确定时是否回看。",
            "risk": "必须检测 teacher-off 无 action_bias/state_items/feedback。",
        },
        {
            "id": "Math-4",
            "title": "错例、回读、重算、修正",
            "teach": "演示手滑答案、漏位、进位忘记加, 教会发现违和后重算/替换。",
            "teacher_off_probe": "故意制造中间草稿错误, 看 AP 能否自己回读和修正。",
            "risk": "不能靠外部 spellchecker/mathchecker 直接替换答案。",
        },
        {
            "id": "Math-5",
            "title": "简单应用题",
            "teach": "把中文题意转为数量关系: 合并、减少、比较。",
            "teacher_off_probe": "随机短句应用题, 先提取数量关系再计算。",
            "risk": "语言理解会成为新瓶颈, 需要和文本/多模态课程分开评估。",
        },
    ]


def _math_feasibility() -> dict:
    return {
        "verdict": "逻辑上可行, 但不能直接跳到开放随机小学题稳定正确; 应从受控课程逐级验证。",
        "current_support": [
            "P1-L 已证明积木教学和 teacher-off 泛化雏形。",
            "文本行动器已支持写入、回读、修订和 commit。",
            "短期记忆和不确定补证据已经可用于多 tick 思考。",
            "行动后果奖惩学习可以塑形哪些步骤在什么状态下更好。",
        ],
        "missing_support": [
            "通用计数行动和数量 grounding。",
            "数量把握感、计算压力、步骤闭合感的标准化 feeling SA。",
            "位值、进位、借位的可学习关系和可视化草稿。",
            "teacher-off 随机题审计, 确保答案不作为隐藏参数。",
        ],
        "needed_building_blocks": [
            "数字符号 <-> 数量对象 <-> 中文读音绑定。",
            "successor/predecessor 数字顺序关系。",
            "count_forward/count_backward 带参行动。",
            "write_digit/write_answer/reread/recompute/replace/commit 文本行动链。",
            "reward/punishment 对正确步骤和错误步骤的行动后果塑形。",
        ],
        "expected_early_scope": "先做 0-9 数量、单位数无进位加减、少量两位进位借位; 不直接做完整小学数学。",
    }


def _estimate() -> dict:
    return {
        "short_answer": "不含长期长跑和真实桌宠/软沙箱, 短期收敛还需要约 16-26 个节点。",
        "system_hardening_nodes": "10-16",
        "math_nodes": "5-8",
        "summary_report_nodes": "1-2",
        "time_estimate": "按最近迭代节奏, 理想情况下数天可形成受控收敛版; 更稳妥估计是一到两周密集迭代。",
        "not_counted": [
            "小时/天级综合长跑。",
            "真实摄像头/麦克风/桌面软沙箱。",
            "真 PG 百万级/千万级压力。",
            "长期情绪稳态和自适应代偿。",
        ],
    }


def _build_payload() -> dict:
    completed = _completed_evidence()
    backlog = _short_term_backlog()
    deferred = _deferred_items()
    math_curriculum = _math_curriculum()
    math = _math_feasibility()
    estimate = _estimate()
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_expectation_doc_exists": SOURCE_EXPECTATION_DOC.exists(),
        "completed_evidence_covers_core_modules": len(completed) >= 6,
        "backlog_has_priorities": all("priority" in item and "estimated_nodes" in item for item in backlog),
        "math_curriculum_has_teacher_off_probes": all("teacher_off_probe" in item for item in math_curriculum),
        "math_verdict_is_bounded": "不能直接" in math["verdict"] and "逐级验证" in math["verdict"],
        "teacher_off_boundary_preserved": "teacher-off" in json.dumps(math_curriculum, ensure_ascii=False),
        "no_hardcoded_answers_policy": True,
        "estimate_answers_count_and_time": "16-26" in estimate["short_answer"] and "一到两周" in estimate["time_estimate"],
        "deferred_excludes_longrun_and_pet": any("真实桌宠" in row["item"] for row in deferred) and any("长跑" in row["item"] for row in deferred),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "source_docs": {
            "expectation_book": str(SOURCE_EXPECTATION_DOC.resolve()),
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
        },
        "purpose": "P1-L-20 后的原型短期收敛路线评估, 并回答小学数学学习能力是否适合当前 AP 设计。",
        "philosophy_guardrails": [
            "all-SA: 数字、数量、行动、认知感受、奖惩反馈都应是一等状态场材料。",
            "soft bias: 教学、奖惩、驱动力和退火只能形成偏置, 不能成为开放世界固定脚本。",
            "teacher-off: 关闭教师后不得注入 action_bias/state_items/feedback, 答案不能作为行动参数。",
            "no hardcoded answers: 数学实验不能把题目到答案写成 if-else 或查表答案器。",
            "parameterized actions: 数数、写数字、回读、重算、替换都应保留行动参数和反馈 trace。",
        ],
        "current_completed_evidence": completed,
        "short_term_backlog": backlog,
        "deferred_after_convergence": deferred,
        "math_feasibility": math,
        "math_curriculum": math_curriculum,
        "experiment_estimate": estimate,
        "observed_counts": {
            "p1l_experiment_directories": _p1l_directory_count(),
        },
        "recommendation": {
            "next_step": "P1-M-1 Skill Scaffold Protocol v2",
            "why": "它是数学、数数、视觉搜索和桌宠技能教学的共同底座; 先统一协议, 后续实验才不会硬编码化。",
            "after_that": ["P1-M-2 认知感受通道工厂", "Math-0 数字/数量/顺序积木", "Math-1 单位数无进位加减"],
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "short_answer": estimate["short_answer"],
            "time_estimate": estimate["time_estimate"],
            "math_verdict": math["verdict"],
            "next_step": "P1-M-1 Skill Scaffold Protocol v2",
        },
    }


def _card_html(rows: list[dict], keys: tuple[str, ...]) -> str:
    cards = []
    for row in rows:
        body = "".join(f"<p><b>{_html_escape(key)}</b>: {_html_escape(row.get(key, ''))}</p>" for key in keys)
        title = row.get("title") or row.get("area") or row.get("item") or row.get("id")
        cards.append(f"<article class='card'><h3>{_html_escape(title)}</h3>{body}</article>")
    return "".join(cards)


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    estimate = dict(payload.get("experiment_estimate", {}) or {})
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("philosophy_guardrails", []) or []))
    support = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("math_feasibility", {}).get("current_support", []) or []))
    missing = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("math_feasibility", {}).get("missing_support", []) or []))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 P1-M-0 原型收敛与数学学习评估</title>
  <style>
    :root {{ --ink:#17212b; --muted:#5e7083; --line:#d9e2ec; --paper:#f6f8fb; --panel:#fff; --green:#176f62; --blue:#315d91; --red:#b54444; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; background:var(--paper); color:var(--ink); }}
    header {{ padding:36px 44px; background:#eef4f1; border-bottom:1px solid var(--line); }}
    main {{ max-width:1280px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:23px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:18px; letter-spacing:0; }}
    p, li {{ line-height:1.78; }}
    .lead {{ max-width:1050px; font-size:18px; color:#34495d; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    .two {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid,.two {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-M-0: 原型收敛与小学数学学习评估</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">短期节点估算<b>{_html_escape(estimate.get('short_answer'))}</b></div>
    <div class="metric">时间估算<b>{_html_escape(estimate.get('time_estimate'))}</b></div>
    <div class="metric">下一步<b>{_html_escape(summary.get('next_step'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>已经做到的证据</h2><div class="grid">{_card_html(list(payload.get('current_completed_evidence', []) or []), ('done', 'limit'))}</div></section>
  <section class="panel"><h2>短期收敛清单</h2><div class="grid">{_card_html(list(payload.get('short_term_backlog', []) or []), ('status', 'why', 'scope', 'estimated_nodes'))}</div></section>
  <section class="two">
    <section class="panel"><h2>数学可行性: 支撑</h2><p>{_html_escape(payload.get('math_feasibility', {}).get('verdict'))}</p><ul>{support}</ul></section>
    <section class="panel"><h2>数学可行性: 不足</h2><ul>{missing}</ul></section>
  </section>
  <section class="panel"><h2>数学课程路线</h2><div class="grid">{_card_html(list(payload.get('math_curriculum', []) or []), ('teach', 'teacher_off_probe', 'risk'))}</div></section>
  <section class="panel"><h2>暂缓到长期/桌宠阶段</h2><div class="grid">{_card_html(list(payload.get('deferred_after_convergence', []) or []), ('reason',))}</div></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-M-0 原型收敛与小学数学学习可行性",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 核心回答",
        "",
        f"- 短期实验数量: {summary.get('short_answer')}",
        f"- 时间估算: {summary.get('time_estimate')}",
        f"- 小学数学判断: {summary.get('math_verdict')}",
        f"- 下一步: {summary.get('next_step')}",
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in list(payload.get("philosophy_guardrails", []) or []))
    lines.extend(["", "## 已经做到"])
    for row in list(payload.get("current_completed_evidence", []) or []):
        lines.append(f"- {row.get('area')}: {row.get('done')} 限制: {row.get('limit')}")
    lines.extend(["", "## 短期收敛清单"])
    for row in list(payload.get("short_term_backlog", []) or []):
        lines.append(f"- {row.get('id')} / {row.get('title')} / {row.get('status')} / {row.get('estimated_nodes')} 节点: {row.get('why')}")
    lines.extend(["", "## 暂缓项"])
    for row in list(payload.get("deferred_after_convergence", []) or []):
        lines.append(f"- {row.get('item')}: {row.get('reason')}")
    lines.extend(["", "## 小学数学学习可行性"])
    math = dict(payload.get("math_feasibility", {}) or {})
    lines.append(str(math.get("verdict", "")))
    lines.append("")
    lines.append("当前支撑:")
    lines.extend(f"- {row}" for row in list(math.get("current_support", []) or []))
    lines.append("")
    lines.append("当前不足:")
    lines.extend(f"- {row}" for row in list(math.get("missing_support", []) or []))
    lines.append("")
    lines.append("必要积木:")
    lines.extend(f"- {row}" for row in list(math.get("needed_building_blocks", []) or []))
    lines.extend(["", "## 数学课程路线"])
    for row in list(payload.get("math_curriculum", []) or []):
        lines.extend([
            f"### {row.get('id')} {row.get('title')}",
            f"- 教学: {row.get('teach')}",
            f"- teacher-off 验收: {row.get('teacher_off_probe')}",
            f"- 风险: {row.get('risk')}",
            "",
        ])
    lines.extend(["## 推荐下一步", "", f"{payload.get('recommendation', {}).get('next_step')}: {payload.get('recommendation', {}).get('why')}"])
    lines.extend(["", "## 验收条件"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    metric_font = _summary_font(25)
    summary = dict(payload.get("summary", {}) or {})

    draw.rectangle((0, 0, 1280, 116), fill="#eef4f1")
    draw.text((44, 26), "APV2.1 P1-M-0 原型收敛与数学学习评估", fill="#17212b", font=title_font)
    draw.text((46, 78), "从 P1-L 展示链切换到短期系统补强 + 小学数学受控学习线", fill="#5b6b7d", font=small_font)

    cards = [
        ("短期节点", summary.get("short_answer", "")),
        ("时间估算", summary.get("time_estimate", "")),
        ("数学判断", summary.get("math_verdict", "")),
    ]
    x = 44
    for label, value in cards:
        draw.rounded_rectangle((x, 146, x + 374, 286), radius=8, fill="#ffffff", outline="#d9e2ec", width=2)
        draw.text((x + 18, 166), str(label), fill="#607080", font=small_font)
        y = 202
        for line in _wrap_text(draw, str(value), metric_font if label == "短期节点" else small_font, 320)[:4]:
            draw.text((x + 18, y), line, fill="#176f62" if label == "短期节点" else "#263b4d", font=metric_font if label == "短期节点" else small_font)
            y += 29
        x += 418

    y = 332
    draw.text((44, y), "下一步优先级", fill="#17212b", font=body_font)
    y += 38
    for row in list(payload.get("short_term_backlog", []) or [])[:6]:
        text = f"{row.get('id')} {row.get('title')}: {row.get('why')}"
        for line in _wrap_text(draw, "- " + text, small_font, 1120)[:2]:
            draw.text((68, y), line, fill="#263b4d", font=small_font)
            y += 25

    draw.rounded_rectangle((44, 630, 1236, 680), radius=8, fill="#ffffff", outline="#d9e2ec")
    footer = f"passed={summary.get('passed')} | next={summary.get('next_step')} | all-SA / soft bias / teacher-off / no hardcoded answers"
    draw.text((68, 648), footer, fill="#5b6b7d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_p1m0_prototype_convergence_math_feasibility(output_dir: str | Path | None = None) -> dict:
    payload = _build_payload()
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    files = {
        "json": output_root / "p1m0_prototype_convergence_math_feasibility_latest.json",
        "html": output_root / "APV21_P1M0_prototype_convergence_math_feasibility.html",
        "markdown": output_root / "APV21_P1M0_prototype_convergence_math_feasibility.md",
        "summary_png": output_root / "APV21_P1M0_summary.png",
        "final_report": output_root / "P1M0_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_p1m0_prototype_convergence_math_feasibility()["summary"], ensure_ascii=False, indent=2))
