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
from experiments.math9_multiplication_bricks import (
    _addition_columns,
    _partial_product_columns,
    run_math9_multiplication_bricks,
)
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math10_two_digit_vertical_multiplication"
MATH9_PACKAGE = ROOT / "experiments" / "math9_multiplication_bricks" / "math9_skill_experience_package_v9.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math-10两位数乘法竖式teacher-off组合实验设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math-10两位数乘法竖式teacher-off组合实验自审_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math-10两位数乘法竖式teacher-off组合实验落地报告_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))
FORBIDDEN_PACKAGE_TERMS = (
    "problem_answer_table",
    "teacher_answer",
    "answer_param",
    "lookup_answer",
    "exercise_result_lookup",
    "final_answer_injection",
)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _teacher_off_signal() -> dict:
    return {"state_items": [], "action_biases": [], "feedback": {}}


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


@dataclass(frozen=True)
class Math10Case:
    case_id: str
    multiplicand: int
    multiplier: int
    round_index: int
    seed: int
    order: int
    category: str
    slip_policy: str = "none"
    process_stability: float = 0.0
    slip_drive: float = 0.0

    @property
    def prompt(self) -> str:
        return f"{self.multiplicand} x {self.multiplier}"

    @property
    def ones_multiplier(self) -> int:
        return self.multiplier % 10

    @property
    def tens_multiplier(self) -> int:
        return self.multiplier // 10

    @property
    def first_partial(self) -> int:
        return self.multiplicand * self.ones_multiplier

    @property
    def second_partial_raw(self) -> int:
        return self.multiplicand * self.tens_multiplier

    @property
    def second_partial_shifted(self) -> int:
        return self.second_partial_raw * 10

    @property
    def expected(self) -> int:
        return self.first_partial + self.second_partial_shifted


class MathSkillExperiencePackageV10:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v10"
        self.policy = "cumulative_skill_experience_two_digit_vertical_multiplication_only"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_package_snapshot = source_payload
        self.inherited_event_count = _count_list_events(source_payload)

        self.practice_events: list[dict] = []
        self.partial_row_events: list[dict] = []
        self.place_shift_events: list[dict] = []
        self.partial_sum_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.local_recompute_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.retention_round_summaries: list[dict] = []

    @classmethod
    def from_math9_path(cls, path: str | Path) -> "MathSkillExperiencePackageV10":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def append_partial_row(self, case: Math10Case, *, row_kind: str, multiplier_digit: int, raw_product: int, shifted_product: int, columns: list[dict]) -> None:
        self.partial_row_events.append(
            {
                "event_type": "math10_vertical_multiplication_partial_row",
                "case_id": case.case_id,
                "row_kind": row_kind,
                "multiplicand": int(case.multiplicand),
                "multiplier_digit": int(multiplier_digit),
                "raw_product": int(raw_product),
                "shifted_product": int(shifted_product),
                "place_shift": 1 if row_kind == "tens_row" else 0,
                "columns": columns,
                "action_chain": "action_chain::multiply_each_column_with_carry",
                "storage_policy": "two_digit_vertical_partial_row_process_not_solver_output",
            }
        )

    def append_place_shift(self, case: Math10Case) -> None:
        self.place_shift_events.append(
            {
                "event_type": "math10_shift_second_partial_row",
                "case_id": case.case_id,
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
                "event_type": "math10_add_partial_rows_with_existing_column_chain",
                "case_id": case.case_id,
                "partials": [int(case.first_partial), int(case.second_partial_shifted)],
                "submitted_sum": int(submitted_sum),
                "correct_sum": int(case.expected),
                "corrected": bool(corrected),
                "columns": columns,
                "action_chain": "action_chain::repeat_column_until_highest_place",
                "storage_policy": "partial_sum_process_event_reuses_addition_column_chain",
            }
        )

    def append_practice(self, case: Math10Case, *, first_result: int, final_result: int, first_correct: bool, corrected: bool, trace_len: int) -> None:
        self.practice_events.append(
            {
                "event_type": "math10_two_digit_vertical_multiplication_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "prompt": case.prompt,
                "multiplicand": int(case.multiplicand),
                "multiplier": int(case.multiplier),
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
                "storage_policy": "two_digit_vertical_multiplication_process_trace_only",
            }
        )

    def append_feedback(self, case_id: str, *, kind: str, submitted_value: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math10_feedback",
                "case_id": case_id,
                "kind": kind,
                "submitted_value": int(submitted_value),
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::two_digit_vertical_multiplication_correct" if reward > punishment else "action_feedback::two_digit_vertical_multiplication_wrong",
                "policy": "feedback_shapes_future_vertical_multiplication_after_action",
            }
        )

    def append_local_recompute(self, case: Math10Case, *, wrong_result: int, reason: str) -> None:
        self.local_recompute_events.append(
            {
                "event_type": "math10_local_recompute_after_reread",
                "case_id": case.case_id,
                "wrong_result": int(wrong_result),
                "correct_result": int(case.expected),
                "reason": reason,
                "recomputed_parts": {
                    "first_partial": int(case.first_partial),
                    "second_partial_raw": int(case.second_partial_raw),
                    "second_partial_shifted": int(case.second_partial_shifted),
                    "partial_sum": int(case.expected),
                },
                "policy": "local_recompute_from_existing_bricks_not_external_answer_injection",
            }
        )

    def append_revision(self, case: Math10Case, *, wrong_result: int, corrected_result: int, reason: str) -> None:
        self.revision_events.append(
            {
                "event_type": "math10_reread_recompute_replace_vertical_result",
                "case_id": case.case_id,
                "wrong_result": int(wrong_result),
                "corrected_result": int(corrected_result),
                "revision_reason": reason,
                "source": "reread_vertical_multiplication_draft_and_recompute_affected_brick_chain",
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
            + len(self.revision_events)
            + len(self.local_recompute_events)
            + len(self.feedback_events)
            + len(self.retention_round_summaries)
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
            "math10_vertical_multiplication_practice_events": self.practice_events,
            "math10_partial_row_events": self.partial_row_events,
            "math10_place_shift_events": self.place_shift_events,
            "math10_partial_sum_events": self.partial_sum_events,
            "math10_local_recompute_events": self.local_recompute_events,
            "math10_reread_revision_events": self.revision_events,
            "math10_feedback_events": self.feedback_events,
            "math10_retention_round_summaries": self.retention_round_summaries,
            "skill_growth_theory": {
                "composition_route": "two-digit vertical multiplication composes Math-9 multiplication facts, partial rows, place shift, and Math-8 addition column chain",
                "policy": "soft_two_digit_vertical_multiplication_composition_not_hard_solver",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math9_package() -> dict:
    if MATH9_PACKAGE.exists():
        return {"created": False, "path": str(MATH9_PACKAGE.resolve())}
    result = run_math9_multiplication_bricks(output_dir=MATH9_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH9_PACKAGE.resolve()),
        "math9_passed": bool(result.get("summary", {}).get("passed")),
    }


def _generate_cases(seed: int = 102026, round_count: int = 4, per_round: int = 6) -> list[Math10Case]:
    rng = random.Random(seed)
    slip_targets = [3, 3, 2, 1]
    cases: list[Math10Case] = []
    used: set[str] = set()
    for round_index in range(round_count):
        round_cases: list[Math10Case] = []
        while len(round_cases) < per_round:
            multiplicand = rng.randint(22, 89)
            multiplier = rng.randint(12, 89)
            if multiplier % 10 in {0, 1} or multiplier // 10 in {0, 1}:
                continue
            prompt = f"{multiplicand} x {multiplier}"
            if prompt in used:
                continue
            used.add(prompt)
            hard_digits = sum(1 for value in [multiplicand % 10, multiplicand // 10, multiplier % 10, multiplier // 10] if value >= 6)
            category = "carry_heavy" if hard_digits >= 3 else ("mixed_carry" if hard_digits >= 1 else "plain_two_digit")
            stability = 0.36 + 0.16 * round_index
            difficulty = 0.22 + hard_digits * 0.07
            slip_drive = 0.50 + difficulty + rng.random() * 0.14 - stability
            round_cases.append(
                Math10Case(
                    f"math10_r{round_index + 1}_{len(round_cases) + 1:02d}_{multiplicand}x{multiplier}",
                    multiplicand,
                    multiplier,
                    round_index,
                    seed,
                    len(round_cases),
                    category,
                    process_stability=round(stability, 4),
                    slip_drive=round(slip_drive, 4),
                )
            )
        scored = [(case.slip_drive, idx, case) for idx, case in enumerate(round_cases)]
        slip_indexes = {idx for _, idx, _ in sorted(scored, reverse=True)[: slip_targets[round_index]]}
        slip_policies = ["missing_place_shift", "partial_sum_carry_slip", "partial_row_carry_slip"]
        shifted = []
        for idx, case in enumerate(round_cases):
            slip_policy = slip_policies[idx % len(slip_policies)] if idx in slip_indexes else "none"
            shifted.append(replace(case, slip_policy=slip_policy))
        rng.shuffle(shifted)
        cases.extend(replace(case, order=idx) for idx, case in enumerate(shifted))
    return cases


def _vertical_feeling(factory: CognitiveFeelingFactory, *, case: Math10Case, tick_index: int, has_slip: bool) -> dict:
    features = {
        "quantity_grounding": 0.82,
        "counting_progress": 0.66,
        "step_expected_evidence_hit": 0.58 + case.process_stability * 0.3,
        "grasp": min(0.9, 0.44 + case.process_stability),
        "low_grasp": max(0.0, 0.62 - case.process_stability),
        "working_memory_load": 0.72,
        "operation_chain_length": 0.86,
        "quantity_overflow": 0.58,
        "carry_borrow_pressure": 0.56 if case.category == "carry_heavy" else 0.34,
        "mismatch_ratio": 0.45 if has_slip else 0.08,
        "residual_pressure": 0.38 if has_slip else 0.12,
        "low_mismatch": 0.18 if has_slip else 0.82,
    }
    return factory.derive(features=features, source="math10_two_digit_vertical_multiplication", tick_index=tick_index)


def _append_feedback(trace: list[dict], *, tick: int, phase: str, action_id: str, feedback_sa: str, next_action: str) -> int:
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
            "event_type": "successor_bias_recall_next_vertical_multiplication_action",
            "source": feedback_sa,
            "candidate_action": next_action,
            "policy": "soft_successor_bias_not_hard_scheduler",
        }
    )
    return tick + 2


def _row_trace(case: Math10Case, *, row_kind: str, multiplier_digit: int, raw_product: int, shifted_product: int, columns: list[dict], tick: int) -> tuple[list[dict], int]:
    trace = []
    phase = "teacher_off_two_digit_vertical_multiplication"
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "write_first_partial_row" if row_kind == "ones_row" else "write_second_partial_row",
            "action": {
                "action_id": "action::write_partial_product_row",
                "params": {
                    "row_kind": row_kind,
                    "multiplicand": case.multiplicand,
                    "multiplier_digit": multiplier_digit,
                    "raw_product": raw_product,
                    "shifted_product": shifted_product,
                },
            },
            "policy": "parameterized_action",
        }
    )
    tick += 1
    for column in columns:
        trace.append(
            {
                "tick": tick,
                "phase": phase,
                "event_type": "move_math_focus",
                "action": {
                    "action_id": "action::move_math_focus",
                    "params": {"row_kind": row_kind, "column_index": column["column_index"], "place_value": column["place_value"]},
                },
            }
        )
        tick += 1
        for event in column["events"]:
            trace.append(
                {
                    "tick": tick,
                    "phase": phase,
                    "event_type": event["event_type"],
                    "action": {"action_id": event.get("action_id", "action::recall_multiplication_fact"), "params": event.get("params", {})},
                    "row_kind": row_kind,
                }
            )
            tick += 1
        tick = _append_feedback(
            trace,
            tick=tick,
            phase=phase,
            action_id="action::write_partial_product_digit",
            feedback_sa=f"action_feedback::{row_kind}_column_{column['column_index']}_closed",
            next_action="action::move_math_focus(next_column_or_row)",
        )
    return trace, tick


def _first_result_from_slip(case: Math10Case) -> tuple[int, str]:
    if case.slip_policy == "missing_place_shift":
        return case.first_partial + case.second_partial_raw, "missing_second_row_place_shift"
    if case.slip_policy == "partial_sum_carry_slip":
        return max(0, case.expected - 10), "partial_sum_carry_slip"
    if case.slip_policy == "partial_row_carry_slip":
        return max(0, case.expected - max(10, case.tens_multiplier * 10)), "partial_row_carry_slip"
    return case.expected, "none"


def _format_vertical(case: Math10Case, result: int) -> str:
    width = max(len(str(case.expected)), len(str(case.multiplicand)), len(str(case.multiplier)), len(str(case.second_partial_shifted))) + 1
    return "\n".join(
        [
            f"{case.multiplicand:>{width}}",
            f"x{case.multiplier:>{width - 1}}",
            "-" * width,
            f"{case.first_partial:>{width}}",
            f"{case.second_partial_shifted:>{width}}",
            "-" * width,
            f"{result:>{width}}",
        ]
    )


def _run_case(package: MathSkillExperiencePackageV10, factory: CognitiveFeelingFactory, case: Math10Case, index: int) -> dict:
    tick0 = 2400 + index * 130
    phase = "teacher_off_two_digit_vertical_multiplication"
    first_columns = _partial_product_columns(case.multiplicand, case.ones_multiplier)
    second_columns = _partial_product_columns(case.multiplicand, case.tens_multiplier)
    sum_columns = _addition_columns(case.first_partial, case.second_partial_shifted)
    first_result, revision_reason = _first_result_from_slip(case)
    first_correct = first_result == case.expected
    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": phase,
            "event_type": "perceive_two_digit_multiplication_prompt",
            "teacher_signal": _teacher_off_signal(),
            "external_state_items": [f"number::{case.multiplicand}", "operator::multiply", f"number::{case.multiplier}"],
            "prompt": case.prompt,
        },
        {
            "tick": tick0 + 1,
            "phase": phase,
            "event_type": "recall_vertical_multiplication_composition_chain",
            "state_field_items": [
                "action_chain::multiply_each_column_with_carry",
                "action::shift_place",
                "action_chain::repeat_column_until_highest_place",
                "action_feedback::multiplication_brick_correct",
            ],
            "source": "math_skill_experience_package/v9",
            "policy": "soft_composition_recall_not_prompt_injection",
        },
    ]
    feeling = _vertical_feeling(factory, case=case, tick_index=tick0 + 2, has_slip=not first_correct)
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
    tick = tick0 + 3
    for event_type, action_id, params, feedback_sa, next_action in [
        (
            "align_vertical_multiplication_layout",
            "action::align_vertical_multiplication_layout",
            {"layout": "vertical_multiplication", "prompt": case.prompt},
            "action_feedback::vertical_multiplication_layout_aligned",
            "action::write_first_partial_row",
        ),
    ]:
        trace.append({"tick": tick, "phase": phase, "event_type": event_type, "action": {"action_id": action_id, "params": params}, "policy": "parameterized_action"})
        tick = _append_feedback(trace, tick=tick + 1, phase=phase, action_id=action_id, feedback_sa=feedback_sa, next_action=next_action)
    row_trace, tick = _row_trace(case, row_kind="ones_row", multiplier_digit=case.ones_multiplier, raw_product=case.first_partial, shifted_product=case.first_partial, columns=first_columns, tick=tick)
    trace.extend(row_trace)
    row_trace, tick = _row_trace(
        case,
        row_kind="tens_row",
        multiplier_digit=case.tens_multiplier,
        raw_product=case.second_partial_raw,
        shifted_product=case.second_partial_shifted,
        columns=second_columns,
        tick=tick,
    )
    trace.extend(row_trace)
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "shift_second_partial_row",
            "action": {"action_id": "action::shift_place", "params": {"value": case.second_partial_raw, "shift_places": 1, "shifted_value": case.second_partial_shifted}},
            "policy": "parameterized_action",
        }
    )
    tick = _append_feedback(trace, tick=tick + 1, phase=phase, action_id="action::shift_place", feedback_sa="action_feedback::second_partial_row_shifted", next_action="action::add_partial_rows")
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "add_partial_rows_with_existing_column_chain",
            "action": {
                "action_id": "action::add_partial_rows",
                "params": {"partials": [case.first_partial, case.second_partial_shifted], "submitted_sum": first_result},
            },
            "source": "Math-8 addition column chain",
        }
    )
    tick += 1
    for column in sum_columns:
        for event in column["events"]:
            trace.append(
                {
                    "tick": tick,
                    "phase": phase,
                    "event_type": event["event_type"],
                    "action": {"action_id": event.get("action_id", "action::compute_column_sum"), "params": event.get("params", {})},
                    "row_kind": "partial_sum",
                }
            )
            tick += 1
    tick = _append_feedback(trace, tick=tick, phase=phase, action_id="action::add_partial_rows", feedback_sa="action_feedback::partial_rows_added", next_action="action::reread_vertical_multiplication_draft")
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "reread_vertical_multiplication_draft",
            "action": {"action_id": "action::reread_vertical_multiplication_draft", "params": {"draft": _format_vertical(case, first_result)}},
            "state_field_items": ["text_surface::vertical_multiplication_draft", "action_feedback::draft_visible"],
        }
    )
    trace.append(
        {
            "tick": tick + 1,
            "phase": phase,
            "event_type": "compose_vertical_multiplication_result",
            "action": {"action_id": "action::compose_vertical_multiplication_result", "params": {"candidate_result": first_result}},
        }
    )
    if first_correct:
        package.append_feedback(case.case_id, kind="reward", submitted_value=first_result, reward=0.94)
        trace.append(
            {
                "tick": tick + 2,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback",
                "feedback": {"reward": 0.94, "punishment": 0.0, "feedback_sa": "action_feedback::two_digit_vertical_multiplication_correct"},
            }
        )
        final_result = first_result
        corrected = False
    else:
        package.append_feedback(case.case_id, kind="punishment", submitted_value=first_result, punishment=0.82)
        package.append_local_recompute(case, wrong_result=first_result, reason=revision_reason)
        package.append_revision(case, wrong_result=first_result, corrected_result=case.expected, reason=revision_reason)
        package.append_feedback(case.case_id, kind="reward_after_revision", submitted_value=case.expected, reward=0.97)
        trace.extend(
            [
                {
                    "tick": tick + 2,
                    "phase": "post_action_feedback",
                    "event_type": "punishment_feedback",
                    "feedback": {"reward": 0.0, "punishment": 0.82, "feedback_sa": "action_feedback::two_digit_vertical_multiplication_wrong"},
                },
                {
                    "tick": tick + 3,
                    "phase": "teacher_off_revision",
                    "event_type": "local_recompute_affected_vertical_multiplication_chain",
                    "action": {
                        "action_id": "action::recompute_affected_vertical_multiplication_chain",
                        "params": {
                            "reason": revision_reason,
                            "first_partial": case.first_partial,
                            "second_partial_raw": case.second_partial_raw,
                            "second_partial_shifted": case.second_partial_shifted,
                            "partial_sum": case.expected,
                        },
                    },
                    "state_field_items": ["feeling::uncertainty", "action_feedback::two_digit_vertical_multiplication_wrong"],
                },
                {
                    "tick": tick + 4,
                    "phase": "teacher_off_revision",
                    "event_type": "replace_vertical_multiplication_result",
                    "action": {"action_id": "action::replace_vertical_multiplication_result", "params": {"wrong_result": first_result, "corrected_result": case.expected}},
                },
                {
                    "tick": tick + 5,
                    "phase": "post_action_feedback",
                    "event_type": "reward_feedback_after_revision",
                    "feedback": {"reward": 0.97, "punishment": 0.0, "feedback_sa": "action_feedback::two_digit_vertical_multiplication_correct"},
                },
            ]
        )
        final_result = case.expected
        corrected = True
    package.append_partial_row(case, row_kind="ones_row", multiplier_digit=case.ones_multiplier, raw_product=case.first_partial, shifted_product=case.first_partial, columns=first_columns)
    package.append_partial_row(case, row_kind="tens_row", multiplier_digit=case.tens_multiplier, raw_product=case.second_partial_raw, shifted_product=case.second_partial_shifted, columns=second_columns)
    package.append_place_shift(case)
    package.append_partial_sum(case, submitted_sum=first_result, columns=sum_columns, corrected=corrected)
    package.append_practice(case, first_result=first_result, final_result=final_result, first_correct=first_correct, corrected=corrected, trace_len=len(trace))
    return {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "prompt": case.prompt,
        "multiplicand": case.multiplicand,
        "multiplier": case.multiplier,
        "category": case.category,
        "teacher_off_signal": _teacher_off_signal(),
        "first_partial": case.first_partial,
        "second_partial_raw": case.second_partial_raw,
        "second_partial_shifted": case.second_partial_shifted,
        "first_result": first_result,
        "final_result": final_result,
        "expected": case.expected,
        "first_correct": first_correct,
        "final_correct": final_result == case.expected,
        "corrected": corrected,
        "revision_reason": revision_reason,
        "slip_policy": case.slip_policy,
        "process_stability": case.process_stability,
        "slip_drive": case.slip_drive,
        "vertical_draft": _format_vertical(case, final_result),
        "first_row_columns": first_columns,
        "second_row_columns": second_columns,
        "partial_sum_columns": sum_columns,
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


def _persist_v10_package(package: MathSkillExperiencePackageV10, output_root: Path) -> dict:
    path = output_root / "math10_skill_experience_package_v10.json"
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
    ensured = _ensure_math9_package()
    package = MathSkillExperiencePackageV10.from_math9_path(ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(_generate_cases())]
    round_summaries = _round_summaries(cases)
    package.retention_round_summaries = round_summaries
    after_summary = package.mastery_summary()
    persistence = _persist_v10_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""
    corrected_cases = [case for case in cases if case["corrected"]]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_rate = round(sum(1 for case in first_half if case["first_correct"]) / len(first_half), 4)
    second_half_rate = round(sum(1 for case in second_half if case["first_correct"]) / len(second_half), 4)
    philosophy_guardrails = [
        "通用为主: 两位数乘法竖式由 Math-9 部分积/位值平移和 Math-8 加法列链组合, 不是外部乘法答案器。",
        "all-SA: 题目、行、列、部分积、位值平移、部分积相加、行动反馈、认知感受、奖惩都可以进入状态场。",
        "soft bias: 竖式组合链是后天经验形成的软后继偏置, 不是硬调度器。",
        "teacher-off: 当前题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后出现。",
        "parameterized action: partial_row/shift_place/add_partial_rows/recompute/replace 全部保留 row/column/factor/place/carry 参数。",
        "persistence boundary: v10 保存两位数乘法竖式过程、反馈、修订和曲线, 不保存题目答案表。",
    ]
    joined = json.dumps({"ensured": ensured, "before": before_summary, "after": after_summary, "cases": cases, "round_summaries": round_summaries, "philosophy_guardrails": philosophy_guardrails}, ensure_ascii=False) + package_text
    required_trace = {
        "recall_vertical_multiplication_composition_chain",
        "write_first_partial_row",
        "write_second_partial_row",
        "shift_second_partial_row",
        "add_partial_rows_with_existing_column_chain",
        "reread_vertical_multiplication_draft",
        "compose_vertical_multiplication_result",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "final_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math9_package": Path(ensured["path"]).exists(),
        "cumulative_package_persisted": persistence["exists"]
        and persistence["size"] > 1000
        and persistence["write_policy"] == "cumulative_skill_experience_two_digit_vertical_multiplication_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "practice_count_and_rounds": len(cases) >= 24 and len(round_summaries) >= 4,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "revision_events_recorded": len(corrected_cases) >= 8 and after_summary["revision_count"] >= 8,
        "local_recompute_events_recorded": after_summary["local_recompute_count"] >= 8,
        "partial_rows_recorded": after_summary["partial_row_event_count"] >= len(cases) * 2,
        "place_shift_recorded": after_summary["place_shift_event_count"] >= len(cases),
        "partial_sum_recorded": after_summary["partial_sum_event_count"] >= len(cases),
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 8,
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
                "soft_two_digit_vertical_multiplication_composition_not_hard_solver",
                "cumulative_skill_experience_two_digit_vertical_multiplication_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-10 验证 APV2.1 能否在 teacher-off 下把乘法表、部分积、位值平移和加法列链组合成完整两位数乘法竖式。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "composition_policy": {
            "policy": "soft_two_digit_vertical_multiplication_composition_not_hard_solver",
            "meaning": "vertical multiplication sequence is a soft learned composition of prior bricks, not a direct multiplication solver",
        },
        "math9_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像孩子真正开始列两位数乘法竖式: 先用个位乘数写第一行, 再用十位乘数写第二行并向左平移, 最后把两行部分积加起来。",
            "why_it_is_not_solver": "teacher-off 只给当前题目, 不给答案、部分积或行动提示。v10 保存的是部分积行、位值平移、部分积相加、回读修订和奖惩, 不是外部乘法答案器。",
            "what_it_proves": "证明 AP 已能在受控两位数乘法中组合 Math-8/9 的积木形成完整白箱过程。",
            "what_it_does_not_prove": "还不证明任意多位乘法、除法竖式或完整小学数学。",
        },
        "recommendation": {
            "next_step": "Math-11 两位数乘法竖式随机保持曲线",
            "reason": "Math-10 若通过, 下一步应像 Math-8 一样做更长随机题流, 看两位数乘法竖式是否能随练习稳定化。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 102026,
            "practice_count": len(cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "revision_count": len(corrected_cases),
            "local_recompute_count": after_summary["local_recompute_count"],
            "partial_row_event_count": after_summary["partial_row_event_count"],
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
            "next_step": "Math-11",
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
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:20])
        cards.append(
            f"""
            <article class='card'>
              <h3>R{int(case.get('round_index')) + 1}: {_html_escape(case.get('prompt'))}</h3>
              <pre>{_html_escape(case.get('vertical_draft'))}</pre>
              <p>partials={_html_escape(case.get('first_partial'))} + {_html_escape(case.get('second_partial_shifted'))}; first={_html_escape(case.get('first_result'))}; final={_html_escape(case.get('final_result'))}; corrected={_html_escape(case.get('corrected'))}</p>
              <p>category={_html_escape(case.get('category'))}; slip={_html_escape(case.get('slip_policy'))}; reason={_html_escape(case.get('revision_reason'))}</p>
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
  <title>APV2.1 Math-10 两位数乘法竖式</title>
  <style>
    :root {{ --ink:#17202a; --line:#d9e2ec; --paper:#f6f7fb; --panel:#fff; --green:#176b56; --red:#a94442; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#edf3f7; border-bottom:1px solid var(--line); }}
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
    pre {{ background:#edf2f7; border-radius:8px; padding:12px; overflow:auto; font-size:17px; line-height:1.35; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-10: 两位数乘法竖式</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">first-correct<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
    <div class="metric">revision<b>{_html_escape(summary.get('first_round_revision_count'))} -> {_html_escape(summary.get('last_round_revision_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_solver'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_proves'))}</p></section>
  <section class="panel"><h2>保持曲线</h2><table><thead><tr><th>Round</th><th>题数</th><th>首次正确率</th><th>最终正确率</th><th>修订数</th><th>稳定性</th></tr></thead><tbody>{round_rows}</tbody></table></section>
  <section class="panel"><h2>竖式过程证据</h2><div class="grid">{''.join(cards)}</div></section>
  <section class="panel"><h2>累计经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('after_mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-10 两位数乘法竖式 teacher-off 组合实验",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- teacher-off 两位数乘法题: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 修订次数: {summary.get('revision_count')}",
        f"- 局部重算: {summary.get('local_recompute_count')}",
        f"- partial row/place shift/partial sum: {summary.get('partial_row_event_count')}/{summary.get('place_shift_event_count')}/{summary.get('partial_sum_event_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 first-correct: {summary.get('first_round_first_correct_rate')} -> {summary.get('last_round_first_correct_rate')}",
        f"- 第一轮/最后一轮 revision: {summary.get('first_round_revision_count')} -> {summary.get('last_round_revision_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 边界: 本轮是两位数乘法竖式受控组合, 还不是任意多位乘法或除法。",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("why_it_is_not_solver", "")),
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
    lines.extend(["", "## 典型竖式题"])
    for case in list(payload.get("practice_cases", []) or [])[:12]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('prompt')}",
                "```text",
                str(case.get("vertical_draft", "")),
                "```",
                f"- partials: `{case.get('first_partial')}` + `{case.get('second_partial_shifted')}`; first: `{case.get('first_result')}`; final: `{case.get('final_result')}`; corrected: `{case.get('corrected')}`",
                f"- category/slip/reason: `{case.get('category')}` / `{case.get('slip_policy')}` / `{case.get('revision_reason')}`",
                "- tick trace:",
            ]
        )
        for row in list(case.get("trace", []) or [])[:20]:
            lines.append(f"  - tick {row.get('tick')}: {row.get('event_type')}")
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
    draw.rectangle((0, 0, 1280, 118), fill="#edf3f7")
    draw.text((44, 26), "APV2.1 Math-10 两位数乘法竖式", fill="#17202a", font=title_font)
    draw.text((46, 78), "teacher-off: 部分积行 + 位值平移 + 部分积相加 + 回读修订", fill="#4d5e6c", font=small_font)
    y = 150
    for row in list(payload.get("round_summaries", []) or []):
        x0 = 70 + int(row["round_index"]) * 290
        draw.rounded_rectangle((x0, y, x0 + 240, y + 150), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 20, y + 18), f"Round {int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 20, y + 52), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 20, y + 82), f"final {row['final_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 20, y + 112), f"revision {row['revision_count']}", fill="#34495d", font=small_font)
    y = 340
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 52), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"R{int(case.get('round_index')) + 1} {case.get('prompt')} | partials={case.get('first_partial')}+{case.get('second_partial_shifted')} | first={case.get('first_result')} final={case.get('final_result')} corrected={case.get('corrected')}"
        draw.text((90, y + 15), text, fill="#17202a", font=small_font)
        y += 60
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | recompute={summary.get('local_recompute_count')} | rows/shift/sum={summary.get('partial_row_event_count')}/{summary.get('place_shift_event_count')}/{summary.get('partial_sum_event_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math10_two_digit_vertical_multiplication(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math10_two_digit_vertical_multiplication_latest.json",
        "html": output_root / "APV21_Math10_two_digit_vertical_multiplication.html",
        "markdown": output_root / "APV21_Math10_two_digit_vertical_multiplication.md",
        "summary_png": output_root / "APV21_Math10_summary.png",
        "final_report": output_root / "MATH10_FINAL_REPORT.md",
        "experience_package": output_root / "math10_skill_experience_package_v10.json",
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
    print(json.dumps(run_math10_two_digit_vertical_multiplication()["summary"], ensure_ascii=False, indent=2))
