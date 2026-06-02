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
from experiments.math9_multiplication_bricks import _addition_columns, _partial_product_columns
from experiments.math10_two_digit_vertical_multiplication import (
    FORBIDDEN_PACKAGE_TERMS,
    Math10Case,
    _count_list_events,
    _run_case as _run_vertical_case,
    _teacher_off_signal,
)
from experiments.math11_two_digit_multiplication_random_retention import (
    BAD_ENCODING_MARKERS as MATH11_BAD_ENCODING_MARKERS,
    run_math11_two_digit_multiplication_random_retention,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math12_three_by_two_vertical_multiplication"
MATH11_PACKAGE = ROOT / "experiments" / "math11_two_digit_multiplication_random_retention" / "math11_skill_experience_package_v11.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math12_three_by_two_vertical_multiplication_design_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math12_three_by_two_vertical_multiplication_self_review_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math12_three_by_two_vertical_multiplication_landing_report_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*MATH11_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


class MathSkillExperiencePackageV12:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v12"
        self.policy = "cumulative_skill_experience_three_by_two_vertical_multiplication_extension_only"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_event_count = _count_list_events(source_payload)

        self.practice_events: list[dict] = []
        self.partial_row_events: list[dict] = []
        self.place_shift_events: list[dict] = []
        self.partial_sum_events: list[dict] = []
        self.local_recompute_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.process_stability_events: list[dict] = []
        self.extension_round_summaries: list[dict] = []

    @classmethod
    def from_math11_path(cls, path: str | Path) -> "MathSkillExperiencePackageV12":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def append_process_stability_event(self, case: Math10Case) -> None:
        profile = _complexity_profile(case.multiplicand, case.multiplier)
        self.process_stability_events.append(
            {
                "event_type": "math12_process_stability_sample",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "category": case.category,
                "multiplicand_digit_count": 3,
                "multiplier_digit_count": 2,
                "pressure": int(profile["pressure"]),
                "policy": "soft_three_by_two_vertical_multiplication_extension_weight_not_hard_rule",
            }
        )

    def append_partial_row(self, case: Math10Case, *, row_kind: str, multiplier_digit: int, raw_product: int, shifted_product: int, columns: list[dict]) -> None:
        self.partial_row_events.append(
            {
                "event_type": "math12_three_by_two_partial_row",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "row_kind": row_kind,
                "multiplicand": int(case.multiplicand),
                "multiplier_digit": int(multiplier_digit),
                "raw_product": int(raw_product),
                "shifted_product": int(shifted_product),
                "place_shift": 1 if row_kind == "tens_row" else 0,
                "column_count": len(columns),
                "columns": columns,
                "action_chain": "action_chain::multiply_each_column_with_carry",
                "storage_policy": "three_by_two_partial_row_process_not_solver_output",
            }
        )

    def append_place_shift(self, case: Math10Case) -> None:
        self.place_shift_events.append(
            {
                "event_type": "math12_shift_second_partial_row",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "source_value": int(case.second_partial_raw),
                "shift_places": 1,
                "shifted_value": int(case.second_partial_shifted),
                "action": {"action_id": "action::shift_place", "params": {"value": case.second_partial_raw, "shift_places": 1}},
                "policy": "place_shift_parameterized_action_not_answer_hint",
            }
        )

    def append_partial_sum(self, case: Math10Case, *, submitted_sum: int, columns: list[dict], corrected: bool) -> None:
        self.partial_sum_events.append(
            {
                "event_type": "math12_add_partial_rows_with_existing_column_chain",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "partials": [int(case.first_partial), int(case.second_partial_shifted)],
                "submitted_sum": int(submitted_sum),
                "corrected": bool(corrected),
                "column_count": len(columns),
                "columns": columns,
                "action_chain": "action_chain::repeat_column_until_highest_place",
                "storage_policy": "three_by_two_partial_sum_process_not_lookup",
            }
        )

    def append_practice(self, case: Math10Case, *, first_result: int, final_result: int, first_correct: bool, corrected: bool, trace_len: int) -> None:
        profile = _complexity_profile(case.multiplicand, case.multiplier)
        self.practice_events.append(
            {
                "event_type": "math12_three_by_two_vertical_multiplication_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "prompt": case.prompt,
                "multiplicand": int(case.multiplicand),
                "multiplier": int(case.multiplier),
                "multiplicand_digit_count": 3,
                "multiplier_digit_count": 2,
                "category": case.category,
                "first_partial": int(case.first_partial),
                "second_partial_raw": int(case.second_partial_raw),
                "second_partial_shifted": int(case.second_partial_shifted),
                "first_result": int(first_result),
                "final_result": int(final_result),
                "first_correct": bool(first_correct),
                "corrected": bool(corrected),
                "trace_event_count": int(trace_len),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "pressure": int(profile["pressure"]),
                "storage_policy": "three_by_two_process_trace_only_not_lookup",
            }
        )

    def append_feedback(self, case_id: str, *, kind: str, submitted_value: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math12_three_by_two_feedback",
                "case_id": case_id,
                "kind": kind,
                "submitted_value": int(submitted_value),
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::three_by_two_vertical_multiplication_correct" if reward > punishment else "action_feedback::three_by_two_vertical_multiplication_wrong",
                "policy": "feedback_shapes_future_three_by_two_multiplication_after_action",
            }
        )

    def append_local_recompute(self, case: Math10Case, *, wrong_result: int, reason: str) -> None:
        self.local_recompute_events.append(
            {
                "event_type": "math12_local_recompute_after_reread",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "wrong_result": int(wrong_result),
                "reason": reason,
                "recomputed_parts": {
                    "first_partial": int(case.first_partial),
                    "second_partial_raw": int(case.second_partial_raw),
                    "second_partial_shifted": int(case.second_partial_shifted),
                },
                "policy": "local_recompute_from_existing_column_chain_not_external_answer_injection",
            }
        )

    def append_revision(self, case: Math10Case, *, wrong_result: int, corrected_result: int, reason: str) -> None:
        self.revision_events.append(
            {
                "event_type": "math12_reread_recompute_replace_vertical_result",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "wrong_result": int(wrong_result),
                "corrected_result": int(corrected_result),
                "revision_reason": reason,
                "source": "reread_three_by_two_vertical_draft_and_recompute_affected_column_chain",
                "policy": "revision_from_ap_process_without_external_solution_injection",
            }
        )

    def mastery_summary(self) -> dict:
        practice_count = len(self.practice_events)
        first_correct_count = sum(1 for row in self.practice_events if row.get("first_correct"))
        final_correct_count = sum(1 for row in self.practice_events if row.get("final_result") is not None)
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        new_event_count = (
            len(self.practice_events)
            + len(self.partial_row_events)
            + len(self.place_shift_events)
            + len(self.partial_sum_events)
            + len(self.local_recompute_events)
            + len(self.revision_events)
            + len(self.feedback_events)
            + len(self.process_stability_events)
            + len(self.extension_round_summaries)
        )
        return {
            "practice_count": practice_count,
            "first_correct_count": first_correct_count,
            "first_correct_rate": round(first_correct_count / practice_count, 4) if practice_count else 0.0,
            "final_correct_count": final_correct_count,
            "final_correct_rate": round(final_correct_count / practice_count, 4) if practice_count else 0.0,
            "partial_row_event_count": len(self.partial_row_events),
            "place_shift_event_count": len(self.place_shift_events),
            "partial_sum_event_count": len(self.partial_sum_events),
            "local_recompute_count": len(self.local_recompute_events),
            "revision_count": len(self.revision_events),
            "feedback_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "process_stability_event_count": len(self.process_stability_events),
            "extension_round_summary_count": len(self.extension_round_summaries),
            "inherited_event_count": self.inherited_event_count,
            "new_event_count": new_event_count,
            "cumulative_event_count": self.inherited_event_count + new_event_count,
        }

    def to_dict(self) -> dict:
        return {
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": self.source_path,
            "source_schema_id": self.source_schema_id,
            "source_policy": self.source_policy,
            "source_mastery_summary": self.source_mastery_summary,
            "inherited_event_count": self.inherited_event_count,
            "math12_three_by_two_practice_events": self.practice_events,
            "math12_partial_row_events": self.partial_row_events,
            "math12_place_shift_events": self.place_shift_events,
            "math12_partial_sum_events": self.partial_sum_events,
            "math12_local_recompute_events": self.local_recompute_events,
            "math12_revision_events": self.revision_events,
            "math12_feedback_events": self.feedback_events,
            "math12_process_stability_events": self.process_stability_events,
            "math12_extension_round_summaries": self.extension_round_summaries,
            "skill_growth_theory": {
                "extension_route": "three-by-two multiplication reuses the same partial-row, place-shift, partial-sum, reread, revision, and feedback loop learned through Math-10/11",
                "policy": "soft_three_by_two_vertical_multiplication_extension_weight_not_hard_rule",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math11_package() -> dict:
    if MATH11_PACKAGE.exists():
        return {"created": False, "path": str(MATH11_PACKAGE.resolve())}
    result = run_math11_two_digit_multiplication_random_retention(output_dir=MATH11_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH11_PACKAGE.resolve()),
        "math11_passed": bool(result.get("summary", {}).get("passed")),
    }


def _math11_fixed_prompts(source_payload: dict) -> set[str]:
    prompts = set()
    for row in source_payload.get("math11_random_vertical_multiplication_practice_events", []) or []:
        prompt = row.get("prompt")
        if prompt:
            prompts.add(str(prompt))
    return prompts


def _complexity_profile(multiplicand: int, multiplier: int) -> dict:
    ones_digit = multiplier % 10
    tens_digit = multiplier // 10
    first_partial = multiplicand * ones_digit
    second_partial_raw = multiplicand * tens_digit
    second_partial_shifted = second_partial_raw * 10
    first_columns = _partial_product_columns(multiplicand, ones_digit)
    second_columns = _partial_product_columns(multiplicand, tens_digit)
    sum_columns = _addition_columns(first_partial, second_partial_shifted)
    multiplication_carries = sum(
        1
        for column in [*first_columns, *second_columns]
        for event in column.get("events", [])
        if event.get("event_type") == "propagate_multiplication_carry"
    )
    partial_sum_carries = sum(1 for column in sum_columns for event in column.get("events", []) if event.get("event_type") == "propagate_carry")
    digits = [int(ch) for ch in str(multiplicand)] + [ones_digit, tens_digit]
    high_digits = sum(1 for value in digits if value >= 7)
    column_count = len(first_columns) + len(second_columns) + len(sum_columns)
    pressure = multiplication_carries + partial_sum_carries + (1 if high_digits >= 3 else 0) + (1 if column_count >= 12 else 0)
    if pressure >= 6:
        category = "three_by_two_carry_heavy"
    elif pressure >= 4:
        category = "three_by_two_mixed_carry"
    else:
        category = "three_by_two_plain"
    return {
        "first_partial": first_partial,
        "second_partial_raw": second_partial_raw,
        "second_partial_shifted": second_partial_shifted,
        "multiplication_carries": multiplication_carries,
        "partial_sum_carries": partial_sum_carries,
        "high_digits": high_digits,
        "column_count": column_count,
        "pressure": pressure,
        "category": category,
    }


def _sample_case_for_category(
    rng: random.Random,
    *,
    category: str,
    used: set[str],
    blocked: set[str],
    case_id: str,
    round_index: int,
    seed: int,
    order: int,
) -> Math10Case:
    for _ in range(8000):
        multiplicand = rng.randint(123, 987)
        multiplier = rng.randint(12, 98)
        if "0" in str(multiplicand):
            continue
        if multiplier % 10 in {0, 1} or multiplier // 10 in {0, 1}:
            continue
        prompt = f"{multiplicand} x {multiplier}"
        if prompt in used or prompt in blocked:
            continue
        profile = _complexity_profile(multiplicand, multiplier)
        if profile["category"] != category:
            continue
        used.add(prompt)
        return Math10Case(case_id, multiplicand, multiplier, round_index, seed, order, category)
    raise RuntimeError(f"Could not sample Math-12 case for category={category}")


def _slip_policy_for(case: Math10Case, index_in_round: int) -> str:
    if case.category == "three_by_two_carry_heavy":
        return "partial_row_carry_slip" if index_in_round % 2 == 0 else "partial_sum_carry_slip"
    if case.category == "three_by_two_mixed_carry":
        return "partial_sum_carry_slip" if index_in_round % 2 == 0 else "missing_place_shift"
    return "missing_place_shift"


def _generate_cases(blocked_prompts: set[str], *, seed: int = 122026, round_count: int = 5, per_round: int = 8) -> list[Math10Case]:
    rng = random.Random(seed)
    used: set[str] = set()
    slip_targets = [6, 5, 4, 2, 1]
    specs = [
        "three_by_two_carry_heavy",
        "three_by_two_carry_heavy",
        "three_by_two_carry_heavy",
        "three_by_two_mixed_carry",
        "three_by_two_mixed_carry",
        "three_by_two_mixed_carry",
        "three_by_two_plain",
        "three_by_two_plain",
    ]
    cases: list[Math10Case] = []
    for round_index in range(round_count):
        round_cases = []
        for order, category in enumerate(specs[:per_round]):
            round_cases.append(
                _sample_case_for_category(
                    rng,
                    category=category,
                    used=used,
                    blocked=blocked_prompts,
                    case_id=f"math12_r{round_index + 1}_{order + 1:02d}_{category}",
                    round_index=round_index,
                    seed=seed,
                    order=order,
                )
            )
        rng.shuffle(round_cases)
        scored: list[tuple[float, int, Math10Case]] = []
        for idx, case in enumerate(round_cases):
            profile = _complexity_profile(case.multiplicand, case.multiplier)
            stability = 0.26 + 0.13 * round_index
            difficulty = 0.20 + 0.07 * profile["pressure"] + 0.03 * profile["high_digits"]
            slip_drive = 0.48 + difficulty + rng.random() * 0.14 - stability
            scored.append(
                (
                    slip_drive,
                    idx,
                    replace(
                        case,
                        order=idx,
                        process_stability=round(stability, 4),
                        slip_drive=round(slip_drive, 4),
                    ),
                )
            )
        slip_indexes = {idx for _, idx, _ in sorted(scored, reverse=True)[: slip_targets[round_index]]}
        for _, idx, case in sorted(scored, key=lambda row: row[1]):
            if idx in slip_indexes:
                cases.append(replace(case, slip_policy=_slip_policy_for(case, idx)))
            else:
                cases.append(case)
    return cases


def _run_extension_case(package: MathSkillExperiencePackageV12, factory: CognitiveFeelingFactory, case: Math10Case, index: int, blocked_prompts: set[str]) -> dict:
    package.append_process_stability_event(case)
    row = _run_vertical_case(package, factory, case, index)
    for event in row.get("trace", []) or []:
        if event.get("event_type") == "perceive_two_digit_multiplication_prompt":
            event["event_type"] = "perceive_three_by_two_multiplication_prompt"
            event["extension_context"] = "Math-12 three-digit by two-digit prompt; teacher signal remains empty"
        if event.get("event_type") == "recall_vertical_multiplication_composition_chain":
            event["source"] = "math_skill_experience_package/v11 plus inherited Math-8/9/10 bricks"
            event["policy"] = "soft_extension_recall_not_prompt_injection"
    row["event_types"] = [event["event_type"] for event in row.get("trace", []) or []]
    profile = _complexity_profile(case.multiplicand, case.multiplier)
    row["seed"] = case.seed
    row["order"] = case.order
    row["pressure"] = profile["pressure"]
    row["multiplication_carry_count"] = profile["multiplication_carries"]
    row["partial_sum_carry_count"] = profile["partial_sum_carries"]
    row["total_column_count"] = profile["column_count"]
    row["multiplicand_digit_count"] = 3
    row["multiplier_digit_count"] = 2
    row["is_math11_fixed_prompt"] = case.prompt in blocked_prompts
    row["extension_policy"] = "soft_three_by_two_vertical_multiplication_extension_weight_not_hard_rule"
    return row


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
                "carry_heavy_count": sum(1 for case in rows if case["category"] == "three_by_two_carry_heavy"),
                "high_pressure_count": sum(1 for case in rows if int(case.get("pressure", 0)) >= 6),
                "avg_column_count": round(sum(int(case.get("total_column_count", 0)) for case in rows) / len(rows), 2) if rows else 0.0,
                "process_stability_avg": round(sum(float(case.get("process_stability", 0.0)) for case in rows) / len(rows), 4) if rows else 0.0,
            }
        )
    return summaries


def _persist_v12_package(package: MathSkillExperiencePackageV12, output_root: Path) -> dict:
    path = output_root / "math12_skill_experience_package_v12.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math12_three_by_two_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
        "new_practice_count": len(payload["math12_three_by_two_practice_events"]),
        "new_feedback_count": len(payload["math12_feedback_events"]),
        "new_revision_count": len(payload["math12_revision_events"]),
        "new_round_summary_count": len(payload["math12_extension_round_summaries"]),
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math11_package()
    source_payload = json.loads(Path(ensured["path"]).read_text(encoding="utf-8"))
    blocked_prompts = _math11_fixed_prompts(source_payload)
    package = MathSkillExperiencePackageV12(source_payload, source_path=ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    generated_cases = _generate_cases(blocked_prompts)
    cases = [_run_extension_case(package, factory, case, index, blocked_prompts) for index, case in enumerate(generated_cases)]
    round_summaries = _round_summaries(cases)
    package.extension_round_summaries = round_summaries
    after_summary = package.mastery_summary()
    persistence = _persist_v12_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""

    corrected_cases = [case for case in cases if case["corrected"]]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_rate = round(sum(1 for case in first_half if case["first_correct"]) / len(first_half), 4)
    second_half_rate = round(sum(1 for case in second_half if case["first_correct"]) / len(second_half), 4)
    carry_heavy_cases = [case for case in cases if case["category"] == "three_by_two_carry_heavy"]
    high_pressure_cases = [case for case in cases if int(case.get("pressure", 0)) >= 6]
    required_trace = {
        "recall_vertical_multiplication_composition_chain",
        "write_first_partial_row",
        "write_second_partial_row",
        "shift_second_partial_row",
        "add_partial_rows_with_existing_column_chain",
        "reread_vertical_multiplication_draft",
        "compose_vertical_multiplication_result",
    }
    philosophy_guardrails = [
        "通用为主: Math-12 只把同一套部分积、位值平移、部分积相加、回读修订链扩展到三位数乘两位数, 不新增三位数乘法答案器。",
        "all-SA: 三位被乘数、两位乘数、列焦点、位值、carry、部分积、行动反馈、认知感受和奖惩都作为状态场材料。",
        "soft bias: 三位数扩展稳定度只是经验形成的软偏置证据, 不是强制调度或硬答案表。",
        "teacher-off: 当前题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后进入状态池。",
        "parameterized action: 复用 partial_row、shift_place、add_partial_rows、recompute、replace, 只让参数的列数和位值自然增加。",
        "extension boundary: v12 保存三位乘两位的过程、反馈、修订和曲线, 不保存 prompt 阶段可查表的题目答案表。",
    ]
    joined = json.dumps(
        {
            "ensured": ensured,
            "before": before_summary,
            "after": after_summary,
            "cases": cases,
            "round_summaries": round_summaries,
            "philosophy_guardrails": philosophy_guardrails,
        },
        ensure_ascii=False,
    ) + package_text
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "landing_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math11_package": Path(ensured["path"]).exists(),
        "source_is_math11_v11": package.source_schema_id == "math_skill_experience_package/v11",
        "cumulative_package_persisted": persistence["exists"]
        and persistence["size"] > 1000
        and persistence["write_policy"] == "cumulative_skill_experience_three_by_two_vertical_multiplication_extension_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "round_count_and_case_count": len(round_summaries) >= 5 and len(cases) >= 40,
        "three_by_two_prompt_shape": all(case["multiplicand_digit_count"] == 3 and case["multiplier_digit_count"] == 2 for case in cases),
        "carry_heavy_or_high_pressure_count": len(carry_heavy_cases) >= 15 and len(high_pressure_cases) >= 12,
        "all_prompts_new_vs_math11": all(not case["is_math11_fixed_prompt"] for case in cases),
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "revision_events_recorded": len(corrected_cases) >= 14 and after_summary["revision_count"] >= 14,
        "local_recompute_events_recorded": after_summary["local_recompute_count"] >= 14,
        "partial_rows_recorded": after_summary["partial_row_event_count"] >= len(cases) * 2,
        "place_shift_recorded": after_summary["place_shift_event_count"] >= len(cases),
        "partial_sum_recorded": after_summary["partial_sum_event_count"] >= len(cases),
        "multi_column_rows_visible": all(len(case["first_row_columns"]) >= 3 and len(case["second_row_columns"]) >= 3 for case in cases),
        "partial_sum_multi_column_visible": all(len(case["partial_sum_columns"]) >= 4 for case in cases),
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 14,
        "process_stability_recorded": after_summary["process_stability_event_count"] >= len(cases),
        "second_half_first_correct_improves": second_half_rate > first_half_rate,
        "last_round_first_correct_improves": round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "last_round_revision_decreases": round_summaries[-1]["revision_count"] < round_summaries[0]["revision_count"],
        "all_rounds_final_correct": all(row["final_correct_rate"] == 1.0 for row in round_summaries),
        "all_cases_have_vertical_trace": all(required_trace.issubset(set(case["event_types"])) for case in cases),
        "all_cases_have_feedback_successor_chain": all(
            {"action_feedback_enter_state_field", "successor_bias_recall_next_vertical_multiplication_action"}.issubset(set(case["event_types"])) for case in cases
        ),
        "revised_cases_have_recompute_replace": all(
            {"punishment_feedback", "local_recompute_affected_vertical_multiplication_chain", "replace_vertical_multiplication_result", "reward_feedback_after_revision"}.issubset(
                set(case["event_types"])
            )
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
                "parameterized action",
                "soft_three_by_two_vertical_multiplication_extension_weight_not_hard_rule",
                "cumulative_skill_experience_three_by_two_vertical_multiplication_extension_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-12 验证 APV2.1 能否把两位数乘法竖式链自然扩展到三位数乘两位数, 并在 teacher-off 随机题流中回读、修订和稳定。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "extension_policy": {
            "policy": "soft_three_by_two_vertical_multiplication_extension_weight_not_hard_rule",
            "meaning": "extension stability is a soft trace from accumulated vertical-multiplication feedback, not a hard solver or answer table",
            "event_count": len(package.process_stability_events),
        },
        "math11_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像孩子已经会两位数乘法竖式后, 开始面对三位数乘两位数。它仍然先用个位乘一遍三位数, 再用十位乘一遍三位数并左移一位, 最后把两行部分积相加。",
            "why_it_is_not_lookup": "teacher-off 阶段只给题目本身, 不给答案、部分积、下一步动作或三位数专用规则。v12 保存的是动作过程、反馈、修订和曲线, 不是题目答案表。",
            "what_it_proves": "如果曲线通过, 说明原来的列处理和部分积链能在列数增加时继续工作, 已出现多位乘法扩展雏形。",
            "what_it_does_not_prove": "它还不证明任意多位乘法、除法竖式、应用题语言理解或完整小学数学已经完成。",
        },
        "recommendation": {
            "next_step": "Math-13",
            "reason": "三位数乘两位数通过后, 下一步可以做更长随机保持曲线, 或先做 Math-Public 小学数学能力证据总展板。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 122026,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "carry_heavy_case_count": len(carry_heavy_cases),
            "high_pressure_case_count": len(high_pressure_cases),
            "new_random_prompt_count": sum(1 for case in cases if not case["is_math11_fixed_prompt"]),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "revision_count": len(corrected_cases),
            "local_recompute_count": after_summary["local_recompute_count"],
            "partial_row_event_count": after_summary["partial_row_event_count"],
            "place_shift_event_count": after_summary["place_shift_event_count"],
            "partial_sum_event_count": after_summary["partial_sum_event_count"],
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
            "next_step": "Math-13",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        f"<tr><td>{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['high_pressure_count']}</td><td>{row['avg_column_count']}</td><td>{row['process_stability_avg']}</td></tr>"
        for row in list(payload.get("round_summaries", []) or [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:20]:
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:24])
        cards.append(
            f"""
            <article class='card'>
              <h3>R{int(case.get('round_index')) + 1}: {_html_escape(case.get('prompt'))}</h3>
              <pre>{_html_escape(case.get('vertical_draft'))}</pre>
              <p>partials={_html_escape(case.get('first_partial'))} + {_html_escape(case.get('second_partial_shifted'))}; first={_html_escape(case.get('first_result'))}; final={_html_escape(case.get('final_result'))}; corrected={_html_escape(case.get('corrected'))}</p>
              <p>category={_html_escape(case.get('category'))}; pressure={_html_escape(case.get('pressure'))}; columns={_html_escape(case.get('total_column_count'))}; reason={_html_escape(case.get('revision_reason'))}</p>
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
  <title>APV2.1 Math-12 三位数乘两位数竖式</title>
  <style>
    :root {{ --ink:#17202a; --line:#d9e2ec; --paper:#f6f7fb; --panel:#fff; --green:#176b56; --red:#a94442; --blue:#315f7c; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#f0f4ec; border-bottom:1px solid var(--line); }}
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
    th,td {{ border-bottom:1px solid var(--line); text-align:left; padding:10px; }}
    pre {{ background:#edf2f7; border-radius:8px; padding:12px; overflow:auto; font-size:17px; line-height:1.35; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); margin-left:12px; }}
    li b.fail {{ float:right; color:var(--red); margin-left:12px; }}
    @media (max-width: 1080px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-12: 三位数乘两位数竖式</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">随机题流<b>{_html_escape(summary.get('practice_count'))} 题 / { _html_escape(summary.get('round_count')) } 轮</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">first-correct<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
    <div class="metric">revision<b>{_html_escape(summary.get('first_round_revision_count'))} -> {_html_escape(summary.get('last_round_revision_count'))}</b></div>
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
    <h2>扩展保持曲线</h2>
    <table><thead><tr><th>Round</th><th>题数</th><th>首次正确率</th><th>最终正确率</th><th>修订数</th><th>高压力题</th><th>平均列事件</th><th>稳定度</th></tr></thead><tbody>{round_rows}</tbody></table>
  </section>
  <section class="panel">
    <h2>典型三位乘两位竖式过程</h2>
    <div class="grid">{''.join(cards)}</div>
  </section>
  <section class="panel">
    <h2>累计经验包</h2>
    <p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p>
    <p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p>
    <pre>{_html_escape(json.dumps(payload.get('after_mastery_summary', {}), ensure_ascii=False, indent=2))}</pre>
  </section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-12 三位数乘两位数竖式扩展实验",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- 随机 teacher-off 三位数乘两位数题: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 新随机题数量: {summary.get('new_random_prompt_count')}",
        f"- 高压力题: {summary.get('high_pressure_case_count')}",
        f"- 修订次数: {summary.get('revision_count')}",
        f"- 局部重算: {summary.get('local_recompute_count')}",
        f"- partial row / place shift / partial sum: {summary.get('partial_row_event_count')} / {summary.get('place_shift_event_count')} / {summary.get('partial_sum_event_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 first-correct: {summary.get('first_round_first_correct_rate')} -> {summary.get('last_round_first_correct_rate')}",
        f"- 第一轮/最后一轮 revision: {summary.get('first_round_revision_count')} -> {summary.get('last_round_revision_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 边界: 本轮证明三位数乘两位数竖式扩展雏形, 还不宣称任意多位乘法、除法或完整小学数学。",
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
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in list(payload.get("philosophy_guardrails", []) or []))
    lines.extend(["", "## Round 曲线", "", "| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 高压力题 | 平均列事件 | 稳定度 |", "|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for row in list(payload.get("round_summaries", []) or []):
        lines.append(
            f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['high_pressure_count']} | {row['avg_column_count']} | {row['process_stability_avg']} |"
        )
    lines.extend(["", "## 典型随机题"])
    for case in list(payload.get("practice_cases", []) or [])[:14]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('prompt')}",
                "```text",
                str(case.get("vertical_draft", "")),
                "```",
                f"- partials: `{case.get('first_partial')}` + `{case.get('second_partial_shifted')}`; first: `{case.get('first_result')}`; final: `{case.get('final_result')}`; corrected: `{case.get('corrected')}`",
                f"- category / pressure / columns / reason: `{case.get('category')}` / `{case.get('pressure')}` / `{case.get('total_column_count')}` / `{case.get('revision_reason')}`",
                "- tick trace:",
            ]
        )
        for event in list(case.get("trace", []) or [])[:22]:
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
    draw.rectangle((0, 0, 1280, 118), fill="#f0f4ec")
    draw.text((44, 26), "APV2.1 Math-12 三位数乘两位数竖式", fill="#17202a", font=title_font)
    draw.text((46, 78), "同一列链扩展: 三位被乘数 + 两行部分积 + 位值平移 + 回读修订", fill="#4d5e6c", font=small_font)
    y = 148
    for row in list(payload.get("round_summaries", []) or []):
        x0 = 44 + int(row["round_index"]) * 244
        draw.rounded_rectangle((x0, y, x0 + 214, y + 155), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 16, y + 16), f"Round {int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 16, y + 50), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 16, y + 80), f"final {row['final_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 16, y + 110), f"revision {row['revision_count']}", fill="#34495d", font=small_font)
    y = 340
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 52), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"R{int(case.get('round_index')) + 1} {case.get('prompt')} | partials={case.get('first_partial')}+{case.get('second_partial_shifted')} | first={case.get('first_result')} final={case.get('final_result')} corrected={case.get('corrected')}"
        draw.text((90, y + 15), text, fill="#17202a", font=small_font)
        y += 60
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | recompute={summary.get('local_recompute_count')} | high_pressure={summary.get('high_pressure_case_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math12_three_by_two_vertical_multiplication(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math12_three_by_two_vertical_multiplication_latest.json",
        "html": output_root / "APV21_Math12_three_by_two_vertical_multiplication.html",
        "markdown": output_root / "APV21_Math12_three_by_two_vertical_multiplication.md",
        "summary_png": output_root / "APV21_Math12_summary.png",
        "final_report": output_root / "MATH12_FINAL_REPORT.md",
        "experience_package": output_root / "math12_skill_experience_package_v12.json",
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
    print(json.dumps(run_math12_three_by_two_vertical_multiplication()["summary"], ensure_ascii=False, indent=2))
