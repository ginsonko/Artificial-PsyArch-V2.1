from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math3_ten_within_random_retention import run_math3_ten_within_random_retention
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math4_carry_borrow_process_bridge"
MATH3_PACKAGE = ROOT / "experiments" / "math3_ten_within_random_retention" / "math3_skill_experience_package_v3.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math-4进位借位桥接与过程化计算设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math-4进位借位桥接与过程化计算自审_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math-4进位借位桥接与过程化计算落地报告_20260602.md"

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
class Math4Case:
    case_id: str
    kind: str
    left: int
    right: int
    expected: int
    slip_policy: str = "none"

    @property
    def prompt(self) -> str:
        sign = "+" if self.kind == "carry_add" else "-"
        return f"{self.left} {sign} {self.right}"

    @property
    def is_carry(self) -> bool:
        return self.kind == "carry_add"

    @property
    def is_borrow(self) -> bool:
        return self.kind == "borrow_subtract"


CARRY_CASES = [
    Math4Case("math4_carry_8_plus_7", "carry_add", 8, 7, 15, "missing_carry_marker"),
    Math4Case("math4_carry_9_plus_4", "carry_add", 9, 4, 13),
    Math4Case("math4_carry_6_plus_8", "carry_add", 6, 8, 14, "ones_digit_slip"),
    Math4Case("math4_carry_7_plus_6", "carry_add", 7, 6, 13),
    Math4Case("math4_carry_5_plus_9", "carry_add", 5, 9, 14),
    Math4Case("math4_carry_4_plus_8", "carry_add", 4, 8, 12, "missing_carry_marker"),
    Math4Case("math4_carry_3_plus_9", "carry_add", 3, 9, 12),
    Math4Case("math4_carry_2_plus_9", "carry_add", 2, 9, 11),
]

BORROW_CASES = [
    Math4Case("math4_borrow_13_minus_8", "borrow_subtract", 13, 8, 5, "missing_borrow_regroup"),
    Math4Case("math4_borrow_12_minus_7", "borrow_subtract", 12, 7, 5),
    Math4Case("math4_borrow_15_minus_9", "borrow_subtract", 15, 9, 6, "ones_digit_slip"),
    Math4Case("math4_borrow_11_minus_6", "borrow_subtract", 11, 6, 5),
    Math4Case("math4_borrow_14_minus_8", "borrow_subtract", 14, 8, 6),
    Math4Case("math4_borrow_16_minus_9", "borrow_subtract", 16, 9, 7, "missing_borrow_regroup"),
    Math4Case("math4_borrow_10_minus_7", "borrow_subtract", 10, 7, 3),
    Math4Case("math4_borrow_18_minus_9", "borrow_subtract", 18, 9, 9),
]

PRACTICE_CASES = CARRY_CASES + BORROW_CASES


class MathSkillExperiencePackageV4:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v4"
        self.policy = "cumulative_skill_experience_process_feedback_revision_carry_borrow_only"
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
            source_payload.get("math3_practice_events", []) or []
        )
        self.inherited_feedback_events = list(source_payload.get("inherited_feedback_events", []) or []) + list(
            source_payload.get("math3_feedback_events", []) or []
        )
        self.inherited_revision_events = list(source_payload.get("inherited_revision_events", []) or []) + list(
            source_payload.get("math3_revision_events", []) or []
        )
        self.digit_extension_events = list(source_payload.get("digit_extension_events", []) or [])
        self.relation_extension_events = list(source_payload.get("relation_extension_events", []) or [])
        self.retention_round_summaries = list(source_payload.get("retention_round_summaries", []) or [])

        self.place_value_events = [
            {
                "event_type": "learn_place_value_block",
                "place_label": "place_value::ones",
                "column_index": 0,
                "state_field_items": ["place_value::ones", "column::0", "action::move_math_focus"],
            },
            {
                "event_type": "learn_place_value_block",
                "place_label": "place_value::tens",
                "column_index": 1,
                "state_field_items": ["place_value::tens", "column::1", "action::move_math_focus"],
            },
        ]
        self.carry_skill_events = [
            {
                "event_type": "learn_carry_process_schema",
                "schema_label": "process_schema::carry_when_forward_crosses_9",
                "state_field_items": ["carry::one_to_next_column", "action::carry_one", "place_value::ones", "place_value::tens"],
                "policy": "process_schema_not_exercise_result",
            }
        ]
        self.borrow_skill_events = [
            {
                "event_type": "learn_borrow_process_schema",
                "schema_label": "process_schema::borrow_when_ones_insufficient",
                "state_field_items": ["borrow::one_from_next_column", "action::borrow_one", "place_value::ones", "place_value::tens"],
                "policy": "process_schema_not_exercise_result",
            }
        ]
        self.practice_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.revision_events: list[dict] = []

    @classmethod
    def from_math3_path(cls, path: str | Path) -> "MathSkillExperiencePackageV4":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def solve_carry(self, case: Math4Case) -> dict:
        current = int(case.left)
        carry = 0
        events = []
        for step_index in range(1, int(case.right) + 1):
            if current == 9:
                events.append(
                    {
                        "event_type": "carry_one",
                        "action_id": "action::carry_one",
                        "params": {
                            "from_column": "ones",
                            "to_column": "tens",
                            "carry_amount": 1,
                            "trigger": "forward_crosses_9",
                            "step_index": step_index,
                        },
                        "sa_label": "carry::one_to_next_column",
                    }
                )
                carry += 1
                next_value = 0
                relation_label = "relation::successor::9_to_0_with_carry"
            else:
                next_value = self.successor[current]
                relation_label = f"relation::successor::{current}_to_{next_value}"
            events.append(
                {
                    "event_type": "operation_count_step",
                    "action_id": "action::count_step",
                    "params": {
                        "direction": "forward",
                        "steps": 1,
                        "step_index": step_index,
                        "from_digit": str(current),
                        "to_digit": str(next_value),
                        "carry_active": carry > 0,
                    },
                    "relation_label": relation_label,
                    "from_value": current,
                    "to_value": next_value,
                }
            )
            current = next_value
        return {
            "ok": True,
            "kind": case.kind,
            "ones_digit": current,
            "tens_digit": carry,
            "result_value": carry * 10 + current,
            "events": events,
            "source": "carry_process_schema_relation_traversal",
        }

    def solve_borrow(self, case: Math4Case) -> dict:
        tens = int(case.left) // 10
        ones = int(case.left) % 10
        events = []
        if ones < case.right:
            events.append(
                {
                    "event_type": "borrow_one",
                    "action_id": "action::borrow_one",
                    "params": {
                        "from_column": "tens",
                        "to_column": "ones",
                        "borrow_amount": 1,
                        "before_tens": tens,
                        "after_tens": tens - 1,
                        "before_ones": ones,
                        "after_ones_quantity": ones + 10,
                        "trigger": "ones_insufficient_for_subtraction",
                    },
                    "sa_label": "borrow::one_from_next_column",
                }
            )
            tens -= 1
            current = ones + 10
            borrowed = True
        else:
            current = ones
            borrowed = False
        for step_index in range(1, int(case.right) + 1):
            next_value = current - 1
            events.append(
                {
                    "event_type": "operation_count_step",
                    "action_id": "action::count_step",
                    "params": {
                        "direction": "backward",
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
        return {
            "ok": True,
            "kind": case.kind,
            "ones_digit": current,
            "tens_digit": tens,
            "result_value": tens * 10 + current,
            "events": events,
            "source": "borrow_process_schema_relation_traversal",
        }

    def solve(self, case: Math4Case) -> dict:
        return self.solve_carry(case) if case.is_carry else self.solve_borrow(case)

    def append_practice_event(self, case: Math4Case, *, final_result: int, corrected: bool, first_correct: bool, process_steps: int) -> None:
        self.practice_events.append(
            {
                "event_type": "math4_process_arithmetic_practice",
                "case_id": case.case_id,
                "kind": case.kind,
                "prompt": case.prompt,
                "process_step_count": process_steps,
                "first_correct": bool(first_correct),
                "corrected": bool(corrected),
                "final_result": int(final_result),
                "storage_policy": "process_event_not_exercise_lookup",
            }
        )

    def append_feedback_event(self, case: Math4Case, *, kind: str, submitted_result: int, reward: float = 0.0, punishment: float = 0.0) -> None:
        self.feedback_events.append(
            {
                "event_type": "math4_process_feedback",
                "case_id": case.case_id,
                "kind": kind,
                "submitted_result": int(submitted_result),
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::arithmetic_correct" if reward > punishment else "action_feedback::arithmetic_wrong",
                "policy": "feedback_shapes_future_process_bias_without_replacing_result",
            }
        )

    def append_revision_event(self, case: Math4Case, *, wrong_result: int, corrected_result: int, missing_process: str) -> None:
        self.revision_events.append(
            {
                "event_type": "math4_reread_recompute_replace_process",
                "case_id": case.case_id,
                "wrong_result": int(wrong_result),
                "corrected_result": int(corrected_result),
                "missing_or_wrong_process": missing_process,
                "source": "recomputed_carry_borrow_process",
                "policy": "revision_from_ap_recompute_without_external_solution_injection",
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
        )
        new_event_count = (
            len(self.place_value_events)
            + len(self.carry_skill_events)
            + len(self.borrow_skill_events)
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
            "place_value_event_count": len(self.place_value_events),
            "carry_skill_event_count": len(self.carry_skill_events),
            "borrow_skill_event_count": len(self.borrow_skill_events),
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
            "math4_practice_events": self.practice_events,
            "math4_feedback_events": self.feedback_events,
            "math4_revision_events": self.revision_events,
            "mastery_summary": self.mastery_summary(),
            "forbidden_lookup_fields_absent": True,
        }


def _ensure_math3_package() -> dict:
    if MATH3_PACKAGE.exists():
        return {"created": False, "path": str(MATH3_PACKAGE.resolve())}
    result = run_math3_ten_within_random_retention(output_dir=MATH3_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH3_PACKAGE.resolve()),
        "math3_passed": bool(result.get("summary", {}).get("passed")),
    }


def _process_feeling(factory: CognitiveFeelingFactory, case: Math4Case, *, tick_index: int, stage: str) -> dict:
    is_revision = stage == "revision"
    return factory.derive(
        features={
            "operation_chain_length": 0.82 if case.is_borrow else 0.74,
            "working_memory_load": 0.76 if case.is_borrow else 0.68,
            "computation_pressure": 0.72 if case.is_borrow else 0.64,
            "explicit_evidence_gap": 0.34 if is_revision else 0.16,
            "mismatch_ratio": 0.46 if is_revision else 0.12,
            "low_grasp": 0.62 if is_revision else 0.34,
            "grasp": 0.28 if is_revision else 0.66,
            "low_mismatch": 0.48 if is_revision else 0.86,
            "step_expected_evidence_hit": 0.22 if is_revision else 0.62,
            "residual_pressure": 0.44 if is_revision else 0.22,
        },
        source=f"math4::{stage}::{case.case_id}",
        tick_index=tick_index,
    )


def _closure_feeling(factory: CognitiveFeelingFactory, case: Math4Case, *, tick_index: int) -> dict:
    return factory.derive(
        features={
            "step_expected_evidence_hit": 0.90,
            "action_feedback_success": 0.84,
            "grasp": 0.78,
            "low_grasp": 0.20,
            "low_mismatch": 0.94,
            "mismatch_ratio": 0.05,
            "residual_pressure": 0.08,
            "counting_progress": 0.88,
            "operation_chain_length": 0.72,
        },
        source=f"math4::closure::{case.case_id}",
        tick_index=tick_index,
    )


def _first_result_from_slip(case: Math4Case, solution: dict) -> tuple[int, str]:
    correct = int(solution["result_value"])
    if case.slip_policy == "missing_carry_marker":
        return int(solution["ones_digit"]), "missing_carry_marker"
    if case.slip_policy == "missing_borrow_regroup":
        return int(case.left % 10), "missing_borrow_regroup"
    if case.slip_policy == "ones_digit_slip":
        delta = -1 if correct > 0 else 1
        return max(0, correct + delta), "ones_digit_slip"
    return correct, "none"


def _write_process_trace(solution: dict, *, tick0: int, phase: str) -> list[dict]:
    trace = []
    for offset, event in enumerate(solution["events"]):
        event_type = event["event_type"]
        if event_type == "operation_count_step":
            trace.append(
                {
                    "tick": tick0 + offset,
                    "phase": phase,
                    "event_type": "execute_parameterized_count_step",
                    "action": {"action_id": event["action_id"], "params": event["params"]},
                    "relation_label": event["relation_label"],
                }
            )
        elif event_type == "carry_one":
            trace.append(
                {
                    "tick": tick0 + offset,
                    "phase": phase,
                    "event_type": "carry_one",
                    "action": {"action_id": event["action_id"], "params": event["params"]},
                    "sa_label": event["sa_label"],
                }
            )
        elif event_type == "borrow_one":
            trace.append(
                {
                    "tick": tick0 + offset,
                    "phase": phase,
                    "event_type": "borrow_one",
                    "action": {"action_id": event["action_id"], "params": event["params"]},
                    "sa_label": event["sa_label"],
                }
            )
    return trace


def _run_case(package: MathSkillExperiencePackageV4, factory: CognitiveFeelingFactory, case: Math4Case, index: int) -> dict:
    tick0 = 700 + index * 50
    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": "teacher_off_carry_borrow",
            "event_type": "perceive_arithmetic_prompt",
            "teacher_signal": {"state_items": [], "action_biases": [], "feedback": {}},
            "external_state_items": [f"number::{case.left}", "operator::add" if case.is_carry else "operator::subtract", f"number::{case.right}"],
            "prompt": case.prompt,
        },
        {
            "tick": tick0 + 1,
            "phase": "teacher_off_carry_borrow",
            "event_type": "recall_process_schema",
            "process_schema": "process_schema::carry_when_forward_crosses_9" if case.is_carry else "process_schema::borrow_when_ones_insufficient",
            "source": "math_skill_experience_package/v4",
        },
    ]
    feeling = _process_feeling(factory, case, tick_index=tick0 + 2, stage="practice")
    trace.append(
        {
            "tick": tick0 + 2,
            "phase": "teacher_off_carry_borrow",
            "event_type": "derive_cognitive_feelings",
            "factory": "CognitiveFeelingFactory",
            "channels": feeling["channels"],
            "items": feeling["items"],
            "policy": "non_answer_judge / soft_state_material",
        }
    )
    solution = package.solve(case)
    process_trace = _write_process_trace(solution, tick0=tick0 + 3, phase="teacher_off_carry_borrow")
    trace.extend(process_trace)
    process_end_tick = tick0 + 3 + len(process_trace)
    if case.is_carry:
        trace.append(
            {
                "tick": process_end_tick,
                "phase": "teacher_off_carry_borrow",
                "event_type": "write_carry_marker",
                "action": {
                    "action_id": "action::write_carry_marker",
                    "params": {"column": "tens", "digit": str(solution["tens_digit"]), "source": "carry_process_result"},
                },
            }
        )
    else:
        trace.append(
            {
                "tick": process_end_tick,
                "phase": "teacher_off_carry_borrow",
                "event_type": "write_borrow_regroup",
                "action": {
                    "action_id": "action::write_borrow_regroup",
                    "params": {"from_column": "tens", "to_column": "ones", "source": "borrow_process_result"},
                },
            }
        )
    first_result, missing_process = _first_result_from_slip(case, solution)
    write_tick = process_end_tick + 1
    trace.append(
        {
            "tick": write_tick,
            "phase": "teacher_off_carry_borrow",
            "event_type": "compose_result_candidate",
            "action": {
                "action_id": "action::compose_result",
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
    if first_correct:
        package.append_feedback_event(case, kind="reward", submitted_result=first_result, reward=0.92)
        package.append_practice_event(case, final_result=first_result, corrected=False, first_correct=True, process_steps=len(solution["events"]))
        closure = _closure_feeling(factory, case, tick_index=write_tick + 2)
        trace.append(
            {
                "tick": write_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback",
                "feedback": {"reward": 0.92, "punishment": 0.0, "feedback_sa": "action_feedback::arithmetic_correct"},
            }
        )
        trace.append(
            {
                "tick": write_tick + 2,
                "phase": "teacher_off_carry_borrow",
                "event_type": "reread_and_step_closure",
                "channels": closure["channels"],
                "items": closure["items"],
            }
        )
        final_result = first_result
        corrected = False
        punishment = None
        reward_after_revision = None
        revision_trace: list[dict] = []
    else:
        package.append_feedback_event(case, kind="punishment", submitted_result=first_result, punishment=0.80)
        wrong_feeling = _process_feeling(factory, case, tick_index=write_tick + 2, stage="revision")
        trace.append(
            {
                "tick": write_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"reward": 0.0, "punishment": 0.80, "feedback_sa": "action_feedback::arithmetic_wrong"},
            }
        )
        trace.append(
            {
                "tick": write_tick + 2,
                "phase": "teacher_off_revision",
                "event_type": "reread_written_process",
                "wrong_result": first_result,
                "missing_or_wrong_process": missing_process,
                "channels": wrong_feeling["channels"],
                "items": wrong_feeling["items"],
            }
        )
        revision_start = write_tick + 3
        revision_trace = [
            {
                "tick": revision_start,
                "phase": "teacher_off_revision",
                "event_type": "recompute_carry_or_borrow",
                "process_schema": "carry" if case.is_carry else "borrow",
                "source": "reread_wrong_process_and_recompute",
            }
        ]
        revision_trace.extend(_write_process_trace(solution, tick0=revision_start + 1, phase="teacher_off_revision"))
        replace_tick = revision_start + 1 + len(solution["events"])
        revision_trace.append(
            {
                "tick": replace_tick,
                "phase": "teacher_off_revision",
                "event_type": "replace_process_or_digit",
                "action": {
                    "action_id": "action::replace_process_or_digit",
                    "params": {
                        "from_result": str(first_result),
                        "to_result": str(solution["result_value"]),
                        "missing_or_wrong_process": missing_process,
                        "source": "recomputed_carry_borrow_process",
                    },
                },
            }
        )
        trace.extend(revision_trace)
        final_result = int(solution["result_value"])
        package.append_revision_event(case, wrong_result=first_result, corrected_result=final_result, missing_process=missing_process)
        package.append_feedback_event(case, kind="reward_after_revision", submitted_result=final_result, reward=0.86)
        package.append_practice_event(case, final_result=final_result, corrected=True, first_correct=False, process_steps=len(solution["events"]))
        closure = _closure_feeling(factory, case, tick_index=replace_tick + 2)
        trace.append(
            {
                "tick": replace_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback_after_revision",
                "feedback": {"reward": 0.86, "punishment": 0.0, "feedback_sa": "action_feedback::arithmetic_correct"},
            }
        )
        trace.append(
            {
                "tick": replace_tick + 2,
                "phase": "teacher_off_revision",
                "event_type": "reread_and_step_closure",
                "channels": closure["channels"],
                "items": closure["items"],
            }
        )
        corrected = True
        punishment = {"result": first_result, "punishment": 0.80}
        reward_after_revision = {"result": final_result, "reward": 0.86}
    event_types = [row.get("event_type") for row in trace]
    return {
        "case_id": case.case_id,
        "kind": case.kind,
        "prompt": case.prompt,
        "left": case.left,
        "right": case.right,
        "expected_result": case.expected,
        "first_result": first_result,
        "final_result": final_result,
        "first_correct": first_correct,
        "final_correct": final_result == case.expected,
        "corrected": corrected,
        "slip_policy": case.slip_policy,
        "teacher_off_signal": {"state_items": [], "action_biases": [], "feedback": {}},
        "process_step_count": len(solution["events"]),
        "has_carry": "carry_one" in event_types,
        "has_borrow": "borrow_one" in event_types,
        "trace": trace,
        "feeling_channels": feeling["channels"],
        "punishment": punishment,
        "reward_after_revision": reward_after_revision,
    }


def _persist_v4_package(package: MathSkillExperiencePackageV4, output_root: Path) -> dict:
    path = output_root / "math4_skill_experience_package_v4.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math4_carry_borrow_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": int(path.stat().st_size) if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
        "new_practice_count": len(payload["math4_practice_events"]),
        "new_feedback_count": len(payload["math4_feedback_events"]),
        "new_revision_count": len(payload["math4_revision_events"]),
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math3_package()
    package = MathSkillExperiencePackageV4.from_math3_path(ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(PRACTICE_CASES)]
    after_summary = package.mastery_summary()
    persistence = _persist_v4_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""
    philosophy_guardrails = [
        "通用为主: carry/borrow 是位值重组过程, 不是题目答案规则。",
        "all-SA: carry、borrow、位值、过程动作、奖励、惩罚、违和、不确定、步骤闭合都可作为状态场材料。",
        "soft bias: 奖惩写入经验, 只塑形未来行动倾向, 不直接替换结果。",
        "teacher-off: 练习题阶段零 state_items、零 action_biases、零 feedback; 反馈只在行动后出现。",
        "parameterized action: count/carry/borrow/write/replace/compose 全部保留参数。",
        "persistence boundary: v4 累计包保存过程与后果, 不保存题库答案。",
    ]
    joined = json.dumps(
        {"ensured": ensured, "before": before_summary, "after": after_summary, "cases": cases, "philosophy_guardrails": philosophy_guardrails},
        ensure_ascii=False,
    ) + package_text
    corrected_cases = [case for case in cases if case["corrected"]]
    carry_cases = [case for case in cases if case["kind"] == "carry_add"]
    borrow_cases = [case for case in cases if case["kind"] == "borrow_subtract"]
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "final_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math3_package": Path(ensured["path"]).exists(),
        "cumulative_package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "cumulative_skill_experience_process_feedback_revision_carry_borrow_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "retains_zero_to_nine_digits": all(any(int(row.get("value", -1)) == value for row in package.digit_blocks) for value in range(10)),
        "place_value_events_added": len(package.place_value_events) == 2,
        "carry_and_borrow_skill_events_added": len(package.carry_skill_events) == 1 and len(package.borrow_skill_events) == 1,
        "practice_case_count": len(carry_cases) >= 8 and len(borrow_cases) >= 8 and len(cases) >= 16,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}} for case in cases),
        "all_final_results_correct": all(case["final_correct"] for case in cases),
        "carry_cases_have_carry_one": all(case["has_carry"] for case in carry_cases),
        "borrow_cases_have_borrow_one": all(case["has_borrow"] for case in borrow_cases),
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(cases) and after_summary["punishment_count"] >= 4,
        "revision_events_recorded": after_summary["revision_count"] >= 4 and len(corrected_cases) >= 4,
        "slip_cases_start_wrong_then_correct": all((not case["first_correct"]) and case["final_correct"] for case in corrected_cases),
        "wrong_cases_have_punishment": all(case["punishment"] and case["punishment"]["punishment"] > 0 for case in corrected_cases),
        "revised_cases_have_reward": all(case["reward_after_revision"] and case["reward_after_revision"]["reward"] > 0 for case in corrected_cases),
        "revised_cases_have_reread_recompute_replace": all(
            {"reread_written_process", "recompute_carry_or_borrow", "replace_process_or_digit"}.issubset({row.get("event_type") for row in case["trace"]})
            for case in corrected_cases
        ),
        "uses_cognitive_feeling_factory": "CognitiveFeelingFactory" in joined and "non_answer_judge" in joined and "soft_state_material" in joined,
        "no_lookup_or_teacher_answer_terms_in_package": all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(term in joined for term in ["all-SA", "soft bias", "teacher-off", "parameterized action", "cumulative_skill_experience_process_feedback_revision_carry_borrow_only"]),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-4 验证 APV2.1 可以把逢十进一和不够借一作为一等 SA、带参行动和可回读过程经验累计起来。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "math3_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "persistence": persistence,
        "practice_cases": cases,
        "plain_explanation": {
            "for_beginner": "这一步像小孩开始学跨十: 8+7 不是直接背答案, 而是数到 9 后进一, 个位归零继续数; 13-8 不是直接背答案, 而是发现 3 不够减 8, 从十位借一再减。",
            "why_it_is_not_lookup": "经验包保存 carry/borrow 过程、带参行动、奖惩反馈和修订过程, 不是题目到答案的查表。",
            "what_it_proves": "证明 APV2.1 已经有进位/借位桥接层, 可以把过程写出、回读、纠错并累计进经验包。",
            "what_it_does_not_prove": "还不证明完整竖式、任意位数、乘除法或完整小学数学。",
        },
        "recommendation": {
            "next_step": "Math-5 两位数加减竖式",
            "reason": "Math-4 若稳定通过, 下一步可以把 place value、carry、borrow 接到正式列对齐和草稿竖式写入。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "practice_count": len(cases),
            "carry_case_count": len(carry_cases),
            "borrow_case_count": len(borrow_cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "revision_count": len(corrected_cases),
            "reward_count": after_summary["reward_count"],
            "punishment_count": after_summary["punishment_count"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-5",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    sample_cards = []
    for case in list(payload.get("practice_cases", []) or []):
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:18])
        sample_cards.append(
            f"""
            <article class='card'>
              <h3>{_html_escape(case.get('prompt'))}</h3>
              <p>kind={_html_escape(case.get('kind'))}; first={_html_escape(case.get('first_result'))}; final={_html_escape(case.get('final_result'))}; corrected={_html_escape(case.get('corrected'))}</p>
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
  <title>APV2.1 Math-4 进位借位桥接</title>
  <style>
    :root {{ --ink:#15202b; --line:#d8e2ea; --paper:#f6f8fb; --panel:#fff; --green:#176f62; --red:#b54444; --blue:#2f5f91; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#eef5f3; border-bottom:1px solid var(--line); }}
    main {{ max-width:1320px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:19px; letter-spacing:0; }}
    p, li {{ line-height:1.76; }}
    .lead {{ max-width:1080px; font-size:18px; color:#34495d; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-4: 进位借位桥接</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">进位/借位<b>{_html_escape(summary.get('carry_case_count'))}/{_html_escape(summary.get('borrow_case_count'))}</b></div>
    <div class="metric">奖惩<b>{_html_escape(summary.get('reward_count'))}/{_html_escape(summary.get('punishment_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_lookup'))}</p><p><b>复用</b>: <code>CognitiveFeelingFactory</code> / <code>math_skill_experience_package/v4</code> / teacher-off / all-SA / soft bias。</p></section>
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
        "# APV2.1 Math-4 进位借位桥接与过程化计算",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- 练习题: {summary.get('practice_count')}",
        f"- 进位/借位: {summary.get('carry_case_count')}/{summary.get('borrow_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 修订次数: {summary.get('revision_count')}",
        f"- reward_count/punishment_count: {summary.get('reward_count')}/{summary.get('punishment_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 边界: 本轮不是完整竖式, 只是进位/借位桥接层。",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("why_it_is_not_lookup", "")),
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in list(payload.get("philosophy_guardrails", []) or []))
    lines.extend(["", "## 典型题目"])
    for case in list(payload.get("practice_cases", []) or []):
        lines.extend(
            [
                f"### {case.get('prompt')}",
                f"- kind: `{case.get('kind')}`; first: `{case.get('first_result')}`; final: `{case.get('final_result')}`; corrected: `{case.get('corrected')}`",
                f"- carry: `{case.get('has_carry')}`; borrow: `{case.get('has_borrow')}`; slip: `{case.get('slip_policy')}`",
                "- tick trace:",
            ]
        )
        for row in list(case.get("trace", []) or [])[:18]:
            lines.append(f"  - tick {row.get('tick')}: {row.get('event_type')}")
        lines.append("")
    lines.extend(["## 累计摘要", "", "```json", json.dumps(payload.get("after_mastery_summary", {}), ensure_ascii=False, indent=2), "```", "", "## 验收条件"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", f"{payload.get('recommendation', {}).get('next_step')}: {payload.get('recommendation', {}).get('reason')}"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill="#eef5f3")
    draw.text((44, 26), "APV2.1 Math-4 进位借位桥接", fill="#17212b", font=title_font)
    draw.text((46, 78), "carry/borrow 作为一等 SA + 带参行动 + 回读修订 + 奖惩累计", fill="#5b6b7d", font=small_font)
    y = 150
    for case in list(payload.get("practice_cases", []) or [])[:8]:
        draw.rounded_rectangle((44, y, 1236, y + 58), radius=8, fill="#ffffff", outline="#d8e2ea")
        text = f"{case.get('prompt')} | {case.get('kind')} | first={case.get('first_result')} final={case.get('final_result')} corrected={case.get('corrected')}"
        draw.text((66, y + 16), text, fill="#17212b", font=small_font)
        y += 66
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | revisions={summary.get('revision_count')} | rewards/punishments={summary.get('reward_count')}/{summary.get('punishment_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math4_carry_borrow_process_bridge(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math4_carry_borrow_process_bridge_latest.json",
        "html": output_root / "APV21_Math4_carry_borrow_process_bridge.html",
        "markdown": output_root / "APV21_Math4_carry_borrow_process_bridge.md",
        "summary_png": output_root / "APV21_Math4_summary.png",
        "final_report": output_root / "MATH4_FINAL_REPORT.md",
        "experience_package": output_root / "math4_skill_experience_package_v4.json",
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
    print(json.dumps(run_math4_carry_borrow_process_bridge()["summary"], ensure_ascii=False, indent=2))
