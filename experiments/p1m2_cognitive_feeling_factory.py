from __future__ import annotations

import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory, CognitiveFeelingSpec, CognitiveFeelingChannel
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1m2_cognitive_feeling_factory"
DESIGN_DOC = ROOT / "docs" / "ColdSave_P1-M-2认知感受通道工厂设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_P1-M-2认知感受通道工厂自审_20260602.md"
BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _case_features() -> list[dict]:
    return [
        {
            "case_id": "small_quantity_grounded",
            "title": "少量物体: 一眼有数",
            "plain": "几个以内的物体, AP 可以有较强数量把握感, 但它仍然不会直接把 feeling 当作答案。",
            "features": {
                "quantity_small_set_confidence": 0.92,
                "quantity_grounding": 0.86,
                "counting_progress": 0.30,
                "grasp": 0.78,
                "low_grasp": 0.22,
                "visual_clarity": 0.82,
                "focus_clarity": 0.76,
                "cross_modal_consistency": 0.40,
                "mismatch_ratio": 0.04,
                "low_mismatch": 0.96,
            },
        },
        {
            "case_id": "large_quantity_needs_counting",
            "title": "数量变多: 需要数/拆分",
            "plain": "数量变多时, 数量把握下降, 计算压力和不确定感上升; 这会推动数数/拆分/重算, 不是直接输出答案。",
            "features": {
                "quantity_small_set_confidence": 0.12,
                "quantity_grounding": 0.48,
                "quantity_overflow": 0.88,
                "working_memory_load": 0.74,
                "operation_chain_length": 0.68,
                "ambiguity": 0.52,
                "grasp": 0.22,
                "low_grasp": 0.78,
                "residual_pressure": 0.46,
                "visual_clarity": 0.62,
                "mismatch_ratio": 0.12,
                "low_mismatch": 0.88,
            },
        },
        {
            "case_id": "missing_audio_visual_conflict",
            "title": "证据缺口: 看听不一致",
            "plain": "视觉和听觉信息缺失或冲突时, 证据缺口和不确定感上升, 适合触发回看、重听、请求补证据等行动竞争。",
            "features": {
                "explicit_evidence_gap": 0.72,
                "missing_modality": 1.0,
                "conflict_strength": 0.64,
                "low_sensory_clarity": 0.74,
                "visual_clarity": 0.24,
                "audio_clarity": 0.18,
                "noise_level": 0.58,
                "grasp": 0.18,
                "low_grasp": 0.82,
                "mismatch_ratio": 0.46,
                "low_mismatch": 0.54,
            },
        },
        {
            "case_id": "step_closed_after_reread",
            "title": "步骤闭合: 回读后一致",
            "plain": "行动后的预期证据命中、回读一致、反馈成功, 会产生步骤闭合感; 它只表示这一步可能完成, 后面仍可被现实反馈推翻。",
            "features": {
                "step_expected_evidence_hit": 0.90,
                "action_feedback_success": 0.82,
                "grasp": 0.76,
                "low_grasp": 0.24,
                "low_mismatch": 0.94,
                "mismatch_ratio": 0.06,
                "residual_pressure": 0.05,
                "visual_clarity": 0.72,
                "focus_clarity": 0.70,
            },
        },
        {
            "case_id": "noisy_sensory_unclear",
            "title": "感官不清晰: 需要重新采样",
            "plain": "噪声高、视焦点不清或音频含混时, 感官清晰感下降, 证据缺口上升。",
            "features": {
                "visual_clarity": 0.20,
                "audio_clarity": 0.22,
                "focus_clarity": 0.16,
                "noise_level": 0.76,
                "missing_modality": 0.40,
                "low_sensory_clarity": 0.84,
                "explicit_evidence_gap": 0.40,
                "grasp": 0.26,
                "low_grasp": 0.74,
                "ambiguity": 0.48,
            },
        },
    ]


def _custom_tool_factory() -> CognitiveFeelingFactory:
    return CognitiveFeelingFactory(
        [
            CognitiveFeelingSpec(
                key="tool_safety_grasp",
                display_text="工具安全把握感",
                positive_features={"tool_scope_known": 0.44, "sandbox_visible": 0.34, "permission_feedback_ok": 0.26},
                negative_features={"dangerous_button_visible": 0.42, "unknown_target": 0.28},
                min_activation=0.08,
                notes=("custom domain feeling added by spec data, not controller code",),
            )
        ],
        min_activation=0.08,
    )


def _channel_probe() -> dict:
    channel = CognitiveFeelingChannel(
        min_activation=0.08,
        surprise_gain=1.0,
        coherence_gain=1.0,
        dissonance_gain=1.0,
        correctness_gain=1.0,
        grasp_gain=1.0,
        expectation_gain=1.0,
        pressure_gain=1.0,
    )
    trace = channel.derive(
        state_snapshot_items=[
            {
                "sa_label": "vision::three_red_dots",
                "family": "vision",
                "source_type": "vision_object",
                "real_energy": 0.72,
                "anchor_meta": {
                    "clarity": 0.82,
                    "focus_clarity": 0.74,
                    "quantity_small_set_confidence": 0.90,
                    "quantity_grounding": 0.84,
                    "cross_modal_consistency": 0.36,
                },
            },
            {
                "sa_label": "action_feedback::count_step_success",
                "family": "action_feedback",
                "source_type": "action_feedback",
                "real_energy": 0.46,
                "anchor_meta": {
                    "action_feedback_success": 0.78,
                    "step_expected_evidence_hit": 0.82,
                    "counting_progress": 0.64,
                },
            },
        ],
        fast_bn=[{"score": 2.2, "normalized_weight": 1.0, "match_efficiency": 0.72, "grasp_confidence": 0.72}],
        fast_cn=[{"predicted_items": [{"sa_label": "action::write_digit", "virtual_energy": 0.4}]}],
        slow_bn=[{"score": 2.4, "normalized_weight": 1.0, "match_efficiency": 0.78, "grasp_confidence": 0.78}],
        slow_cn=[],
        prediction_trace={"alignment_score": 0.82, "mismatch_ratio": 0.05, "unexpected_count": 0, "missed_count": 0},
        residual_summary={"total_unresolved_mass": 0.08},
    )
    return {
        "schema_id": "p1m2_channel_probe/v1",
        "channels": dict(trace.get("channels", {}) or {}),
        "factory_channels": dict(trace.get("factory", {}).get("channels", {}) or {}),
        "item_labels": [str(item.get("sa_label", "") or "") for item in list(trace.get("items", []) or [])],
        "factory_policy": str(trace.get("factory", {}).get("policy", "") or ""),
    }


def _build_payload() -> dict:
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = []
    for case in _case_features():
        trace = factory.derive(features=dict(case["features"]), source=f"p1m2::{case['case_id']}")
        cases.append({**case, "trace": trace, "channels": dict(trace.get("channels", {}) or {}), "item_labels": [item["sa_label"] for item in trace.get("items", [])]})
    custom_trace = _custom_tool_factory().derive(
        features={
            "tool_scope_known": 0.88,
            "sandbox_visible": 0.82,
            "permission_feedback_ok": 0.70,
            "dangerous_button_visible": 0.04,
            "unknown_target": 0.08,
        },
        source="p1m2::custom_tool",
    )
    channel_probe = _channel_probe()
    joined = json.dumps({"cases": cases, "custom": custom_trace, "probe": channel_probe}, ensure_ascii=False)
    by_id = {case["case_id"]: case for case in cases}
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "small_quantity_has_quantity_grasp": by_id["small_quantity_grounded"]["channels"]["quantity_grasp"] > 0.45,
        "large_quantity_has_computation_pressure": by_id["large_quantity_needs_counting"]["channels"]["computation_pressure"] > 0.35
        and by_id["large_quantity_needs_counting"]["channels"]["quantity_grasp"] < by_id["small_quantity_grounded"]["channels"]["quantity_grasp"],
        "missing_evidence_has_gap_and_uncertainty": by_id["missing_audio_visual_conflict"]["channels"]["evidence_gap"] > 0.35
        and by_id["missing_audio_visual_conflict"]["channels"]["uncertainty"] > 0.35,
        "closed_step_has_closure": by_id["step_closed_after_reread"]["channels"]["step_closure"] > 0.50,
        "noisy_sensory_lowers_clarity_and_raises_gap": by_id["noisy_sensory_unclear"]["channels"]["sensory_clarity"] < 0.20
        and by_id["noisy_sensory_unclear"]["channels"]["evidence_gap"] > 0.20,
        "custom_spec_extends_without_controller_branch": custom_trace["channels"]["tool_safety_grasp"] > 0.45
        and any(item["sa_label"] == "feeling::tool_safety_grasp" for item in custom_trace["items"]),
        "channel_probe_integrates_factory_items": "feeling::quantity_grasp" in channel_probe["item_labels"]
        and "cognitive_feeling_factory_trace/v1" in joined,
        "non_answer_judge_boundary_present": "non_answer_judge" in joined
        and "soft_state_material" in joined
        and "not a numeric answer" in joined,
        "no_secret_or_bad_encoding": "sk-" not in joined
        and "\ufffd" not in joined
        and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "P1-M-2 验证认知感受通道工厂: 将数量把握、证据缺口、步骤闭合、计算压力、感官清晰和自定义隐变量标准化为普通 feeling SA。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
        },
        "philosophy_guardrails": [
            "认知感受不是答案器: quantity_grasp 不输出数字答案, step_closure 不直接提交。",
            "认知感受不是能力本体: 真实能力仍来自 B/C 召回、带参行动、多 tick 展开和奖惩后果。",
            "通用为主: 新领域通过 feature/spec 添加 feeling, 不改 controller 分支。",
            "all-SA / 全 SA 一等公民: 输出为普通 feeling::* SA, 进入状态池参与召回和行动竞争。",
            "可退化可校准: 感受弱或错时, AP 仍可回看、重算、补证据, 后续由奖惩校准。",
        ],
        "cases": cases,
        "custom_spec_trace": custom_trace,
        "channel_probe": channel_probe,
        "plain_explanation": {
            "for_beginner": "这一步像给 AP 装了一个通用的自我状态表达接口。它不会告诉 AP 答案, 只告诉 AP 现在像是有把握、没证据、算得累、步骤好像闭合、看听是否清楚。",
            "for_developer": "领域系统只要提供 features 和 spec, 工厂就能输出 bounded feeling SA。AP core 仍通过状态池、召回、planner 和反馈学习使用这些 SA。",
            "paper_note": "该接口可作为论文中“显式隐变量接口”的例子: AP 不把隐变量隐藏在黑箱向量里, 而是以可审计、可学习、非裁决性的 SA 形式暴露。",
        },
        "recommendation": {
            "next_step": "Math-0 数字/数量/顺序积木",
            "reason": "P1-M-2 已提供数量把握、计算压力、步骤闭合等通用隐变量底座, 可以开始做受控数学基础课程。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "next_step": "Math-0",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    case_cards = []
    for case in list(payload.get("cases", []) or []):
        channels = dict(case.get("channels", {}) or {})
        bars = "".join(
            f"<div class='bar'><span>{_html_escape(key)}</span><b style='width:{int(float(value or 0)*100)}%'></b><em>{_html_escape(value)}</em></div>"
            for key, value in sorted(channels.items())
        )
        case_cards.append(f"<article class='card'><h3>{_html_escape(case.get('title'))}</h3><p>{_html_escape(case.get('plain'))}</p>{bars}</article>")
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("philosophy_guardrails", []) or []))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 P1-M-2 认知感受通道工厂</title>
  <style>
    :root {{ --ink:#17212b; --muted:#5d6f82; --line:#d8e2ea; --paper:#f6f8fb; --panel:#fff; --green:#176f62; --red:#b54444; --blue:#2f5f91; }}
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
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    .bar {{ display:grid; grid-template-columns:145px 1fr 58px; gap:8px; align-items:center; margin:8px 0; font-size:14px; }}
    .bar b {{ height:10px; min-width:2px; background:var(--blue); border-radius:4px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-M-2: 认知感受通道工厂</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">默认隐变量<b>6 类</b></div>
    <div class="metric">自定义扩展<b>spec only</b></div>
    <div class="metric">下一步<b>{_html_escape(summary.get('next_step'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('paper_note'))}</p><p><b>协议标签</b>: non_answer_judge / soft_state_material / all-SA / feeling::* / generic factory.</p></section>
  <section class="panel"><h2>典型场景</h2><div class="grid">{''.join(case_cards)}</div></section>
  <section class="panel"><h2>自定义扩展示例</h2><p>工具安全把握感由 spec 数据添加, controller 没有写领域分支。</p><pre>{_html_escape(json.dumps(payload.get('custom_spec_trace', {}).get('channels', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-M-2 认知感受通道工厂",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        "- 工厂输出普通 `feeling::*` SA, 不是答案器, 不是行动裁决器。",
        "- 协议标签: `non_answer_judge` / `soft_state_material` / `all-SA` / `generic factory`。",
        "- 默认覆盖 uncertainty、evidence_gap、quantity_grasp、step_closure、computation_pressure、sensory_clarity。",
        "- 自定义领域可以通过 spec 数据加入新隐变量, 不改 controller 分支。",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in list(payload.get("philosophy_guardrails", []) or []))
    lines.extend(["", "## 场景证据"])
    for case in list(payload.get("cases", []) or []):
        lines.append(f"### {case.get('title')}")
        lines.append(str(case.get("plain", "")))
        for key, value in sorted(dict(case.get("channels", {}) or {}).items()):
            lines.append(f"- `{key}`: {value}")
        lines.append("")
    lines.extend(
        [
            "## 自定义扩展",
            "",
            "`tool_safety_grasp` 通过 spec 数据添加, 用来证明新领域不需要改 controller。",
            "",
            "## 验收条件",
        ]
    )
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", f"{payload.get('recommendation', {}).get('next_step')}: {payload.get('recommendation', {}).get('reason')}"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    draw.rectangle((0, 0, 1280, 118), fill="#eef5f3")
    draw.text((44, 26), "APV2.1 P1-M-2 认知感受通道工厂", fill="#17212b", font=title_font)
    draw.text((46, 78), "把隐变量标准化为 feeling::* SA: 不当答案器, 只当状态场偏置材料", fill="#5b6b7d", font=small_font)
    y = 150
    for case in list(payload.get("cases", []) or [])[:5]:
        draw.rounded_rectangle((44, y, 1236, y + 82), radius=8, fill="#ffffff", outline="#d8e2ea")
        draw.text((66, y + 14), str(case.get("title", "")), fill="#17212b", font=body_font)
        channel_text = " / ".join(f"{key}={value}" for key, value in sorted(dict(case.get("channels", {}) or {}).items()) if float(value or 0) >= 0.18)
        for line in _wrap_text(draw, channel_text, small_font, 1090)[:1]:
            draw.text((66, y + 50), line, fill="#34495d", font=small_font)
        y += 94
    draw.rounded_rectangle((44, 630, 1236, 680), radius=8, fill="#ffffff", outline="#d8e2ea")
    draw.text((68, 648), "non_answer_judge / soft_state_material / all-SA / generic feature->feeling factory / next=Math-0", fill="#5b6b7d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_p1m2_cognitive_feeling_factory(output_dir: str | Path | None = None) -> dict:
    payload = _build_payload()
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    files = {
        "json": output_root / "p1m2_cognitive_feeling_factory_latest.json",
        "html": output_root / "APV21_P1M2_cognitive_feeling_factory.html",
        "markdown": output_root / "APV21_P1M2_cognitive_feeling_factory.md",
        "summary_png": output_root / "APV21_P1M2_summary.png",
        "final_report": output_root / "P1M2_FINAL_REPORT.md",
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
    print(json.dumps(run_p1m2_cognitive_feeling_factory()["summary"], ensure_ascii=False, indent=2))
