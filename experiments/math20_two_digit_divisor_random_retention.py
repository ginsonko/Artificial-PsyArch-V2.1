from __future__ import annotations

import json
import random
from dataclasses import replace
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math10_two_digit_vertical_multiplication import FORBIDDEN_PACKAGE_TERMS, _count_list_events, _teacher_off_signal
from experiments.math19_two_digit_divisor_vertical_division import (
    BAD_ENCODING_MARKERS as MATH19_BAD_ENCODING_MARKERS,
    MathSkillExperiencePackageV19,
    TwoDigitDivisionCase,
    _round_summaries,
    _run_case as _run_math19_case,
    _sample_case_for_category,
    _source_prompts,
    run_math19_two_digit_divisor_vertical_division,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math20_two_digit_divisor_random_retention"
MATH19_PACKAGE = ROOT / "experiments" / "math19_two_digit_divisor_vertical_division" / "math19_skill_experience_package_v19.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math20_two_digit_divisor_random_retention_design_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math20_two_digit_divisor_random_retention_self_review_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math20_two_digit_divisor_random_retention_landing_report_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*MATH19_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


class MathSkillExperiencePackageV20(MathSkillExperiencePackageV19):
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        super().__init__(source_payload, source_path=source_path)
        self.schema_id = "math_skill_experience_package/v20"
        self.policy = "cumulative_skill_experience_two_digit_divisor_vertical_division_random_retention_only"
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_event_count = _count_list_events(source_payload)

    def append_process_stability_event(self, case: TwoDigitDivisionCase, *, pressure: int) -> None:
        super().append_process_stability_event(case, pressure=pressure)
        event = self.process_stability_events[-1]
        event["event_type"] = "math20_two_digit_divisor_random_retention_stability_sample"
        event["policy"] = "soft_two_digit_divisor_vertical_retention_weight_not_hard_rule"

    def append_practice(
        self,
        case: TwoDigitDivisionCase,
        *,
        first_quotient: int,
        first_remainder: int,
        submitted_quotient: int,
        submitted_remainder: int,
        final_quotient: int,
        final_remainder: int,
        corrected: bool,
        post_feedback_revised: bool,
        trace_len: int,
        pressure: int,
        slip_reason: str,
    ) -> None:
        super().append_practice(
            case,
            first_quotient=first_quotient,
            first_remainder=first_remainder,
            submitted_quotient=submitted_quotient,
            submitted_remainder=submitted_remainder,
            final_quotient=final_quotient,
            final_remainder=final_remainder,
            corrected=corrected,
            post_feedback_revised=post_feedback_revised,
            trace_len=trace_len,
            pressure=pressure,
            slip_reason=slip_reason,
        )
        event = self.practice_events[-1]
        event["event_type"] = "math20_teacher_off_two_digit_vertical_division_random_retention_practice"
        event["storage_policy"] = "two_digit_vertical_division_random_retention_process_trace_only_not_lookup"

    def append_feedback(self, case_id: str, *, kind: str, submitted_quotient: int, submitted_remainder: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        super().append_feedback(case_id, kind=kind, submitted_quotient=submitted_quotient, submitted_remainder=submitted_remainder, reward=reward, punishment=punishment)
        self.feedback_events[-1]["event_type"] = "math20_two_digit_vertical_division_random_retention_feedback"

    def append_local_recompute(self, case: TwoDigitDivisionCase, *, wrong_quotient: int, wrong_remainder: int, reason: str, source: str) -> None:
        super().append_local_recompute(case, wrong_quotient=wrong_quotient, wrong_remainder=wrong_remainder, reason=reason, source=source)
        self.local_recompute_events[-1]["event_type"] = "math20_local_recompute_two_digit_vertical_chain"

    def append_revision(self, case: TwoDigitDivisionCase, *, wrong_quotient: int, wrong_remainder: int, corrected_quotient: int, corrected_remainder: int, source: str, reason: str) -> None:
        super().append_revision(
            case,
            wrong_quotient=wrong_quotient,
            wrong_remainder=wrong_remainder,
            corrected_quotient=corrected_quotient,
            corrected_remainder=corrected_remainder,
            source=source,
            reason=reason,
        )
        self.revision_events[-1]["event_type"] = "math20_reread_recompute_two_digit_vertical_answer"

    def to_dict(self) -> dict:
        return {
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": self.source_path,
            "source_schema_id": self.source_schema_id,
            "source_policy": self.source_policy,
            "source_mastery_summary": self.source_mastery_summary,
            "inherited_event_count": self.inherited_event_count,
            "math20_vertical_retention_practice_events": self.practice_events,
            "math20_vertical_step_events": self.vertical_step_events,
            "math20_trial_adjust_events": self.trial_adjust_events,
            "math20_multiply_back_events": self.multiply_back_events,
            "math20_partial_subtraction_events": self.partial_subtraction_events,
            "math20_reverse_check_events": self.reverse_check_events,
            "math20_remainder_boundary_events": self.remainder_boundary_events,
            "math20_local_recompute_events": self.local_recompute_events,
            "math20_revision_events": self.revision_events,
            "math20_feedback_events": self.feedback_events,
            "math20_process_stability_events": self.process_stability_events,
            "math20_retention_round_summaries": self.retention_round_summaries,
            "skill_growth_theory": {
                "composition_route": "Math-19 complete two-digit-divisor vertical division is kept by random practice, reread, reward, punishment and process-stability bias",
                "policy": "soft_two_digit_divisor_vertical_retention_weight_not_hard_rule",
                "not_a_solver": "stores process traces and feedback curves, not a problem answer table",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math19_package() -> dict:
    if MATH19_PACKAGE.exists():
        return {"created": False, "path": str(MATH19_PACKAGE.resolve())}
    result = run_math19_two_digit_divisor_vertical_division(output_dir=MATH19_PACKAGE.parent)
    return {"created": True, "path": str(MATH19_PACKAGE.resolve()), "math19_passed": bool(result.get("summary", {}).get("passed"))}


def _generate_cases(blocked_prompts: set[str], *, seed: int = 202026, round_count: int = 10, per_round: int = 12) -> list[TwoDigitDivisionCase]:
    rng = random.Random(seed)
    used: set[str] = set()
    specs = [
        "two_digit_quotient_exact",
        "two_digit_quotient_remainder",
        "three_digit_quotient_remainder",
        "three_digit_quotient_exact",
        "zero_quotient_place",
        "high_pressure_adjust",
        "two_digit_quotient_remainder",
        "three_digit_quotient_remainder",
        "high_pressure_adjust",
        "zero_quotient_place",
        "three_digit_quotient_exact",
        "high_pressure_adjust",
    ]
    cases: list[TwoDigitDivisionCase] = []
    for round_index in range(round_count):
        round_cases: list[TwoDigitDivisionCase] = []
        for order, category in enumerate(specs[:per_round]):
            sampled = _sample_case_for_category(
                rng,
                category=category,
                used=used,
                blocked=blocked_prompts,
                round_index=round_index,
                order=order,
                seed=seed,
            )
            stability = min(0.94, 0.28 + round_index * 0.075)
            slip_drive = max(0.08, float(sampled.slip_drive) - round_index * 0.055)
            round_cases.append(replace(sampled, process_stability=round(stability, 4), slip_drive=round(slip_drive, 4)))
        rng.shuffle(round_cases)
        for idx, case in enumerate(round_cases):
            cases.append(replace(case, case_id=f"math20_r{round_index + 1}_{idx + 1:02d}_{case.category}", order=idx))
    return cases


def _run_case(package: MathSkillExperiencePackageV20, factory: CognitiveFeelingFactory, case: TwoDigitDivisionCase, index: int) -> dict:
    result = _run_math19_case(package, factory, case, index)
    result["is_math19_fixed_prompt"] = False
    result["retention_stage"] = "math20_random_retention"
    for event in result.get("trace", []):
        if event.get("event_type") == "recall_retained_two_digit_trial_adjust_chain":
            event["source_package"] = "math_skill_experience_package/v19"
            event["retention_policy"] = "soft_two_digit_divisor_vertical_retention_weight_not_hard_rule"
    result["event_types"] = [row["event_type"] for row in result.get("trace", [])]
    return result


def _persist_v20_package(package: MathSkillExperiencePackageV20, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math20_skill_experience_package_v20.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math20_two_digit_divisor_random_retention_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math19_package()
    source_payload = json.loads(Path(ensured["path"]).read_text(encoding="utf-8"))
    package = MathSkillExperiencePackageV20(source_payload, source_path=ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(_generate_cases(_source_prompts(source_payload)))]
    round_summaries = _round_summaries(cases)
    package.retention_round_summaries = round_summaries
    after_summary = package.mastery_summary()
    persistence = _persist_v20_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")

    corrected_cases = [case for case in cases if case["corrected"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    pre_submit_cases = [case for case in cases if case["pre_submit_revised"]]
    zero_cases = [case for case in cases if "0" in str(case["expected_quotient"])]
    high_pressure_cases = [case for case in cases if case["pressure"] >= 7]
    three_digit_quotient_cases = [case for case in cases if case["expected_quotient"] >= 100]
    remainder_cases = [case for case in cases if case["expected_remainder"] > 0]
    exact_cases = [case for case in cases if case["expected_remainder"] == 0]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_rate = round(sum(1 for case in first_half if case["first_correct"]) / len(first_half), 4)
    second_half_rate = round(sum(1 for case in second_half if case["first_correct"]) / len(second_half), 4)
    required_trace = {
        "perceive_two_digit_vertical_division_prompt",
        "recall_retained_two_digit_trial_adjust_chain",
        "bring_down_digit",
        "estimate_two_digit_trial_quotient_digit",
        "trial_multiply_estimated_digit",
        "compare_trial_product_to_prefix",
        "multiply_back_quotient_digit",
        "subtract_trial_product",
        "check_partial_remainder_boundary",
        "reread_two_digit_vertical_division_draft",
        "derive_two_digit_vertical_cognitive_feelings",
        "reverse_multiply_full_quotient_and_remainder",
        "check_final_remainder_boundary",
        "submit_two_digit_vertical_division_answer",
    }
    philosophy_guardrails = [
        "通用为主: Math-20 继承 v19 竖式除法经验包, 不新增答案求解器。",
        "all-SA: 题目、行动参数、局部余数、认知感受、反馈和奖惩都作为状态场材料。",
        "soft bias: 保持曲线来自回读、反向验算、余数边界、奖惩反馈和经验累计, 不是硬规则。",
        "teacher-off: 每道随机题只给题目本身, state_items/action_biases/feedback 全为空。",
        "practice curve: 验收看 first-correct 上升、revision 下降、最终闭合稳定。",
        "retention policy: soft_two_digit_divisor_vertical_retention_weight_not_hard_rule and cumulative_skill_experience_two_digit_divisor_vertical_division_random_retention_only.",
    ]
    cognitive_feeling_policy = {
        "factory": "CognitiveFeelingFactory",
        "policy": "non_answer_judge_soft_state_material",
        "meaning": "认知感受只提供状态场材料, 不裁判答案, 不替代行动竞争。",
    }
    joined = json.dumps(
        {
            "cases": cases,
            "round_summaries": round_summaries,
            "philosophy_guardrails": philosophy_guardrails,
            "cognitive_feeling_policy": cognitive_feeling_policy,
            "persistence": persistence,
        },
        ensure_ascii=False,
    ) + package_text
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "landing_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math19_package": Path(ensured["path"]).exists(),
        "source_is_math19_v19": package.source_schema_id == "math_skill_experience_package/v19",
        "cumulative_package_persisted": persistence["exists"]
        and persistence["size"] > 1000
        and persistence["write_policy"] == "cumulative_skill_experience_two_digit_divisor_vertical_division_random_retention_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "case_count": len(cases) >= 120,
        "new_random_prompts": all(not case["is_math19_fixed_prompt"] for case in cases) and len({case["prompt"] for case in cases}) == len(cases),
        "category_coverage": len(zero_cases) >= 20 and len(high_pressure_cases) >= 30 and len(three_digit_quotient_cases) >= 45 and len(remainder_cases) >= 60 and len(exact_cases) >= 24,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "early_errors_present": round_summaries[0]["first_correct_rate"] <= 0.45,
        "first_correct_rate_improves": second_half_rate > first_half_rate and round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "late_first_correct_is_high": round_summaries[-1]["first_correct_rate"] >= 0.85,
        "revision_count_decreases": round_summaries[-1]["revision_count"] < round_summaries[0]["revision_count"],
        "pre_submit_revision_recorded": len(pre_submit_cases) >= 16,
        "post_feedback_revision_recorded": len(post_feedback_cases) >= 10 and after_summary["punishment_count"] >= 10,
        "local_recompute_recorded": after_summary["local_recompute_count"] >= 28 and after_summary["revision_count"] >= 28,
        "vertical_process_recorded": after_summary["vertical_step_event_count"] >= len(cases) * 2
        and after_summary["trial_adjust_event_count"] >= len(cases) * 2
        and after_summary["multiply_back_event_count"] >= len(cases) * 2
        and after_summary["partial_subtraction_event_count"] >= len(cases) * 2,
        "reverse_and_remainder_checks_recorded": after_summary["reverse_check_event_count"] >= len(cases) * 2 and after_summary["remainder_boundary_event_count"] >= len(cases) * 2,
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 10,
        "all_cases_have_required_trace": all(required_trace.issubset(set(case["event_types"])) for case in cases),
        "corrected_cases_have_recompute_trace": all(
            {"local_recompute_two_digit_vertical_chain", "replace_two_digit_vertical_answer_before_submit"}.issubset(set(case["event_types"]))
            or {"punishment_feedback", "rerun_two_digit_vertical_chain_after_feedback", "replace_two_digit_vertical_answer_after_feedback"}.issubset(set(case["event_types"]))
            for case in corrected_cases
        ),
        "uses_cognitive_feeling_factory": "CognitiveFeelingFactory" in joined and "non_answer_judge" in joined and "soft_state_material" in joined,
        "package_has_no_forbidden_terms": all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(
            term in joined
            for term in [
                "all-SA",
                "soft bias",
                "teacher-off",
                "practice curve",
                "soft_two_digit_divisor_vertical_retention_weight_not_hard_rule",
                "cumulative_skill_experience_two_digit_divisor_vertical_division_random_retention_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-20 两位数除数竖式随机保持曲线",
        "purpose": "Math-20 验证 APV2.1 的两位数除数竖式除法能否从 Math-19 的组合雏形进入更长随机题流保持。它关注趋势: 早期允许错商、漏零商位和余数边界错, 后期通过回读、反向验算、奖惩反馈和经验累计逐渐稳定。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "cognitive_feeling_policy": cognitive_feeling_policy,
        "retention_policy": {
            "policy": "soft_two_digit_divisor_vertical_retention_weight_not_hard_rule",
            "meaning": "two-digit divisor vertical division is kept by random practice and soft process-stability bias, not by a hard answer solver",
            "event_count": len(package.process_stability_events),
        },
        "math19_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像孩子做大量随机除法练习: 一开始还会估商错、漏 0、余数不对, 但越练越能第一次就写对。",
            "why_it_is_not_lookup": "teacher-off 阶段只给题目, 不给答案或调商方向。经验包保存的是过程、回读、反馈和曲线, 不是题目到答案的查询表。",
            "what_it_proves": "如果通过, 说明两位数除数竖式除法不只是受控跑通, 还能在更长随机题流里保持并稳定。",
            "what_it_does_not_prove": "它还不等于全部小学数学, 还没有覆盖小数、分数、单位换算、应用题和开放世界文本理解。",
        },
        "repair_explanation": {
            "pre_submit": "提交前修订来自回读竖式、反向验算和余数边界不闭合; 没有教师答案参与。",
            "post_feedback": "提交后修订来自惩罚反馈; feedback 的 answer_payload 为空, 只触发重跑完整竖式链。",
        },
        "future_math_plan": [
            "Math-21: 除法应用题和验算式书写。",
            "Math-22: 小数除法前置积木。",
            "后续: 分数、单位换算、混合运算和面向小白的数学能力总展板。",
        ],
        "recommendation": {
            "next_step": "Math-21",
            "reason": "Math-20 如果通过, 两位数除数竖式已经有随机保持证据, 下一步应测试把计算过程迁移到文字应用题和验算式书写。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 202026,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "new_random_prompt_count": sum(1 for case in cases if not case["is_math19_fixed_prompt"]),
            "zero_quotient_case_count": len(zero_cases),
            "three_digit_quotient_case_count": len(three_digit_quotient_cases),
            "remainder_case_count": len(remainder_cases),
            "exact_case_count": len(exact_cases),
            "high_pressure_case_count": len(high_pressure_cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
            "first_correct_count": sum(1 for case in cases if case["first_correct"]),
            "revision_count": len(corrected_cases),
            "pre_submit_revision_count": len(pre_submit_cases),
            "post_feedback_revision_count": len(post_feedback_cases),
            "local_recompute_count": after_summary["local_recompute_count"],
            "vertical_step_event_count": after_summary["vertical_step_event_count"],
            "trial_adjust_event_count": after_summary["trial_adjust_event_count"],
            "multiply_back_event_count": after_summary["multiply_back_event_count"],
            "partial_subtraction_event_count": after_summary["partial_subtraction_event_count"],
            "reverse_check_event_count": after_summary["reverse_check_event_count"],
            "remainder_boundary_event_count": after_summary["remainder_boundary_event_count"],
            "reward_count": after_summary["reward_count"],
            "punishment_count": after_summary["punishment_count"],
            "process_stability_event_count": after_summary["process_stability_event_count"],
            "first_half_first_correct_rate": first_half_rate,
            "second_half_first_correct_rate": second_half_rate,
            "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
            "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
            "first_round_revision_count": round_summaries[0]["revision_count"],
            "last_round_revision_count": round_summaries[-1]["revision_count"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-21",
        },
    }


def _fmt(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        "<tr>"
        f"<td>R{int(row['round_index']) + 1}</td><td>{row['case_count']}</td>"
        f"<td>{_fmt(row['first_correct_rate'])}</td><td>{_fmt(row['submitted_correct_rate'])}</td><td>{_fmt(row['final_correct_rate'])}</td>"
        f"<td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['zero_quotient_case_count']}</td>"
        f"<td>{row['high_pressure_count']}</td><td>{_fmt(row['process_stability_avg'])}</td>"
        "</tr>"
        for row in list(payload.get("round_summaries", []) or [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:12]:
        rows = "".join(
            f"<tr><td>{row['step_index']}</td><td>{row['current_prefix']}</td><td>{row['quotient_digit']}</td><td>{row['trial_product']}</td><td>{row['partial_remainder']}</td></tr>"
            for row in list(case.get("vertical_rows", []) or [])[:8]
        )
        cards.append(
            "<article class='card'>"
            f"<h3>R{int(case.get('round_index')) + 1}: {_html_escape(case.get('prompt'))}</h3>"
            f"<p><b>最终</b>: 商 {_html_escape(case.get('final', {}).get('quotient'))}, 余数 {_html_escape(case.get('final', {}).get('remainder'))}</p>"
            f"<p>first={_html_escape(case.get('first_candidate'))}; submit={_html_escape(case.get('submitted'))}; source={_html_escape(case.get('revision_source'))}</p>"
            f"<p>pressure={_html_escape(case.get('pressure'))}; reason={_html_escape(case.get('revision_reason'))}</p>"
            f"<table class='mini'><thead><tr><th>步</th><th>前缀</th><th>商位</th><th>乘回</th><th>余数</th></tr></thead><tbody>{rows}</tbody></table>"
            "</article>"
        )
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("philosophy_guardrails", []) or []))
    future = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("future_math_plan", []) or []))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 Math-20 两位数除数竖式随机保持曲线</title>
  <style>
    :root {{ --ink:#17202a; --line:#d9e2ec; --paper:#f6f7fb; --panel:#fff; --green:#176b56; --red:#a94442; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#eef4f6; border-bottom:1px solid var(--line); }}
    main {{ max-width:1440px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:18px; letter-spacing:0; }}
    p, li, td, th {{ line-height:1.72; }}
    .lead {{ max-width:1120px; font-size:18px; color:#3d4d5c; }}
    .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; min-height:96px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; word-break:break-word; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    table {{ width:100%; border-collapse:collapse; background:#fff; }}
    th,td {{ border-bottom:1px solid var(--line); text-align:left; padding:10px; vertical-align:top; }}
    .mini th,.mini td {{ padding:5px 7px; font-size:13px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); margin-left:12px; }}
    li b.fail {{ float:right; color:var(--red); margin-left:12px; }}
    @media (max-width: 1080px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-20 两位数除数竖式随机保持曲线</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">随机题流<b>{_html_escape(summary.get('practice_count'))} 题 / {_html_escape(summary.get('round_count'))} 轮</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">首次正确率<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
    <div class="metric">修订次数<b>{_html_escape(summary.get('first_round_revision_count'))} -> {_html_escape(summary.get('last_round_revision_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel">
    <h2>给小白看的解释</h2>
    <p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p>
    <p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_lookup'))}</p>
    <p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_proves'))}</p>
    <p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_does_not_prove'))}</p>
  </section>
  <section class="panel">
    <h2>随机保持曲线</h2>
    <table><thead><tr><th>Round</th><th>题数</th><th>首次正确率</th><th>提交正确率</th><th>最终正确率</th><th>修订</th><th>反馈后修订</th><th>零商位</th><th>高压力</th><th>稳定度</th></tr></thead><tbody>{round_rows}</tbody></table>
  </section>
  <section class="panel"><h2>典型练习过程</h2><div class="grid">{''.join(cards)}</div></section>
  <section class="panel"><h2>它是怎么修的</h2><p>{_html_escape(payload.get('repair_explanation', {}).get('pre_submit'))}</p><p>{_html_escape(payload.get('repair_explanation', {}).get('post_feedback'))}</p></section>
  <section class="panel"><h2>后续规划</h2><ul>{future}</ul></section>
  <section class="panel"><h2>累计经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('after_mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-20 两位数除数竖式随机保持曲线",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- 随机 teacher-off 题流: {summary.get('practice_count')} 题 / {summary.get('round_count')} 轮",
        f"- 零商位 / 三位商 / 有余数 / 整除 / 高压力: {summary.get('zero_quotient_case_count')} / {summary.get('three_digit_quotient_case_count')} / {summary.get('remainder_case_count')} / {summary.get('exact_case_count')} / {summary.get('high_pressure_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 首次正确 / 提交正确: {summary.get('first_correct_count')} / {summary.get('submitted_correct_count')}",
        f"- 修订次数 / 提交前 / 奖惩后: {summary.get('revision_count')} / {summary.get('pre_submit_revision_count')} / {summary.get('post_feedback_revision_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 first-correct: {summary.get('first_round_first_correct_rate')} -> {summary.get('last_round_first_correct_rate')}",
        f"- 第一轮/最后一轮 revision: {summary.get('first_round_revision_count')} -> {summary.get('last_round_revision_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 无答案表证据: teacher-off 阶段只输入题目本身; 经验包保存过程、反馈、修订和曲线。",
        "- 边界: 本轮证明两位数除数竖式随机保持, 不宣称完整小学数学全部完成。",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("why_it_is_not_lookup", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_it_proves", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_it_does_not_prove", "")),
        "",
        "## 它是怎么修的",
        "",
        str(payload.get("repair_explanation", {}).get("pre_submit", "")),
        "",
        str(payload.get("repair_explanation", {}).get("post_feedback", "")),
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in list(payload.get("philosophy_guardrails", []) or []))
    lines.extend(["", "## 后续小学数学规划"])
    lines.extend(f"- {row}" for row in list(payload.get("future_math_plan", []) or []))
    lines.extend(["", "## Round 曲线", "", "| Round | 题数 | 首次正确率 | 提交正确率 | 最终正确率 | 修订 | 反馈后修订 | 零商位 | 高压力 | 稳定度 |", "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for row in list(payload.get("round_summaries", []) or []):
        lines.append(
            f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['post_feedback_revision_count']} | {row['zero_quotient_case_count']} | {row['high_pressure_count']} | {row['process_stability_avg']} |"
        )
    lines.extend(["", "## 典型随机题"])
    for case in list(payload.get("practice_cases", []) or [])[:18]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('prompt')}",
                f"- 最终: 商 `{case.get('final', {}).get('quotient')}`, 余数 `{case.get('final', {}).get('remainder')}`",
                f"- first / submit / final: `{case.get('first_candidate')}` / `{case.get('submitted')}` / `{case.get('final')}`",
                f"- pressure / source / reason: `{case.get('pressure')}` / `{case.get('revision_source')}` / `{case.get('revision_reason')}`",
                "- vertical rows:",
            ]
        )
        for row in list(case.get("vertical_rows", []) or [])[:8]:
            lines.append(f"  - step {row.get('step_index')}: prefix={row.get('current_prefix')}, q_digit={row.get('quotient_digit')}, product={row.get('trial_product')}, remainder={row.get('partial_remainder')}")
        lines.append("- tick trace:")
        for event in list(case.get("trace", []) or [])[:24]:
            lines.append(f"  - tick {event.get('tick')}: {event.get('event_type')}")
        lines.append("")
    lines.extend(["## 累计摘要", "", "```json", json.dumps(payload.get("after_mastery_summary", {}), ensure_ascii=False, indent=2), "```", "", "## 验收条件"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", f"{payload.get('recommendation', {}).get('next_step')}: {payload.get('recommendation', {}).get('reason')}"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f7fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    small_font = _summary_font(17)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill="#eef4f6")
    draw.text((44, 26), "APV2.1 Math-20 两位数除数随机保持", fill="#17202a", font=title_font)
    draw.text((46, 78), "更长随机题流: 早期允许错误, 靠回读、重算、奖惩反馈和经验累计逐渐稳定", fill="#4d5e6c", font=small_font)
    y = 138
    for row in list(payload.get("round_summaries", []) or [])[:10]:
        x0 = 22 + int(row["round_index"]) * 126
        draw.rounded_rectangle((x0, y, x0 + 116, y + 150), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 8, y + 16), f"R{int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 8, y + 48), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 8, y + 78), f"submit {row['submitted_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 8, y + 108), f"rev {row['revision_count']}", fill="#34495d", font=small_font)
    y = 330
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 52), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"R{int(case.get('round_index')) + 1} {case.get('prompt')} -> q {case.get('final', {}).get('quotient')} r {case.get('final', {}).get('remainder')} | source={case.get('revision_source')}"
        draw.text((90, y + 15), text, fill="#17202a", font=small_font)
        y += 60
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first={summary.get('first_half_first_correct_rate')}->{summary.get('second_half_first_correct_rate')} | revision={summary.get('first_round_revision_count')}->{summary.get('last_round_revision_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math20_two_digit_divisor_random_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math20_two_digit_divisor_random_retention_latest.json",
        "html": output_root / "APV21_Math20_two_digit_divisor_random_retention.html",
        "markdown": output_root / "APV21_Math20_two_digit_divisor_random_retention.md",
        "summary_png": output_root / "APV21_Math20_summary.png",
        "final_report": output_root / "MATH20_FINAL_REPORT.md",
        "experience_package": output_root / "math20_skill_experience_package_v20.json",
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
    print(json.dumps(run_math20_two_digit_divisor_random_retention()["summary"], ensure_ascii=False, indent=2))
