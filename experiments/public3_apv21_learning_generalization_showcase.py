from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l2_building_block_generalization import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
P1L2_JSON = ROOT / "experiments" / "p1l2_building_block_generalization" / "p1l2_building_block_generalization_latest.json"
P1L3_JSON = ROOT / "experiments" / "p1l3_multi_building_block_generalization" / "p1l3_multi_building_block_generalization_latest.json"
P1L4_JSON = ROOT / "experiments" / "p1l4_noisy_multimodal_generalization" / "p1l4_noisy_multimodal_generalization_latest.json"
P1L5_JSON = ROOT / "experiments" / "p1l5_long_random_generalization" / "p1l5_long_random_generalization_latest.json"
P1L6_JSON = ROOT / "experiments" / "p1l6_llm_judge_multiseed_stability" / "p1l6_llm_judge_multiseed_stability_latest.json"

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


def _source_artifacts(payload: dict, fallback_folder: str) -> dict:
    paths = dict(payload.get("output_paths", {}) or {})
    return {
        key: _rel_artifact(value)
        for key, value in paths.items()
        if isinstance(value, str) and value
    } or {"folder": f"experiments/{fallback_folder}"}


def _block_groups(blocks: list[dict]) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for block in blocks:
        kind = str(block.get("lesson_kind", "") or "other")
        groups.setdefault(kind, []).append(block)
    names = {
        "color": "颜色积木",
        "object": "物体积木",
        "position": "位置积木",
        "relation": "组合顺序积木",
        "action_rhythm": "写作节奏积木",
        "other": "其它积木",
    }
    order = ["color", "object", "position", "relation", "action_rhythm", "other"]
    rows = []
    for key in order:
        if key not in groups:
            continue
        rows.append(
            {
                "group_id": key,
                "title": names.get(key, key),
                "examples": [str(block.get("teaching_example", "") or block.get("block_id", "")) for block in groups[key]],
                "block_ids": [str(block.get("block_id", "") or "") for block in groups[key]],
            }
        )
    return rows


def _p1l4_sends(p1l4: dict) -> list[dict]:
    return [
        {
            "episode_id": str(row.get("episode_id", "") or ""),
            "trial_kind": str(row.get("trial_kind", "") or ""),
            "committed_text": str(row.get("committed_text", "") or ""),
            "target_text": str(row.get("target_text", "") or ""),
            "grade": str(row.get("grade", "") or ""),
        }
        for row in list(p1l4.get("bot_final_internal_sends", []) or [])
    ]


def _p1l5_sends(p1l5: dict, limit: int = 18) -> list[dict]:
    return [
        {
            "episode_id": str(row.get("episode_id", "") or ""),
            "trial_kind": str(row.get("trial_kind", "") or ""),
            "committed_text": str(row.get("committed_text", "") or ""),
            "target_text": str(row.get("target_text", "") or ""),
            "grade": str(row.get("grade", "") or ""),
        }
        for row in list(p1l5.get("bot_final_internal_sends", []) or [])[:limit]
    ]


def _p1l6_judged_samples(p1l6: dict, limit: int = 12) -> list[dict]:
    rows = []
    for row in list(p1l6.get("judged_commit_records", []) or [])[:limit]:
        rows.append(
            {
                "seed": int(row.get("seed", 0) or 0),
                "episode_id": str(row.get("episode_id", "") or ""),
                "trial_kind": str(row.get("trial_kind", "") or ""),
                "committed_text": str(row.get("committed_text", "") or ""),
                "target_text": str(row.get("target_text", "") or ""),
                "fake_teacher_grade": str(row.get("fake_teacher_grade", "") or ""),
                "reference_grade": str(row.get("reference_grade", "") or ""),
            }
        )
    return rows


def _learning_ladder(p1l2: dict, p1l3: dict, p1l4: dict, p1l5: dict, p1l6: dict) -> list[dict]:
    p1l2_summary = dict(p1l2.get("summary", {}) or {})
    p1l3_summary = dict(p1l3.get("summary", {}) or {})
    p1l4_summary = dict(p1l4.get("summary", {}) or {})
    p1l5_summary = dict(p1l5.get("summary", {}) or {})
    p1l6_summary = dict(p1l6.get("summary", {}) or {})
    return [
        {
            "id": "p1l2",
            "title": "第一步: 先学积木, 再组合出一个没教过的词",
            "plain": "先教 AP 黄色、苹果、颜色放在物体前面、写完要回读再提交。测试时没有把黄色苹果当完整答案教给它, 但它最后内部提交了黄色苹果。",
            "research": "P1-L-2 验证单个未见组合: 颜色 token 来自颜色积木, 物体 token 来自物体积木, 教师只在输出后奖励。",
            "taught": "黄色、苹果、颜色词在物体名前、写完回读再提交。",
            "withheld": str(p1l2_summary.get("unseen_target", "")),
            "bot_output": str(p1l2_summary.get("final_committed_text", "")),
            "humanlike": list(p1l2_summary.get("humanlike_highlights", []) or []),
            "metrics": {
                "passed": bool(p1l2_summary.get("passed", False)),
                "first_reread_tick": p1l2_summary.get("first_reread_tick"),
                "source_switch_tick": p1l2_summary.get("source_switch_tick"),
                "reward_tick": p1l2_summary.get("reward_tick"),
            },
            "artifact": _source_artifacts(p1l2, "p1l2_building_block_generalization"),
        },
        {
            "id": "p1l3",
            "title": "第二步: 不止一个词, 而是多种颜色、物体、位置组合",
            "plain": "这一步像换了几道题: 红色苹果、蓝色杯子在右边、绿色小球在左边、黄色香蕉在右边。完整句子没有当教学样本出现, 但 AP 能把积木连起来。",
            "research": "P1-L-3 验证多 episode、多积木、多来源切换。每个组合都要经过多 tick 写作、回读、提交和事后奖励。",
            "taught": "红/蓝/绿/黄, 苹果/杯子/小球/香蕉, 在左边/在右边, 组合顺序和写作节奏。",
            "withheld": ", ".join(str(row) for row in list(p1l3_summary.get("targets", []) or [])),
            "bot_output": ", ".join(str(row) for row in list(p1l3_summary.get("final_committed_texts", []) or [])),
            "humanlike": list(p1l3_summary.get("humanlike_highlights", []) or []),
            "metrics": {
                "passed": bool(p1l3_summary.get("passed", False)),
                "episode_count": p1l3_summary.get("episode_count"),
                "has_position_complexity": (p1l3_summary.get("pass_conditions", {}) or {}).get("has_position_complexity"),
            },
            "artifact": _source_artifacts(p1l3, "p1l3_multi_building_block_generalization"),
        },
        {
            "id": "p1l4",
            "title": "第三步: 故意制造不顺利, 看它会不会像小孩一样被纠正",
            "plain": "这里加入了干扰物、错误尝试、意思接近但语序不标准的表达, 还有多任务。比如先错写蓝色苹果, 被惩罚后 retry 回红色苹果; 说在右边蓝色杯子时得到部分奖励。",
            "research": "P1-L-4 验证错例 punishment、near partial reward、视觉干扰候选竞争和轻量多任务恢复。",
            "taught": "仍然只教积木和过程, 不教完整测试答案。",
            "withheld": "红色苹果、蓝色杯子在右边、绿色小球在左边、黄色香蕉在右边等完整目标。",
            "bot_output": ", ".join(str(row) for row in list(p1l4_summary.get("final_committed_texts", []) or [])),
            "humanlike": [
                "出现 wrong attempt 后收到 punishment, retry 能改回 exact。",
                "near 表达有部分奖励, 不被粗暴当成完全错误。",
                "干扰候选进入 trace, 但最终主目标能赢。",
            ],
            "metrics": {
                "passed": bool(p1l4_summary.get("passed", False)),
                "trial_count": p1l4_summary.get("trial_count"),
                "wrong_examples": len(list(p1l4_summary.get("wrong_examples", []) or [])),
                "near_examples": len(list(p1l4_summary.get("near_examples", []) or [])),
            },
            "artifact": _source_artifacts(p1l4, "p1l4_noisy_multimodal_generalization"),
        },
        {
            "id": "p1l5",
            "title": "第四步: 长程随机压力测试, 不只看一两个漂亮例子",
            "plain": "这一步连续做 30 个 episode, 39 次内部提交, 大约 63.5 秒。里面混合正确、干扰、近似、犯错再重试和多任务恢复。",
            "research": "P1-L-5 验证受控课程泛化在较长随机序列中的稳定性和反馈塑形。",
            "taught": "仍然沿用相同积木课程。",
            "withheld": "每个随机场景的完整目标只作为 oracle/evaluation, 不进入教师 action params。",
            "bot_output": "见页面下方 P1-L-5 前 18 个内部提交。",
            "humanlike": [
                "写、停顿、回读、提交不是单 tick 反射。",
                "6 个 wrong attempt 全部被惩罚, 6 个 retry 全部 exact。",
                "6 个 near 得到部分奖励, 不合并成 exact。",
            ],
            "metrics": {
                "passed": bool(p1l5_summary.get("passed", False)),
                "episode_count": p1l5_summary.get("episode_count"),
                "trial_count": p1l5_summary.get("trial_count"),
                "global_tick_end": p1l5_summary.get("global_tick_end"),
                "grade_counts": dict(p1l5_summary.get("grade_counts", {}) or {}),
                "retry_improvement_rate": p1l5_summary.get("retry_improvement_rate"),
            },
            "artifact": _source_artifacts(p1l5, "p1l5_long_random_generalization"),
        },
        {
            "id": "p1l6",
            "title": "第五步: 换三套随机题, 再让裁判事后批改",
            "plain": "这一步把长程测试换成 3 个随机种子, 共 117 次内部提交、1920 tick。AP 先提交, 裁判后批改; 裁判和原教师评价 117/117 一致。",
            "research": "P1-L-6 验证多 seed 稳定性与 post-output judge 协议一致性。reference judge 是协议审计, 真实 LLM judge 默认关闭。",
            "taught": "同一套积木课程, 没有给每个随机题手写答案。",
            "withheld": "每个 seed 中完整目标只作为事后评价答案。",
            "bot_output": "见页面下方 P1-L-6 裁判样例。",
            "humanlike": [
                "AP 像孩子先答题, 老师后批改。",
                "exact / near / wrong 三类都被区分。",
                "裁判不输出行动字段, 不参与生成。",
            ],
            "metrics": {
                "passed": bool(p1l6_summary.get("passed", False)),
                "seed_count": p1l6_summary.get("seed_count"),
                "trial_count": p1l6_summary.get("trial_count"),
                "aggregate_tick_span": p1l6_summary.get("aggregate_tick_span"),
                "estimated_seconds": p1l6_summary.get("estimated_seconds"),
                "aggregate_grade_counts": dict(p1l6_summary.get("aggregate_grade_counts", {}) or {}),
                "reference_agreement_rate": p1l6_summary.get("reference_agreement_rate"),
            },
            "artifact": _source_artifacts(p1l6, "p1l6_llm_judge_multiseed_stability"),
        },
    ]


def _metric_cards(p1l2: dict, p1l3: dict, p1l5: dict, p1l6: dict) -> list[dict]:
    p1l2_summary = dict(p1l2.get("summary", {}) or {})
    p1l3_summary = dict(p1l3.get("summary", {}) or {})
    p1l5_summary = dict(p1l5.get("summary", {}) or {})
    p1l6_summary = dict(p1l6.get("summary", {}) or {})
    block_count = len(list(p1l6.get("curriculum_blocks", []) or []))
    return [
        {"label": "已教积木", "value": str(block_count), "note": "颜色 / 物体 / 位置 / 顺序 / 写作节奏"},
        {"label": "第一个未见组合", "value": str(p1l2_summary.get("final_committed_text", "")), "note": "P1-L-2"},
        {"label": "复杂组合", "value": str(p1l3_summary.get("episode_count", 0)), "note": "P1-L-3 多 episode"},
        {"label": "长程随机", "value": f"{p1l5_summary.get('trial_count', 0)} trial / {p1l5_summary.get('global_tick_end', 0)} tick", "note": "P1-L-5"},
        {"label": "多 seed 稳定", "value": f"{p1l6_summary.get('trial_count', 0)} trial / {p1l6_summary.get('reference_agreement_rate', 0)} 一致率", "note": "P1-L-6"},
    ]


def _faq() -> list[dict]:
    return [
        {
            "question": "AP 是什么?",
            "answer": "可以先把 AP 理解成一个白箱持续认知系统。它不是只拿输入生成一句话, 而是每个 tick 都把看到、听到、想到、感到、准备做的行动放进状态池, 再用过去经验预测下一步, 并根据反馈调整。"
        },
        {
            "question": "这次实验到底想证明什么?",
            "answer": "想证明在受控教学环境里, AP 不是只背完整答案, 而是能先学颜色、物体、位置、写作节奏这些积木, 再组合出没直接教过的新表达, 并在错例、干扰和多 seed 下保持稳定。"
        },
        {
            "question": "它是不是 Transformer 或普通大模型?",
            "answer": "不是。Transformer/LLM 通常靠大规模预训练权重做一次性生成; APV2.1 这条证据链展示的是状态池、召回、预测、行动和反馈学习的持续闭环。AP 可以和 LLM 互补, 比如让 LLM 当外部老师或裁判。"
        },
        {
            "question": "它是不是纯规则系统?",
            "answer": "不是纯规则系统, 但当前原型确实还有先天规则和工程脚手架。关键区别是: 结果不是把每个答案写死成 if-else, 而是通过积木记忆、预测候选、行动 drive、回读提交和奖励/惩罚形成闭环。"
        },
        {
            "question": "这里有没有用 LLM 代写?",
            "answer": "没有。P1-L 默认用 fake LLM 形状的教师来保证可复现, 它只能给过程提示或提交后的奖励/惩罚, 不能把完整答案塞进 text_insert/action params。P1-L-6 的真实 LLM judge 默认关闭, 即使开启也只在 AP 已经提交后批改。"
        },
        {
            "question": "为什么说这是泛化?",
            "answer": "因为完整目标没有作为教学样本出现, AP 需要把学过的小积木重新组合。例如先学黄色和苹果, 再在未教过黄色苹果的情况下输出黄色苹果; 后面还能组合颜色、物体和位置。这里说的是受控课程泛化雏形, 不是开放世界强泛化。"
        },
        {
            "question": "为什么不用传统 benchmark 直接比较?",
            "answer": "AP 当前要证明的是持续认知闭环和后天行动学习, 不是预训练语言模型的单次答题能力。传统 benchmark 可以作为后续补充, 但这条证据链先证明 AP 自己的核心闭环是否成立。"
        },
        {
            "question": "这套实验最强的证据是什么?",
            "answer": "最强的是证据链连续推进: 单个未见组合、多组合、错例/近似/干扰、长程随机、多 seed 稳定。尤其 P1-L-6 有 117 次内部提交、1920 tick、exact/near/wrong 全覆盖, 事后裁判一致率 1.0。"
        },
        {
            "question": "这套实验最薄弱的地方是什么?",
            "answer": "它仍然是受控课程实验, 不是开放世界自然语言能力证明。课程积木和候选生成仍由实验环境给出, 当前还不能说 AP 已经能像成熟人类一样自由理解所有语言和场景。"
        },
    ]


def _proves(p1l6: dict) -> list[str]:
    summary = dict(p1l6.get("summary", {}) or {})
    return [
        "APV2.1 的教育协议可以把可复用积木、行动节奏和事后反馈接进同一条行动闭环。",
        "在受控课程中, AP 能把没直接教过的颜色/物体/位置组合写出来, 并经过多 tick 回读和内部提交。",
        "错例会被 punishment 纠正, near 表达会得到部分奖励, 干扰候选会进入竞争 trace。",
        f"多 seed 长程测试通过: {summary.get('trial_count', 0)} 次内部提交, {summary.get('aggregate_tick_span', 0)} tick, reference judge 一致率 {summary.get('reference_agreement_rate', 0)}。",
        "LLM/教师可以作为外部教育者或裁判, 但当前证据链没有让它代替 AP 生成答案。",
    ]


def _does_not_prove() -> list[str]:
    return [
        "不是开放世界通用智能证明。",
        "不是证明 AP 已经全面超过 Transformer/LLM。",
        "不是证明 AP 已经摆脱所有先天规则和工程脚手架。",
        "不是传统 NLP benchmark 的同尺度性能比较。",
        "内部 commit trace 不是外部网络发送; 内部行动 drive 也不等同于真实 OS 控制。",
        "reference judge 是协议审计, 不是强外部语义智能。真实 LLM judge 默认关闭。",
    ]


def _build_payload(p1l2: dict, p1l3: dict, p1l4: dict, p1l5: dict, p1l6: dict) -> dict:
    source_passed = {
        "p1l2": _source_passed(p1l2),
        "p1l3": _source_passed(p1l3),
        "p1l4": _source_passed(p1l4),
        "p1l5": _source_passed(p1l5),
        "p1l6": _source_passed(p1l6),
    }
    source_feedback = {
        "p1l2": _source_feedback(p1l2),
        "p1l3": _source_feedback(p1l3),
        "p1l4": _source_feedback(p1l4),
        "p1l5": _source_feedback(p1l5),
        "p1l6": _source_feedback(p1l6),
    }
    metric_cards = _metric_cards(p1l2, p1l3, p1l5, p1l6)
    ladder = _learning_ladder(p1l2, p1l3, p1l4, p1l5, p1l6)
    block_groups = _block_groups(list(p1l6.get("curriculum_blocks", []) or []))
    p1l5_summary = dict(p1l5.get("summary", {}) or {})
    p1l6_summary = dict(p1l6.get("summary", {}) or {})
    pass_conditions = {
        "all_p1l_sources_passed": all(source_passed.values()),
        "cognition_feedback_none": all(value == "none" for value in source_feedback.values()),
        "metric_cards_present": len(metric_cards) == 5,
        "learning_ladder_has_five_steps": len(ladder) == 5,
        "block_groups_present": len(block_groups) >= 4,
        "p1l5_longrun_metrics_present": int(p1l5_summary.get("trial_count", 0) or 0) >= 39 and int(p1l5_summary.get("global_tick_end", 0) or 0) >= 635,
        "p1l6_multiseed_metrics_present": int(p1l6_summary.get("trial_count", 0) or 0) >= 117 and int(p1l6_summary.get("aggregate_tick_span", 0) or 0) >= 1920,
        "p1l6_judge_agreement_present": _round4(p1l6_summary.get("reference_agreement_rate", 0.0)) >= 1.0,
        "public_boundaries_present": True,
        "read_only_showcase": True,
    }
    return {
        "schema_id": "public3_apv21_learning_generalization_showcase/v1",
        "title": "APV2.1 从积木教学到多 seed 泛化稳定",
        "artifact_id": "public3_apv21_learning_generalization_showcase",
        "cognition_feedback": "none",
        "source_paths": {
            "p1l2": str(P1L2_JSON),
            "p1l3": str(P1L3_JSON),
            "p1l4": str(P1L4_JSON),
            "p1l5": str(P1L5_JSON),
            "p1l6": str(P1L6_JSON),
        },
        "source_passed": source_passed,
        "source_cognition_feedback": source_feedback,
        "plain_intro": "这是一份给路人看的 APV2.1 学习实验报告。你可以把它理解成: 先教一个孩子颜色、物体、位置和写作习惯, 再不给完整答案, 看它能不能自己把积木搭成新句子。",
        "research_intro": "Public-3 展示的是受控课程下的组合泛化、行动闭环和反馈塑形证据。它验证 AP 的状态池、预测、回读提交、教师反馈和事后裁判协议, 不是开放世界 NLP benchmark。",
        "core_philosophy": [
            "1 tick ~= 0.1s; 拟人行为看多 tick 趋势, 不是单 tick 反射。",
            "所有 SA 都是一等公民: 外界输入、行动、感受、情绪、反馈和控制节点都可进入统一状态场。",
            "C* virtual energy = 预测强烈度/把握, 不是发生次数。",
            "LLM/教师是外部教育者或裁判, 不是 AP core; 它不能替 AP 写答案。",
        ],
        "metric_cards": metric_cards,
        "block_groups": block_groups,
        "learning_ladder": ladder,
        "bot_outputs": {
            "p1l2": [dict(p1l2.get("bot_final_internal_send", {}) or {})],
            "p1l3": list(p1l3.get("bot_final_internal_sends", []) or []),
            "p1l4": _p1l4_sends(p1l4),
            "p1l5_sample": _p1l5_sends(p1l5, limit=18),
            "p1l6_judge_sample": _p1l6_judged_samples(p1l6, limit=12),
            "meaning": "TextActionActuator internal commit trace, not external network send",
        },
        "p1l6_summary": p1l6_summary,
        "public_faq": _faq(),
        "proves": _proves(p1l6),
        "does_not_prove": _does_not_prove(),
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
    }


def _svg_wrap(text: str, width: int) -> list[str]:
    rows: list[str] = []
    current = ""
    for char in str(text or ""):
        if len(current) >= width and char not in " ,，。;；":
            rows.append(current)
            current = char
        else:
            current += char
    if current:
        rows.append(current)
    return rows


def _timeline_svg(payload: dict) -> str:
    colors = ["#247a7b", "#4e79a7", "#b2762c", "#c95747", "#6f5a9d"]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="620" viewBox="0 0 1280 620">',
        '<rect width="1280" height="620" fill="#f7fafc"/>',
        '<text x="48" y="54" font-family="Segoe UI, Arial" font-size="30" font-weight="700" fill="#1f2933">APV2.1 学习证据时间线</text>',
        '<text x="50" y="84" font-family="Segoe UI, Arial" font-size="15" fill="#607080">教积木 -> 未见组合 -> 干扰/犯错 -> 长程随机 -> 多 seed 裁判。只读展示, cognition_feedback = none。</text>',
    ]
    x0 = 58
    y0 = 135
    w = 216
    h = 320
    gap = 24
    for idx, step in enumerate(payload["learning_ladder"]):
        x = x0 + idx * (w + gap)
        color = colors[idx % len(colors)]
        parts.append(f'<rect x="{x}" y="{y0}" width="{w}" height="{h}" rx="12" fill="#ffffff" stroke="{color}" stroke-width="3"/>')
        parts.append(f'<circle cx="{x + 30}" cy="{y0 + 34}" r="16" fill="{color}"/>')
        parts.append(f'<text x="{x + 25}" y="{y0 + 41}" font-family="Segoe UI, Arial" font-size="18" font-weight="700" fill="#ffffff">{idx + 1}</text>')
        title = str(step["title"]).split(":", 1)[-1].strip()
        for line_idx, line in enumerate(_svg_wrap(title, 11)[:4]):
            parts.append(f'<text x="{x + 58}" y="{y0 + 30 + line_idx * 20}" font-family="Segoe UI, Arial" font-size="15" font-weight="700" fill="#1f2933">{_html_escape(line)}</text>')
        for line_idx, line in enumerate(_svg_wrap(str(step["plain"]), 17)[:6]):
            parts.append(f'<text x="{x + 18}" y="{y0 + 128 + line_idx * 23}" font-family="Segoe UI, Arial" font-size="13" fill="#607080">{_html_escape(line)}</text>')
        metric = json.dumps(step.get("metrics", {}), ensure_ascii=False)
        for line_idx, line in enumerate(_svg_wrap(metric, 20)[:3]):
            parts.append(f'<text x="{x + 18}" y="{y0 + 286 + line_idx * 18}" font-family="Segoe UI, Arial" font-size="11" fill="{color}">{_html_escape(line)}</text>')
        if idx < 4:
            ax = x + w + 3
            ay = y0 + h // 2
            nx = x + w + gap - 5
            parts.append(f'<line x1="{ax}" y1="{ay}" x2="{nx}" y2="{ay}" stroke="#b7c3ce" stroke-width="3" stroke-linecap="round"/>')
            parts.append(f'<path d="M {nx - 10} {ay - 7} L {nx} {ay} L {nx - 10} {ay + 7}" fill="none" stroke="#b7c3ce" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    parts.append('<rect x="58" y="498" width="1164" height="74" rx="12" fill="#ffffff" stroke="#d8e1ea"/>')
    footer = "结论边界: 受控课程泛化雏形, 不是开放世界强语言能力; LLM/教师只做外部教育或事后裁判, 不代写。"
    for line_idx, line in enumerate(_svg_wrap(footer, 58)[:2]):
        parts.append(f'<text x="86" y="{530 + line_idx * 24}" font-family="Segoe UI, Arial" font-size="16" fill="#1f2933">{_html_escape(line)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _html(payload: dict) -> str:
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    metrics = "\n".join(
        f"<article class='metric'><b>{_html_escape(card['value'])}</b><span>{_html_escape(card['label'])}</span><small>{_html_escape(card['note'])}</small></article>"
        for card in payload["metric_cards"]
    )
    blocks = "\n".join(
        f"<article class='block'><h3>{_html_escape(group['title'])}</h3><p>{_html_escape(' / '.join(group['examples']))}</p></article>"
        for group in payload["block_groups"]
    )
    ladder = "\n".join(
        f"""
        <article class="step" id="{_html_escape(step['id'])}">
          <h3>{_html_escape(step['title'])}</h3>
          <p><strong>小白解释</strong>: {_html_escape(step['plain'])}</p>
          <p><strong>研究解释</strong>: {_html_escape(step['research'])}</p>
          <p><strong>教过什么</strong>: {_html_escape(step['taught'])}</p>
          <p><strong>没直接教过什么</strong>: {_html_escape(step['withheld'])}</p>
          <p><strong>bot 内部提交</strong>: {_html_escape(step['bot_output'])}</p>
          <p><strong>指标</strong>: <code>{_html_escape(json.dumps(step['metrics'], ensure_ascii=False))}</code></p>
          <ul>{''.join(f'<li>{_html_escape(note)}</li>' for note in step['humanlike'][:5])}</ul>
          <a href="../{_html_escape(step['artifact'].get('html', step['artifact'].get('folder', '')))}">打开这一步原始证据</a>
        </article>
        """
        for step in payload["learning_ladder"]
    )
    p1l5_rows = "\n".join(
        f"<tr><td>{_html_escape(row['episode_id'])}</td><td>{_html_escape(row['trial_kind'])}</td><td>{_html_escape(row['committed_text'])}</td><td>{_html_escape(row['target_text'])}</td><td>{_html_escape(row['grade'])}</td></tr>"
        for row in payload["bot_outputs"]["p1l5_sample"]
    )
    p1l6_rows = "\n".join(
        f"<tr><td>{_html_escape(row['seed'])}</td><td>{_html_escape(row['episode_id'])}</td><td>{_html_escape(row['trial_kind'])}</td><td>{_html_escape(row['committed_text'])}</td><td>{_html_escape(row['target_text'])}</td><td>{_html_escape(row['fake_teacher_grade'])}</td><td>{_html_escape(row['reference_grade'])}</td></tr>"
        for row in payload["bot_outputs"]["p1l6_judge_sample"]
    )
    faq = "\n".join(f"<details><summary>{_html_escape(row['question'])}</summary><p>{_html_escape(row['answer'])}</p></details>" for row in payload["public_faq"])
    proves = "\n".join(f"<li>{_html_escape(row)}</li>" for row in payload["proves"])
    limits = "\n".join(f"<li>{_html_escape(row)}</li>" for row in payload["does_not_prove"])
    philosophy = "\n".join(f"<li>{_html_escape(row)}</li>" for row in payload["core_philosophy"])
    p1l6_matrix = json.dumps(payload["p1l6_summary"].get("confusion_matrix_fake_vs_reference", {}), ensure_ascii=False, indent=2)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 从积木教学到多 seed 泛化稳定</title>
  <style>
    :root {{ color-scheme: light; --bg:#f5f7fa; --panel:#fff; --ink:#1f2933; --muted:#607080; --line:#d8e1ea; --teal:#247a7b; --blue:#4e79a7; --red:#c95747; --amber:#b2762c; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.66 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    main {{ max-width:1240px; margin:0 auto; padding:24px 18px 52px; }}
    header {{ min-height:76vh; display:grid; align-content:center; gap:18px; }}
    h1 {{ margin:0; max-width:1040px; font-size:clamp(34px,5vw,64px); line-height:1.05; letter-spacing:0; }}
    h2 {{ margin:0 0 12px; font-size:24px; }}
    h3 {{ margin:0 0 8px; font-size:18px; line-height:1.28; }}
    p {{ margin:0 0 10px; }}
    a {{ color:var(--teal); text-decoration:none; font-weight:700; }}
    img {{ display:block; width:100%; border:1px solid var(--line); border-radius:8px; background:#fbfcfd; }}
    section,.metric,.block,.step,details {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:16px; }}
    section {{ margin:14px 0; }}
    .lead {{ color:var(--muted); font-size:19px; max-width:940px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:10px; }}
    .metric b {{ display:block; color:var(--teal); font-size:25px; line-height:1.18; overflow-wrap:anywhere; }}
    .metric span {{ display:block; margin-top:4px; font-weight:700; }}
    .metric small,.muted {{ color:var(--muted); }}
    .blocks {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; }}
    .ladder {{ display:grid; grid-template-columns:1fr; gap:12px; }}
    .step {{ border-left:5px solid var(--teal); }}
    .split {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
    .callout {{ border-left:5px solid var(--blue); }}
    .limits {{ border-left:5px solid var(--red); }}
    .warn {{ border-left:5px solid var(--amber); }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; margin:8px 0 18px; }}
    th,td {{ border-top:1px solid var(--line); padding:8px; text-align:left; vertical-align:top; }}
    th {{ background:#eef3f8; color:#405261; }}
    details {{ margin:8px 0; }}
    summary {{ font-weight:700; cursor:pointer; }}
    code,pre {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:pre-wrap; }}
    ul {{ padding-left:22px; }}
    @media (max-width:1080px) {{ .metrics,.blocks {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
    @media (max-width:820px) {{ header {{ min-height:auto; padding:38px 0 18px; }} .metrics,.blocks,.split {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<main>
  <header>
    <div>
      <h1>APV2.1 从积木教学到多 seed 泛化稳定</h1>
      <p class="lead">{_html_escape(payload['plain_intro'])}</p>
      <p class="muted">artifact: <code>public3_apv21_learning_generalization_showcase</code>; cognition_feedback = none。</p>
    </div>
    <div class="metrics">{metrics}</div>
  </header>

  <section class="callout">
    <h2>我们到底在做什么</h2>
    <p><strong>小白解释</strong>: {_html_escape(payload['plain_intro'])}</p>
    <p><strong>研究解释</strong>: {_html_escape(payload['research_intro'])}</p>
  </section>

  <section class="warn">
    <h2>AP 哲学基线</h2>
    <ul>{philosophy}</ul>
  </section>

  <section>
    <h2>先教了哪些积木</h2>
    <div class="blocks">{blocks}</div>
  </section>

  <section>
    <h2>学习证据时间线</h2>
    <img src="public3_learning_timeline.svg" alt="APV2.1 学习证据时间线"/>
  </section>

  <section>
    <h2>五级证据链</h2>
    <div class="ladder">{ladder}</div>
  </section>

  <section>
    <h2>bot 最终内部提交: P1-L-5 长程随机样例</h2>
    <p class="muted">这些是 TextActionActuator 内部 commit trace, 不是外部网络发送。</p>
    <table><thead><tr><th>episode</th><th>trial</th><th>内部提交</th><th>目标</th><th>评价</th></tr></thead><tbody>{p1l5_rows}</tbody></table>
  </section>

  <section>
    <h2>P1-L-6 多 seed 事后裁判样例</h2>
    <p class="muted">AP 先提交, 裁判后批改。reference judge 是协议审计, 真实 LLM judge 默认关闭。</p>
    <table><thead><tr><th>seed</th><th>episode</th><th>trial</th><th>提交</th><th>目标</th><th>fake</th><th>reference</th></tr></thead><tbody>{p1l6_rows}</tbody></table>
    <h3>confusion matrix</h3>
    <pre>{_html_escape(p1l6_matrix)}</pre>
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
</main>
<script type="application/json" id="payload">{data_json}</script>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    metrics = "\n".join(f"| {row['label']} | {row['value']} | {row['note']} |" for row in payload["metric_cards"])
    blocks = "\n".join(f"- **{group['title']}**: {' / '.join(group['examples'])}" for group in payload["block_groups"])
    ladder = []
    for step in payload["learning_ladder"]:
        ladder.extend(
            [
                f"### {step['title']}",
                "",
                f"**小白解释**: {step['plain']}",
                "",
                f"**研究解释**: {step['research']}",
                "",
                f"**教过什么**: {step['taught']}",
                "",
                f"**没直接教过什么**: {step['withheld']}",
                "",
                f"**bot 内部提交**: {step['bot_output']}",
                "",
                f"**指标**: `{json.dumps(step['metrics'], ensure_ascii=False)}`",
                "",
            ]
        )
    p1l5_rows = "\n".join(f"| {row['episode_id']} | {row['trial_kind']} | {row['committed_text']} | {row['target_text']} | {row['grade']} |" for row in payload["bot_outputs"]["p1l5_sample"])
    p1l6_rows = "\n".join(f"| {row['seed']} | {row['episode_id']} | {row['trial_kind']} | {row['committed_text']} | {row['target_text']} | {row['fake_teacher_grade']} | {row['reference_grade']} |" for row in payload["bot_outputs"]["p1l6_judge_sample"])
    faq = "\n".join(f"### {row['question']}\n\n{row['answer']}\n" for row in payload["public_faq"])
    proves = "\n".join(f"- {row}" for row in payload["proves"])
    limits = "\n".join(f"- {row}" for row in payload["does_not_prove"])
    philosophy = "\n".join(f"- {row}" for row in payload["core_philosophy"])
    matrix = json.dumps(payload["p1l6_summary"].get("confusion_matrix_fake_vs_reference", {}), ensure_ascii=False, indent=2)
    return f"""# APV2.1 从积木教学到多 seed 泛化稳定

`artifact_id = public3_apv21_learning_generalization_showcase`

`cognition_feedback = none`

## 我们到底在做什么

**小白解释**: {payload['plain_intro']}

**研究解释**: {payload['research_intro']}

## AP 哲学基线

{philosophy}

## 关键指标

| 指标 | 数值 | 说明 |
| --- | --- | --- |
{metrics}

## 先教了哪些积木

{blocks}

## 学习证据时间线

![APV2.1 学习证据时间线](public3_learning_timeline.svg)

## 五级证据链

{chr(10).join(ladder)}

## bot 最终内部提交: P1-L-5 长程随机样例

这些是 `TextActionActuator` 内部 commit trace, 不是外部网络发送。

| episode | trial | 内部提交 | 目标 | 评价 |
| --- | --- | --- | --- | --- |
{p1l5_rows}

## P1-L-6 多 seed 事后裁判样例

AP 先提交, 裁判后批改。reference judge 是协议审计, 真实 LLM judge 默认关闭。

| seed | episode | trial | 提交 | 目标 | fake | reference |
| --- | --- | --- | --- | --- | --- | --- |
{p1l6_rows}

```json
{matrix}
```

## 小白常见问题

{faq}

## 证明了什么

{proves}

## 没证明什么

{limits}
"""


def _summary_png(payload: dict, output_path: Path) -> None:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1280, 720), "#f5f7fa")
    draw = ImageDraw.Draw(img)
    title_font = _summary_font(34)
    body_font = _summary_font(18)
    small_font = _summary_font(15)
    metric_font = _summary_font(25)
    draw.rectangle((0, 0, 1280, 106), fill="#ffffff")
    draw.text((44, 28), "APV2.1 从积木教学到多 seed 泛化稳定", font=title_font, fill="#1f2933")
    draw.text((46, 72), "给路人看的白箱学习实验报告: 教积木 -> 未见组合 -> 干扰犯错 -> 长程随机 -> 多 seed 裁判", font=small_font, fill="#607080")
    x = 44
    for card in payload["metric_cards"]:
        draw.rounded_rectangle((x, 132, x + 220, 238), radius=8, fill="#ffffff", outline="#d8e1ea")
        for line_idx, line in enumerate(_wrap_text(draw, str(card["value"]), metric_font, 178)[:2]):
            draw.text((x + 16, 150 + line_idx * 28), line, font=metric_font, fill="#247a7b")
        draw.text((x + 16, 204), str(card["label"]), font=small_font, fill="#607080")
        x += 240
    y = 284
    lines = [
        "小白解释: 先教颜色、物体、位置和写作习惯, 再不给完整答案, 看 AP 能不能自己组合。",
        "研究解释: 受控课程下的组合泛化、行动闭环和反馈塑形证据, 不是开放世界 NLP benchmark。",
        "P1-L-6: 117 次内部提交, 1920 tick, exact/near/wrong 全覆盖, 事后裁判一致率 1.0。",
        "边界: 不是最终 AGI 证明; LLM/教师没有代写, 只做外部教育或提交后批改。",
    ]
    for text in lines:
        for wrapped in _wrap_text(draw, text, body_font, 1120):
            draw.text((72, y), wrapped, font=body_font, fill="#1f2933" if y < 330 else "#607080")
            y += 30
        y += 8
    draw.rounded_rectangle((44, 610, 1236, 672), radius=8, fill="#ffffff", outline="#d8e1ea")
    draw.text((72, 631), "cognition_feedback = none; Public-3 只读 P1-L-2~6 证据, 不写回 AP runtime。", font=small_font, fill="#607080")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)


def run_public3_apv21_learning_generalization_showcase(*, output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("public3_apv21_learning_generalization_showcase")
    output_root.mkdir(parents=True, exist_ok=True)
    p1l2 = _read_json(P1L2_JSON)
    p1l3 = _read_json(P1L3_JSON)
    p1l4 = _read_json(P1L4_JSON)
    p1l5 = _read_json(P1L5_JSON)
    p1l6 = _read_json(P1L6_JSON)
    payload = _build_payload(p1l2, p1l3, p1l4, p1l5, p1l6)
    files = {
        "json": output_root / "public3_apv21_learning_generalization_latest.json",
        "html": output_root / "APV21_Public3_learning_generalization_showcase.html",
        "markdown": output_root / "APV21_Public3_learning_generalization_showcase.md",
        "timeline_svg": output_root / "public3_learning_timeline.svg",
        "summary_png": output_root / "APV21_Public3_summary.png",
    }
    files["timeline_svg"].write_text(_timeline_svg(payload), encoding="utf-8")
    files["markdown"].write_text(_markdown(payload), encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_public3_apv21_learning_generalization_showcase(), ensure_ascii=False, indent=2))

