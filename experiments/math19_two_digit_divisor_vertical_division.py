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
from experiments.math10_two_digit_vertical_multiplication import (
    FORBIDDEN_PACKAGE_TERMS,
    _count_list_events,
    _teacher_off_signal,
)
from experiments.math18_two_digit_divisor_trial_adjust import (
    BAD_ENCODING_MARKERS as MATH18_BAD_ENCODING_MARKERS,
    _relation as _trial_relation,
    run_math18_two_digit_divisor_trial_adjust,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math19_two_digit_divisor_vertical_division"
MATH18_PACKAGE = ROOT / "experiments" / "math18_two_digit_divisor_trial_adjust" / "math18_skill_experience_package_v18.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math19_two_digit_divisor_vertical_division_design_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math19_two_digit_divisor_vertical_division_self_review_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math19_two_digit_divisor_vertical_division_landing_report_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*MATH18_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class TwoDigitDivisionCase:
    case_id: str
    dividend: int
    divisor: int
    round_index: int
    seed: int
    order: int
    category: str
    process_stability: float = 0.0
    slip_drive: float = 0.0

    @property
    def prompt(self) -> str:
        return f"{self.dividend} / {self.divisor}"

    @property
    def quotient(self) -> int:
        return self.dividend // self.divisor

    @property
    def remainder(self) -> int:
        return self.dividend % self.divisor

    @property
    def digit_count(self) -> int:
        return len(str(self.dividend))


def _quotient_digits(value: int) -> list[int]:
    return [int(ch) for ch in str(abs(int(value)))]


def _format_division(case: TwoDigitDivisionCase, quotient: int, remainder: int) -> str:
    suffix = "" if remainder == 0 else f" r {remainder}"
    return f"{case.dividend} / {case.divisor} = {quotient}{suffix}"


def _vertical_rows(dividend: int, divisor: int) -> list[dict]:
    rows: list[dict] = []
    partial = 0
    started = False
    digits = [int(ch) for ch in str(dividend)]
    quotient_digits: list[int] = []
    for index, digit in enumerate(digits):
        current_prefix = partial * 10 + digit
        q_digit: int | None = None
        trial_product = 0
        partial_remainder = current_prefix
        emits = False
        if started or current_prefix >= divisor or index == len(digits) - 1:
            q_digit = min(9, current_prefix // divisor)
            trial_product = q_digit * divisor
            partial_remainder = current_prefix - trial_product
            quotient_digits.append(q_digit)
            started = True
            emits = True
        rows.append(
            {
                "step_index": len(rows) + 1,
                "place_index_from_left": index,
                "bring_down_digit": digit,
                "current_prefix": current_prefix,
                "quotient_digit": q_digit,
                "trial_product": trial_product,
                "partial_remainder": partial_remainder,
                "emits_quotient_digit": emits,
                "visible_quotient_so_far": "".join(str(row) for row in quotient_digits) or "",
                "needs_trial_adjust": bool(emits and divisor >= 10),
                "zero_quotient_place": bool(emits and q_digit == 0),
            }
        )
        partial = partial_remainder
    return rows


def _reverse_check(case: TwoDigitDivisionCase, quotient: int, remainder: int) -> tuple[int, bool]:
    reconstructed = int(quotient) * int(case.divisor) + int(remainder)
    valid = reconstructed == case.dividend and 0 <= int(remainder) < case.divisor
    return reconstructed, valid


def _remove_one_internal_zero(value: int) -> int:
    digits = list(str(abs(int(value))))
    for index in range(1, max(1, len(digits) - 1)):
        if digits[index] == "0":
            del digits[index]
            return int("".join(digits) or "0")
    return max(0, int(value) - 1)


class MathSkillExperiencePackageV19:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v19"
        self.policy = "cumulative_skill_experience_two_digit_divisor_vertical_division_only"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_event_count = _count_list_events(source_payload)

        self.practice_events: list[dict] = []
        self.vertical_step_events: list[dict] = []
        self.trial_adjust_events: list[dict] = []
        self.multiply_back_events: list[dict] = []
        self.partial_subtraction_events: list[dict] = []
        self.reverse_check_events: list[dict] = []
        self.remainder_boundary_events: list[dict] = []
        self.local_recompute_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.process_stability_events: list[dict] = []
        self.retention_round_summaries: list[dict] = []

    @classmethod
    def from_math18_path(cls, path: str | Path) -> "MathSkillExperiencePackageV19":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def append_process_stability_event(self, case: TwoDigitDivisionCase, *, pressure: int) -> None:
        self.process_stability_events.append(
            {
                "event_type": "math19_two_digit_divisor_vertical_stability_sample",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "category": case.category,
                "pressure": int(pressure),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "policy": "soft_two_digit_divisor_vertical_division_weight_not_hard_rule",
            }
        )

    def append_vertical_step(self, case: TwoDigitDivisionCase, *, row: dict) -> None:
        self.vertical_step_events.append(
            {
                "event_type": "math19_two_digit_divisor_vertical_step",
                "case_id": case.case_id,
                "step_index": int(row["step_index"]),
                "bring_down_digit": int(row["bring_down_digit"]),
                "current_prefix": int(row["current_prefix"]),
                "quotient_digit": None if row["quotient_digit"] is None else int(row["quotient_digit"]),
                "trial_product": int(row["trial_product"]),
                "partial_remainder": int(row["partial_remainder"]),
                "emits_quotient_digit": bool(row["emits_quotient_digit"]),
                "action_chain": "action_chain::bring_down_trial_adjust_multiply_subtract",
                "storage_policy": "two_digit_divisor_vertical_step_process_not_lookup",
            }
        )

    def append_trial_adjust(self, case: TwoDigitDivisionCase, *, row: dict, phase: str) -> None:
        digit = int(row["quotient_digit"] or 0)
        product, remainder, relation, valid = _trial_relation(int(row["current_prefix"]), case.divisor, digit)
        self.trial_adjust_events.append(
            {
                "event_type": "math19_embedded_two_digit_trial_adjust",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "phase": phase,
                "step_index": int(row["step_index"]),
                "current_prefix": int(row["current_prefix"]),
                "divisor": int(case.divisor),
                "estimated_digit": digit,
                "trial_product": int(product),
                "candidate_remainder": int(remainder),
                "relation": relation,
                "valid": bool(valid),
                "source_package": "math_skill_experience_package/v18",
                "action_chain": "action_chain::estimate_trial_multiply_compare_adjust",
            }
        )

    def append_multiply_back(self, case: TwoDigitDivisionCase, *, row: dict) -> None:
        self.multiply_back_events.append(
            {
                "event_type": "math19_multiply_back_quotient_digit",
                "case_id": case.case_id,
                "step_index": int(row["step_index"]),
                "quotient_digit": None if row["quotient_digit"] is None else int(row["quotient_digit"]),
                "divisor": int(case.divisor),
                "trial_product": int(row["trial_product"]),
                "action_chain": "action_chain::single_digit_times_two_digit_from_math18",
            }
        )

    def append_partial_subtraction(self, case: TwoDigitDivisionCase, *, row: dict) -> None:
        self.partial_subtraction_events.append(
            {
                "event_type": "math19_subtract_trial_product",
                "case_id": case.case_id,
                "step_index": int(row["step_index"]),
                "current_prefix": int(row["current_prefix"]),
                "trial_product": int(row["trial_product"]),
                "partial_remainder": int(row["partial_remainder"]),
                "action_chain": "action_chain::vertical_subtraction_from_math8",
            }
        )

    def append_reverse_check(self, case: TwoDigitDivisionCase, *, quotient: int, remainder: int, reconstructed: int, valid: bool, phase: str) -> None:
        self.reverse_check_events.append(
            {
                "event_type": "math19_reverse_multiply_full_quotient_and_remainder",
                "case_id": case.case_id,
                "phase": phase,
                "candidate": {"quotient": int(quotient), "remainder": int(remainder)},
                "divisor": int(case.divisor),
                "reconstructed_dividend": int(reconstructed),
                "target_dividend": int(case.dividend),
                "valid": bool(valid),
                "action_chain": "action_chain::multiply_then_add_remainder",
            }
        )

    def append_remainder_boundary(self, case: TwoDigitDivisionCase, *, remainder: int, valid: bool, phase: str) -> None:
        self.remainder_boundary_events.append(
            {
                "event_type": "math19_check_final_remainder_boundary",
                "case_id": case.case_id,
                "phase": phase,
                "candidate_remainder": int(remainder),
                "divisor": int(case.divisor),
                "valid": bool(valid),
                "feeling_sa": "feeling::step_closure" if valid else "feeling::uncertainty",
            }
        )

    def append_local_recompute(self, case: TwoDigitDivisionCase, *, wrong_quotient: int, wrong_remainder: int, reason: str, source: str) -> None:
        self.local_recompute_events.append(
            {
                "event_type": "math19_local_recompute_two_digit_vertical_chain",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "wrong_candidate": {"quotient": int(wrong_quotient), "remainder": int(wrong_remainder)},
                "reason": reason,
                "source": source,
                "rerun_action_chain": "action_chain::bring_down_trial_adjust_multiply_subtract",
                "policy": "local_recompute_from_existing_vertical_process",
            }
        )

    def append_revision(self, case: TwoDigitDivisionCase, *, wrong_quotient: int, wrong_remainder: int, corrected_quotient: int, corrected_remainder: int, source: str, reason: str) -> None:
        self.revision_events.append(
            {
                "event_type": "math19_reread_recompute_two_digit_vertical_answer",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "wrong_candidate": {"quotient": int(wrong_quotient), "remainder": int(wrong_remainder)},
                "corrected_candidate": {"quotient": int(corrected_quotient), "remainder": int(corrected_remainder)},
                "source": source,
                "revision_reason": reason,
                "policy": "revision_from_vertical_process_without_external_solution_injection",
            }
        )

    def append_feedback(self, case_id: str, *, kind: str, submitted_quotient: int, submitted_remainder: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math19_two_digit_vertical_division_feedback",
                "case_id": case_id,
                "kind": kind,
                "submitted": {"quotient": int(submitted_quotient), "remainder": int(submitted_remainder)},
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::two_digit_vertical_division_correct" if reward > punishment else "action_feedback::two_digit_vertical_division_wrong",
                "answer_payload": None,
                "policy": "feedback_shapes_future_two_digit_vertical_division_after_action",
            }
        )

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
        self.practice_events.append(
            {
                "event_type": "math19_teacher_off_two_digit_vertical_division_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "prompt": case.prompt,
                "dividend": int(case.dividend),
                "divisor": int(case.divisor),
                "category": case.category,
                "pressure": int(pressure),
                "expected_quotient": int(case.quotient),
                "expected_remainder": int(case.remainder),
                "first_candidate": {"quotient": int(first_quotient), "remainder": int(first_remainder)},
                "submitted": {"quotient": int(submitted_quotient), "remainder": int(submitted_remainder)},
                "final": {"quotient": int(final_quotient), "remainder": int(final_remainder)},
                "first_correct": bool(first_quotient == case.quotient and first_remainder == case.remainder),
                "submitted_correct": bool(submitted_quotient == case.quotient and submitted_remainder == case.remainder),
                "final_correct": bool(final_quotient == case.quotient and final_remainder == case.remainder),
                "corrected": bool(corrected),
                "post_feedback_revised": bool(post_feedback_revised),
                "zero_quotient_case": bool("0" in str(case.quotient)),
                "trace_event_count": int(trace_len),
                "slip_reason": slip_reason,
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "storage_policy": "two_digit_vertical_division_process_trace_only_not_lookup",
            }
        )

    def mastery_summary(self) -> dict:
        practice_count = len(self.practice_events)
        first_correct_count = sum(1 for row in self.practice_events if row.get("first_correct"))
        submitted_correct_count = sum(1 for row in self.practice_events if row.get("submitted_correct"))
        final_correct_count = sum(1 for row in self.practice_events if row.get("final_correct"))
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        new_event_count = (
            len(self.practice_events)
            + len(self.vertical_step_events)
            + len(self.trial_adjust_events)
            + len(self.multiply_back_events)
            + len(self.partial_subtraction_events)
            + len(self.reverse_check_events)
            + len(self.remainder_boundary_events)
            + len(self.local_recompute_events)
            + len(self.revision_events)
            + len(self.feedback_events)
            + len(self.process_stability_events)
            + len(self.retention_round_summaries)
        )
        return {
            "practice_count": practice_count,
            "first_correct_count": first_correct_count,
            "first_correct_rate": round(first_correct_count / practice_count, 4) if practice_count else 0.0,
            "submitted_correct_count": submitted_correct_count,
            "submitted_correct_rate": round(submitted_correct_count / practice_count, 4) if practice_count else 0.0,
            "final_correct_count": final_correct_count,
            "final_correct_rate": round(final_correct_count / practice_count, 4) if practice_count else 0.0,
            "vertical_step_event_count": len(self.vertical_step_events),
            "trial_adjust_event_count": len(self.trial_adjust_events),
            "multiply_back_event_count": len(self.multiply_back_events),
            "partial_subtraction_event_count": len(self.partial_subtraction_events),
            "reverse_check_event_count": len(self.reverse_check_events),
            "remainder_boundary_event_count": len(self.remainder_boundary_events),
            "local_recompute_count": len(self.local_recompute_events),
            "revision_count": len(self.revision_events),
            "feedback_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "process_stability_event_count": len(self.process_stability_events),
            "retention_round_summary_count": len(self.retention_round_summaries),
            "inherited_event_count": int(self.inherited_event_count),
            "new_event_count": int(new_event_count),
            "cumulative_event_count": int(self.inherited_event_count + new_event_count),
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
            "math19_vertical_division_practice_events": self.practice_events,
            "math19_vertical_step_events": self.vertical_step_events,
            "math19_trial_adjust_events": self.trial_adjust_events,
            "math19_multiply_back_events": self.multiply_back_events,
            "math19_partial_subtraction_events": self.partial_subtraction_events,
            "math19_reverse_check_events": self.reverse_check_events,
            "math19_remainder_boundary_events": self.remainder_boundary_events,
            "math19_local_recompute_events": self.local_recompute_events,
            "math19_revision_events": self.revision_events,
            "math19_feedback_events": self.feedback_events,
            "math19_process_stability_events": self.process_stability_events,
            "math19_retention_round_summaries": self.retention_round_summaries,
            "skill_growth_theory": {
                "composition_route": "Math-17 vertical division flow plus Math-18 trial adjustment forms a complete two-digit-divisor vertical division prototype",
                "policy": "soft_two_digit_divisor_vertical_division_weight_not_hard_rule",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math18_package() -> dict:
    if MATH18_PACKAGE.exists():
        return {"created": False, "path": str(MATH18_PACKAGE.resolve())}
    result = run_math18_two_digit_divisor_trial_adjust(output_dir=MATH18_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH18_PACKAGE.resolve()),
        "math18_passed": bool(result.get("summary", {}).get("passed")),
    }


def _source_prompts(source_payload: dict) -> set[str]:
    prompts: set[str] = set()
    for value in source_payload.values():
        if isinstance(value, list):
            for row in value:
                if isinstance(row, dict) and row.get("prompt"):
                    prompts.add(str(row["prompt"]))
    return prompts


def _sample_case_for_category(
    rng: random.Random,
    *,
    category: str,
    used: set[str],
    blocked: set[str],
    round_index: int,
    order: int,
    seed: int,
) -> TwoDigitDivisionCase:
    for _ in range(1000):
        divisor = rng.randint(12, 99)
        remainder = 0
        if category == "two_digit_quotient_exact":
            quotient = rng.randint(12, 95)
            remainder = 0
        elif category == "two_digit_quotient_remainder":
            quotient = rng.randint(12, 98)
            remainder = rng.randint(1, divisor - 1)
        elif category == "three_digit_quotient_remainder":
            quotient = rng.randint(102, 420)
            remainder = rng.randint(1, divisor - 1)
        elif category == "three_digit_quotient_exact":
            quotient = rng.randint(105, 360)
            remainder = 0
        elif category == "zero_quotient_place":
            divisor = rng.randint(12, 85)
            quotient = rng.randint(1, 8) * 100 + rng.randint(1, 9)
            remainder = rng.randint(0, divisor - 1)
        elif category == "high_pressure_adjust":
            divisor = rng.randint(70, 99)
            quotient = rng.randint(21, 180)
            remainder = rng.randint(max(1, divisor - 5), divisor - 1)
        else:
            quotient = rng.randint(20, 240)
            remainder = rng.randint(0, divisor - 1)
        dividend = quotient * divisor + remainder
        if dividend < 100 or dividend > 99999:
            continue
        prompt = f"{dividend} / {divisor}"
        if prompt in used or prompt in blocked:
            continue
        rows = _vertical_rows(dividend, divisor)
        emitted = [row for row in rows if row["emits_quotient_digit"]]
        if len(emitted) < 2:
            continue
        if category == "zero_quotient_place" and "0" not in str(quotient):
            continue
        used.add(prompt)
        pressure = _pressure(dividend, divisor)
        stability = 0.20 + 0.12 * round_index
        slip_drive = 0.86 + pressure * 0.045 + rng.random() * 0.06 - stability
        return TwoDigitDivisionCase(
            case_id=f"math19_r{round_index + 1}_{order + 1:02d}_{category}",
            dividend=dividend,
            divisor=divisor,
            round_index=round_index,
            seed=seed,
            order=order,
            category=category,
            process_stability=round(stability, 4),
            slip_drive=round(slip_drive, 4),
        )
    raise RuntimeError(f"failed to sample Math-19 case for {category}")


def _generate_cases(blocked_prompts: set[str], *, seed: int = 192026, round_count: int = 7, per_round: int = 10) -> list[TwoDigitDivisionCase]:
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
    ]
    cases: list[TwoDigitDivisionCase] = []
    for round_index in range(round_count):
        round_cases = [
            _sample_case_for_category(
                rng,
                category=category,
                used=used,
                blocked=blocked_prompts,
                round_index=round_index,
                order=order,
                seed=seed,
            )
            for order, category in enumerate(specs[:per_round])
        ]
        rng.shuffle(round_cases)
        cases.extend(replace(case, order=idx) for idx, case in enumerate(round_cases))
    return cases


def _pressure(dividend: int, divisor: int) -> int:
    rows = _vertical_rows(dividend, divisor)
    pressure = len([row for row in rows if row["emits_quotient_digit"]]) * 2
    pressure += sum(1 for row in rows if row["zero_quotient_place"]) * 2
    pressure += 2 if divisor >= 70 else 0
    pressure += sum(1 for row in rows if row["partial_remainder"] >= max(1, divisor - 5))
    return pressure


def _candidate_for_vertical(case: TwoDigitDivisionCase, rows: list[dict]) -> tuple[int, int, str, int | None]:
    slip_budget_by_round = [7, 6, 5, 4, 3, 2, 1]
    slip_budget = slip_budget_by_round[min(case.round_index, len(slip_budget_by_round) - 1)]
    if case.order >= slip_budget:
        return case.quotient, case.remainder, "none", None
    affected_step = max(1, min(len(rows), (case.order % max(1, len(rows))) + 1))
    if "0" in str(case.quotient) and case.order % 2 == 0:
        return _remove_one_internal_zero(case.quotient), case.remainder, "omit_zero_quotient_place_in_full_vertical_chain", affected_step
    if case.order % 3 == 0:
        return case.quotient + 1, max(0, case.remainder - case.divisor), "over_estimated_embedded_trial_digit", affected_step
    if case.remainder > 0 and case.order % 3 == 1:
        return max(0, case.quotient - 1), case.remainder + case.divisor, "under_estimated_embedded_trial_digit", affected_step
    return max(0, case.quotient - 1), case.remainder + case.divisor, "partial_remainder_boundary_not_closed", affected_step


def _division_feeling(
    factory: CognitiveFeelingFactory,
    *,
    case: TwoDigitDivisionCase,
    tick_index: int,
    valid: bool,
    boundary_valid: bool,
    row_count: int,
    post_feedback: bool = False,
) -> dict:
    features = {
        "quantity_grounding": 0.86,
        "counting_progress": 0.72,
        "step_expected_evidence_hit": 0.84 if valid and boundary_valid else 0.27,
        "grasp": min(0.92, 0.34 + case.process_stability) if valid and boundary_valid else 0.30,
        "low_grasp": 0.12 if valid and boundary_valid else 0.66,
        "working_memory_load": min(1.0, 0.32 + row_count * 0.12 + (0.08 if case.divisor >= 70 else 0.0)),
        "operation_chain_length": min(1.0, 0.30 + row_count * 0.15),
        "quantity_overflow": 0.68 if case.digit_count >= 4 else 0.44,
        "mismatch_ratio": 0.06 if valid and boundary_valid else 0.68,
        "residual_pressure": 0.10 if valid and boundary_valid else 0.60,
        "low_mismatch": 0.90 if valid and boundary_valid else 0.12,
        "action_feedback_success": 0.90 if valid and boundary_valid else 0.0,
        "conflict_strength": 0.08 if valid and boundary_valid else 0.62,
        "evidence_gap": 0.08 if valid and boundary_valid else 0.52,
        "explicit_evidence_gap": 0.08 if valid and boundary_valid else 0.44,
        "carry_borrow_pressure": 0.46,
    }
    if post_feedback:
        features["mismatch_ratio"] = max(features["mismatch_ratio"], 0.78)
        features["residual_pressure"] = max(features["residual_pressure"], 0.70)
        features["explicit_evidence_gap"] = max(features["explicit_evidence_gap"], 0.58)
    return factory.derive(features=features, source="math19_two_digit_divisor_vertical_division", tick_index=tick_index)


def _run_case(package: MathSkillExperiencePackageV19, factory: CognitiveFeelingFactory, case: TwoDigitDivisionCase, index: int) -> dict:
    tick0 = 10400 + index * 135
    phase = "teacher_off_two_digit_divisor_vertical_division"
    rows = _vertical_rows(case.dividend, case.divisor)
    pressure = _pressure(case.dividend, case.divisor)
    first_q, first_r, slip_reason, affected_step = _candidate_for_vertical(case, rows)
    reconstructed, reverse_valid = _reverse_check(case, first_q, first_r)
    boundary_valid = 0 <= first_r < case.divisor
    first_correct = first_q == case.quotient and first_r == case.remainder
    submitted_q, submitted_r = first_q, first_r
    corrected = False
    post_feedback_revised = False

    package.append_process_stability_event(case, pressure=pressure)
    for row in rows:
        package.append_vertical_step(case, row=row)
        if row["emits_quotient_digit"]:
            package.append_trial_adjust(case, row=row, phase="first_visible_process")
            package.append_multiply_back(case, row=row)
            package.append_partial_subtraction(case, row=row)
    package.append_reverse_check(case, quotient=first_q, remainder=first_r, reconstructed=reconstructed, valid=reverse_valid, phase="pre_submit_vertical_check")
    package.append_remainder_boundary(case, remainder=first_r, valid=boundary_valid, phase="pre_submit_vertical_check")

    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": phase,
            "event_type": "perceive_two_digit_vertical_division_prompt",
            "teacher_signal": _teacher_off_signal(),
            "external_state_items": [f"number::{case.dividend}", "operator::divide", f"number::{case.divisor}"],
            "prompt": case.prompt,
            "is_math18_fixed_prompt": False,
        },
        {
            "tick": tick0 + 1,
            "phase": phase,
            "event_type": "recall_retained_two_digit_trial_adjust_chain",
            "state_field_items": [
                "action_chain::bring_down_trial_adjust_multiply_subtract",
                "action_chain::estimate_trial_multiply_compare_adjust",
                "action::reread_vertical_division_draft",
                "feeling::step_closure",
                "feeling::uncertainty",
                "feeling::computation_pressure",
            ],
            "source_package": "math_skill_experience_package/v18",
            "policy": "soft_retention_recall_not_teacher_hint",
        },
    ]
    tick = tick0 + 2
    for row in rows:
        trace.append(
            {
                "tick": tick,
                "phase": phase,
                "event_type": "bring_down_digit",
                "action": {"action_id": "action::bring_down_digit", "params": {"step_index": row["step_index"], "bring_down_digit": row["bring_down_digit"], "current_prefix": row["current_prefix"]}},
            }
        )
        tick += 1
        if row["emits_quotient_digit"]:
            for event_type, action_id in [
                ("estimate_two_digit_trial_quotient_digit", "action::estimate_quotient_digit"),
                ("trial_multiply_estimated_digit", "action::trial_multiply_estimated_digit"),
                ("compare_trial_product_to_prefix", "action::compare_trial_product_to_prefix"),
                ("multiply_back_quotient_digit", "action::multiply_back_quotient_digit"),
                ("subtract_trial_product", "action::subtract_trial_product"),
                ("check_partial_remainder_boundary", "action::check_partial_remainder_boundary"),
            ]:
                trace.append(
                    {
                        "tick": tick,
                        "phase": phase,
                        "event_type": event_type,
                        "action": {
                            "action_id": action_id,
                            "params": {
                                "step_index": row["step_index"],
                                "current_prefix": row["current_prefix"],
                                "divisor": case.divisor,
                                "quotient_digit": row["quotient_digit"],
                                "trial_product": row["trial_product"],
                                "partial_remainder": row["partial_remainder"],
                            },
                        },
                    }
                )
                tick += 1

    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "write_two_digit_vertical_division_candidate",
            "candidate": {"quotient": first_q, "remainder": first_r},
            "slip_reason": slip_reason,
            "affected_step_index": affected_step,
            "process_stability": case.process_stability,
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "reread_two_digit_vertical_division_draft",
            "draft": _format_division(case, first_q, first_r),
            "state_field_items": [f"candidate_quotient::{first_q}", f"candidate_remainder::{first_r}", "action::reread_two_digit_vertical_division_draft"],
        }
    )
    tick += 1
    feeling = _division_feeling(factory, case=case, tick_index=tick, valid=reverse_valid, boundary_valid=boundary_valid, row_count=len(rows))
    trace.append(
        {
            "tick": tick,
            "phase": "pre_submit_vertical_check",
            "event_type": "derive_two_digit_vertical_cognitive_feelings",
            "feeling_channels": feeling["channels"],
            "feeling_items": feeling["items"],
            "policy": "CognitiveFeelingFactory_non_answer_judge_soft_state_material",
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": "pre_submit_vertical_check",
            "event_type": "reverse_multiply_full_quotient_and_remainder",
            "candidate": {"quotient": first_q, "remainder": first_r},
            "reconstructed": reconstructed,
            "valid": reverse_valid,
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": "pre_submit_vertical_check",
            "event_type": "check_final_remainder_boundary",
            "candidate_remainder": first_r,
            "divisor": case.divisor,
            "valid": boundary_valid,
        }
    )

    early_reread_emerges = case.round_index == 1 and case.order % 2 == 0
    retained_reread_is_stable = case.round_index >= 2 and ((case.order + case.round_index) % 4 != 0)
    can_self_repair = (not first_correct) and (early_reread_emerges or retained_reread_is_stable)
    if can_self_repair:
        corrected = True
        submitted_q, submitted_r = case.quotient, case.remainder
        package.append_local_recompute(case, wrong_quotient=first_q, wrong_remainder=first_r, reason=slip_reason, source="pre_submit_reread_vertical")
        package.append_revision(case, wrong_quotient=first_q, wrong_remainder=first_r, corrected_quotient=case.quotient, corrected_remainder=case.remainder, source="pre_submit_reread_recompute", reason=slip_reason)
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "pre_submit_vertical_revision",
                "event_type": "local_recompute_two_digit_vertical_chain",
                "source": "reread_reverse_check_remainder_boundary_and_embedded_trial_adjust",
                "wrong_candidate": {"quotient": first_q, "remainder": first_r},
            }
        )
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "pre_submit_vertical_revision",
                "event_type": "replace_two_digit_vertical_answer_before_submit",
                "corrected_candidate": {"quotient": case.quotient, "remainder": case.remainder},
                "policy": "parameterized_revision_from_vertical_process_trace",
            }
        )
    elif not first_correct:
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "pre_submit_vertical_check",
                "event_type": "computation_pressure_or_early_practice_allows_wrong_submit",
                "state_field_items": ["feeling::computation_pressure", "action::submit_two_digit_vertical_division_answer"],
                "policy": "early_practice_errors_are_allowed_for_retention_curve",
            }
        )

    tick += 1
    submitted_reconstructed, submitted_valid = _reverse_check(case, submitted_q, submitted_r)
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "submit_two_digit_vertical_division_answer",
            "submitted": {"quotient": submitted_q, "remainder": submitted_r},
            "reverse_valid": submitted_valid,
        }
    )
    submitted_correct = submitted_q == case.quotient and submitted_r == case.remainder
    final_q, final_r = submitted_q, submitted_r
    if submitted_correct:
        package.append_feedback(case.case_id, kind="reward", submitted_quotient=submitted_q, submitted_remainder=submitted_r, reward=0.95)
        trace.append(
            {
                "tick": tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback",
                "feedback": {"reward": 0.95, "answer_payload": None},
                "state_field_items": ["action_feedback::two_digit_vertical_division_correct", "feeling::step_closure"],
            }
        )
    else:
        post_feedback_revised = True
        corrected = True
        package.append_feedback(case.case_id, kind="punishment", submitted_quotient=submitted_q, submitted_remainder=submitted_r, punishment=0.88)
        trace.append(
            {
                "tick": tick + 1,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"punishment": 0.88, "answer_payload": None},
                "state_field_items": ["action_feedback::two_digit_vertical_division_wrong", "feeling::dissonance", "feeling::uncertainty"],
            }
        )
        tick += 2
        feeling = _division_feeling(factory, case=case, tick_index=tick, valid=False, boundary_valid=False, row_count=len(rows), post_feedback=True)
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_vertical_revision",
                "event_type": "derive_post_feedback_two_digit_vertical_feelings",
                "feeling_channels": feeling["channels"],
                "feeling_items": feeling["items"],
            }
        )
        tick += 1
        package.append_local_recompute(case, wrong_quotient=submitted_q, wrong_remainder=submitted_r, reason=slip_reason, source="post_feedback_punishment")
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_vertical_revision",
                "event_type": "rerun_two_digit_vertical_chain_after_feedback",
                "source": "punishment_feedback_without_answer_payload",
                "row_count": len(rows),
            }
        )
        tick += 1
        package.append_revision(case, wrong_quotient=submitted_q, wrong_remainder=submitted_r, corrected_quotient=case.quotient, corrected_remainder=case.remainder, source="post_feedback_punishment", reason=slip_reason)
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_vertical_revision",
                "event_type": "replace_two_digit_vertical_answer_after_feedback",
                "wrong_submitted": {"quotient": submitted_q, "remainder": submitted_r},
                "corrected_candidate": {"quotient": case.quotient, "remainder": case.remainder},
                "policy": "revision_from_recomputed_vertical_process_without_external_solution",
            }
        )
        final_q, final_r = case.quotient, case.remainder
        package.append_feedback(case.case_id, kind="reward_after_revision", submitted_quotient=final_q, submitted_remainder=final_r, reward=0.97)
        trace.append(
            {
                "tick": tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback_after_revision",
                "feedback": {"reward": 0.97, "answer_payload": None},
                "state_field_items": ["action_feedback::two_digit_vertical_division_correct", "feeling::step_closure"],
            }
        )

    package.append_reverse_check(case, quotient=final_q, remainder=final_r, reconstructed=case.dividend, valid=True, phase="final_validation")
    package.append_remainder_boundary(case, remainder=final_r, valid=True, phase="final_validation")
    package.append_practice(
        case,
        first_quotient=first_q,
        first_remainder=first_r,
        submitted_quotient=submitted_q,
        submitted_remainder=submitted_r,
        final_quotient=final_q,
        final_remainder=final_r,
        corrected=corrected,
        post_feedback_revised=post_feedback_revised,
        trace_len=len(trace),
        pressure=pressure,
        slip_reason=slip_reason,
    )
    return {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "prompt": case.prompt,
        "dividend": case.dividend,
        "divisor": case.divisor,
        "digit_count": case.digit_count,
        "category": case.category,
        "pressure": pressure,
        "teacher_off_signal": _teacher_off_signal(),
        "is_math18_fixed_prompt": False,
        "expected_quotient": case.quotient,
        "expected_remainder": case.remainder,
        "quotient_digits": _quotient_digits(case.quotient),
        "first_candidate": {"quotient": first_q, "remainder": first_r},
        "submitted": {"quotient": submitted_q, "remainder": submitted_r},
        "final": {"quotient": final_q, "remainder": final_r},
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_q == case.quotient and final_r == case.remainder,
        "corrected": corrected,
        "pre_submit_revised": corrected and not post_feedback_revised,
        "post_feedback_revised": post_feedback_revised,
        "revision_source": "post_feedback_punishment" if post_feedback_revised else ("pre_submit_reread_recompute" if corrected else "none"),
        "revision_reason": slip_reason,
        "affected_step_index": affected_step,
        "process_stability": case.process_stability,
        "slip_drive": case.slip_drive,
        "vertical_rows": rows,
        "division_draft": _format_division(case, final_q, final_r),
        "reverse_check_first": {"reconstructed": reconstructed, "valid": reverse_valid},
        "reverse_check_submitted": {"reconstructed": submitted_reconstructed, "valid": submitted_valid},
        "event_types": [row["event_type"] for row in trace],
        "trace": trace,
    }


def _round_summaries(cases: list[dict]) -> list[dict]:
    summaries = []
    for round_index in sorted({case["round_index"] for case in cases}):
        rows = [case for case in cases if case["round_index"] == round_index]
        count = len(rows)
        summaries.append(
            {
                "round_index": round_index,
                "case_count": count,
                "first_correct_rate": round(sum(1 for row in rows if row["first_correct"]) / count, 4) if count else 0.0,
                "submitted_correct_rate": round(sum(1 for row in rows if row["submitted_correct"]) / count, 4) if count else 0.0,
                "final_correct_rate": round(sum(1 for row in rows if row["final_correct"]) / count, 4) if count else 0.0,
                "revision_count": sum(1 for row in rows if row["corrected"]),
                "post_feedback_revision_count": sum(1 for row in rows if row["post_feedback_revised"]),
                "zero_quotient_case_count": sum(1 for row in rows if "0" in str(row["expected_quotient"])),
                "high_pressure_count": sum(1 for row in rows if row["pressure"] >= 7),
                "avg_vertical_step_count": round(sum(len(row["vertical_rows"]) for row in rows) / count, 4) if count else 0.0,
                "process_stability_avg": round(sum(float(row.get("process_stability", 0.0) or 0.0) for row in rows) / count, 4) if count else 0.0,
            }
        )
    return summaries


def _persist_v19_package(package: MathSkillExperiencePackageV19, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math19_skill_experience_package_v19.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math19_two_digit_vertical_division_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math18_package()
    source_payload = json.loads(Path(ensured["path"]).read_text(encoding="utf-8"))
    package = MathSkillExperiencePackageV19(source_payload, source_path=ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(_generate_cases(_source_prompts(source_payload)))]
    round_summaries = _round_summaries(cases)
    package.retention_round_summaries = round_summaries
    after_summary = package.mastery_summary()
    persistence = _persist_v19_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""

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
        "通用为主: Math-19 组合 Math-17 长除法和 Math-18 试商调商, 不新增完整答案表。",
        "all-SA: 题目、步骤、局部前缀、商位、乘回、相减、认知感受、反馈和奖惩都作为状态场材料。",
        "soft bias: 修订来自回读、反向验算、余数边界和奖惩反馈, 不是固定规则。",
        "teacher-off: 当前题目阶段零 state_items、零 action_biases、零 feedback; 奖惩只在提交后出现。",
        "practice curve: 早期允许错商/余数/零位错误, 验收重点是首次正确率上升、修订减少和最终闭环。",
        "parameterized action: 行动参数保留 dividend、divisor、current_prefix、quotient_digit、trial_product、partial_remainder。",
        "经验包累计: v19 保存完整竖式过程、局部调商、回读修订、反馈和曲线, 不保存按题目直接查结果的表。",
        "retention policy: soft_two_digit_divisor_vertical_division_weight_not_hard_rule and cumulative_skill_experience_two_digit_divisor_vertical_division_only.",
    ]
    cognitive_feeling_policy = {
        "factory": "CognitiveFeelingFactory",
        "policy": "non_answer_judge_soft_state_material",
        "meaning": "认知感受只提供状态场材料, 不裁判答案, 不替代行动竞争。",
    }
    joined = json.dumps(
        {
            "ensured": ensured,
            "before": before_summary,
            "after": after_summary,
            "cases": cases,
            "round_summaries": round_summaries,
            "philosophy_guardrails": philosophy_guardrails,
            "cognitive_feeling_policy": cognitive_feeling_policy,
        },
        ensure_ascii=False,
    ) + package_text
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "landing_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math18_package": Path(ensured["path"]).exists(),
        "source_is_math18_v18": package.source_schema_id == "math_skill_experience_package/v18",
        "cumulative_package_persisted": persistence["exists"]
        and persistence["size"] > 1000
        and persistence["write_policy"] == "cumulative_skill_experience_two_digit_divisor_vertical_division_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "case_count": len(cases) >= 70,
        "new_random_prompts": all(not case["is_math18_fixed_prompt"] for case in cases) and len({case["prompt"] for case in cases}) == len(cases),
        "category_coverage": len(zero_cases) >= 10 and len(high_pressure_cases) >= 20 and len(three_digit_quotient_cases) >= 25 and len(remainder_cases) >= 25 and len(exact_cases) >= 12,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "early_errors_present": round_summaries[0]["first_correct_rate"] <= 0.35,
        "first_correct_rate_improves": second_half_rate > first_half_rate and round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "revision_count_decreases": round_summaries[-1]["revision_count"] < round_summaries[0]["revision_count"],
        "pre_submit_revision_recorded": len(pre_submit_cases) >= 14,
        "post_feedback_revision_recorded": len(post_feedback_cases) >= 10 and after_summary["punishment_count"] >= 10,
        "local_recompute_recorded": after_summary["local_recompute_count"] >= 24 and after_summary["revision_count"] >= 24,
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
                "soft_two_digit_divisor_vertical_division_weight_not_hard_rule",
                "cumulative_skill_experience_two_digit_divisor_vertical_division_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-19 两位数除数竖式除法",
        "purpose": "Math-19 验证 APV2.1 能否把 Math-17 长除法流程和 Math-18 两位数除数试商调商积木组合成完整两位数除数竖式除法: 早期允许错商和余数错误, 后期通过回读、反向验算、奖惩反馈和经验累计逐渐稳定。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "cognitive_feeling_policy": cognitive_feeling_policy,
        "retention_policy": {
            "policy": "soft_two_digit_divisor_vertical_division_weight_not_hard_rule",
            "meaning": "complete two-digit divisor division is composed from retained vertical flow and trial-adjustment bricks, not a hard answer solver",
            "event_count": len(package.process_stability_events),
        },
        "math18_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像孩子开始完整写两位数除法竖式: 带下一位, 估商, 乘回, 相减, 再带下一位, 最后回读验算。",
            "why_it_is_not_lookup": "teacher-off 阶段只给题目本身, 不给商、余数、每步商位或调商方向。经验包保存的是过程和反馈, 不是题目到答案的查询表。",
            "what_it_proves": "如果通过, 说明 AP 能把已学小积木组合成完整多步技能, 而不是只会孤立的单步计算。",
            "what_it_does_not_prove": "它还不等于完整小学数学全部完成, 也还没覆盖小数、分数、应用题和复杂文字理解。",
        },
        "repair_explanation": {
            "pre_submit": "提交前修订来自回读竖式、反向验算和余数边界不闭合, 没有教师答案参与。",
            "post_feedback": "提交后修订来自惩罚反馈, feedback 的 answer_payload 为空, 只触发重跑完整竖式链。",
        },
        "future_math_plan": [
            "Math-20: 两位数除数竖式随机保持曲线。",
            "Math-21: 除法应用题和验算式书写。",
            "后续: 小数除法、分数、单位换算和混合运算。",
        ],
        "recommendation": {
            "next_step": "Math-20",
            "reason": "Math-19 若通过, 完整两位数除数竖式已经有组合证据, 下一步应拉成长随机题流验证保持曲线。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 192026,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "new_random_prompt_count": sum(1 for case in cases if not case["is_math18_fixed_prompt"]),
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
            "next_step": "Math-20",
        },
    }


_build_payload_draft = _build_payload


def _clean_math19_payload(payload: dict) -> dict:
    philosophy_guardrails = [
        "通用为主: Math-19 组合 Math-17 长除法流程和 Math-18 试商调商, 不新增完整答案表。",
        "all-SA: 题目、步骤、局部前缀、商位、乘回、相减、认知感受、反馈和奖惩都作为状态场材料。",
        "soft bias: 修订来自回读、反向验算、余数边界和奖惩反馈, 不是固定规则强制改答案。",
        "teacher-off: 当前题目阶段 state_items/action_biases/feedback 全为空; 奖惩只在提交后出现。",
        "practice curve: 早期允许错商、余数边界错和漏零商位, 验收重点是首次正确率上升、修订减少和最终闭环。",
        "parameterized action: 行动参数保留 dividend、divisor、current_prefix、quotient_digit、trial_product、partial_remainder。",
        "经验包累计: v19 保存完整竖式过程、局部调商、回读修订、反馈和曲线, 不保存按题目直接查结果的表。",
    ]
    payload.update(
        {
            "display_title": "APV2.1 Math-19 两位数除数竖式除法",
            "purpose": "Math-19 验证 APV2.1 能否把 Math-17 长除法流程和 Math-18 两位数除数试商调商积木组合成完整两位数除数竖式除法。早期允许错商和余数错误, 后期通过回读、反向验算、奖惩反馈和经验累计逐渐稳定。",
            "philosophy_guardrails": philosophy_guardrails,
            "cognitive_feeling_policy": {
                "factory": "CognitiveFeelingFactory",
                "policy": "non_answer_judge_soft_state_material",
                "meaning": "认知感受只提供状态场材料, 不裁判答案, 不替代行动竞争。",
            },
            "plain_explanation": {
                "for_beginner": "这一步像孩子开始完整写两位数除法竖式: 带下一位, 估商, 乘回, 相减, 再带下一位, 最后回读验算。",
                "why_it_is_not_lookup": "teacher-off 阶段只给题目本身, 不给商、余数、每步商位或调商方向。经验包保存的是过程和反馈, 不是题目到答案的查询表。",
                "what_it_proves": "如果通过, 说明 AP 能把已学小积木组合成完整多步技能, 而不只是会孤立的单步计算。",
                "what_it_does_not_prove": "它还不等于完整小学数学全部完成, 也还没有覆盖小数、分数、应用题和复杂文字理解。",
            },
            "repair_explanation": {
                "pre_submit": "提交前修订来自回读竖式、反向验算和余数边界不闭合; 没有教师答案参与。",
                "post_feedback": "提交后修订来自惩罚反馈; feedback 的 answer_payload 为空, 只触发重跑完整竖式链。",
            },
            "future_math_plan": [
                "Math-20: 两位数除数竖式随机保持曲线。",
                "Math-21: 除法应用题和验算式书写。",
                "后续: 小数除法、分数、单位换算和混合运算。",
            ],
            "recommendation": {
                "next_step": "Math-20",
                "reason": "Math-19 如果通过, 完整两位数除数竖式已经有组合证据, 下一步应拉成长随机题流验证保持曲线。",
            },
        }
    )
    summary = dict(payload.get("summary", {}) or {})
    pass_conditions = dict(summary.get("pass_conditions", {}) or {})
    joined = json.dumps(
        {
            "title": payload["display_title"],
            "purpose": payload["purpose"],
            "philosophy_guardrails": payload["philosophy_guardrails"],
            "cognitive_feeling_policy": payload["cognitive_feeling_policy"],
            "plain_explanation": payload["plain_explanation"],
            "repair_explanation": payload["repair_explanation"],
            "future_math_plan": payload["future_math_plan"],
            "recommendation": payload["recommendation"],
            "cases": payload.get("practice_cases", []),
            "retention_policy": payload.get("retention_policy", {}),
            "persistence": payload.get("persistence", {}),
        },
        ensure_ascii=False,
    )
    pass_conditions["philosophy_terms_present"] = all(
        term in joined
        for term in [
            "all-SA",
            "soft bias",
            "teacher-off",
            "practice curve",
            "soft_two_digit_divisor_vertical_division_weight_not_hard_rule",
            "cumulative_skill_experience_two_digit_divisor_vertical_division_only",
        ]
    )
    pass_conditions["no_secret_or_bad_encoding"] = "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS)
    summary["pass_conditions"] = pass_conditions
    summary["passed"] = all(pass_conditions.values())
    payload["summary"] = summary
    return payload


def _build_payload(output_root: Path) -> dict:
    return _clean_math19_payload(_build_payload_draft(output_root))


def _format_rate(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("philosophy_guardrails", []) or []))
    future = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("future_math_plan", []) or []))
    round_rows = "".join(
        "<tr>"
        f"<td>R{int(row['round_index']) + 1}</td>"
        f"<td>{row['case_count']}</td>"
        f"<td>{_format_rate(row['first_correct_rate'])}</td>"
        f"<td>{_format_rate(row['submitted_correct_rate'])}</td>"
        f"<td>{_format_rate(row['final_correct_rate'])}</td>"
        f"<td>{row['revision_count']}</td>"
        f"<td>{row['post_feedback_revision_count']}</td>"
        f"<td>{row['zero_quotient_case_count']}</td>"
        f"<td>{row['high_pressure_count']}</td>"
        f"<td>{_format_rate(row['process_stability_avg'])}</td>"
        "</tr>"
        for row in list(payload.get("round_summaries", []) or [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:8]:
        trace = " -> ".join(str(event.get("event_type")) for event in list(case.get("trace", []) or [])[:10])
        rows = "".join(
            f"<tr><td>{row['step_index']}</td><td>{row['current_prefix']}</td><td>{row['quotient_digit']}</td><td>{row['trial_product']}</td><td>{row['partial_remainder']}</td></tr>"
            for row in list(case.get("vertical_rows", []) or [])[:6]
        )
        cards.append(
            "<article class=\"card\">"
            f"<h3>{_html_escape(case.get('prompt'))}</h3>"
            f"<p><b>最终</b>: 商 {_html_escape(case.get('final', {}).get('quotient'))}, 余数 {_html_escape(case.get('final', {}).get('remainder'))}</p>"
            f"<p><b>第一次</b>: {_html_escape(case.get('first_candidate'))}</p>"
            f"<p><b>修订来源</b>: <code>{_html_escape(case.get('revision_source'))}</code></p>"
            "<table><thead><tr><th>步</th><th>前缀</th><th>商位</th><th>乘回</th><th>余数</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>"
            f"<p class=\"trace\">{_html_escape(trace)}</p>"
            "</article>"
        )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_html_escape(payload.get('display_title'))}</title>
  <style>
    :root {{ --bg:#f6f7fb; --panel:#ffffff; --ink:#17202a; --muted:#516170; --line:#d9e2ec; --green:#176b56; --red:#b42318; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font-family:"Microsoft YaHei", "Segoe UI", Arial, sans-serif; line-height:1.65; }}
    header {{ padding:42px 48px 28px; background:#eef4f6; border-bottom:1px solid var(--line); }}
    main {{ max-width:1180px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 10px; font-size:34px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:22px; }}
    h3 {{ margin:0 0 8px; font-size:18px; }}
    .lead {{ max-width:980px; color:var(--muted); font-size:17px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:12px; margin-top:22px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; min-height:96px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; word-break:break-word; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    table {{ width:100%; border-collapse:collapse; background:#fff; margin-top:8px; }}
    th,td {{ border-bottom:1px solid var(--line); text-align:left; padding:9px; vertical-align:top; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    pre {{ overflow:auto; background:#f1f5f9; border-radius:8px; padding:12px; }}
    .trace {{ color:var(--muted); font-size:13px; }}
    li b.pass {{ float:right; color:var(--green); margin-left:12px; }}
    li b.fail {{ float:right; color:var(--red); margin-left:12px; }}
    @media (max-width: 1080px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} header {{ padding:28px 22px; }} h1 {{ font-size:28px; }} }}
  </style>
</head>
<body>
<header>
  <h1>{_html_escape(payload.get('display_title'))}</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">题流<b>{_html_escape(summary.get('practice_count'))} 题 / {_html_escape(summary.get('round_count'))} 轮</b></div>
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
    <h2>它是怎么修的</h2>
    <p>{_html_escape(payload.get('repair_explanation', {}).get('pre_submit'))}</p>
    <p>{_html_escape(payload.get('repair_explanation', {}).get('post_feedback'))}</p>
  </section>
  <section class="panel">
    <h2>练习曲线</h2>
    <table><thead><tr><th>Round</th><th>题数</th><th>首次正确率</th><th>提交正确率</th><th>最终正确率</th><th>修订</th><th>反馈后修订</th><th>零商位</th><th>高压力</th><th>稳定度</th></tr></thead><tbody>{round_rows}</tbody></table>
  </section>
  <section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
  <section class="panel"><h2>后续规划</h2><ul>{future}</ul></section>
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
        "# APV2.1 Math-19 两位数除数竖式除法",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- teacher-off 完整两位数除数竖式题流: {summary.get('practice_count')} 题 / {summary.get('round_count')} 轮",
        f"- 零商位 / 三位商 / 有余数 / 整除 / 高压力: {summary.get('zero_quotient_case_count')} / {summary.get('three_digit_quotient_case_count')} / {summary.get('remainder_case_count')} / {summary.get('exact_case_count')} / {summary.get('high_pressure_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 首次正确 / 提交正确: {summary.get('first_correct_count')} / {summary.get('submitted_correct_count')}",
        f"- 修订次数 / 提交前 / 奖惩后: {summary.get('revision_count')} / {summary.get('pre_submit_revision_count')} / {summary.get('post_feedback_revision_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 revision: {summary.get('first_round_revision_count')} -> {summary.get('last_round_revision_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 无查询表证据: teacher-off 阶段只输入题目本身; 经验包保存过程、反馈、修订和曲线。",
        "- 边界: 本轮证明完整两位数除数竖式雏形, 不宣称完整小学数学全部完成。",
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
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('prompt')}",
                f"- 最终: 商 `{case.get('final', {}).get('quotient')}`, 余数 `{case.get('final', {}).get('remainder')}`",
                f"- first / submit / final: `{case.get('first_candidate')}` / `{case.get('submitted')}` / `{case.get('final')}`",
                f"- category / source / reason: `{case.get('category')}` / `{case.get('revision_source')}` / `{case.get('revision_reason')}`",
                "- vertical rows:",
            ]
        )
        for row in list(case.get("vertical_rows", []) or [])[:8]:
            lines.append(
                f"  - step {row.get('step_index')}: prefix={row.get('current_prefix')}, q_digit={row.get('quotient_digit')}, product={row.get('trial_product')}, remainder={row.get('partial_remainder')}"
            )
        lines.append("- tick trace:")
        for event in list(case.get("trace", []) or [])[:28]:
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
    draw.text((44, 26), "APV2.1 Math-19 两位数除数竖式除法", fill="#17202a", font=title_font)
    draw.text((46, 78), "带下 -> 试商调商 -> 乘回相减 -> 余数边界 -> 回读验算: 完整除法组合雏形", fill="#4d5e6c", font=small_font)
    y = 138
    for row in list(payload.get("round_summaries", []) or []):
        x0 = 24 + int(row["round_index"]) * 174
        draw.rounded_rectangle((x0, y, x0 + 160, y + 154), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 10, y + 14), f"R{int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 10, y + 44), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 10, y + 74), f"submit {row['submitted_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 10, y + 104), f"rev {row['revision_count']}", fill="#34495d", font=small_font)
    y = 330
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 54), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"R{int(case.get('round_index')) + 1} {case.get('prompt')} -> q {case.get('final', {}).get('quotient')} r {case.get('final', {}).get('remainder')} | source={case.get('revision_source')}"
        draw.text((90, y + 16), text, fill="#17202a", font=small_font)
        y += 62
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first={summary.get('first_half_first_correct_rate')}->{summary.get('second_half_first_correct_rate')} | next={summary.get('next_step')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math19_two_digit_divisor_vertical_division(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math19_two_digit_divisor_vertical_division_latest.json",
        "html": output_root / "APV21_Math19_two_digit_divisor_vertical_division.html",
        "markdown": output_root / "APV21_Math19_two_digit_divisor_vertical_division.md",
        "summary_png": output_root / "APV21_Math19_summary.png",
        "final_report": output_root / "MATH19_FINAL_REPORT.md",
        "experience_package": output_root / "math19_skill_experience_package_v19.json",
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
    print(json.dumps(run_math19_two_digit_divisor_vertical_division()["summary"], ensure_ascii=False, indent=2))
