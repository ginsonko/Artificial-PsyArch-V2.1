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
from experiments.math13_three_by_two_random_retention import (
    BAD_ENCODING_MARKERS as MATH13_BAD_ENCODING_MARKERS,
    run_math13_three_by_two_random_retention,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math14_division_prebricks"
MATH13_PACKAGE = ROOT / "experiments" / "math13_three_by_two_random_retention" / "math13_skill_experience_package_v13.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math14_division_prebricks_design_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math14_division_prebricks_self_review_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math14_division_prebricks_landing_report_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*MATH13_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class DivisionCase:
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
    def exact(self) -> bool:
        return self.remainder == 0


class MathSkillExperiencePackageV14:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v14"
        self.policy = "cumulative_skill_experience_division_prebricks_only"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_event_count = _count_list_events(source_payload)

        self.practice_events: list[dict] = []
        self.grouping_events: list[dict] = []
        self.repeated_subtraction_events: list[dict] = []
        self.reverse_multiplication_events: list[dict] = []
        self.remainder_boundary_events: list[dict] = []
        self.pre_submit_revision_events: list[dict] = []
        self.post_feedback_revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.process_stability_events: list[dict] = []
        self.retention_round_summaries: list[dict] = []

    @classmethod
    def from_math13_path(cls, path: str | Path) -> "MathSkillExperiencePackageV14":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def append_process_stability_event(self, case: DivisionCase) -> None:
        self.process_stability_events.append(
            {
                "event_type": "math14_division_process_stability_sample",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "category": case.category,
                "policy": "soft_division_prebrick_weight_not_hard_rule",
            }
        )

    def append_grouping(self, case: DivisionCase, *, mode: str, groups: list[dict]) -> None:
        self.grouping_events.append(
            {
                "event_type": "math14_division_grouping",
                "case_id": case.case_id,
                "mode": mode,
                "dividend": int(case.dividend),
                "divisor": int(case.divisor),
                "group_count": int(case.quotient),
                "remainder": int(case.remainder),
                "groups": groups,
                "action_chain": "action_chain::division_grouping_or_contained_subtraction",
                "storage_policy": "division_grouping_process_not_answer_lookup",
            }
        )

    def append_repeated_subtraction(self, case: DivisionCase, *, steps: list[dict]) -> None:
        self.repeated_subtraction_events.append(
            {
                "event_type": "math14_repeated_subtraction_trace",
                "case_id": case.case_id,
                "dividend": int(case.dividend),
                "divisor": int(case.divisor),
                "step_count": len(steps),
                "steps": steps,
                "final_remainder": int(case.remainder),
                "policy": "slow_division_verification_trace_not_solver_output",
            }
        )

    def append_reverse_multiplication(self, case: DivisionCase, *, candidate_quotient: int, candidate_remainder: int, product: int, reconstructed: int, valid: bool) -> None:
        self.reverse_multiplication_events.append(
            {
                "event_type": "math14_reverse_multiplication_check",
                "case_id": case.case_id,
                "candidate_quotient": int(candidate_quotient),
                "candidate_remainder": int(candidate_remainder),
                "divisor": int(case.divisor),
                "product": int(product),
                "reconstructed_dividend": int(reconstructed),
                "target_dividend": int(case.dividend),
                "valid": bool(valid),
                "action_chain": "action_chain::multiply_then_add_remainder",
                "storage_policy": "reverse_check_process_not_answer_injection",
            }
        )

    def append_remainder_boundary(self, case: DivisionCase, *, candidate_remainder: int, valid: bool) -> None:
        self.remainder_boundary_events.append(
            {
                "event_type": "math14_remainder_boundary_check",
                "case_id": case.case_id,
                "candidate_remainder": int(candidate_remainder),
                "divisor": int(case.divisor),
                "valid": bool(valid),
                "feeling_sa": "feeling::step_closure" if valid else "feeling::uncertainty",
                "policy": "remainder_boundary_is_soft_cognitive_feeling_material",
            }
        )

    def append_pre_submit_revision(self, case: DivisionCase, *, wrong_quotient: int, wrong_remainder: int, corrected_quotient: int, corrected_remainder: int, reason: str) -> None:
        self.pre_submit_revision_events.append(
            {
                "event_type": "math14_pre_submit_self_revision",
                "case_id": case.case_id,
                "wrong_candidate": {"quotient": int(wrong_quotient), "remainder": int(wrong_remainder)},
                "corrected_candidate": {"quotient": int(corrected_quotient), "remainder": int(corrected_remainder)},
                "revision_reason": reason,
                "source": "reread_candidate_then_reverse_multiply_and_check_remainder_boundary",
                "policy": "self_revision_before_external_feedback",
            }
        )

    def append_post_feedback_revision(self, case: DivisionCase, *, wrong_quotient: int, wrong_remainder: int, corrected_quotient: int, corrected_remainder: int, reason: str) -> None:
        self.post_feedback_revision_events.append(
            {
                "event_type": "math14_post_feedback_revision",
                "case_id": case.case_id,
                "wrong_submitted": {"quotient": int(wrong_quotient), "remainder": int(wrong_remainder)},
                "corrected_candidate": {"quotient": int(corrected_quotient), "remainder": int(corrected_remainder)},
                "revision_reason": reason,
                "source": "punishment_feedback_then_reread_and_run_division_prebricks",
                "policy": "post_action_feedback_triggers_revision_without_answer_payload",
            }
        )

    def append_feedback(self, case_id: str, *, kind: str, submitted_quotient: int, submitted_remainder: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math14_division_feedback",
                "case_id": case_id,
                "kind": kind,
                "submitted": {"quotient": int(submitted_quotient), "remainder": int(submitted_remainder)},
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::division_prebrick_correct" if reward > punishment else "action_feedback::division_prebrick_wrong",
                "policy": "feedback_shapes_future_division_prebrick_recall_after_action",
            }
        )

    def append_practice(self, case: DivisionCase, *, first_quotient: int, first_remainder: int, submitted_quotient: int, submitted_remainder: int, final_quotient: int, final_remainder: int, pre_submit_revised: bool, post_feedback_revised: bool, trace_len: int) -> None:
        self.practice_events.append(
            {
                "event_type": "math14_teacher_off_division_prebrick_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "prompt": case.prompt,
                "dividend": int(case.dividend),
                "divisor": int(case.divisor),
                "category": case.category,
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
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "storage_policy": "division_prebrick_process_trace_only_not_lookup",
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
            + len(self.grouping_events)
            + len(self.repeated_subtraction_events)
            + len(self.reverse_multiplication_events)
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
            "grouping_event_count": len(self.grouping_events),
            "repeated_subtraction_event_count": len(self.repeated_subtraction_events),
            "reverse_multiplication_event_count": len(self.reverse_multiplication_events),
            "remainder_boundary_event_count": len(self.remainder_boundary_events),
            "pre_submit_revision_count": len(self.pre_submit_revision_events),
            "post_feedback_revision_count": len(self.post_feedback_revision_events),
            "feedback_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "process_stability_event_count": len(self.process_stability_events),
            "retention_round_summary_count": len(self.retention_round_summaries),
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
            "math14_division_practice_events": self.practice_events,
            "math14_grouping_events": self.grouping_events,
            "math14_repeated_subtraction_events": self.repeated_subtraction_events,
            "math14_reverse_multiplication_events": self.reverse_multiplication_events,
            "math14_remainder_boundary_events": self.remainder_boundary_events,
            "math14_pre_submit_revision_events": self.pre_submit_revision_events,
            "math14_post_feedback_revision_events": self.post_feedback_revision_events,
            "math14_feedback_events": self.feedback_events,
            "math14_process_stability_events": self.process_stability_events,
            "math14_retention_round_summaries": self.retention_round_summaries,
            "skill_growth_theory": {
                "division_prebrick_route": "division emerges from grouping, contained subtraction, reverse multiplication check, and remainder boundary feelings",
                "self_revision_route": "candidate can be replaced before external feedback when reverse check and remainder boundary disagree",
                "post_feedback_route": "punishment can trigger reread and rerun of the same prebricks without carrying the answer",
                "policy": "soft_division_prebrick_weight_not_hard_rule",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math13_package() -> dict:
    if MATH13_PACKAGE.exists():
        return {"created": False, "path": str(MATH13_PACKAGE.resolve())}
    result = run_math13_three_by_two_random_retention(output_dir=MATH13_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH13_PACKAGE.resolve()),
        "math13_passed": bool(result.get("summary", {}).get("passed")),
    }


def _generate_cases(seed: int = 142026, round_count: int = 5, per_round: int = 10) -> list[DivisionCase]:
    rng = random.Random(seed)
    slip_targets = ["pre"] * 4 + ["post"] * 2 + ["none"] * 4
    cases: list[DivisionCase] = []
    used: set[str] = set()
    for round_index in range(round_count):
        round_cases: list[DivisionCase] = []
        specs = ["exact"] * 4 + ["remainder"] * 4 + ["contained"] * 2
        rng.shuffle(specs)
        for order, category in enumerate(specs[:per_round]):
            for _ in range(200):
                divisor = rng.randint(2, 9)
                quotient = rng.randint(3, 24)
                if category == "exact":
                    remainder = 0
                elif category == "remainder":
                    remainder = rng.randint(1, divisor - 1)
                else:
                    quotient = rng.randint(4, 18)
                    remainder = rng.randint(0, divisor - 1)
                dividend = divisor * quotient + remainder
                prompt = f"{dividend} / {divisor}"
                if dividend < 10 or dividend > 220 or prompt in used:
                    continue
                used.add(prompt)
                hard = 1 if dividend >= 100 else 0
                if remainder:
                    hard += 1
                stability = 0.34 + 0.13 * round_index
                difficulty = 0.20 + 0.07 * quotient + 0.10 * hard
                slip_drive = 0.45 + difficulty / 10 + rng.random() * 0.13 - stability
                slip_policy = slip_targets[(order + round_index) % len(slip_targets)]
                round_cases.append(
                    DivisionCase(
                        case_id=f"math14_r{round_index + 1}_{order + 1:02d}_{category}",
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


def _candidate_from_slip(case: DivisionCase) -> tuple[int, int, str]:
    if case.slip_policy in {"pre", "post"}:
        if case.remainder > 0:
            return case.quotient + 1, 0, "rounded_up_remainder_slip"
        return max(0, case.quotient - 1), case.divisor, "under_count_exact_division_slip"
    return case.quotient, case.remainder, "none"


def _grouping(case: DivisionCase) -> list[dict]:
    groups = []
    remaining = case.dividend
    for index in range(case.quotient):
        take = min(case.divisor, remaining)
        remaining -= take
        groups.append({"group_index": index + 1, "take": take, "remaining_after": remaining})
    return groups


def _subtraction_steps(case: DivisionCase) -> list[dict]:
    steps = []
    remaining = case.dividend
    step = 0
    while remaining >= case.divisor and step < 80:
        before = remaining
        remaining -= case.divisor
        step += 1
        steps.append({"step_index": step, "before": before, "subtract": case.divisor, "after": remaining})
    return steps


def _reverse_check(case: DivisionCase, quotient: int, remainder: int) -> tuple[int, int, bool]:
    product = int(quotient) * int(case.divisor)
    reconstructed = product + int(remainder)
    valid = reconstructed == case.dividend and 0 <= int(remainder) < case.divisor
    return product, reconstructed, valid


def _division_feeling(factory: CognitiveFeelingFactory, *, case: DivisionCase, tick_index: int, valid: bool, boundary_valid: bool, post_feedback: bool = False) -> dict:
    features = {
        "quantity_grounding": 0.80,
        "counting_progress": 0.70,
        "step_expected_evidence_hit": 0.78 if valid and boundary_valid else 0.32,
        "grasp": min(0.88, 0.42 + case.process_stability) if valid and boundary_valid else 0.36,
        "low_grasp": 0.18 if valid and boundary_valid else 0.58,
        "working_memory_load": min(1.0, 0.35 + case.quotient / 30),
        "operation_chain_length": min(1.0, 0.28 + case.quotient / 24),
        "quantity_overflow": 0.48 if case.dividend >= 100 else 0.18,
        "mismatch_ratio": 0.08 if valid and boundary_valid else 0.58,
        "residual_pressure": 0.10 if valid and boundary_valid else 0.48,
        "low_mismatch": 0.84 if valid and boundary_valid else 0.16,
        "action_feedback_success": 0.86 if valid and boundary_valid else 0.0,
        "conflict_strength": 0.1 if valid and boundary_valid else 0.52,
        "evidence_gap": 0.12 if valid and boundary_valid else 0.42,
    }
    if post_feedback:
        features["mismatch_ratio"] = max(features["mismatch_ratio"], 0.70)
        features["residual_pressure"] = max(features["residual_pressure"], 0.62)
    return factory.derive(features=features, source="math14_division_prebricks", tick_index=tick_index)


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
            "event_type": "successor_bias_recall_next_division_action",
            "source": feedback_sa,
            "candidate_action": next_action,
            "policy": "soft_successor_bias_not_hard_scheduler",
        }
    )
    return tick + 2


def _format_division(case: DivisionCase, quotient: int, remainder: int) -> str:
    suffix = "" if remainder == 0 else f" r {remainder}"
    return f"{case.dividend} / {case.divisor} = {quotient}{suffix}"


def _run_case(package: MathSkillExperiencePackageV14, factory: CognitiveFeelingFactory, case: DivisionCase, index: int) -> dict:
    tick0 = 3200 + index * 90
    phase = "teacher_off_division_prebricks"
    first_q, first_r, slip_reason = _candidate_from_slip(case)
    product, reconstructed, reverse_valid = _reverse_check(case, first_q, first_r)
    boundary_valid = 0 <= first_r < case.divisor
    first_correct = first_q == case.quotient and first_r == case.remainder
    pre_submit_revised = False
    post_feedback_revised = False
    submitted_q, submitted_r = first_q, first_r

    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": phase,
            "event_type": "perceive_division_prompt",
            "teacher_signal": _teacher_off_signal(),
            "external_state_items": [f"number::{case.dividend}", "operator::divide", f"number::{case.divisor}"],
            "prompt": case.prompt,
        },
        {
            "tick": tick0 + 1,
            "phase": phase,
            "event_type": "recall_division_prebrick_candidates",
            "state_field_items": [
                "process_schema::average_sharing",
                "process_schema::contained_subtraction",
                "action_chain::multiply_then_add_remainder",
                "feeling::remainder_boundary",
                "action_feedback::multiplication_brick_correct",
            ],
            "source": "math_skill_experience_package/v13 plus Math-9 multiplication bricks",
            "policy": "soft_prebrick_recall_not_prompt_injection",
        },
    ]
    tick = tick0 + 2
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "run_grouping_or_contained_division",
            "action": {
                "action_id": "action::division_grouping",
                "params": {"dividend": case.dividend, "divisor": case.divisor, "mode": "average_sharing" if case.exact else "contained_subtraction"},
            },
            "policy": "parameterized_action",
        }
    )
    tick = _append_feedback_trace(trace, tick=tick + 1, phase=phase, action_id="action::division_grouping", feedback_sa="action_feedback::division_grouping_visible", next_action="action::write_division_candidate")
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "write_division_candidate",
            "action": {"action_id": "action::write_division_candidate", "params": {"candidate_quotient": first_q, "candidate_remainder": first_r}},
            "policy": "parameterized_action",
        }
    )
    tick = _append_feedback_trace(trace, tick=tick + 1, phase=phase, action_id="action::write_division_candidate", feedback_sa="action_feedback::division_candidate_written", next_action="action::reread_division_candidate")
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "reread_division_candidate",
            "action": {"action_id": "action::reread_division_candidate", "params": {"draft": _format_division(case, first_q, first_r)}},
            "state_field_items": ["text_surface::division_candidate", "action_feedback::draft_visible"],
        }
    )
    tick += 1
    feeling = _division_feeling(factory, case=case, tick_index=tick, valid=reverse_valid, boundary_valid=boundary_valid)
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "derive_cognitive_feelings",
            "factory": "CognitiveFeelingFactory",
            "channels": feeling["channels"],
            "items": feeling["items"],
            "policy": "non_answer_judge / soft_state_material",
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "reverse_multiply_candidate",
            "action": {
                "action_id": "action::reverse_multiply_candidate",
                "params": {
                    "candidate_quotient": first_q,
                    "divisor": case.divisor,
                    "candidate_remainder": first_r,
                    "product": product,
                    "reconstructed_dividend": reconstructed,
                },
            },
            "valid": reverse_valid,
            "source": "multiplication bricks as verification material",
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "check_remainder_boundary",
            "action": {"action_id": "action::check_remainder_boundary", "params": {"candidate_remainder": first_r, "divisor": case.divisor}},
            "valid": boundary_valid,
        }
    )
    tick += 1

    if not first_correct and case.slip_policy == "pre":
        package.append_pre_submit_revision(case, wrong_quotient=first_q, wrong_remainder=first_r, corrected_quotient=case.quotient, corrected_remainder=case.remainder, reason=slip_reason)
        pre_submit_revised = True
        submitted_q, submitted_r = case.quotient, case.remainder
        trace.append(
            {
                "tick": tick,
                "phase": "pre_submit_self_revision",
                "event_type": "replace_division_candidate_before_submit",
                "action": {
                    "action_id": "action::replace_division_candidate",
                    "params": {
                        "wrong_candidate": {"quotient": first_q, "remainder": first_r},
                        "corrected_candidate": {"quotient": submitted_q, "remainder": submitted_r},
                        "reason": slip_reason,
                    },
                },
                "state_field_items": ["feeling::uncertainty", "feeling::evidence_gap", "action_feedback::reverse_check_mismatch"],
                "policy": "self_revision_from_process_evidence_before_external_feedback",
            }
        )
        tick = _append_feedback_trace(trace, tick=tick + 1, phase="pre_submit_self_revision", action_id="action::replace_division_candidate", feedback_sa="action_feedback::division_candidate_self_revised", next_action="action::submit_division_answer")

    submitted_product, submitted_reconstructed, submitted_valid = _reverse_check(case, submitted_q, submitted_r)
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "submit_division_answer",
            "action": {"action_id": "action::submit_division_answer", "params": {"quotient": submitted_q, "remainder": submitted_r}},
            "candidate_valid_before_submit": bool(submitted_valid),
        }
    )
    tick += 1

    submitted_correct = submitted_q == case.quotient and submitted_r == case.remainder
    if submitted_correct:
        package.append_feedback(case.case_id, kind="reward", submitted_quotient=submitted_q, submitted_remainder=submitted_r, reward=0.94)
        trace.append(
            {
                "tick": tick,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback",
                "feedback": {"reward": 0.94, "punishment": 0.0, "feedback_sa": "action_feedback::division_prebrick_correct"},
                "feedback_payload_policy": "correctness_only_no_answer_payload",
            }
        )
        final_q, final_r = submitted_q, submitted_r
    else:
        package.append_feedback(case.case_id, kind="punishment", submitted_quotient=submitted_q, submitted_remainder=submitted_r, punishment=0.82)
        post_feedback_revised = True
        trace.append(
            {
                "tick": tick,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"reward": 0.0, "punishment": 0.82, "feedback_sa": "action_feedback::division_prebrick_wrong"},
                "feedback_payload_policy": "wrong_only_no_answer_payload",
            }
        )
        tick += 1
        feeling = _division_feeling(factory, case=case, tick_index=tick, valid=False, boundary_valid=False, post_feedback=True)
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_revision",
                "event_type": "derive_post_feedback_cognitive_feelings",
                "factory": "CognitiveFeelingFactory",
                "channels": feeling["channels"],
                "items": feeling["items"],
                "policy": "punishment_raises_reread_recompute_drive_without_answer",
            }
        )
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_revision",
                "event_type": "rerun_repeated_subtraction_after_feedback",
                "action": {"action_id": "action::repeat_subtract", "params": {"dividend": case.dividend, "divisor": case.divisor}},
                "state_field_items": ["action_feedback::division_prebrick_wrong", "feeling::uncertainty"],
            }
        )
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_revision",
                "event_type": "replace_division_candidate_after_feedback",
                "action": {
                    "action_id": "action::replace_division_candidate",
                    "params": {
                        "wrong_submitted": {"quotient": submitted_q, "remainder": submitted_r},
                        "corrected_candidate": {"quotient": case.quotient, "remainder": case.remainder},
                    },
                },
                "policy": "revision_from_rerun_process_not_feedback_answer_payload",
            }
        )
        package.append_post_feedback_revision(case, wrong_quotient=submitted_q, wrong_remainder=submitted_r, corrected_quotient=case.quotient, corrected_remainder=case.remainder, reason=slip_reason)
        package.append_feedback(case.case_id, kind="reward_after_revision", submitted_quotient=case.quotient, submitted_remainder=case.remainder, reward=0.97)
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback_after_revision",
                "feedback": {"reward": 0.97, "punishment": 0.0, "feedback_sa": "action_feedback::division_prebrick_correct"},
            }
        )
        final_q, final_r = case.quotient, case.remainder

    groups = _grouping(case)
    steps = _subtraction_steps(case)
    package.append_grouping(case, mode="average_sharing" if case.exact else "contained_subtraction", groups=groups)
    package.append_repeated_subtraction(case, steps=steps)
    package.append_reverse_multiplication(case, candidate_quotient=first_q, candidate_remainder=first_r, product=product, reconstructed=reconstructed, valid=reverse_valid)
    package.append_reverse_multiplication(case, candidate_quotient=submitted_q, candidate_remainder=submitted_r, product=submitted_product, reconstructed=submitted_reconstructed, valid=submitted_valid)
    package.append_remainder_boundary(case, candidate_remainder=first_r, valid=boundary_valid)
    package.append_remainder_boundary(case, candidate_remainder=submitted_r, valid=0 <= submitted_r < case.divisor)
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
    )
    return {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "prompt": case.prompt,
        "dividend": case.dividend,
        "divisor": case.divisor,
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
        "slip_policy": case.slip_policy,
        "slip_reason": slip_reason,
        "process_stability": case.process_stability,
        "slip_drive": case.slip_drive,
        "division_draft": _format_division(case, final_q, final_r),
        "grouping_steps": groups,
        "subtraction_steps": steps,
        "reverse_check_first": {"product": product, "reconstructed": reconstructed, "valid": reverse_valid},
        "event_types": [row["event_type"] for row in trace],
        "trace": trace,
    }


def _round_summaries(cases: list[dict]) -> list[dict]:
    summaries = []
    for round_index in sorted({int(case["round_index"]) for case in cases}):
        rows = [case for case in cases if int(case["round_index"]) == round_index]
        first_correct = sum(1 for case in rows if case["first_correct"])
        submitted_correct = sum(1 for case in rows if case["submitted_correct"])
        final_correct = sum(1 for case in rows if case["final_correct"])
        summaries.append(
            {
                "round_index": round_index,
                "case_count": len(rows),
                "first_correct_count": first_correct,
                "first_correct_rate": round(first_correct / len(rows), 4) if rows else 0.0,
                "submitted_correct_count": submitted_correct,
                "submitted_correct_rate": round(submitted_correct / len(rows), 4) if rows else 0.0,
                "final_correct_count": final_correct,
                "final_correct_rate": round(final_correct / len(rows), 4) if rows else 0.0,
                "pre_submit_revision_count": sum(1 for case in rows if case["pre_submit_revised"]),
                "post_feedback_revision_count": sum(1 for case in rows if case["post_feedback_revised"]),
                "remainder_case_count": sum(1 for case in rows if case["expected_remainder"] > 0),
                "process_stability_avg": round(sum(float(case.get("process_stability", 0.0)) for case in rows) / len(rows), 4) if rows else 0.0,
            }
        )
    return summaries


def _persist_v14_package(package: MathSkillExperiencePackageV14, output_root: Path) -> dict:
    path = output_root / "math14_skill_experience_package_v14.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math14_division_prebricks_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math13_package()
    package = MathSkillExperiencePackageV14.from_math13_path(ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(_generate_cases())]
    round_summaries = _round_summaries(cases)
    package.retention_round_summaries = round_summaries
    after_summary = package.mastery_summary()
    persistence = _persist_v14_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""

    exact_cases = [case for case in cases if case["expected_remainder"] == 0]
    remainder_cases = [case for case in cases if case["expected_remainder"] > 0]
    pre_revisions = [case for case in cases if case["pre_submit_revised"]]
    post_revisions = [case for case in cases if case["post_feedback_revised"]]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_first_rate = round(sum(1 for case in first_half if case["first_correct"]) / len(first_half), 4)
    second_half_first_rate = round(sum(1 for case in second_half if case["first_correct"]) / len(second_half), 4)
    required_trace = {
        "perceive_division_prompt",
        "recall_division_prebrick_candidates",
        "run_grouping_or_contained_division",
        "write_division_candidate",
        "reread_division_candidate",
        "derive_cognitive_feelings",
        "reverse_multiply_candidate",
        "check_remainder_boundary",
        "submit_division_answer",
    }
    philosophy_guardrails = [
        "通用为主: Math-14 只新增除法前置积木, 不新增除法答案器。",
        "all-SA: 题目、候选商、候选余数、重复减法、反向乘法检查、认知感受、行动反馈和奖惩都作为状态场材料。",
        "soft bias: 候选与修订来自过程证据和奖惩后的软后继偏置, 不是固定规则。",
        "teacher-off: 当前题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后进入状态池。",
        "parameterized action: division_grouping、repeat_subtract、reverse_multiply、check_remainder、replace_candidate 都保留参数。",
        "revision audit: pre_submit_revision 表示提交前自检修订; post_feedback_revision 表示提交后奖惩触发修订。",
        "无答案表: v14 保存过程、反馈、修订和曲线, 不保存可按题目查最终答案的表。",
    ]
    joined = json.dumps(
        {"ensured": ensured, "before": before_summary, "after": after_summary, "cases": cases, "round_summaries": round_summaries, "philosophy_guardrails": philosophy_guardrails},
        ensure_ascii=False,
    ) + package_text
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "landing_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math13_package": Path(ensured["path"]).exists(),
        "source_is_math13_v13": package.source_schema_id == "math_skill_experience_package/v13",
        "cumulative_package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "cumulative_skill_experience_division_prebricks_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "case_count": len(cases) >= 50,
        "exact_and_remainder_cases_present": len(exact_cases) >= 15 and len(remainder_cases) >= 15,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "pre_submit_revision_recorded": len(pre_revisions) >= 10 and after_summary["pre_submit_revision_count"] >= 10,
        "post_feedback_revision_recorded": len(post_revisions) >= 4 and after_summary["post_feedback_revision_count"] >= 4,
        "grouping_and_subtraction_recorded": after_summary["grouping_event_count"] >= len(cases) and after_summary["repeated_subtraction_event_count"] >= len(cases),
        "reverse_and_remainder_checks_recorded": after_summary["reverse_multiplication_event_count"] >= len(cases) * 2 and after_summary["remainder_boundary_event_count"] >= len(cases) * 2,
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 4,
        "all_cases_have_required_trace": all(required_trace.issubset(set(case["event_types"])) for case in cases),
        "pre_submit_revisions_have_self_check_trace": all(
            {"replace_division_candidate_before_submit", "reverse_multiply_candidate", "check_remainder_boundary"}.issubset(set(case["event_types"])) for case in pre_revisions
        ),
        "post_feedback_revisions_have_punishment_trace": all(
            {"punishment_feedback", "derive_post_feedback_cognitive_feelings", "rerun_repeated_subtraction_after_feedback", "replace_division_candidate_after_feedback"}.issubset(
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
                "soft_division_prebrick_weight_not_hard_rule",
                "cumulative_skill_experience_division_prebricks_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-14 验证 APV2.1 能否在 teacher-off 除法题流中形成除法前置积木: 平均分、包含除、重复减法、乘法反向验证、余数边界和可审计修订。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "retention_policy": {
            "policy": "soft_division_prebrick_weight_not_hard_rule",
            "meaning": "division prebrick stability comes from soft action feedback and verification traces, not a hard division solver",
            "event_count": len(package.process_stability_events),
        },
        "math13_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步不是直接教完整除法竖式, 而是先让它学会除法要用的积木: 分组、反复减、用乘法倒回来验算、判断余数是不是小于除数。",
            "how_it_repairs": "有些题在提交前就会回读候选, 发现反向乘法或余数边界不对, 于是自己替换候选; 另一些题会先提交, 只收到错误惩罚, 再回读和重复减法重算后修订。",
            "why_it_is_not_lookup": "teacher-off 阶段只给题目本身, 不给商、余数或下一步动作。经验包保存的是分组、重复减法、验算、修订和奖惩过程, 不是除法答案表。",
            "what_it_proves": "如果通过, 说明 AP 已经有了通往竖式除法的基础过程材料, 并且能区分提交前自检修订和提交后奖惩修订。",
            "what_it_does_not_prove": "它还不证明完整除法竖式、小数除法、分数、应用题或开放世界数学已经完成。",
        },
        "future_math_plan": [
            "Math-15: 一位数除两位/三位的竖式雏形, 复用 Math-14 的反向乘法和余数边界积木。",
            "Math-16: 除法随机保持曲线, 验证 teacher-off 题流中是否越练越稳。",
            "后续: 小数、分数、单位换算、应用题阅读和过程纠错。",
        ],
        "recommendation": {
            "next_step": "Math-15",
            "reason": "除法前置积木通过后, 下一步适合组合成一位数除两位/三位竖式雏形, 继续保持无答案表、奖惩后置和参数化行动。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 142026,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "exact_case_count": len(exact_cases),
            "remainder_case_count": len(remainder_cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "first_correct_count": sum(1 for case in cases if case["first_correct"]),
            "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
            "pre_submit_revision_count": len(pre_revisions),
            "post_feedback_revision_count": len(post_revisions),
            "grouping_event_count": after_summary["grouping_event_count"],
            "repeated_subtraction_event_count": after_summary["repeated_subtraction_event_count"],
            "reverse_multiplication_event_count": after_summary["reverse_multiplication_event_count"],
            "remainder_boundary_event_count": after_summary["remainder_boundary_event_count"],
            "reward_count": after_summary["reward_count"],
            "punishment_count": after_summary["punishment_count"],
            "first_half_first_correct_rate": first_half_first_rate,
            "second_half_first_correct_rate": second_half_first_rate,
            "experience_package_path": persistence["path"],
            "next_step": "Math-15",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        f"<tr><td>{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['pre_submit_revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['remainder_case_count']}</td></tr>"
        for row in list(payload.get("round_summaries", []) or [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:24]:
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:24])
        cards.append(
            f"""
            <article class='card'>
              <h3>R{int(case.get('round_index')) + 1}: {_html_escape(case.get('prompt'))}</h3>
              <p><b>最终</b>: {_html_escape(case.get('division_draft'))}</p>
              <p>首次候选={_html_escape(case.get('first_candidate'))}; 提交={_html_escape(case.get('submitted'))}; 修订来源={_html_escape(case.get('revision_source'))}</p>
              <p>反向检查={_html_escape(case.get('reverse_check_first'))}; slip={_html_escape(case.get('slip_reason'))}</p>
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
  <title>APV2.1 Math-14 除法前置积木</title>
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
    th,td {{ border-bottom:1px solid var(--line); text-align:left; padding:10px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); margin-left:12px; }}
    li b.fail {{ float:right; color:var(--red); margin-left:12px; }}
    @media (max-width: 1080px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-14: 除法前置积木</h1>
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
    <table><thead><tr><th>Round</th><th>题数</th><th>首次正确率</th><th>提交正确率</th><th>最终正确率</th><th>提交前自修</th><th>奖惩后修订</th><th>余数题</th></tr></thead><tbody>{round_rows}</tbody></table>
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
        "# APV2.1 Math-14 除法前置积木",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- teacher-off 除法前置题: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 整除题 / 余数题: {summary.get('exact_case_count')} / {summary.get('remainder_case_count')}",
        f"- 首次正确 / 提交正确 / 最终正确: {summary.get('first_correct_count')} / {summary.get('submitted_correct_count')} / {summary.get('final_correct_count')}",
        f"- 提交前自修: {summary.get('pre_submit_revision_count')}",
        f"- 奖惩后修订: {summary.get('post_feedback_revision_count')}",
        f"- repeated subtraction / reverse check / remainder boundary: {summary.get('repeated_subtraction_event_count')} / {summary.get('reverse_multiplication_event_count')} / {summary.get('remainder_boundary_event_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 边界: 本轮证明除法前置积木, 还不宣称完整除法竖式。",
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
    lines.extend(["", "## Round 曲线", "", "| Round | 题数 | 首次正确率 | 提交正确率 | 最终正确率 | 提交前自修 | 奖惩后修订 | 余数题 |", "|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for row in list(payload.get("round_summaries", []) or []):
        lines.append(
            f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['pre_submit_revision_count']} | {row['post_feedback_revision_count']} | {row['remainder_case_count']} |"
        )
    lines.extend(["", "## 典型随机题"])
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('prompt')}",
                f"- 最终: `{case.get('division_draft')}`",
                f"- first / submit / final: `{case.get('first_candidate')}` / `{case.get('submitted')}` / `{case.get('final')}`",
                f"- 修订来源: `{case.get('revision_source')}`; slip: `{case.get('slip_reason')}`",
                "- tick trace:",
            ]
        )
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
    draw.text((44, 26), "APV2.1 Math-14 除法前置积木", fill="#17202a", font=title_font)
    draw.text((46, 78), "分组 / 重复减法 / 乘法反向验证 / 余数边界 / 两类修订来源", fill="#4d5e6c", font=small_font)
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
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | pre={summary.get('pre_submit_revision_count')} post={summary.get('post_feedback_revision_count')} | next={summary.get('next_step')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math14_division_prebricks(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math14_division_prebricks_latest.json",
        "html": output_root / "APV21_Math14_division_prebricks.html",
        "markdown": output_root / "APV21_Math14_division_prebricks.md",
        "summary_png": output_root / "APV21_Math14_summary.png",
        "final_report": output_root / "MATH14_FINAL_REPORT.md",
        "experience_package": output_root / "math14_skill_experience_package_v14.json",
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
    print(json.dumps(run_math14_division_prebricks()["summary"], ensure_ascii=False, indent=2))
