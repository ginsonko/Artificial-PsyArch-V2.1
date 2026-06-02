from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "public4_apv21_beginner_evidence_showcase"
PUBLIC3_JSON = ROOT / "experiments" / "public3_apv21_learning_generalization_showcase" / "public3_apv21_learning_generalization_latest.json"
P1L7B_JSON = ROOT / "experiments" / "p1l7b_real_virtual_revision_fade" / "p1l7b_real_virtual_revision_fade_latest.json"
P1L9_JSON = ROOT / "experiments" / "p1l9_feedback_only_revision_learning" / "p1l9_feedback_only_revision_learning_latest.json"
P1L10_JSON = ROOT / "experiments" / "p1l10_multimodal_draft_revision_loop" / "p1l10_multimodal_draft_revision_loop_latest.json"
P1L11_JSON = ROOT / "experiments" / "p1l11_long_multimodal_evidence_player" / "p1l11_long_multimodal_evidence_player_latest.json"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "涓", "锟")))


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _source_passed(payload: dict) -> bool:
    if "passed" in payload:
        return bool(payload.get("passed", False))
    return bool((payload.get("summary", {}) or {}).get("passed", False))


def _source_feedback(payload: dict) -> str:
    return str(payload.get("cognition_feedback", "none") or "none")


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


def _public3_metric(public3: dict, label: str) -> str:
    for card in list(public3.get("metric_cards", []) or []):
        if isinstance(card, dict) and str(card.get("label", "") or "") == label:
            return str(card.get("value", "") or "")
    return ""


def _public3_step(public3: dict, step_id: str) -> dict:
    for step in list(public3.get("learning_ladder", []) or []):
        if isinstance(step, dict) and str(step.get("id", "") or "") == step_id:
            return dict(step)
    return {}


def _claim_cards(public3: dict, p1l7b: dict, p1l9: dict, p1l10: dict, p1l11: dict) -> list[dict]:
    p1l7b_summary = dict(p1l7b.get("summary", {}) or {})
    p1l9_summary = dict(p1l9.get("summary", {}) or {})
    p1l10_summary = dict(p1l10.get("summary", {}) or {})
    p1l11_summary = dict(p1l11.get("summary", {}) or {})
    p1l11_timing = dict(p1l11.get("timing_policy", {}) or {})
    return [
        {
            "id": "building_blocks",
            "title": "1. 先学积木, 再组合没见过的答案",
            "plain": "AP 先被教颜色、物体、位置、语序和写作节奏, 然后在没直接教完整答案的情况下组合出新句子。",
            "evidence": f"Public-3 汇总: 第一个未见组合 `{_public3_metric(public3, '第一个未见组合')}`, 多 seed 稳定 `{_public3_metric(public3, '多 seed 稳定')}`。",
            "value": "受控泛化雏形",
            "source": "Public-3 / P1-L-2..6",
            "artifact": _source_link(public3),
        },
        {
            "id": "teacher_fade",
            "title": "2. 老师逐渐放手, 关闭后仍能保留技能",
            "plain": "强辅助、弱辅助、只奖惩之后, teacher-off 阶段不再给行动提示。AP 仍能靠已学状态场和行动后果完成局部修错。",
            "evidence": f"P1-L-7b teacher-off 提交 `{p1l7b_summary.get('teacher_off_committed_text', '')}`, action_bias={p1l7b_summary.get('teacher_off_action_bias_count')}, feedback={p1l7b_summary.get('teacher_off_feedback_count')}。",
            "value": "教育退火证据",
            "source": "P1-L-7b",
            "artifact": _source_link(p1l7b),
        },
        {
            "id": "feedback_only",
            "title": "3. 只奖惩, 不给参数提示, 也能塑形行动",
            "plain": "老师不告诉它替换哪里、删哪里, 只在行动后说结果变好还是变差。这样更接近人类教学里的鼓励和纠正。",
            "evidence": f"P1-L-9 teacher-off 提交 `{p1l9_summary.get('teacher_off_committed_text', '')}`, 教师 action_bias/state_items/feedback 均为 {p1l9_summary.get('teacher_off_action_bias_count')}/{p1l9_summary.get('teacher_off_state_item_count')}/{p1l9_summary.get('teacher_off_feedback_count')}。",
            "value": "行动后果学习",
            "source": "P1-L-9",
            "artifact": _source_link(p1l9),
        },
        {
            "id": "multimodal_revision",
            "title": "4. 看图听话后写草稿, 手滑后回读修正",
            "plain": "它看到右边黄色香蕉、听到中文提示, 写草稿时故意手滑, 随后回读发现虚实冲突, 局部替换后再提交。",
            "evidence": f"P1-L-10 teacher-off 内部提交 `{p1l10_summary.get('teacher_off_committed_text', '')}`, 操作顺序 {p1l10_summary.get('teacher_off_operation_order', [])}。",
            "value": "拟人草稿闭环",
            "source": "P1-L-10",
            "artifact": _source_link(p1l10),
        },
        {
            "id": "long_player",
            "title": "5. 连续 10 秒级过程可以逐 tick 审计",
            "plain": "不是只看最终答案。P1-L-11 把 106 个 tick 做成播放器, 能看到状态场能量、C* 预测、修订机会和行动驱动力如何变化。",
            "evidence": f"P1-L-11: {p1l11_timing.get('episode_ticks')} tick / {p1l11_timing.get('estimated_seconds')} 秒, teacher-off 提交 `{p1l11_summary.get('teacher_off_final_commit', '')}`。",
            "value": "白箱可展示证据",
            "source": "P1-L-11",
            "artifact": _source_link(p1l11),
        },
    ]


def _transformer_comparison() -> list[dict]:
    return [
        {
            "dimension": "基本路线",
            "transformer": "Transformer / 普通 LLM 主要靠大规模预训练权重, 根据上下文 token 直接生成后续 token。",
            "apv21": "每个 tick 把视觉、音频、文字、行动、感受、反馈放入状态场, 召回经验并形成预测和行动 drive。",
        },
        {
            "dimension": "时间感",
            "transformer": "通常是一轮 prompt -> response, 连续性主要靠上下文窗口和外部 agent 框架维持。",
            "apv21": "原生按 tick 连续运行, 1 tick 约 0.1 秒, 行为看多 tick 趋势。",
        },
        {
            "dimension": "行动与反馈",
            "transformer": "工具调用通常由外部框架包装; 模型本体主要输出文本或工具参数。",
            "apv21": "行动器、行动后果、奖惩和参数学习进入同一认知闭环, teacher-off 可验证保持。",
        },
        {
            "dimension": "白箱性",
            "transformer": "内部激活很强但难直观解释; 对用户通常是黑箱生成。",
            "apv21": "状态场、C* 预测、行动驱动力、修订机会都能导出 trace 和播放器。",
        },
        {
            "dimension": "关系",
            "transformer": "强在语言、知识、推理和泛用表达。",
            "apv21": "强目标是持续认知、行动反馈、可审计经验系统。两者可以互补, LLM 可做教师/语言辅助/审计者。",
        },
    ]


def _representative_experiments(public3: dict, p1l7b: dict, p1l9: dict, p1l10: dict, p1l11: dict) -> list[dict]:
    p1l2 = _public3_step(public3, "p1l2")
    p1l5 = _public3_step(public3, "p1l5")
    p1l6 = _public3_step(public3, "p1l6")
    return [
        {
            "id": "p1l2",
            "name": "P1-L-2 积木泛化",
            "question": "只教黄色和苹果这些积木, 它能不能组合成没直接教过的黄色苹果?",
            "result": f"最终内部提交 `{p1l2.get('bot_output', '')}`。",
            "meaning": "证明受控单步组合泛化雏形。",
            "artifact": _source_link(public3),
        },
        {
            "id": "p1l5",
            "name": "P1-L-5 长程随机",
            "question": "多做几十道随机题, 还会不会只是挑了一个漂亮例子?",
            "result": str((p1l5.get("metrics", {}) or {})),
            "meaning": "证明受控课程在较长随机序列中仍能维持。",
            "artifact": _source_link(public3),
        },
        {
            "id": "p1l6",
            "name": "P1-L-6 多 seed 裁判",
            "question": "换三套随机题、事后裁判, 评价是否稳定?",
            "result": str((p1l6.get("metrics", {}) or {})),
            "meaning": "证明评价协议和多 seed 稳定性。",
            "artifact": _source_link(public3),
        },
        {
            "id": "p1l7b",
            "name": "P1-L-7b 教育退火",
            "question": "老师从强辅助到关闭后, 技能还保留吗?",
            "result": f"teacher-off `{(p1l7b.get('summary', {}) or {}).get('teacher_off_committed_text', '')}`。",
            "meaning": "证明不是老师一直扶着走。",
            "artifact": _source_link(p1l7b),
        },
        {
            "id": "p1l9",
            "name": "P1-L-9 只奖惩学习",
            "question": "老师不告诉参数, 只奖惩, 行动结果能被学进去吗?",
            "result": f"teacher-off `{(p1l9.get('summary', {}) or {}).get('teacher_off_committed_text', '')}`。",
            "meaning": "证明行动后果学习开始闭环。",
            "artifact": _source_link(p1l9),
        },
        {
            "id": "p1l11",
            "name": "P1-L-11 长时多模态播放器",
            "question": "能不能让小白看到它怎么想、写、回读、修?",
            "result": f"{(p1l11.get('timing_policy', {}) or {}).get('episode_ticks')} tick, teacher-off `{(p1l11.get('summary', {}) or {}).get('teacher_off_final_commit', '')}`。",
            "meaning": "证明过程可展示、可审计。",
            "artifact": _source_link(p1l11),
        },
    ]


def _unique_values() -> list[dict]:
    return [
        {
            "title": "白箱可审计",
            "plain": "能看到状态场里哪些东西强、哪些预测强、哪些行动被选中。",
            "why_it_matters": "以后做桌宠或开放世界 agent 时, 出错后可以追溯原因, 不是只看黑箱回答。",
        },
        {
            "title": "行动反馈闭环",
            "plain": "写字、回读、替换、提交这些行动会产生反馈, 反馈又影响下次行动。",
            "why_it_matters": "这让 AP 更像一个会试、会改、会形成习惯的经验系统。",
        },
        {
            "title": "教师可退火",
            "plain": "一开始可以让老师辅助, 后面变成只奖惩, 最后关闭老师验证是否学会。",
            "why_it_matters": "适合做长期教育系统, 也适合未来 LLM 当教师而不是当代写器。",
        },
        {
            "title": "统一状态场",
            "plain": "文字、图像、声音、动作、感受、奖惩都能作为一等信息参与认知。",
            "why_it_matters": "这更接近多模态身体化经验, 不只是文本补全文字。",
        },
        {
            "title": "可接入真实世界",
            "plain": "后续可以接桌面截图、摄像头、麦克风、键鼠软沙箱。",
            "why_it_matters": "它适合作为桌宠/软沙箱 agent 的认知底座, 先在受控场景打磨, 再挑战开放环境。",
        },
    ]


def _proves() -> list[str]:
    return [
        "APV2.1 当前已证明受控课程中的积木泛化雏形, 不是只会复读单个教学样本。",
        "teacher-off 阶段能在无教师 action_bias/state_items/feedback 下保留部分草稿修订能力。",
        "AP 可以出现更拟人的过程: 写一点、手滑、回读、感觉不对、局部替换、再提交。",
        "状态场能量、C* 预测、修订机会和行动驱动力可以被导出成可审计证据。",
        "LLM/教师可作为外部教育者或裁判, 不等于 AP 本体由 LLM 代写。",
    ]


def _does_not_prove() -> list[str]:
    return [
        "这还不是开放世界通用智能证明。",
        "这还不是证明 AP 已经超过 Transformer 或大模型。",
        "这还不是完整真实视觉/语音理解, 目前多模态仍是受控语义桥接和观测台重建。",
        "当前仍有先天规则、教师协议和工程脚手架, 只是已经开始验证脚手架可退火/可关闭。",
        "text_commit 是内部草稿闭合 trace, 不是现实网络发送。",
    ]


def _faq() -> list[dict]:
    return [
        {
            "question": "AP 是什么?",
            "answer": "AP 是一个白箱持续认知原型。它不是只输入一句话就输出一句话, 而是每个 tick 把输入、记忆、预测、行动、感受、反馈放进一个连续变化的状态场里。",
        },
        {
            "question": "它和 Transformer 最大区别是什么?",
            "answer": "Transformer 强在大规模语言建模和通用知识生成。APV2.1 当前展示的是另一条路线: 连续状态场、行动反馈、teacher-off 学习保持、白箱可审计过程。它们不是谁替代谁, 更像可以互补。",
        },
        {
            "question": "这是不是纯 if-else?",
            "answer": "不是。当前原型有规则和脚手架, 但测试重点是规则退火后, 状态场、预测、认知感受、行动后果记忆是否还能组织行为。teacher-off 就是为了检查这一点。",
        },
        {
            "question": "LLM 有没有代写?",
            "answer": "没有把最终答案作为 teacher-off 行动参数塞给 AP。LLM/教师的定位是外部教师、裁判或未来语言辅助, 不是替 AP 执行动作的隐藏模块。",
        },
        {
            "question": "为什么小白值得关心?",
            "answer": "因为它展示了一种可教育、可解释、可回看、可逐步接入真实世界的 agent 路线。它现在还小, 但方向和普通聊天机器人不一样。",
        },
    ]


def _build_payload(public3: dict, p1l7b: dict, p1l9: dict, p1l10: dict, p1l11: dict) -> dict:
    sources = {
        "public3": public3,
        "p1l7b": p1l7b,
        "p1l9": p1l9,
        "p1l10": p1l10,
        "p1l11": p1l11,
    }
    source_passed = {key: _source_passed(value) for key, value in sources.items()}
    source_feedback = {key: _source_feedback(value) for key, value in sources.items()}
    claim_cards = _claim_cards(public3, p1l7b, p1l9, p1l10, p1l11)
    comparison = _transformer_comparison()
    experiments = _representative_experiments(public3, p1l7b, p1l9, p1l10, p1l11)
    values = _unique_values()
    pass_conditions = {
        "source_public3_passed": source_passed["public3"],
        "source_p1l7b_passed": source_passed["p1l7b"],
        "source_p1l9_passed": source_passed["p1l9"],
        "source_p1l10_passed": source_passed["p1l10"],
        "source_p1l11_passed": source_passed["p1l11"],
        "all_sources_read_only": all(value == "none" for value in source_feedback.values()),
        "has_transformer_comparison": len(comparison) >= 5,
        "has_beginner_claims": len(claim_cards) >= 5,
        "has_representative_experiments": len(experiments) >= 6,
        "has_unique_values": len(values) >= 5,
        "p1l11_teacher_off_commit_visible": (p1l11.get("summary", {}) or {}).get("teacher_off_final_commit") == "黄色香蕉在右边",
    }
    return {
        "schema_id": "public4_apv21_beginner_evidence_showcase/v1",
        "title": "APV2.1 给小白看的拟人证据总展板",
        "artifact_id": ARTIFACT_ID,
        "cognition_feedback": "none",
        "source_paths": {
            "public3": _rel_artifact(PUBLIC3_JSON),
            "p1l7b": _rel_artifact(P1L7B_JSON),
            "p1l9": _rel_artifact(P1L9_JSON),
            "p1l10": _rel_artifact(P1L10_JSON),
            "p1l11": _rel_artifact(P1L11_JSON),
        },
        "source_passed": source_passed,
        "source_cognition_feedback": source_feedback,
        "plain_intro": (
            "APV2.1 是一个会持续看、想、试、改、记的白箱认知原型。"
            "这组实验不是在证明它已经无所不能, 而是在证明一种不同于普通聊天模型的路线: "
            "状态场、经验召回、行动反馈、教育退火和可审计过程。"
        ),
        "research_intro": (
            "Public-4 是只读综合展示页, 聚合 Public-3 的积木泛化证据和 P1-L-11 的长时多模态证据。"
            "它不运行 AP, 不写回状态池或学习层。"
        ),
        "claim_cards": claim_cards,
        "transformer_comparison": comparison,
        "representative_experiments": experiments,
        "unique_values": values,
        "proves": _proves(),
        "does_not_prove": _does_not_prove(),
        "faq": _faq(),
        "linked_artifacts": {
            "public3_html": _source_link(public3),
            "p1l7b_html": _source_link(p1l7b),
            "p1l9_html": _source_link(p1l9),
            "p1l10_html": _source_link(p1l10),
            "p1l11_html": _source_link(p1l11),
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "headline": "APV2.1 已展示受控课程泛化、teacher-off 保留、拟人草稿修订和白箱状态场证据。",
            "one_sentence_for_friends": "它不是另一个聊天模型, 更像一个能被教学、能回读修错、能把状态场和行动过程摊开给你看的认知原型。",
            "best_public_evidence": [
                "Public-3: 从积木教学到 3 seed / 117 trial / 1920 tick 稳定裁判。",
                "P1-L-11: 106 tick 长时播放器, teacher-off 最终内部提交 黄色香蕉在右边。",
            ],
        },
    }


def _card_html(card: dict) -> str:
    return (
        f"<article class='card'><div class='kicker'>{_html_escape(card.get('source', ''))}</div>"
        f"<h3>{_html_escape(card.get('title', ''))}</h3>"
        f"<p>{_html_escape(card.get('plain', ''))}</p>"
        f"<p class='evidence'>{_html_escape(card.get('evidence', ''))}</p>"
        f"<div class='value'>{_html_escape(card.get('value', ''))}</div>"
        f"<a href='{_html_escape(card.get('artifact', ''))}'>查看证据</a></article>"
    )


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    claims = "".join(_card_html(card) for card in list(payload.get("claim_cards", []) or []))
    values = "".join(
        f"<article class='mini'><h3>{_html_escape(row.get('title'))}</h3><p>{_html_escape(row.get('plain'))}</p><p class='why'>{_html_escape(row.get('why_it_matters'))}</p></article>"
        for row in list(payload.get("unique_values", []) or [])
    )
    comparison = "".join(
        f"<tr><td>{_html_escape(row.get('dimension'))}</td><td>{_html_escape(row.get('transformer'))}</td><td>{_html_escape(row.get('apv21'))}</td></tr>"
        for row in list(payload.get("transformer_comparison", []) or [])
    )
    experiments = "".join(
        f"<tr><td>{_html_escape(row.get('name'))}</td><td>{_html_escape(row.get('question'))}</td><td>{_html_escape(row.get('result'))}</td><td>{_html_escape(row.get('meaning'))}</td><td><a href='{_html_escape(row.get('artifact'))}'>打开</a></td></tr>"
        for row in list(payload.get("representative_experiments", []) or [])
    )
    proves = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("proves", []) or []))
    does_not = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("does_not_prove", []) or []))
    faq = "".join(
        f"<details><summary>{_html_escape(row.get('question'))}</summary><p>{_html_escape(row.get('answer'))}</p></details>"
        for row in list(payload.get("faq", []) or [])
    )
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    links = "".join(
        f"<li><a href='{_html_escape(href)}'>{_html_escape(name)}</a></li>"
        for name, href in dict(payload.get("linked_artifacts", {}) or {}).items()
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 给小白看的拟人证据总展板</title>
  <style>
    :root {{ color-scheme: light; --ink:#17212b; --muted:#60758a; --line:#d7e1ea; --bg:#f6f8fb; --panel:#ffffff; --green:#1f6f68; --blue:#2b6cb0; --amber:#b7791f; --red:#a34b38; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.68 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ min-height:92vh; display:grid; align-content:center; padding:56px; background:linear-gradient(rgba(247,250,252,.72),rgba(247,250,252,.88)), url('../p1l11_long_multimodal_evidence_player/p1l11_key_cognitive_frames.png') center/cover no-repeat; border-bottom:1px solid var(--line); }}
    h1 {{ font-size:46px; line-height:1.16; margin:0 0 18px; letter-spacing:0; max-width:980px; }}
    .lead {{ font-size:20px; color:#405261; max-width:920px; }}
    .hero-box {{ max-width:1020px; background:rgba(255,255,255,.84); border:1px solid var(--line); border-radius:8px; padding:28px; backdrop-filter: blur(4px); }}
    main {{ max-width:1280px; margin:0 auto; padding:26px; }}
    h2 {{ margin:0 0 14px; font-size:27px; }}
    h3 {{ margin:0 0 10px; font-size:18px; }}
    p {{ color:var(--muted); margin:0 0 12px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:16px; }}
    .two {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
    .panel,.card,.mini {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:18px; margin-bottom:16px; }}
    .card {{ min-height:265px; display:flex; flex-direction:column; }}
    .kicker {{ color:var(--blue); font-size:13px; font-weight:700; margin-bottom:8px; }}
    .evidence {{ color:#263b4d; }}
    .value {{ color:var(--green); font-weight:700; margin-top:auto; margin-bottom:10px; }}
    a {{ color:var(--blue); text-decoration:none; font-weight:700; }}
    a:hover {{ text-decoration:underline; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; }}
    th,td {{ border-top:1px solid var(--line); padding:9px; text-align:left; vertical-align:top; }}
    th {{ background:#eef3f8; color:#405261; }}
    ul {{ line-height:1.9; padding-left:22px; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    code {{ background:#edf3f7; padding:2px 5px; border-radius:4px; }}
    details {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:13px 15px; margin:10px 0; }}
    summary {{ cursor:pointer; font-weight:700; }}
    .tagline {{ display:flex; flex-wrap:wrap; gap:10px; margin-top:18px; }}
    .tagline span {{ background:#fff; border:1px solid var(--line); border-radius:999px; padding:7px 11px; color:#405261; }}
    .yes {{ border-left:4px solid var(--green); }}
    .no {{ border-left:4px solid var(--red); }}
    .why {{ color:#263b4d; }}
    @media (max-width: 920px) {{ header {{ min-height:auto; padding:26px; }} h1 {{ font-size:34px; }} .two {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<header>
  <section class="hero-box">
    <h1>APV2.1 给小白看的拟人证据总展板</h1>
    <p class="lead">{_html_escape(payload.get('plain_intro', ''))}</p>
    <p class="lead"><b>{_html_escape(summary.get('one_sentence_for_friends', ''))}</b></p>
    <div class="tagline"><span>状态场</span><span>teacher-off</span><span>回读修错</span><span>行动反馈</span><span>白箱证据</span><span>cognition_feedback = none</span></div>
  </section>
</header>
<main>
  <section class="panel"><h2>一句话结论</h2><p>{_html_escape(summary.get('headline', ''))}</p><ul>{''.join(f'<li>{_html_escape(row)}</li>' for row in list(summary.get('best_public_evidence', []) or []))}</ul></section>
  <section class="panel"><h2>它究竟做了什么</h2><div class="grid">{claims}</div></section>
  <section class="panel"><h2>和 Transformer / 普通大模型有什么区别</h2><table><thead><tr><th>维度</th><th>Transformer / 普通 LLM</th><th>APV2.1 当前路线</th></tr></thead><tbody>{comparison}</tbody></table></section>
  <section class="panel"><h2>独特能力和价值</h2><div class="grid">{values}</div></section>
  <section class="panel"><h2>代表实验索引</h2><table><thead><tr><th>实验</th><th>问题</th><th>结果</th><th>意义</th><th>链接</th></tr></thead><tbody>{experiments}</tbody></table></section>
  <section class="two">
    <section class="panel yes"><h2>目前能证明什么</h2><ul>{proves}</ul></section>
    <section class="panel no"><h2>还不能证明什么</h2><ul>{does_not}</ul></section>
  </section>
  <section class="panel"><h2>给朋友看的问答</h2>{faq}</section>
  <section class="two">
    <section class="panel"><h2>证据入口</h2><ul>{links}</ul></section>
    <section class="panel"><h2>验收项</h2><ul>{conditions}</ul></section>
  </section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 给小白看的拟人证据总展板",
        "",
        str(payload.get("plain_intro", "")),
        "",
        f"一句话给朋友: {summary.get('one_sentence_for_friends', '')}",
        "",
        "## 它究竟做了什么",
    ]
    for card in list(payload.get("claim_cards", []) or []):
        lines.extend(
            [
                "",
                f"### {card.get('title')}",
                f"- 小白解释: {card.get('plain')}",
                f"- 证据: {card.get('evidence')}",
                f"- 价值: {card.get('value')}",
                f"- 来源: {card.get('source')}",
            ]
        )
    lines.extend(["", "## 和 Transformer 的区别"])
    for row in list(payload.get("transformer_comparison", []) or []):
        lines.append(f"- {row.get('dimension')}: Transformer/LLM: {row.get('transformer')} APV2.1: {row.get('apv21')}")
    lines.extend(["", "## 独特价值"])
    for row in list(payload.get("unique_values", []) or []):
        lines.append(f"- {row.get('title')}: {row.get('plain')} {row.get('why_it_matters')}")
    lines.extend(["", "## 代表实验"])
    for row in list(payload.get("representative_experiments", []) or []):
        lines.append(f"- {row.get('name')}: {row.get('question')} 结果: {row.get('result')} 意义: {row.get('meaning')}")
    lines.extend(["", "## 证明了什么"])
    for row in list(payload.get("proves", []) or []):
        lines.append(f"- {row}")
    lines.extend(["", "## 没证明什么"])
    for row in list(payload.get("does_not_prove", []) or []):
        lines.append(f"- {row}")
    lines.extend(["", "## FAQ"])
    for row in list(payload.get("faq", []) or []):
        lines.append(f"- {row.get('question')} {row.get('answer')}")
    lines.extend(["", "## 验收项"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 证据入口"])
    for name, href in dict(payload.get("linked_artifacts", {}) or {}).items():
        lines.append(f"- {name}: `{href}`")
    lines.append("")
    lines.append("cognition_feedback = none")
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, output_path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(32)
    body_font = _summary_font(22)
    small_font = _summary_font(17)
    metric_font = _summary_font(30)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 112), fill="#ffffff")
    draw.text((44, 26), "APV2.1 给小白看的拟人证据总展板", font=title_font, fill="#17212b")
    draw.text((46, 74), "受控泛化 / teacher-off / 回读修错 / 行动反馈 / 白箱状态场", font=small_font, fill="#60758a")
    metrics = [
        ("Public-3", "3 seed / 117 trial / 1920 tick"),
        ("P1-L-11", "106 tick / teacher-off 黄色香蕉在右边"),
        ("定位", "不是另一个聊天模型, 是白箱认知原型"),
    ]
    y = 146
    for label, value in metrics:
        draw.rounded_rectangle((44, y, 1236, y + 88), radius=8, fill="#ffffff", outline="#d7e1ea")
        draw.text((72, y + 13), label, font=small_font, fill="#60758a")
        draw.text((72, y + 42), value, font=metric_font if len(value) <= 28 else body_font, fill="#1f6f68")
        y += 106
    y += 10
    for text in list(payload.get("proves", []) or [])[:4]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((72, y), line, font=small_font, fill="#17212b")
            y += 24
    draw.rounded_rectangle((44, 620, 1236, 674), radius=8, fill="#ffffff", outline="#d7e1ea")
    draw.text((72, 638), "诚实边界: 受控课程证据, 不是开放世界通用智能证明, 也不是宣称已超过 Transformer。", font=small_font, fill="#60758a")
    image.save(output_path)


def run_public4_apv21_beginner_evidence_showcase(*, output_dir: str | Path | None = None) -> dict:
    public3 = _read_json(PUBLIC3_JSON)
    p1l7b = _read_json(P1L7B_JSON)
    p1l9 = _read_json(P1L9_JSON)
    p1l10 = _read_json(P1L10_JSON)
    p1l11 = _read_json(P1L11_JSON)
    payload = _build_payload(public3, p1l7b, p1l9, p1l10, p1l11)
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    files = {
        "json": output_root / "public4_apv21_beginner_evidence_showcase_latest.json",
        "html": output_root / "APV21_Public4_beginner_evidence_showcase.html",
        "markdown": output_root / "APV21_Public4_beginner_evidence_showcase.md",
        "summary_png": output_root / "APV21_Public4_summary.png",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    files["markdown"].write_text(_markdown(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_public4_apv21_beginner_evidence_showcase(), ensure_ascii=False, indent=2))
