from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from education import SkillScaffoldProtocolV2Controller
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1m1_skill_scaffold_protocol_v2"
DESIGN_DOC = ROOT / "docs" / "ColdSave_P1-M-1通用技能脚手架协议v2设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_P1-M-1通用技能脚手架协议v2自审_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _skill_specs() -> list[dict]:
    common_guardrails = [
        "external teacher, not AP core",
        "soft bias only",
        "all-SA state-field citizenship",
        "parameterized action hint",
        "teacher-off emits zero teacher signal",
        "no hardcoded answers in teacher-off",
    ]
    phases = [
        {
            "phase_id": "strong_scaffold",
            "title": "strong scaffold",
            "strength": 0.88,
            "teacher_signal": {"state_items": True, "action_biases": True, "feedback": True},
            "notes": ["teacher offers visible building blocks and soft drive bias"],
        },
        {
            "phase_id": "weak_scaffold",
            "title": "weak scaffold",
            "strength": 0.34,
            "teacher_signal": {"state_items": True, "action_biases": True, "feedback": True},
            "notes": ["teacher hint fades; AP competition dominates more"],
        },
        {
            "phase_id": "feedback_only",
            "title": "feedback only",
            "strength": 0.70,
            "teacher_signal": {"state_items": False, "action_biases": False, "feedback": True},
            "notes": ["teacher rewards or punishes only after AP acts"],
        },
        {
            "phase_id": "teacher_off",
            "title": "teacher off",
            "strength": 0.0,
            "teacher_signal": {"state_items": False, "action_biases": False, "feedback": False},
            "notes": ["no teacher state, no teacher bias, no teacher feedback"],
        },
        {
            "phase_id": "cold_retest",
            "title": "cold retest",
            "strength": 0.0,
            "teacher_signal": {"state_items": False, "action_biases": False, "feedback": False},
            "notes": ["new context retest without teacher signal"],
        },
    ]
    mastery = {"success_threshold": 0.42, "update_rate": 0.34, "decay_per_mastery": 0.72, "warmup_successes": 6}
    return [
        {
            "skill_id": "skill::draft_reread_before_commit",
            "title": "草稿回读后再提交",
            "goal": "teach write -> reread -> revise if needed -> commit as a soft learned rhythm",
            "domain_tags": ["text", "draft", "revision"],
            "building_blocks": [
                {"block_id": "visible_draft", "label": "可见草稿", "modality": "text", "role": "state"},
                {"block_id": "reread_action", "label": "回读行动", "modality": "action", "role": "process"},
                {"block_id": "replace_action", "label": "局部替换行动", "modality": "action", "role": "revision"},
                {"block_id": "commit_action", "label": "提交行动", "modality": "action", "role": "closure"},
            ],
            "phases": phases,
            "mastery": mastery,
            "guardrails": common_guardrails,
            "steps": [
                {
                    "step_id": "draft_review_after_write",
                    "title": "写完后先回读",
                    "scenario_tags": ["draft_visible", "recent_write", "not_committed"],
                    "state_items": [
                        {
                            "sa_label": "education_hint::draft_visible_after_write",
                            "display_text": "看见自己刚写出的草稿",
                            "family": "education_intervention",
                            "real_energy": 0.22,
                            "cognitive_pressure": 0.10,
                        }
                    ],
                    "action_biases": [
                        {
                            "action_id": "action::text_reread",
                            "drive_delta": 0.40,
                            "params": {"span": [0, 6], "reason": "review visible draft before commit"},
                            "notes": ["parameterized action hint", "reread before commit"],
                        }
                    ],
                    "feedback": {"reward": 0.28, "correctness": 0.30, "confidence": 0.92},
                    "expected_evidence": ["action::text_reread", "reread_event"],
                    "notes": ["teacher demonstrates rhythm, not a permanent rule"],
                }
            ],
        },
        {
            "skill_id": "skill::math_counting_basics",
            "title": "数学数数基础",
            "goal": "teach digit, quantity, successor, count_step, and write_digit as reusable building blocks",
            "domain_tags": ["math", "quantity", "counting"],
            "building_blocks": [
                {"block_id": "digit_symbol", "label": "数字符号", "modality": "text", "role": "symbol"},
                {"block_id": "quantity_object", "label": "数量对象", "modality": "vision", "role": "grounding"},
                {"block_id": "successor_relation", "label": "前后继关系", "modality": "relation", "role": "sequence"},
                {"block_id": "count_step_action", "label": "带参数数数行动", "modality": "action", "role": "operation"},
                {"block_id": "write_digit_action", "label": "写数字行动", "modality": "action", "role": "output"},
            ],
            "phases": phases,
            "mastery": mastery,
            "guardrails": common_guardrails,
            "steps": [
                {
                    "step_id": "math_count_forward_one",
                    "title": "向后数一步",
                    "scenario_tags": ["quantity_visible", "successor_relation", "count_forward"],
                    "state_items": [
                        {
                            "sa_label": "education_hint::quantity_pair_two_to_three",
                            "display_text": "两个物体后再加一个物体",
                            "family": "education_intervention",
                            "real_energy": 0.24,
                            "cognitive_pressure": 0.12,
                        },
                        {
                            "sa_label": "relation::successor::2_to_3",
                            "display_text": "2 的后继更接近 3",
                            "family": "relation",
                            "real_energy": 0.20,
                            "cognitive_pressure": 0.08,
                        },
                    ],
                    "action_biases": [
                        {
                            "action_id": "action::count_step",
                            "drive_delta": 0.46,
                            "params": {"direction": "forward", "steps": 1, "from_quantity": 2, "reason": "learn count_step"},
                            "notes": ["parameterized action hint", "counting action, not answer injection"],
                        },
                        {
                            "action_id": "action::write_digit",
                            "drive_delta": 0.26,
                            "params": {"source": "counted_quantity", "reason": "write the counted result after counting"},
                            "notes": ["parameterized action hint", "write from AP counted state"],
                        },
                    ],
                    "feedback": {"reward": 0.32, "correctness": 0.36, "confidence": 0.90},
                    "expected_evidence": ["action::count_step", "action::write_digit", "count_step_event"],
                    "notes": ["teacher teaches reusable counting operation, not a per-question lookup table"],
                }
            ],
        },
        {
            "skill_id": "skill::visual_search_focus",
            "title": "视觉搜索与视焦点移动",
            "goal": "teach scan -> move gaze with parameters -> inspect target as a reusable visual operation",
            "domain_tags": ["vision", "gaze", "search"],
            "building_blocks": [
                {"block_id": "target_color", "label": "目标颜色", "modality": "vision", "role": "cue"},
                {"block_id": "gaze_move_param", "label": "视线移动参数", "modality": "action", "role": "parameter"},
                {"block_id": "scan_field", "label": "扫视视野", "modality": "action", "role": "search"},
                {"block_id": "inspect_target", "label": "检查目标", "modality": "action", "role": "verification"},
            ],
            "phases": phases,
            "mastery": mastery,
            "guardrails": common_guardrails,
            "steps": [
                {
                    "step_id": "visual_move_to_salient_patch",
                    "title": "移动到显著色块附近",
                    "scenario_tags": ["salient_patch", "visual_uncertainty", "gaze_can_move"],
                    "state_items": [
                        {
                            "sa_label": "vision::salient_patch::right_upper",
                            "display_text": "右上方有鲜艳色块",
                            "family": "vision",
                            "real_energy": 0.26,
                            "cognitive_pressure": 0.14,
                        }
                    ],
                    "action_biases": [
                        {
                            "action_id": "action::move_gaze_to",
                            "drive_delta": 0.48,
                            "params": {"dx": 0.42, "dy": -0.18, "target_hint": "salient_patch", "reason": "move gaze with learned parameters"},
                            "notes": ["parameterized action hint", "gaze movement is actuator-parametric"],
                        },
                        {
                            "action_id": "action::scan_visual_field",
                            "drive_delta": 0.22,
                            "params": {"pattern": "local_then_wide", "reason": "gather evidence before deciding"},
                            "notes": ["parameterized action hint", "evidence seeking"],
                        },
                    ],
                    "feedback": {"reward": 0.30, "correctness": 0.28, "confidence": 0.88},
                    "expected_evidence": ["action::move_gaze_to", "gaze_shift_event", "inspect_target_event"],
                    "notes": ["teacher gives a movement bias, not a fixed gaze script"],
                }
            ],
        },
    ]


def _simulate_skill(controller: SkillScaffoldProtocolV2Controller, spec: dict, tick_base: int) -> dict:
    skill_id = str(spec["skill_id"])
    step_id = str(spec["steps"][0]["step_id"])
    controller.enable(skill_id, phase_id="strong_scaffold", strength=1.0)
    before_strength = controller.phase_summary(skill_id)["effective_strength"]
    strong = controller.build_intervention(skill_id=skill_id, step_id=step_id, tick_index=tick_base)
    strong_actions = [dict(row) for row in list(strong.get("action_biases", []) or [])]
    expected = list(strong.get("skill_protocol_v2", {}).get("expected_evidence", []) or [])
    selected = [{"action_id": row.get("action_id"), "params": row.get("params", {})} for row in strong_actions]
    observations = []
    for round_index in range(8):
        observations.append(
            controller.observe_result(
                skill_id=skill_id,
                selected_actions=selected,
                feedback={"reward": 0.86, "correctness": 0.90, "confidence": 0.90},
                observed={
                    "evidence": expected,
                    "selected_action_ids": [row.get("action_id") for row in selected],
                    "event_types": expected,
                },
                expected_evidence=expected,
            )
        )
    after_strength = controller.phase_summary(skill_id)["effective_strength"]

    controller.set_phase(skill_id, "feedback_only")
    feedback_only = controller.build_intervention(skill_id=skill_id, step_id=step_id, tick_index=tick_base + 20)

    controller.set_phase(skill_id, "teacher_off")
    teacher_off = controller.build_intervention(skill_id=skill_id, step_id=step_id, tick_index=tick_base + 40)
    boundary = controller.teacher_off_boundary(skill_id)

    return {
        "skill_id": skill_id,
        "title": spec["title"],
        "domain_tags": list(spec.get("domain_tags", []) or []),
        "building_blocks": list(spec.get("building_blocks", []) or []),
        "step_id": step_id,
        "before_strength": before_strength,
        "after_strength": after_strength,
        "strong_scaffold": strong,
        "feedback_only": feedback_only,
        "teacher_off": teacher_off,
        "teacher_off_boundary": boundary,
        "observations": observations,
        "preserved_action_params": [dict(row.get("params", {}) or {}) for row in strong_actions],
    }


def _build_payload() -> dict:
    specs = _skill_specs()
    controller = SkillScaffoldProtocolV2Controller(specs)
    skill_runs = [_simulate_skill(controller, spec, 10 + index * 100) for index, spec in enumerate(specs)]
    phase_rows = []
    for run in skill_runs:
        strong = dict(run.get("strong_scaffold", {}) or {})
        feedback_only = dict(run.get("feedback_only", {}) or {})
        teacher_off = dict(run.get("teacher_off", {}) or {})
        phase_rows.append(
            {
                "skill_id": run["skill_id"],
                "title": run["title"],
                "strong_state_items": len(list(strong.get("state_items", []) or [])),
                "strong_action_biases": len(list(strong.get("action_biases", []) or [])),
                "strong_has_feedback": bool(strong.get("feedback", {})),
                "feedback_only_state_items": len(list(feedback_only.get("state_items", []) or [])),
                "feedback_only_action_biases": len(list(feedback_only.get("action_biases", []) or [])),
                "feedback_only_has_feedback": bool(feedback_only.get("feedback", {})),
                "teacher_off_state_items": len(list(teacher_off.get("state_items", []) or [])),
                "teacher_off_action_biases": len(list(teacher_off.get("action_biases", []) or [])),
                "teacher_off_has_feedback": bool(teacher_off.get("feedback", {})),
                "before_strength": run["before_strength"],
                "after_strength": run["after_strength"],
            }
        )
    joined_text = json.dumps({"specs": specs, "runs": skill_runs}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "three_domains_share_one_protocol": len(skill_runs) == 3
        and {run["skill_id"] for run in skill_runs}
        == {"skill::draft_reread_before_commit", "skill::math_counting_basics", "skill::visual_search_focus"},
        "strong_scaffold_emits_all_three_signals": all(
            row["strong_state_items"] > 0 and row["strong_action_biases"] > 0 and row["strong_has_feedback"] for row in phase_rows
        ),
        "feedback_only_has_no_hints": all(
            row["feedback_only_state_items"] == 0 and row["feedback_only_action_biases"] == 0 and row["feedback_only_has_feedback"]
            for row in phase_rows
        ),
        "teacher_off_has_zero_teacher_signal": all(
            row["teacher_off_state_items"] == 0 and row["teacher_off_action_biases"] == 0 and not row["teacher_off_has_feedback"]
            for row in phase_rows
        )
        and all(dict(run.get("teacher_off_boundary", {}) or {}).get("passed") for run in skill_runs),
        "mastery_anneals_effective_strength": all(float(row["after_strength"]) < float(row["before_strength"]) for row in phase_rows),
        "parameterized_actions_preserved": all(any(params for params in run.get("preserved_action_params", [])) for run in skill_runs),
        "philosophy_terms_present": all(
            term in joined_text
            for term in [
                "education_intervention/v1",
                "teacher-off",
                "soft bias",
                "all-SA",
                "parameterized action",
                "external teacher, not AP core",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined_text
        and "\ufffd" not in joined_text
        and all(marker not in joined_text for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "P1-M-1 验证通用 Skill Scaffold Protocol v2: 同一教育协议能服务文本草稿、数学数数、视觉搜索三类技能, 并能从强辅助退火到 teacher-off。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
        },
        "philosophy_guardrails": [
            "通用为主: 领域内容只写在 skill spec 数据里, controller 不写数学/视觉/草稿特例分支。",
            "软偏置: 教师只输出 state_items/action_biases/feedback, AP core 仍通过 planner、状态池、奖惩学习自行竞争。",
            "teacher-off: 关闭阶段必须输出零 state_items、零 action_biases、零 feedback。",
            "全 SA 一等公民: 教师提示、数量、视觉线索、行动参数、反馈都可作为带来源的状态材料。",
            "不硬编码答案: teacher-off 不携带答案参数; 强辅助阶段也只演示积木与行动过程。",
        ],
        "skill_specs": specs,
        "skill_runs": skill_runs,
        "phase_rows": phase_rows,
        "plain_explanation": {
            "for_beginner": "这一步不是教会 AP 某一道题, 而是做一个通用教师接口。以后老师可以临时教聊天、数学、游戏、桌面操作等技能; AP 接收到的仍然只是可竞争的提示、行动倾向和奖惩反馈。",
            "why_it_matters": "如果每个技能都写一个专用控制器, 系统会变成规则集合。P1-M-1 把课程、阶段、积木、退火和 teacher-off 边界抽象成同一协议, 为开放世界短期上岗训练打底。",
            "what_is_not_proved": "它还不证明 AP 已经会小学数学或真实桌面操作; 它证明的是教学底座已经足够通用、可退火、可审计。",
        },
        "recommendation": {
            "next_step": "P1-M-2 认知感受通道工厂或 Math-0 数字/数量/顺序积木",
            "preferred": "先做 P1-M-2, 再做 Math-0 会更稳; 如果想尽快看数学能力, 可直接进入 Math-0 小范围课程。",
            "reason": "数学和开放世界技能都需要数量把握感、证据缺口感、步骤闭合感、计算压力等统一 feeling SA, 否则后续实验容易靠任务脚手架而不是 AP 自己的认知隐变量泛化。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "skills": [run["skill_id"] for run in skill_runs],
            "next_step": "P1-M-2 or Math-0",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    phase_rows = "".join(
        f"""
        <tr>
          <td>{_html_escape(row['title'])}</td>
          <td>{_html_escape(row['strong_state_items'])}/{_html_escape(row['strong_action_biases'])}/{_html_escape(row['strong_has_feedback'])}</td>
          <td>{_html_escape(row['feedback_only_state_items'])}/{_html_escape(row['feedback_only_action_biases'])}/{_html_escape(row['feedback_only_has_feedback'])}</td>
          <td>{_html_escape(row['teacher_off_state_items'])}/{_html_escape(row['teacher_off_action_biases'])}/{_html_escape(row['teacher_off_has_feedback'])}</td>
          <td>{_html_escape(row['before_strength'])} -> {_html_escape(row['after_strength'])}</td>
        </tr>
        """
        for row in list(payload.get("phase_rows", []) or [])
    )
    skill_cards = []
    for run in list(payload.get("skill_runs", []) or []):
        params = ", ".join(_html_escape(json.dumps(row, ensure_ascii=False)) for row in list(run.get("preserved_action_params", []) or []))
        blocks = ", ".join(_html_escape(block.get("label", "")) for block in list(run.get("building_blocks", []) or []))
        skill_cards.append(
            f"<article class='card'><h3>{_html_escape(run.get('title'))}</h3><p><b>积木</b>: {blocks}</p><p><b>行动参数</b>: {params}</p></article>"
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 P1-M-1 通用技能脚手架协议 v2</title>
  <style>
    :root {{ --ink:#17212b; --muted:#5d6f82; --line:#d8e2ea; --paper:#f6f8fb; --panel:#ffffff; --green:#176f62; --red:#b54444; --blue:#2f5f91; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#eef5f3; border-bottom:1px solid var(--line); }}
    main {{ max-width:1280px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:19px; letter-spacing:0; }}
    p, li {{ line-height:1.76; }}
    .lead {{ max-width:1060px; font-size:18px; color:#34495d; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    table {{ width:100%; border-collapse:collapse; background:#fff; }}
    th, td {{ border:1px solid var(--line); padding:11px; text-align:left; vertical-align:top; }}
    th {{ background:#edf3f7; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} table {{ font-size:14px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-M-1: 通用技能脚手架协议 v2</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">技能数量<b>{len(list(payload.get('skill_runs', []) or []))}</b></div>
    <div class="metric">teacher-off<b>zero signal</b></div>
    <div class="metric">下一步<b>{_html_escape(summary.get('next_step'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_matters'))}</p><p>AP core 接收的统一包仍然是 <code>education_intervention/v1</code>, 它只包含可竞争的 state_items、action_biases 和 feedback。</p><p><b>协议标签</b>: teacher-off / soft bias / all-SA / parameterized action / external teacher, not AP core.</p></section>
  <section class="panel"><h2>三个技能共用同一协议</h2><div class="grid">{''.join(skill_cards)}</div></section>
  <section class="panel"><h2>阶段退火证据</h2><table><thead><tr><th>技能</th><th>强辅助 state/action/feedback</th><th>只奖惩 state/action/feedback</th><th>teacher-off state/action/feedback</th><th>强度退火</th></tr></thead><tbody>{phase_rows}</tbody></table></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{''.join(f'<li>{_html_escape(row)}</li>' for row in list(payload.get('philosophy_guardrails', []) or []))}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-M-1 通用技能脚手架协议 v2",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        "- AP core 统一接收 `education_intervention/v1`, 教师只提供 state_items/action_biases/feedback。",
        "- 协议标签: teacher-off / soft bias / all-SA / parameterized action / external teacher, not AP core。",
        "- 同一个 controller 支持草稿回读、数学数数、视觉搜索三类 skill spec。",
        "- 强辅助阶段能输出 state_items/action_biases/feedback。",
        "- feedback_only 阶段只保留反馈, 不给行动参数提示。",
        "- teacher-off 阶段输出零 state_items、零 action_biases、零 feedback。",
        "- 多轮成功观测后 effective_strength 下降, 形成退火。",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("why_it_matters", "")),
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in list(payload.get("philosophy_guardrails", []) or []))
    lines.extend(["", "## 三类技能证据"])
    for run in list(payload.get("skill_runs", []) or []):
        lines.extend(
            [
                f"### {run.get('title')}",
                f"- skill_id: `{run.get('skill_id')}`",
                f"- domain_tags: {', '.join(run.get('domain_tags', []) or [])}",
                f"- building_blocks: {', '.join(block.get('label', '') for block in list(run.get('building_blocks', []) or []))}",
                f"- effective_strength: {run.get('before_strength')} -> {run.get('after_strength')}",
                f"- teacher_off_boundary: {run.get('teacher_off_boundary')}",
                "",
            ]
        )
    lines.extend(["## 阶段表"])
    for row in list(payload.get("phase_rows", []) or []):
        lines.append(
            f"- {row.get('title')}: strong={row.get('strong_state_items')}/{row.get('strong_action_biases')}/{row.get('strong_has_feedback')}, "
            f"feedback_only={row.get('feedback_only_state_items')}/{row.get('feedback_only_action_biases')}/{row.get('feedback_only_has_feedback')}, "
            f"teacher_off={row.get('teacher_off_state_items')}/{row.get('teacher_off_action_biases')}/{row.get('teacher_off_has_feedback')}, "
            f"strength={row.get('before_strength')}->{row.get('after_strength')}"
        )
    lines.extend(["", "## 验收条件"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(
        [
            "",
            "## 下一步",
            "",
            f"{payload.get('recommendation', {}).get('next_step')}: {payload.get('recommendation', {}).get('reason')}",
            "",
            "边界: P1-M-1 证明的是通用教育协议底座, 不是证明 AP 已经会完整小学数学或真实桌面操作。",
        ]
    )
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill="#eef5f3")
    draw.text((44, 26), "APV2.1 P1-M-1 通用技能脚手架协议 v2", fill="#17212b", font=title_font)
    draw.text((46, 78), "同一教育协议: 文本草稿 / 数学数数 / 视觉搜索, 并支持退火到 teacher-off", fill="#5b6b7d", font=small_font)

    x = 44
    for run in list(payload.get("skill_runs", []) or []):
        draw.rounded_rectangle((x, 148, x + 374, 330), radius=8, fill="#ffffff", outline="#d8e2ea", width=2)
        draw.text((x + 18, 168), str(run.get("title", "")), fill="#17212b", font=body_font)
        lines = [
            f"skill: {run.get('skill_id')}",
            f"strength: {run.get('before_strength')} -> {run.get('after_strength')}",
            "teacher-off: zero signal",
        ]
        y = 208
        for line in lines:
            for wrapped in _wrap_text(draw, line, small_font, 318)[:2]:
                draw.text((x + 18, y), wrapped, fill="#34495d", font=small_font)
                y += 24
        x += 418

    y = 378
    draw.text((44, y), "验收重点", fill="#17212b", font=body_font)
    y += 38
    checks = dict(summary.get("pass_conditions", {}) or {})
    for key, value in list(checks.items())[:9]:
        mark = "PASS" if value else "FAIL"
        text = f"{mark} - {key}"
        for line in _wrap_text(draw, text, small_font, 1120)[:1]:
            draw.text((68, y), line, fill="#176f62" if value else "#b54444", font=small_font)
            y += 25

    draw.rounded_rectangle((44, 630, 1236, 680), radius=8, fill="#ffffff", outline="#d8e2ea")
    draw.text((68, 648), "通用为主 / soft bias / all-SA / parameterized action / teacher-off zero signal / no hardcoded answers", fill="#5b6b7d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_p1m1_skill_scaffold_protocol_v2(output_dir: str | Path | None = None) -> dict:
    payload = _build_payload()
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    files = {
        "json": output_root / "p1m1_skill_scaffold_protocol_v2_latest.json",
        "html": output_root / "APV21_P1M1_skill_scaffold_protocol_v2.html",
        "markdown": output_root / "APV21_P1M1_skill_scaffold_protocol_v2.md",
        "summary_png": output_root / "APV21_P1M1_summary.png",
        "final_report": output_root / "P1M1_FINAL_REPORT.md",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_p1m1_skill_scaffold_protocol_v2()["summary"], ensure_ascii=False, indent=2))
