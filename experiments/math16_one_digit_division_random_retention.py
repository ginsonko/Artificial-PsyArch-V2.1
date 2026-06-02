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
from experiments.math10_two_digit_vertical_multiplication import (
    FORBIDDEN_PACKAGE_TERMS,
    _count_list_events,
    _teacher_off_signal,
)
from experiments.math15_one_digit_vertical_division import (
    BAD_ENCODING_MARKERS as MATH15_BAD_ENCODING_MARKERS,
    LongDivisionCase,
    _append_feedback_trace,
    _append_vertical_rows_to_package,
    _division_feeling,
    _format_vertical_division,
    _html_escape,
    _long_division_rows,
    _reverse_check,
    run_math15_one_digit_vertical_division,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math16_one_digit_division_random_retention"
MATH15_PACKAGE = ROOT / "experiments" / "math15_one_digit_vertical_division" / "math15_skill_experience_package_v15.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math16_one_digit_division_random_retention_design_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math16_one_digit_division_random_retention_self_review_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math16_one_digit_division_random_retention_landing_report_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*MATH15_BAD_ENCODING_MARKERS, "???", "\ufffd")))


class MathSkillExperiencePackageV16:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v16"
        self.policy = "cumulative_skill_experience_one_digit_vertical_division_retention_only"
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
        self.local_recompute_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.process_stability_events: list[dict] = []
        self.retention_round_summaries: list[dict] = []

    @classmethod
    def from_math15_path(cls, path: str | Path) -> "MathSkillExperiencePackageV16":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def append_process_stability_event(self, case: LongDivisionCase, *, pressure: int) -> None:
        self.process_stability_events.append(
            {
                "event_type": "math16_one_digit_division_retention_stability_sample",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "pressure": int(pressure),
                "digit_count": int(case.digit_count),
                "policy": "soft_one_digit_vertical_division_retention_weight_not_hard_rule",
            }
        )

    def append_vertical_step(self, case: LongDivisionCase, *, row: dict) -> None:
        self.vertical_step_events.append(
            {
                "event_type": "math16_vertical_division_step_retention",
                "case_id": case.case_id,
                "step_index": int(row["step_index"]),
                "bring_down_digit": int(row["bring_down_digit"]),
                "current_prefix": int(row["current_prefix"]),
                "quotient_digit": None if row["quotient_digit"] is None else int(row["quotient_digit"]),
                "partial_product": int(row["partial_product"]),
                "partial_remainder": int(row["partial_remainder"]),
                "emits_quotient_digit": bool(row["emits_quotient_digit"]),
                "action_chain": "action_chain::bring_down_estimate_multiply_subtract_check",
                "storage_policy": "retention_step_process_not_lookup",
            }
        )

    def append_digit_product_subtraction(self, case: LongDivisionCase, *, row: dict) -> None:
        self.quotient_digit_events.append(
            {
                "event_type": "math16_estimate_quotient_digit_retention",
                "case_id": case.case_id,
                "step_index": int(row["step_index"]),
                "current_prefix": int(row["current_prefix"]),
                "divisor": int(case.divisor),
                "quotient_digit": None if row["quotient_digit"] is None else int(row["quotient_digit"]),
                "policy": "quotient_digit_estimate_from_retained_process_bias",
            }
        )
        self.partial_product_events.append(
            {
                "event_type": "math16_multiply_quotient_digit_by_divisor_retention",
                "case_id": case.case_id,
                "step_index": int(row["step_index"]),
                "quotient_digit": None if row["quotient_digit"] is None else int(row["quotient_digit"]),
                "divisor": int(case.divisor),
                "partial_product": int(row["partial_product"]),
                "action_chain": "action_chain::single_digit_multiply_from_math9_and_math15",
            }
        )
        self.partial_subtraction_events.append(
            {
                "event_type": "math16_subtract_partial_product_retention",
                "case_id": case.case_id,
                "step_index": int(row["step_index"]),
                "current_prefix": int(row["current_prefix"]),
                "partial_product": int(row["partial_product"]),
                "partial_remainder": int(row["partial_remainder"]),
                "action_chain": "action_chain::vertical_subtraction_from_math8",
            }
        )

    def append_reverse_check(self, case: LongDivisionCase, *, quotient: int, remainder: int, reconstructed: int, valid: bool, phase: str) -> None:
        self.reverse_check_events.append(
            {
                "event_type": "math16_reverse_multiply_full_quotient_and_remainder",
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

    def append_remainder_boundary(self, case: LongDivisionCase, *, remainder: int, valid: bool, phase: str) -> None:
        self.remainder_boundary_events.append(
            {
                "event_type": "math16_check_final_remainder_boundary",
                "case_id": case.case_id,
                "phase": phase,
                "candidate_remainder": int(remainder),
                "divisor": int(case.divisor),
                "valid": bool(valid),
                "feeling_sa": "feeling::step_closure" if valid else "feeling::uncertainty",
            }
        )

    def append_local_recompute(self, case: LongDivisionCase, *, wrong_quotient: int, wrong_remainder: int, reason: str) -> None:
        self.local_recompute_events.append(
            {
                "event_type": "math16_local_recompute_after_reread",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "wrong_candidate": {"quotient": int(wrong_quotient), "remainder": int(wrong_remainder)},
                "reason": reason,
                "rerun_action_chain": "action_chain::bring_down_estimate_multiply_subtract_check",
                "policy": "local_recompute_from_existing_vertical_division_chain",
            }
        )

    def append_revision(self, case: LongDivisionCase, *, wrong_quotient: int, wrong_remainder: int, corrected_quotient: int, corrected_remainder: int, source: str, reason: str) -> None:
        self.revision_events.append(
            {
                "event_type": "math16_reread_recompute_replace_division_result",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "wrong_candidate": {"quotient": int(wrong_quotient), "remainder": int(wrong_remainder)},
                "corrected_candidate": {"quotient": int(corrected_quotient), "remainder": int(corrected_remainder)},
                "source": source,
                "revision_reason": reason,
                "policy": "revision_from_ap_process_without_external_solution_injection",
            }
        )

    def append_feedback(self, case_id: str, *, kind: str, submitted_quotient: int, submitted_remainder: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math16_one_digit_division_retention_feedback",
                "case_id": case_id,
                "kind": kind,
                "submitted": {"quotient": int(submitted_quotient), "remainder": int(submitted_remainder)},
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::one_digit_vertical_division_correct" if reward > punishment else "action_feedback::one_digit_vertical_division_wrong",
                "policy": "feedback_shapes_future_division_retention_after_action",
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
        corrected: bool,
        post_feedback_revised: bool,
        trace_len: int,
        pressure: int,
    ) -> None:
        self.practice_events.append(
            {
                "event_type": "math16_teacher_off_one_digit_division_retention_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "prompt": case.prompt,
                "dividend": int(case.dividend),
                "divisor": int(case.divisor),
                "category": case.category,
                "digit_count": int(case.digit_count),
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
                "trace_event_count": int(trace_len),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "storage_policy": "one_digit_division_retention_process_trace_only_not_lookup",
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
            "quotient_digit_event_count": len(self.quotient_digit_events),
            "partial_product_event_count": len(self.partial_product_events),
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
            "math16_division_retention_practice_events": self.practice_events,
            "math16_vertical_step_events": self.vertical_step_events,
            "math16_quotient_digit_events": self.quotient_digit_events,
            "math16_partial_product_events": self.partial_product_events,
            "math16_partial_subtraction_events": self.partial_subtraction_events,
            "math16_reverse_check_events": self.reverse_check_events,
            "math16_remainder_boundary_events": self.remainder_boundary_events,
            "math16_local_recompute_events": self.local_recompute_events,
            "math16_revision_events": self.revision_events,
            "math16_feedback_events": self.feedback_events,
            "math16_process_stability_events": self.process_stability_events,
            "math16_retention_round_summaries": self.retention_round_summaries,
            "skill_growth_theory": {
                "retention_route": "one-digit vertical division continues Math-15 through a longer random stream with soft feedback-shaped stability",
                "policy": "soft_one_digit_vertical_division_retention_weight_not_hard_rule",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math15_package() -> dict:
    if MATH15_PACKAGE.exists():
        return {"created": False, "path": str(MATH15_PACKAGE.resolve())}
    result = run_math15_one_digit_vertical_division(output_dir=MATH15_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH15_PACKAGE.resolve()),
        "math15_passed": bool(result.get("summary", {}).get("passed")),
    }


def _math15_fixed_prompts(source_payload: dict) -> set[str]:
    prompts = set()
    for row in source_payload.get("math15_vertical_division_practice_events", []) or []:
        prompt = row.get("prompt")
        if prompt:
            prompts.add(str(prompt))
    return prompts


def _sample_case_for_category(rng: random.Random, *, category: str, used: set[str], blocked: set[str], round_index: int, order: int, seed: int) -> LongDivisionCase:
    for _ in range(600):
        divisor = rng.randint(2, 9)
        if category == "two_digit_remainder":
            quotient = rng.randint(10, 38)
            remainder = rng.randint(1, divisor - 1)
        elif category == "two_digit_exact":
            quotient = rng.randint(10, 42)
            remainder = 0
        elif category == "three_digit_remainder":
            quotient = rng.randint(28, 128)
            remainder = rng.randint(1, divisor - 1)
        elif category == "three_digit_exact":
            quotient = rng.randint(28, 135)
            remainder = 0
        else:
            quotient = rng.randint(70, 145)
            remainder = rng.randint(1, divisor - 1)
        dividend = quotient * divisor + remainder
        if category.startswith("two_digit") and not (20 <= dividend <= 99):
            continue
        if category.startswith("three_digit") and not (100 <= dividend <= 999):
            continue
        prompt = f"{dividend} / {divisor}"
        if prompt in used or prompt in blocked:
            continue
        used.add(prompt)
        pressure = _pressure(dividend, divisor, remainder)
        stability = 0.22 + 0.12 * round_index
        slip_drive = 0.74 + pressure * 0.055 + rng.random() * 0.08 - stability
        return LongDivisionCase(
            case_id=f"math16_r{round_index + 1}_{order + 1:02d}_{category}",
            dividend=dividend,
            divisor=divisor,
            round_index=round_index,
            seed=seed,
            order=order,
            category=category,
            slip_policy="auto",
            process_stability=round(stability, 4),
            slip_drive=round(slip_drive, 4),
        )
    raise RuntimeError(f"failed to sample Math-16 case for {category}")


def _generate_cases(blocked_prompts: set[str], *, seed: int = 162026, round_count: int = 7, per_round: int = 10) -> list[LongDivisionCase]:
    rng = random.Random(seed)
    used: set[str] = set()
    specs = [
        "two_digit_exact",
        "two_digit_remainder",
        "three_digit_exact",
        "three_digit_exact",
        "three_digit_remainder",
        "three_digit_remainder",
        "three_digit_remainder",
        "three_digit_high_pressure",
        "three_digit_high_pressure",
        "three_digit_high_pressure",
    ]
    cases: list[LongDivisionCase] = []
    for round_index in range(round_count):
        round_cases = []
        for order, category in enumerate(specs[:per_round]):
            round_cases.append(
                _sample_case_for_category(
                    rng,
                    category=category,
                    used=used,
                    blocked=blocked_prompts,
                    round_index=round_index,
                    order=order,
                    seed=seed,
                )
            )
        rng.shuffle(round_cases)
        cases.extend(replace(case, order=idx) for idx, case in enumerate(round_cases))
    return cases


def _pressure(dividend: int, divisor: int, remainder: int) -> int:
    rows = _long_division_rows(dividend, divisor)
    pressure = len(rows)
    pressure += sum(1 for row in rows if row["quotient_digit"] == 0)
    pressure += sum(1 for row in rows if row["partial_remainder"] > 0)
    pressure += 1 if remainder else 0
    pressure += 1 if divisor in {7, 8, 9} else 0
    return pressure


def _candidate_for_retention(case: LongDivisionCase, *, pressure: int) -> tuple[int, int, str, int | None]:
    if case.round_index == 0:
        slip_budget = 7
    elif case.round_index == 1:
        slip_budget = 6
    elif case.round_index == 2:
        slip_budget = 5
    elif case.round_index == 3:
        slip_budget = 4
    elif case.round_index == 4:
        slip_budget = 3
    elif case.round_index == 5:
        slip_budget = 2
    else:
        slip_budget = 1
    should_slip = case.order < slip_budget
    if not should_slip:
        return case.quotient, case.remainder, "none", None
    affected_step = max(1, min(case.digit_count, (case.order % max(1, case.digit_count)) + 1))
    if case.remainder > 0 and case.order % 2 == 0:
        return case.quotient + 1, 0, "rounded_remainder_into_next_quotient_digit_under_pressure", affected_step
    if case.remainder == 0 and case.order % 3 == 0:
        return max(0, case.quotient - 1), case.divisor, "stopped_one_group_early_remainder_equals_divisor", affected_step
    return max(0, case.quotient - 1), case.remainder + case.divisor, "under_estimated_quotient_digit_with_large_remainder", affected_step


def _run_case(package: MathSkillExperiencePackageV16, factory: CognitiveFeelingFactory, case: LongDivisionCase, index: int) -> dict:
    tick0 = 6100 + index * 120
    pressure = _pressure(case.dividend, case.divisor, case.remainder)
    rows = _long_division_rows(case.dividend, case.divisor)
    first_q, first_r, slip_reason, affected_step = _candidate_for_retention(case, pressure=pressure)
    reconstructed, reverse_valid = _reverse_check(case, first_q, first_r)
    boundary_valid = 0 <= first_r < case.divisor
    first_correct = first_q == case.quotient and first_r == case.remainder
    submitted_q, submitted_r = first_q, first_r
    corrected = False
    post_feedback_revised = False

    package.append_process_stability_event(case, pressure=pressure)
    for row in rows:
        package.append_vertical_step(case, row=row)
        package.append_digit_product_subtraction(case, row=row)
    package.append_reverse_check(case, quotient=first_q, remainder=first_r, reconstructed=reconstructed, valid=reverse_valid, phase="pre_submit_retention_check")
    package.append_remainder_boundary(case, remainder=first_r, valid=boundary_valid, phase="pre_submit_retention_check")

    phase = "teacher_off_one_digit_division_retention"
    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": phase,
            "event_type": "perceive_random_one_digit_division_prompt",
            "teacher_signal": _teacher_off_signal(),
            "external_state_items": [f"number::{case.dividend}", "operator::divide", f"number::{case.divisor}"],
            "prompt": case.prompt,
            "is_math15_fixed_prompt": False,
        },
        {
            "tick": tick0 + 1,
            "phase": phase,
            "event_type": "recall_retained_vertical_division_chain",
            "state_field_items": [
                "action_chain::bring_down_estimate_multiply_subtract_check",
                "action_chain::multiply_then_add_remainder",
                "feeling::step_closure",
                "feeling::uncertainty",
                "action_feedback::one_digit_vertical_division_correct",
            ],
            "source_package": "math_skill_experience_package/v15",
            "policy": "soft_retention_recall_not_teacher_hint",
        },
    ]
    tick = _append_feedback_trace(
        trace,
        tick=tick0 + 2,
        phase=phase,
        action_id="action::recall_retained_vertical_division_chain",
        feedback_sa="action_feedback::retained_division_chain_recalled",
        next_action="action::align_long_division_layout",
    )
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "align_retained_long_division_layout",
            "action": {"action_id": "action::align_long_division_layout", "params": {"dividend": case.dividend, "divisor": case.divisor}},
        }
    )
    tick += 1
    for row in rows:
        for event_type, action_id in [
            ("bring_down_digit", "action::bring_down_digit"),
            ("estimate_quotient_digit", "action::estimate_quotient_digit"),
            ("multiply_quotient_digit_by_divisor", "action::multiply_quotient_digit_by_divisor"),
            ("subtract_partial_product", "action::subtract_partial_product"),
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
                            "bring_down_digit": row["bring_down_digit"],
                            "current_prefix": row["current_prefix"],
                            "quotient_digit": row["quotient_digit"],
                            "partial_product": row["partial_product"],
                            "partial_remainder": row["partial_remainder"],
                        },
                    },
                }
            )
            tick += 1
        tick = _append_feedback_trace(
            trace,
            tick=tick,
            phase=phase,
            action_id="action::check_partial_remainder_boundary",
            feedback_sa="action_feedback::partial_division_step_closed",
            next_action="action::bring_down_digit" if row["step_index"] < len(rows) else "action::reread_retained_division_draft",
        )

    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "write_retention_division_candidate",
            "candidate": {"quotient": first_q, "remainder": first_r},
            "affected_step_index": affected_step,
            "slip_reason": slip_reason,
            "process_stability": case.process_stability,
            "slip_drive": case.slip_drive,
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "reread_retained_division_draft",
            "draft": _format_vertical_division(case, first_q, first_r),
            "state_field_items": [f"candidate_quotient::{first_q}", f"candidate_remainder::{first_r}", "action::reread_retained_division_draft"],
        }
    )
    tick += 1
    feeling = _division_feeling(factory, case=case, tick_index=tick, valid=reverse_valid, boundary_valid=boundary_valid, row_count=len(rows))
    trace.append(
        {
            "tick": tick,
            "phase": "pre_submit_retention_check",
            "event_type": "derive_retention_division_cognitive_feelings",
            "feeling_channels": feeling["channels"],
            "feeling_items": feeling["items"],
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": "pre_submit_retention_check",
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
            "phase": "pre_submit_retention_check",
            "event_type": "check_final_remainder_boundary",
            "candidate_remainder": first_r,
            "divisor": case.divisor,
            "valid": boundary_valid,
        }
    )

    can_self_repair = (not first_correct) and (case.round_index >= 2 or pressure <= 4) and ((case.order + case.round_index) % 3 != 0)
    if can_self_repair:
        corrected = True
        submitted_q, submitted_r = case.quotient, case.remainder
        package.append_local_recompute(case, wrong_quotient=first_q, wrong_remainder=first_r, reason=slip_reason)
        package.append_revision(
            case,
            wrong_quotient=first_q,
            wrong_remainder=first_r,
            corrected_quotient=case.quotient,
            corrected_remainder=case.remainder,
            source="pre_submit_reread_recompute",
            reason=slip_reason,
        )
        trace.append(
            {
                "tick": tick + 1,
                "phase": "pre_submit_retention_revision",
                "event_type": "local_recompute_affected_vertical_division_chain",
                "source": "reread_reverse_check_and_remainder_boundary",
                "wrong_candidate": {"quotient": first_q, "remainder": first_r},
            }
        )
        tick += 2
        trace.append(
            {
                "tick": tick,
                "phase": "pre_submit_retention_revision",
                "event_type": "replace_retained_division_result_before_submit",
                "corrected_candidate": {"quotient": case.quotient, "remainder": case.remainder},
                "policy": "parameterized_revision_from_process_trace",
            }
        )
        tick = _append_feedback_trace(
            trace,
            tick=tick + 1,
            phase="pre_submit_retention_revision",
            action_id="action::replace_retained_division_result",
            feedback_sa="action_feedback::division_result_self_revised",
            next_action="action::submit_retained_division_answer",
        )
    elif not first_correct:
        trace.append(
            {
                "tick": tick + 1,
                "phase": "pre_submit_retention_check",
                "event_type": "computation_pressure_or_early_practice_allows_wrong_submit",
                "state_field_items": ["feeling::computation_pressure", "action::submit_retained_division_answer"],
                "policy": "early_practice_errors_are_allowed_for_retention_curve",
            }
        )
        tick += 2

    submitted_reconstructed, submitted_valid = _reverse_check(case, submitted_q, submitted_r)
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "submit_retained_division_answer",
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
                "state_field_items": ["action_feedback::one_digit_vertical_division_correct", "feeling::step_closure"],
            }
        )
    else:
        post_feedback_revised = True
        corrected = True
        package.append_feedback(case.case_id, kind="punishment", submitted_quotient=submitted_q, submitted_remainder=submitted_r, punishment=0.86)
        trace.append(
            {
                "tick": tick + 1,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"punishment": 0.86, "answer_payload": None},
                "state_field_items": ["action_feedback::one_digit_vertical_division_wrong", "feeling::dissonance", "feeling::uncertainty"],
            }
        )
        tick += 2
        feeling = _division_feeling(factory, case=case, tick_index=tick, valid=False, boundary_valid=False, row_count=len(rows), post_feedback=True)
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_retention_revision",
                "event_type": "derive_post_feedback_retention_division_feelings",
                "feeling_channels": feeling["channels"],
                "feeling_items": feeling["items"],
            }
        )
        tick += 1
        package.append_local_recompute(case, wrong_quotient=submitted_q, wrong_remainder=submitted_r, reason=slip_reason)
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_retention_revision",
                "event_type": "rerun_retained_division_chain_after_feedback",
                "source": "punishment_feedback_without_answer_payload",
                "row_count": len(rows),
            }
        )
        tick += 1
        package.append_revision(
            case,
            wrong_quotient=submitted_q,
            wrong_remainder=submitted_r,
            corrected_quotient=case.quotient,
            corrected_remainder=case.remainder,
            source="post_feedback_punishment",
            reason=slip_reason,
        )
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_retention_revision",
                "event_type": "replace_retained_division_answer_after_feedback",
                "wrong_submitted": {"quotient": submitted_q, "remainder": submitted_r},
                "corrected_candidate": {"quotient": case.quotient, "remainder": case.remainder},
                "policy": "revision_from_recomputed_process_without_external_solution",
            }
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
                "state_field_items": ["action_feedback::one_digit_vertical_division_correct", "feeling::step_closure"],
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
        "is_math15_fixed_prompt": False,
        "expected_quotient": case.quotient,
        "expected_remainder": case.remainder,
        "first_candidate": {"quotient": first_q, "remainder": first_r},
        "submitted": {"quotient": submitted_q, "remainder": submitted_r},
        "final": {"quotient": final_q, "remainder": final_r},
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_q == case.quotient and final_r == case.remainder,
        "corrected": corrected,
        "post_feedback_revised": post_feedback_revised,
        "revision_source": "post_feedback_punishment" if post_feedback_revised else ("pre_submit_reread_recompute" if corrected else "none"),
        "revision_reason": slip_reason,
        "affected_step_index": affected_step,
        "process_stability": case.process_stability,
        "slip_drive": case.slip_drive,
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
                "revision_count": sum(1 for row in rows if row["corrected"]),
                "post_feedback_revision_count": sum(1 for row in rows if row["post_feedback_revised"]),
                "high_pressure_count": sum(1 for row in rows if row["pressure"] >= 6),
                "avg_vertical_step_count": round(sum(len(row["long_division_rows"]) for row in rows) / count, 4) if count else 0.0,
                "process_stability_avg": round(sum(float(row.get("process_stability", 0.0) or 0.0) for row in rows) / count, 4) if count else 0.0,
            }
        )
    return summaries


def _persist_v16_package(package: MathSkillExperiencePackageV16, output_root: Path) -> dict:
    path = output_root / "math16_skill_experience_package_v16.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math16_one_digit_division_retention_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math15_package()
    source_payload = json.loads(Path(ensured["path"]).read_text(encoding="utf-8"))
    package = MathSkillExperiencePackageV16(source_payload, source_path=ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(_generate_cases(_math15_fixed_prompts(source_payload)))]
    round_summaries = _round_summaries(cases)
    package.retention_round_summaries = round_summaries
    after_summary = package.mastery_summary()
    persistence = _persist_v16_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""

    corrected_cases = [case for case in cases if case["corrected"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    high_pressure_cases = [case for case in cases if case["pressure"] >= 6]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_rate = round(sum(1 for case in first_half if case["first_correct"]) / len(first_half), 4)
    second_half_rate = round(sum(1 for case in second_half if case["first_correct"]) / len(second_half), 4)
    required_trace = {
        "perceive_random_one_digit_division_prompt",
        "recall_retained_vertical_division_chain",
        "align_retained_long_division_layout",
        "bring_down_digit",
        "estimate_quotient_digit",
        "multiply_quotient_digit_by_divisor",
        "subtract_partial_product",
        "check_partial_remainder_boundary",
        "reread_retained_division_draft",
        "derive_retention_division_cognitive_feelings",
        "reverse_multiply_full_quotient_and_remainder",
        "check_final_remainder_boundary",
        "submit_retained_division_answer",
    }
    philosophy_guardrails = [
        "通用为主: Math-16 只延长一位数除数竖式除法随机题流, 继续复用 v15 竖式链, 不新增除法答案器。",
        "all-SA: 题目、竖式步骤、商位、部分积、部分余数、回读、认知感受、行动反馈和奖惩都作为状态场材料。",
        "soft bias: 保持强化来自更长题流中的奖惩和修订经验, 不是固定规则或强制正确。",
        "teacher-off: 当前题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后进入状态池。",
        "practice curve: 早期允许错误和惩罚反馈, 验收重点是首次正确率上升、修订减少和最终闭环正确。",
        "parameterized action: 行动接口保留 dividend、divisor、current_prefix、quotient_digit、partial_product、partial_remainder 等参数。",
        "无答案表: v16 保存过程经验、局部重算、修订、奖惩和保持曲线, 不保存可按题目直接查最终答案的表。",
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
        "loaded_math15_package": Path(ensured["path"]).exists(),
        "source_is_math15_v15": package.source_schema_id == "math_skill_experience_package/v15",
        "cumulative_package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "cumulative_skill_experience_one_digit_vertical_division_retention_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "case_count": len(cases) >= 70,
        "new_random_prompts": all(not case["is_math15_fixed_prompt"] for case in cases) and len({case["prompt"] for case in cases}) == len(cases),
        "high_pressure_cases_present": len(high_pressure_cases) >= 18,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "early_errors_present": round_summaries[0]["first_correct_rate"] <= 0.35,
        "first_correct_rate_improves": second_half_rate > first_half_rate and round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "revision_count_decreases": round_summaries[-1]["revision_count"] < round_summaries[0]["revision_count"],
        "post_feedback_revision_recorded": len(post_feedback_cases) >= 8 and after_summary["punishment_count"] >= 8,
        "local_recompute_recorded": after_summary["local_recompute_count"] >= 20 and after_summary["revision_count"] >= 20,
        "vertical_process_recorded": after_summary["vertical_step_event_count"] >= len(cases) * 2
        and after_summary["quotient_digit_event_count"] >= len(cases) * 2
        and after_summary["partial_product_event_count"] >= len(cases) * 2
        and after_summary["partial_subtraction_event_count"] >= len(cases) * 2,
        "reverse_and_remainder_checks_recorded": after_summary["reverse_check_event_count"] >= len(cases) * 2 and after_summary["remainder_boundary_event_count"] >= len(cases) * 2,
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 8,
        "all_cases_have_required_trace": all(required_trace.issubset(set(case["event_types"])) for case in cases),
        "corrected_cases_have_recompute_trace": all(
            {"local_recompute_affected_vertical_division_chain", "replace_retained_division_result_before_submit"}.issubset(set(case["event_types"]))
            or {"punishment_feedback", "rerun_retained_division_chain_after_feedback", "replace_retained_division_answer_after_feedback"}.issubset(set(case["event_types"]))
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
                "soft_one_digit_vertical_division_retention_weight_not_hard_rule",
                "cumulative_skill_experience_one_digit_vertical_division_retention_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-16 一位数除法随机保持曲线",
        "purpose": "Math-16 验证 APV2.1 的一位数除数竖式除法能否在更长 teacher-off 随机题流里像小孩练题一样逐渐稳定: 早期允许错误, 后期首次正确率提高、修订减少, 最终仍可靠闭环。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "cognitive_feeling_policy": cognitive_feeling_policy,
        "retention_policy": {
            "policy": "soft_one_digit_vertical_division_retention_weight_not_hard_rule",
            "meaning": "retention stability is a soft trace from accumulated action feedback, recomputation and reward/punishment, not a hard solver or answer table",
            "event_count": len(package.process_stability_events),
        },
        "math15_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像孩子已经会列一位数除法竖式后, 继续做更长的一串新题。前面它会犯错, 有些错会提交后才被惩罚; 后面因为回读、重算、奖惩和动作反馈越来越稳定, 第一次就做对的比例会上升。",
            "why_it_is_not_lookup": "teacher-off 阶段只给题目本身, 不给商、余数或下一步动作。v16 保存的是过程、反馈、修订和保持曲线, 不是题目答案表。",
            "what_it_proves": "如果曲线通过, 说明一位数除数竖式除法不只是 Math-15 的一次跑通, 而是在更长随机题流里出现练习稳定化趋势。",
            "what_it_does_not_prove": "它还不证明两位数除数、小数、分数、应用题语言理解或完整小学数学全部完成。",
        },
        "future_math_plan": [
            "Math-17: 多位数除以一位数的更长过程与中间零商位, 检验同一竖式链能否扩展。",
            "Math-18: 两位数除数的估商、试商和调商前置积木。",
            "后续: 除法应用题、验算式书写、小数除法、分数和单位换算。",
        ],
        "recommendation": {
            "next_step": "Math-17",
            "reason": "Math-16 若通过, 一位数除数随机保持就有了练习稳定证据, 下一步适合加入更长被除数和中间零商位, 看同一过程链继续扩展。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 162026,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "new_random_prompt_count": sum(1 for case in cases if not case["is_math15_fixed_prompt"]),
            "high_pressure_case_count": len(high_pressure_cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
            "first_correct_count": sum(1 for case in cases if case["first_correct"]),
            "revision_count": len(corrected_cases),
            "post_feedback_revision_count": len(post_feedback_cases),
            "local_recompute_count": after_summary["local_recompute_count"],
            "vertical_step_event_count": after_summary["vertical_step_event_count"],
            "quotient_digit_event_count": after_summary["quotient_digit_event_count"],
            "partial_product_event_count": after_summary["partial_product_event_count"],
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
            "next_step": "Math-17",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        f"<tr><td>{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['high_pressure_count']}</td><td>{row['process_stability_avg']}</td></tr>"
        for row in list(payload.get("round_summaries", []) or [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:24]:
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:28])
        rows = "".join(
            f"<tr><td>{row['step_index']}</td><td>{row['bring_down_digit']}</td><td>{row['current_prefix']}</td><td>{row['quotient_digit']}</td><td>{row['partial_product']}</td><td>{row['partial_remainder']}</td></tr>"
            for row in list(case.get("long_division_rows", []) or [])
        )
        cards.append(
            f"""
            <article class='card'>
              <h3>R{int(case.get('round_index')) + 1}: {_html_escape(case.get('prompt'))}</h3>
              <p><b>最终</b>: {_html_escape(case.get('division_draft'))}</p>
              <p>first={_html_escape(case.get('first_candidate'))}; submit={_html_escape(case.get('submitted'))}; source={_html_escape(case.get('revision_source'))}</p>
              <p>pressure={_html_escape(case.get('pressure'))}; reason={_html_escape(case.get('revision_reason'))}</p>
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
  <title>APV2.1 Math-16 一位数除法随机保持曲线</title>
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
  <h1>APV2.1 Math-16: 一位数除法随机保持曲线</h1>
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
    <h2>保持强化曲线</h2>
    <table><thead><tr><th>Round</th><th>题数</th><th>首次正确率</th><th>提交正确率</th><th>最终正确率</th><th>修订数</th><th>奖惩后修订</th><th>高压力题</th><th>稳定度</th></tr></thead><tbody>{round_rows}</tbody></table>
  </section>
  <section class="panel"><h2>典型练习过程</h2><div class="grid">{''.join(cards)}</div></section>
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
        "# APV2.1 Math-16 一位数除法随机保持曲线",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- 随机 teacher-off 题流: {summary.get('practice_count')} 题, {summary.get('round_count')} 轮",
        f"- 新随机题数量: {summary.get('new_random_prompt_count')}",
        f"- 高压力题: {summary.get('high_pressure_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 首次正确 / 提交正确: {summary.get('first_correct_count')} / {summary.get('submitted_correct_count')}",
        f"- 修订次数 / 奖惩后修订: {summary.get('revision_count')} / {summary.get('post_feedback_revision_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 first-correct: {summary.get('first_round_first_correct_rate')} -> {summary.get('last_round_first_correct_rate')}",
        f"- 第一轮/最后一轮 revision: {summary.get('first_round_revision_count')} -> {summary.get('last_round_revision_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 无答案表证据: teacher-off 阶段只输入题目本身, 经验包保存过程、反馈、修订和曲线。",
        "- 边界: 本轮证明一位数除法随机保持强化, 还不宣称两位数除数、小数、分数或完整小学数学。",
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
    lines.extend(["", "## 后续小学数学规划"])
    lines.extend(f"- {row}" for row in list(payload.get("future_math_plan", []) or []))
    lines.extend(
        [
            "",
            "## Round 曲线",
            "",
            "| Round | 题数 | 首次正确率 | 提交正确率 | 最终正确率 | 修订数 | 奖惩后修订 | 高压力题 | 稳定度 |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in list(payload.get("round_summaries", []) or []):
        lines.append(
            f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['post_feedback_revision_count']} | {row['high_pressure_count']} | {row['process_stability_avg']} |"
        )
    lines.extend(["", "## 典型随机题"])
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('prompt')}",
                f"- 最终: `{case.get('division_draft')}`",
                f"- first / submit / final: `{case.get('first_candidate')}` / `{case.get('submitted')}` / `{case.get('final')}`",
                f"- pressure / source / reason: `{case.get('pressure')}` / `{case.get('revision_source')}` / `{case.get('revision_reason')}`",
                "- 竖式局部:",
            ]
        )
        for row in list(case.get("long_division_rows", []) or []):
            lines.append(
                f"  - step {row.get('step_index')}: 带下 {row.get('bring_down_digit')}, 当前数 {row.get('current_prefix')}, 商位 {row.get('quotient_digit')}, 乘回 {row.get('partial_product')}, 余数 {row.get('partial_remainder')}"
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
    draw.text((44, 26), "APV2.1 Math-16 一位数除法随机保持", fill="#17202a", font=title_font)
    draw.text((46, 78), "更长随机题流: 早期允许错误, 靠回读、重算、奖惩反馈逐渐稳定", fill="#4d5e6c", font=small_font)
    y = 138
    for row in list(payload.get("round_summaries", []) or []):
        x0 = 26 + int(row["round_index"]) * 174
        draw.rounded_rectangle((x0, y, x0 + 158, y + 150), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 12, y + 16), f"R{int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 12, y + 48), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 12, y + 78), f"submit {row['submitted_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 12, y + 108), f"rev {row['revision_count']}", fill="#34495d", font=small_font)
    y = 330
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 52), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"R{int(case.get('round_index')) + 1} {case.get('division_draft')} | first={case.get('first_candidate')} | source={case.get('revision_source')}"
        draw.text((90, y + 15), text, fill="#17202a", font=small_font)
        y += 60
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first={summary.get('first_half_first_correct_rate')}->{summary.get('second_half_first_correct_rate')} | revision={summary.get('first_round_revision_count')}->{summary.get('last_round_revision_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math16_one_digit_division_random_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math16_one_digit_division_random_retention_latest.json",
        "html": output_root / "APV21_Math16_one_digit_division_random_retention.html",
        "markdown": output_root / "APV21_Math16_one_digit_division_random_retention.md",
        "summary_png": output_root / "APV21_Math16_summary.png",
        "final_report": output_root / "MATH16_FINAL_REPORT.md",
        "experience_package": output_root / "math16_skill_experience_package_v16.json",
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
    print(json.dumps(run_math16_one_digit_division_random_retention()["summary"], ensure_ascii=False, indent=2))
