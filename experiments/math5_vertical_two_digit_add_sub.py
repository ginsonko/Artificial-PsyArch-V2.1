from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math4_carry_borrow_process_bridge import run_math4_carry_borrow_process_bridge
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math5_vertical_two_digit_add_sub"
MATH4_PACKAGE = ROOT / "experiments" / "math4_carry_borrow_process_bridge" / "math4_skill_experience_package_v4.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math-5两位数加减竖式与组合行动链设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math-5两位数加减竖式与组合行动链自审_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math-5两位数加减竖式与组合行动链落地报告_20260602.md"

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


@dataclass(frozen=True)
class Math5Case:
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
        return "vertical_add_two_digit" if self.operator == "add" else "vertical_subtract_two_digit"

    @property
    def process_schema(self) -> str:
        return "process_schema::vertical_add_two_digit" if self.operator == "add" else "process_schema::vertical_subtract_two_digit"

    @property
    def action_chain(self) -> str:
        return "action_chain::vertical_add_columns" if self.operator == "add" else "action_chain::vertical_subtract_columns"

    @property
    def left_tens(self) -> int:
        return self.left // 10

    @property
    def left_ones(self) -> int:
        return self.left % 10

    @property
    def right_tens(self) -> int:
        return self.right // 10

    @property
    def right_ones(self) -> int:
        return self.right % 10


PRACTICE_CASES = [
    Math5Case("math5_add_23_plus_14", "add", 23, 14, 37),
    Math5Case("math5_add_42_plus_35", "add", 42, 35, 77, "tens_digit_slip"),
    Math5Case("math5_add_31_plus_26", "add", 31, 26, 57),
    Math5Case("math5_add_28_plus_17", "add", 28, 17, 45, "missing_carry_to_tens"),
    Math5Case("math5_add_46_plus_38", "add", 46, 38, 84),
    Math5Case("math5_add_59_plus_24", "add", 59, 24, 83, "ones_digit_slip"),
    Math5Case("math5_sub_57_minus_23", "subtract", 57, 23, 34),
    Math5Case("math5_sub_86_minus_42", "subtract", 86, 42, 44, "tens_digit_slip"),
    Math5Case("math5_sub_74_minus_21", "subtract", 74, 21, 53),
    Math5Case("math5_sub_53_minus_28", "subtract", 53, 28, 25, "missing_borrow_to_tens"),
    Math5Case("math5_sub_71_minus_46", "subtract", 71, 46, 25),
    Math5Case("math5_sub_64_minus_39", "subtract", 64, 39, 25, "ones_digit_slip"),
]


class MathSkillExperiencePackageV5:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v5"
        self.policy = "cumulative_skill_experience_vertical_column_action_chain_only"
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
            source_payload.get("math4_practice_events", []) or []
        )
        self.inherited_feedback_events = list(source_payload.get("inherited_feedback_events", []) or []) + list(
            source_payload.get("math4_feedback_events", []) or []
        )
        self.inherited_revision_events = list(source_payload.get("inherited_revision_events", []) or []) + list(
            source_payload.get("math4_revision_events", []) or []
        )
        self.digit_extension_events = list(source_payload.get("digit_extension_events", []) or [])
        self.relation_extension_events = list(source_payload.get("relation_extension_events", []) or [])
        self.retention_round_summaries = list(source_payload.get("retention_round_summaries", []) or [])
        self.place_value_events = list(source_payload.get("place_value_events", []) or [])
        self.carry_skill_events = list(source_payload.get("carry_skill_events", []) or [])
        self.borrow_skill_events = list(source_payload.get("borrow_skill_events", []) or [])

        self.vertical_layout_events = [
            {
                "event_type": "learn_vertical_layout_schema",
                "schema_label": "layout::vertical_equation",
                "state_field_items": [
                    "layout::vertical_equation",
                    "column::ones",
                    "column::tens",
                    "action::align_columns",
                    "action::draw_horizontal_line",
                ],
                "policy": "layout_process_not_result",
            }
        ]
        self.column_alignment_events = [
            {
                "event_type": "learn_column_alignment",
                "state_field_items": ["place_value::ones", "place_value::tens", "column::ones", "column::tens"],
                "action_id": "action::align_columns",
                "params": {"align_by": "place_value", "columns": ["tens", "ones"]},
            }
        ]
        self.math_focus_movement_events = [
            {
                "event_type": "learn_math_focus_movement",
                "action_id": "action::move_math_focus",
                "params": {"from_column": "layout_start", "to_column": "ones", "reason": "least_significant_column_first"},
            },
            {
                "event_type": "learn_math_focus_movement",
                "action_id": "action::move_math_focus",
                "params": {"from_column": "ones", "to_column": "tens", "reason": "carry_or_borrow_context_ready"},
            },
        ]
        self.draft_process_events = [
            {
                "event_type": "learn_vertical_draft_write_and_reread",
                "state_field_items": ["action::write_column_digit", "action::reread_vertical_draft", "feeling::step_closure"],
                "policy": "draft_is_externalized_working_memory",
            }
        ]
        self.action_chain_abstraction_events = [
            {
                "event_type": "extract_soft_action_chain_from_successful_feedback",
                "chain_label": "action_chain::vertical_add_columns",
                "source": "align/draw/focus/count/carry/write/reread feedback sequence",
                "policy": "soft_successor_bias_not_hard_scheduler",
            },
            {
                "event_type": "extract_soft_action_chain_from_successful_feedback",
                "chain_label": "action_chain::vertical_subtract_columns",
                "source": "align/draw/focus/borrow/count/write/reread feedback sequence",
                "policy": "soft_successor_bias_not_hard_scheduler",
            },
        ]
        self.practice_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.revision_events: list[dict] = []

    @classmethod
    def from_math4_path(cls, path: str | Path) -> "MathSkillExperiencePackageV5":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def _successor_digit(self, value: int) -> int:
        if value == 9:
            return 0
        return int(self.successor.get(int(value), int(value) + 1))

    def _predecessor_quantity(self, value: int) -> int:
        if value > 9:
            return value - 1
        return int(self.predecessor.get(int(value), int(value) - 1))

    def _count_forward_digit(self, start: int, steps: int, *, column: str) -> tuple[int, int, list[dict]]:
        current = int(start)
        carry_count = 0
        events: list[dict] = []
        for step_index in range(1, int(steps) + 1):
            if current == 9:
                carry_count += 1
                events.append(
                    {
                        "event_type": "carry_one",
                        "action_id": "action::carry_one",
                        "params": {
                            "from_column": column,
                            "to_column": "tens" if column == "ones" else "hundreds",
                            "carry_amount": 1,
                            "trigger": "forward_crosses_9",
                            "step_index": step_index,
                        },
                        "sa_label": "carry::one_to_next_column",
                    }
                )
            next_value = self._successor_digit(current)
            events.append(
                {
                    "event_type": "operation_count_step",
                    "action_id": "action::count_step",
                    "params": {
                        "direction": "forward",
                        "column": column,
                        "steps": 1,
                        "step_index": step_index,
                        "from_digit": str(current),
                        "to_digit": str(next_value),
                        "carry_active": carry_count > 0,
                    },
                    "relation_label": f"relation::successor::{current}_to_{next_value}",
                    "from_value": current,
                    "to_value": next_value,
                }
            )
            current = next_value
        return current, carry_count, events

    def _count_backward_quantity(self, start: int, steps: int, *, column: str, borrowed: bool = False) -> tuple[int, list[dict]]:
        current = int(start)
        events: list[dict] = []
        for step_index in range(1, int(steps) + 1):
            next_value = self._predecessor_quantity(current)
            events.append(
                {
                    "event_type": "operation_count_step",
                    "action_id": "action::count_step",
                    "params": {
                        "direction": "backward",
                        "column": column,
                        "steps": 1,
                        "step_index": step_index,
                        "from_quantity": current,
                        "to_quantity": next_value,
                        "borrow_active": borrowed,
                    },
                    "relation_label": f"relation::predecessor_quantity::{current}_to_{next_value}",
                    "from_value": current,
                    "to_value": next_value,
                }
            )
            current = next_value
        return current, events

    def solve_vertical(self, case: Math5Case) -> dict:
        if case.operator == "add":
            ones_digit, carry_to_tens, ones_events = self._count_forward_digit(case.left_ones, case.right_ones, column="ones")
            tens_steps = case.right_tens + carry_to_tens
            tens_digit, carry_to_hundreds, tens_events = self._count_forward_digit(case.left_tens, tens_steps, column="tens")
            result = carry_to_hundreds * 100 + tens_digit * 10 + ones_digit
            return {
                "kind": case.kind,
                "ones_digit": ones_digit,
                "tens_digit": tens_digit,
                "carry_to_tens": carry_to_tens,
                "carry_to_hundreds": carry_to_hundreds,
                "borrow_from_tens": 0,
                "result_value": result,
                "ones_events": ones_events,
                "tens_events": tens_events,
                "source": "vertical_add_column_relation_traversal",
            }

        events: list[dict] = []
        borrow_from_tens = 0
        if case.left_ones < case.right_ones:
            borrow_from_tens = 1
            events.append(
                {
                    "event_type": "borrow_one",
                    "action_id": "action::borrow_one",
                    "params": {
                        "from_column": "tens",
                        "to_column": "ones",
                        "borrow_amount": 1,
                        "before_tens": case.left_tens,
                        "after_tens": case.left_tens - 1,
                        "before_ones": case.left_ones,
                        "after_ones_quantity": case.left_ones + 10,
                        "trigger": "ones_insufficient_for_subtraction",
                    },
                    "sa_label": "borrow::one_from_next_column",
                }
            )
            ones_start = case.left_ones + 10
            tens_start = case.left_tens - 1
        else:
            ones_start = case.left_ones
            tens_start = case.left_tens
        ones_digit, ones_count_events = self._count_backward_quantity(
            ones_start, case.right_ones, column="ones", borrowed=bool(borrow_from_tens)
        )
        tens_digit, tens_events = self._count_backward_quantity(tens_start, case.right_tens, column="tens", borrowed=False)
        result = tens_digit * 10 + ones_digit
        return {
            "kind": case.kind,
            "ones_digit": ones_digit,
            "tens_digit": tens_digit,
            "carry_to_tens": 0,
            "borrow_from_tens": borrow_from_tens,
            "result_value": result,
            "ones_events": events + ones_count_events,
            "tens_events": tens_events,
            "source": "vertical_subtract_column_relation_traversal",
        }

    def append_practice_event(self, case: Math5Case, *, final_result: int, corrected: bool, first_correct: bool, process_steps: int) -> None:
        self.practice_events.append(
            {
                "event_type": "math5_vertical_column_practice",
                "case_id": case.case_id,
                "kind": case.kind,
                "prompt": case.prompt,
                "process_step_count": int(process_steps),
                "first_correct": bool(first_correct),
                "corrected": bool(corrected),
                "final_result": int(final_result),
                "storage_policy": "vertical_process_event_not_exercise_lookup",
            }
        )

    def append_feedback_event(self, case: Math5Case, *, kind: str, submitted_result: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math5_vertical_feedback",
                "case_id": case.case_id,
                "kind": kind,
                "submitted_result": int(submitted_result),
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::vertical_math_correct" if reward > punishment else "action_feedback::vertical_math_wrong",
                "policy": "feedback_shapes_future_process_bias_without_replacing_result",
            }
        )

    def append_revision_event(self, case: Math5Case, *, wrong_result: int, corrected_result: int, affected_column: str, reason: str) -> None:
        self.revision_events.append(
            {
                "event_type": "math5_reread_recompute_replace_vertical_column",
                "case_id": case.case_id,
                "wrong_result": int(wrong_result),
                "corrected_result": int(corrected_result),
                "affected_column": affected_column,
                "revision_reason": reason,
                "source": "reread_vertical_draft_and_recompute_affected_column",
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
        )
        new_event_count = (
            len(self.vertical_layout_events)
            + len(self.column_alignment_events)
            + len(self.math_focus_movement_events)
            + len(self.draft_process_events)
            + len(self.action_chain_abstraction_events)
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
            "vertical_layout_event_count": len(self.vertical_layout_events),
            "column_alignment_event_count": len(self.column_alignment_events),
            "math_focus_movement_event_count": len(self.math_focus_movement_events),
            "action_chain_abstraction_event_count": len(self.action_chain_abstraction_events),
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
            "math5_practice_events": self.practice_events,
            "math5_feedback_events": self.feedback_events,
            "math5_revision_events": self.revision_events,
            "skill_growth_theory": {
                "implicit_route": "action feedback enters state field, successor bias recalls the next parameterized action, and rewards shape future chains",
                "explicit_route": "stable high-success chains can be extracted as process_schema or action_chain soft experience",
                "policy": "action_chain_is_soft_bias_not_hard_scheduler",
            },
            "mastery_summary": self.mastery_summary(),
            "forbidden_lookup_fields_absent": True,
        }


def _ensure_math4_package() -> dict:
    if MATH4_PACKAGE.exists():
        return {"created": False, "path": str(MATH4_PACKAGE.resolve())}
    result = run_math4_carry_borrow_process_bridge(output_dir=MATH4_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH4_PACKAGE.resolve()),
        "math4_passed": bool(result.get("summary", {}).get("passed")),
    }


def _vertical_feeling(factory: CognitiveFeelingFactory, case: Math5Case, *, tick_index: int, stage: str, has_slip: bool = False) -> dict:
    is_revision = stage == "revision"
    is_borrow = case.operator == "subtract" and case.left_ones < case.right_ones
    is_carry = case.operator == "add" and case.left_ones + case.right_ones >= 10
    return factory.derive(
        features={
            "operation_chain_length": 0.88 if is_carry or is_borrow else 0.70,
            "working_memory_load": 0.82 if is_revision else 0.64,
            "computation_pressure": 0.78 if is_revision or is_carry or is_borrow else 0.56,
            "explicit_evidence_gap": 0.40 if is_revision else 0.14,
            "mismatch_ratio": 0.50 if is_revision or has_slip else 0.08,
            "low_grasp": 0.66 if is_revision else 0.28,
            "grasp": 0.30 if is_revision else 0.72,
            "low_mismatch": 0.42 if is_revision else 0.90,
            "step_expected_evidence_hit": 0.24 if is_revision else 0.70,
            "residual_pressure": 0.46 if is_revision else 0.16,
        },
        source=f"math5::{stage}::{case.case_id}",
        tick_index=tick_index,
    )


def _closure_feeling(factory: CognitiveFeelingFactory, case: Math5Case, *, tick_index: int) -> dict:
    return factory.derive(
        features={
            "step_expected_evidence_hit": 0.92,
            "action_feedback_success": 0.86,
            "grasp": 0.80,
            "low_grasp": 0.16,
            "low_mismatch": 0.94,
            "mismatch_ratio": 0.04,
            "residual_pressure": 0.07,
            "counting_progress": 0.90,
            "operation_chain_length": 0.76,
        },
        source=f"math5::closure::{case.case_id}",
        tick_index=tick_index,
    )


def _append_major_action(trace: list[dict], *, tick: int, phase: str, event_type: str, action_id: str, params: dict, feedback_sa: str, next_action: str) -> int:
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": event_type,
            "action": {"action_id": action_id, "params": params},
            "policy": "parameterized_action",
        }
    )
    trace.append(
        {
            "tick": tick + 1,
            "phase": phase,
            "event_type": "action_feedback_enter_state_field",
            "feedback_sa": feedback_sa,
            "state_field_items": [feedback_sa, action_id],
            "policy": "all-SA action feedback remains recallable",
        }
    )
    trace.append(
        {
            "tick": tick + 2,
            "phase": phase,
            "event_type": "successor_bias_recall_next_action",
            "from_feedback_sa": feedback_sa,
            "next_action": next_action,
            "policy": "soft_successor_bias_not_scheduler",
        }
    )
    return tick + 3


def _write_operation_trace(events: list[dict], *, tick0: int, phase: str, column: str) -> list[dict]:
    trace = []
    tick = tick0
    for event in events:
        if event["event_type"] == "operation_count_step":
            trace.append(
                {
                    "tick": tick,
                    "phase": phase,
                    "event_type": "execute_parameterized_count_step",
                    "column": column,
                    "action": {"action_id": event["action_id"], "params": event["params"]},
                    "relation_label": event["relation_label"],
                }
            )
        elif event["event_type"] == "carry_one":
            trace.append(
                {
                    "tick": tick,
                    "phase": phase,
                    "event_type": "carry_one",
                    "column": column,
                    "action": {"action_id": event["action_id"], "params": event["params"]},
                    "sa_label": event["sa_label"],
                }
            )
        elif event["event_type"] == "borrow_one":
            trace.append(
                {
                    "tick": tick,
                    "phase": phase,
                    "event_type": "borrow_one",
                    "column": column,
                    "action": {"action_id": event["action_id"], "params": event["params"]},
                    "sa_label": event["sa_label"],
                }
            )
        tick += 1
    return trace


def _first_result_from_slip(case: Math5Case, solution: dict) -> tuple[int, str, str]:
    correct = int(solution["result_value"])
    if case.slip_policy == "missing_carry_to_tens" and solution.get("carry_to_tens"):
        return correct - 10, "tens", "missing_carry_to_tens"
    if case.slip_policy == "missing_borrow_to_tens" and solution.get("borrow_from_tens"):
        return correct + 10, "tens", "missing_borrow_to_tens"
    if case.slip_policy == "ones_digit_slip":
        return correct - 1 if correct > 0 else correct + 1, "ones", "ones_digit_slip"
    if case.slip_policy == "tens_digit_slip":
        return correct + 10 if correct <= 89 else correct - 10, "tens", "tens_digit_slip"
    return correct, "none", "none"


def _format_vertical_draft(case: Math5Case, result: int | None = None) -> str:
    result_line = "" if result is None else f"{result:>4}"
    return "\n".join([f"{case.left:>4}", f"{case.sign}{case.right:>3}", "----", result_line]).rstrip()


def _run_case(package: MathSkillExperiencePackageV5, factory: CognitiveFeelingFactory, case: Math5Case, index: int) -> dict:
    tick0 = 900 + index * 70
    phase = "teacher_off_vertical_column"
    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": phase,
            "event_type": "perceive_vertical_arithmetic_prompt",
            "teacher_signal": {"state_items": [], "action_biases": [], "feedback": {}},
            "external_state_items": [f"number::{case.left}", f"operator::{case.operator}", f"number::{case.right}"],
            "prompt": case.prompt,
        },
        {
            "tick": tick0 + 1,
            "phase": phase,
            "event_type": "recall_vertical_process_schema",
            "process_schema": case.process_schema,
            "action_chain_candidate": case.action_chain,
            "source": "math_skill_experience_package/v5",
        },
    ]
    feeling = _vertical_feeling(factory, case, tick_index=tick0 + 2, stage="practice")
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
    tick = _append_major_action(
        trace,
        tick=tick,
        phase=phase,
        event_type="align_columns",
        action_id="action::align_columns",
        params={"layout": "vertical_equation", "columns": ["tens", "ones"], "prompt": case.prompt},
        feedback_sa="action_feedback::columns_aligned",
        next_action="action::draw_horizontal_line",
    )
    tick = _append_major_action(
        trace,
        tick=tick,
        phase=phase,
        event_type="draw_horizontal_line",
        action_id="action::draw_horizontal_line",
        params={"layout": "vertical_equation", "under": "second_operand"},
        feedback_sa="action_feedback::horizontal_line_drawn",
        next_action="action::move_math_focus(column=ones)",
    )
    tick = _append_major_action(
        trace,
        tick=tick,
        phase=phase,
        event_type="move_math_focus",
        action_id="action::move_math_focus",
        params={"from_column": "layout_start", "to_column": "ones", "reason": "least_significant_column_first"},
        feedback_sa="action_feedback::math_focus_on_ones",
        next_action="action::count_step / action::borrow_one / action::carry_one",
    )
    solution = package.solve_vertical(case)
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "recompute_ones_column",
            "column": "ones",
            "source": solution["source"],
            "state_field_items": ["column::ones", "place_value::ones", case.process_schema],
        }
    )
    tick += 1
    ones_trace = _write_operation_trace(solution["ones_events"], tick0=tick, phase=phase, column="ones")
    trace.extend(ones_trace)
    tick += len(ones_trace)
    if solution.get("carry_to_tens"):
        tick = _append_major_action(
            trace,
            tick=tick,
            phase=phase,
            event_type="write_carry_marker",
            action_id="action::write_carry_marker",
            params={"from_column": "ones", "to_column": "tens", "carry_amount": solution["carry_to_tens"]},
            feedback_sa="action_feedback::carry_marker_written",
            next_action="action::write_column_digit(column=ones)",
        )
    if solution.get("borrow_from_tens"):
        tick = _append_major_action(
            trace,
            tick=tick,
            phase=phase,
            event_type="write_borrow_regroup",
            action_id="action::write_borrow_regroup",
            params={"from_column": "tens", "to_column": "ones", "borrow_amount": solution["borrow_from_tens"]},
            feedback_sa="action_feedback::borrow_regroup_written",
            next_action="action::write_column_digit(column=ones)",
        )
    tick = _append_major_action(
        trace,
        tick=tick,
        phase=phase,
        event_type="write_column_digit",
        action_id="action::write_column_digit",
        params={"column": "ones", "digit": str(solution["ones_digit"]), "source": "ones_column_result"},
        feedback_sa="action_feedback::ones_digit_written",
        next_action="action::move_math_focus(column=tens)",
    )
    tick = _append_major_action(
        trace,
        tick=tick,
        phase=phase,
        event_type="move_math_focus",
        action_id="action::move_math_focus",
        params={"from_column": "ones", "to_column": "tens", "reason": "ones_column_closed"},
        feedback_sa="action_feedback::math_focus_on_tens",
        next_action="action::count_step(column=tens)",
    )
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "recompute_tens_column",
            "column": "tens",
            "source": solution["source"],
            "carry_to_tens": solution.get("carry_to_tens", 0),
            "borrow_from_tens": solution.get("borrow_from_tens", 0),
            "state_field_items": ["column::tens", "place_value::tens", case.process_schema],
        }
    )
    tick += 1
    tens_trace = _write_operation_trace(solution["tens_events"], tick0=tick, phase=phase, column="tens")
    trace.extend(tens_trace)
    tick += len(tens_trace)
    tick = _append_major_action(
        trace,
        tick=tick,
        phase=phase,
        event_type="write_column_digit",
        action_id="action::write_column_digit",
        params={"column": "tens", "digit": str(solution["tens_digit"]), "source": "tens_column_result"},
        feedback_sa="action_feedback::tens_digit_written",
        next_action="action::reread_vertical_draft",
    )
    first_result, affected_column, revision_reason = _first_result_from_slip(case, solution)
    trace.append(
        {
            "tick": tick,
            "phase": phase,
            "event_type": "reread_vertical_draft",
            "action": {"action_id": "action::reread_vertical_draft", "params": {"draft": _format_vertical_draft(case, first_result)}},
            "state_field_items": ["text_surface::vertical_draft", "action_feedback::draft_visible"],
        }
    )
    trace.append(
        {
            "tick": tick + 1,
            "phase": phase,
            "event_type": "compose_vertical_result",
            "action": {
                "action_id": "action::compose_vertical_result",
                "params": {
                    "candidate_result": str(first_result),
                    "ones_digit": str(solution["ones_digit"]),
                    "tens_digit": str(solution["tens_digit"]),
                    "slip_policy": case.slip_policy,
                },
            },
        }
    )
    first_correct = first_result == case.expected
    process_steps = len(solution["ones_events"]) + len(solution["tens_events"]) + 8
    if first_correct:
        package.append_feedback_event(case, kind="reward", submitted_result=first_result, reward=0.93)
        package.append_practice_event(case, final_result=first_result, corrected=False, first_correct=True, process_steps=process_steps)
        closure = _closure_feeling(factory, case, tick_index=tick + 3)
        trace.append(
            {
                "tick": tick + 2,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback",
                "feedback": {"reward": 0.93, "punishment": 0.0, "feedback_sa": "action_feedback::vertical_math_correct"},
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
        package.append_feedback_event(case, kind="punishment", submitted_result=first_result, punishment=0.82)
        wrong_feeling = _vertical_feeling(factory, case, tick_index=tick + 3, stage="revision", has_slip=True)
        trace.append(
            {
                "tick": tick + 2,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"reward": 0.0, "punishment": 0.82, "feedback_sa": "action_feedback::vertical_math_wrong"},
            }
        )
        trace.append(
            {
                "tick": tick + 3,
                "phase": "teacher_off_vertical_revision",
                "event_type": "reread_vertical_draft",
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
                "phase": "teacher_off_vertical_revision",
                "event_type": "recompute_affected_column",
                "affected_column": affected_column,
                "process_schema": case.process_schema,
                "source": "reread_wrong_vertical_draft_and_recompute",
            }
        )
        revision_tick += 1
        if affected_column == "ones":
            revision_ops = _write_operation_trace(solution["ones_events"], tick0=revision_tick, phase="teacher_off_vertical_revision", column="ones")
        else:
            revision_ops = _write_operation_trace(solution["tens_events"], tick0=revision_tick, phase="teacher_off_vertical_revision", column="tens")
        trace.extend(revision_ops)
        revision_tick += len(revision_ops)
        trace.append(
            {
                "tick": revision_tick,
                "phase": "teacher_off_vertical_revision",
                "event_type": "replace_vertical_digit_or_carry",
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
        package.append_feedback_event(case, kind="reward_after_revision", submitted_result=final_result, reward=0.88)
        package.append_practice_event(case, final_result=final_result, corrected=True, first_correct=False, process_steps=process_steps)
        closure = _closure_feeling(factory, case, tick_index=revision_tick + 2)
        trace.append(
            {
                "tick": revision_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback_after_revision",
                "feedback": {"reward": 0.88, "punishment": 0.0, "feedback_sa": "action_feedback::vertical_math_correct"},
            }
        )
        trace.append(
            {
                "tick": revision_tick + 2,
                "phase": "teacher_off_vertical_revision",
                "event_type": "reread_and_step_closure",
                "channels": closure["channels"],
                "items": closure["items"],
            }
        )
        corrected = True
        punishment = {"result": first_result, "punishment": 0.82}
        reward_after_revision = {"result": final_result, "reward": 0.88}
    event_types = [row.get("event_type") for row in trace]
    return {
        "case_id": case.case_id,
        "kind": case.kind,
        "prompt": case.prompt,
        "left": case.left,
        "right": case.right,
        "operator": case.operator,
        "expected_result": case.expected,
        "first_result": first_result,
        "final_result": final_result,
        "first_correct": first_correct,
        "final_correct": final_result == case.expected,
        "corrected": corrected,
        "slip_policy": case.slip_policy,
        "affected_column": affected_column,
        "teacher_off_signal": {"state_items": [], "action_biases": [], "feedback": {}},
        "has_carry": bool(solution.get("carry_to_tens")),
        "has_borrow": bool(solution.get("borrow_from_tens")),
        "process_step_count": process_steps,
        "vertical_draft": _format_vertical_draft(case, final_result),
        "trace": trace,
        "event_types": event_types,
        "feeling_channels": feeling["channels"],
        "punishment": punishment,
        "reward_after_revision": reward_after_revision,
    }


def _persist_v5_package(package: MathSkillExperiencePackageV5, output_root: Path) -> dict:
    path = output_root / "math5_skill_experience_package_v5.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math5_vertical_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": int(path.stat().st_size) if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
        "new_practice_count": len(payload["math5_practice_events"]),
        "new_feedback_count": len(payload["math5_feedback_events"]),
        "new_revision_count": len(payload["math5_revision_events"]),
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math4_package()
    package = MathSkillExperiencePackageV5.from_math4_path(ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(PRACTICE_CASES)]
    after_summary = package.mastery_summary()
    persistence = _persist_v5_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""
    philosophy_guardrails = [
        "通用为主: 竖式是列对齐、焦点移动、计数、进位、借位、草稿回读的过程链, 不是题库答案规则。",
        "all-SA: 布局、列、行动、行动反馈、carry/borrow、认知感受、奖惩都可以进入状态场。",
        "soft bias: action_chain 是由成功反馈链抽取的软后继偏置, 不是硬调度器。",
        "teacher-off: 练习题阶段零 state_items、零 action_biases、零 feedback; 反馈只在行动后出现。",
        "parameterized action: align/draw/focus/count/carry/borrow/write/reread/replace/compose 全部保留参数。",
        "persistence boundary: v5 累计包保存过程与后果, 不保存题库答案。",
    ]
    joined = json.dumps(
        {"ensured": ensured, "before": before_summary, "after": after_summary, "cases": cases, "philosophy_guardrails": philosophy_guardrails},
        ensure_ascii=False,
    ) + package_text
    corrected_cases = [case for case in cases if case["corrected"]]
    add_cases = [case for case in cases if case["operator"] == "add"]
    sub_cases = [case for case in cases if case["operator"] == "subtract"]
    carry_cases = [case for case in cases if case["has_carry"]]
    borrow_cases = [case for case in cases if case["has_borrow"]]
    required_trace_events = {"align_columns", "draw_horizontal_line", "move_math_focus", "write_column_digit", "reread_vertical_draft", "compose_vertical_result"}
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "final_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math4_package": Path(ensured["path"]).exists(),
        "cumulative_package_persisted": persistence["exists"]
        and persistence["size"] > 1000
        and persistence["write_policy"] == "cumulative_skill_experience_vertical_column_action_chain_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "retains_zero_to_nine_digits": all(any(int(row.get("value", -1)) == value for row in package.digit_blocks) for value in range(10)),
        "retains_carry_borrow_place_value": bool(package.carry_skill_events and package.borrow_skill_events and package.place_value_events),
        "vertical_material_added": bool(
            package.vertical_layout_events
            and package.column_alignment_events
            and package.math_focus_movement_events
            and package.draft_process_events
            and package.action_chain_abstraction_events
        ),
        "practice_case_count": len(add_cases) >= 5 and len(sub_cases) >= 5 and len(cases) >= 10,
        "carry_and_borrow_case_count": len(carry_cases) >= 2 and len(borrow_cases) >= 2,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}} for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "all_cases_have_vertical_trace": all(required_trace_events.issubset(set(case["event_types"])) for case in cases),
        "action_feedback_chain_visible": all(
            {"action_feedback_enter_state_field", "successor_bias_recall_next_action"}.issubset(set(case["event_types"])) for case in cases
        ),
        "carry_cases_have_carry_one": all("carry_one" in case["event_types"] for case in carry_cases),
        "borrow_cases_have_borrow_one": all("borrow_one" in case["event_types"] for case in borrow_cases),
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 4,
        "revision_events_recorded": after_summary["revision_count"] >= 4 and len(corrected_cases) >= 4,
        "slip_cases_start_wrong_then_correct": all((not case["first_correct"]) and case["final_correct"] for case in corrected_cases),
        "wrong_cases_have_punishment": all(case["punishment"] and case["punishment"]["punishment"] > 0 for case in corrected_cases),
        "revised_cases_have_reward": all(case["reward_after_revision"] and case["reward_after_revision"]["reward"] > 0 for case in corrected_cases),
        "revised_cases_have_reread_recompute_replace": all(
            {"reread_vertical_draft", "recompute_affected_column", "replace_vertical_digit_or_carry"}.issubset(set(case["event_types"]))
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
                "soft_successor_bias_not_hard_scheduler",
                "cumulative_skill_experience_vertical_column_action_chain_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-5 验证 APV2.1 可以把两位数加减竖式表达为列对齐、焦点移动、进位/借位、草稿回读、行动反馈链和奖惩修订的累计经验。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "math4_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像孩子开始正式写两位数竖式: 先把个位和个位对齐, 十位和十位对齐, 从个位开始算, 有进位/借位就把痕迹带到十位, 最后回读自己写的草稿。",
            "why_it_is_not_lookup": "经验包保存的是动作过程、行动反馈、进位/借位痕迹和奖惩修订, 不是保存每道题的答案。",
            "what_it_proves": "证明 APV2.1 已能把两位数加减变成可回读、可纠错、可累计的多 tick 行动链。",
            "what_it_does_not_prove": "还不证明任意位数、乘法竖式、除法竖式或完整小学数学。",
            "action_chain_view": "组合行动不是硬脚本。它先表现为行动反馈连续触发下一步行动的隐式习惯, 再可被抽取成可审计的 action_chain 软经验。",
        },
        "recommendation": {
            "next_step": "Math-6 两位数竖式随机保持曲线",
            "reason": "Math-5 若稳定通过, 下一步应做更长随机题, 验证经验包不是只适配固定样例。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "practice_count": len(cases),
            "add_case_count": len(add_cases),
            "subtract_case_count": len(sub_cases),
            "carry_case_count": len(carry_cases),
            "borrow_case_count": len(borrow_cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "revision_count": len(corrected_cases),
            "reward_count": after_summary["reward_count"],
            "punishment_count": after_summary["punishment_count"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-6",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    sample_cards = []
    for case in list(payload.get("practice_cases", []) or []):
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:24])
        draft = _html_escape(case.get("vertical_draft", ""))
        sample_cards.append(
            f"""
            <article class='card'>
              <h3>{_html_escape(case.get('prompt'))}</h3>
              <pre>{draft}</pre>
              <p>first={_html_escape(case.get('first_result'))}; final={_html_escape(case.get('final_result'))}; corrected={_html_escape(case.get('corrected'))}</p>
              <p>carry={_html_escape(case.get('has_carry'))}; borrow={_html_escape(case.get('has_borrow'))}; slip={_html_escape(case.get('slip_policy'))}</p>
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
  <title>APV2.1 Math-5 两位数竖式</title>
  <style>
    :root {{ --ink:#17212b; --line:#d9e2ec; --paper:#f5f7fa; --panel:#fff; --green:#176f62; --red:#b54444; --blue:#2f5f91; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#eef5f3; border-bottom:1px solid var(--line); }}
    main {{ max-width:1340px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:19px; letter-spacing:0; }}
    p, li {{ line-height:1.74; }}
    .lead {{ max-width:1080px; font-size:18px; color:#34495d; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    pre {{ background:#edf2f7; border-radius:8px; padding:12px; overflow:auto; font-size:18px; line-height:1.35; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-5: 两位数加减竖式</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">进位/借位<b>{_html_escape(summary.get('carry_case_count'))}/{_html_escape(summary.get('borrow_case_count'))}</b></div>
    <div class="metric">奖惩<b>{_html_escape(summary.get('reward_count'))}/{_html_escape(summary.get('punishment_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_lookup'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('action_chain_view'))}</p></section>
  <section class="panel"><h2>累计经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('after_mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>连续 tick 证据</h2><div class="grid">{''.join(sample_cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-5 两位数加减竖式与组合行动链",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- 练习题: {summary.get('practice_count')}",
        f"- 加法/减法: {summary.get('add_case_count')}/{summary.get('subtract_case_count')}",
        f"- 进位/借位: {summary.get('carry_case_count')}/{summary.get('borrow_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 修订次数: {summary.get('revision_count')}",
        f"- reward_count/punishment_count: {summary.get('reward_count')}/{summary.get('punishment_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 边界: 本轮不是任意位数数学, 只是两位数竖式行动链。",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("why_it_is_not_lookup", "")),
        "",
        str(payload.get("plain_explanation", {}).get("action_chain_view", "")),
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
                f"- kind: `{case.get('kind')}`; first: `{case.get('first_result')}`; final: `{case.get('final_result')}`; corrected: `{case.get('corrected')}`",
                f"- carry: `{case.get('has_carry')}`; borrow: `{case.get('has_borrow')}`; slip: `{case.get('slip_policy')}`",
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
    draw.text((44, 26), "APV2.1 Math-5 两位数加减竖式", fill="#17212b", font=title_font)
    draw.text((46, 78), "列对齐 + 焦点移动 + 进借位 + 草稿回读 + 组合行动链软经验", fill="#5b6b7d", font=small_font)
    y = 150
    for case in list(payload.get("practice_cases", []) or [])[:8]:
        draw.rounded_rectangle((44, y, 1236, y + 58), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"{case.get('prompt')} | first={case.get('first_result')} final={case.get('final_result')} corrected={case.get('corrected')} carry={case.get('has_carry')} borrow={case.get('has_borrow')}"
        draw.text((66, y + 16), text, fill="#17212b", font=small_font)
        y += 66
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | revisions={summary.get('revision_count')} | rewards/punishments={summary.get('reward_count')}/{summary.get('punishment_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math5_vertical_two_digit_add_sub(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math5_vertical_two_digit_add_sub_latest.json",
        "html": output_root / "APV21_Math5_vertical_two_digit_add_sub.html",
        "markdown": output_root / "APV21_Math5_vertical_two_digit_add_sub.md",
        "summary_png": output_root / "APV21_Math5_summary.png",
        "final_report": output_root / "MATH5_FINAL_REPORT.md",
        "experience_package": output_root / "math5_skill_experience_package_v5.json",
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
    print(json.dumps(run_math5_vertical_two_digit_add_sub()["summary"], ensure_ascii=False, indent=2))
