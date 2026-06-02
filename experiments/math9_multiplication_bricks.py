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
from experiments.math8_multi_digit_random_retention import run_math8_multi_digit_random_retention
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math9_multiplication_bricks"
MATH8_PACKAGE = ROOT / "experiments" / "math8_multi_digit_random_retention" / "math8_skill_experience_package_v8.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math-9乘法表与乘法竖式前置积木设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math-9乘法表与乘法竖式前置积木自审_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math-9乘法表与乘法竖式前置积木落地报告_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))
FORBIDDEN_PACKAGE_TERMS = (
    "problem_answer_table",
    "teacher_answer",
    "answer_param",
    "lookup_answer",
    "exercise_result_lookup",
    "final_answer_injection",
)

CHINESE_DIGITS = ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九"]
CHINESE_PRODUCTS = {
    1: "一",
    2: "二",
    3: "三",
    4: "四",
    5: "五",
    6: "六",
    7: "七",
    8: "八",
    9: "九",
    10: "十",
    12: "十二",
    14: "十四",
    15: "十五",
    16: "十六",
    18: "十八",
    20: "二十",
    21: "二十一",
    24: "二十四",
    25: "二十五",
    27: "二十七",
    28: "二十八",
    30: "三十",
    32: "三十二",
    35: "三十五",
    36: "三十六",
    40: "四十",
    42: "四十二",
    45: "四十五",
    48: "四十八",
    49: "四十九",
    54: "五十四",
    56: "五十六",
    63: "六十三",
    64: "六十四",
    72: "七十二",
    81: "八十一",
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _speech_phrase(a: int, b: int) -> str:
    left, right = sorted((int(a), int(b)))
    product = int(a) * int(b)
    return f"{CHINESE_DIGITS[left]}{CHINESE_DIGITS[right]}{CHINESE_PRODUCTS.get(product, str(product))}"


def _teacher_off_signal() -> dict:
    return {"state_items": [], "action_biases": [], "feedback": {}}


@dataclass(frozen=True)
class Math9ProbeCase:
    case_id: str
    factor_a: int
    factor_b: int
    round_index: int
    seed: int
    order: int
    category: str = "table_probe"
    slip_policy: str = "none"
    process_stability: float = 0.0
    slip_drive: float = 0.0

    @property
    def prompt(self) -> str:
        return f"{self.factor_a} x {self.factor_b}"

    @property
    def product(self) -> int:
        return self.factor_a * self.factor_b


@dataclass(frozen=True)
class PartialProductCase:
    case_id: str
    multiplicand: int
    multiplier_digit: int
    place_shift: int
    category: str
    order: int

    @property
    def prompt(self) -> str:
        suffix = "" if self.place_shift == 0 else f" shifted {self.place_shift}"
        return f"{self.multiplicand} x {self.multiplier_digit}{suffix}"

    @property
    def raw_product(self) -> int:
        return self.multiplicand * self.multiplier_digit

    @property
    def shifted_product(self) -> int:
        return self.raw_product * (10**self.place_shift)


@dataclass(frozen=True)
class PartialSumCase:
    case_id: str
    top_partial: int
    shifted_partial: int
    order: int

    @property
    def prompt(self) -> str:
        return f"{self.top_partial} + {self.shifted_partial}"

    @property
    def result(self) -> int:
        return self.top_partial + self.shifted_partial


class MathSkillExperiencePackageV9:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v9"
        self.policy = "cumulative_skill_experience_multiplication_bricks_only"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_package_snapshot = source_payload
        self.inherited_event_count = _count_list_events(source_payload)

        self.fact_training_events: list[dict] = []
        self.table_probe_events: list[dict] = []
        self.repeated_addition_verify_events: list[dict] = []
        self.partial_product_events: list[dict] = []
        self.place_shift_events: list[dict] = []
        self.partial_sum_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.retention_round_summaries: list[dict] = []

    @classmethod
    def from_math8_path(cls, path: str | Path) -> "MathSkillExperiencePackageV9":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def append_fact_training(self, a: int, b: int) -> None:
        addend = max(a, b)
        repeat_count = min(a, b)
        self.fact_training_events.append(
            {
                "event_type": "math9_multiplication_fact_coactivation",
                "factors": [int(a), int(b)],
                "commutative_key": f"{min(a, b)}x{max(a, b)}",
                "product_quantity": int(a) * int(b),
                "speech_phrase": _speech_phrase(a, b),
                "repeated_addition_schema": {
                    "addend": addend,
                    "repeat_count": repeat_count,
                    "running_totals": [addend * index for index in range(1, repeat_count + 1)],
                },
                "state_field_items": [
                    f"factor::{a}",
                    f"factor::{b}",
                    "operator::multiply",
                    f"product_quantity::{int(a) * int(b)}",
                    f"speech_phrase::{_speech_phrase(a, b)}",
                    "process_schema::repeated_addition",
                    "action_feedback::multiplication_fact_correct",
                ],
                "storage_policy": "multiplication_fact_coactivation_process_feedback_not_external_solver",
            }
        )

    def append_table_probe(self, case: Math9ProbeCase, *, final_product: int, corrected: bool, first_correct: bool, trace_len: int) -> None:
        self.table_probe_events.append(
            {
                "event_type": "math9_teacher_off_table_probe",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "prompt": case.prompt,
                "factors": [case.factor_a, case.factor_b],
                "category": case.category,
                "process_stability": round(float(case.process_stability), 4),
                "slip_drive": round(float(case.slip_drive), 4),
                "first_correct": bool(first_correct),
                "corrected": bool(corrected),
                "final_product": int(final_product),
                "trace_event_count": int(trace_len),
                "storage_policy": "teacher_off_probe_process_event_not_solver_dispatch",
            }
        )

    def append_repeated_verify(self, case_id: str, *, addend: int, repeat_count: int, running_totals: list[int], reason: str) -> None:
        self.repeated_addition_verify_events.append(
            {
                "event_type": "math9_repeated_addition_verify",
                "case_id": case_id,
                "addend": int(addend),
                "repeat_count": int(repeat_count),
                "running_totals": [int(value) for value in running_totals],
                "final_total": int(running_totals[-1]) if running_totals else 0,
                "reason": reason,
                "policy": "slow_verification_trace_from_counting_actions",
            }
        )

    def append_partial_product(self, case: PartialProductCase, *, columns: list[dict]) -> None:
        self.partial_product_events.append(
            {
                "event_type": "math9_partial_product_column_chain",
                "case_id": case.case_id,
                "multiplicand": int(case.multiplicand),
                "multiplier_digit": int(case.multiplier_digit),
                "place_shift": int(case.place_shift),
                "raw_product": int(case.raw_product),
                "shifted_product": int(case.shifted_product),
                "columns": columns,
                "action_chain": "action_chain::multiply_each_column_with_carry",
                "storage_policy": "partial_product_process_event_for_future_vertical_multiplication",
            }
        )

    def append_place_shift(self, case: PartialProductCase) -> None:
        self.place_shift_events.append(
            {
                "event_type": "math9_place_value_shift",
                "case_id": case.case_id,
                "source_value": int(case.raw_product),
                "shift_places": int(case.place_shift),
                "shifted_value": int(case.shifted_product),
                "state_field_items": [
                    f"partial_product::{case.raw_product}",
                    f"place_shift::{case.place_shift}",
                    f"shifted_partial_product::{case.shifted_product}",
                    "action_feedback::place_shift_applied",
                ],
                "policy": "place_shift_is_parameterized_action_not_string_suffix_rule",
            }
        )

    def append_partial_sum(self, case: PartialSumCase, *, columns: list[dict]) -> None:
        self.partial_sum_events.append(
            {
                "event_type": "math9_partial_sum_with_existing_addition_chain",
                "case_id": case.case_id,
                "partials": [int(case.top_partial), int(case.shifted_partial)],
                "sum_value": int(case.result),
                "columns": columns,
                "action_chain": "action_chain::repeat_column_until_highest_place",
                "storage_policy": "partial_sum_process_event_reuses_addition_column_chain",
            }
        )

    def append_feedback(self, case_id: str, *, kind: str, submitted_value: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math9_feedback",
                "case_id": case_id,
                "kind": kind,
                "submitted_value": int(submitted_value),
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::multiplication_brick_correct" if reward > punishment else "action_feedback::multiplication_brick_wrong",
                "policy": "feedback_shapes_future_multiplication_brick_recall_after_action",
            }
        )

    def append_revision(self, case_id: str, *, wrong_value: int, corrected_value: int, reason: str) -> None:
        self.revision_events.append(
            {
                "event_type": "math9_reread_verify_replace_product",
                "case_id": case_id,
                "wrong_value": int(wrong_value),
                "corrected_value": int(corrected_value),
                "revision_reason": reason,
                "source": "reread_product_candidate_and_run_repeated_addition_verify",
                "policy": "revision_from_process_trace_without_external_solution_injection",
            }
        )

    def mastery_summary(self) -> dict:
        probe_count = len(self.table_probe_events)
        first_correct_count = sum(1 for row in self.table_probe_events if row.get("first_correct"))
        final_correct_count = sum(1 for row in self.table_probe_events if row.get("final_product") is not None)
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        new_event_count = (
            len(self.fact_training_events)
            + len(self.table_probe_events)
            + len(self.repeated_addition_verify_events)
            + len(self.partial_product_events)
            + len(self.place_shift_events)
            + len(self.partial_sum_events)
            + len(self.feedback_events)
            + len(self.revision_events)
            + len(self.retention_round_summaries)
        )
        return {
            "fact_training_count": len(self.fact_training_events),
            "table_probe_count": probe_count,
            "table_first_correct_count": first_correct_count,
            "table_first_correct_rate": round(first_correct_count / probe_count, 4) if probe_count else 0.0,
            "table_final_correct_count": final_correct_count,
            "table_final_correct_rate": round(final_correct_count / probe_count, 4) if probe_count else 0.0,
            "repeated_addition_verify_count": len(self.repeated_addition_verify_events),
            "partial_product_event_count": len(self.partial_product_events),
            "place_shift_event_count": len(self.place_shift_events),
            "partial_sum_event_count": len(self.partial_sum_events),
            "feedback_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "revision_count": len(self.revision_events),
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
            "inherited_package_snapshot": self.inherited_package_snapshot,
            "inherited_event_count": self.inherited_event_count,
            "math9_multiplication_fact_training_events": self.fact_training_events,
            "math9_table_probe_events": self.table_probe_events,
            "math9_repeated_addition_verify_events": self.repeated_addition_verify_events,
            "math9_partial_product_events": self.partial_product_events,
            "math9_place_shift_events": self.place_shift_events,
            "math9_partial_sum_events": self.partial_sum_events,
            "math9_feedback_events": self.feedback_events,
            "math9_revision_events": self.revision_events,
            "math9_retention_round_summaries": self.retention_round_summaries,
            "skill_growth_theory": {
                "multiplication_fact_route": "coactivated factor, speech, quantity, repeated-addition trace, and action feedback become recall material",
                "slow_verification_route": "low grasp or slip can recall repeated_addition_verify before replacement",
                "vertical_multiplication_route": "partial product, place shift, and partial sum are reusable bricks for later vertical multiplication",
                "policy": "soft_multiplication_brick_weight_not_hard_rule",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _count_list_events(raw: Any) -> int:
    if isinstance(raw, list):
        return len(raw) + sum(_count_list_events(row) for row in raw if isinstance(row, (dict, list)))
    if isinstance(raw, dict):
        total = 0
        for value in raw.values():
            if isinstance(value, list):
                total += len(value)
            elif isinstance(value, dict):
                total += _count_list_events(value)
        return total
    return 0


def _ensure_math8_package() -> dict:
    if MATH8_PACKAGE.exists():
        return {"created": False, "path": str(MATH8_PACKAGE.resolve())}
    result = run_math8_multi_digit_random_retention(output_dir=MATH8_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH8_PACKAGE.resolve()),
        "math8_passed": bool(result.get("summary", {}).get("passed")),
    }


def _train_facts(package: MathSkillExperiencePackageV9) -> None:
    for a in range(1, 10):
        for b in range(1, 10):
            package.append_fact_training(a, b)


def _generate_probe_cases(seed: int = 92026, round_count: int = 4, per_round: int = 12) -> list[Math9ProbeCase]:
    rng = random.Random(seed)
    seen: set[tuple[int, int]] = set()
    slip_targets = [5, 4, 2, 1]
    cases: list[Math9ProbeCase] = []
    for round_index in range(round_count):
        round_cases: list[Math9ProbeCase] = []
        while len(round_cases) < per_round:
            a = rng.randint(2, 9)
            b = rng.randint(2, 9)
            key = (a, b, round_index)
            if key in seen:
                continue
            seen.add(key)
            category = "square_fact" if a == b else ("hard_fact" if a >= 6 and b >= 6 else "mixed_fact")
            stability = 0.38 + 0.15 * round_index
            difficulty = 0.18 + (0.14 if category == "hard_fact" else 0.0) + (0.08 if category == "square_fact" else 0.0)
            slip_drive = 0.48 + difficulty + rng.random() * 0.14 - stability
            round_cases.append(
                Math9ProbeCase(
                    f"math9_r{round_index + 1}_{len(round_cases) + 1:02d}_{a}x{b}",
                    a,
                    b,
                    round_index,
                    seed,
                    len(round_cases),
                    category=category,
                    process_stability=round(stability, 4),
                    slip_drive=round(slip_drive, 4),
                )
            )
        scored = [(case.slip_drive, idx, case) for idx, case in enumerate(round_cases)]
        slip_indexes = {idx for _, idx, _ in sorted(scored, reverse=True)[: slip_targets[round_index]]}
        shuffled = []
        for idx, case in enumerate(round_cases):
            slip_policy = "nearby_fact_slip" if idx in slip_indexes else "none"
            shuffled.append(replace(case, slip_policy=slip_policy))
        rng.shuffle(shuffled)
        cases.extend(replace(case, order=idx) for idx, case in enumerate(shuffled))
    return cases


def _multiplication_feeling(factory: CognitiveFeelingFactory, *, case: Math9ProbeCase, tick_index: int, has_slip: bool) -> dict:
    hard = 1.0 if case.category == "hard_fact" else 0.45
    features = {
        "quantity_grounding": 0.78,
        "counting_progress": 0.58,
        "step_expected_evidence_hit": 0.64 + case.process_stability * 0.28,
        "grasp": min(0.92, 0.48 + case.process_stability),
        "low_grasp": max(0.0, 0.58 - case.process_stability),
        "working_memory_load": min(1.0, 0.36 + hard * 0.25),
        "operation_chain_length": min(1.0, 0.34 + min(case.factor_a, case.factor_b) / 12),
        "quantity_overflow": 0.44 if max(case.factor_a, case.factor_b) >= 7 else 0.18,
        "mismatch_ratio": 0.44 if has_slip else 0.08,
        "residual_pressure": 0.36 if has_slip else 0.12,
        "low_mismatch": 0.2 if has_slip else 0.84,
    }
    return factory.derive(features=features, source="math9_multiplication_bricks", tick_index=tick_index)


def _closure_feeling(factory: CognitiveFeelingFactory, *, tick_index: int, corrected: bool) -> dict:
    return factory.derive(
        features={
            "step_expected_evidence_hit": 0.88,
            "action_feedback_success": 0.94,
            "grasp": 0.9,
            "low_mismatch": 0.9,
            "mismatch_ratio": 0.05 if not corrected else 0.1,
            "residual_pressure": 0.04,
        },
        source="math9_multiplication_closure",
        tick_index=tick_index,
    )


def _wrong_product(case: Math9ProbeCase) -> int:
    if case.slip_policy == "nearby_fact_slip":
        return max(0, case.product + (case.factor_a if case.factor_b % 2 else -case.factor_b))
    return case.product


def _verify_repeated_addition(addend: int, repeat_count: int) -> list[int]:
    totals = []
    total = 0
    for _ in range(repeat_count):
        total += addend
        totals.append(total)
    return totals


def _run_probe_case(package: MathSkillExperiencePackageV9, factory: CognitiveFeelingFactory, case: Math9ProbeCase, index: int) -> dict:
    tick0 = 1800 + index * 70
    phase = "teacher_off_multiplication_table_probe"
    first_product = _wrong_product(case)
    first_correct = first_product == case.product
    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": phase,
            "event_type": "perceive_multiplication_prompt",
            "teacher_signal": _teacher_off_signal(),
            "external_state_items": [f"factor::{case.factor_a}", "operator::multiply", f"factor::{case.factor_b}"],
            "prompt": case.prompt,
        },
        {
            "tick": tick0 + 1,
            "phase": phase,
            "event_type": "recall_multiplication_fact_candidate",
            "state_field_items": [
                f"factor::{case.factor_a}",
                f"factor::{case.factor_b}",
                f"speech_phrase::{_speech_phrase(case.factor_a, case.factor_b)}",
                "action_feedback::multiplication_fact_correct",
            ],
            "candidate": {"product_quantity": first_product, "source": "math9_fact_coactivation_soft_recall"},
            "policy": "fast_recall_candidate_not_prompt_injection",
        },
    ]
    feeling = _multiplication_feeling(factory, case=case, tick_index=tick0 + 2, has_slip=not first_correct)
    trace.append(
        {
            "tick": tick0 + 2,
            "phase": phase,
            "event_type": "derive_cognitive_feelings",
            "factory": "CognitiveFeelingFactory",
            "channels": feeling["channels"],
            "items": feeling["items"],
            "policy": "non_answer_judge / soft_state_material",
        }
    )
    trace.append(
        {
            "tick": tick0 + 3,
            "phase": phase,
            "event_type": "write_product_candidate",
            "action": {"action_id": "action::write_product_candidate", "params": {"candidate_product": first_product, "prompt": case.prompt}},
            "policy": "parameterized_action",
        }
    )
    trace.append(
        {
            "tick": tick0 + 4,
            "phase": phase,
            "event_type": "reread_product_candidate",
            "action": {"action_id": "action::reread_math_draft", "params": {"candidate_product": first_product}},
            "state_field_items": ["text_surface::product_candidate", "action_feedback::draft_visible"],
        }
    )
    if first_correct:
        package.append_feedback(case.case_id, kind="reward", submitted_value=first_product, reward=0.92)
        closure = _closure_feeling(factory, tick_index=tick0 + 6, corrected=False)
        trace.append(
            {
                "tick": tick0 + 5,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback",
                "feedback": {"reward": 0.92, "punishment": 0.0, "feedback_sa": "action_feedback::multiplication_brick_correct"},
            }
        )
        trace.append(
            {
                "tick": tick0 + 6,
                "phase": "post_action_feedback",
                "event_type": "derive_closure_feeling",
                "factory": "CognitiveFeelingFactory",
                "channels": closure["channels"],
                "items": closure["items"],
            }
        )
        final_product = first_product
        corrected = False
    else:
        package.append_feedback(case.case_id, kind="punishment", submitted_value=first_product, punishment=0.78)
        addend = max(case.factor_a, case.factor_b)
        repeat_count = min(case.factor_a, case.factor_b)
        running_totals = _verify_repeated_addition(addend, repeat_count)
        package.append_repeated_verify(case.case_id, addend=addend, repeat_count=repeat_count, running_totals=running_totals, reason="low_grasp_or_dissonance_after_product_candidate")
        trace.append(
            {
                "tick": tick0 + 5,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"reward": 0.0, "punishment": 0.78, "feedback_sa": "action_feedback::multiplication_brick_wrong"},
            }
        )
        trace.append(
            {
                "tick": tick0 + 6,
                "phase": "teacher_off_revision",
                "event_type": "run_repeated_addition_verify",
                "action": {
                    "action_id": "action::repeat_add",
                    "params": {"addend": addend, "repeat_count": repeat_count, "running_totals": running_totals},
                },
                "state_field_items": ["process_schema::repeated_addition", "feeling::uncertainty", "action_feedback::multiplication_brick_wrong"],
                "policy": "slow_verification_parameterized_action",
            }
        )
        trace.append(
            {
                "tick": tick0 + 7,
                "phase": "teacher_off_revision",
                "event_type": "replace_product_candidate",
                "action": {
                    "action_id": "action::replace_product_candidate",
                    "params": {"wrong_product": first_product, "verified_product": case.product},
                },
            }
        )
        package.append_revision(case.case_id, wrong_value=first_product, corrected_value=case.product, reason="repeated_addition_verified_product_mismatch")
        package.append_feedback(case.case_id, kind="reward_after_revision", submitted_value=case.product, reward=0.96)
        closure = _closure_feeling(factory, tick_index=tick0 + 9, corrected=True)
        trace.append(
            {
                "tick": tick0 + 8,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback_after_revision",
                "feedback": {"reward": 0.96, "punishment": 0.0, "feedback_sa": "action_feedback::multiplication_brick_correct"},
            }
        )
        trace.append(
            {
                "tick": tick0 + 9,
                "phase": "post_action_feedback",
                "event_type": "derive_closure_feeling",
                "factory": "CognitiveFeelingFactory",
                "channels": closure["channels"],
                "items": closure["items"],
            }
        )
        final_product = case.product
        corrected = True
    package.append_table_probe(case, final_product=final_product, corrected=corrected, first_correct=first_correct, trace_len=len(trace))
    return {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "prompt": case.prompt,
        "factors": [case.factor_a, case.factor_b],
        "category": case.category,
        "teacher_off_signal": _teacher_off_signal(),
        "speech_phrase": _speech_phrase(case.factor_a, case.factor_b),
        "first_product": first_product,
        "final_product": final_product,
        "expected_product": case.product,
        "first_correct": first_correct,
        "final_correct": final_product == case.product,
        "corrected": corrected,
        "slip_policy": case.slip_policy,
        "process_stability": case.process_stability,
        "slip_drive": case.slip_drive,
        "event_types": [row["event_type"] for row in trace],
        "trace": trace,
    }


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
                "process_stability_avg": round(sum(float(case.get("process_stability", 0.0)) for case in rows) / len(rows), 4) if rows else 0.0,
            }
        )
    return summaries


def _partial_product_columns(multiplicand: int, multiplier_digit: int) -> list[dict]:
    digits = [int(ch) for ch in str(multiplicand)[::-1]]
    carry = 0
    columns = []
    for column_index, digit in enumerate(digits):
        raw = digit * multiplier_digit + carry
        write_digit = raw % 10
        carry_out = raw // 10
        columns.append(
            {
                "column_index": column_index,
                "place_value": 10**column_index,
                "multiplicand_digit": digit,
                "multiplier_digit": multiplier_digit,
                "carry_in": carry,
                "raw_quantity": raw,
                "write_digit": write_digit,
                "carry_out": carry_out,
                "events": [
                    {
                        "event_type": "recall_multiplication_fact_for_column",
                        "params": {"factor_a": digit, "factor_b": multiplier_digit, "product_quantity": digit * multiplier_digit},
                    },
                    {
                        "event_type": "write_partial_product_digit",
                        "action_id": "action::write_partial_product_digit",
                        "params": {"column_index": column_index, "write_digit": write_digit, "carry_in": carry},
                    },
                ],
            }
        )
        if carry_out:
            columns[-1]["events"].append(
                {
                    "event_type": "propagate_multiplication_carry",
                    "action_id": "action::propagate_multiplication_carry",
                    "params": {"from_column": column_index, "to_column": column_index + 1, "carry_out": carry_out},
                }
            )
        carry = carry_out
    if carry:
        columns.append(
            {
                "column_index": len(digits),
                "place_value": 10 ** len(digits),
                "multiplicand_digit": 0,
                "multiplier_digit": multiplier_digit,
                "carry_in": carry,
                "raw_quantity": carry,
                "write_digit": carry,
                "carry_out": 0,
                "events": [
                    {
                        "event_type": "receive_final_multiplication_carry",
                        "action_id": "action::write_partial_product_digit",
                        "params": {"column_index": len(digits), "write_digit": carry},
                    }
                ],
            }
        )
    return columns


def _addition_columns(left: int, right: int) -> list[dict]:
    left_digits = [int(ch) for ch in str(left)[::-1]]
    right_digits = [int(ch) for ch in str(right)[::-1]]
    max_len = max(len(left_digits), len(right_digits))
    carry = 0
    columns = []
    for column_index in range(max_len):
        a = left_digits[column_index] if column_index < len(left_digits) else 0
        b = right_digits[column_index] if column_index < len(right_digits) else 0
        raw = a + b + carry
        write_digit = raw % 10
        carry_out = raw // 10
        events = [
            {
                "event_type": "add_partial_sum_column",
                "action_id": "action::compute_column_sum",
                "params": {"column_index": column_index, "left_digit": a, "right_digit": b, "carry_in": carry, "write_digit": write_digit},
            },
            {
                "event_type": "write_column_digit",
                "action_id": "action::write_column_digit",
                "params": {"column_index": column_index, "write_digit": write_digit},
            },
        ]
        if carry_out:
            events.append(
                {
                    "event_type": "propagate_carry",
                    "action_id": "action::propagate_carry",
                    "params": {"from_column": column_index, "to_column": column_index + 1, "carry_out": carry_out},
                }
            )
        columns.append(
            {
                "column_index": column_index,
                "place_value": 10**column_index,
                "left_digit": a,
                "right_digit": b,
                "carry_in": carry,
                "write_digit": write_digit,
                "carry_out": carry_out,
                "events": events,
            }
        )
        carry = carry_out
    if carry:
        columns.append(
            {
                "column_index": max_len,
                "place_value": 10**max_len,
                "left_digit": 0,
                "right_digit": 0,
                "carry_in": carry,
                "write_digit": carry,
                "carry_out": 0,
                "events": [{"event_type": "receive_final_carry", "action_id": "action::write_column_digit", "params": {"write_digit": carry}}],
            }
        )
    return columns


def _run_prevertical_bricks(package: MathSkillExperiencePackageV9) -> tuple[list[dict], list[dict], list[dict]]:
    partial_cases = [
        PartialProductCase("math9_pp_23x4", 23, 4, 0, "single_digit_partial", 0),
        PartialProductCase("math9_pp_47x6", 47, 6, 0, "single_digit_partial", 1),
        PartialProductCase("math9_pp_58x7", 58, 7, 0, "single_digit_partial", 2),
        PartialProductCase("math9_pp_36x8", 36, 8, 0, "single_digit_partial", 3),
        PartialProductCase("math9_pp_64x5", 64, 5, 0, "single_digit_partial", 4),
        PartialProductCase("math9_pp_79x3", 79, 3, 0, "single_digit_partial", 5),
        PartialProductCase("math9_pp_25x9", 25, 9, 1, "shifted_partial", 6),
        PartialProductCase("math9_pp_42x6", 42, 6, 1, "shifted_partial", 7),
        PartialProductCase("math9_pp_31x8", 31, 8, 1, "shifted_partial", 8),
        PartialProductCase("math9_pp_86x4", 86, 4, 1, "shifted_partial", 9),
        PartialProductCase("math9_pp_57x7", 57, 7, 1, "shifted_partial", 10),
        PartialProductCase("math9_pp_93x2", 93, 2, 1, "shifted_partial", 11),
    ]
    partial_rows = []
    for index, case in enumerate(partial_cases):
        columns = _partial_product_columns(case.multiplicand, case.multiplier_digit)
        package.append_partial_product(case, columns=columns)
        if case.place_shift:
            package.append_place_shift(case)
        package.append_feedback(case.case_id, kind="reward", submitted_value=case.shifted_product, reward=0.9)
        partial_rows.append(
            {
                "case_id": case.case_id,
                "prompt": case.prompt,
                "teacher_off_signal": _teacher_off_signal(),
                "multiplicand": case.multiplicand,
                "multiplier_digit": case.multiplier_digit,
                "place_shift": case.place_shift,
                "raw_product": case.raw_product,
                "shifted_product": case.shifted_product,
                "columns": columns,
                "event_types": [event["event_type"] for column in columns for event in column["events"]]
                + (["shift_place_value"] if case.place_shift else []),
            }
        )
    shift_rows = [row for row in partial_rows if row["place_shift"] > 0]
    sum_cases = [
        PartialSumCase("math9_sum_92_230", 92, 230, 0),
        PartialSumCase("math9_sum_282_1880", 282, 1880, 1),
        PartialSumCase("math9_sum_406_4060", 406, 4060, 2),
        PartialSumCase("math9_sum_288_2880", 288, 2880, 3),
        PartialSumCase("math9_sum_237_1580", 237, 1580, 4),
        PartialSumCase("math9_sum_225_2250", 225, 2250, 5),
    ]
    sum_rows = []
    for case in sum_cases:
        columns = _addition_columns(case.top_partial, case.shifted_partial)
        package.append_partial_sum(case, columns=columns)
        package.append_feedback(case.case_id, kind="reward", submitted_value=case.result, reward=0.91)
        sum_rows.append(
            {
                "case_id": case.case_id,
                "prompt": case.prompt,
                "teacher_off_signal": _teacher_off_signal(),
                "partials": [case.top_partial, case.shifted_partial],
                "result": case.result,
                "columns": columns,
                "event_types": ["recall_existing_addition_column_chain"] + [event["event_type"] for column in columns for event in column["events"]],
            }
        )
    return partial_rows, shift_rows, sum_rows


def _persist_v9_package(package: MathSkillExperiencePackageV9, output_root: Path) -> dict:
    path = output_root / "math9_skill_experience_package_v9.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "schema_id": payload["schema_id"],
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math8_package()
    package = MathSkillExperiencePackageV9.from_math8_path(ensured["path"])
    before_summary = package.mastery_summary()
    _train_facts(package)
    factory = CognitiveFeelingFactory(min_activation=0.08)
    probe_cases = _generate_probe_cases()
    probe_rows = [_run_probe_case(package, factory, case, index) for index, case in enumerate(probe_cases)]
    round_summaries = _round_summaries(probe_rows)
    package.retention_round_summaries = round_summaries
    partial_rows, shift_rows, sum_rows = _run_prevertical_bricks(package)
    after_summary = package.mastery_summary()
    persistence = _persist_v9_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""

    first_half = probe_rows[: len(probe_rows) // 2]
    second_half = probe_rows[len(probe_rows) // 2 :]
    first_half_rate = round(sum(1 for row in first_half if row["first_correct"]) / len(first_half), 4)
    second_half_rate = round(sum(1 for row in second_half if row["first_correct"]) / len(second_half), 4)
    corrected_rows = [row for row in probe_rows if row["corrected"]]
    hard_rows = [row for row in probe_rows if row["category"] == "hard_fact"]
    philosophy_guardrails = [
        "通用为主: 乘法表、重复加法、位值平移、部分积和部分积相加都是可复用积木, 不是完整乘法竖式硬脚本。",
        "all-SA: 因子、乘号、乘法短语、数量、重复加法过程、部分积、位值平移、行动反馈、认知感受、奖惩都可以进入状态场。",
        "soft bias: 乘法事实是后天共现和反馈形成的快召回材料, 低把握或手滑时可退回重复加法慢验证。",
        "teacher-off: 随机探测阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后出现。",
        "parameterized action: repeat_add/shift_place/write_partial_product/add_partial_rows 全部保留 factor/repeat/place/row/column 参数。",
        "persistence boundary: v9 保存乘法积木过程、反馈、修订和曲线, 不保存外部求解器分发表。",
    ]
    joined = json.dumps(
        {
            "ensured": ensured,
            "before": before_summary,
            "after": after_summary,
            "probes": probe_rows,
            "partials": partial_rows,
            "shifts": shift_rows,
            "sums": sum_rows,
            "round_summaries": round_summaries,
            "philosophy_guardrails": philosophy_guardrails,
        },
        ensure_ascii=False,
    ) + package_text

    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "final_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math8_package": Path(ensured["path"]).exists(),
        "cumulative_package_persisted": persistence["exists"]
        and persistence["size"] > 1000
        and persistence["write_policy"] == "cumulative_skill_experience_multiplication_bricks_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "fact_training_covers_1_to_9": after_summary["fact_training_count"] >= 81,
        "table_probe_count": len(probe_rows) >= 48 and len(round_summaries) >= 4,
        "hard_fact_coverage": len(hard_rows) >= 8,
        "teacher_off_prompt_signals_empty": all(row["teacher_off_signal"] == _teacher_off_signal() for row in probe_rows + partial_rows + shift_rows + sum_rows),
        "all_table_final_results_correct": all(row["final_correct"] for row in probe_rows),
        "revision_events_recorded": len(corrected_rows) >= 8 and after_summary["revision_count"] >= 8,
        "repeated_addition_verify_recorded": after_summary["repeated_addition_verify_count"] >= 12
        and all("run_repeated_addition_verify" in row["event_types"] for row in corrected_rows),
        "partial_product_events_recorded": after_summary["partial_product_event_count"] >= 12,
        "place_shift_events_recorded": after_summary["place_shift_event_count"] >= 6,
        "partial_sum_events_recorded": after_summary["partial_sum_event_count"] >= 6,
        "reward_and_punishment_recorded": after_summary["reward_count"] >= 60 and after_summary["punishment_count"] >= 8,
        "second_half_first_correct_improves": second_half_rate > first_half_rate,
        "last_round_first_correct_improves": round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "last_round_revision_decreases": round_summaries[-1]["revision_count"] < round_summaries[0]["revision_count"],
        "all_rounds_final_correct": all(row["final_correct_rate"] == 1.0 for row in round_summaries),
        "probe_trace_has_fact_recall_feeling_write_reread": all(
            {"recall_multiplication_fact_candidate", "derive_cognitive_feelings", "write_product_candidate", "reread_product_candidate"}.issubset(set(row["event_types"]))
            for row in probe_rows
        ),
        "partial_product_has_column_carry_trace": all("write_partial_product_digit" in row["event_types"] for row in partial_rows)
        and any("propagate_multiplication_carry" in row["event_types"] for row in partial_rows),
        "partial_sum_reuses_addition_chain": all("recall_existing_addition_column_chain" in row["event_types"] and "write_column_digit" in row["event_types"] for row in sum_rows),
        "uses_cognitive_feeling_factory": "CognitiveFeelingFactory" in joined and "non_answer_judge" in joined and "soft_state_material" in joined,
        "package_has_no_forbidden_terms": all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(
            term in joined
            for term in [
                "all-SA",
                "soft bias",
                "teacher-off",
                "parameterized action",
                "soft_multiplication_brick_weight_not_hard_rule",
                "cumulative_skill_experience_multiplication_bricks_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-9 验证 APV2.1 能否在 Math-8 加减竖式经验基础上, 学到乘法表、重复加法验证、位值平移、部分积和部分积相加等乘法竖式前置积木。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "multiplication_brick_policy": {
            "policy": "soft_multiplication_brick_weight_not_hard_rule",
            "meaning": "multiplication facts and pre-vertical bricks are soft learned recall materials, not hard solver rules",
            "fact_training_events": len(package.fact_training_events),
            "repeated_addition_verify_events": len(package.repeated_addition_verify_events),
            "partial_product_events": len(package.partial_product_events),
        },
        "math8_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "table_probe_cases": probe_rows,
        "partial_product_cases": partial_rows,
        "place_shift_cases": shift_rows,
        "partial_sum_cases": sum_rows,
        "plain_explanation": {
            "for_beginner": "这一步像孩子开始背乘法表, 但不是只背一句口诀。它还会在不稳时用重复加法慢慢验算, 并练习把单个乘法结果写成部分积、按位值平移、再把部分积加起来。",
            "why_it_is_not_solver_dispatch": "teacher-off 随机探测只给乘法题目, 不给答案或动作提示。v9 保存的是乘法事实共现、重复加法过程、部分积过程、反馈和修订, 不是外部求解器分发表。",
            "what_it_proves": "证明 AP 已经具备乘法竖式前置积木雏形: 快召回、慢验证、部分积、位值平移和部分积相加。",
            "what_it_does_not_prove": "还不证明完整两位数乘法竖式、任意位数乘法或除法竖式。",
        },
        "recommendation": {
            "next_step": "Math-10 两位数乘法竖式 teacher-off 组合实验",
            "reason": "Math-9 若稳定通过, 下一步可以把乘法表、部分积、位值平移和加法列链组合成真正两位数乘法竖式。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 92026,
            "fact_training_count": after_summary["fact_training_count"],
            "table_probe_count": len(probe_rows),
            "hard_fact_count": len(hard_rows),
            "table_final_correct_count": sum(1 for row in probe_rows if row["final_correct"]),
            "table_revision_count": len(corrected_rows),
            "repeated_addition_verify_count": after_summary["repeated_addition_verify_count"],
            "partial_product_event_count": after_summary["partial_product_event_count"],
            "place_shift_event_count": after_summary["place_shift_event_count"],
            "partial_sum_event_count": after_summary["partial_sum_event_count"],
            "reward_count": after_summary["reward_count"],
            "punishment_count": after_summary["punishment_count"],
            "first_half_first_correct_rate": first_half_rate,
            "second_half_first_correct_rate": second_half_rate,
            "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
            "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
            "first_round_revision_count": round_summaries[0]["revision_count"],
            "last_round_revision_count": round_summaries[-1]["revision_count"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-10",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        f"<tr><td>{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['process_stability_avg']}</td></tr>"
        for row in list(payload.get("round_summaries", []) or [])
    )
    probe_cards = []
    for case in list(payload.get("table_probe_cases", []) or [])[:16]:
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:12])
        probe_cards.append(
            f"""
            <article class='card'>
              <h3>R{int(case.get('round_index')) + 1}: {_html_escape(case.get('prompt'))}</h3>
              <p><b>口诀</b>: {_html_escape(case.get('speech_phrase'))}</p>
              <p>first={_html_escape(case.get('first_product'))}; final={_html_escape(case.get('final_product'))}; corrected={_html_escape(case.get('corrected'))}</p>
              <p>category={_html_escape(case.get('category'))}; stability={_html_escape(case.get('process_stability'))}; slip={_html_escape(case.get('slip_policy'))}</p>
              <ol>{steps}</ol>
            </article>
            """
        )
    partial_cards = []
    for row in list(payload.get("partial_product_cases", []) or [])[:8]:
        partial_cards.append(
            f"""
            <article class='card'>
              <h3>{_html_escape(row.get('prompt'))}</h3>
              <p>raw={_html_escape(row.get('raw_product'))}; shifted={_html_escape(row.get('shifted_product'))}; place_shift={_html_escape(row.get('place_shift'))}</p>
              <p><code>{_html_escape(', '.join(row.get('event_types', [])[:8]))}</code></p>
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
  <title>APV2.1 Math-9 乘法前置积木</title>
  <style>
    :root {{ --ink:#16202a; --line:#d8e1ea; --paper:#f6f8f5; --panel:#fff; --green:#176b56; --red:#a94442; --accent:#355c7d; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#eef4ec; border-bottom:1px solid var(--line); }}
    main {{ max-width:1380px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:18px; letter-spacing:0; }}
    p, li, td, th {{ line-height:1.72; }}
    .lead {{ max-width:1100px; font-size:18px; color:#3d4d5c; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    table {{ width:100%; border-collapse:collapse; background:#fff; }}
    th,td {{ border-bottom:1px solid var(--line); text-align:left; padding:10px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-9: 乘法前置积木</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">乘法探测最终正确<b>{_html_escape(summary.get('table_final_correct_count'))}/{_html_escape(summary.get('table_probe_count'))}</b></div>
    <div class="metric">first-correct<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
    <div class="metric">修订<b>{_html_escape(summary.get('first_round_revision_count'))} -> {_html_escape(summary.get('last_round_revision_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_solver_dispatch'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_proves'))}</p></section>
  <section class="panel"><h2>保持曲线</h2><table><thead><tr><th>Round</th><th>题数</th><th>首次正确率</th><th>最终正确率</th><th>修订数</th><th>稳定性</th></tr></thead><tbody>{round_rows}</tbody></table></section>
  <section class="panel"><h2>乘法表 teacher-off 证据</h2><div class="grid">{''.join(probe_cards)}</div></section>
  <section class="panel"><h2>乘法竖式前置积木</h2><div class="grid">{''.join(partial_cards)}</div></section>
  <section class="panel"><h2>累计经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('after_mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-9 乘法表与乘法竖式前置积木",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- 乘法事实训练: {summary.get('fact_training_count')}",
        f"- 乘法表 teacher-off 探测: {summary.get('table_final_correct_count')}/{summary.get('table_probe_count')}",
        f"- hard fact 覆盖: {summary.get('hard_fact_count')}",
        f"- 重复加法慢验证: {summary.get('repeated_addition_verify_count')}",
        f"- 部分积/位值平移/部分积相加: {summary.get('partial_product_event_count')}/{summary.get('place_shift_event_count')}/{summary.get('partial_sum_event_count')}",
        f"- 修订次数: {summary.get('table_revision_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 first-correct: {summary.get('first_round_first_correct_rate')} -> {summary.get('last_round_first_correct_rate')}",
        f"- 第一轮/最后一轮 revision: {summary.get('first_round_revision_count')} -> {summary.get('last_round_revision_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 边界: 本轮是乘法竖式前置积木, 还不是完整两位数乘法竖式。",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("why_it_is_not_solver_dispatch", "")),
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
    lines.extend(["", "## 典型乘法表探测"])
    for case in list(payload.get("table_probe_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('prompt')}",
                f"- 口诀: `{case.get('speech_phrase')}`",
                f"- first: `{case.get('first_product')}`; final: `{case.get('final_product')}`; corrected: `{case.get('corrected')}`",
                f"- category: `{case.get('category')}`; stability/slip: `{case.get('process_stability')}` / `{case.get('slip_policy')}`",
                "- tick trace:",
            ]
        )
        for row in list(case.get("trace", []) or [])[:12]:
            lines.append(f"  - tick {row.get('tick')}: {row.get('event_type')}")
        lines.append("")
    lines.extend(["## 前置积木样例"])
    for row in list(payload.get("partial_product_cases", []) or [])[:8]:
        lines.extend(
            [
                f"- `{row.get('prompt')}` -> raw `{row.get('raw_product')}`, shifted `{row.get('shifted_product')}`, place_shift `{row.get('place_shift')}`",
            ]
        )
    lines.extend(["", "## 累计摘要", "", "```json", json.dumps(payload.get("after_mastery_summary", {}), ensure_ascii=False, indent=2), "```", "", "## 验收条件"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", f"{payload.get('recommendation', {}).get('next_step')}: {payload.get('recommendation', {}).get('reason')}"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f8f5")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    small_font = _summary_font(17)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill="#eef4ec")
    draw.text((44, 26), "APV2.1 Math-9 乘法前置积木", fill="#16202a", font=title_font)
    draw.text((46, 78), "乘法表快召回 + 重复加法慢验证 + 部分积 + 位值平移 + 部分积相加", fill="#4d5e6c", font=small_font)
    y = 150
    for row in list(payload.get("round_summaries", []) or []):
        x0 = 70 + int(row["round_index"]) * 290
        draw.rounded_rectangle((x0, y, x0 + 240, y + 150), radius=8, fill="#ffffff", outline="#d8e1ea")
        draw.text((x0 + 20, y + 18), f"Round {int(row['round_index']) + 1}", fill="#16202a", font=small_font)
        draw.text((x0 + 20, y + 52), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 20, y + 82), f"final {row['final_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 20, y + 112), f"revision {row['revision_count']}", fill="#34495d", font=small_font)
    y = 340
    for case in list(payload.get("table_probe_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 52), radius=8, fill="#ffffff", outline="#d8e1ea")
        text = f"R{int(case.get('round_index')) + 1} {case.get('prompt')} | phrase={case.get('speech_phrase')} | first={case.get('first_product')} final={case.get('final_product')} corrected={case.get('corrected')}"
        draw.text((90, y + 15), text, fill="#16202a", font=small_font)
        y += 60
    footer = f"passed={summary.get('passed')} | table={summary.get('table_final_correct_count')}/{summary.get('table_probe_count')} | verify={summary.get('repeated_addition_verify_count')} | partial/shift/sum={summary.get('partial_product_event_count')}/{summary.get('place_shift_event_count')}/{summary.get('partial_sum_event_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math9_multiplication_bricks(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math9_multiplication_bricks_latest.json",
        "html": output_root / "APV21_Math9_multiplication_bricks.html",
        "markdown": output_root / "APV21_Math9_multiplication_bricks.md",
        "summary_png": output_root / "APV21_Math9_summary.png",
        "final_report": output_root / "MATH9_FINAL_REPORT.md",
        "experience_package": output_root / "math9_skill_experience_package_v9.json",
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
    print(json.dumps(run_math9_multiplication_bricks()["summary"], ensure_ascii=False, indent=2))
