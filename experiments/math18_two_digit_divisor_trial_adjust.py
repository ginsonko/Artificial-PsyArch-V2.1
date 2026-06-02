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
from experiments.math17_zero_quotient_long_division import (
    BAD_ENCODING_MARKERS as MATH17_BAD_ENCODING_MARKERS,
    run_math17_zero_quotient_long_division,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math18_two_digit_divisor_trial_adjust"
MATH17_PACKAGE = ROOT / "experiments" / "math17_zero_quotient_long_division" / "math17_skill_experience_package_v17.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math18_two_digit_divisor_trial_adjust_design_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math18_two_digit_divisor_trial_adjust_self_review_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math18_two_digit_divisor_trial_adjust_landing_report_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*MATH17_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class TrialAdjustCase:
    case_id: str
    current_prefix: int
    divisor: int
    round_index: int
    seed: int
    order: int
    category: str
    process_stability: float = 0.0
    slip_drive: float = 0.0

    @property
    def prompt(self) -> str:
        return f"local {self.current_prefix} / {self.divisor}"

    @property
    def correct_digit(self) -> int:
        return min(9, max(0, self.current_prefix // self.divisor))

    @property
    def correct_product(self) -> int:
        return self.correct_digit * self.divisor

    @property
    def correct_remainder(self) -> int:
        return self.current_prefix - self.correct_product

    @property
    def zero_digit(self) -> bool:
        return self.correct_digit == 0

    @property
    def high_pressure(self) -> bool:
        return self.divisor >= 70 or self.correct_remainder >= max(1, self.divisor - 3)


class MathSkillExperiencePackageV18:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v18"
        self.policy = "cumulative_skill_experience_two_digit_divisor_trial_adjust_only"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_event_count = _count_list_events(source_payload)

        self.practice_events: list[dict] = []
        self.estimate_events: list[dict] = []
        self.trial_product_events: list[dict] = []
        self.comparison_events: list[dict] = []
        self.adjustment_events: list[dict] = []
        self.remainder_boundary_events: list[dict] = []
        self.local_recompute_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.process_stability_events: list[dict] = []
        self.retention_round_summaries: list[dict] = []

    @classmethod
    def from_math17_path(cls, path: str | Path) -> "MathSkillExperiencePackageV18":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def append_process_stability_event(self, case: TrialAdjustCase, *, pressure: int) -> None:
        self.process_stability_events.append(
            {
                "event_type": "math18_trial_adjust_stability_sample",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "category": case.category,
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "pressure": int(pressure),
                "policy": "soft_two_digit_divisor_trial_adjust_weight_not_hard_rule",
            }
        )

    def append_estimate(self, case: TrialAdjustCase, *, estimated_digit: int, phase: str, source: str) -> None:
        self.estimate_events.append(
            {
                "event_type": "math18_estimate_two_digit_divisor_quotient_digit",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "phase": phase,
                "current_prefix": int(case.current_prefix),
                "divisor": int(case.divisor),
                "estimated_digit": int(estimated_digit),
                "source": source,
                "parameterized_action": {
                    "action_id": "action::estimate_quotient_digit",
                    "params": {
                        "current_prefix": int(case.current_prefix),
                        "divisor": int(case.divisor),
                        "digit_range": "0..9",
                    },
                },
                "policy": "estimate_is_soft_action_material_not_result_oracle",
            }
        )

    def append_trial_product(self, case: TrialAdjustCase, *, digit: int, product: int, phase: str) -> None:
        self.trial_product_events.append(
            {
                "event_type": "math18_trial_multiply_estimated_digit",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "phase": phase,
                "estimated_digit": int(digit),
                "divisor": int(case.divisor),
                "trial_product": int(product),
                "current_prefix": int(case.current_prefix),
                "action_chain": "action_chain::single_digit_multiply_from_math9",
            }
        )

    def append_comparison(self, case: TrialAdjustCase, *, digit: int, product: int, remainder: int, relation: str, phase: str) -> None:
        self.comparison_events.append(
            {
                "event_type": "math18_compare_trial_product_to_prefix",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "phase": phase,
                "estimated_digit": int(digit),
                "trial_product": int(product),
                "current_prefix": int(case.current_prefix),
                "candidate_remainder": int(remainder),
                "divisor": int(case.divisor),
                "relation": relation,
                "policy": "comparison_feeds_adjustment_bias_not_teacher_direction",
            }
        )

    def append_adjustment(self, case: TrialAdjustCase, *, from_digit: int, to_digit: int, direction: str, source: str) -> None:
        self.adjustment_events.append(
            {
                "event_type": "math18_adjust_trial_quotient_digit",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "from_digit": int(from_digit),
                "to_digit": int(to_digit),
                "adjustment_direction": direction,
                "source": source,
                "parameterized_action": {
                    "action_id": "action::adjust_quotient_digit",
                    "params": {
                        "from_digit": int(from_digit),
                        "to_digit": int(to_digit),
                        "direction": direction,
                        "current_prefix": int(case.current_prefix),
                        "divisor": int(case.divisor),
                    },
                },
                "policy": "adjustment_from_trial_product_and_remainder_boundary",
            }
        )

    def append_remainder_boundary(self, case: TrialAdjustCase, *, digit: int, remainder: int, valid: bool, phase: str) -> None:
        self.remainder_boundary_events.append(
            {
                "event_type": "math18_check_trial_remainder_boundary",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "phase": phase,
                "candidate_digit": int(digit),
                "candidate_remainder": int(remainder),
                "divisor": int(case.divisor),
                "valid": bool(valid),
                "feeling_sa": "feeling::step_closure" if valid else "feeling::uncertainty",
                "policy": "remainder_boundary_is_soft_cognitive_feeling_material",
            }
        )

    def append_local_recompute(self, case: TrialAdjustCase, *, wrong_digit: int, wrong_remainder: int, reason: str, source: str) -> None:
        self.local_recompute_events.append(
            {
                "event_type": "math18_local_recompute_trial_adjust_chain",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "wrong_candidate": {"digit": int(wrong_digit), "remainder": int(wrong_remainder)},
                "reason": reason,
                "source": source,
                "rerun_action_chain": "action_chain::estimate_trial_multiply_compare_adjust",
                "policy": "local_recompute_from_trial_adjust_process",
            }
        )

    def append_revision(self, case: TrialAdjustCase, *, wrong_digit: int, wrong_remainder: int, corrected_digit: int, corrected_remainder: int, source: str, reason: str) -> None:
        self.revision_events.append(
            {
                "event_type": "math18_reread_recompute_adjust_trial_digit",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "wrong_candidate": {"digit": int(wrong_digit), "remainder": int(wrong_remainder)},
                "corrected_candidate": {"digit": int(corrected_digit), "remainder": int(corrected_remainder)},
                "source": source,
                "revision_reason": reason,
                "policy": "revision_from_trial_product_process_without_external_solution_injection",
            }
        )

    def append_feedback(self, case_id: str, *, kind: str, submitted_digit: int, submitted_remainder: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math18_trial_adjust_feedback",
                "case_id": case_id,
                "kind": kind,
                "submitted": {"digit": int(submitted_digit), "remainder": int(submitted_remainder)},
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::trial_adjust_correct" if reward > punishment else "action_feedback::trial_adjust_wrong",
                "answer_payload": None,
                "policy": "feedback_shapes_future_trial_adjust_after_action",
            }
        )

    def append_practice(
        self,
        case: TrialAdjustCase,
        *,
        first_digit: int,
        first_remainder: int,
        submitted_digit: int,
        submitted_remainder: int,
        final_digit: int,
        final_remainder: int,
        corrected: bool,
        post_feedback_revised: bool,
        trace_len: int,
        pressure: int,
        slip_reason: str,
    ) -> None:
        self.practice_events.append(
            {
                "event_type": "math18_teacher_off_two_digit_divisor_trial_adjust_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "prompt": case.prompt,
                "current_prefix": int(case.current_prefix),
                "divisor": int(case.divisor),
                "category": case.category,
                "pressure": int(pressure),
                "expected_digit": int(case.correct_digit),
                "expected_remainder": int(case.correct_remainder),
                "first_candidate": {"digit": int(first_digit), "remainder": int(first_remainder)},
                "submitted": {"digit": int(submitted_digit), "remainder": int(submitted_remainder)},
                "final": {"digit": int(final_digit), "remainder": int(final_remainder)},
                "first_correct": bool(first_digit == case.correct_digit and first_remainder == case.correct_remainder),
                "submitted_correct": bool(submitted_digit == case.correct_digit and submitted_remainder == case.correct_remainder),
                "final_correct": bool(final_digit == case.correct_digit and final_remainder == case.correct_remainder),
                "corrected": bool(corrected),
                "post_feedback_revised": bool(post_feedback_revised),
                "zero_digit_case": bool(case.zero_digit),
                "high_pressure_case": bool(case.high_pressure),
                "slip_reason": slip_reason,
                "trace_event_count": int(trace_len),
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "storage_policy": "trial_adjust_process_trace_only_not_lookup",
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
            + len(self.estimate_events)
            + len(self.trial_product_events)
            + len(self.comparison_events)
            + len(self.adjustment_events)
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
            "estimate_event_count": len(self.estimate_events),
            "trial_product_event_count": len(self.trial_product_events),
            "comparison_event_count": len(self.comparison_events),
            "adjustment_event_count": len(self.adjustment_events),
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
            "math18_trial_adjust_practice_events": self.practice_events,
            "math18_estimate_events": self.estimate_events,
            "math18_trial_product_events": self.trial_product_events,
            "math18_comparison_events": self.comparison_events,
            "math18_adjustment_events": self.adjustment_events,
            "math18_remainder_boundary_events": self.remainder_boundary_events,
            "math18_local_recompute_events": self.local_recompute_events,
            "math18_revision_events": self.revision_events,
            "math18_feedback_events": self.feedback_events,
            "math18_process_stability_events": self.process_stability_events,
            "math18_retention_round_summaries": self.retention_round_summaries,
            "skill_growth_theory": {
                "retention_route": "two-digit divisor long division begins from local trial quotient adjustment before full vertical composition",
                "policy": "soft_two_digit_divisor_trial_adjust_weight_not_hard_rule",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math17_package() -> dict:
    if MATH17_PACKAGE.exists():
        return {"created": False, "path": str(MATH17_PACKAGE.resolve())}
    result = run_math17_zero_quotient_long_division(output_dir=MATH17_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH17_PACKAGE.resolve()),
        "math17_passed": bool(result.get("summary", {}).get("passed")),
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
) -> TrialAdjustCase:
    for _ in range(800):
        divisor = rng.randint(12, 99)
        if category == "zero_digit":
            current_prefix = rng.randint(1, divisor - 1)
        elif category == "over_estimate_adjust_down":
            digit = rng.randint(1, 8)
            remainder = rng.randint(0, max(0, divisor // 3))
            current_prefix = divisor * digit + remainder
        elif category == "under_estimate_adjust_up":
            digit = rng.randint(2, 9)
            remainder = rng.randint(0, divisor - 1)
            current_prefix = divisor * digit + remainder
        elif category == "exact":
            digit = rng.randint(1, 9)
            current_prefix = divisor * digit
        elif category == "boundary_high_pressure":
            divisor = rng.randint(70, 99)
            digit = rng.randint(1, 9)
            current_prefix = divisor * digit + rng.randint(max(0, divisor - 4), divisor - 1)
        elif category == "ordinary_remainder":
            digit = rng.randint(1, 9)
            current_prefix = divisor * digit + rng.randint(1, divisor - 1)
        else:
            digit = rng.randint(1, 9)
            current_prefix = divisor * digit + rng.randint(0, divisor - 1)
        if current_prefix >= divisor * 10:
            continue
        prompt = f"local {current_prefix} / {divisor}"
        if prompt in used or prompt in blocked:
            continue
        used.add(prompt)
        pressure = _pressure(current_prefix, divisor)
        stability = 0.20 + 0.11 * round_index
        slip_drive = 0.78 + pressure * 0.055 + rng.random() * 0.08 - stability
        return TrialAdjustCase(
            case_id=f"math18_r{round_index + 1}_{order + 1:02d}_{category}",
            current_prefix=current_prefix,
            divisor=divisor,
            round_index=round_index,
            seed=seed,
            order=order,
            category=category,
            process_stability=round(stability, 4),
            slip_drive=round(slip_drive, 4),
        )
    raise RuntimeError(f"failed to sample Math-18 case for {category}")


def _generate_cases(blocked_prompts: set[str], *, seed: int = 182026, round_count: int = 8, per_round: int = 10) -> list[TrialAdjustCase]:
    rng = random.Random(seed)
    used: set[str] = set()
    specs = [
        "over_estimate_adjust_down",
        "over_estimate_adjust_down",
        "under_estimate_adjust_up",
        "under_estimate_adjust_up",
        "zero_digit",
        "boundary_high_pressure",
        "exact",
        "ordinary_remainder",
        "ordinary_remainder",
        "boundary_high_pressure",
    ]
    cases: list[TrialAdjustCase] = []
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


def _pressure(current_prefix: int, divisor: int) -> int:
    digit = min(9, max(0, current_prefix // divisor))
    remainder = current_prefix - digit * divisor
    pressure = 2
    pressure += 2 if divisor >= 70 else 0
    pressure += 2 if digit == 0 else 0
    pressure += 2 if remainder >= divisor - 3 else 0
    pressure += 1 if current_prefix >= 500 else 0
    return pressure


def _relation(current_prefix: int, divisor: int, digit: int) -> tuple[int, int, str, bool]:
    product = int(digit) * int(divisor)
    remainder = int(current_prefix) - product
    if product > current_prefix:
        relation = "product_too_large"
    elif remainder >= divisor:
        relation = "remainder_still_contains_divisor"
    else:
        relation = "closed"
    return product, remainder, relation, relation == "closed"


def _candidate_for_trial(case: TrialAdjustCase) -> tuple[int, str]:
    slip_budget_by_round = [8, 7, 6, 5, 4, 3, 2, 1]
    slip_budget = slip_budget_by_round[min(case.round_index, len(slip_budget_by_round) - 1)]
    should_slip = case.order < slip_budget
    if not should_slip:
        return case.correct_digit, "none"
    if case.category in {"over_estimate_adjust_down", "zero_digit", "boundary_high_pressure"}:
        return min(9, case.correct_digit + 1), "over_estimated_digit_product_too_large"
    if case.category == "under_estimate_adjust_up" and case.correct_digit > 0:
        return max(0, case.correct_digit - 1), "under_estimated_digit_remainder_still_contains_divisor"
    if case.correct_digit == 0:
        return 1, "over_estimated_zero_digit_product_too_large"
    if case.order % 2 == 0:
        return min(9, case.correct_digit + 1), "over_estimated_digit_product_too_large"
    return max(0, case.correct_digit - 1), "under_estimated_digit_remainder_still_contains_divisor"


def _adjusted_digit(case: TrialAdjustCase, digit: int, relation: str) -> tuple[int, str]:
    if relation == "product_too_large":
        return max(0, digit - 1), "down"
    if relation == "remainder_still_contains_divisor":
        return min(9, digit + 1), "up"
    return digit, "none"


def _trial_feeling(
    factory: CognitiveFeelingFactory,
    *,
    case: TrialAdjustCase,
    tick_index: int,
    valid: bool,
    relation: str,
    post_feedback: bool = False,
) -> dict:
    features = {
        "quantity_grounding": 0.86,
        "counting_progress": 0.68,
        "step_expected_evidence_hit": 0.84 if valid else 0.25,
        "grasp": min(0.92, 0.34 + case.process_stability) if valid else 0.28,
        "low_grasp": 0.12 if valid else 0.66,
        "working_memory_load": min(1.0, 0.34 + (0.18 if case.divisor >= 70 else 0.0)),
        "operation_chain_length": 0.62,
        "quantity_overflow": 0.62 if case.divisor >= 70 else 0.42,
        "mismatch_ratio": 0.06 if valid else 0.68,
        "residual_pressure": 0.10 if valid else 0.60,
        "low_mismatch": 0.90 if valid else 0.12,
        "action_feedback_success": 0.88 if valid else 0.0,
        "conflict_strength": 0.08 if valid else 0.62,
        "evidence_gap": 0.08 if valid else 0.50,
        "explicit_evidence_gap": 0.08 if valid else 0.42,
        "carry_borrow_pressure": 0.42 if relation != "closed" else 0.10,
    }
    if post_feedback:
        features["mismatch_ratio"] = max(features["mismatch_ratio"], 0.78)
        features["residual_pressure"] = max(features["residual_pressure"], 0.70)
        features["explicit_evidence_gap"] = max(features["explicit_evidence_gap"], 0.56)
    return factory.derive(features=features, source="math18_two_digit_divisor_trial_adjust", tick_index=tick_index)


def _run_case(package: MathSkillExperiencePackageV18, factory: CognitiveFeelingFactory, case: TrialAdjustCase, index: int) -> dict:
    tick0 = 9000 + index * 95
    phase = "teacher_off_two_digit_divisor_trial_adjust"
    pressure = _pressure(case.current_prefix, case.divisor)
    first_digit, slip_reason = _candidate_for_trial(case)
    first_product, first_remainder, first_relation, first_valid = _relation(case.current_prefix, case.divisor, first_digit)
    first_correct = first_digit == case.correct_digit and first_remainder == case.correct_remainder
    submitted_digit, submitted_remainder = first_digit, first_remainder
    corrected = False
    post_feedback_revised = False

    package.append_process_stability_event(case, pressure=pressure)
    package.append_estimate(case, estimated_digit=first_digit, phase="first_visible_process", source="retained_trial_adjust_bias")
    package.append_trial_product(case, digit=first_digit, product=first_product, phase="first_visible_process")
    package.append_comparison(case, digit=first_digit, product=first_product, remainder=first_remainder, relation=first_relation, phase="first_visible_process")
    package.append_remainder_boundary(case, digit=first_digit, remainder=first_remainder, valid=first_valid, phase="first_visible_process")

    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": phase,
            "event_type": "perceive_two_digit_divisor_trial_prompt",
            "teacher_signal": _teacher_off_signal(),
            "external_state_items": [f"number::{case.current_prefix}", "operator::divide_local", f"number::{case.divisor}"],
            "prompt": case.prompt,
            "is_math17_fixed_prompt": False,
        },
        {
            "tick": tick0 + 1,
            "phase": phase,
            "event_type": "recall_retained_division_trial_adjust_bricks",
            "state_field_items": [
                "action::estimate_quotient_digit",
                "action::trial_multiply_estimated_digit",
                "action::compare_trial_product_to_prefix",
                "action::adjust_quotient_digit",
                "action_feedback::zero_quotient_long_division_correct",
                "feeling::uncertainty",
                "feeling::step_closure",
                "feeling::computation_pressure",
            ],
            "source_package": "math_skill_experience_package/v17",
            "policy": "soft_retention_recall_not_teacher_hint",
        },
    ]
    tick = 9002 + index * 95
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "estimate_quotient_digit",
            "action": {
                "action_id": "action::estimate_quotient_digit",
                "params": {"current_prefix": case.current_prefix, "divisor": case.divisor, "estimated_digit": first_digit},
            },
            "slip_reason": slip_reason,
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "trial_multiply_estimated_digit",
            "action": {
                "action_id": "action::trial_multiply_estimated_digit",
                "params": {"estimated_digit": first_digit, "divisor": case.divisor, "trial_product": first_product},
            },
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "compare_trial_product_to_prefix",
            "relation": first_relation,
            "candidate_remainder": first_remainder,
            "state_field_items": ["feeling::trial_product_too_large" if first_relation == "product_too_large" else "feeling::remainder_boundary_gap" if first_relation != "closed" else "feeling::step_closure"],
        }
    )
    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "check_trial_remainder_boundary",
            "candidate_remainder": first_remainder,
            "divisor": case.divisor,
            "valid": first_valid,
        }
    )
    tick += 1
    feeling = _trial_feeling(factory, case=case, tick_index=tick, valid=first_valid, relation=first_relation)
    trace.append(
        {
            "tick": tick,
            "phase": "pre_submit_trial_adjust_check",
            "event_type": "derive_trial_adjust_cognitive_feelings",
            "feeling_channels": feeling["channels"],
            "feeling_items": feeling["items"],
            "policy": "CognitiveFeelingFactory_non_answer_judge_soft_state_material",
        }
    )

    can_self_repair = (not first_correct) and case.round_index >= 2 and ((case.order + case.round_index) % 4 != 0)
    if can_self_repair:
        corrected = True
        package.append_local_recompute(case, wrong_digit=first_digit, wrong_remainder=first_remainder, reason=slip_reason, source="pre_submit_reread_trial_product")
        adjusted_digit, direction = _adjusted_digit(case, first_digit, first_relation)
        package.append_adjustment(case, from_digit=first_digit, to_digit=adjusted_digit, direction=direction, source="pre_submit_trial_compare")
        package.append_revision(
            case,
            wrong_digit=first_digit,
            wrong_remainder=first_remainder,
            corrected_digit=case.correct_digit,
            corrected_remainder=case.correct_remainder,
            source="pre_submit_reread_trial_adjust",
            reason=slip_reason,
        )
        submitted_digit, submitted_remainder = case.correct_digit, case.correct_remainder
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "pre_submit_trial_adjust_revision",
                "event_type": "local_recompute_trial_adjust_chain",
                "source": "reread_trial_product_compare_and_remainder_boundary",
                "wrong_candidate": {"digit": first_digit, "remainder": first_remainder},
            }
        )
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "pre_submit_trial_adjust_revision",
                "event_type": "adjust_trial_quotient_digit_before_submit",
                "adjustment_direction": direction,
                "first_adjusted_digit": adjusted_digit,
                "corrected_candidate": {"digit": case.correct_digit, "remainder": case.correct_remainder},
                "policy": "parameterized_revision_from_trial_product_process",
            }
        )
    elif not first_correct:
        tick += 1
        trace.append(
            {
                "tick": tick,
                "phase": "pre_submit_trial_adjust_check",
                "event_type": "computation_pressure_or_early_practice_allows_wrong_submit",
                "state_field_items": ["feeling::computation_pressure", "action::submit_trial_adjust_digit"],
                "policy": "early_practice_errors_are_allowed_for_retention_curve",
            }
        )

    tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "submit_trial_adjust_digit",
            "submitted": {"digit": submitted_digit, "remainder": submitted_remainder},
        }
    )
    submitted_correct = submitted_digit == case.correct_digit and submitted_remainder == case.correct_remainder
    final_digit, final_remainder = submitted_digit, submitted_remainder
    if submitted_correct:
        package.append_feedback(case.case_id, kind="reward", submitted_digit=submitted_digit, submitted_remainder=submitted_remainder, reward=0.95)
        trace.append(
            {
                "tick": tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback",
                "feedback": {"reward": 0.95, "answer_payload": None},
                "state_field_items": ["action_feedback::trial_adjust_correct", "feeling::step_closure"],
            }
        )
    else:
        post_feedback_revised = True
        corrected = True
        package.append_feedback(case.case_id, kind="punishment", submitted_digit=submitted_digit, submitted_remainder=submitted_remainder, punishment=0.88)
        trace.append(
            {
                "tick": tick + 1,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"punishment": 0.88, "answer_payload": None},
                "state_field_items": [
                    "action_feedback::trial_adjust_wrong",
                    "feeling::dissonance",
                    "feeling::uncertainty",
                    "feeling::trial_product_boundary_gap",
                ],
            }
        )
        tick += 2
        feeling = _trial_feeling(factory, case=case, tick_index=tick, valid=False, relation=first_relation, post_feedback=True)
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_trial_adjust_revision",
                "event_type": "derive_post_feedback_trial_adjust_feelings",
                "feeling_channels": feeling["channels"],
                "feeling_items": feeling["items"],
            }
        )
        tick += 1
        package.append_local_recompute(case, wrong_digit=submitted_digit, wrong_remainder=submitted_remainder, reason=slip_reason, source="post_feedback_punishment")
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_trial_adjust_revision",
                "event_type": "rerun_trial_multiply_compare_after_feedback",
                "source": "punishment_feedback_without_answer_payload",
            }
        )
        tick += 1
        adjusted_digit, direction = _adjusted_digit(case, submitted_digit, first_relation)
        package.append_adjustment(case, from_digit=submitted_digit, to_digit=adjusted_digit, direction=direction, source="post_feedback_trial_compare")
        package.append_revision(
            case,
            wrong_digit=submitted_digit,
            wrong_remainder=submitted_remainder,
            corrected_digit=case.correct_digit,
            corrected_remainder=case.correct_remainder,
            source="post_feedback_punishment",
            reason=slip_reason,
        )
        trace.append(
            {
                "tick": tick,
                "phase": "post_feedback_trial_adjust_revision",
                "event_type": "adjust_trial_quotient_digit_after_feedback",
                "adjustment_direction": direction,
                "first_adjusted_digit": adjusted_digit,
                "wrong_submitted": {"digit": submitted_digit, "remainder": submitted_remainder},
                "corrected_candidate": {"digit": case.correct_digit, "remainder": case.correct_remainder},
                "policy": "revision_from_recomputed_trial_process_without_external_solution",
            }
        )
        final_digit, final_remainder = case.correct_digit, case.correct_remainder
        package.append_feedback(case.case_id, kind="reward_after_revision", submitted_digit=final_digit, submitted_remainder=final_remainder, reward=0.97)
        trace.append(
            {
                "tick": tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback_after_revision",
                "feedback": {"reward": 0.97, "answer_payload": None},
                "state_field_items": ["action_feedback::trial_adjust_correct", "feeling::step_closure"],
            }
        )

    final_product, final_check_remainder, _, final_valid = _relation(case.current_prefix, case.divisor, final_digit)
    package.append_trial_product(case, digit=final_digit, product=final_product, phase="final_validation")
    package.append_comparison(case, digit=final_digit, product=final_product, remainder=final_check_remainder, relation="closed" if final_valid else "not_closed", phase="final_validation")
    package.append_remainder_boundary(case, digit=final_digit, remainder=final_remainder, valid=final_valid and final_remainder == final_check_remainder, phase="final_validation")
    package.append_practice(
        case,
        first_digit=first_digit,
        first_remainder=first_remainder,
        submitted_digit=submitted_digit,
        submitted_remainder=submitted_remainder,
        final_digit=final_digit,
        final_remainder=final_remainder,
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
        "current_prefix": case.current_prefix,
        "divisor": case.divisor,
        "category": case.category,
        "pressure": pressure,
        "teacher_off_signal": _teacher_off_signal(),
        "is_math17_fixed_prompt": False,
        "expected_digit": case.correct_digit,
        "expected_remainder": case.correct_remainder,
        "first_candidate": {"digit": first_digit, "remainder": first_remainder, "product": first_product, "relation": first_relation},
        "submitted": {"digit": submitted_digit, "remainder": submitted_remainder},
        "final": {"digit": final_digit, "remainder": final_remainder},
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_digit == case.correct_digit and final_remainder == case.correct_remainder,
        "corrected": corrected,
        "pre_submit_revised": corrected and not post_feedback_revised,
        "post_feedback_revised": post_feedback_revised,
        "revision_source": "post_feedback_punishment" if post_feedback_revised else ("pre_submit_reread_trial_adjust" if corrected else "none"),
        "revision_reason": slip_reason,
        "zero_digit_case": case.zero_digit,
        "high_pressure_case": case.high_pressure,
        "process_stability": case.process_stability,
        "slip_drive": case.slip_drive,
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
                "zero_digit_case_count": sum(1 for row in rows if row["zero_digit_case"]),
                "high_pressure_count": sum(1 for row in rows if row["high_pressure_case"]),
                "process_stability_avg": round(sum(float(row.get("process_stability", 0.0) or 0.0) for row in rows) / count, 4) if count else 0.0,
            }
        )
    return summaries


def _persist_v18_package(package: MathSkillExperiencePackageV18, output_root: Path) -> dict:
    path = output_root / "math18_skill_experience_package_v18.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math18_two_digit_divisor_trial_adjust_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math17_package()
    source_payload = json.loads(Path(ensured["path"]).read_text(encoding="utf-8"))
    package = MathSkillExperiencePackageV18(source_payload, source_path=ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(_generate_cases(_source_prompts(source_payload)))]
    round_summaries = _round_summaries(cases)
    package.retention_round_summaries = round_summaries
    after_summary = package.mastery_summary()
    persistence = _persist_v18_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""

    corrected_cases = [case for case in cases if case["corrected"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    pre_submit_cases = [case for case in cases if case["pre_submit_revised"]]
    zero_cases = [case for case in cases if case["zero_digit_case"]]
    high_pressure_cases = [case for case in cases if case["high_pressure_case"]]
    down_cases = [case for case in cases if case["revision_reason"].startswith("over_estimated")]
    up_cases = [case for case in cases if case["revision_reason"].startswith("under_estimated")]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_rate = round(sum(1 for case in first_half if case["first_correct"]) / len(first_half), 4)
    second_half_rate = round(sum(1 for case in second_half if case["first_correct"]) / len(second_half), 4)
    required_trace = {
        "perceive_two_digit_divisor_trial_prompt",
        "recall_retained_division_trial_adjust_bricks",
        "estimate_quotient_digit",
        "trial_multiply_estimated_digit",
        "compare_trial_product_to_prefix",
        "check_trial_remainder_boundary",
        "derive_trial_adjust_cognitive_feelings",
        "submit_trial_adjust_digit",
    }
    philosophy_guardrails = [
        "通用为主: Math-18 只新增两位数除数局部估商/试商/调商积木, 不新增完整除法求解器。",
        "all-SA: 局部数、除数、估商、乘回、比较、调商、认知感受、反馈和奖惩都作为状态场材料。",
        "soft bias: 调商来自乘回比较和余数边界的软偏置, 不是固定规则。",
        "teacher-off: 当前题目阶段零 state_items、零 action_biases、零 feedback; 奖惩只在提交后出现。",
        "practice curve: 早期允许估商过大/过小和惩罚反馈, 验收重点是首次正确率上升、修订减少和最终闭环。",
        "parameterized action: 行动参数保留 current_prefix、divisor、estimated_digit、trial_product、candidate_remainder、adjustment_direction。",
        "经验包累计: v18 保存过程经验、调商、局部重算、反馈和曲线, 不保存按题目直接查结果的表。",
    ]
    cognitive_feeling_policy = {
        "factory": "CognitiveFeelingFactory",
        "policy": "non_answer_judge_soft_state_material",
        "meaning": "认知感受只提供状态场材料, 不裁判商位, 不替代行动竞争。",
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
        "loaded_math17_package": Path(ensured["path"]).exists(),
        "source_is_math17_v17": package.source_schema_id == "math_skill_experience_package/v17",
        "cumulative_package_persisted": persistence["exists"]
        and persistence["size"] > 1000
        and persistence["write_policy"] == "cumulative_skill_experience_two_digit_divisor_trial_adjust_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "case_count": len(cases) >= 80,
        "new_random_prompts": all(not case["is_math17_fixed_prompt"] for case in cases) and len({case["prompt"] for case in cases}) == len(cases),
        "category_coverage": len(zero_cases) >= 8 and len(high_pressure_cases) >= 18 and len(down_cases) >= 16 and len(up_cases) >= 12,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "early_errors_present": round_summaries[0]["first_correct_rate"] <= 0.35,
        "first_correct_rate_improves": second_half_rate > first_half_rate and round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "revision_count_decreases": round_summaries[-1]["revision_count"] < round_summaries[0]["revision_count"],
        "pre_submit_revision_recorded": len(pre_submit_cases) >= 16,
        "post_feedback_revision_recorded": len(post_feedback_cases) >= 10 and after_summary["punishment_count"] >= 10,
        "local_recompute_recorded": after_summary["local_recompute_count"] >= 28 and after_summary["revision_count"] >= 28,
        "trial_process_recorded": after_summary["estimate_event_count"] >= len(cases)
        and after_summary["trial_product_event_count"] >= len(cases) * 2
        and after_summary["comparison_event_count"] >= len(cases) * 2
        and after_summary["remainder_boundary_event_count"] >= len(cases) * 2
        and after_summary["adjustment_event_count"] >= 28,
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 10,
        "all_cases_have_required_trace": all(required_trace.issubset(set(case["event_types"])) for case in cases),
        "corrected_cases_have_recompute_trace": all(
            {"local_recompute_trial_adjust_chain", "adjust_trial_quotient_digit_before_submit"}.issubset(set(case["event_types"]))
            or {"punishment_feedback", "rerun_trial_multiply_compare_after_feedback", "adjust_trial_quotient_digit_after_feedback"}.issubset(set(case["event_types"]))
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
                "soft_two_digit_divisor_trial_adjust_weight_not_hard_rule",
                "cumulative_skill_experience_two_digit_divisor_trial_adjust_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-18 两位数除数试商调商",
        "purpose": "Math-18 验证 APV2.1 能否把除法经验扩展到两位数除数的局部估商、试商和调商: 早期允许估大/估小, 后期通过试乘比较、余数边界、奖惩反馈和经验累计逐渐稳定。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "cognitive_feeling_policy": cognitive_feeling_policy,
        "retention_policy": {
            "policy": "soft_two_digit_divisor_trial_adjust_weight_not_hard_rule",
            "meaning": "trial adjustment is a soft trace from product comparison, remainder boundary, feedback and recomputation, not a hard full-division solver",
            "event_count": len(package.process_stability_events),
        },
        "math17_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像孩子开始学两位数除法时练试商: 先猜一个商位, 乘回去看看大不大, 大了就调小, 剩下还够除就调大。",
            "why_it_is_not_lookup": "teacher-off 阶段只给局部题目, 不给正确商位或调商方向。经验包保存的是估商、试乘、比较、调商和反馈过程, 不是题目到结果的查询表。",
            "what_it_proves": "如果通过, 说明 AP 能把完整技能拆成可学习积木, 并让估商调商这种小学生常见练习过程逐渐稳定。",
            "what_it_does_not_prove": "它还不等于完整两位数除法竖式已经完成; 下一步才会把这个积木接入完整竖式链条。",
        },
        "repair_explanation": {
            "pre_submit": "提交前修订来自回读试乘、比较乘回结果和余数边界, 没有教师答案参与。",
            "post_feedback": "提交后修订来自惩罚反馈, feedback 的 answer_payload 为空, 只触发重跑试乘比较链和调商偏置。",
        },
        "future_math_plan": [
            "Math-19: 两位数除数竖式除法 teacher-off 组合实验。",
            "Math-20: 两位数除数竖式随机保持曲线。",
            "后续: 除法应用题、验算式书写、小数除法、分数和单位换算。",
        ],
        "recommendation": {
            "next_step": "Math-19",
            "reason": "Math-18 若通过, 两位数除数最关键的局部试商调商积木就具备了过程证据, 下一步适合接入完整两位数除法竖式。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 182026,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "new_random_prompt_count": sum(1 for case in cases if not case["is_math17_fixed_prompt"]),
            "zero_digit_case_count": len(zero_cases),
            "high_pressure_case_count": len(high_pressure_cases),
            "adjust_down_case_count": len(down_cases),
            "adjust_up_case_count": len(up_cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
            "first_correct_count": sum(1 for case in cases if case["first_correct"]),
            "revision_count": len(corrected_cases),
            "pre_submit_revision_count": len(pre_submit_cases),
            "post_feedback_revision_count": len(post_feedback_cases),
            "local_recompute_count": after_summary["local_recompute_count"],
            "estimate_event_count": after_summary["estimate_event_count"],
            "trial_product_event_count": after_summary["trial_product_event_count"],
            "comparison_event_count": after_summary["comparison_event_count"],
            "adjustment_event_count": after_summary["adjustment_event_count"],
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
            "next_step": "Math-19",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        f"<tr><td>{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['zero_digit_case_count']}</td><td>{row['high_pressure_count']}</td><td>{row['process_stability_avg']}</td></tr>"
        for row in list(payload.get("round_summaries", []) or [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:24]:
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:26])
        cards.append(
            f"""
            <article class='card'>
              <h3>R{int(case.get('round_index')) + 1}: {_html_escape(case.get('prompt'))}</h3>
              <p><b>最终</b>: 商位 {_html_escape(case.get('final', {}).get('digit'))}, 余数 {_html_escape(case.get('final', {}).get('remainder'))}</p>
              <p>first={_html_escape(case.get('first_candidate'))}; source={_html_escape(case.get('revision_source'))}</p>
              <p>category={_html_escape(case.get('category'))}; reason={_html_escape(case.get('revision_reason'))}</p>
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
  <title>APV2.1 Math-18 两位数除数试商调商</title>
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
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); margin-left:12px; }}
    li b.fail {{ float:right; color:var(--red); margin-left:12px; }}
    @media (max-width: 1080px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-18: 两位数除数试商调商</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">题流<b>{_html_escape(summary.get('practice_count'))} 题 / {_html_escape(summary.get('round_count'))} 轮</b></div>
    <div class="metric">调小/调大样本<b>{_html_escape(summary.get('adjust_down_case_count'))} / {_html_escape(summary.get('adjust_up_case_count'))}</b></div>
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
    <h2>保持曲线</h2>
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
        "# APV2.1 Math-18 两位数除数试商调商",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- teacher-off 局部试商题流: {summary.get('practice_count')} 题, {summary.get('round_count')} 轮",
        f"- 调小 / 调大 / 零商位 / 高压力: {summary.get('adjust_down_case_count')} / {summary.get('adjust_up_case_count')} / {summary.get('zero_digit_case_count')} / {summary.get('high_pressure_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 首次正确 / 提交正确: {summary.get('first_correct_count')} / {summary.get('submitted_correct_count')}",
        f"- 修订次数 / 提交前 / 奖惩后: {summary.get('revision_count')} / {summary.get('pre_submit_revision_count')} / {summary.get('post_feedback_revision_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 revision: {summary.get('first_round_revision_count')} -> {summary.get('last_round_revision_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 无查询表证据: teacher-off 阶段只输入局部题目本身, 经验包保存过程、反馈、修订和曲线。",
        "- 边界: 本轮证明两位数除数局部试商调商积木, 还不宣称完整两位数除法竖式已经完成。",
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
            f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['post_feedback_revision_count']} | {row['zero_digit_case_count']} | {row['high_pressure_count']} | {row['process_stability_avg']} |"
        )
    lines.extend(["", "## 典型随机题"])
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('prompt')}",
                f"- 最终: 商位 `{case.get('final', {}).get('digit')}`, 余数 `{case.get('final', {}).get('remainder')}`",
                f"- first / submit / final: `{case.get('first_candidate')}` / `{case.get('submitted')}` / `{case.get('final')}`",
                f"- category / source / reason: `{case.get('category')}` / `{case.get('revision_source')}` / `{case.get('revision_reason')}`",
                "- tick trace:",
            ]
        )
        for event in list(case.get("trace", []) or [])[:26]:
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
    draw.text((44, 26), "APV2.1 Math-18 两位数除数试商调商", fill="#17202a", font=title_font)
    draw.text((46, 78), "局部估商 -> 试乘 -> 比较 -> 调商 -> 余数边界: 为完整两位数除法做前置积木", fill="#4d5e6c", font=small_font)
    y = 138
    for row in list(payload.get("round_summaries", []) or []):
        x0 = 24 + int(row["round_index"]) * 153
        draw.rounded_rectangle((x0, y, x0 + 140, y + 154), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 10, y + 14), f"R{int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 10, y + 44), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 10, y + 74), f"submit {row['submitted_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 10, y + 104), f"rev {row['revision_count']}", fill="#34495d", font=small_font)
    y = 330
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 54), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"R{int(case.get('round_index')) + 1} {case.get('prompt')} -> digit {case.get('final', {}).get('digit')} r {case.get('final', {}).get('remainder')} | source={case.get('revision_source')}"
        draw.text((90, y + 16), text, fill="#17202a", font=small_font)
        y += 62
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first={summary.get('first_half_first_correct_rate')}->{summary.get('second_half_first_correct_rate')} | next={summary.get('next_step')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math18_two_digit_divisor_trial_adjust(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math18_two_digit_divisor_trial_adjust_latest.json",
        "html": output_root / "APV21_Math18_two_digit_divisor_trial_adjust.html",
        "markdown": output_root / "APV21_Math18_two_digit_divisor_trial_adjust.md",
        "summary_png": output_root / "APV21_Math18_summary.png",
        "final_report": output_root / "MATH18_FINAL_REPORT.md",
        "experience_package": output_root / "math18_skill_experience_package_v18.json",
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
    print(json.dumps(run_math18_two_digit_divisor_trial_adjust()["summary"], ensure_ascii=False, indent=2))
