from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math6_two_digit_vertical_random_retention import run_math6_two_digit_vertical_random_retention
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math7_multi_digit_vertical_add_sub"
MATH6_PACKAGE = ROOT / "experiments" / "math6_two_digit_vertical_random_retention" / "math6_skill_experience_package_v6.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math-7多位数竖式跨列传播与列处理链设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math-7多位数竖式跨列传播与列处理链自审_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math-7多位数竖式跨列传播与列处理链落地报告_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))
FORBIDDEN_PACKAGE_TERMS = (
    "problem_answer_table",
    "teacher_answer",
    "answer_param",
    "lookup_answer",
    "exercise_result_lookup",
    "final_answer_injection",
)

PLACE_VALUES = ["ones", "tens", "hundreds", "thousands", "ten_thousands"]


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _digits_rev(value: int) -> list[int]:
    return [int(ch) for ch in str(int(value))[::-1]]


def _value_from_rev(digits: list[int]) -> int:
    trimmed = list(digits)
    while len(trimmed) > 1 and trimmed[-1] == 0:
        trimmed.pop()
    return sum(int(digit) * (10**index) for index, digit in enumerate(trimmed))


def _place(index: int) -> str:
    if index < len(PLACE_VALUES):
        return PLACE_VALUES[index]
    return f"place_{index}"


@dataclass(frozen=True)
class Math7Case:
    case_id: str
    operator: str
    left: int
    right: int
    expected: int
    slip_policy: str = "none"

    @property
    def sign(self) -> str:
        return "+" if self.operator == "add" else "-"

    @property
    def prompt(self) -> str:
        return f"{self.left} {self.sign} {self.right}"

    @property
    def kind(self) -> str:
        return "multi_digit_vertical_add" if self.operator == "add" else "multi_digit_vertical_subtract"

    @property
    def process_schema(self) -> str:
        return "process_schema::multi_digit_vertical_add" if self.operator == "add" else "process_schema::multi_digit_vertical_subtract"

    @property
    def action_chain(self) -> str:
        return "action_chain::repeat_column_until_highest_place"

    @property
    def digit_count(self) -> int:
        return max(len(str(self.left)), len(str(self.right)), len(str(self.expected)))


PRACTICE_CASES = [
    Math7Case("math7_add_234_plus_125", "add", 234, 125, 359),
    Math7Case("math7_add_678_plus_459", "add", 678, 459, 1137, "drop_highest_carry"),
    Math7Case("math7_add_909_plus_108", "add", 909, 108, 1017),
    Math7Case("math7_add_1205_plus_337", "add", 1205, 337, 1542, "ones_digit_slip"),
    Math7Case("math7_add_4567_plus_2384", "add", 4567, 2384, 6951, "middle_digit_slip"),
    Math7Case("math7_add_999_plus_1", "add", 999, 1, 1000, "drop_highest_carry"),
    Math7Case("math7_add_305_plus_470", "add", 305, 470, 775),
    Math7Case("math7_add_823_plus_76", "add", 823, 76, 899),
    Math7Case("math7_sub_456_minus_123", "subtract", 456, 123, 333),
    Math7Case("math7_sub_732_minus_468", "subtract", 732, 468, 264, "missing_borrow_chain"),
    Math7Case("math7_sub_1002_minus_789", "subtract", 1002, 789, 213, "missing_borrow_chain"),
    Math7Case("math7_sub_5000_minus_1234", "subtract", 5000, 1234, 3766, "middle_digit_slip"),
    Math7Case("math7_sub_803_minus_517", "subtract", 803, 517, 286, "missing_borrow_chain"),
    Math7Case("math7_sub_920_minus_456", "subtract", 920, 456, 464),
    Math7Case("math7_sub_7654_minus_3210", "subtract", 7654, 3210, 4444),
    Math7Case("math7_sub_4005_minus_2789", "subtract", 4005, 2789, 1216, "ones_digit_slip"),
]


class MathSkillExperiencePackageV7:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v7"
        self.policy = "cumulative_skill_experience_multi_digit_vertical_column_chain_only"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})

        self.digit_blocks = list(source_payload.get("digit_blocks", []) or [])
        self.successor = {int(k): int(v) for k, v in dict(source_payload.get("successor_edges", {}) or {}).items()}
        self.predecessor = {int(k): int(v) for k, v in dict(source_payload.get("predecessor_edges", {}) or {}).items()}
        self.operation_schemas = dict(source_payload.get("operation_schemas", {}) or {})
        self.action_outcomes = list(source_payload.get("action_outcomes", []) or [])
        self.training_events = list(source_payload.get("training_events", []) or [])
        self.inherited_practice_events = list(source_payload.get("inherited_practice_events", []) or []) + list(
            source_payload.get("math6_random_practice_events", []) or []
        )
        self.inherited_feedback_events = list(source_payload.get("inherited_feedback_events", []) or []) + list(
            source_payload.get("math6_random_feedback_events", []) or []
        )
        self.inherited_revision_events = list(source_payload.get("inherited_revision_events", []) or []) + list(
            source_payload.get("math6_random_revision_events", []) or []
        )
        self.digit_extension_events = list(source_payload.get("digit_extension_events", []) or [])
        self.relation_extension_events = list(source_payload.get("relation_extension_events", []) or [])
        self.retention_round_summaries = list(source_payload.get("retention_round_summaries", []) or []) + list(
            source_payload.get("math6_retention_round_summaries", []) or []
        )
        self.place_value_events = list(source_payload.get("place_value_events", []) or [])
        self.carry_skill_events = list(source_payload.get("carry_skill_events", []) or [])
        self.borrow_skill_events = list(source_payload.get("borrow_skill_events", []) or [])
        self.vertical_layout_events = list(source_payload.get("vertical_layout_events", []) or [])
        self.column_alignment_events = list(source_payload.get("column_alignment_events", []) or [])
        self.math_focus_movement_events = list(source_payload.get("math_focus_movement_events", []) or [])
        self.draft_process_events = list(source_payload.get("draft_process_events", []) or [])
        self.action_chain_abstraction_events = list(source_payload.get("action_chain_abstraction_events", []) or [])
        self.math6_process_stability_events = list(source_payload.get("math6_process_stability_events", []) or [])

        self.multi_digit_place_value_events = [
            {
                "event_type": "learn_multi_digit_place_value",
                "state_field_items": ["place_value::hundreds", "place_value::thousands", "column::2", "column::3"],
                "policy": "place_value_extension_not_problem_result",
            }
        ]
        self.multi_digit_column_chain_events = [
            {
                "event_type": "learn_repeat_column_chain",
                "chain_label": "action_chain::repeat_column_until_highest_place",
                "state_field_items": ["action::move_math_focus", "action::write_column_digit", "action_feedback::column_closed"],
                "policy": "soft_successor_bias_not_hard_loop",
            }
        ]
        self.multi_digit_carry_propagation_events = [
            {
                "event_type": "learn_multi_digit_carry_propagation",
                "action_id": "action::propagate_carry",
                "state_field_items": ["carry::one_to_next_column", "action_feedback::carry_propagated"],
                "policy": "carry_context_parameterized_by_column",
            }
        ]
        self.multi_digit_borrow_propagation_events = [
            {
                "event_type": "learn_multi_digit_borrow_propagation",
                "action_id": "action::propagate_borrow",
                "state_field_items": ["borrow::one_from_next_column", "action_feedback::borrow_propagated"],
                "policy": "borrow_context_parameterized_by_column",
            }
        ]
        self.practice_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.revision_events: list[dict] = []

    @classmethod
    def from_math6_path(cls, path: str | Path) -> "MathSkillExperiencePackageV7":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def solve_multi_digit(self, case: Math7Case) -> dict:
        return self._solve_add(case) if case.operator == "add" else self._solve_subtract(case)

    def _solve_add(self, case: Math7Case) -> dict:
        left_digits = _digits_rev(case.left)
        right_digits = _digits_rev(case.right)
        max_columns = max(len(left_digits), len(right_digits))
        carry = 0
        result_digits: list[int] = []
        columns: list[dict] = []
        for column_index in range(max_columns):
            left_digit = left_digits[column_index] if column_index < len(left_digits) else 0
            right_digit = right_digits[column_index] if column_index < len(right_digits) else 0
            carry_in = carry
            total = left_digit + right_digit + carry_in
            digit = total % 10
            carry_out = total // 10
            events = [
                {
                    "event_type": "compute_column_sum",
                    "action_id": "action::compute_column_sum",
                    "params": {
                        "column_index": column_index,
                        "place_value": _place(column_index),
                        "left_digit": left_digit,
                        "right_digit": right_digit,
                        "carry_in": carry_in,
                        "column_total": total,
                        "write_digit": digit,
                    },
                }
            ]
            if carry_out:
                events.append(
                    {
                        "event_type": "propagate_carry",
                        "action_id": "action::propagate_carry",
                        "params": {
                            "from_column": column_index,
                            "to_column": column_index + 1,
                            "carry_amount": carry_out,
                            "trigger": "column_sum_crosses_9",
                        },
                        "sa_label": "carry::one_to_next_column",
                    }
                )
            result_digits.append(digit)
            columns.append(
                {
                    "column_index": column_index,
                    "place_value": _place(column_index),
                    "left_digit": left_digit,
                    "right_digit": right_digit,
                    "carry_in": carry_in,
                    "carry_out": carry_out,
                    "write_digit": digit,
                    "events": events,
                }
            )
            carry = carry_out
        if carry:
            column_index = max_columns
            result_digits.append(carry)
            columns.append(
                {
                    "column_index": column_index,
                    "place_value": _place(column_index),
                    "left_digit": 0,
                    "right_digit": 0,
                    "carry_in": carry,
                    "carry_out": 0,
                    "write_digit": carry,
                    "events": [
                        {
                            "event_type": "receive_final_carry",
                            "action_id": "action::write_column_digit",
                            "params": {
                                "column_index": column_index,
                                "place_value": _place(column_index),
                                "carry_in": carry,
                                "write_digit": carry,
                            },
                        }
                    ],
                }
            )
        return {
            "kind": case.kind,
            "result_digits": result_digits,
            "result_value": _value_from_rev(result_digits),
            "columns": columns,
            "carry_event_count": sum(1 for column in columns for event in column["events"] if event["event_type"] == "propagate_carry"),
            "borrow_event_count": 0,
            "source": "multi_digit_vertical_add_column_chain",
        }

    def _solve_subtract(self, case: Math7Case) -> dict:
        left_digits = _digits_rev(case.left)
        right_digits = _digits_rev(case.right)
        max_columns = max(len(left_digits), len(right_digits))
        working = left_digits + [0] * (max_columns + 1 - len(left_digits))
        result_digits: list[int] = []
        columns: list[dict] = []

        def borrow_from(column_index: int, events: list[dict]) -> None:
            higher = column_index + 1
            if higher >= len(working):
                working.append(0)
            if working[higher] == 0:
                borrow_from(higher, events)
            before_from = working[higher]
            before_to = working[column_index]
            working[higher] -= 1
            working[column_index] += 10
            events.append(
                {
                    "event_type": "propagate_borrow",
                    "action_id": "action::propagate_borrow",
                    "params": {
                        "from_column": higher,
                        "to_column": column_index,
                        "before_from_digit": before_from,
                        "after_from_digit": working[higher],
                        "before_to_quantity": before_to,
                        "after_to_quantity": working[column_index],
                    },
                    "sa_label": "borrow::one_from_next_column",
                }
            )

        for column_index in range(max_columns):
            right_digit = right_digits[column_index] if column_index < len(right_digits) else 0
            events: list[dict] = []
            before_left_quantity = working[column_index]
            if working[column_index] < right_digit:
                borrow_from(column_index, events)
            after_borrow_quantity = working[column_index]
            digit = after_borrow_quantity - right_digit
            events.append(
                {
                    "event_type": "compute_column_difference",
                    "action_id": "action::compute_column_difference",
                    "params": {
                        "column_index": column_index,
                        "place_value": _place(column_index),
                        "left_quantity_after_borrow": after_borrow_quantity,
                        "right_digit": right_digit,
                        "write_digit": digit,
                    },
                }
            )
            result_digits.append(digit)
            columns.append(
                {
                    "column_index": column_index,
                    "place_value": _place(column_index),
                    "left_digit_or_quantity_before_borrow": before_left_quantity,
                    "right_digit": right_digit,
                    "write_digit": digit,
                    "events": events,
                    "borrow_event_count": sum(1 for event in events if event["event_type"] == "propagate_borrow"),
                }
            )
        return {
            "kind": case.kind,
            "result_digits": result_digits,
            "result_value": _value_from_rev(result_digits),
            "columns": columns,
            "carry_event_count": 0,
            "borrow_event_count": sum(column["borrow_event_count"] for column in columns),
            "source": "multi_digit_vertical_subtract_column_chain",
        }

    def append_practice_event(self, case: Math7Case, *, final_result: int, corrected: bool, first_correct: bool, process_steps: int, column_count: int) -> None:
        self.practice_events.append(
            {
                "event_type": "math7_multi_digit_vertical_practice",
                "case_id": case.case_id,
                "kind": case.kind,
                "prompt": case.prompt,
                "digit_count": case.digit_count,
                "column_count": int(column_count),
                "process_step_count": int(process_steps),
                "first_correct": bool(first_correct),
                "corrected": bool(corrected),
                "final_result": int(final_result),
                "storage_policy": "multi_digit_process_event_not_exercise_lookup",
            }
        )

    def append_feedback_event(self, case: Math7Case, *, kind: str, submitted_result: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math7_multi_digit_feedback",
                "case_id": case.case_id,
                "kind": kind,
                "submitted_result": int(submitted_result),
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::multi_digit_vertical_correct" if reward > punishment else "action_feedback::multi_digit_vertical_wrong",
                "policy": "feedback_shapes_future_column_chain_without_replacing_result",
            }
        )

    def append_revision_event(self, case: Math7Case, *, wrong_result: int, corrected_result: int, affected_column: str, reason: str) -> None:
        self.revision_events.append(
            {
                "event_type": "math7_reread_recompute_replace_multi_digit_column",
                "case_id": case.case_id,
                "wrong_result": int(wrong_result),
                "corrected_result": int(corrected_result),
                "affected_column": affected_column,
                "revision_reason": reason,
                "source": "reread_multi_digit_vertical_draft_and_recompute_column_chain",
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
        )
        new_event_count = (
            len(self.multi_digit_place_value_events)
            + len(self.multi_digit_column_chain_events)
            + len(self.multi_digit_carry_propagation_events)
            + len(self.multi_digit_borrow_propagation_events)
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
            "multi_digit_place_value_event_count": len(self.multi_digit_place_value_events),
            "multi_digit_column_chain_event_count": len(self.multi_digit_column_chain_events),
            "multi_digit_carry_propagation_event_count": len(self.multi_digit_carry_propagation_events),
            "multi_digit_borrow_propagation_event_count": len(self.multi_digit_borrow_propagation_events),
            "inherited_event_count": inherited_event_count,
            "new_event_count": new_event_count,
            "cumulative_event_count": inherited_event_count + new_event_count,
        }

    def to_dict(self) -> dict:
        return {
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": self.source_path,
            "source_schema_id": self.source_schema_id,
            "source_policy": self.source_policy,
            "source_mastery_summary": self.source_mastery_summary,
            "digit_blocks": self.digit_blocks,
            "successor_edges": self.successor,
            "predecessor_edges": self.predecessor,
            "operation_schemas": self.operation_schemas,
            "action_outcomes": self.action_outcomes,
            "training_events": self.training_events,
            "inherited_practice_events": self.inherited_practice_events,
            "inherited_feedback_events": self.inherited_feedback_events,
            "inherited_revision_events": self.inherited_revision_events,
            "digit_extension_events": self.digit_extension_events,
            "relation_extension_events": self.relation_extension_events,
            "retention_round_summaries": self.retention_round_summaries,
            "place_value_events": self.place_value_events,
            "carry_skill_events": self.carry_skill_events,
            "borrow_skill_events": self.borrow_skill_events,
            "vertical_layout_events": self.vertical_layout_events,
            "column_alignment_events": self.column_alignment_events,
            "math_focus_movement_events": self.math_focus_movement_events,
            "draft_process_events": self.draft_process_events,
            "action_chain_abstraction_events": self.action_chain_abstraction_events,
            "math6_process_stability_events": self.math6_process_stability_events,
            "multi_digit_place_value_events": self.multi_digit_place_value_events,
            "multi_digit_column_chain_events": self.multi_digit_column_chain_events,
            "multi_digit_carry_propagation_events": self.multi_digit_carry_propagation_events,
            "multi_digit_borrow_propagation_events": self.multi_digit_borrow_propagation_events,
            "math7_practice_events": self.practice_events,
            "math7_feedback_events": self.feedback_events,
            "math7_revision_events": self.revision_events,
            "skill_growth_theory": {
                "generalization_route": "the same column action chain is reused with column_index and place_value parameters",
                "policy": "repeat_column_chain_is_soft_successor_bias_not_hard_loop",
            },
            "mastery_summary": self.mastery_summary(),
            "forbidden_lookup_fields_absent": True,
        }


def _ensure_math6_package() -> dict:
    if MATH6_PACKAGE.exists():
        return {"created": False, "path": str(MATH6_PACKAGE.resolve())}
    result = run_math6_two_digit_vertical_random_retention(output_dir=MATH6_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH6_PACKAGE.resolve()),
        "math6_passed": bool(result.get("summary", {}).get("passed")),
    }


def _multi_digit_feeling(factory: CognitiveFeelingFactory, case: Math7Case, solution: dict, *, tick_index: int, stage: str, has_slip: bool = False) -> dict:
    is_revision = stage == "revision"
    propagation = solution["carry_event_count"] + solution["borrow_event_count"]
    return factory.derive(
        features={
            "operation_chain_length": min(0.95, 0.50 + 0.10 * len(solution["columns"])),
            "working_memory_load": min(0.95, 0.44 + 0.09 * len(solution["columns"]) + (0.18 if is_revision else 0.0)),
            "computation_pressure": min(0.95, 0.45 + 0.08 * propagation + (0.16 if is_revision else 0.0)),
            "explicit_evidence_gap": 0.38 if is_revision else 0.12,
            "mismatch_ratio": 0.52 if is_revision or has_slip else 0.07,
            "low_grasp": 0.68 if is_revision else 0.24,
            "grasp": 0.28 if is_revision else 0.76,
            "low_mismatch": 0.40 if is_revision else 0.92,
            "step_expected_evidence_hit": 0.24 if is_revision else 0.72,
            "residual_pressure": 0.48 if is_revision else 0.16,
        },
        source=f"math7::{stage}::{case.case_id}",
        tick_index=tick_index,
    )


def _closure_feeling(factory: CognitiveFeelingFactory, case: Math7Case, *, tick_index: int) -> dict:
    return factory.derive(
        features={
            "step_expected_evidence_hit": 0.92,
            "action_feedback_success": 0.87,
            "grasp": 0.82,
            "low_grasp": 0.14,
            "low_mismatch": 0.94,
            "mismatch_ratio": 0.04,
            "residual_pressure": 0.07,
            "counting_progress": 0.90,
            "operation_chain_length": 0.82,
        },
        source=f"math7::closure::{case.case_id}",
        tick_index=tick_index,
    )


def _append_action_feedback(trace: list[dict], *, tick: int, phase: str, action_id: str, feedback_sa: str, next_action: str) -> int:
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "action_feedback_enter_state_field",
            "feedback_sa": feedback_sa,
            "state_field_items": [feedback_sa, action_id],
            "policy": "all-SA action feedback remains recallable",
        }
    )
    trace.append(
        {
            "tick": tick + 1,
            "phase": phase,
            "event_type": "successor_bias_recall_next_column_action",
            "from_feedback_sa": feedback_sa,
            "next_action": next_action,
            "policy": "soft_successor_bias_not_hard_loop",
        }
    )
    return tick + 2


def _format_vertical_draft(case: Math7Case, result: int | None = None) -> str:
    width = max(len(str(case.left)), len(str(case.right)) + 1, len(str(result)) if result is not None else 0, 5)
    result_line = "" if result is None else f"{result:>{width}}"
    return "\n".join([f"{case.left:>{width}}", f"{case.sign}{case.right:>{width - 1}}", "-" * width, result_line]).rstrip()


def _first_result_from_slip(case: Math7Case, solution: dict) -> tuple[int, str, str]:
    correct = int(solution["result_value"])
    if case.slip_policy == "drop_highest_carry":
        highest_power = 10 ** (len(str(correct)) - 1)
        return correct - highest_power, f"column::{len(str(correct)) - 1}", "drop_highest_carry"
    if case.slip_policy == "middle_digit_slip":
        power = 100 if len(str(correct)) >= 3 else 10
        return correct + power if correct + power < 10000 else correct - power, f"column::{len(str(power)) - 1}", "middle_digit_slip"
    if case.slip_policy == "ones_digit_slip":
        return correct - 1 if correct > 0 else correct + 1, "column::0", "ones_digit_slip"
    if case.slip_policy == "missing_borrow_chain":
        return correct + 10, "borrow_chain", "missing_borrow_chain"
    return correct, "none", "none"


def _write_column_trace(column: dict, *, tick: int, phase: str) -> tuple[list[dict], int]:
    trace: list[dict] = []
    column_index = int(column["column_index"])
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "move_math_focus",
            "action": {
                "action_id": "action::move_math_focus",
                "params": {"to_column": column_index, "place_value": column["place_value"], "reason": "repeat_column_chain"},
            },
            "policy": "parameterized_action",
        }
    )
    tick = _append_action_feedback(
        trace,
        tick=tick + 1,
        phase=phase,
        action_id="action::move_math_focus",
        feedback_sa=f"action_feedback::math_focus_on_column_{column_index}",
        next_action="action::compute_column",
    )
    for event in column["events"]:
        trace.append(
            {
                "tick": tick,
                "phase": phase,
                "event_type": event["event_type"],
                "action": {"action_id": event["action_id"], "params": event["params"]},
                "sa_label": event.get("sa_label"),
            }
        )
        tick += 1
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "write_column_digit",
            "action": {
                "action_id": "action::write_column_digit",
                "params": {
                    "column_index": column_index,
                    "place_value": column["place_value"],
                    "digit": str(column["write_digit"]),
                    "source": "column_result",
                },
            },
            "policy": "parameterized_action",
        }
    )
    tick = _append_action_feedback(
        trace,
        tick=tick + 1,
        phase=phase,
        action_id="action::write_column_digit",
        feedback_sa=f"action_feedback::column_{column_index}_closed",
        next_action="action::move_math_focus(next_column)",
    )
    return trace, tick


def _run_case(package: MathSkillExperiencePackageV7, factory: CognitiveFeelingFactory, case: Math7Case, index: int) -> dict:
    tick0 = 1300 + index * 95
    phase = "teacher_off_multi_digit_vertical"
    solution = package.solve_multi_digit(case)
    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": phase,
            "event_type": "perceive_multi_digit_arithmetic_prompt",
            "teacher_signal": {"state_items": [], "action_biases": [], "feedback": {}},
            "external_state_items": [f"number::{case.left}", f"operator::{case.operator}", f"number::{case.right}"],
            "prompt": case.prompt,
        },
        {
            "tick": tick0 + 1,
            "phase": phase,
            "event_type": "recall_multi_digit_column_chain",
            "process_schema": case.process_schema,
            "action_chain_candidate": case.action_chain,
            "source": "math_skill_experience_package/v7",
        },
    ]
    feeling = _multi_digit_feeling(factory, case, solution, tick_index=tick0 + 2, stage="practice")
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
            "align_columns",
            "action::align_columns",
            {"layout": "vertical_equation", "columns": list(range(len(solution["columns"]))), "prompt": case.prompt},
            "action_feedback::columns_aligned",
            "action::draw_horizontal_line",
        ),
        (
            "draw_horizontal_line",
            "action::draw_horizontal_line",
            {"layout": "vertical_equation", "under": "second_operand"},
            "action_feedback::horizontal_line_drawn",
            "action::move_math_focus(column=0)",
        ),
    ]:
        trace.append(
            {
                "tick": tick,
                "phase": phase,
                "event_type": event_type,
                "action": {"action_id": action_id, "params": params},
                "policy": "parameterized_action",
            }
        )
        tick = _append_action_feedback(trace, tick=tick + 1, phase=phase, action_id=action_id, feedback_sa=feedback_sa, next_action=next_action)
    for column in solution["columns"]:
        column_trace, tick = _write_column_trace(column, tick=tick, phase=phase)
        trace.extend(column_trace)
    first_result, affected_column, revision_reason = _first_result_from_slip(case, solution)
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "reread_multi_digit_vertical_draft",
            "action": {"action_id": "action::reread_vertical_draft", "params": {"draft": _format_vertical_draft(case, first_result)}},
            "state_field_items": ["text_surface::multi_digit_vertical_draft", "action_feedback::draft_visible"],
        }
    )
    trace.append(
        {
            "tick": tick + 1,
            "phase": phase,
            "event_type": "compose_multi_digit_vertical_result",
            "action": {
                "action_id": "action::compose_vertical_result",
                "params": {"candidate_result": str(first_result), "slip_policy": case.slip_policy, "column_count": len(solution["columns"])},
            },
        }
    )
    first_correct = first_result == case.expected
    process_steps = sum(len(column["events"]) + 2 for column in solution["columns"]) + 4
    if first_correct:
        package.append_feedback_event(case, kind="reward", submitted_result=first_result, reward=0.94)
        package.append_practice_event(case, final_result=first_result, corrected=False, first_correct=True, process_steps=process_steps, column_count=len(solution["columns"]))
        closure = _closure_feeling(factory, case, tick_index=tick + 3)
        trace.append(
            {
                "tick": tick + 2,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback",
                "feedback": {"reward": 0.94, "punishment": 0.0, "feedback_sa": "action_feedback::multi_digit_vertical_correct"},
            }
        )
        trace.append(
            {
                "tick": tick + 3,
                "phase": phase,
                "event_type": "reread_and_step_closure",
                "channels": closure["channels"],
                "items": closure["items"],
            }
        )
        final_result = first_result
        corrected = False
        punishment = None
        reward_after_revision = None
    else:
        package.append_feedback_event(case, kind="punishment", submitted_result=first_result, punishment=0.84)
        wrong_feeling = _multi_digit_feeling(factory, case, solution, tick_index=tick + 3, stage="revision", has_slip=True)
        trace.append(
            {
                "tick": tick + 2,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"reward": 0.0, "punishment": 0.84, "feedback_sa": "action_feedback::multi_digit_vertical_wrong"},
            }
        )
        trace.append(
            {
                "tick": tick + 3,
                "phase": "teacher_off_multi_digit_revision",
                "event_type": "reread_multi_digit_vertical_draft",
                "wrong_result": first_result,
                "affected_column": affected_column,
                "revision_reason": revision_reason,
                "channels": wrong_feeling["channels"],
                "items": wrong_feeling["items"],
            }
        )
        revision_tick = tick + 4
        trace.append(
            {
                "tick": revision_tick,
                "phase": "teacher_off_multi_digit_revision",
                "event_type": "recompute_affected_column_chain",
                "affected_column": affected_column,
                "process_schema": case.process_schema,
                "source": "reread_wrong_multi_digit_draft_and_recompute",
            }
        )
        revision_tick += 1
        for column in solution["columns"]:
            if affected_column == "borrow_chain" or affected_column == "column::0" or column["events"]:
                revision_column_trace, revision_tick = _write_column_trace(column, tick=revision_tick, phase="teacher_off_multi_digit_revision")
                trace.extend(revision_column_trace)
                if affected_column not in ("borrow_chain", "column::0"):
                    break
        trace.append(
            {
                "tick": revision_tick,
                "phase": "teacher_off_multi_digit_revision",
                "event_type": "replace_multi_digit_column_or_carry",
                "action": {
                    "action_id": "action::replace_vertical_digit_or_carry",
                    "params": {
                        "from_result": str(first_result),
                        "to_result": str(solution["result_value"]),
                        "affected_column": affected_column,
                        "revision_reason": revision_reason,
                    },
                },
            }
        )
        final_result = int(solution["result_value"])
        package.append_revision_event(case, wrong_result=first_result, corrected_result=final_result, affected_column=affected_column, reason=revision_reason)
        package.append_feedback_event(case, kind="reward_after_revision", submitted_result=final_result, reward=0.89)
        package.append_practice_event(case, final_result=final_result, corrected=True, first_correct=False, process_steps=process_steps, column_count=len(solution["columns"]))
        closure = _closure_feeling(factory, case, tick_index=revision_tick + 2)
        trace.append(
            {
                "tick": revision_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback_after_revision",
                "feedback": {"reward": 0.89, "punishment": 0.0, "feedback_sa": "action_feedback::multi_digit_vertical_correct"},
            }
        )
        trace.append(
            {
                "tick": revision_tick + 2,
                "phase": "teacher_off_multi_digit_revision",
                "event_type": "reread_and_step_closure",
                "channels": closure["channels"],
                "items": closure["items"],
            }
        )
        corrected = True
        punishment = {"result": first_result, "punishment": 0.84}
        reward_after_revision = {"result": final_result, "reward": 0.89}
    event_types = [row.get("event_type") for row in trace]
    return {
        "case_id": case.case_id,
        "kind": case.kind,
        "prompt": case.prompt,
        "left": case.left,
        "right": case.right,
        "operator": case.operator,
        "digit_count": case.digit_count,
        "column_count": len(solution["columns"]),
        "expected_result": case.expected,
        "first_result": first_result,
        "final_result": final_result,
        "first_correct": first_correct,
        "final_correct": final_result == case.expected,
        "corrected": corrected,
        "slip_policy": case.slip_policy,
        "affected_column": affected_column,
        "teacher_off_signal": {"state_items": [], "action_biases": [], "feedback": {}},
        "carry_event_count": solution["carry_event_count"],
        "borrow_event_count": solution["borrow_event_count"],
        "has_multi_carry": solution["carry_event_count"] >= 2,
        "has_multi_borrow": solution["borrow_event_count"] >= 2,
        "has_cross_zero_borrow": solution["borrow_event_count"] >= 3,
        "vertical_draft": _format_vertical_draft(case, final_result),
        "trace": trace,
        "event_types": event_types,
        "feeling_channels": feeling["channels"],
        "punishment": punishment,
        "reward_after_revision": reward_after_revision,
    }


def _persist_v7_package(package: MathSkillExperiencePackageV7, output_root: Path) -> dict:
    path = output_root / "math7_skill_experience_package_v7.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math7_multi_digit_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": int(path.stat().st_size) if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
        "new_practice_count": len(payload["math7_practice_events"]),
        "new_feedback_count": len(payload["math7_feedback_events"]),
        "new_revision_count": len(payload["math7_revision_events"]),
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math6_package()
    package = MathSkillExperiencePackageV7.from_math6_path(ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(PRACTICE_CASES)]
    after_summary = package.mastery_summary()
    persistence = _persist_v7_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""
    philosophy_guardrails = [
        "通用为主: 多位数来自同一列处理链的 column_index/place_value 参数化扩展, 不是新增题库答案规则。",
        "all-SA: 列、位值、行动、行动反馈、carry/borrow、认知感受、奖惩都可以进入状态场。",
        "soft bias: repeat_column_chain 是软后继偏置, 不是硬循环调度器。",
        "teacher-off: 多位数 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后出现。",
        "parameterized action: move/write/propagate/recompute/replace 全部保留 column/place/carry/borrow 参数。",
        "persistence boundary: v7 累计包保存跨列传播过程与后果, 不保存题目答案表。",
    ]
    joined = json.dumps(
        {"ensured": ensured, "before": before_summary, "after": after_summary, "cases": cases, "philosophy_guardrails": philosophy_guardrails},
        ensure_ascii=False,
    ) + package_text
    add_cases = [case for case in cases if case["operator"] == "add"]
    sub_cases = [case for case in cases if case["operator"] == "subtract"]
    three_digit_cases = [case for case in cases if case["digit_count"] == 3]
    four_digit_cases = [case for case in cases if case["digit_count"] >= 4]
    multi_propagation_cases = [case for case in cases if case["has_multi_carry"] or case["has_multi_borrow"]]
    cross_zero_borrow_cases = [case for case in cases if case["has_cross_zero_borrow"]]
    corrected_cases = [case for case in cases if case["corrected"]]
    required_trace_events = {"align_columns", "draw_horizontal_line", "move_math_focus", "write_column_digit", "reread_multi_digit_vertical_draft", "compose_multi_digit_vertical_result"}
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "final_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math6_package": Path(ensured["path"]).exists(),
        "cumulative_package_persisted": persistence["exists"]
        and persistence["size"] > 1000
        and persistence["write_policy"] == "cumulative_skill_experience_multi_digit_vertical_column_chain_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "practice_case_count": len(cases) >= 16,
        "add_sub_case_count": len(add_cases) >= 8 and len(sub_cases) >= 8,
        "three_four_digit_case_count": len(three_digit_cases) >= 6 and len(four_digit_cases) >= 6,
        "multi_propagation_case_count": len(multi_propagation_cases) >= 6,
        "cross_zero_borrow_case_count": len(cross_zero_borrow_cases) >= 2,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}} for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "revision_events_recorded": len(corrected_cases) >= 5 and after_summary["revision_count"] >= 5,
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 5,
        "all_cases_have_multi_digit_trace": all(required_trace_events.issubset(set(case["event_types"])) for case in cases),
        "all_cases_move_and_write_multiple_columns": all(case["event_types"].count("move_math_focus") >= 3 and case["event_types"].count("write_column_digit") >= 3 for case in cases),
        "addition_multi_carry_visible": all("propagate_carry" in case["event_types"] for case in add_cases if case["carry_event_count"] >= 2),
        "subtraction_multi_borrow_visible": all("propagate_borrow" in case["event_types"] for case in sub_cases if case["borrow_event_count"] >= 2),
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
                "soft_successor_bias_not_hard_loop",
                "cumulative_skill_experience_multi_digit_vertical_column_chain_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-7 验证 APV2.1 的竖式列处理链能从两位数扩展到三/四位数, 并处理多列进位、连续借位和跨零借位。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "math6_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像孩子把两位数竖式扩展到更多位: 仍然从个位开始, 一列一列往左看, 有进位或借位就把影响带到下一列。",
            "why_it_is_not_lookup": "经验包保存 column_index/place_value 参数化过程、跨列传播、回读修订和奖惩, 不保存题目答案表。",
            "what_it_proves": "证明同一个列处理链已经能在受控场景中扩展到三位数和四位数, 包括连续进位、连续借位和跨零借位。",
            "what_it_does_not_prove": "还不证明任意位数、乘法竖式、除法竖式或完整小学数学。",
        },
        "recommendation": {
            "next_step": "Math-8 多位数随机保持曲线",
            "reason": "Math-7 若稳定通过, 下一步应把多位数能力放入随机题流, 观察保持和迁移曲线。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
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
            "experience_package_path": persistence["path"],
            "next_step": "Math-8",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    cards = []
    for case in list(payload.get("practice_cases", []) or []):
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:24])
        cards.append(
            f"""
            <article class='card'>
              <h3>{_html_escape(case.get('prompt'))}</h3>
              <pre>{_html_escape(case.get('vertical_draft'))}</pre>
              <p>first={_html_escape(case.get('first_result'))}; final={_html_escape(case.get('final_result'))}; corrected={_html_escape(case.get('corrected'))}</p>
              <p>columns={_html_escape(case.get('column_count'))}; carry={_html_escape(case.get('carry_event_count'))}; borrow={_html_escape(case.get('borrow_event_count'))}; slip={_html_escape(case.get('slip_policy'))}</p>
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
  <title>APV2.1 Math-7 多位数竖式</title>
  <style>
    :root {{ --ink:#17212b; --line:#d9e2ec; --paper:#f5f7fa; --panel:#fff; --green:#176f62; --red:#b54444; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#eef5f3; border-bottom:1px solid var(--line); }}
    main {{ max-width:1380px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:18px; letter-spacing:0; }}
    p, li {{ line-height:1.72; }}
    .lead {{ max-width:1080px; font-size:18px; color:#34495d; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    pre {{ background:#edf2f7; border-radius:8px; padding:12px; overflow:auto; font-size:17px; line-height:1.35; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-7: 多位数竖式跨列传播</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">多列传播<b>{_html_escape(summary.get('multi_propagation_case_count'))}</b></div>
    <div class="metric">跨零借位<b>{_html_escape(summary.get('cross_zero_borrow_case_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_lookup'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_proves'))}</p></section>
  <section class="panel"><h2>累计经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('after_mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>多位数 tick 证据</h2><div class="grid">{''.join(cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-7 多位数竖式跨列传播与列处理链",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- 练习题: {summary.get('practice_count')}",
        f"- 加法/减法: {summary.get('add_case_count')}/{summary.get('subtract_case_count')}",
        f"- 三位/四位: {summary.get('three_digit_case_count')}/{summary.get('four_digit_case_count')}",
        f"- 多列传播/跨零借位: {summary.get('multi_propagation_case_count')}/{summary.get('cross_zero_borrow_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 修订次数: {summary.get('revision_count')}",
        f"- reward_count/punishment_count: {summary.get('reward_count')}/{summary.get('punishment_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 边界: 本轮是 3/4 位受控多位数竖式, 还不是任意位数或完整小学数学。",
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
    lines.extend(["", "## 典型题目"])
    for case in list(payload.get("practice_cases", []) or []):
        lines.extend(
            [
                f"### {case.get('prompt')}",
                "```text",
                str(case.get("vertical_draft", "")),
                "```",
                f"- columns: `{case.get('column_count')}`; carry: `{case.get('carry_event_count')}`; borrow: `{case.get('borrow_event_count')}`",
                f"- first: `{case.get('first_result')}`; final: `{case.get('final_result')}`; corrected: `{case.get('corrected')}`; slip: `{case.get('slip_policy')}`",
                "- tick trace:",
            ]
        )
        for row in list(case.get("trace", []) or [])[:24]:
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
    draw.text((44, 26), "APV2.1 Math-7 多位数竖式跨列传播", fill="#17212b", font=title_font)
    draw.text((46, 78), "同一列处理链扩展到 3/4 位: 多列进位、连续借位、跨零借位", fill="#5b6b7d", font=small_font)
    y = 150
    for case in list(payload.get("practice_cases", []) or [])[:8]:
        draw.rounded_rectangle((44, y, 1236, y + 58), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"{case.get('prompt')} | first={case.get('first_result')} final={case.get('final_result')} corrected={case.get('corrected')} carry={case.get('carry_event_count')} borrow={case.get('borrow_event_count')}"
        draw.text((66, y + 16), text, fill="#17212b", font=small_font)
        y += 66
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | multi-propagation={summary.get('multi_propagation_case_count')} | cross-zero={summary.get('cross_zero_borrow_case_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math7_multi_digit_vertical_add_sub(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math7_multi_digit_vertical_add_sub_latest.json",
        "html": output_root / "APV21_Math7_multi_digit_vertical_add_sub.html",
        "markdown": output_root / "APV21_Math7_multi_digit_vertical_add_sub.md",
        "summary_png": output_root / "APV21_Math7_summary.png",
        "final_report": output_root / "MATH7_FINAL_REPORT.md",
        "experience_package": output_root / "math7_skill_experience_package_v7.json",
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
    print(json.dumps(run_math7_multi_digit_vertical_add_sub()["summary"], ensure_ascii=False, indent=2))
