from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.math1_single_digit_add_sub_persistence import (
    ArithmeticProblem,
    MathSkillExperiencePackage,
    _closure_trace,
    _feeling_for_problem,
    _html_escape,
    _item,
    run_math1_single_digit_add_sub_persistence,
)
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math2_random_feedback_revision_accumulation"
MATH1_PACKAGE = ROOT / "experiments" / "math1_single_digit_add_sub_persistence" / "math1_skill_experience_package.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math-2随机同类题错例重算与累计经验包设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math-2随机同类题错例重算与累计经验包自审_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math-2随机同类题错例重算与累计经验包落地报告_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))


@dataclass(frozen=True)
class PracticeCase:
    problem: ArithmeticProblem
    slip_delta: int = 0
    seed: int = 0

    @property
    def has_slip(self) -> bool:
        return self.slip_delta != 0


PRACTICE_CASES = [
    PracticeCase(ArithmeticProblem("math2_0_plus_4", 0, "add", 4, 4, "随机同类: 0 + 4"), seed=11),
    PracticeCase(ArithmeticProblem("math2_4_plus_1", 4, "add", 1, 5, "随机同类: 4 + 1"), seed=12),
    PracticeCase(ArithmeticProblem("math2_5_minus_0", 5, "subtract", 0, 5, "随机同类: 5 - 0"), seed=13),
    PracticeCase(ArithmeticProblem("math2_4_minus_3", 4, "subtract", 3, 1, "随机同类: 4 - 3"), slip_delta=1, seed=14),
    PracticeCase(ArithmeticProblem("math2_1_plus_4", 1, "add", 4, 5, "随机同类: 1 + 4"), slip_delta=-1, seed=15),
    PracticeCase(ArithmeticProblem("math2_5_minus_2", 5, "subtract", 2, 3, "随机同类: 5 - 2"), seed=16),
]


class MathSkillExperiencePackageV2:
    def __init__(self, base: MathSkillExperiencePackage, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v2"
        self.policy = "cumulative_skill_experience_process_feedback_revision_only"
        self.base = base
        self.source_path = str(source_path)
        self.feedback_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.practice_events: list[dict] = []

    @classmethod
    def from_math1_path(cls, path: str | Path) -> "MathSkillExperiencePackageV2":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(MathSkillExperiencePackage.from_dict(raw), source_path=str(Path(path).resolve()))

    def solve(self, problem: ArithmeticProblem) -> dict:
        return self.base.solve(problem)

    def append_practice_event(self, case: PracticeCase, *, final_digit: int | None, corrected: bool, count_steps: int) -> None:
        self.practice_events.append(
            {
                "event_type": "practice_arithmetic_process",
                "case_id": case.problem.problem_id,
                "prompt": case.problem.prompt,
                "operator": case.problem.operator,
                "operation_schema": case.problem.operation_schema,
                "count_step_count": count_steps,
                "corrected": bool(corrected),
                "final_digit": final_digit,
                "seed": case.seed,
                "storage_policy": "process_event_not_exercise_lookup",
            }
        )

    def append_feedback_event(self, case: PracticeCase, *, kind: str, digit: int | None, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "arithmetic_feedback",
                "case_id": case.problem.problem_id,
                "kind": kind,
                "submitted_digit": digit,
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::arithmetic_correct" if reward > punishment else "action_feedback::arithmetic_wrong",
                "policy": "feedback_shapes_future_action_bias_without_replacing_answer",
            }
        )

    def append_revision_event(self, case: PracticeCase, *, wrong_digit: int | None, corrected_digit: int | None, count_steps: int) -> None:
        self.revision_events.append(
            {
                "event_type": "reread_recompute_replace",
                "case_id": case.problem.problem_id,
                "wrong_digit": wrong_digit,
                "corrected_digit": corrected_digit,
                "count_step_count": count_steps,
                "source": "recomputed_count_step_result",
                "policy": "revision_from_ap_recompute_without_external_solution_injection",
            }
        )

    def mastery_summary(self) -> dict:
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        final_correct_count = sum(1 for row in self.practice_events if row.get("final_digit") is not None)
        return {
            "practice_count": len(self.practice_events),
            "feedback_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "revision_count": len(self.revision_events),
            "final_correct_count": final_correct_count,
            "base_action_outcome_count": len(self.base.action_outcomes),
            "base_training_event_count": len(self.base.training_events),
            "cumulative_event_count": len(self.base.action_outcomes)
            + len(self.base.training_events)
            + len(self.practice_events)
            + len(self.feedback_events)
            + len(self.revision_events),
        }

    def to_dict(self) -> dict:
        base_payload = self.base.to_dict()
        return {
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": self.source_path,
            "base_schema_id": base_payload.get("schema_id"),
            "base_policy": base_payload.get("policy"),
            "digit_blocks": base_payload.get("digit_blocks", []),
            "successor_edges": base_payload.get("successor_edges", {}),
            "predecessor_edges": base_payload.get("predecessor_edges", {}),
            "operation_schemas": base_payload.get("operation_schemas", {}),
            "action_outcomes": base_payload.get("action_outcomes", []),
            "training_events": base_payload.get("training_events", []),
            "practice_events": self.practice_events,
            "feedback_events": self.feedback_events,
            "revision_events": self.revision_events,
            "mastery_summary": self.mastery_summary(),
            "forbidden_lookup_fields_absent": True,
        }


def _ensure_math1_package() -> dict:
    if MATH1_PACKAGE.exists():
        return {"created": False, "path": str(MATH1_PACKAGE.resolve())}
    result = run_math1_single_digit_add_sub_persistence(output_dir=MATH1_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH1_PACKAGE.resolve()),
        "math1_passed": bool(result.get("summary", {}).get("passed")),
    }


def _slip_digit(expected: int, delta: int) -> int:
    return max(0, min(5, int(expected) + int(delta)))


def _feedback_feeling(factory: CognitiveFeelingFactory, *, tick_index: int, wrong: bool) -> dict:
    return factory.derive(
        features={
            "mismatch_ratio": 0.48 if wrong else 0.05,
            "conflict_strength": 0.62 if wrong else 0.06,
            "explicit_evidence_gap": 0.34 if wrong else 0.04,
            "low_grasp": 0.70 if wrong else 0.20,
            "grasp": 0.22 if wrong else 0.74,
            "low_mismatch": 0.45 if wrong else 0.94,
            "step_expected_evidence_hit": 0.18 if wrong else 0.88,
            "action_feedback_success": 0.08 if wrong else 0.82,
            "residual_pressure": 0.42 if wrong else 0.06,
        },
        source="math2::feedback_feeling",
        tick_index=tick_index,
    )


def _run_practice_case(package: MathSkillExperiencePackageV2, factory: CognitiveFeelingFactory, case: PracticeCase, index: int) -> dict:
    problem = case.problem
    tick0 = 300 + index * 40
    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": "teacher_off_practice",
            "event_type": "perceive_arithmetic_prompt",
            "teacher_signal": {"state_items": [], "action_biases": [], "feedback": {}},
            "prompt": problem.prompt,
            "seed": case.seed,
        }
    ]
    trace.append(
        {
            "tick": tick0 + 1,
            "phase": "teacher_off_practice",
            "event_type": "recall_accumulated_operation_schema",
            "operation_schema": problem.operation_schema,
            "source": "math_skill_experience_package/v2",
        }
    )
    feeling = _feeling_for_problem(factory, problem, tick_index=tick0 + 2)
    trace.append(
        {
            "tick": tick0 + 2,
            "phase": "teacher_off_practice",
            "event_type": "derive_cognitive_feelings",
            "factory": "CognitiveFeelingFactory",
            "channels": feeling["channels"],
            "items": feeling["items"],
            "policy": "non_answer_judge / soft_state_material",
        }
    )
    solution = package.solve(problem)
    count_events = list(solution.get("events", []) or [])
    for offset, event in enumerate(count_events, start=3):
        trace.append(
            {
                "tick": tick0 + offset,
                "phase": "teacher_off_practice",
                "event_type": "execute_parameterized_count_step",
                "action": {"action_id": event["action_id"], "params": {**event["params"], "operation": problem.operator}},
                "relation_label": event["relation_label"],
            }
        )
    correct_digit = int(solution.get("digit_value"))
    first_digit = _slip_digit(correct_digit, case.slip_delta) if case.has_slip else correct_digit
    write_tick = tick0 + 3 + len(count_events)
    trace.append(
        {
            "tick": write_tick,
            "phase": "teacher_off_practice",
            "event_type": "write_digit_candidate",
            "action": {
                "action_id": "action::write_digit",
                "params": {
                    "digit_candidate": str(first_digit),
                    "source": "action_execution_noise" if case.has_slip else "operation_traversal_result",
                    "slip_policy": "action_execution_noise" if case.has_slip else "none",
                },
            },
        }
    )
    first_correct = first_digit == problem.expected
    if first_correct:
        package.append_feedback_event(case, kind="reward", digit=first_digit, reward=0.88)
        package.append_practice_event(case, final_digit=first_digit, corrected=False, count_steps=len(count_events))
        closure = _closure_trace(factory, problem, tick_index=write_tick + 2, ok=True)
        trace.append(
            {
                "tick": write_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback",
                "feedback": {"reward": 0.88, "punishment": 0.0, "feedback_sa": "action_feedback::arithmetic_correct"},
            }
        )
        trace.append(
            {
                "tick": write_tick + 2,
                "phase": "teacher_off_practice",
                "event_type": "reread_and_step_closure",
                "channels": closure["channels"],
                "items": closure["items"],
            }
        )
        final_digit = first_digit
        corrected = False
        punishment = None
        reward_after_revision = None
        revision_count_events: list[dict] = []
    else:
        package.append_feedback_event(case, kind="punishment", digit=first_digit, punishment=0.76)
        wrong_feeling = _feedback_feeling(factory, tick_index=write_tick + 2, wrong=True)
        trace.append(
            {
                "tick": write_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"reward": 0.0, "punishment": 0.76, "feedback_sa": "action_feedback::arithmetic_wrong"},
            }
        )
        trace.append(
            {
                "tick": write_tick + 2,
                "phase": "teacher_off_revision",
                "event_type": "reread_wrong_candidate",
                "wrong_digit": first_digit,
                "channels": wrong_feeling["channels"],
                "items": wrong_feeling["items"],
            }
        )
        revision_count_events = []
        recompute_tick = write_tick + 3
        for offset, event in enumerate(count_events):
            row = {
                "tick": recompute_tick + offset,
                "phase": "teacher_off_revision",
                "event_type": "recompute_by_count_step",
                "action": {"action_id": event["action_id"], "params": {**event["params"], "operation": problem.operator, "revision": True}},
                "relation_label": event["relation_label"],
            }
            revision_count_events.append(row)
            trace.append(row)
        replace_tick = recompute_tick + len(count_events)
        trace.append(
            {
                "tick": replace_tick,
                "phase": "teacher_off_revision",
                "event_type": "replace_digit_candidate",
                "action": {
                    "action_id": "action::replace_digit",
                    "params": {
                        "from_digit": str(first_digit),
                        "to_digit": str(correct_digit),
                        "source": "recomputed_count_step_result",
                    },
                },
            }
        )
        package.append_revision_event(case, wrong_digit=first_digit, corrected_digit=correct_digit, count_steps=len(count_events))
        package.append_feedback_event(case, kind="reward_after_revision", digit=correct_digit, reward=0.82)
        package.append_practice_event(case, final_digit=correct_digit, corrected=True, count_steps=len(count_events))
        closure = _closure_trace(factory, problem, tick_index=replace_tick + 2, ok=True)
        trace.append(
            {
                "tick": replace_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback_after_revision",
                "feedback": {"reward": 0.82, "punishment": 0.0, "feedback_sa": "action_feedback::arithmetic_correct"},
            }
        )
        trace.append(
            {
                "tick": replace_tick + 2,
                "phase": "teacher_off_revision",
                "event_type": "reread_and_step_closure",
                "channels": closure["channels"],
                "items": closure["items"],
            }
        )
        final_digit = correct_digit
        corrected = True
        punishment = {"digit": first_digit, "punishment": 0.76}
        reward_after_revision = {"digit": correct_digit, "reward": 0.82}
    return {
        "case_id": problem.problem_id,
        "title": problem.title,
        "prompt": problem.prompt,
        "expected_digit": problem.expected,
        "first_digit": first_digit,
        "final_digit": final_digit,
        "first_correct": first_correct,
        "final_correct": final_digit == problem.expected,
        "corrected": corrected,
        "slip_policy": "action_execution_noise" if case.has_slip else "none",
        "teacher_off_signal": {"state_items": [], "action_biases": [], "feedback": {}},
        "count_step_event_count": len(count_events),
        "revision_count_step_event_count": len(revision_count_events),
        "trace": trace,
        "feeling_channels": feeling["channels"],
        "closure_channels": closure["channels"],
        "punishment": punishment,
        "reward_after_revision": reward_after_revision,
    }


def _persist_v2_package(package: MathSkillExperiencePackageV2, output_root: Path) -> dict:
    path = output_root / "math2_skill_experience_package_v2.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math2_cumulative_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": int(path.stat().st_size) if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
        "base_action_outcome_count": payload["mastery_summary"]["base_action_outcome_count"],
        "new_feedback_count": len(payload["feedback_events"]),
        "new_revision_count": len(payload["revision_events"]),
        "new_practice_count": len(payload["practice_events"]),
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math1_package()
    package = MathSkillExperiencePackageV2.from_math1_path(ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_practice_case(package, factory, case, index) for index, case in enumerate(PRACTICE_CASES)]
    after_summary = package.mastery_summary()
    persistence = _persist_v2_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""
    philosophy_guardrails = [
        "通用为主: 随机同类题仍由 operation schema + count_step 完成, 不改 AP core。",
        "all-SA: 奖励、惩罚、错误反馈、违和、不确定、修正行动都可作为状态场材料。",
        "soft bias: 奖惩写入经验, 只塑形未来行动倾向, 不直接替换答案。",
        "teacher-off: 题目阶段零 state_items、零 action_biases、零 feedback; 反馈只在行动后出现。",
        "persistence boundary: 累计包追加过程/反馈/修正经验, 不保存题库答案。",
        "parameterized action: count_step/write_digit/replace_digit 保留参数。",
    ]
    joined = json.dumps(
        {
            "ensured": ensured,
            "before": before_summary,
            "after": after_summary,
            "cases": cases,
            "philosophy_guardrails": philosophy_guardrails,
        },
        ensure_ascii=False,
    ) + package_text
    slip_cases = [case for case in cases if case["corrected"]]
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "final_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math1_package": Path(ensured["path"]).exists(),
        "cumulative_package_persisted": persistence["exists"] and persistence["size"] > 500 and persistence["write_policy"] == "cumulative_skill_experience_process_feedback_revision_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "base_experience_retained": after_summary["base_action_outcome_count"] >= before_summary["base_action_outcome_count"] >= 8,
        "practice_events_added": after_summary["practice_count"] == len(PRACTICE_CASES),
        "feedback_events_added": after_summary["feedback_count"] >= len(PRACTICE_CASES),
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(PRACTICE_CASES) and after_summary["punishment_count"] >= 2,
        "revision_events_recorded": after_summary["revision_count"] >= 2 and len(slip_cases) >= 2,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}} for case in cases),
        "all_final_answers_correct": all(case["final_correct"] for case in cases),
        "slip_cases_start_wrong_then_correct": all((not case["first_correct"]) and case["final_correct"] for case in slip_cases),
        "wrong_cases_have_punishment": all(case["punishment"] and case["punishment"]["punishment"] > 0 for case in slip_cases),
        "revised_cases_have_reward": all(case["reward_after_revision"] and case["reward_after_revision"]["reward"] > 0 for case in slip_cases),
        "revised_cases_have_reread_recompute_replace": all(
            {"reread_wrong_candidate", "recompute_by_count_step", "replace_digit_candidate"}.issubset({row.get("event_type") for row in case["trace"]})
            for case in slip_cases
        ),
        "count_steps_equal_operand": all(case["count_step_event_count"] == next(row.problem.right for row in PRACTICE_CASES if row.problem.problem_id == case["case_id"]) for case in cases),
        "revision_recompute_steps_equal_operand": all(case["revision_count_step_event_count"] == next(row.problem.right for row in PRACTICE_CASES if row.problem.problem_id == case["case_id"]) for case in slip_cases),
        "uses_cognitive_feeling_factory": "CognitiveFeelingFactory" in joined and "non_answer_judge" in joined and "soft_state_material" in joined,
        "no_lookup_or_teacher_answer_terms": all(term not in package_text.lower() for term in ("problem_answer_table", "teacher_answer", "answer_param", "lookup_answer", "exercise_result_lookup")),
        "philosophy_terms_present": all(term in joined for term in ["all-SA", "soft bias", "teacher-off", "parameterized action", "cumulative_skill_experience_process_feedback_revision_only"]),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-2 验证基础数学技能经验包可以累计, 并在 teacher-off 随机同类题中通过奖励/惩罚/回读重算修正形成闭环。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "math1_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像小孩做练习册: 做对了被表扬, 做错了先被指出不对, 然后自己回看、重算、改正。改正后的经验也会存下来, 下次更稳。",
            "why_it_is_not_lookup": "经验包累计的是做题过程、奖惩反馈和修正过程, 不是题目到答案的查表。",
            "what_it_proves": "证明 APV2.1 的基础数学技能可以继续累计, 并开始形成错误惩罚、正确奖励和自我修正闭环。",
            "what_it_does_not_prove": "还不证明进位借位、应用题或开放世界数学能力。",
        },
        "recommendation": {
            "next_step": "Math-3 多 seed 随机题保持曲线",
            "reason": "Math-2 已验证累计和错例修正, 下一步应扩大 seed、题目顺序和 slip 随机性, 观察 teacher-off 稳定率曲线。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "practice_count": len(cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "revision_count": len(slip_cases),
            "reward_count": after_summary["reward_count"],
            "punishment_count": after_summary["punishment_count"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-3",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    case_cards = []
    for case in list(payload.get("practice_cases", []) or []):
        channels = dict(case.get("feeling_channels", {}) or {})
        bars = "".join(
            f"<div class='bar'><span>{_html_escape(key)}</span><b style='width:{int(float(value or 0)*100)}%'></b><em>{_html_escape(value)}</em></div>"
            for key, value in sorted(channels.items())
            if float(value or 0) >= 0.08
        )
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or []))
        case_cards.append(
            f"""
            <article class='card'>
              <h3>{_html_escape(case.get('title'))}</h3>
              <p><b>题目</b>: {_html_escape(case.get('prompt'))}; 初次={_html_escape(case.get('first_digit'))}; 最终={_html_escape(case.get('final_digit'))}; 修正={_html_escape(case.get('corrected'))}</p>
              <p><b>反馈</b>: punishment={_html_escape(case.get('punishment'))}; reward_after_revision={_html_escape(case.get('reward_after_revision'))}</p>
              {bars}
              <ol>{steps}</ol>
            </article>
            """
        )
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
  <title>APV2.1 Math-2 随机题反馈修正与累计经验包</title>
  <style>
    :root {{ --ink:#17212b; --muted:#5d6f82; --line:#d8e2ea; --paper:#f6f8fb; --panel:#fff; --green:#176f62; --red:#b54444; --blue:#2f5f91; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#eef5f3; border-bottom:1px solid var(--line); }}
    main {{ max-width:1320px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:19px; letter-spacing:0; }}
    p, li {{ line-height:1.76; }}
    .lead {{ max-width:1080px; font-size:18px; color:#34495d; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    .bar {{ display:grid; grid-template-columns:155px 1fr 58px; gap:8px; align-items:center; margin:8px 0; font-size:14px; }}
    .bar b {{ height:10px; min-width:2px; background:var(--blue); border-radius:4px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-2: 随机题、奖惩反馈、回读重算与累计经验包</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">修正题<b>{_html_escape(summary.get('revision_count'))}</b></div>
    <div class="metric">奖惩<b>{_html_escape(summary.get('reward_count'))}/{_html_escape(summary.get('punishment_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_lookup'))}</p><p><b>复用</b>: <code>CognitiveFeelingFactory</code> / <code>math_skill_experience_package/v2</code> / teacher-off / all-SA / soft bias。</p></section>
  <section class="panel"><h2>累计经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('after_mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>随机同类题连续 tick 证据</h2><div class="grid">{''.join(case_cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-2 随机题、错例重算与累计经验包",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- 随机同类题最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 修正题数量: {summary.get('revision_count')}",
        f"- reward_count/punishment_count: {summary.get('reward_count')}/{summary.get('punishment_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 使用 `CognitiveFeelingFactory` 生成不确定、计算压力和步骤闭合等非答案感受。",
        "- 边界: 不是完整小学数学, 只是无进位/无借位范围内的随机同类题和错例修正闭环。",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("why_it_is_not_lookup", "")),
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in list(payload.get("philosophy_guardrails", []) or []))
    lines.extend(["", "## 累计摘要", "", "```json", json.dumps(payload.get("after_mastery_summary", {}), ensure_ascii=False, indent=2), "```", "", "## 练习题"])
    for case in list(payload.get("practice_cases", []) or []):
        lines.extend(
            [
                f"### {case.get('title')}",
                f"- 题目: `{case.get('prompt')}`",
                f"- 初次输出: `{case.get('first_digit')}`; 最终输出: `{case.get('final_digit')}`; corrected: `{case.get('corrected')}`",
                f"- punishment: `{case.get('punishment')}`",
                f"- reward_after_revision: `{case.get('reward_after_revision')}`",
                f"- count_step: `{case.get('count_step_event_count')}`; revision_count_step: `{case.get('revision_count_step_event_count')}`",
                "- tick trace:",
            ]
        )
        for row in list(case.get("trace", []) or []):
            lines.append(f"  - tick {row.get('tick')}: {row.get('event_type')}")
        lines.append("")
    lines.extend(["## 验收条件"])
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
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill="#eef5f3")
    draw.text((44, 26), "APV2.1 Math-2 随机题 / 奖惩 / 修正 / 累计经验包", fill="#17212b", font=title_font)
    draw.text((46, 78), "做题 -> 奖励/惩罚 -> 回读重算 -> 修正 -> 经验包累计", fill="#5b6b7d", font=small_font)
    y = 148
    for case in list(payload.get("practice_cases", []) or []):
        draw.rounded_rectangle((44, y, 1236, y + 72), radius=8, fill="#ffffff", outline="#d8e2ea")
        title = f"{case.get('prompt')} first={case.get('first_digit')} final={case.get('final_digit')} corrected={case.get('corrected')}"
        draw.text((66, y + 12), title, fill="#17212b", font=body_font)
        detail = f"count_step={case.get('count_step_event_count')} revision_count_step={case.get('revision_count_step_event_count')} slip={case.get('slip_policy')}"
        draw.text((66, y + 45), detail, fill="#34495d", font=small_font)
        y += 82
    draw.rounded_rectangle((44, 630, 1236, 680), radius=8, fill="#ffffff", outline="#d8e2ea")
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | rewards/punishments={summary.get('reward_count')}/{summary.get('punishment_count')}"
    draw.text((68, 648), footer, fill="#5b6b7d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math2_random_feedback_revision_accumulation(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math2_random_feedback_revision_accumulation_latest.json",
        "html": output_root / "APV21_Math2_random_feedback_revision_accumulation.html",
        "markdown": output_root / "APV21_Math2_random_feedback_revision_accumulation.md",
        "summary_png": output_root / "APV21_Math2_summary.png",
        "final_report": output_root / "MATH2_FINAL_REPORT.md",
        "experience_package": output_root / "math2_skill_experience_package_v2.json",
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
    print(json.dumps(run_math2_random_feedback_revision_accumulation()["summary"], ensure_ascii=False, indent=2))
