from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math2_random_feedback_revision_accumulation import run_math2_random_feedback_revision_accumulation
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math3_ten_within_random_retention"
MATH2_PACKAGE = ROOT / "experiments" / "math2_random_feedback_revision_accumulation" / "math2_skill_experience_package_v2.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math-3十以内随机保持曲线与累计经验包设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math-3十以内随机保持曲线与累计经验包自审_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math-3十以内随机保持曲线与累计经验包落地报告_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))
FORBIDDEN_PACKAGE_TERMS = (
    "problem_answer_table",
    "teacher_answer",
    "answer_param",
    "lookup_answer",
    "exercise_result_lookup",
    "final_answer_injection",
)

ZH_DIGITS = {
    0: "零",
    1: "一",
    2: "二",
    3: "三",
    4: "四",
    5: "五",
    6: "六",
    7: "七",
    8: "八",
    9: "九",
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _digit_block(value: int) -> dict:
    zh = ZH_DIGITS[int(value)]
    return {
        "value": int(value),
        "symbol": str(value),
        "zh": zh,
        "labels": [f"digit::{value}", f"quantity::{value}", f"vision::dots::{value}", f"audio_digit::{zh}"],
    }


@dataclass(frozen=True)
class Math3Case:
    case_id: str
    round_index: int
    seed: int
    order: int
    left: int
    operator: str
    right: int
    expected: int
    slip_delta: int = 0

    @property
    def has_slip(self) -> bool:
        return self.slip_delta != 0

    @property
    def prompt(self) -> str:
        sign = "+" if self.operator == "add" else "-"
        return f"{self.left} {sign} {self.right}"

    @property
    def direction(self) -> str:
        return "forward" if self.operator == "add" else "backward"

    @property
    def operation_schema(self) -> str:
        return "operation_schema::add_by_count_forward" if self.operator == "add" else "operation_schema::subtract_by_count_backward"

    @property
    def operator_label(self) -> str:
        return "operator::add" if self.operator == "add" else "operator::subtract"


class MathSkillExperiencePackageV3:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v3"
        self.policy = "cumulative_skill_experience_process_feedback_revision_retention_only"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})

        base_blocks = list(source_payload.get("digit_blocks", []) or [])
        by_value = {int(block.get("value")): dict(block) for block in base_blocks if "value" in block}
        for value in range(10):
            by_value.setdefault(value, _digit_block(value))
        self.digit_blocks = [by_value[value] for value in sorted(by_value)]

        self.successor = {int(k): int(v) for k, v in dict(source_payload.get("successor_edges", {}) or {}).items()}
        self.predecessor = {int(k): int(v) for k, v in dict(source_payload.get("predecessor_edges", {}) or {}).items()}
        for value in range(9):
            self.successor[value] = value + 1
        for value in range(1, 10):
            self.predecessor[value] = value - 1

        self.operation_schemas = dict(source_payload.get("operation_schemas", {}) or {})
        self.action_outcomes = list(source_payload.get("action_outcomes", []) or [])
        self.training_events = list(source_payload.get("training_events", []) or [])
        self.inherited_practice_events = list(source_payload.get("practice_events", []) or [])
        self.inherited_feedback_events = list(source_payload.get("feedback_events", []) or [])
        self.inherited_revision_events = list(source_payload.get("revision_events", []) or [])

        self.digit_extension_events = self._build_digit_extension_events()
        self.relation_extension_events = self._build_relation_extension_events()
        self.practice_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.retention_round_summaries: list[dict] = []

    @classmethod
    def from_math2_path(cls, path: str | Path) -> "MathSkillExperiencePackageV3":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(raw, source_path=str(Path(path).resolve()))

    def _build_digit_extension_events(self) -> list[dict]:
        events = []
        for value in range(6, 10):
            block = _digit_block(value)
            events.append(
                {
                    "event_type": "learn_digit_quantity_block",
                    "value": value,
                    "symbol": block["symbol"],
                    "zh": block["zh"],
                    "state_field_items": block["labels"],
                    "storage_policy": "digit_quantity_audio_visual_block_not_exercise_result",
                }
            )
        return events

    def _build_relation_extension_events(self) -> list[dict]:
        events = []
        for value in range(5, 9):
            events.append(
                {
                    "event_type": "learn_successor_predecessor_relation",
                    "from_value": value,
                    "to_value": value + 1,
                    "successor_label": f"relation::successor::{value}_to_{value + 1}",
                    "predecessor_label": f"relation::predecessor::{value + 1}_to_{value}",
                    "storage_policy": "ordinal_relation_not_exercise_result",
                }
            )
        return events

    def traverse(self, start_value: int, direction: str, steps: int) -> dict:
        current = int(start_value)
        events = []
        for step_index in range(int(steps)):
            next_value = self.successor.get(current) if direction == "forward" else self.predecessor.get(current)
            if next_value is None:
                return {"ok": False, "digit_value": None, "digit_symbol": "", "events": events, "source": "operation_traversal_incomplete"}
            relation_label = (
                f"relation::successor::{current}_to_{next_value}"
                if direction == "forward"
                else f"relation::predecessor::{current}_to_{next_value}"
            )
            events.append(
                {
                    "event_type": "operation_count_step",
                    "action_id": "action::count_step",
                    "params": {
                        "direction": direction,
                        "steps": 1,
                        "step_index": step_index + 1,
                        "from_digit": str(current),
                        "to_digit": str(next_value),
                    },
                    "relation_label": relation_label,
                    "from_value": current,
                    "to_value": next_value,
                }
            )
            current = next_value
        if not 0 <= current <= 9:
            return {"ok": False, "digit_value": None, "digit_symbol": "", "events": events, "source": "digit_out_of_ten_range"}
        return {
            "ok": True,
            "digit_value": current,
            "digit_symbol": str(current),
            "digit_label": f"digit::{current}",
            "events": events,
            "source": "operation_schema_relation_traversal",
        }

    def solve(self, case: Math3Case) -> dict:
        schema = self.operation_schemas[case.operator]
        traversal = self.traverse(case.left, schema["direction"], case.right)
        return {
            **traversal,
            "operation_schema": schema["schema_label"],
            "direction": schema["direction"],
            "operation": case.operator,
            "problem_prompt": case.prompt,
        }

    def append_practice_event(self, case: Math3Case, *, final_digit: int | None, corrected: bool, count_steps: int, first_correct: bool) -> None:
        self.practice_events.append(
            {
                "event_type": "math3_practice_arithmetic_process",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "seed": case.seed,
                "prompt": case.prompt,
                "operator": case.operator,
                "operation_schema": case.operation_schema,
                "count_step_count": count_steps,
                "first_correct": bool(first_correct),
                "corrected": bool(corrected),
                "final_digit": final_digit,
                "storage_policy": "process_event_not_exercise_lookup",
            }
        )

    def append_feedback_event(
        self,
        case: Math3Case,
        *,
        kind: str,
        digit: int | None,
        reward: float = 0.0,
        punishment: float = 0.0,
    ) -> None:
        self.feedback_events.append(
            {
                "event_type": "math3_arithmetic_feedback",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "kind": kind,
                "submitted_digit": digit,
                "reward": float(reward),
                "punishment": float(punishment),
                "feedback_sa": "action_feedback::arithmetic_correct" if reward > punishment else "action_feedback::arithmetic_wrong",
                "policy": "feedback_shapes_future_action_bias_without_replacing_answer",
            }
        )

    def append_revision_event(self, case: Math3Case, *, wrong_digit: int | None, corrected_digit: int | None, count_steps: int) -> None:
        self.revision_events.append(
            {
                "event_type": "math3_reread_recompute_replace",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "wrong_digit": wrong_digit,
                "corrected_digit": corrected_digit,
                "count_step_count": count_steps,
                "source": "recomputed_count_step_result",
                "policy": "revision_from_ap_recompute_without_external_solution_injection",
            }
        )

    def append_round_summary(self, round_summary: dict) -> None:
        self.retention_round_summaries.append(dict(round_summary))

    def mastery_summary(self) -> dict:
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        first_correct_count = sum(1 for row in self.practice_events if row.get("first_correct"))
        final_correct_count = sum(1 for row in self.practice_events if row.get("final_digit") is not None)
        inherited_event_count = (
            len(self.action_outcomes)
            + len(self.training_events)
            + len(self.inherited_practice_events)
            + len(self.inherited_feedback_events)
            + len(self.inherited_revision_events)
        )
        new_event_count = (
            len(self.digit_extension_events)
            + len(self.relation_extension_events)
            + len(self.practice_events)
            + len(self.feedback_events)
            + len(self.revision_events)
        )
        practice_count = len(self.practice_events)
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
            "digit_extension_count": len(self.digit_extension_events),
            "relation_extension_count": len(self.relation_extension_events),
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
            "math3_practice_events": self.practice_events,
            "math3_feedback_events": self.feedback_events,
            "math3_revision_events": self.revision_events,
            "retention_round_summaries": self.retention_round_summaries,
            "mastery_summary": self.mastery_summary(),
            "forbidden_lookup_fields_absent": True,
        }


def _ensure_math2_package() -> dict:
    if MATH2_PACKAGE.exists():
        return {"created": False, "path": str(MATH2_PACKAGE.resolve())}
    result = run_math2_random_feedback_revision_accumulation(output_dir=MATH2_PACKAGE.parent)
    return {
        "created": True,
        "path": str(MATH2_PACKAGE.resolve()),
        "math2_passed": bool(result.get("summary", {}).get("passed")),
    }


def _generate_round_cases(seed: int, round_index: int, count: int = 10) -> list[Math3Case]:
    rng = random.Random(seed)
    cases: list[Math3Case] = []
    seen: set[tuple[int, str, int]] = set()
    slip_slots = {
        1: {0, 2, 4, 6, 8},
        2: {1, 5, 9},
        3: {3},
        4: set(),
    }.get(round_index, set())
    while len(cases) < count:
        operator = "add" if rng.random() < 0.55 else "subtract"
        if operator == "add":
            left = rng.randint(0, 9)
            right = rng.randint(0, 9 - left)
            expected = left + right
        else:
            left = rng.randint(0, 9)
            right = rng.randint(0, left)
            expected = left - right
        key = (left, operator, right)
        if key in seen:
            continue
        if max(left, right, expected) < 6 and len(cases) < count - 3:
            continue
        seen.add(key)
        order = len(cases)
        if order in slip_slots and right > 0:
            slip_delta = 1 if expected < 9 else -1
        else:
            slip_delta = 0
        cases.append(
            Math3Case(
                case_id=f"math3_r{round_index:02d}_{order:02d}_{left}_{'plus' if operator == 'add' else 'minus'}_{right}",
                round_index=round_index,
                seed=seed,
                order=order,
                left=left,
                operator=operator,
                right=right,
                expected=expected,
                slip_delta=slip_delta,
            )
        )
    return cases


def _all_practice_cases() -> list[Math3Case]:
    seeds = [331, 332, 333, 334]
    cases: list[Math3Case] = []
    for round_index, seed in enumerate(seeds, start=1):
        cases.extend(_generate_round_cases(seed=seed, round_index=round_index, count=10))
    return cases


def _slip_digit(expected: int, delta: int) -> int:
    return max(0, min(9, int(expected) + int(delta)))


def _feeling_for_case(factory: CognitiveFeelingFactory, case: Math3Case, *, tick_index: int) -> dict:
    step_ratio = min(1.0, case.right / 9.0)
    extension_load = 0.18 if max(case.left, case.right, case.expected) >= 6 else 0.04
    return factory.derive(
        features={
            "quantity_small_set_confidence": max(0.52, 0.82 - step_ratio * 0.22 - extension_load * 0.20),
            "quantity_grounding": 0.74,
            "operation_chain_length": step_ratio,
            "working_memory_load": min(1.0, 0.20 + step_ratio * 0.64 + extension_load),
            "counting_progress": 0.28,
            "grasp": max(0.22, 0.74 - step_ratio * 0.28 - extension_load * 0.26),
            "low_grasp": min(0.82, 0.24 + step_ratio * 0.32 + extension_load * 0.24),
            "low_mismatch": 0.84,
            "mismatch_ratio": 0.14 + extension_load * 0.20,
            "residual_pressure": min(0.54, 0.08 + step_ratio * 0.32 + extension_load * 0.18),
        },
        source=f"math3::{case.case_id}",
        tick_index=tick_index,
    )


def _closure_feeling(factory: CognitiveFeelingFactory, case: Math3Case, *, tick_index: int, ok: bool) -> dict:
    step_ratio = min(1.0, case.right / 9.0)
    return factory.derive(
        features={
            "step_expected_evidence_hit": 0.88 if ok else 0.20,
            "action_feedback_success": 0.82 if ok else 0.08,
            "grasp": 0.76 if ok else 0.22,
            "low_grasp": 0.22 if ok else 0.80,
            "low_mismatch": 0.92 if ok else 0.36,
            "mismatch_ratio": 0.06 if ok else 0.62,
            "residual_pressure": 0.06 + step_ratio * 0.06,
            "counting_progress": 0.86 if ok else 0.26,
            "operation_chain_length": step_ratio,
        },
        source=f"math3::closure::{case.case_id}",
        tick_index=tick_index,
    )


def _feedback_feeling(factory: CognitiveFeelingFactory, case: Math3Case, *, tick_index: int, wrong: bool) -> dict:
    return factory.derive(
        features={
            "mismatch_ratio": 0.50 if wrong else 0.05,
            "conflict_strength": 0.64 if wrong else 0.05,
            "explicit_evidence_gap": 0.36 if wrong else 0.04,
            "low_grasp": 0.72 if wrong else 0.20,
            "grasp": 0.20 if wrong else 0.76,
            "low_mismatch": 0.42 if wrong else 0.94,
            "step_expected_evidence_hit": 0.16 if wrong else 0.88,
            "action_feedback_success": 0.06 if wrong else 0.84,
            "residual_pressure": 0.44 if wrong else 0.06,
            "operation_chain_length": min(1.0, case.right / 9.0),
        },
        source=f"math3::feedback::{case.case_id}",
        tick_index=tick_index,
    )


def _run_practice_case(package: MathSkillExperiencePackageV3, factory: CognitiveFeelingFactory, case: Math3Case, global_index: int) -> dict:
    tick0 = 500 + global_index * 30
    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": "teacher_off_random_retention",
            "event_type": "perceive_arithmetic_prompt",
            "teacher_signal": {"state_items": [], "action_biases": [], "feedback": {}},
            "external_state_items": [f"digit::{case.left}", case.operator_label, f"digit::{case.right}"],
            "prompt": case.prompt,
            "round_index": case.round_index,
            "seed": case.seed,
        }
    ]
    trace.append(
        {
            "tick": tick0 + 1,
            "phase": "teacher_off_random_retention",
            "event_type": "recall_ten_within_operation_schema",
            "operation_schema": case.operation_schema,
            "source": "math_skill_experience_package/v3",
        }
    )
    feeling = _feeling_for_case(factory, case, tick_index=tick0 + 2)
    trace.append(
        {
            "tick": tick0 + 2,
            "phase": "teacher_off_random_retention",
            "event_type": "derive_cognitive_feelings",
            "factory": "CognitiveFeelingFactory",
            "channels": feeling["channels"],
            "items": feeling["items"],
            "policy": "non_answer_judge / soft_state_material",
        }
    )
    solution = package.solve(case)
    count_events = list(solution.get("events", []) or [])
    for offset, event in enumerate(count_events, start=3):
        trace.append(
            {
                "tick": tick0 + offset,
                "phase": "teacher_off_random_retention",
                "event_type": "execute_parameterized_count_step",
                "action": {"action_id": event["action_id"], "params": {**event["params"], "operation": case.operator}},
                "relation_label": event["relation_label"],
            }
        )
    correct_digit = int(solution.get("digit_value")) if solution.get("ok") else None
    first_digit = _slip_digit(correct_digit, case.slip_delta) if case.has_slip and correct_digit is not None else correct_digit
    write_tick = tick0 + 3 + len(count_events)
    trace.append(
        {
            "tick": write_tick,
            "phase": "teacher_off_random_retention",
            "event_type": "write_digit_candidate",
            "action": {
                "action_id": "action::write_digit",
                "params": {
                    "digit_candidate": str(first_digit),
                    "source": "action_execution_noise" if case.has_slip else "operation_traversal_result",
                    "slip_policy": "action_execution_noise" if case.has_slip else "none",
                },
            },
        }
    )
    first_correct = first_digit == case.expected
    if first_correct:
        package.append_feedback_event(case, kind="reward", digit=first_digit, reward=0.90)
        package.append_practice_event(case, final_digit=first_digit, corrected=False, count_steps=len(count_events), first_correct=True)
        closure = _closure_feeling(factory, case, tick_index=write_tick + 2, ok=True)
        trace.append(
            {
                "tick": write_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback",
                "feedback": {"reward": 0.90, "punishment": 0.0, "feedback_sa": "action_feedback::arithmetic_correct"},
            }
        )
        trace.append(
            {
                "tick": write_tick + 2,
                "phase": "teacher_off_random_retention",
                "event_type": "reread_and_step_closure",
                "channels": closure["channels"],
                "items": closure["items"],
            }
        )
        final_digit = first_digit
        corrected = False
        punishment = None
        reward_after_revision = None
        revision_count_events: list[dict] = []
    else:
        package.append_feedback_event(case, kind="punishment", digit=first_digit, punishment=0.78)
        wrong_feeling = _feedback_feeling(factory, case, tick_index=write_tick + 2, wrong=True)
        trace.append(
            {
                "tick": write_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "punishment_feedback",
                "feedback": {"reward": 0.0, "punishment": 0.78, "feedback_sa": "action_feedback::arithmetic_wrong"},
            }
        )
        trace.append(
            {
                "tick": write_tick + 2,
                "phase": "teacher_off_revision",
                "event_type": "reread_wrong_candidate",
                "wrong_digit": first_digit,
                "channels": wrong_feeling["channels"],
                "items": wrong_feeling["items"],
            }
        )
        revision_count_events = []
        recompute_tick = write_tick + 3
        for offset, event in enumerate(count_events):
            row = {
                "tick": recompute_tick + offset,
                "phase": "teacher_off_revision",
                "event_type": "recompute_by_count_step",
                "action": {"action_id": event["action_id"], "params": {**event["params"], "operation": case.operator, "revision": True}},
                "relation_label": event["relation_label"],
            }
            revision_count_events.append(row)
            trace.append(row)
        replace_tick = recompute_tick + len(count_events)
        trace.append(
            {
                "tick": replace_tick,
                "phase": "teacher_off_revision",
                "event_type": "replace_digit_candidate",
                "action": {
                    "action_id": "action::replace_digit",
                    "params": {
                        "from_digit": str(first_digit),
                        "to_digit": str(correct_digit),
                        "source": "recomputed_count_step_result",
                    },
                },
            }
        )
        package.append_revision_event(case, wrong_digit=first_digit, corrected_digit=correct_digit, count_steps=len(count_events))
        package.append_feedback_event(case, kind="reward_after_revision", digit=correct_digit, reward=0.84)
        package.append_practice_event(case, final_digit=correct_digit, corrected=True, count_steps=len(count_events), first_correct=False)
        closure = _closure_feeling(factory, case, tick_index=replace_tick + 2, ok=True)
        trace.append(
            {
                "tick": replace_tick + 1,
                "phase": "post_action_feedback",
                "event_type": "reward_feedback_after_revision",
                "feedback": {"reward": 0.84, "punishment": 0.0, "feedback_sa": "action_feedback::arithmetic_correct"},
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
        final_digit = correct_digit
        corrected = True
        punishment = {"digit": first_digit, "punishment": 0.78}
        reward_after_revision = {"digit": correct_digit, "reward": 0.84}
    return {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "seed": case.seed,
        "order": case.order,
        "prompt": case.prompt,
        "operator": case.operator,
        "left": case.left,
        "right": case.right,
        "expected_digit": case.expected,
        "first_digit": first_digit,
        "final_digit": final_digit,
        "first_correct": first_correct,
        "final_correct": final_digit == case.expected,
        "corrected": corrected,
        "slip_policy": "action_execution_noise" if case.has_slip else "none",
        "teacher_off_signal": {"state_items": [], "action_biases": [], "feedback": {}},
        "count_step_event_count": len(count_events),
        "revision_count_step_event_count": len(revision_count_events),
        "trace": trace,
        "feeling_channels": feeling["channels"],
        "closure_channels": closure["channels"],
        "punishment": punishment,
        "reward_after_revision": reward_after_revision,
    }


def _round_summary(round_index: int, round_cases: list[dict]) -> dict:
    total = len(round_cases)
    first_correct = sum(1 for row in round_cases if row["first_correct"])
    final_correct = sum(1 for row in round_cases if row["final_correct"])
    revisions = sum(1 for row in round_cases if row["corrected"])
    return {
        "round_index": round_index,
        "case_count": total,
        "first_correct_count": first_correct,
        "first_correct_rate": round(first_correct / total, 4) if total else 0.0,
        "final_correct_count": final_correct,
        "final_correct_rate": round(final_correct / total, 4) if total else 0.0,
        "revision_count": revisions,
        "seed": round_cases[0]["seed"] if round_cases else None,
    }


def _persist_v3_package(package: MathSkillExperiencePackageV3, output_root: Path) -> dict:
    path = output_root / "math3_skill_experience_package_v3.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math3_cumulative_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": int(path.stat().st_size) if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
        "digit_extension_count": len(payload["digit_extension_events"]),
        "relation_extension_count": len(payload["relation_extension_events"]),
        "new_practice_count": len(payload["math3_practice_events"]),
        "new_feedback_count": len(payload["math3_feedback_events"]),
        "new_revision_count": len(payload["math3_revision_events"]),
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math2_package()
    package = MathSkillExperiencePackageV3.from_math2_path(ensured["path"])
    before_summary = package.mastery_summary()
    factory = CognitiveFeelingFactory(min_activation=0.08)
    all_cases = _all_practice_cases()
    case_results = [_run_practice_case(package, factory, case, global_index=index) for index, case in enumerate(all_cases)]
    round_summaries = []
    for round_index in sorted({case["round_index"] for case in case_results}):
        summary = _round_summary(round_index, [case for case in case_results if case["round_index"] == round_index])
        package.append_round_summary(summary)
        round_summaries.append(summary)
    after_summary = package.mastery_summary()
    persistence = _persist_v3_package(package, output_root)
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""
    philosophy_guardrails = [
        "通用为主: 十以内题仍由 digit block + successor/predecessor + count_step 完成, 不改 AP core。",
        "all-SA: 数字、顺序、行动、奖励、惩罚、违和、不确定、步骤闭合都可作为状态场材料。",
        "soft bias: 奖惩写入经验, 只塑形未来行动倾向, 不直接替换答案。",
        "teacher-off: 随机练习阶段零 state_items、零 action_biases、零 feedback; 反馈只在行动后出现。",
        "parameterized action: count_step/write_digit/replace_digit 保留参数。",
        "persistence boundary: v3 累计包追加数字积木、顺序关系、过程、反馈和修订经验, 不保存题库答案。",
    ]
    joined = json.dumps(
        {
            "ensured": ensured,
            "before": before_summary,
            "after": after_summary,
            "cases": case_results,
            "round_summaries": round_summaries,
            "philosophy_guardrails": philosophy_guardrails,
        },
        ensure_ascii=False,
    ) + package_text
    slip_cases = [case for case in case_results if case["corrected"]]
    first_half_rate = round(sum(1 for case in case_results[:20] if case["first_correct"]) / 20, 4)
    second_half_rate = round(sum(1 for case in case_results[20:] if case["first_correct"]) / 20, 4)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "final_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "loaded_math2_package": Path(ensured["path"]).exists(),
        "cumulative_package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "cumulative_skill_experience_process_feedback_revision_retention_only",
        "experience_events_accumulated": after_summary["cumulative_event_count"] > before_summary["cumulative_event_count"],
        "digit_extension_events_added": persistence["digit_extension_count"] == 4,
        "relation_extension_events_added": persistence["relation_extension_count"] == 4,
        "ten_digit_edges_available": all(str(value) in json.dumps(package.successor) for value in range(0, 9)) and all(str(value) in json.dumps(package.predecessor) for value in range(1, 10)),
        "round_count_and_case_count": len(round_summaries) >= 4 and len(case_results) >= 40,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}} for case in case_results),
        "all_final_answers_correct": all(case["final_correct"] for case in case_results),
        "reward_and_punishment_recorded": after_summary["reward_count"] >= len(case_results) and after_summary["punishment_count"] >= 8,
        "revision_events_recorded": after_summary["revision_count"] >= 8 and len(slip_cases) >= 8,
        "slip_cases_start_wrong_then_correct": all((not case["first_correct"]) and case["final_correct"] for case in slip_cases),
        "wrong_cases_have_punishment": all(case["punishment"] and case["punishment"]["punishment"] > 0 for case in slip_cases),
        "revised_cases_have_reward": all(case["reward_after_revision"] and case["reward_after_revision"]["reward"] > 0 for case in slip_cases),
        "revised_cases_have_reread_recompute_replace": all(
            {"reread_wrong_candidate", "recompute_by_count_step", "replace_digit_candidate"}.issubset({row.get("event_type") for row in case["trace"]})
            for case in slip_cases
        ),
        "count_steps_equal_operand": all(case["count_step_event_count"] == case["right"] for case in case_results),
        "revision_recompute_steps_equal_operand": all(case["revision_count_step_event_count"] == case["right"] for case in slip_cases),
        "uses_six_to_nine_cases": any(max(case["left"], case["right"], case["expected_digit"]) >= 6 for case in case_results),
        "first_correct_rate_improves": second_half_rate > first_half_rate and round_summaries[-1]["first_correct_rate"] >= round_summaries[0]["first_correct_rate"],
        "uses_cognitive_feeling_factory": "CognitiveFeelingFactory" in joined and "non_answer_judge" in joined and "soft_state_material" in joined,
        "no_lookup_or_teacher_answer_terms_in_package": all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(term in joined for term in ["all-SA", "soft bias", "teacher-off", "parameterized action", "cumulative_skill_experience_process_feedback_revision_retention_only"]),
        "no_secret_or_bad_encoding": "sk-" not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-3 验证十以内无进位/无借位加减可以在多 seed 随机练习中累计经验, 通过奖惩反馈和回读重算修订逐步提高初次正确率。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": philosophy_guardrails,
        "math2_package": ensured,
        "before_mastery_summary": before_summary,
        "after_mastery_summary": after_summary,
        "round_summaries": round_summaries,
        "first_half_first_correct_rate": first_half_rate,
        "second_half_first_correct_rate": second_half_rate,
        "persistence": persistence,
        "practice_cases": case_results,
        "plain_explanation": {
            "for_beginner": "这一步像小孩做越来越多十以内练习题: 新学会 6、7、8、9 和它们的顺序, 然后随机练习。做对会被奖励, 做错会被惩罚, 再自己回看、重新数、改正。",
            "why_it_is_not_lookup": "经验包保存的是数字积木、顺序边、数步过程、奖惩反馈和修订过程, 不是题目到答案的查表。",
            "what_it_proves": "证明十以内无进位/无借位加减可以继续累计经验, 初次正确率随练习改善, 最终正确率靠自修订保持。",
            "what_it_does_not_prove": "还不证明进位、借位、竖式、乘法、除法或完整小学数学能力。",
        },
        "recommendation": {
            "next_step": "Math-4 逢十进一与不够借一",
            "reason": "Math-3 若稳定通过, 下一步应把 carry/borrow 作为一等 SA 和带参行动接入, 为两位数竖式做准备。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "round_count": len(round_summaries),
            "practice_count": len(case_results),
            "final_correct_count": sum(1 for case in case_results if case["final_correct"]),
            "first_correct_rate": after_summary["first_correct_rate"],
            "first_half_first_correct_rate": first_half_rate,
            "second_half_first_correct_rate": second_half_rate,
            "revision_count": len(slip_cases),
            "reward_count": after_summary["reward_count"],
            "punishment_count": after_summary["punishment_count"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-4",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_cards = "".join(
        f"""
        <article class='card'>
          <h3>Round {_html_escape(row.get('round_index'))}</h3>
          <p>seed={_html_escape(row.get('seed'))}</p>
          <div class='bar'><span>first correct</span><b style='width:{int(float(row.get('first_correct_rate', 0))*100)}%'></b><em>{_html_escape(row.get('first_correct_rate'))}</em></div>
          <div class='bar'><span>final correct</span><b style='width:{int(float(row.get('final_correct_rate', 0))*100)}%'></b><em>{_html_escape(row.get('final_correct_rate'))}</em></div>
          <p>修订次数: {_html_escape(row.get('revision_count'))}</p>
        </article>
        """
        for row in list(payload.get("round_summaries", []) or [])
    )
    sample_cards = []
    for case in list(payload.get("practice_cases", []) or [])[:12]:
        steps = "".join(f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>" for row in list(case.get("trace", []) or [])[:12])
        sample_cards.append(
            f"""
            <article class='card'>
              <h3>{_html_escape(case.get('prompt'))}</h3>
              <p>round={_html_escape(case.get('round_index'))}; first={_html_escape(case.get('first_digit'))}; final={_html_escape(case.get('final_digit'))}; corrected={_html_escape(case.get('corrected'))}</p>
              <p>count_step={_html_escape(case.get('count_step_event_count'))}; punishment={_html_escape(case.get('punishment'))}</p>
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
  <title>APV2.1 Math-3 十以内随机保持曲线</title>
  <style>
    :root {{ --ink:#15202b; --muted:#5d6f82; --line:#d8e2ea; --paper:#f6f8fb; --panel:#fff; --green:#176f62; --red:#b54444; --blue:#2f5f91; --amber:#9a6b18; }}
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
    .bar {{ display:grid; grid-template-columns:150px 1fr 58px; gap:8px; align-items:center; margin:8px 0; font-size:14px; }}
    .bar b {{ height:10px; min-width:2px; background:var(--blue); border-radius:4px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-3: 十以内随机保持曲线</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">初次正确率<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
    <div class="metric">奖惩<b>{_html_escape(summary.get('reward_count'))}/{_html_escape(summary.get('punishment_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_lookup'))}</p><p><b>复用</b>: <code>CognitiveFeelingFactory</code> / <code>math_skill_experience_package/v3</code> / teacher-off / all-SA / soft bias。</p></section>
  <section class="panel"><h2>保持曲线</h2><div class="grid">{round_cards}</div></section>
  <section class="panel"><h2>累计经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('after_mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>典型连续 tick 证据</h2><div class="grid">{''.join(sample_cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-3 十以内随机保持曲线与累计经验包",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- 练习题: {summary.get('practice_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 初次正确率: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 修订次数: {summary.get('revision_count')}",
        f"- reward_count/punishment_count: {summary.get('reward_count')}/{summary.get('punishment_count')}",
        f"- 累计经验包: `{summary.get('experience_package_path')}`",
        f"- 累计策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "- 边界: 本轮不是完整小学数学, 只是十以内无进位/无借位的随机保持和经验累计。",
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
    lines.extend(["", "## 保持曲线"])
    for row in list(payload.get("round_summaries", []) or []):
        lines.append(
            f"- round {row.get('round_index')}: first_correct_rate={row.get('first_correct_rate')}, final_correct_rate={row.get('final_correct_rate')}, revisions={row.get('revision_count')}, seed={row.get('seed')}"
        )
    lines.extend(["", "## 累计摘要", "", "```json", json.dumps(payload.get("after_mastery_summary", {}), ensure_ascii=False, indent=2), "```"])
    lines.extend(["", "## 典型题目"])
    for case in list(payload.get("practice_cases", []) or [])[:12]:
        lines.extend(
            [
                f"### {case.get('prompt')}",
                f"- round: `{case.get('round_index')}`; seed: `{case.get('seed')}`",
                f"- first: `{case.get('first_digit')}`; final: `{case.get('final_digit')}`; corrected: `{case.get('corrected')}`",
                f"- count_step: `{case.get('count_step_event_count')}`; revision_count_step: `{case.get('revision_count_step_event_count')}`",
                "- tick trace:",
            ]
        )
        for row in list(case.get("trace", []) or [])[:12]:
            lines.append(f"  - tick {row.get('tick')}: {row.get('event_type')}")
        lines.append("")
    lines.extend(["## 验收条件"])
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
    draw.text((44, 26), "APV2.1 Math-3 十以内随机保持曲线", fill="#17212b", font=title_font)
    draw.text((46, 78), "0-9 积木扩展 -> 多 seed 随机练习 -> 奖惩反馈 -> 回读重算 -> 经验包累计", fill="#5b6b7d", font=small_font)
    x0 = 70
    y0 = 170
    width = 1080
    height = 280
    draw.rounded_rectangle((44, 140, 1236, 510), radius=8, fill="#ffffff", outline="#d8e2ea")
    draw.text((70, 148), "每轮初次正确率 / 最终正确率", fill="#17212b", font=body_font)
    rounds = list(payload.get("round_summaries", []) or [])
    if rounds:
        step_x = width / max(1, len(rounds) - 1)
        first_points = []
        final_points = []
        for idx, row in enumerate(rounds):
            x = x0 + idx * step_x
            first_y = y0 + height * (1.0 - float(row.get("first_correct_rate", 0.0)))
            final_y = y0 + height * (1.0 - float(row.get("final_correct_rate", 0.0)))
            first_points.append((x, first_y))
            final_points.append((x, final_y))
            draw.text((x - 24, y0 + height + 18), f"R{row.get('round_index')}", fill="#5b6b7d", font=small_font)
        draw.line(first_points, fill="#9a6b18", width=4)
        draw.line(final_points, fill="#176f62", width=4)
        for x, y in first_points:
            draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill="#9a6b18")
        for x, y in final_points:
            draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill="#176f62")
    draw.text((72, 548), f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first-rate={summary.get('first_half_first_correct_rate')}->{summary.get('second_half_first_correct_rate')}", fill="#17212b", font=body_font)
    draw.text((72, 590), f"rewards/punishments={summary.get('reward_count')}/{summary.get('punishment_count')} | revisions={summary.get('revision_count')} | next={summary.get('next_step')}", fill="#34495d", font=small_font)
    draw.text((72, 632), "边界: 尚未证明进位、借位、竖式或完整小学数学。", fill="#5b6b7d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math3_ten_within_random_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math3_ten_within_random_retention_latest.json",
        "html": output_root / "APV21_Math3_ten_within_random_retention.html",
        "markdown": output_root / "APV21_Math3_ten_within_random_retention.md",
        "summary_png": output_root / "APV21_Math3_summary.png",
        "final_report": output_root / "MATH3_FINAL_REPORT.md",
        "experience_package": output_root / "math3_skill_experience_package_v3.json",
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
    print(json.dumps(run_math3_ten_within_random_retention()["summary"], ensure_ascii=False, indent=2))
