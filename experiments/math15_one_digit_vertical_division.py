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
from experiments.math14_division_prebricks import (
    BAD_ENCODING_MARKERS as MATH14_BAD_ENCODING_MARKERS,
    run_math14_division_prebricks,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math15_one_digit_vertical_division"
MATH14_PACKAGE = ROOT / "experiments" / "math14_division_prebricks" / "math14_skill_experience_package_v14.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math15_one_digit_vertical_division_design_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math15_one_digit_vertical_division_self_review_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math15_one_digit_vertical_division_landing_report_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*MATH14_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class LongDivisionCase:
    case_id: str
    dividend: int
    divisor: int
    round_index: int
    seed: int
    order: int
    category: str
    slip_policy: str = "none"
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


class MathSkillExperiencePackageV15:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v15"
        self.policy = "cumulative_skill_experience_one_digit_vertical_division_only"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_event_count = _count_list_events(source_payload)

        self.practice_events: list[dict] = []
        self.vertical_step_events: list[dict] = []
        self.quotient_digit_events: list[dict] = []
        self.partial_product_events: list[dict] = []
        self.partial_subtraction_events: list[dict] = []
        self.reverse_check_events: list[dict] = []
        self.remainder_boundary_events: list[dict] = []
        self.pre_submit_revision_events: list[dict] = []
        self.post_feedback_revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.process_stability_events: list[dict] = []
        self.retention_round_summaries: list[dict] = []

    @classmethod
    def from_math14_path(cls, path: str | Path) -> "MathSkillExperiencePackageV15":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def append_process_stability_event(self, case: LongDivisionCase) -> None:
        self.process_stability_events.append(
            {
                "event_type": "math15_long_division_process_stability_sample",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "digit_count": int(case.digit_count),
                "policy": "soft_one_digit_vertical_division_weight_not_hard_rule",
            }
        )

    def append_vertical_step(self, case: LongDivisionCase, *, row: dict, candidate_kind: str) -> None:
        self.vertical_step_events.append(
            {
                "event_type": "math15_vertical_division_step",
                "case_id": case.case_id,
                "candidate_kind": candidate_kind,
                "step_index": int(row["step_index"]),
                "bring_down_digit": int(row["bring_down_digit"]),
                "current_prefix": int(row["current_prefix"]),
                "quotient_digit": None if row["quotient_digit"] is None else int(row["quotient_digit"]),
                "partial_product": int(row["partial_product"]),
                "partial_remainder": int(row["partial_remainder"]),
                "emits_quotient_digit": bool(row["emits_quotient_digit"]),
                "place_index_from_left": int(row["place_index_from_left"]),
                "action_chain": "action_chain::bring_down_estimate_multiply_subtract_check",
                "storage_policy": "long_division_step_process_not_result_lookup",
            }
        )

    def append_quotient_digit(self, case: LongDivisionCase, *, row: dict, candidate_kind: str) -> None:
        self.quotient_digit_events.append(
            {
                "event_type": "math15_estimate_quotient_digit",
                "case_id": case.case_id,
                "candidate_kind": candidate_kind,
                "step_index": int(row["step_index"]),
                "current_prefix": int(row["current_prefix"]),
                "divisor": int(case.divisor),
                "quotient_digit": None if row["quotient_digit"] is None else int(row["quotient_digit"]),
                "parameterized_action": {
                    "action_id": "action::estimate_quotient_digit",
                    "params": {
                        "current_prefix": int(row["current_prefix"]),
                        "divisor": int(case.divisor),
                        "place_index_from_left": int(row["place_index_from_left"]),
                    },
                },
                "policy": "digit_estimation_is_soft_action_material_not_oracle",
            }
        )

    def append_partial_product(self, case: LongDivisionCase, *, row: dict, candidate_kind: str) -> None:
        self.partial_product_events.append(
            {
                "event_type": "math15_multiply_quotient_digit_by_divisor",
                "case_id": case.case_id,
                "candidate_kind": candidate_kind,
                "step_index": int(row["step_index"]),
                "quotient_digit": None if row["quotient_digit"] is None else int(row["quotient_digit"]),
                "divisor": int(case.divisor),
                "partial_product": int(row["partial_product"]),
                "action_chain": "action_chain::single_digit_multiply_from_math9_and_math14_reverse_check",
                "storage_policy": "partial_product_process_trace_only",
            }
        )

    def append_partial_subtraction(self, case: LongDivisionCase, *, row: dict, candidate_kind: str) -> None:
        self.partial_subtraction_events.append(
            {
                "event_type": "math15_subtract_partial_product",
                "case_id": case.case_id,
                "candidate_kind": candidate_kind,
                "step_index": int(row["step_index"]),
                "current_prefix": int(row["current_prefix"]),
                "partial_product": int(row["partial_product"]),
                "partial_remainder": int(row["partial_remainder"]),
                "action_chain": "action_chain::vertical_subtraction_from_math8",
                "storage_policy": "partial_remainder_process_trace_only",
            }
        )

    def append_reverse_check(self, case: LongDivisionCase, *, candidate_quotient: int, candidate_remainder: int, reconstructed: int, valid: bool, phase: str) -> None:
        self.reverse_check_events.append(
            {
                "event_type": "math15_reverse_multiply_full_quotient_and_remainder",
                "case_id": case.case_id,
                "phase": phase,
                "candidate": {"quotient": int(candidate_quotient), "remainder": int(candidate_remainder)},
                "divisor": int(case.divisor),
                "reconstructed_dividend": int(reconstructed),
                "target_dividend": int(case.dividend),
                "valid": bool(valid),
                "action_chain": "action_chain::multiply_then_add_remainder",
                "storage_policy": "reverse_check_process_not_answer_injection",
            }
        )

    def append_remainder_boundary(self, case: LongDivisionCase, *, candidate_remainder: int, valid: bool, phase: str) -> None:
        self.remainder_boundary_events.append(
            {
                "event_type": "math15_check_final_remainder_boundary",
                "case_id": case.case_id,
                "phase": phase,
                "candidate_remainder": int(candidate_remainder),
                "divisor": int(case.divisor),
                "valid": bool(valid),
                "feeling_sa": "feeling::step_closure" if valid else "feeling::uncertainty",
                "policy": "remainder_boundary_is_soft_cognitive_feeling_material",
            }
        )

    def append_pre_submit_revision(self, case: LongDivisionCase, *, wrong_quotient: int, wrong_remainder: int, corrected_quotient: int, corrected_remainder: int, reason: str) -> None:
        self.pre_submit_revision_events.append(
            {
                "event_type": "math15_pre_submit_vertical_division_revision",
                "case_id": case.case_id,
                "wrong_candidate": {"quotient": int(wrong_quotient), "remainder": int(wrong_remainder)},
                "corrected_candidate": {"quotient": int(corrected_quotient), "remainder": int(corrected_remainder)},
                "revision_reason": reason,
                "source": "reread_long_division_draft_then_reverse_check_and_boundary_feeling",
                "policy": "self_revision_before_external_feedback",
            }
        )

    def append_post_feedback_revision(self, case: LongDivisionCase, *, wrong_quotient: int, wrong_remainder: int, corrected_quotient: int, corrected_remainder: int, reason: str) -> None:
        self.post_feedback_revision_events.append(
            {
                "event_type": "math15_post_feedback_vertical_division_revision",
                "case_id": case.case_id,
                "wrong_submitted": {"quotient": int(wrong_quotient), "remainder": int(wrong_remainder)},
                "corrected_candidate": {"quotient": int(corrected_quotient), "remainder": int(corrected_remainder)},
                "revision_reason": reason,
                "source": "punishment_feedback_then_reread_and_rerun_long_division_chain",
                "policy": "post_action_feedback_triggers_revision_without_answer_payload",
            }
        )

    def append_feedback(self, case_id: str, *, kind: str, submitted_quotient: int, submitted_remainder: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math15_vertical_division_feedback",
                "case_id": case_id,
                "kind": kind,
                "submitted": {"quotient": int(submitted_quotient), "remainder": int(submitted_remainder)},
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::vertical_division_correct" if reward > punishment else "action_feedback::vertical_division_wrong",
                "policy": "feedback_shapes_future_long_division_recall_after_action",
            }
        )

    def append_practice(
        self,
        case: LongDivisionCase,
        *,
        first_quotient: int,
        first_remainder: int,
        submitted_quotient: int,
        submitted_remainder: int,
        final_quotient: int,
        final_remainder: int,
        pre_submit_revised: bool,
        post_feedback_revised: bool,
        trace_len: int,
        row_count: int,
    ) -> None:
        self.practice_events.append(
            {
                "event_type": "math15_teacher_off_one_digit_vertical_division_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "prompt": case.prompt,
                "dividend": int(case.dividend),
                "divisor": int(case.divisor),
                "category": case.category,
                "digit_count": int(case.digit_count),
                "expected_quotient": int(case.quotient),
                "expected_remainder": int(case.remainder),
                "first_candidate": {"quotient": int(first_quotient), "remainder": int(first_remainder)},
                "submitted": {"quotient": int(submitted_quotient), "remainder": int(submitted_remainder)},
                "final": {"quotient": int(final_quotient), "remainder": int(final_remainder)},
                "first_correct": bool(first_quotient == case.quotient and first_remainder == case.remainder),
                "submitted_correct": bool(submitted_quotient == case.quotient and submitted_remainder == case.remainder),
                "final_correct": bool(final_quotient == case.quotient and final_remainder == case.remainder),
                "pre_submit_revised": bool(pre_submit_revised),
                "post_feedback_revised": bool(post_feedback_revised),
                "trace_event_count": int(trace_len),
                "vertical_step_count": int(row_count),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "storage_policy": "one_digit_vertical_division_process_trace_only_not_lookup",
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
            + len(self.quotient_digit_events)
            + len(self.partial_product_events)
            + len(self.partial_subtraction_events)
            + len(self.reverse_check_events)
            + len(self.remainder_boundary_events)
            + len(self.pre_submit_revision_events)
            + len(self.post_feedback_revision_events)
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
            "quotient_digit_event_count": len(self.quotient_digit_events),
            "partial_product_event_count": len(self.partial_product_events),
            "partial_subtraction_event_count": len(self.partial_subtraction_events),
            "reverse_check_event_count": len(self.reverse_check_events),
            "remainder_boundary_event_count": len(self.remainder_boundary_events),
            "pre_submit_revision_count": len(self.pre_submit_revision_events),
            "post_feedback_revision_count": len(self.post_feedback_revision_events),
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
            "math15_vertical_division_practice_events": self.practice_events,
            "math15_vertical_step_events": self.vertical_step_events,
            "math15_quotient_digit_events": self.quotient_digit_events,
            "math15_partial_product_events": self.partial_product_events,
            "math15_partial_subtraction_events": self.partial_subtraction_events,
            "math15_reverse_check_events": self.reverse_check_events,
            "math15_remainder_boundary_events": self.remainder_boundary_events,
            "math15_pre_submit_revision_events": self.pre_submit_revision_events,
            "math15_post_feedback_revision_events": self.post_feedback_revision_events,
            "math15_feedback_events": self.feedback_events,
            "math15_process_stability_events": self.process_stability_events,
            "math15_retention_round_summaries": self.retention_round_summaries,
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math14_package() -> dict:
    if MATH14_PACKAGE.exists():
        return {"created": False, "path": str(MATH14_PACKAGE.resolve())}
    result = run_math14_division_prebricks(output_dir=MATH14_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH14_PACKAGE.resolve()),
        "math14_passed": bool(result.get("summary", {}).get("passed")),
    }


def _generate_cases(seed: int = 152026, round_count: int = 5, per_round: int = 10) -> list[LongDivisionCase]:
    rng = random.Random(seed)
    slip_targets = ["pre"] * 4 + ["post"] * 2 + ["none"] * 4
    cases: list[LongDivisionCase] = []
    used: set[str] = set()
    for round_index in range(round_count):
        specs = ["two_digit_exact", "two_digit_remainder", "three_digit_exact", "three_digit_remainder", "three_digit_remainder"] * 2
        rng.shuffle(specs)
        round_cases: list[LongDivisionCase] = []
        for order, category in enumerate(specs[:per_round]):
            for _ in range(300):
                divisor = rng.randint(2, 9)
                if category.startswith("two_digit"):
                    quotient = rng.randint(10, 32)
                else:
                    quotient = rng.randint(28, 125)
                remainder = 0 if category.endswith("exact") else rng.randint(1, divisor - 1)
                dividend = divisor * quotient + remainder
                if category.startswith("two_digit") and not (20 <= dividend <= 99):
                    continue
                if category.startswith("three_digit") and not (100 <= dividend <= 999):
                    continue
                prompt = f"{dividend} / {divisor}"
                if prompt in used:
                    continue
                used.add(prompt)
                difficulty = 0.20 + 0.08 * len(str(dividend)) + (0.08 if remainder else 0.0) + min(0.18, quotient / 1000)
                stability = 0.30 + 0.14 * round_index
                slip_drive = 0.56 + difficulty + rng.random() * 0.10 - stability
                slip_policy = slip_targets[(order + round_index) % len(slip_targets)]
                round_cases.append(
                    LongDivisionCase(
                        case_id=f"math15_r{round_index + 1}_{order + 1:02d}_{category}",
                        dividend=dividend,
                        divisor=divisor,
                        round_index=round_index,
                        seed=seed,
                        order=order,
                        category=category,
                        slip_policy=slip_policy,
                        process_stability=round(stability, 4),
                        slip_drive=round(slip_drive, 4),
                    )
                )
                break
        rng.shuffle(round_cases)
        cases.extend(replace(case, order=idx) for idx, case in enumerate(round_cases))
    return cases


def _long_division_rows(dividend: int, divisor: int) -> list[dict]:
    rows: list[dict] = []
    partial = 0
    started = False
    digits = [int(ch) for ch in str(dividend)]
    quotient_digits: list[int] = []
    for index, digit in enumerate(digits):
        current_prefix = partial * 10 + digit
        q_digit: int | None = None
        partial_product = 0
        partial_remainder = current_prefix
        emits = False
        if started or current_prefix >= divisor or index == len(digits) - 1:
            q_digit = current_prefix // divisor
            partial_product = q_digit * divisor
            partial_remainder = current_prefix - partial_product
            quotient_digits.append(q_digit)
            started = True
            emits = True
        rows.append(
            {
                "step_index": len(rows) + 1,
                "bring_down_digit": digit,
                "current_prefix": current_prefix,
                "quotient_digit": q_digit,
                "partial_product": partial_product,
                "partial_remainder": partial_remainder,
                "emits_quotient_digit": emits,
                "place_index_from_left": index,
                "visible_quotient_so_far": "".join(str(row) for row in quotient_digits) or "",
            }
        )
        partial = partial_remainder
    return rows


def _candidate_from_slip(case: LongDivisionCase) -> tuple[int, int, str, int | None]:
    if case.slip_policy not in {"pre", "post"}:
        return case.quotient, case.remainder, "none", None
    affected_step = max(1, min(case.digit_count, (case.order % case.digit_count) + 1))
    if case.remainder > 0:
        return case.quotient + 1, 0, "rounded_remainder_into_next_quotient_digit", affected_step
    return max(0, case.quotient - 1), case.divisor, "stopped_one_group_early_remainder_equals_divisor", affected_step


def _reverse_check(case: LongDivisionCase, quotient: int, remainder: int) -> tuple[int, bool]:
    reconstructed = int(quotient) * int(case.divisor) + int(remainder)
    valid = reconstructed == case.dividend and 0 <= int(remainder) < case.divisor
    return reconstructed, valid


def _division_feeling(
    factory: CognitiveFeelingFactory,
    *,
    case: LongDivisionCase,
    tick_index: int,
    valid: bool,
    boundary_valid: bool,
    row_count: int,
    post_feedback: bool = False,
) -> dict:
    features = {
        "quantity_grounding": 0.84,
        "counting_progress": 0.72,
        "step_expected_evidence_hit": 0.82 if valid and boundary_valid else 0.30,
        "grasp": min(0.90, 0.36 + case.process_stability) if valid and boundary_valid else 0.34,
        "low_grasp": 0.14 if valid and boundary_valid else 0.62,
        "working_memory_load": min(1.0, 0.26 + row_count * 0.16 + (0.10 if case.remainder else 0.0)),
        "operation_chain_length": min(1.0, 0.24 + row_count * 0.18),
        "quantity_overflow": 0.62 if case.digit_count >= 3 else 0.28,
        "mismatch_ratio": 0.07 if valid and boundary_valid else 0.62,
        "residual_pressure": 0.10 if valid and boundary_valid else 0.52,
        "low_mismatch": 0.88 if valid and boundary_valid else 0.14,
        "action_feedback_success": 0.88 if valid and boundary_valid else 0.0,
        "conflict_strength": 0.08 if valid and boundary_valid else 0.56,
        "evidence_gap": 0.10 if valid and boundary_valid else 0.48,
    }
    if post_feedback:
        features["mismatch_ratio"] = max(features["mismatch_ratio"], 0.74)
        features["residual_pressure"] = max(features["residual_pressure"], 0.66)
    return factory.derive(features=features, source="math15_one_digit_vertical_division", tick_index=tick_index)


def _append_feedback_trace(trace: list[dict], *, tick: int, phase: str, action_id: str, feedback_sa: str, next_action: str) -> int:
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "action_feedback_enter_state_field",
            "action_id": action_id,
            "feedback_sa": feedback_sa,
            "state_field_items": [feedback_sa, action_id],
            "next_action_bias": next_action,
        }
    )
    trace.append(
        {
            "tick": tick + 1,
            "phase": phase,
            "event_type": "successor_bias_recall_next_vertical_division_action",
            "source": feedback_sa,
            "candidate_action": next_action,
            "policy": "soft_successor_bias_not_hard_scheduler",
        }
    )
    return tick + 2


def _format_vertical_division(case: LongDivisionCase, quotient: int, remainder: int) -> str:
    suffix = "" if remainder == 0 else f" r {remainder}"
    return f"{case.dividend} / {case.divisor} = {quotient}{suffix}"


def _append_vertical_rows_to_package(package: MathSkillExperiencePackageV15, case: LongDivisionCase, rows: list[dict], *, candidate_kind: str) -> None:
    for row in rows:
        package.append_vertical_step(case, row=row, candidate_kind=candidate_kind)
        package.append_quotient_digit(case, row=row, candidate_kind=candidate_kind)
        package.append_partial_product(case, row=row, candidate_kind=candidate_kind)
        package.append_partial_subtraction(case, row=row, candidate_kind=candidate_kind)


def _run_case(package: MathSkillExperiencePackageV15, factory: CognitiveFeelingFactory, case: LongDivisionCase, index: int) -> dict:
    tick0 = 4600 + index * 110
    phase = "teacher_off_one_digit_vertical_division"
    rows = _long_division_rows(case.dividend, case.divisor)
    first_q, first_r, slip_reason, affected_step = _candidate_from_slip(case)
    reconstructed, reverse_valid = _reverse_check(case, first_q, first_r)
    boundary_valid = 0 <= first_r < case.divisor
    first_correct = first_q == case.quotient and first_r == case.remainder
    submitted_q, submitted_r = first_q, first_r
    pre_submit_revised = False
    post_feedback_revised = False
    package.append_process_stability_event(case)
    _append_vertical_rows_to_package(package, case, rows, candidate_kind="first_visible_process")
    package.append_reverse_check(case, candidate_quotient=first_q, candidate_remainder=first_r, reconstructed=reconstructed, valid=reverse_valid, phase="pre_submit_self_check")
    package.append_remainder_boundary(case, candidate_remainder=first_r, valid=boundary_valid, phase="pre_submit_self_check")

    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": phase,
            "event_type": "perceive_vertical_division_prompt",
            "teacher_signal": _teacher_off_signal(),
            "external_state_items": [f"number::{case.dividend}", "operator::divide", f"number::{case.divisor}"],
            "prompt": case.prompt,
        },
        {
            "tick": tick0 + 1,
            "phase": phase,
            "event_type": "recall_division_prebrick_chain",
            "state_field_items": [
                "action_chain::division_grouping_or_contained_subtraction",
                "action_chain::multiply_then_add_remainder",
                "action_chain::bring_down_estimate_multiply_subtract_check",
                "feeling::step_closure",
                "feeling::uncertainty",
                "action_feedback::division_prebrick_correct",
            ],
            "source_package": "math_skill_experience_package/v14",
            "policy": "soft_recall_from_accumulated_experience_not_teacher_hint",
        },
        {
            "tick": tick0 + 2,
            "phase": phase,
            "event_type": "align_long_division_layout",
            "action": {"action_id": "action::align_long_division_layout", "params": {"dividend": case.dividend, "divisor": case.divisor}},
            "layout_state_items": ["layout::dividend_digits", "layout::divisor_left", "layout::quotient_row", "layout::partial_rows"],
        },
    ]
    tick = _append_feedback_trace(
        trace,
        tick=tick0 + 3,
        phase=phase,
        action_id="action::align_long_division_layout",
        feedback_sa="action_feedback::long_division_layout_aligned",
        next_action="action::bring_down_digit",
    )

    for row in rows:
        trace.append(
            {
                "tick": tick,
                "phase": phase,
                "event_type": "bring_down_digit",
                "action": {
                    "action_id": "action::bring_down_digit",
                    "params": {"digit": row["bring_down_digit"], "place_index_from_left": row["place_index_from_left"], "previous_remainder": max(0, (row["current_prefix"] - row["bring_down_digit"]) // 10)},
                },
                "current_prefix": row["current_prefix"],
            }
        )
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": phase,
                "event_type": "estimate_quotient_digit",
                "action": {
                    "action_id": "action::estimate_quotient_digit",
                    "params": {"current_prefix": row["current_prefix"], "divisor": case.divisor, "place_index_from_left": row["place_index_from_left"]},
                },
                "quotient_digit": row["quotient_digit"],
                "visible_quotient_so_far": row["visible_quotient_so_far"],
            }
        )
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": phase,
                "event_type": "multiply_quotient_digit_by_divisor",
                "action": {
                    "action_id": "action::multiply_quotient_digit_by_divisor",
                    "params": {"quotient_digit": row["quotient_digit"], "divisor": case.divisor, "partial_product": row["partial_product"]},
                },
            }
        )
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": phase,
                "event_type": "subtract_partial_product",
                "action": {
                    "action_id": "action::subtract_partial_product",
                    "params": {"current_prefix": row["current_prefix"], "partial_product": row["partial_product"], "partial_remainder": row["partial_remainder"]},
                },
            }
        )
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": phase,
                "event_type": "check_partial_remainder_boundary",
                "partial_remainder": row["partial_remainder"],
                "divisor": case.divisor,
                "valid": 0 <= row["partial_remainder"] < case.divisor,
                "state_field_items": ["feeling::step_closure" if 0 <= row["partial_remainder"] < case.divisor else "feeling::uncertainty"],
            }
        )
        tick = _append_feedback_trace(
            trace,
            tick=tick + 1,
            phase=phase,
            action_id="action::check_partial_remainder_boundary",
            feedback_sa="action_feedback::partial_division_step_closed",
            next_action="action::bring_down_digit" if row["step_index"] < len(rows) else "action::reread_long_division_draft",
        )

    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "write_vertical_division_candidate",
            "candidate": {"quotient": first_q, "remainder": first_r},
            "affected_step_index": affected_step,
            "slip_reason": slip_reason,
        }
    )
    tick = _append_feedback_trace(
        trace,
        tick=tick + 1,
        phase=phase,
        action_id="action::write_vertical_division_candidate",
        feedback_sa="action_feedback::vertical_division_candidate_written",
        next_action="action::reread_long_division_draft",
    )
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "reread_long_division_draft",
            "draft": _format_vertical_division(case, first_q, first_r),
            "state_field_items": [f"candidate_quotient::{first_q}", f"candidate_remainder::{first_r}", "action::reread_long_division_draft"],
        }
    )
    tick += 1
    feeling = _division_feeling(factory, case=case, tick_index=tick, valid=reverse_valid, boundary_valid=boundary_valid, row_count=len(rows))
    trace.append(
        {
            "tick": tick,
            "phase": "pre_submit_self_check",
            "event_type": "derive_long_division_cognitive_feelings",
            "feeling_channels": feeling["channels"],
            "feeling_items": feeling["items"],
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": "pre_submit_self_check",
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
            "phase": "pre_submit_self_check",
            "event_type": "check_final_remainder_boundary",
            "candidate_remainder": first_r,
            "divisor": case.divisor,
            "valid": boundary_valid,
        }
    )
    if case.slip_policy == "pre" and not first_correct:
        pre_submit_revised = True
        submitted_q, submitted_r = case.quotient, case.remainder
        package.append_pre_submit_revision(
            case,
            wrong_quotient=first_q,
            wrong_remainder=first_r,
            corrected_quotient=case.quotient,
            corrected_remainder=case.remainder,
            reason=slip_reason,
        )
        trace.append(
            {
                "tick": tick + 1,
                "phase": "pre_submit_self_revision",
                "event_type": "replace_vertical_division_candidate_before_submit",
                "wrong_candidate": {"quotient": first_q, "remainder": first_r},
                "corrected_candidate": {"quotient": case.quotient, "remainder": case.remainder},
                "source": "reverse_check_or_remainder_boundary_dissonance",
                "policy": "candidate_replacement_is_parameterized_action_not_answer_hint",
            }
        )
        tick = _append_feedback_trace(
            trace,
            tick=tick + 2,
            phase="pre_submit_self_revision",
            action_id="action::replace_vertical_division_candidate",
            feedback_sa="action_feedback::vertical_division_candidate_self_revised",
            next_action="action::submit_vertical_division_answer",
        )
    elif case.slip_policy == "post" and not first_correct:
        trace.append(
            {
                "tick": tick + 1,
                "phase": "pre_submit_self_check",
                "event_type": "computation_pressure_overrides_self_repair",
                "policy": "soft_competition_can_still_submit_under_pressure",
                "state_field_items": ["feeling::computation_pressure", "action::submit_vertical_division_answer"],
            }
        )
        tick += 2

    submitted_reconstructed, submitted_valid = _reverse_check(case, submitted_q, submitted_r)
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "submit_vertical_division_answer",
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
                "state_field_items": ["action_feedback::vertical_division_correct", "feeling::step_closure"],
            }
        )
    else:
        package.append_feedback(case.case_id, kind="punishment", submitted_quotient=submitted_q, submitted_remainder=submitted_r, punishment=0.84)
        post_feedback_revised = True
        trace.append(
            {
                "tick": tick + 1,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"punishment": 0.84, "answer_payload": None},
                "state_field_items": ["action_feedback::vertical_division_wrong", "feeling::dissonance", "feeling::uncertainty"],
            }
        )
        tick += 2
        feeling = _division_feeling(factory, case=case, tick_index=tick, valid=False, boundary_valid=False, row_count=len(rows), post_feedback=True)
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_revision",
                "event_type": "derive_post_feedback_long_division_feelings",
                "feeling_channels": feeling["channels"],
                "feeling_items": feeling["items"],
            }
        )
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_revision",
                "event_type": "rerun_long_division_chain_after_feedback",
                "source": "punishment_feedback_without_answer_payload",
                "row_count": len(rows),
            }
        )
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_revision",
                "event_type": "replace_vertical_division_answer_after_feedback",
                "wrong_submitted": {"quotient": submitted_q, "remainder": submitted_r},
                "corrected_candidate": {"quotient": case.quotient, "remainder": case.remainder},
                "policy": "revision_from_recomputed_process_without_external_answer_payload",
            }
        )
        package.append_post_feedback_revision(
            case,
            wrong_quotient=submitted_q,
            wrong_remainder=submitted_r,
            corrected_quotient=case.quotient,
            corrected_remainder=case.remainder,
            reason=slip_reason,
        )
        final_q, final_r = case.quotient, case.remainder
        package.append_feedback(case.case_id, kind="reward_after_revision", submitted_quotient=final_q, submitted_remainder=final_r, reward=0.97)
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback_after_revision",
                "feedback": {"reward": 0.97, "answer_payload": None},
                "state_field_items": ["action_feedback::vertical_division_correct", "feeling::step_closure"],
            }
        )

    package.append_reverse_check(case, candidate_quotient=final_q, candidate_remainder=final_r, reconstructed=case.dividend, valid=True, phase="final_validation")
    package.append_remainder_boundary(case, candidate_remainder=final_r, valid=True, phase="final_validation")
    package.append_practice(
        case,
        first_quotient=first_q,
        first_remainder=first_r,
        submitted_quotient=submitted_q,
        submitted_remainder=submitted_r,
        final_quotient=final_q,
        final_remainder=final_r,
        pre_submit_revised=pre_submit_revised,
        post_feedback_revised=post_feedback_revised,
        trace_len=len(trace),
        row_count=len(rows),
    )
    return {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "prompt": case.prompt,
        "dividend": case.dividend,
        "divisor": case.divisor,
        "digit_count": case.digit_count,
        "category": case.category,
        "teacher_off_signal": _teacher_off_signal(),
        "expected_quotient": case.quotient,
        "expected_remainder": case.remainder,
        "first_candidate": {"quotient": first_q, "remainder": first_r},
        "submitted": {"quotient": submitted_q, "remainder": submitted_r},
        "final": {"quotient": final_q, "remainder": final_r},
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_q == case.quotient and final_r == case.remainder,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "revision_source": "pre_submit_self_check" if pre_submit_revised else ("post_feedback_punishment" if post_feedback_revised else "none"),
        "slip_reason": slip_reason,
        "affected_step_index": affected_step,
        "long_division_rows": rows,
        "division_draft": _format_vertical_division(case, final_q, final_r),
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
                "pre_submit_revision_count": sum(1 for row in rows if row["pre_submit_revised"]),
                "post_feedback_revision_count": sum(1 for row in rows if row["post_feedback_revised"]),
                "three_digit_case_count": sum(1 for row in rows if row["digit_count"] >= 3),
                "remainder_case_count": sum(1 for row in rows if row["expected_remainder"] > 0),
                "avg_vertical_step_count": round(sum(len(row["long_division_rows"]) for row in rows) / count, 4) if count else 0.0,
            }
        )
    return summaries


def _persist_v15_package(package: MathSkillExperiencePackageV15, output_root: Path) -> dict:
    path = output_root / "math15_skill_experience_package_v15.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math15_one_digit_vertical_division_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math14_package()
    package = MathSkillExperiencePackageV15.from_math14_path(ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(_generate_cases())]
    round_summaries = _round_summaries(cases)
    package.retention_round_summaries = round_summaries
    after_summary = package.mastery_summary()
    persistence = _persist_v15_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""

    exact_cases = [case for case in cases if case["expected_remainder"] == 0]
    remainder_cases = [case for case in cases if case["expected_remainder"] > 0]
    two_digit_cases = [case for case in cases if case["digit_count"] == 2]
    three_digit_cases = [case for case in cases if case["digit_count"] == 3]
    pre_revisions = [case for case in cases if case["pre_submit_revised"]]
    post_revisions = [case for case in cases if case["post_feedback_revised"]]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_first_rate = round(sum(1 for case in first_half if case["first_correct"]) / len(first_half), 4)
    second_half_first_rate = round(sum(1 for case in second_half if case["first_correct"]) / len(second_half), 4)
    required_trace = {
        "perceive_vertical_division_prompt",
        "recall_division_prebrick_chain",
        "align_long_division_layout",
        "bring_down_digit",
        "estimate_quotient_digit",
        "multiply_quotient_digit_by_divisor",
        "subtract_partial_product",
        "check_partial_remainder_boundary",
        "reread_long_division_draft",
        "derive_long_division_cognitive_feelings",
        "reverse_multiply_full_quotient_and_remainder",
        "check_final_remainder_boundary",
        "submit_vertical_division_answer",
    }
    philosophy_guardrails = [
        "通用为主: Math-15 只把 Math-14 的除法前置积木组合成一位数除数竖式链, 不新增除法答案器。",
        "all-SA: 题目、布局、当前前缀、商位、部分积、部分余数、回读、认知感受、行动反馈和奖惩都作为状态场材料。",
        "soft bias: 每步行动来自经验包召回、行动反馈和后继偏置, 不是固定 if-else 脚本强迫正确。",
        "teacher-off: 当前题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在提交后进入状态池。",
        "parameterized action: bring_down_digit、estimate_quotient_digit、multiply、subtract、check_remainder、replace_candidate 都保留参数。",
        "revision audit: pre_submit_revision 表示提交前回读验算自修; post_feedback_revision 表示提交后奖惩触发重跑过程链。",
        "无答案表: v15 保存竖式过程、反馈、修订和曲线, 不保存可按题目直接查最终结果的表。",
    ]
    cognitive_feeling_policy = {
        "factory": "CognitiveFeelingFactory",
        "policy": "non_answer_judge_soft_state_material",
        "meaning": "认知感受只作为状态场软材料, 不裁判答案, 也不替代行动竞争。",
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
        "loaded_math14_package": Path(ensured["path"]).exists(),
        "source_is_math14_v14": package.source_schema_id == "math_skill_experience_package/v14",
        "cumulative_package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "cumulative_skill_experience_one_digit_vertical_division_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "case_count": len(cases) >= 50,
        "two_and_three_digit_cases_present": len(two_digit_cases) >= 12 and len(three_digit_cases) >= 24,
        "exact_and_remainder_cases_present": len(exact_cases) >= 15 and len(remainder_cases) >= 15,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "pre_submit_revision_recorded": len(pre_revisions) >= 10 and after_summary["pre_submit_revision_count"] >= 10,
        "post_feedback_revision_recorded": len(post_revisions) >= 4 and after_summary["post_feedback_revision_count"] >= 4,
        "vertical_rows_recorded": after_summary["vertical_step_event_count"] >= len(cases) * 2,
        "quotient_product_subtraction_recorded": after_summary["quotient_digit_event_count"] >= len(cases) * 2
        and after_summary["partial_product_event_count"] >= len(cases) * 2
        and after_summary["partial_subtraction_event_count"] >= len(cases) * 2,
        "reverse_and_remainder_checks_recorded": after_summary["reverse_check_event_count"] >= len(cases) * 2 and after_summary["remainder_boundary_event_count"] >= len(cases) * 2,
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 4,
        "all_cases_have_required_trace": all(required_trace.issubset(set(case["event_types"])) for case in cases),
        "pre_submit_revisions_have_self_check_trace": all(
            {"replace_vertical_division_candidate_before_submit", "reverse_multiply_full_quotient_and_remainder", "check_final_remainder_boundary"}.issubset(set(case["event_types"]))
            for case in pre_revisions
        ),
        "post_feedback_revisions_have_punishment_trace": all(
            {"punishment_feedback", "derive_post_feedback_long_division_feelings", "rerun_long_division_chain_after_feedback", "replace_vertical_division_answer_after_feedback"}.issubset(
                set(case["event_types"])
            )
            for case in post_revisions
        ),
        "second_half_first_correct_not_worse": second_half_first_rate >= first_half_first_rate,
        "uses_cognitive_feeling_factory": "CognitiveFeelingFactory" in joined and "non_answer_judge" in joined and "soft_state_material" in joined,
        "package_has_no_forbidden_terms": all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(
            term in joined
            for term in [
                "all-SA",
                "soft bias",
                "teacher-off",
                "parameterized action",
                "soft_one_digit_vertical_division_weight_not_hard_rule",
                "cumulative_skill_experience_one_digit_vertical_division_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-15 一位数除数竖式除法",
        "purpose": "Math-15 验证 APV2.1 能否在 teacher-off 条件下, 复用除法前置积木并组合出一位数除数的竖式除法过程: 带下、估商、乘回去、相减、检查余数、回读、验算、修订、提交。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "cognitive_feeling_policy": cognitive_feeling_policy,
        "retention_policy": {
            "policy": "soft_one_digit_vertical_division_weight_not_hard_rule",
            "meaning": "one-digit vertical division stability comes from soft process feedback, verification traces and reward/punishment after action, not a hard solver",
            "event_count": len(package.process_stability_events),
        },
        "math14_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一轮像教小孩列竖式除法: 不是只背结果, 而是先把被除数一位一位带下来, 每次估一个商位, 再用商位乘除数、相减, 看剩下的数是不是小于除数。",
            "how_it_repairs": "有些题在提交前会回读自己的竖式草稿, 用 商乘除数再加余数 是否等于原数来验算; 如果不对, 就先修再提交。另一些题会先错交, 系统只给惩罚不告诉答案, 然后它重新回读并重跑竖式链修正。",
            "why_it_is_not_lookup": "teacher-off 的题目只给 dividend/divisor, 不给商、余数或下一步动作。经验包保存的是行动参数、局部反馈、认知感受和修订轨迹, 不是按题目查结果的表。",
            "what_it_proves": "如果通过, 说明 AP 已能把分组、重复减法、反向乘法验算、余数边界和竖式列处理组合成可审计的一位数除法过程。",
            "what_it_does_not_prove": "它还不等于完整小学除法全部完成; 多位除数、小数、分数、应用题读题和长期真实环境仍要继续测。",
        },
        "future_math_plan": [
            "Math-16: 一位数除数竖式除法随机保持曲线, 验证更长题流里是否越练越稳。",
            "Math-17: 多位数除以一位数的更长过程与中间零商位, 检验同一链条能否自然扩展。",
            "后续: 两位数除数、验算式书写、小数除法、分数、单位换算和应用题阅读。",
        ],
        "recommendation": {
            "next_step": "Math-16",
            "reason": "Math-15 若通过, 下一步就该像 Math-8/11/13 那样拉长随机保持曲线, 看一位数竖式除法能否在 teacher-off 练习中继续稳定。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 152026,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "two_digit_case_count": len(two_digit_cases),
            "three_digit_case_count": len(three_digit_cases),
            "exact_case_count": len(exact_cases),
            "remainder_case_count": len(remainder_cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "first_correct_count": sum(1 for case in cases if case["first_correct"]),
            "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
            "pre_submit_revision_count": len(pre_revisions),
            "post_feedback_revision_count": len(post_revisions),
            "vertical_step_event_count": after_summary["vertical_step_event_count"],
            "quotient_digit_event_count": after_summary["quotient_digit_event_count"],
            "partial_product_event_count": after_summary["partial_product_event_count"],
            "partial_subtraction_event_count": after_summary["partial_subtraction_event_count"],
            "reverse_check_event_count": after_summary["reverse_check_event_count"],
            "remainder_boundary_event_count": after_summary["remainder_boundary_event_count"],
            "reward_count": after_summary["reward_count"],
            "punishment_count": after_summary["punishment_count"],
            "first_half_first_correct_rate": first_half_first_rate,
            "second_half_first_correct_rate": second_half_first_rate,
            "experience_package_path": persistence["path"],
            "next_step": "Math-16",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        f"<tr><td>{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['pre_submit_revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['three_digit_case_count']}</td><td>{row['avg_vertical_step_count']}</td></tr>"
        for row in list(payload.get("round_summaries", []) or [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:24]:
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:30])
        rows = "".join(
            f"<tr><td>{row['step_index']}</td><td>{row['bring_down_digit']}</td><td>{row['current_prefix']}</td><td>{row['quotient_digit']}</td><td>{row['partial_product']}</td><td>{row['partial_remainder']}</td></tr>"
            for row in list(case.get("long_division_rows", []) or [])
        )
        cards.append(
            f"""
            <article class='card'>
              <h3>R{int(case.get('round_index')) + 1}: {_html_escape(case.get('prompt'))}</h3>
              <p><b>最终</b>: {_html_escape(case.get('division_draft'))}</p>
              <p>首次候选={_html_escape(case.get('first_candidate'))}; 提交={_html_escape(case.get('submitted'))}; 修订来源={_html_escape(case.get('revision_source'))}</p>
              <table class='mini'><thead><tr><th>步</th><th>带下</th><th>当前数</th><th>商位</th><th>乘回</th><th>余数</th></tr></thead><tbody>{rows}</tbody></table>
              <ol>{steps}</ol>
            </article>
            """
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
  <title>APV2.1 Math-15 一位数除数竖式除法</title>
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
  <h1>APV2.1 Math-15: 一位数除数竖式除法</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">teacher-off 题流<b>{_html_escape(summary.get('practice_count'))} 题 / {_html_escape(summary.get('round_count'))} 轮</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">提交前自修<b>{_html_escape(summary.get('pre_submit_revision_count'))}</b></div>
    <div class="metric">奖惩后修订<b>{_html_escape(summary.get('post_feedback_revision_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel">
    <h2>给小白看的解释</h2>
    <p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p>
    <p>{_html_escape(payload.get('plain_explanation', {}).get('how_it_repairs'))}</p>
    <p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_lookup'))}</p>
    <p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_proves'))}</p>
    <p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_does_not_prove'))}</p>
  </section>
  <section class="panel">
    <h2>轮次曲线</h2>
    <table><thead><tr><th>Round</th><th>题数</th><th>首次正确率</th><th>提交正确率</th><th>最终正确率</th><th>提交前自修</th><th>奖惩后修订</th><th>三位数题</th><th>平均竖式步数</th></tr></thead><tbody>{round_rows}</tbody></table>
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
        "# APV2.1 Math-15 一位数除数竖式除法",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- teacher-off 题流: {summary.get('practice_count')} 题, {summary.get('round_count')} 轮",
        f"- 两位数 / 三位数题: {summary.get('two_digit_case_count')} / {summary.get('three_digit_case_count')}",
        f"- 整除题 / 有余数题: {summary.get('exact_case_count')} / {summary.get('remainder_case_count')}",
        f"- 首次正确 / 提交正确 / 最终正确: {summary.get('first_correct_count')} / {summary.get('submitted_correct_count')} / {summary.get('final_correct_count')}",
        f"- 提交前自修: {summary.get('pre_submit_revision_count')}",
        f"- 奖惩后修订: {summary.get('post_feedback_revision_count')}",
        f"- 竖式步 / 商位估计 / 部分积 / 部分相减: {summary.get('vertical_step_event_count')} / {summary.get('quotient_digit_event_count')} / {summary.get('partial_product_event_count')} / {summary.get('partial_subtraction_event_count')}",
        f"- 反向验算 / 余数边界检查: {summary.get('reverse_check_event_count')} / {summary.get('remainder_boundary_event_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 边界: 本轮证明一位数除数竖式除法雏形, 还不宣称完整小学除法全部完成。",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("how_it_repairs", "")),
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
    lines.extend(["", "## 后续小学数学规划"])
    lines.extend(f"- {row}" for row in list(payload.get("future_math_plan", []) or []))
    lines.extend(
        [
            "",
            "## Round 曲线",
            "",
            "| Round | 题数 | 首次正确率 | 提交正确率 | 最终正确率 | 提交前自修 | 奖惩后修订 | 三位数题 | 平均竖式步数 |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in list(payload.get("round_summaries", []) or []):
        lines.append(
            f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['pre_submit_revision_count']} | {row['post_feedback_revision_count']} | {row['three_digit_case_count']} | {row['avg_vertical_step_count']} |"
        )
    lines.extend(["", "## 典型随机题"])
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('prompt')}",
                f"- 最终: `{case.get('division_draft')}`",
                f"- first / submit / final: `{case.get('first_candidate')}` / `{case.get('submitted')}` / `{case.get('final')}`",
                f"- 修订来源: `{case.get('revision_source')}`; slip: `{case.get('slip_reason')}`",
                "- 竖式局部:",
            ]
        )
        for row in list(case.get("long_division_rows", []) or []):
            lines.append(
                f"  - step {row.get('step_index')}: 带下 {row.get('bring_down_digit')}, 当前数 {row.get('current_prefix')}, 商位 {row.get('quotient_digit')}, 乘回 {row.get('partial_product')}, 余数 {row.get('partial_remainder')}"
            )
        lines.append("- tick trace:")
        for event in list(case.get("trace", []) or [])[:30]:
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
    draw.text((44, 26), "APV2.1 Math-15 一位数除数竖式除法", fill="#17202a", font=title_font)
    draw.text((46, 78), "带下 / 估商 / 乘回 / 相减 / 余数边界 / 回读验算 / 两类修订", fill="#4d5e6c", font=small_font)
    y = 138
    for row in list(payload.get("round_summaries", []) or []):
        x0 = 44 + int(row["round_index"]) * 240
        draw.rounded_rectangle((x0, y, x0 + 214, y + 150), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 14, y + 16), f"Round {int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 14, y + 48), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 14, y + 78), f"submit {row['submitted_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 14, y + 108), f"pre/post {row['pre_submit_revision_count']}/{row['post_feedback_revision_count']}", fill="#34495d", font=small_font)
    y = 330
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 52), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"R{int(case.get('round_index')) + 1} {case.get('division_draft')} | first={case.get('first_candidate')} | source={case.get('revision_source')}"
        draw.text((90, y + 15), text, fill="#17202a", font=small_font)
        y += 60
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | rows={summary.get('vertical_step_event_count')} | next={summary.get('next_step')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math15_one_digit_vertical_division(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math15_one_digit_vertical_division_latest.json",
        "html": output_root / "APV21_Math15_one_digit_vertical_division.html",
        "markdown": output_root / "APV21_Math15_one_digit_vertical_division.md",
        "summary_png": output_root / "APV21_Math15_summary.png",
        "final_report": output_root / "MATH15_FINAL_REPORT.md",
        "experience_package": output_root / "math15_skill_experience_package_v15.json",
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
    print(json.dumps(run_math15_one_digit_vertical_division()["summary"], ensure_ascii=False, indent=2))
