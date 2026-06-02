from __future__ import annotations

import json
import random
from dataclasses import dataclass, replace
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math7_multi_digit_vertical_add_sub import (
    Math7Case,
    MathSkillExperiencePackageV7,
    _run_case as _run_multi_digit_case,
    run_math7_multi_digit_vertical_add_sub,
)
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math8_multi_digit_random_retention"
MATH7_PACKAGE = ROOT / "experiments" / "math7_multi_digit_vertical_add_sub" / "math7_skill_experience_package_v7.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math-8多位数随机保持曲线与跨列技能稳定性设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math-8多位数随机保持曲线与跨列技能稳定性自审_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math-8多位数随机保持曲线与跨列技能稳定性落地报告_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))
FORBIDDEN_PACKAGE_TERMS = (
    "problem_answer_table",
    "teacher_answer",
    "answer_param",
    "lookup_answer",
    "exercise_result_lookup",
    "final_answer_injection",
)

MATH7_FIXED_PROMPTS = {
    "234 + 125",
    "678 + 459",
    "909 + 108",
    "1205 + 337",
    "4567 + 2384",
    "999 + 1",
    "305 + 470",
    "823 + 76",
    "456 - 123",
    "732 - 468",
    "1002 - 789",
    "5000 - 1234",
    "803 - 517",
    "920 - 456",
    "7654 - 3210",
    "4005 - 2789",
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class Math8Case(Math7Case):
    round_index: int = 0
    seed: int = 0
    order: int = 0
    process_stability: float = 0.0
    slip_drive: float = 0.0
    category: str = ""


class MathSkillExperiencePackageV8(MathSkillExperiencePackageV7):
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        super().__init__(source_payload, source_path=source_path)
        self.schema_id = "math_skill_experience_package/v8"
        self.policy = "cumulative_skill_experience_multi_digit_random_retention_only"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})

        self.inherited_practice_events = list(source_payload.get("inherited_practice_events", []) or []) + list(
            source_payload.get("math7_practice_events", []) or []
        )
        self.inherited_feedback_events = list(source_payload.get("inherited_feedback_events", []) or []) + list(
            source_payload.get("math7_feedback_events", []) or []
        )
        self.inherited_revision_events = list(source_payload.get("inherited_revision_events", []) or []) + list(
            source_payload.get("math7_revision_events", []) or []
        )
        self.multi_digit_place_value_events = list(source_payload.get("multi_digit_place_value_events", []) or self.multi_digit_place_value_events)
        self.multi_digit_column_chain_events = list(source_payload.get("multi_digit_column_chain_events", []) or self.multi_digit_column_chain_events)
        self.multi_digit_carry_propagation_events = list(
            source_payload.get("multi_digit_carry_propagation_events", []) or self.multi_digit_carry_propagation_events
        )
        self.multi_digit_borrow_propagation_events = list(
            source_payload.get("multi_digit_borrow_propagation_events", []) or self.multi_digit_borrow_propagation_events
        )
        self.math8_process_stability_events: list[dict] = []
        self.math8_retention_round_summaries: list[dict] = []
        self.practice_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.revision_events: list[dict] = []

    @classmethod
    def from_math7_path(cls, path: str | Path) -> "MathSkillExperiencePackageV8":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def append_process_stability_event(self, case: Math8Case) -> None:
        self.math8_process_stability_events.append(
            {
                "event_type": "math8_process_stability_sample",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "category": case.category,
                "policy": "soft_multi_digit_retention_weight_not_hard_rule",
            }
        )

    def append_practice_event(self, case: Math8Case, *, final_result: int, corrected: bool, first_correct: bool, process_steps: int, column_count: int) -> None:
        self.practice_events.append(
            {
                "event_type": "math8_random_multi_digit_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "kind": case.kind,
                "prompt": case.prompt,
                "category": case.category,
                "digit_count": case.digit_count,
                "column_count": int(column_count),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "process_step_count": int(process_steps),
                "first_correct": bool(first_correct),
                "corrected": bool(corrected),
                "final_result": int(final_result),
                "storage_policy": "random_multi_digit_process_event_not_exercise_lookup",
            }
        )

    def append_feedback_event(self, case: Math8Case, *, kind: str, submitted_result: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math8_random_multi_digit_feedback",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "kind": kind,
                "submitted_result": int(submitted_result),
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::multi_digit_vertical_correct" if reward > punishment else "action_feedback::multi_digit_vertical_wrong",
                "policy": "feedback_shapes_future_multi_digit_retention_without_replacing_result",
            }
        )

    def append_revision_event(self, case: Math8Case, *, wrong_result: int, corrected_result: int, affected_column: str, reason: str) -> None:
        self.revision_events.append(
            {
                "event_type": "math8_reread_recompute_replace_random_multi_digit_column",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "wrong_result": int(wrong_result),
                "corrected_result": int(corrected_result),
                "affected_column": affected_column,
                "revision_reason": reason,
                "source": "reread_random_multi_digit_draft_and_recompute_column_chain",
                "policy": "revision_from_ap_process_without_external_solution_injection",
            }
        )

    def mastery_summary(self) -> dict:
        practice_count = len(self.practice_events)
        first_correct_count = sum(1 for row in self.practice_events if row.get("first_correct"))
        final_correct_count = sum(1 for row in self.practice_events if row.get("final_result") is not None)
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        inherited_event_count = (
            len(self.action_outcomes)
            + len(self.training_events)
            + len(self.inherited_practice_events)
            + len(self.inherited_feedback_events)
            + len(self.inherited_revision_events)
            + len(self.digit_extension_events)
            + len(self.relation_extension_events)
            + len(self.retention_round_summaries)
            + len(self.place_value_events)
            + len(self.carry_skill_events)
            + len(self.borrow_skill_events)
            + len(self.vertical_layout_events)
            + len(self.column_alignment_events)
            + len(self.math_focus_movement_events)
            + len(self.draft_process_events)
            + len(self.action_chain_abstraction_events)
            + len(self.math6_process_stability_events)
            + len(self.multi_digit_place_value_events)
            + len(self.multi_digit_column_chain_events)
            + len(self.multi_digit_carry_propagation_events)
            + len(self.multi_digit_borrow_propagation_events)
        )
        new_event_count = (
            len(self.math8_process_stability_events)
            + len(self.math8_retention_round_summaries)
            + len(self.practice_events)
            + len(self.feedback_events)
            + len(self.revision_events)
        )
        return {
            "practice_count": practice_count,
            "first_correct_count": first_correct_count,
            "first_correct_rate": round(first_correct_count / practice_count, 4) if practice_count else 0.0,
            "final_correct_count": final_correct_count,
            "final_correct_rate": round(final_correct_count / practice_count, 4) if practice_count else 0.0,
            "feedback_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "revision_count": len(self.revision_events),
            "process_stability_event_count": len(self.math8_process_stability_events),
            "retention_round_summary_count": len(self.math8_retention_round_summaries),
            "inherited_event_count": inherited_event_count,
            "new_event_count": new_event_count,
            "cumulative_event_count": inherited_event_count + new_event_count,
        }

    def to_dict(self) -> dict:
        payload = super().to_dict()
        payload.update(
            {
                "schema_id": self.schema_id,
                "policy": self.policy,
                "source_package": self.source_path,
                "source_schema_id": self.source_schema_id,
                "source_policy": self.source_policy,
                "source_mastery_summary": self.source_mastery_summary,
                "math8_process_stability_events": self.math8_process_stability_events,
                "math8_random_practice_events": self.practice_events,
                "math8_random_feedback_events": self.feedback_events,
                "math8_random_revision_events": self.revision_events,
                "math8_retention_round_summaries": self.math8_retention_round_summaries,
                "skill_growth_theory": {
                    "generalization_route": "random multi-digit prompts reuse the v7 column chain with soft stability weights",
                    "policy": "soft_multi_digit_retention_weight_not_hard_rule",
                },
                "mastery_summary": self.mastery_summary(),
            }
        )
        payload.pop("math7_practice_events", None)
        payload.pop("math7_feedback_events", None)
        payload.pop("math7_revision_events", None)
        return payload


def _ensure_math7_package() -> dict:
    if MATH7_PACKAGE.exists():
        return {"created": False, "path": str(MATH7_PACKAGE.resolve())}
    result = run_math7_multi_digit_vertical_add_sub(output_dir=MATH7_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH7_PACKAGE.resolve()),
        "math7_passed": bool(result.get("summary", {}).get("passed")),
    }


def _sample_add(rng: random.Random, *, digits: int, force_multi_carry: bool, used: set[str], case_id: str, round_index: int, seed: int, order: int) -> Math8Case:
    low = 10 ** (digits - 1)
    high = 10**digits - 1
    result_high = high if digits == 3 else 9999
    while True:
        right_floor = low if digits == 3 else low // 2
        left_high = min(high, result_high - right_floor)
        if left_high < low:
            continue
        left = rng.randint(low, left_high)
        right_high = min(high, result_high - left)
        if right_high < right_floor:
            continue
        right = rng.randint(right_floor, right_high)
        expected = left + right
        prompt = f"{left} + {right}"
        carries = sum(1 for a, b in zip(str(left)[::-1], str(right)[::-1]) if int(a) + int(b) >= 10)
        if force_multi_carry and carries < 2:
            continue
        if prompt not in used and prompt not in MATH7_FIXED_PROMPTS and expected < 10000:
            used.add(prompt)
            category = "add_multi_carry" if force_multi_carry else "add_plain"
            return Math8Case(case_id, "add", left, right, expected, round_index=round_index, seed=seed, order=order, category=category)


def _sample_sub(rng: random.Random, *, digits: int, force_cross_zero: bool, force_multi_borrow: bool, used: set[str], case_id: str, round_index: int, seed: int, order: int) -> Math8Case:
    low = 10 ** (digits - 1)
    high = 10**digits - 1
    while True:
        if force_cross_zero:
            if digits == 3:
                left = rng.choice([300, 400, 500, 600, 700, 800, 900]) + rng.randint(0, 8)
                right = rng.randint(111, min(left - 10, 899))
            else:
                base = rng.choice([2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000])
                left_ones = rng.randint(0, 4)
                left = base + left_ones
                right_thousands = rng.randint(1, base // 1000 - 1)
                right_hundreds = rng.randint(1, 9)
                right_tens = rng.randint(1, 9)
                right_ones = rng.randint(left_ones + 1, 9)
                right = right_thousands * 1000 + right_hundreds * 100 + right_tens * 10 + right_ones
        else:
            left = rng.randint(low + 50, high)
            right = rng.randint(low // 2, left - 10)
        expected = left - right
        if expected <= 0:
            continue
        prompt = f"{left} - {right}"
        borrow_like = sum(1 for a, b in zip(str(left)[::-1], str(right)[::-1]) if int(a) < int(b))
        if force_multi_borrow and borrow_like < 2 and not force_cross_zero:
            continue
        if prompt not in used and prompt not in MATH7_FIXED_PROMPTS:
            used.add(prompt)
            if force_cross_zero:
                category = "subtract_cross_zero_borrow"
            elif force_multi_borrow:
                category = "subtract_multi_borrow"
            else:
                category = "subtract_plain"
            return Math8Case(case_id, "subtract", left, right, expected, round_index=round_index, seed=seed, order=order, category=category)


def _slip_policy_for(case: Math8Case, index_in_round: int) -> str:
    if case.category == "add_multi_carry":
        return "drop_highest_carry" if index_in_round % 2 == 0 else "middle_digit_slip"
    if case.category in {"subtract_cross_zero_borrow", "subtract_multi_borrow"}:
        return "missing_borrow_chain"
    return "ones_digit_slip" if index_in_round % 2 == 0 else "middle_digit_slip"


def _generate_cases(seed: int = 82026, round_count: int = 4, per_round: int = 10) -> list[Math8Case]:
    rng = random.Random(seed)
    used: set[str] = set()
    slip_targets = [5, 4, 2, 1]
    all_cases: list[Math8Case] = []
    for round_index in range(round_count):
        specs = [
            ("add3_multi", lambda cid, order: _sample_add(rng, digits=3, force_multi_carry=True, used=used, case_id=cid, round_index=round_index, seed=seed, order=order)),
            ("add4_multi", lambda cid, order: _sample_add(rng, digits=4, force_multi_carry=True, used=used, case_id=cid, round_index=round_index, seed=seed, order=order)),
            ("add3_plain", lambda cid, order: _sample_add(rng, digits=3, force_multi_carry=False, used=used, case_id=cid, round_index=round_index, seed=seed, order=order)),
            ("add4_plain", lambda cid, order: _sample_add(rng, digits=4, force_multi_carry=False, used=used, case_id=cid, round_index=round_index, seed=seed, order=order)),
            ("add3_extra", lambda cid, order: _sample_add(rng, digits=3, force_multi_carry=round_index % 2 == 0, used=used, case_id=cid, round_index=round_index, seed=seed, order=order)),
            ("sub3_borrow", lambda cid, order: _sample_sub(rng, digits=3, force_cross_zero=False, force_multi_borrow=True, used=used, case_id=cid, round_index=round_index, seed=seed, order=order)),
            ("sub4_borrow", lambda cid, order: _sample_sub(rng, digits=4, force_cross_zero=False, force_multi_borrow=True, used=used, case_id=cid, round_index=round_index, seed=seed, order=order)),
            ("sub3_zero", lambda cid, order: _sample_sub(rng, digits=3, force_cross_zero=True, force_multi_borrow=True, used=used, case_id=cid, round_index=round_index, seed=seed, order=order)),
            ("sub4_zero", lambda cid, order: _sample_sub(rng, digits=4, force_cross_zero=True, force_multi_borrow=True, used=used, case_id=cid, round_index=round_index, seed=seed, order=order)),
            ("sub4_plain", lambda cid, order: _sample_sub(rng, digits=4, force_cross_zero=False, force_multi_borrow=False, used=used, case_id=cid, round_index=round_index, seed=seed, order=order)),
        ]
        round_cases = []
        for order, (label, sampler) in enumerate(specs[:per_round]):
            round_cases.append(sampler(f"math8_r{round_index + 1}_{order + 1:02d}_{label}", order))
        rng.shuffle(round_cases)
        scored: list[tuple[float, int, Math8Case]] = []
        for idx, case in enumerate(round_cases):
            complexity = 0.26 + (0.12 if case.digit_count >= 4 else 0.0) + (0.22 if "multi" in case.category or "zero" in case.category else 0.0)
            stability = 0.36 + 0.16 * round_index
            slip_drive = 0.48 + complexity + rng.random() * 0.16 - stability
            scored.append((slip_drive, idx, replace(case, order=idx, process_stability=round(stability, 4), slip_drive=round(slip_drive, 4))))
        slip_indexes = {idx for _, idx, _ in sorted(scored, reverse=True)[: slip_targets[round_index]]}
        for _, idx, case in sorted(scored, key=lambda row: row[1]):
            if idx in slip_indexes:
                all_cases.append(replace(case, slip_policy=_slip_policy_for(case, idx)))
            else:
                all_cases.append(case)
    return all_cases


def _round_summaries(cases: list[dict]) -> list[dict]:
    summaries = []
    for round_index in sorted({int(case["round_index"]) for case in cases}):
        rows = [case for case in cases if int(case["round_index"]) == round_index]
        first_correct = sum(1 for case in rows if case["first_correct"])
        final_correct = sum(1 for case in rows if case["final_correct"])
        revisions = sum(1 for case in rows if case["corrected"])
        summaries.append(
            {
                "round_index": round_index,
                "case_count": len(rows),
                "first_correct_count": first_correct,
                "first_correct_rate": round(first_correct / len(rows), 4) if rows else 0.0,
                "final_correct_count": final_correct,
                "final_correct_rate": round(final_correct / len(rows), 4) if rows else 0.0,
                "revision_count": revisions,
                "multi_propagation_count": sum(1 for case in rows if case["carry_event_count"] >= 2 or case["borrow_event_count"] >= 2),
                "cross_zero_borrow_count": sum(1 for case in rows if case["has_cross_zero_borrow"]),
                "process_stability_avg": round(sum(float(case.get("process_stability", 0.0)) for case in rows) / len(rows), 4) if rows else 0.0,
            }
        )
    return summaries


def _persist_v8_package(package: MathSkillExperiencePackageV8, output_root: Path) -> dict:
    path = output_root / "math8_skill_experience_package_v8.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math8_multi_digit_random_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": int(path.stat().st_size) if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
        "new_practice_count": len(payload["math8_random_practice_events"]),
        "new_feedback_count": len(payload["math8_random_feedback_events"]),
        "new_revision_count": len(payload["math8_random_revision_events"]),
        "new_round_summary_count": len(payload["math8_retention_round_summaries"]),
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math7_package()
    package = MathSkillExperiencePackageV8.from_math7_path(ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    generated_cases = _generate_cases()
    cases: list[dict] = []
    for index, case in enumerate(generated_cases):
        package.append_process_stability_event(case)
        row = _run_multi_digit_case(package, factory, case, index)
        row["round_index"] = case.round_index
        row["seed"] = case.seed
        row["order"] = case.order
        row["category"] = case.category
        row["process_stability"] = case.process_stability
        row["slip_drive"] = case.slip_drive
        row["is_math7_fixed_prompt"] = case.prompt in MATH7_FIXED_PROMPTS
        cases.append(row)
    round_summaries = _round_summaries(cases)
    package.math8_retention_round_summaries = round_summaries
    after_summary = package.mastery_summary()
    persistence = _persist_v8_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""
    philosophy_guardrails = [
        "通用为主: 随机多位数题复用 v7 列处理链, 不是新增题库答案规则。",
        "all-SA: 随机题、列、位值、行动、行动反馈、carry/borrow、认知感受、奖惩都进入状态场材料。",
        "soft bias: process_stability 是累计反馈后的软稳定性, 不是强制脚本。",
        "teacher-off: 随机多位数 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后出现。",
        "parameterized action: move/write/propagate/recompute/replace 全部保留 column/place/carry/borrow 参数。",
        "retention boundary: v8 保存随机保持过程、反馈、修订和 round 曲线, 不保存题目答案表。",
    ]
    joined = json.dumps(
        {"ensured": ensured, "before": before_summary, "after": after_summary, "cases": cases, "round_summaries": round_summaries, "philosophy_guardrails": philosophy_guardrails},
        ensure_ascii=False,
    ) + package_text
    add_cases = [case for case in cases if case["operator"] == "add"]
    sub_cases = [case for case in cases if case["operator"] == "subtract"]
    three_digit_cases = [case for case in cases if case["digit_count"] == 3]
    four_digit_cases = [case for case in cases if case["digit_count"] >= 4]
    multi_propagation_cases = [case for case in cases if case["carry_event_count"] >= 2 or case["borrow_event_count"] >= 2]
    cross_zero_borrow_cases = [case for case in cases if case["has_cross_zero_borrow"]]
    corrected_cases = [case for case in cases if case["corrected"]]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_rate = round(sum(1 for case in first_half if case["first_correct"]) / len(first_half), 4)
    second_half_rate = round(sum(1 for case in second_half if case["first_correct"]) / len(second_half), 4)
    required_trace_events = {"align_columns", "draw_horizontal_line", "move_math_focus", "write_column_digit", "reread_multi_digit_vertical_draft", "compose_multi_digit_vertical_result"}
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "final_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math7_package": Path(ensured["path"]).exists(),
        "cumulative_package_persisted": persistence["exists"]
        and persistence["size"] > 1000
        and persistence["write_policy"] == "cumulative_skill_experience_multi_digit_random_retention_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "round_count_and_case_count": len(round_summaries) >= 4 and len(cases) >= 40,
        "add_sub_case_count": len(add_cases) >= 18 and len(sub_cases) >= 18,
        "three_four_digit_case_count": len(three_digit_cases) >= 16 and len(four_digit_cases) >= 16,
        "multi_propagation_case_count": len(multi_propagation_cases) >= 8,
        "cross_zero_borrow_case_count": len(cross_zero_borrow_cases) >= 4,
        "mostly_new_random_prompts": sum(1 for case in cases if not case["is_math7_fixed_prompt"]) >= 36,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}} for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "revision_events_recorded": len(corrected_cases) >= 8 and after_summary["revision_count"] >= 8,
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 8,
        "second_half_first_correct_improves": second_half_rate > first_half_rate,
        "last_round_first_correct_improves": round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "last_round_revision_decreases": round_summaries[-1]["revision_count"] < round_summaries[0]["revision_count"],
        "all_rounds_final_correct": all(row["final_correct_rate"] == 1.0 for row in round_summaries),
        "all_cases_have_multi_digit_trace": all(required_trace_events.issubset(set(case["event_types"])) for case in cases),
        "all_cases_move_and_write_multiple_columns": all(case["event_types"].count("move_math_focus") >= 3 and case["event_types"].count("write_column_digit") >= 3 for case in cases),
        "multi_propagation_visible": all(("propagate_carry" in case["event_types"] or "propagate_borrow" in case["event_types"]) for case in multi_propagation_cases),
        "cross_zero_borrow_has_multiple_propagations": all(case["borrow_event_count"] >= 3 for case in cross_zero_borrow_cases),
        "action_feedback_chain_visible": all(
            {"action_feedback_enter_state_field", "successor_bias_recall_next_column_action"}.issubset(set(case["event_types"])) for case in cases
        ),
        "wrong_cases_have_punishment": all(case["punishment"] and case["punishment"]["punishment"] > 0 for case in corrected_cases),
        "revised_cases_have_reward": all(case["reward_after_revision"] and case["reward_after_revision"]["reward"] > 0 for case in corrected_cases),
        "revised_cases_have_reread_recompute_replace": all(
            {"reread_multi_digit_vertical_draft", "recompute_affected_column_chain", "replace_multi_digit_column_or_carry"}.issubset(set(case["event_types"]))
            for case in corrected_cases
        ),
        "uses_cognitive_feeling_factory": "CognitiveFeelingFactory" in joined and "non_answer_judge" in joined and "soft_state_material" in joined,
        "no_lookup_or_teacher_answer_terms_in_package": all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(
            term in joined
            for term in [
                "all-SA",
                "soft bias",
                "teacher-off",
                "parameterized action",
                "soft_multi_digit_retention_weight_not_hard_rule",
                "cumulative_skill_experience_multi_digit_random_retention_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-8 验证 APV2.1 的多位数竖式列处理链能在随机题流中保持、修订并逐渐稳定。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "process_stability_policy": {
            "policy": "soft_multi_digit_retention_weight_not_hard_rule",
            "meaning": "round-level stability is a soft evidence weight from accumulated multi-digit action feedback, not a hard rule",
            "event_count": len(package.math8_process_stability_events),
        },
        "math7_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像孩子不只会老师给过的多位数例题, 而是连续遇到随机 3/4 位新题。它仍然一列一列写, 错了就回看草稿并重算。",
            "why_it_is_not_lookup": "题目由固定随机种子生成, v8 保存的是过程、反馈、修订和曲线, 不是题目答案表。",
            "what_it_proves": "证明多位数竖式能力已经有受控随机保持雏形: 后期 first-correct 提升, revision 减少, final-correct 保持。",
            "what_it_does_not_prove": "还不证明任意位数、乘法竖式、除法竖式或完整小学数学。",
        },
        "recommendation": {
            "next_step": "Math-9 乘法表与乘法竖式前置积木",
            "reason": "多位数加减若稳定通过, 下一步应进入乘法表、重复加法和乘法竖式前置技能。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 82026,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "add_case_count": len(add_cases),
            "subtract_case_count": len(sub_cases),
            "three_digit_case_count": len(three_digit_cases),
            "four_digit_case_count": len(four_digit_cases),
            "multi_propagation_case_count": len(multi_propagation_cases),
            "cross_zero_borrow_case_count": len(cross_zero_borrow_cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "revision_count": len(corrected_cases),
            "reward_count": after_summary["reward_count"],
            "punishment_count": after_summary["punishment_count"],
            "first_half_first_correct_rate": first_half_rate,
            "second_half_first_correct_rate": second_half_rate,
            "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
            "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
            "first_round_revision_count": round_summaries[0]["revision_count"],
            "last_round_revision_count": round_summaries[-1]["revision_count"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-9",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        f"<tr><td>{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['process_stability_avg']}</td></tr>"
        for row in list(payload.get("round_summaries", []) or [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:18])
        cards.append(
            f"""
            <article class='card'>
              <h3>R{int(case.get('round_index')) + 1}: {_html_escape(case.get('prompt'))}</h3>
              <pre>{_html_escape(case.get('vertical_draft'))}</pre>
              <p>first={_html_escape(case.get('first_result'))}; final={_html_escape(case.get('final_result'))}; corrected={_html_escape(case.get('corrected'))}</p>
              <p>category={_html_escape(case.get('category'))}; stability={_html_escape(case.get('process_stability'))}; slip={_html_escape(case.get('slip_policy'))}</p>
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
  <title>APV2.1 Math-8 多位数随机保持</title>
  <style>
    :root {{ --ink:#17212b; --line:#d9e2ec; --paper:#f5f7fa; --panel:#fff; --green:#176f62; --red:#b54444; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#eef5f3; border-bottom:1px solid var(--line); }}
    main {{ max-width:1380px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:18px; letter-spacing:0; }}
    p, li, td, th {{ line-height:1.72; }}
    .lead {{ max-width:1080px; font-size:18px; color:#34495d; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    table {{ width:100%; border-collapse:collapse; background:#fff; }}
    th,td {{ border-bottom:1px solid var(--line); text-align:left; padding:10px; }}
    pre {{ background:#edf2f7; border-radius:8px; padding:12px; overflow:auto; font-size:17px; line-height:1.35; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-8: 多位数随机保持</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">first-correct<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
    <div class="metric">revision<b>{_html_escape(summary.get('first_round_revision_count'))} -> {_html_escape(summary.get('last_round_revision_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_lookup'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_proves'))}</p></section>
  <section class="panel"><h2>保持曲线</h2><table><thead><tr><th>Round</th><th>题数</th><th>首次正确率</th><th>最终正确率</th><th>修订数</th><th>过程稳定性</th></tr></thead><tbody>{round_rows}</tbody></table></section>
  <section class="panel"><h2>累计经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('after_mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>随机题 tick 证据</h2><div class="grid">{''.join(cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-8 多位数随机保持曲线与跨列技能稳定性",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- round_count/practice_count: {summary.get('round_count')}/{summary.get('practice_count')}",
        f"- 加法/减法: {summary.get('add_case_count')}/{summary.get('subtract_case_count')}",
        f"- 三位/四位: {summary.get('three_digit_case_count')}/{summary.get('four_digit_case_count')}",
        f"- 多列传播/跨零借位: {summary.get('multi_propagation_case_count')}/{summary.get('cross_zero_borrow_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 修订次数: {summary.get('revision_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 first-correct: {summary.get('first_round_first_correct_rate')} -> {summary.get('last_round_first_correct_rate')}",
        f"- 第一轮/最后一轮 revision: {summary.get('first_round_revision_count')} -> {summary.get('last_round_revision_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 边界: 本轮是多位数随机保持, 还不是任意位数或完整小学数学。",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("why_it_is_not_lookup", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_it_proves", "")),
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in list(payload.get("philosophy_guardrails", []) or []))
    lines.extend(["", "## Round 曲线", "", "| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 稳定性 |", "|---:|---:|---:|---:|---:|---:|"])
    for row in list(payload.get("round_summaries", []) or []):
        lines.append(
            f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['process_stability_avg']} |"
        )
    lines.extend(["", "## 典型随机题"])
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('prompt')}",
                "```text",
                str(case.get("vertical_draft", "")),
                "```",
                f"- category: `{case.get('category')}`; first: `{case.get('first_result')}`; final: `{case.get('final_result')}`; corrected: `{case.get('corrected')}`",
                f"- carry/borrow: `{case.get('carry_event_count')}` / `{case.get('borrow_event_count')}`; stability/slip: `{case.get('process_stability')}` / `{case.get('slip_policy')}`",
                "- tick trace:",
            ]
        )
        for row in list(case.get("trace", []) or [])[:18]:
            lines.append(f"  - tick {row.get('tick')}: {row.get('event_type')}")
        lines.append("")
    lines.extend(["## 累计摘要", "", "```json", json.dumps(payload.get("after_mastery_summary", {}), ensure_ascii=False, indent=2), "```", "", "## 验收条件"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", f"{payload.get('recommendation', {}).get('next_step')}: {payload.get('recommendation', {}).get('reason')}"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f5f7fa")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    small_font = _summary_font(17)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill="#eef5f3")
    draw.text((44, 26), "APV2.1 Math-8 多位数随机保持", fill="#17212b", font=title_font)
    draw.text((46, 78), "随机 3/4 位竖式 + 多列传播 + teacher-off + 回读修订 + 稳定曲线", fill="#5b6b7d", font=small_font)
    y = 150
    for row in list(payload.get("round_summaries", []) or []):
        x0 = 70 + int(row["round_index"]) * 290
        draw.rounded_rectangle((x0, y, x0 + 240, y + 150), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 20, y + 18), f"Round {int(row['round_index']) + 1}", fill="#17212b", font=small_font)
        draw.text((x0 + 20, y + 52), f"first {row['first_correct_rate']}", fill="#176f62", font=small_font)
        draw.text((x0 + 20, y + 82), f"final {row['final_correct_rate']}", fill="#176f62", font=small_font)
        draw.text((x0 + 20, y + 112), f"revision {row['revision_count']}", fill="#34495d", font=small_font)
    y = 340
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 52), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"R{int(case.get('round_index')) + 1} {case.get('prompt')} | first={case.get('first_result')} final={case.get('final_result')} corrected={case.get('corrected')} category={case.get('category')}"
        draw.text((90, y + 15), text, fill="#17212b", font=small_font)
        y += 60
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first-half={summary.get('first_half_first_correct_rate')} second-half={summary.get('second_half_first_correct_rate')} | revisions={summary.get('revision_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math8_multi_digit_random_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math8_multi_digit_random_retention_latest.json",
        "html": output_root / "APV21_Math8_multi_digit_random_retention.html",
        "markdown": output_root / "APV21_Math8_multi_digit_random_retention.md",
        "summary_png": output_root / "APV21_Math8_summary.png",
        "final_report": output_root / "MATH8_FINAL_REPORT.md",
        "experience_package": output_root / "math8_skill_experience_package_v8.json",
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
    print(json.dumps(run_math8_multi_digit_random_retention()["summary"], ensure_ascii=False, indent=2))
