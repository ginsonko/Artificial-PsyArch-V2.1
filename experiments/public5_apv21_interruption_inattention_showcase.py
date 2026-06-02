from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "public5_apv21_interruption_inattention_showcase"
DEFAULT_P1L12_JSON = (
    ROOT
    / "experiments"
    / "p1l12_interruption_recall_teacher_off"
    / "p1l12_interruption_recall_teacher_off_latest.json"
)
DEFAULT_P1L13_JSON = (
    ROOT
    / "experiments"
    / "p1l13_multitask_inattention_stability"
    / "p1l13_multitask_inattention_stability_latest.json"
)

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd", "锟")))


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _rel_artifact(path: str | Path) -> str:
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path).replace("\\", "/")


def _html_href(path: str | Path) -> str:
    rel = _rel_artifact(path)
    if rel.startswith("experiments/"):
        return "../" + rel.removeprefix("experiments/")
    return rel


def _source_link(payload: dict, key: str = "html") -> str:
    paths = dict(payload.get("output_paths", {}) or {})
    value = str(paths.get(key, "") or "")
    return _html_href(value) if value else ""


def _source_passed(payload: dict) -> bool:
    if "passed" in payload:
        return bool(payload.get("passed", False))
    return bool((payload.get("summary", {}) or {}).get("passed", False))


def _source_feedback(payload: dict) -> str:
    return str(payload.get("cognition_feedback", "none") or "none")


def _tick_range_text(values: Any) -> str:
    ticks = [int(value) for value in list(values or [])]
    if not ticks:
        return "[]"
    if len(ticks) >= 3 and ticks == list(range(ticks[0], ticks[-1] + 1)):
        return f"[{ticks[0]}..{ticks[-1]}]"
    return str(ticks)


def _commit_event(summary: dict) -> dict:
    events = list(summary.get("teacher_off_commit_events", []) or [])
    return dict(events[-1]) if events else {}


def _teacher_counts(summary: dict) -> str:
    return (
        f"action_bias={summary.get('teacher_off_action_bias_count')}, "
        f"state_items={summary.get('teacher_off_state_item_count')}, "
        f"feedback={summary.get('teacher_off_feedback_count')}"
    )


def _condition(summary: dict, key: str) -> bool:
    return bool((summary.get("pass_conditions", {}) or {}).get(key, False))


def _card(
    *,
    card_id: str,
    title: str,
    plain: str,
    philosophy: str,
    evidence: str,
    source: str,
    artifact: str,
) -> dict:
    return {
        "id": card_id,
        "title": title,
        "plain": plain,
        "philosophy": philosophy,
        "evidence": evidence,
        "source": source,
        "artifact": artifact,
    }


def _claim_cards(p1l12: dict, p1l13: dict) -> list[dict]:
    s12 = dict(p1l12.get("summary", {}) or {})
    s13 = dict(p1l13.get("summary", {}) or {})
    e12 = _commit_event(s12)
    e13 = _commit_event(s13)
    return [
        _card(
            card_id="interruption_recall",
            title="1. 写到一半被打断, 安静后能想回来",
            plain=(
                "AP 先写主线草稿, 随后被突发警示输入拉走注意力。突发事件过去后, "
                "它没有靠隐藏任务队列强制继续, 而是通过短期记忆里的未完成痕迹无参回想, 回到原来的草稿。"
            ),
            philosophy=(
                "未完成想法是会衰减、会疲劳、会被状态场竞争影响的软偏置, 不是外部调度器。"
            ),
            evidence=(
                f"P1-L-12 打断注意 tick {_tick_range_text(s12.get('interrupt_attention_ticks'))}; "
                f"回想 tick {_tick_range_text(s12.get('recall_ticks'))}; "
                f"恢复写作 tick {_tick_range_text(s12.get('resumed_write_ticks'))}。"
            ),
            source="P1-L-12",
            artifact=_source_link(p1l12),
        ),
        _card(
            card_id="inattention",
            title="2. 熟悉背景看得到, 但不抢注意",
            plain=(
                "P1-L-13 在主线任务旁边加入熟悉背景输入。背景仍然进入状态场, 但因为认知压接近零, "
                "没有把注意力抢走; 突发警示出现时, 注意力才明显转向眼前事件。"
            ),
            philosophy=(
                "这符合不注意图景: 不是屏蔽外界输入, 而是让熟悉、可预期、低压输入在竞争里自然变弱。"
            ),
            evidence=(
                f"熟悉背景 tick {s13.get('familiar_background_ticks', [])}; "
                f"背景抢注意 tick {s13.get('familiar_attention_capture_ticks', [])}; "
                f"突发注意 tick {_tick_range_text(s13.get('interrupt_attention_ticks'))}。"
            ),
            source="P1-L-13",
            artifact=_source_link(p1l13),
        ),
        _card(
            card_id="teacher_off",
            title="3. teacher-off 阶段没有老师扶着走",
            plain=(
                "最终长 episode 中, 教师不再给行动参数、状态提示或反馈。AP 仍然完成回想、回读、局部修订和最终提交。"
            ),
            philosophy=(
                "教育系统只负责前期塑形和审计, 关闭后不能变成替 AP 写答案的外置模块。"
            ),
            evidence=(
                f"P1-L-12 {_teacher_counts(s12)}; P1-L-13 {_teacher_counts(s13)}; "
                f"两者最终提交均为 `{s13.get('teacher_off_committed_text', '')}`。"
            ),
            source="P1-L-12 / P1-L-13",
            artifact=_source_link(p1l13),
        ),
        _card(
            card_id="reread_repair",
            title="4. 出现手滑后, 通过回读和局部替换修正",
            plain=(
                "实验里故意让一次文本插入行动发生参数噪声, 类似人写字时手滑。AP 回读当前文本框后, "
                "让现实文本和预测文本之间的冲突进入状态场, 再触发局部替换。"
            ),
            philosophy=(
                "修错不是按目标答案硬替换, 而是让查看文本、违和感、虚实冲突、行动后果学习共同参与召回。"
            ),
            evidence=(
                f"P1-L-13 操作顺序包含 reread/replace; slip 记录 {s13.get('teacher_off_slip_events', [])}; "
                f"reread_before_repair={_condition(s13, 'reread_before_repair')}。"
            ),
            source="P1-L-13",
            artifact=_source_link(p1l13),
        ),
        _card(
            card_id="commit_clear",
            title="5. 提交后文本框清空, 已发送内容进短期记忆",
            plain=(
                "同一草稿不能每个 tick 重复提交。现在 commit 的行动后果会把可见输入框清空, "
                "同时把已发送文本作为 sent memory 进入短期记忆。"
            ),
            philosophy=(
                "这不是硬 veto 提交行动, 而是行动后果改变了外界可见状态; 后续 tick 面对的是空文本框。"
            ),
            evidence=(
                f"P1-L-12 commit tick {s12.get('teacher_off_commit_ticks')}, "
                f"visible_text_after=`{e12.get('visible_text_after', '')}`; "
                f"P1-L-13 commit tick {s13.get('teacher_off_commit_ticks')}, "
                f"clear_after_commit={e13.get('clear_after_commit')}。"
            ),
            source="Text action / P1-L-12 / P1-L-13",
            artifact=_source_link(p1l13),
        ),
        _card(
            card_id="premature_audit",
            title="6. 审计阻止“先错发再重写”的假通过",
            plain=(
                "如果 AP 先提交半截草稿, 清空后又重写正确答案, 现在会被判失败。通过条件要求只有最终闭合时提交一次。"
            ),
            philosophy=(
                "这保证展示的不是工程漏洞, 而是连续认知、回想、修订、闭合这条链真正成立。"
            ),
            evidence=(
                f"P1-L-12 premature_commit_ticks={s12.get('teacher_off_premature_commit_ticks')}; "
                f"P1-L-13 premature_commit_ticks={s13.get('teacher_off_premature_commit_ticks')}。"
            ),
            source="P1-L-12 / P1-L-13 audit",
            artifact=_source_link(p1l13),
        ),
    ]


def _beginner_flow(p1l12: dict, p1l13: dict) -> list[dict]:
    s12 = dict(p1l12.get("summary", {}) or {})
    s13 = dict(p1l13.get("summary", {}) or {})
    return [
        {
            "step": "输入",
            "plain": "主线任务是看图/听短语后写一句描述: 黄色香蕉在右边。",
            "trace": "视觉对象、音频短语、草稿文本、行动反馈都作为状态场材料进入 AP。",
        },
        {
            "step": "熟悉背景",
            "plain": "背景出现但很熟悉, 所以日常稳定情绪下不该抢注意。",
            "trace": f"P1-L-13 familiar_background_ticks={s13.get('familiar_background_ticks', [])}, capture={s13.get('familiar_attention_capture_ticks', [])}",
        },
        {
            "step": "突发打断",
            "plain": "突发警示制造高认知压, 让注意力从草稿切到眼前事件。",
            "trace": f"P1-L-12 interrupt={_tick_range_text(s12.get('interrupt_attention_ticks'))}; P1-L-13 interrupt={_tick_range_text(s13.get('interrupt_attention_ticks'))}",
        },
        {
            "step": "无参回想",
            "plain": "事件安静后, AP 通过短期记忆中未完成痕迹回想刚刚没写完的内容。",
            "trace": f"P1-L-13 recall={_tick_range_text(s13.get('recall_ticks'))}, main_recall={_tick_range_text(s13.get('main_recall_ticks'))}",
        },
        {
            "step": "回读修订",
            "plain": "看到自己写过的文本后, 如果现实文本和预测场不一致, 更容易触发局部替换。",
            "trace": f"operation_order={s13.get('teacher_off_operation_order', [])}",
        },
        {
            "step": "闭合提交",
            "plain": "只有在草稿读起来足够闭合时提交; 提交后文本框清空, 已发送内容进入短期记忆。",
            "trace": f"commit={s13.get('teacher_off_commit_events', [])}",
        },
    ]


def _proves() -> list[str]:
    return [
        "当前原型已经能在受控场景中展示: 写作主线被打断后, 在 teacher-off 阶段通过短期记忆回想继续。",
        "熟悉背景输入不是被屏蔽, 而是进入状态场后因为低认知压没有抢注意; 大违和/惊输入会赢得注意竞争。",
        "回读、手滑、局部修订、提交清空这些行动后果能够形成可审计的连续闭环。",
        "提交清空语义更接近真实文本框: 已发送内容进入短期记忆, 不再躺在输入框里导致重复发送。",
        "P1-L-12/13 的最终阶段没有教师 action_bias/state_items/feedback, 说明展示不是老师实时代写。",
    ]


def _does_not_prove() -> list[str]:
    return [
        "这还不是开放世界桌宠或真实微信/桌面控制能力, 当前仍是受控实验。",
        "commit 是内部草稿闭合 trace, 不是现实网络发送。",
        "当前修订机会仍有受控 C* 代理成分, 后续需要更长、更开放的数据来验证泛化稳定性。",
        "这不能宣称 AP 已经超过 Transformer; 更严谨的说法是两条路线不同, AP 强在持续状态/行动/反馈白箱闭环。",
        "这也不能证明所有错法都会自动修好; 后续还要测多未完成任务、多次打断和更长 teacher-off 保持。",
    ]


def _transformer_comparison() -> list[dict]:
    return [
        {
            "dimension": "时间形态",
            "transformer": "通常是一次 prompt 到一次 response, 连续性多由外部 agent 框架维护。",
            "ap": "AP 以 tick 运行, 每个 tick 都能保留状态、行动反馈、短期记忆和注意变化。",
        },
        {
            "dimension": "行动后果",
            "transformer": "工具调用结果通常作为下一轮文本上下文出现。",
            "ap": "行动后果直接改变可见状态并回到状态场, 例如 commit 后文本框清空。",
        },
        {
            "dimension": "不注意",
            "transformer": "主要依赖提示词里写明哪些信息重要。",
            "ap": "熟悉输入、惊、违和、短期疲劳、未完成痕迹都能作为状态竞争的一部分。",
        },
        {
            "dimension": "审计方式",
            "transformer": "通常只能看输入输出和少量日志。",
            "ap": "可以导出 tick、状态场、行动候选、文本事件、commit 事件和 premature audit。",
        },
        {
            "dimension": "关系",
            "transformer": "非常适合做语言教师、审计员、解释器。",
            "ap": "适合做持续认知和行动反馈底座; LLM 可以辅助教学, 但不应替 AP 主链代写。",
        },
    ]


def _next_steps() -> list[dict]:
    return [
        {
            "id": "p1l14",
            "title": "P1-L-14: 更长多任务交错与多个未完成想法",
            "reason": "P1-L-13 证明一次主线被打断后能恢复; 下一步应测多个主线、多次突发、多次熟悉背景, 看 AP 是否能在更真实的几十秒流程中稳定切换。",
            "success": "teacher-off 下没有隐藏队列, 能按状态场和短期记忆软偏置恢复合适主线, 仍只在真正闭合时提交。",
        },
        {
            "id": "p1l15",
            "title": "P1-L-15: 多种错法的开放草稿修订长测",
            "reason": "当前主要证明了局部替换型手滑。还应覆盖少字、多字、顺序错、语义近似但不够好、多处冲突。",
            "success": "修订行为来自回读后的虚实冲突/违和感/行动后果召回, 而不是每种错法各写一个 if-else。",
        },
        {
            "id": "p1m0",
            "title": "P1-M-0: 桌宠软沙箱前置设计",
            "reason": "等受控实验更稳后, 可以规划截图视觉、麦克风/扬声器听觉、键鼠软沙箱和 LLM 教师接入。",
            "success": "先定义安全边界和观测接口, 不急着让 AP 控制真实应用。",
        },
    ]


def _build_payload(p1l12: dict, p1l13: dict) -> dict:
    s12 = dict(p1l12.get("summary", {}) or {})
    s13 = dict(p1l13.get("summary", {}) or {})
    e12 = _commit_event(s12)
    e13 = _commit_event(s13)
    source_passed = {"p1l12": _source_passed(p1l12), "p1l13": _source_passed(p1l13)}
    source_feedback = {"p1l12": _source_feedback(p1l12), "p1l13": _source_feedback(p1l13)}
    claim_cards = _claim_cards(p1l12, p1l13)
    beginner_flow = _beginner_flow(p1l12, p1l13)
    comparison = _transformer_comparison()
    next_steps = _next_steps()
    pass_conditions = {
        "source_p1l12_passed": source_passed["p1l12"],
        "source_p1l13_passed": source_passed["p1l13"],
        "all_sources_read_only": all(value == "none" for value in source_feedback.values()),
        "p1l12_teacher_off_no_teacher_signal": (
            s12.get("teacher_off_action_bias_count") == 0
            and s12.get("teacher_off_state_item_count") == 0
            and s12.get("teacher_off_feedback_count") == 0
        ),
        "p1l13_teacher_off_no_teacher_signal": (
            s13.get("teacher_off_action_bias_count") == 0
            and s13.get("teacher_off_state_item_count") == 0
            and s13.get("teacher_off_feedback_count") == 0
        ),
        "p1l13_familiar_background_does_not_capture_attention": (
            bool(s13.get("familiar_background_ticks"))
            and not bool(s13.get("familiar_attention_capture_ticks"))
        ),
        "p1l13_interrupt_then_recall": (
            bool(s13.get("interrupt_attention_ticks"))
            and bool(s13.get("recall_ticks"))
            and max(s13.get("interrupt_attention_ticks", [0])) < min(s13.get("recall_ticks", [0]))
        ),
        "p1l12_no_premature_commit": not bool(s12.get("teacher_off_premature_commit_ticks")),
        "p1l13_no_premature_commit": not bool(s13.get("teacher_off_premature_commit_ticks")),
        "p1l12_commit_clears_textbox": e12.get("clear_after_commit") is True and e12.get("visible_text_after") == "",
        "p1l13_commit_clears_textbox": e13.get("clear_after_commit") is True and e13.get("visible_text_after") == "",
        "has_beginner_flow": len(beginner_flow) >= 6,
        "has_claim_cards": len(claim_cards) >= 6,
        "has_transformer_comparison": len(comparison) >= 5,
        "has_next_steps": len(next_steps) >= 3,
    }
    return {
        "schema_id": "public5_apv21_interruption_inattention_showcase/v1",
        "title": "APV2.1 Public-5 打断、回想、不注意与提交闭合证据展板",
        "artifact_id": ARTIFACT_ID,
        "cognition_feedback": "none",
        "source_paths": {
            "p1l12": _rel_artifact(DEFAULT_P1L12_JSON),
            "p1l13": _rel_artifact(DEFAULT_P1L13_JSON),
        },
        "source_passed": source_passed,
        "source_cognition_feedback": source_feedback,
        "plain_intro": (
            "这一页把 P1-L-12 和 P1-L-13 的证据整理成给朋友也能看懂的版本。"
            "核心问题是: AP 能不能像人一样写到一半被打断, 处理眼前事, 然后在没有老师提示的情况下想起刚才没写完, "
            "回读、修错、最后只提交一次?"
        ),
        "research_intro": (
            "Public-5 是只读展示层。它不运行 AP、不修改状态池、不添加教师信号, "
            "只读取已经通过的 P1-L-12/P1-L-13 JSON 结果并生成公开说明。"
        ),
        "final_bot_send": s13.get("teacher_off_committed_text", ""),
        "p1l12_summary": {
            "passed": s12.get("passed"),
            "commit_ticks": s12.get("teacher_off_commit_ticks", []),
            "premature_commit_ticks": s12.get("teacher_off_premature_commit_ticks", []),
            "interrupt_attention_ticks": s12.get("interrupt_attention_ticks", []),
            "recall_ticks": s12.get("recall_ticks", []),
            "resumed_write_ticks": s12.get("resumed_write_ticks", []),
            "commit_event": e12,
        },
        "p1l13_summary": {
            "passed": s13.get("passed"),
            "commit_ticks": s13.get("teacher_off_commit_ticks", []),
            "premature_commit_ticks": s13.get("teacher_off_premature_commit_ticks", []),
            "familiar_background_ticks": s13.get("familiar_background_ticks", []),
            "familiar_attention_capture_ticks": s13.get("familiar_attention_capture_ticks", []),
            "interrupt_attention_ticks": s13.get("interrupt_attention_ticks", []),
            "recall_ticks": s13.get("recall_ticks", []),
            "main_recall_ticks": s13.get("main_recall_ticks", []),
            "resumed_write_ticks": s13.get("resumed_write_ticks", []),
            "commit_event": e13,
        },
        "claim_cards": claim_cards,
        "beginner_flow": beginner_flow,
        "transformer_comparison": comparison,
        "proves": _proves(),
        "does_not_prove": _does_not_prove(),
        "next_steps": next_steps,
        "linked_artifacts": {
            "p1l12_html": _source_link(p1l12),
            "p1l12_markdown": _source_link(p1l12, "markdown"),
            "p1l12_summary_png": _source_link(p1l12, "summary_png"),
            "p1l13_html": _source_link(p1l13),
            "p1l13_markdown": _source_link(p1l13, "markdown"),
            "p1l13_summary_png": _source_link(p1l13, "summary_png"),
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "headline": "P1-L-12/13 已经证明受控场景中的打断恢复、不注意稳定、teacher-off 回读修订和提交清空语义。",
            "one_sentence_for_friends": (
                "它不是只输出一句答案, 而是能展示一个连续过程: 写到一半被打断, "
                "处理眼前事, 想起没写完, 回读修错, 最后只提交一次。"
            ),
            "strongest_metrics": [
                f"P1-L-12 final_commit={s12.get('teacher_off_committed_text')} tick={s12.get('teacher_off_commit_ticks')}",
                f"P1-L-13 final_commit={s13.get('teacher_off_committed_text')} tick={s13.get('teacher_off_commit_ticks')}",
                f"P1-L-13 familiar_capture={s13.get('familiar_attention_capture_ticks')} interrupt={_tick_range_text(s13.get('interrupt_attention_ticks'))}",
                f"P1-L-13 recall={_tick_range_text(s13.get('recall_ticks'))} premature={s13.get('teacher_off_premature_commit_ticks')}",
            ],
        },
    }


def _card_html(card: dict) -> str:
    return (
        "<article class='card'>"
        f"<div class='kicker'>{_html_escape(card.get('source', ''))}</div>"
        f"<h3>{_html_escape(card.get('title', ''))}</h3>"
        f"<p>{_html_escape(card.get('plain', ''))}</p>"
        f"<p><strong>哲学含义</strong>: {_html_escape(card.get('philosophy', ''))}</p>"
        f"<p class='evidence'>{_html_escape(card.get('evidence', ''))}</p>"
        f"<a href='{_html_escape(card.get('artifact', ''))}'>打开源实验</a>"
        "</article>"
    )


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    links = dict(payload.get("linked_artifacts", {}) or {})
    claim_cards = "".join(_card_html(card) for card in list(payload.get("claim_cards", []) or []))
    flow_rows = "".join(
        f"<tr><td>{_html_escape(row.get('step'))}</td><td>{_html_escape(row.get('plain'))}</td><td><code>{_html_escape(row.get('trace'))}</code></td></tr>"
        for row in list(payload.get("beginner_flow", []) or [])
    )
    comparison_rows = "".join(
        f"<tr><td>{_html_escape(row.get('dimension'))}</td><td>{_html_escape(row.get('transformer'))}</td><td>{_html_escape(row.get('ap'))}</td></tr>"
        for row in list(payload.get("transformer_comparison", []) or [])
    )
    proves = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("proves", []) or []))
    limits = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("does_not_prove", []) or []))
    next_steps = "".join(
        f"<article class='mini'><h3>{_html_escape(row.get('title'))}</h3><p>{_html_escape(row.get('reason'))}</p><p class='evidence'>{_html_escape(row.get('success'))}</p></article>"
        for row in list(payload.get("next_steps", []) or [])
    )
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    metrics = "".join(f"<li>{_html_escape(row)}</li>" for row in list(summary.get("strongest_metrics", []) or []))
    artifact_links = "".join(
        f"<li><a href='{_html_escape(href)}'>{_html_escape(name)}</a></li>" for name, href in links.items()
    )
    p1l12_png = links.get("p1l12_summary_png", "")
    p1l13_png = links.get("p1l13_summary_png", "")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 Public-5 打断回想与不注意证据展板</title>
  <style>
    :root {{ --ink:#17212b; --muted:#5d7083; --line:#d7e1ea; --bg:#f5f7fa; --panel:#ffffff; --green:#177269; --blue:#2b6cb0; --red:#a34b38; --amber:#9a6616; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.72 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ min-height:88vh; padding:56px; display:grid; align-content:center; background:linear-gradient(rgba(245,247,250,.78),rgba(245,247,250,.92)), url('../p1l13_multitask_inattention_stability/APV21_P1L13_summary.png') center/cover no-repeat; border-bottom:1px solid var(--line); }}
    h1 {{ margin:0 0 16px; max-width:1040px; font-size:46px; line-height:1.14; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:27px; }}
    h3 {{ margin:0 0 10px; font-size:18px; }}
    p {{ margin:0 0 12px; color:var(--muted); }}
    .lead {{ max-width:940px; font-size:20px; color:#33485d; }}
    .tagline {{ display:flex; flex-wrap:wrap; gap:10px; margin-top:22px; }}
    .tagline span {{ background:#fff; border:1px solid var(--line); border-radius:999px; padding:7px 12px; color:#405261; }}
    main {{ max-width:1280px; margin:0 auto; padding:26px; }}
    section {{ margin-bottom:18px; }}
    .panel,.card,.mini {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:18px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:16px; }}
    .two {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
    .card {{ min-height:318px; display:flex; flex-direction:column; }}
    .card a {{ margin-top:auto; }}
    .kicker {{ color:var(--blue); font-size:13px; font-weight:700; margin-bottom:8px; }}
    .evidence {{ color:#263b4d; }}
    .metric {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:14px; }}
    .metric div {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ font-size:24px; font-weight:800; color:var(--green); word-break:break-word; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; }}
    th,td {{ border-top:1px solid var(--line); padding:10px; text-align:left; vertical-align:top; }}
    th {{ background:#eef3f7; color:#405261; }}
    code {{ background:#edf3f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    a {{ color:var(--blue); text-decoration:none; font-weight:700; }}
    a:hover {{ text-decoration:underline; }}
    ul {{ line-height:1.9; padding-left:22px; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    .yes {{ border-left:4px solid var(--green); }}
    .no {{ border-left:4px solid var(--red); }}
    .shots {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
    .shots img {{ width:100%; border:1px solid var(--line); border-radius:8px; background:#fff; }}
    @media (max-width: 920px) {{ header {{ min-height:auto; padding:28px; }} h1 {{ font-size:33px; }} .two,.shots {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Public-5: 打断、回想、不注意与提交闭合</h1>
  <p class="lead">{_html_escape(payload.get('plain_intro', ''))}</p>
  <p class="lead"><strong>{_html_escape(summary.get('one_sentence_for_friends', ''))}</strong></p>
  <div class="tagline"><span>teacher-off</span><span>不注意稳定</span><span>短期记忆回想</span><span>回读修错</span><span>提交清空</span><span>cognition_feedback = none</span></div>
</header>
<main>
  <section class="panel">
    <h2>最短结论</h2>
    <p>{_html_escape(summary.get('headline', ''))}</p>
    <div class="metric">
      <div><div class="label">最终 bot 内部提交</div><div class="value">{_html_escape(payload.get('final_bot_send', ''))}</div></div>
      <div><div class="label">P1-L-12 commit tick</div><div class="value">{_html_escape(payload.get('p1l12_summary', {}).get('commit_ticks'))}</div></div>
      <div><div class="label">P1-L-13 commit tick</div><div class="value">{_html_escape(payload.get('p1l13_summary', {}).get('commit_ticks'))}</div></div>
      <div><div class="label">熟悉背景抢注意</div><div class="value">{_html_escape(payload.get('p1l13_summary', {}).get('familiar_attention_capture_ticks'))}</div></div>
    </div>
    <ul>{metrics}</ul>
  </section>
  <section class="panel">
    <h2>它究竟证明了哪些拟人细节?</h2>
    <div class="grid">{claim_cards}</div>
  </section>
  <section class="panel">
    <h2>给小白看的过程拆解</h2>
    <table><thead><tr><th>步骤</th><th>发生了什么</th><th>证据 trace</th></tr></thead><tbody>{flow_rows}</tbody></table>
  </section>
  <section class="panel">
    <h2>摘要图对比</h2>
    <div class="shots">
      <a href="{_html_escape(links.get('p1l12_html', ''))}"><img src="{_html_escape(p1l12_png)}" alt="P1-L-12 summary"></a>
      <a href="{_html_escape(links.get('p1l13_html', ''))}"><img src="{_html_escape(p1l13_png)}" alt="P1-L-13 summary"></a>
    </div>
  </section>
  <section class="panel">
    <h2>和 Transformer / 普通 LLM 的区别</h2>
    <table><thead><tr><th>维度</th><th>Transformer / LLM</th><th>APV2.1</th></tr></thead><tbody>{comparison_rows}</tbody></table>
  </section>
  <section class="two">
    <section class="panel yes"><h2>能证明什么</h2><ul>{proves}</ul></section>
    <section class="panel no"><h2>还不能证明什么</h2><ul>{limits}</ul></section>
  </section>
  <section class="panel"><h2>下一步建议</h2><div class="grid">{next_steps}</div></section>
  <section class="two">
    <section class="panel"><h2>源证据入口</h2><ul>{artifact_links}</ul></section>
    <section class="panel"><h2>Public-5 自检项</h2><ul>{pass_rows}</ul></section>
  </section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Public-5 打断、回想、不注意与提交闭合证据展板",
        "",
        str(payload.get("plain_intro", "")),
        "",
        f"一句话给朋友: {summary.get('one_sentence_for_friends', '')}",
        "",
        f"最终 bot 内部提交: `{payload.get('final_bot_send', '')}`",
        "",
        "## 最强指标",
    ]
    for row in list(summary.get("strongest_metrics", []) or []):
        lines.append(f"- {row}")
    lines.extend(["", "## 拟人细节证据"])
    for card in list(payload.get("claim_cards", []) or []):
        lines.extend(
            [
                "",
                f"### {card.get('title')}",
                f"- 小白解释: {card.get('plain')}",
                f"- 哲学含义: {card.get('philosophy')}",
                f"- 证据: {card.get('evidence')}",
                f"- 来源: {card.get('source')}",
            ]
        )
    lines.extend(["", "## 实验流程"])
    for row in list(payload.get("beginner_flow", []) or []):
        lines.append(f"- {row.get('step')}: {row.get('plain')} trace: `{row.get('trace')}`")
    lines.extend(["", "## 和 Transformer / LLM 的区别"])
    for row in list(payload.get("transformer_comparison", []) or []):
        lines.append(f"- {row.get('dimension')}: Transformer/LLM: {row.get('transformer')} APV2.1: {row.get('ap')}")
    lines.extend(["", "## 能证明什么"])
    for row in list(payload.get("proves", []) or []):
        lines.append(f"- {row}")
    lines.extend(["", "## 还不能证明什么"])
    for row in list(payload.get("does_not_prove", []) or []):
        lines.append(f"- {row}")
    lines.extend(["", "## 下一步"])
    for row in list(payload.get("next_steps", []) or []):
        lines.append(f"- {row.get('title')}: {row.get('reason')} 验收目标: {row.get('success')}")
    lines.extend(["", "## 源证据入口"])
    for name, href in dict(payload.get("linked_artifacts", {}) or {}).items():
        lines.append(f"- {name}: `{href}`")
    lines.extend(["", "## Public-5 自检"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.append("")
    lines.append("cognition_feedback = none")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, output_path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), "#f5f7fa")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(32)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    metric_font = _summary_font(31)
    summary = dict(payload.get("summary", {}) or {})

    draw.rectangle((0, 0, 1280, 118), fill="#ffffff")
    draw.text((44, 24), "APV2.1 Public-5 打断回想与不注意证据展板", font=title_font, fill="#17212b")
    draw.text((46, 76), "teacher-off / 熟悉背景不抢注意 / 突发抢占 / 短期记忆回想 / 回读修订 / 提交清空", font=small_font, fill="#5d7083")

    cards = [
        ("最终提交", str(payload.get("final_bot_send", ""))),
        ("P1-L-13 commit", str((payload.get("p1l13_summary", {}) or {}).get("commit_ticks", []))),
        ("背景抢注意", str((payload.get("p1l13_summary", {}) or {}).get("familiar_attention_capture_ticks", []))),
    ]
    x = 44
    for label, value in cards:
        draw.rounded_rectangle((x, 146, x + 374, 260), radius=8, fill="#ffffff", outline="#d7e1ea", width=2)
        draw.text((x + 22, 168), label, fill="#5d7083", font=small_font)
        for idx, line in enumerate(_wrap_text(draw, value, metric_font, 320)[:2]):
            draw.text((x + 22, 200 + idx * 32), line, fill="#177269", font=metric_font if idx == 0 else body_font)
        x += 418

    y = 304
    draw.text((44, y), "这页证明的不是“会答一句话”, 而是一个连续拟人过程:", fill="#17212b", font=body_font)
    y += 42
    for text in list(payload.get("proves", []) or [])[:5]:
        for line in _wrap_text(draw, "- " + text, small_font, 1130):
            draw.text((66, y), line, fill="#263b4d", font=small_font)
            y += 27
    y += 8
    draw.rounded_rectangle((44, 620, 1236, 674), radius=8, fill="#ffffff", outline="#d7e1ea")
    boundary = "诚实边界: 仍是受控实验; commit 是内部草稿闭合 trace; 下一步应做更长多任务交错和开放草稿修订。"
    draw.text((68, 638), boundary, fill="#5d7083", font=small_font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)


def run_public5_apv21_interruption_inattention_showcase(
    *,
    output_dir: str | Path | None = None,
    p1l12_json_path: str | Path | None = None,
    p1l13_json_path: str | Path | None = None,
) -> dict:
    p1l12_path = Path(p1l12_json_path) if p1l12_json_path is not None else DEFAULT_P1L12_JSON
    p1l13_path = Path(p1l13_json_path) if p1l13_json_path is not None else DEFAULT_P1L13_JSON
    p1l12 = _read_json(p1l12_path)
    p1l13 = _read_json(p1l13_path)
    payload = _build_payload(p1l12, p1l13)
    payload["source_paths"] = {
        "p1l12": _rel_artifact(p1l12_path),
        "p1l13": _rel_artifact(p1l13_path),
    }

    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    files = {
        "json": output_root / "public5_apv21_interruption_inattention_showcase_latest.json",
        "html": output_root / "APV21_Public5_interruption_inattention_showcase.html",
        "markdown": output_root / "APV21_Public5_interruption_inattention_showcase.md",
        "summary_png": output_root / "APV21_Public5_summary.png",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["markdown"].write_text(_markdown(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_public5_apv21_interruption_inattention_showcase(), ensure_ascii=False, indent=2))
