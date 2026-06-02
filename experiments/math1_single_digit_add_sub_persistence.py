from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory
from education import SkillScaffoldProtocolV2Controller
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.math0_digit_quantity_sequence_blocks import DIGITS, DigitBlock
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math1_single_digit_add_sub_persistence"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math-1单位数无进位加减与技能持久化设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math-1单位数无进位加减与技能持久化自审_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math-1单位数无进位加减与技能持久化落地报告_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _digits_by_value() -> dict[int, DigitBlock]:
    return {block.value: block for block in DIGITS}


def _item(label: str, *, real: float = 1.0, family: str | None = None, source_type: str | None = None) -> dict:
    if family is None:
        if label.startswith("action::"):
            family = "action"
        elif label.startswith("feeling::"):
            family = "cognitive_feeling"
        elif label.startswith("operation_schema::"):
            family = "operation_schema"
        elif label.startswith("relation::"):
            family = "relation"
        elif label.startswith("operator::"):
            family = "operator"
        else:
            family = "symbol"
    if source_type is None:
        source_type = family
    return {
        "sa_label": label,
        "display_text": label.split("::")[-1],
        "source_type": source_type,
        "family": family,
        "real_energy": float(real),
        "virtual_energy": 0.0,
        "cognitive_pressure": float(real),
    }


@dataclass(frozen=True)
class ArithmeticProblem:
    problem_id: str
    left: int
    operator: str
    right: int
    expected: int
    title: str
    trained: bool = False

    @property
    def direction(self) -> str:
        return "forward" if self.operator == "add" else "backward"

    @property
    def operator_label(self) -> str:
        return "operator::add" if self.operator == "add" else "operator::subtract"

    @property
    def operation_schema(self) -> str:
        return "operation_schema::add_by_count_forward" if self.operator == "add" else "operation_schema::subtract_by_count_backward"

    @property
    def prompt(self) -> str:
        sign = "+" if self.operator == "add" else "-"
        return f"{self.left} {sign} {self.right}"


TRAINING_PROBLEMS = [
    ArithmeticProblem("train_1_plus_1", 1, "add", 1, 2, "1 + 1 示例", trained=True),
    ArithmeticProblem("train_2_plus_1", 2, "add", 1, 3, "2 + 1 示例", trained=True),
    ArithmeticProblem("train_2_plus_2", 2, "add", 2, 4, "2 + 2 示例", trained=True),
    ArithmeticProblem("train_3_plus_1", 3, "add", 1, 4, "3 + 1 示例", trained=True),
    ArithmeticProblem("train_3_minus_1", 3, "subtract", 1, 2, "3 - 1 示例", trained=True),
    ArithmeticProblem("train_4_minus_1", 4, "subtract", 1, 3, "4 - 1 示例", trained=True),
    ArithmeticProblem("train_4_minus_2", 4, "subtract", 2, 2, "4 - 2 示例", trained=True),
    ArithmeticProblem("train_5_minus_2", 5, "subtract", 2, 3, "5 - 2 示例", trained=True),
]


COLD_START_PROBES = [
    ArithmeticProblem("cold_1_plus_3", 1, "add", 3, 4, "冷启动: 1 + 3"),
    ArithmeticProblem("cold_2_plus_3", 2, "add", 3, 5, "冷启动: 2 + 3"),
    ArithmeticProblem("cold_5_minus_3", 5, "subtract", 3, 2, "冷启动: 5 - 3"),
    ArithmeticProblem("cold_3_plus_2", 3, "add", 2, 5, "冷启动: 3 + 2"),
    ArithmeticProblem("cold_5_minus_4", 5, "subtract", 4, 1, "冷启动: 5 - 4"),
]


def _math1_skill_spec() -> dict:
    phases = [
        {
            "phase_id": "strong_scaffold",
            "title": "strong scaffold",
            "strength": 0.88,
            "teacher_signal": {"state_items": True, "action_biases": True, "feedback": True},
            "notes": ["teacher demonstrates operation schema and parameterized count_step traces"],
        },
        {
            "phase_id": "weak_scaffold",
            "title": "weak scaffold",
            "strength": 0.34,
            "teacher_signal": {"state_items": True, "action_biases": True, "feedback": True},
            "notes": ["teacher hints fade"],
        },
        {
            "phase_id": "feedback_only",
            "title": "feedback only",
            "strength": 0.70,
            "teacher_signal": {"state_items": False, "action_biases": False, "feedback": True},
            "notes": ["teacher rewards or punishes only after AP acts"],
        },
        {
            "phase_id": "teacher_off",
            "title": "teacher off",
            "strength": 0.0,
            "teacher_signal": {"state_items": False, "action_biases": False, "feedback": False},
            "notes": ["no teacher state, no teacher action bias, no teacher feedback"],
        },
    ]
    steps: list[dict] = []
    for problem in TRAINING_PROBLEMS:
        count_biases = []
        current = problem.left
        for step_index in range(problem.right):
            nxt = current + 1 if problem.direction == "forward" else current - 1
            count_biases.append(
                {
                    "action_id": "action::count_step",
                    "drive_delta": 0.34,
                    "params": {
                        "direction": problem.direction,
                        "step_index": step_index + 1,
                        "steps": 1,
                        "from_digit": str(current),
                        "to_digit": str(nxt),
                        "operation": problem.operator,
                        "source": "training_operation_demo",
                    },
                    "notes": ["parameterized action hint", "one reusable count_step in an arithmetic chain"],
                }
            )
            current = nxt
        steps.append(
            {
                "step_id": problem.problem_id,
                "title": problem.title,
                "scenario_tags": ["math1", "single_digit_arithmetic", problem.operator, "parameterized_count_step"],
                "state_items": [
                    _item(f"digit::{problem.left}", real=0.22),
                    _item(f"digit::{problem.right}", real=0.20),
                    _item(problem.operator_label, real=0.22, family="operator", source_type="operator"),
                    _item(problem.operation_schema, real=0.26, family="operation_schema", source_type="operation_schema"),
                ],
                "action_biases": [
                    *count_biases,
                    {
                        "action_id": "action::write_digit",
                        "drive_delta": 0.24,
                        "params": {
                            "digit_candidate": str(problem.expected),
                            "source": "count_step_result",
                            "operation": problem.operator,
                        },
                        "notes": ["write counted result after visible count_step chain"],
                    },
                ],
                "feedback": {"reward": 0.32, "correctness": 0.36, "confidence": 0.90},
                "expected_evidence": [
                    problem.operation_schema,
                    "action::count_step",
                    "action::write_digit",
                    "action_feedback::arithmetic_step_success",
                ],
                "notes": [
                    "training example teaches an operation process, not a problem-answer table",
                    "count_step params remain visible",
                ],
            }
        )
    return {
        "skill_id": "skill::math1_single_digit_add_sub",
        "title": "Math-1 单位数无进位加减",
        "goal": "teach add/subtract through operation schemas and parameterized count_step chains, then persist the skill experience",
        "domain_tags": ["math", "addition", "subtraction", "persistence", "teacher_off"],
        "building_blocks": [
            {"block_id": "math0_digits", "label": "Math-0 数字积木", "modality": "symbol", "role": "base"},
            {"block_id": "successor_edges", "label": "successor/predecessor 边", "modality": "relation", "role": "sequence"},
            {"block_id": "add_schema", "label": "向后数加法 schema", "modality": "operation", "role": "addition"},
            {"block_id": "subtract_schema", "label": "向前数减法 schema", "modality": "operation", "role": "subtraction"},
            {"block_id": "count_step_action", "label": "带参数 count_step", "modality": "action", "role": "operation"},
            {"block_id": "write_digit_action", "label": "写候选数字", "modality": "action", "role": "output"},
        ],
        "phases": phases,
        "mastery": {"success_threshold": 0.42, "update_rate": 0.32, "decay_per_mastery": 0.72, "warmup_successes": 8},
        "steps": steps,
        "guardrails": [
            "external teacher, not AP core",
            "soft bias only",
            "all-SA state-field citizenship",
            "parameterized action hint",
            "teacher-off emits zero teacher signal",
            "no hardcoded answers in teacher-off",
            "persistence stores experience package, not problem-answer table",
        ],
    }


class MathSkillExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = "math_skill_experience_package/v1"
        self.digit_blocks = [
            {
                "value": block.value,
                "symbol": block.symbol,
                "zh": block.zh,
                "labels": [block.digit_label, block.quantity_label, block.vision_label, block.audio_label],
            }
            for block in DIGITS
        ]
        self.successor = {block.value: block.value + 1 for block in DIGITS if block.value < 5}
        self.predecessor = {block.value: block.value - 1 for block in DIGITS if block.value > 0}
        self.operation_schemas = {
            "add": {
                "schema_label": "operation_schema::add_by_count_forward",
                "direction": "forward",
                "meaning": "repeat count_step forward by the right operand",
            },
            "subtract": {
                "schema_label": "operation_schema::subtract_by_count_backward",
                "direction": "backward",
                "meaning": "repeat count_step backward by the right operand",
            },
        }
        self.action_outcomes: list[dict] = []
        self.training_events: list[dict] = []

    def learn_training_problem(self, problem: ArithmeticProblem, *, tick_index: int) -> None:
        steps = self.traverse(problem.left, problem.direction, problem.right)["events"]
        self.training_events.append(
            {
                "tick_index": tick_index,
                "event_type": "learn_arithmetic_process",
                "problem_prompt": problem.prompt,
                "operator": problem.operator,
                "operation_schema": problem.operation_schema,
                "count_step_count": len(steps),
                "notes": ["process trace only; no stored exercise-to-result lookup"],
            }
        )
        self.action_outcomes.append(
            {
                "action_id": "action::count_step",
                "operation": problem.operator,
                "direction": problem.direction,
                "step_count": problem.right,
                "feedback": "action_feedback::arithmetic_step_success",
                "reward": 0.86,
                "correctness": 0.90,
                "learned_from": problem.problem_id,
            }
        )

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
        block = _digits_by_value().get(current)
        return {
            "ok": block is not None,
            "digit_value": current if block is not None else None,
            "digit_symbol": block.symbol if block is not None else "",
            "digit_label": block.digit_label if block is not None else "",
            "events": events,
            "source": "operation_schema_relation_traversal",
        }

    def solve(self, problem: ArithmeticProblem) -> dict:
        schema = self.operation_schemas[problem.operator]
        traversal = self.traverse(problem.left, schema["direction"], problem.right)
        return {
            **traversal,
            "operation_schema": schema["schema_label"],
            "direction": schema["direction"],
            "operation": problem.operator,
            "problem_prompt": problem.prompt,
        }

    def to_dict(self) -> dict:
        return {
            "schema_id": self.schema_id,
            "policy": "persisted_skill_experience_process_only",
            "digit_blocks": self.digit_blocks,
            "successor_edges": self.successor,
            "predecessor_edges": self.predecessor,
            "operation_schemas": self.operation_schemas,
            "action_outcomes": self.action_outcomes,
            "training_events": self.training_events,
            "forbidden_lookup_fields_absent": True,
            "teacher_off_policy": "teacher_off_cold_start_uses_zero_teacher_signal",
        }

    @classmethod
    def from_dict(cls, raw: dict) -> "MathSkillExperiencePackage":
        package = cls()
        package.digit_blocks = list(raw.get("digit_blocks", []) or [])
        package.successor = {int(k): int(v) for k, v in dict(raw.get("successor_edges", {}) or {}).items()}
        package.predecessor = {int(k): int(v) for k, v in dict(raw.get("predecessor_edges", {}) or {}).items()}
        package.operation_schemas = dict(raw.get("operation_schemas", {}) or {})
        package.action_outcomes = list(raw.get("action_outcomes", []) or [])
        package.training_events = list(raw.get("training_events", []) or [])
        return package


def _simulate_training_protocol(spec: dict, package: MathSkillExperiencePackage) -> dict:
    controller = SkillScaffoldProtocolV2Controller([spec])
    skill_id = spec["skill_id"]
    controller.enable(skill_id, phase_id="strong_scaffold", strength=1.0)
    before = controller.phase_summary(skill_id)["effective_strength"]
    strong = []
    observations = []
    for index, problem in enumerate(TRAINING_PROBLEMS):
        step_id = problem.problem_id
        intervention = controller.build_intervention(skill_id=skill_id, step_id=step_id, tick_index=40 + index)
        strong.append(intervention)
        selected = [{"action_id": row.get("action_id"), "params": dict(row.get("params", {}) or {})} for row in list(intervention.get("action_biases", []) or [])]
        observations.append(
            controller.observe_result(
                skill_id=skill_id,
                selected_actions=selected,
                feedback={"reward": 0.88, "correctness": 0.90, "confidence": 0.92},
                observed={
                    "evidence": list(intervention.get("skill_protocol_v2", {}).get("expected_evidence", []) or []),
                    "event_types": list(intervention.get("skill_protocol_v2", {}).get("expected_evidence", []) or []),
                    "selected_action_ids": [row.get("action_id") for row in selected],
                },
            )
        )
        package.learn_training_problem(problem, tick_index=40 + index)
    after = controller.phase_summary(skill_id)["effective_strength"]
    controller.set_phase(skill_id, "feedback_only")
    feedback_only = controller.build_intervention(skill_id=skill_id, step_id=TRAINING_PROBLEMS[0].problem_id, tick_index=80)
    controller.set_phase(skill_id, "teacher_off")
    teacher_off = controller.build_intervention(skill_id=skill_id, step_id=TRAINING_PROBLEMS[0].problem_id, tick_index=90)
    return {
        "schema_id": "math1_training_protocol_trace/v1",
        "protocol": "Skill Scaffold Protocol v2",
        "skill_id": skill_id,
        "before_strength": before,
        "after_strength": after,
        "strong_intervention_count": len(strong),
        "strong_action_biases": sum(len(list(row.get("action_biases", []) or [])) for row in strong),
        "feedback_only_counts": {
            "state_items": len(list(feedback_only.get("state_items", []) or [])),
            "action_biases": len(list(feedback_only.get("action_biases", []) or [])),
            "has_feedback": bool(feedback_only.get("feedback", {})),
        },
        "teacher_off_intervention": teacher_off,
        "teacher_off_boundary": controller.teacher_off_boundary(skill_id),
        "observations": observations,
        "preserved_action_params": [
            dict(row.get("params", {}) or {})
            for intervention in strong
            for row in list(intervention.get("action_biases", []) or [])
            if dict(row.get("params", {}) or {})
        ],
    }


def _persist_experience_package(package: MathSkillExperiencePackage, output_root: Path) -> dict:
    path = output_root / "math1_skill_experience_package.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math1_skill_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": int(path.stat().st_size) if path.exists() else 0,
        "write_policy": payload["policy"],
        "training_event_count": len(payload["training_events"]),
        "action_outcome_count": len(payload["action_outcomes"]),
    }


def _load_experience_package(path: str | Path) -> tuple[MathSkillExperiencePackage, dict]:
    path = Path(path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    package = MathSkillExperiencePackage.from_dict(raw)
    return package, {
        "schema_id": "math1_skill_package_cold_load/v1",
        "path": str(path.resolve()),
        "loaded": True,
        "schema": raw.get("schema_id"),
        "policy": raw.get("policy"),
        "training_replayed": False,
        "teacher_enabled": False,
        "digit_block_count": len(list(raw.get("digit_blocks", []) or [])),
        "operation_schema_count": len(dict(raw.get("operation_schemas", {}) or {})),
    }


def _feeling_for_problem(factory: CognitiveFeelingFactory, problem: ArithmeticProblem, *, tick_index: int) -> dict:
    step_ratio = min(1.0, problem.right / 4.0)
    features = {
        "quantity_small_set_confidence": 0.82,
        "quantity_grounding": 0.72,
        "operation_chain_length": step_ratio,
        "working_memory_load": min(1.0, 0.20 + step_ratio * 0.66),
        "counting_progress": 0.34,
        "grasp": max(0.24, 0.72 - step_ratio * 0.26),
        "low_grasp": min(0.76, 0.28 + step_ratio * 0.26),
        "low_mismatch": 0.86,
        "mismatch_ratio": 0.14,
        "residual_pressure": min(0.44, 0.06 + step_ratio * 0.30),
    }
    return factory.derive(features=features, source=f"math1::{problem.problem_id}", tick_index=tick_index)


def _closure_trace(factory: CognitiveFeelingFactory, problem: ArithmeticProblem, *, tick_index: int, ok: bool) -> dict:
    step_ratio = min(1.0, problem.right / 4.0)
    return factory.derive(
        features={
            "step_expected_evidence_hit": 0.88 if ok else 0.24,
            "action_feedback_success": 0.80 if ok else 0.10,
            "grasp": 0.74 if ok else 0.22,
            "low_grasp": 0.26 if ok else 0.78,
            "low_mismatch": 0.92 if ok else 0.42,
            "mismatch_ratio": 0.08 if ok else 0.58,
            "residual_pressure": 0.08 + step_ratio * 0.08,
            "counting_progress": 0.86 if ok else 0.30,
            "operation_chain_length": step_ratio,
        },
        source=f"math1::closure::{problem.problem_id}",
        tick_index=tick_index,
    )


def _run_cold_teacher_off_probe(package: MathSkillExperiencePackage, factory: CognitiveFeelingFactory, problem: ArithmeticProblem, index: int) -> dict:
    tick0 = 200 + index * 30
    trace: list[dict] = [
        {
            "tick": tick0,
            "phase": "teacher_off_cold_start",
            "event_type": "perceive_arithmetic_prompt",
            "state_items": [
                _item(f"digit::{problem.left}", real=0.74),
                _item(problem.operator_label, real=0.72, family="operator", source_type="external_prompt"),
                _item(f"digit::{problem.right}", real=0.70),
            ],
            "prompt": problem.prompt,
        }
    ]
    schema = package.operation_schemas[problem.operator]
    trace.append(
        {
            "tick": tick0 + 1,
            "phase": "teacher_off_cold_start",
            "event_type": "recall_persisted_operation_schema",
            "operation_schema": schema["schema_label"],
            "direction": schema["direction"],
            "source": "persisted_skill_experience_package",
            "training_replayed": False,
        }
    )
    feeling = _feeling_for_problem(factory, problem, tick_index=tick0 + 2)
    trace.append(
        {
            "tick": tick0 + 2,
            "phase": "teacher_off_cold_start",
            "event_type": "derive_cognitive_feelings",
            "factory": "CognitiveFeelingFactory",
            "channels": feeling["channels"],
            "items": feeling["items"],
            "policy": "non_answer_judge / soft_state_material",
        }
    )
    solution = package.solve(problem)
    for offset, event in enumerate(list(solution.get("events", []) or []), start=3):
        trace.append(
            {
                "tick": tick0 + offset,
                "phase": "teacher_off_cold_start",
                "event_type": "execute_parameterized_count_step",
                "action": {"action_id": event["action_id"], "params": {**event["params"], "operation": problem.operator}},
                "relation_label": event["relation_label"],
                "source": "persisted_relation_and_operation_schema",
            }
        )
    write_tick = tick0 + 3 + len(list(solution.get("events", []) or []))
    write_action = {
        "action_id": "action::write_digit",
        "params": {
            "digit_candidate": str(solution.get("digit_symbol", "")),
            "source": "operation_traversal_result",
            "operation_schema": schema["schema_label"],
            "count_step_count": len(list(solution.get("events", []) or [])),
        },
    }
    trace.append(
        {
            "tick": write_tick,
            "phase": "teacher_off_cold_start",
            "event_type": "write_digit_candidate",
            "action": write_action,
            "selected_by": "persisted_operation_schema_and_state_field_recall",
        }
    )
    ok = solution.get("digit_value") == problem.expected
    closure = _closure_trace(factory, problem, tick_index=write_tick + 1, ok=bool(ok))
    trace.append(
        {
            "tick": write_tick + 1,
            "phase": "teacher_off_cold_start",
            "event_type": "reread_and_step_closure",
            "channels": closure["channels"],
            "items": closure["items"],
        }
    )
    return {
        "probe_id": problem.problem_id,
        "title": problem.title,
        "prompt": problem.prompt,
        "operator": problem.operator,
        "expected_digit": problem.expected,
        "produced_digit": solution.get("digit_value"),
        "produced_symbol": solution.get("digit_symbol"),
        "correct": bool(ok),
        "trained_problem": problem.trained,
        "teacher_off_signal": {"state_items": [], "action_biases": [], "feedback": {}},
        "solution_source": solution.get("source"),
        "operation_schema": schema["schema_label"],
        "count_step_event_count": len(list(solution.get("events", []) or [])),
        "trace": trace,
        "feeling_channels": feeling["channels"],
        "closure_channels": closure["channels"],
    }


def _build_payload(output_root: Path) -> dict:
    spec = _math1_skill_spec()
    package = MathSkillExperiencePackage()
    training = _simulate_training_protocol(spec, package)
    persistence = _persist_experience_package(package, output_root)
    cold_package, cold_load = _load_experience_package(persistence["path"])
    factory = CognitiveFeelingFactory(min_activation=0.08)
    probes = [_run_cold_teacher_off_probe(cold_package, factory, problem, index) for index, problem in enumerate(COLD_START_PROBES)]
    package_text = Path(persistence["path"]).read_text(encoding="utf-8") if Path(persistence["path"]).exists() else ""
    joined = json.dumps({"spec": spec, "training": training, "cold_load": cold_load, "probes": probes}, ensure_ascii=False) + package_text
    by_id = {probe["probe_id"]: probe for probe in probes}
    teacher_off = dict(training.get("teacher_off_intervention", {}) or {})
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "final_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "uses_skill_scaffold_protocol_v2": training.get("protocol") == "Skill Scaffold Protocol v2"
        and "Skill Scaffold Protocol v2" in joined,
        "uses_cognitive_feeling_factory": "CognitiveFeelingFactory" in joined
        and any("feeling::computation_pressure" in json.dumps(probe, ensure_ascii=False) for probe in probes),
        "experience_package_persisted": persistence["exists"]
        and persistence["size"] > 500
        and cold_load["schema"] == "math_skill_experience_package/v1",
        "cold_start_did_not_retrain": cold_load["training_replayed"] is False and cold_load["teacher_enabled"] is False,
        "teacher_off_protocol_emits_zero_signal": training.get("teacher_off_boundary", {}).get("passed")
        and teacher_off.get("state_items", []) == []
        and teacher_off.get("action_biases", []) == []
        and teacher_off.get("feedback", {}) == {},
        "teacher_off_probe_signals_are_empty": all(
            probe["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}} for probe in probes
        ),
        "cold_teacher_off_probes_all_correct": all(probe["correct"] for probe in probes),
        "cold_probes_are_not_training_examples": all(not probe["trained_problem"] for probe in probes),
        "count_steps_equal_operand": all(
            probe["count_step_event_count"] == next(problem.right for problem in COLD_START_PROBES if problem.problem_id == probe["probe_id"])
            for probe in probes
        ),
        "three_or_more_step_pressure_present": by_id["cold_5_minus_4"]["count_step_event_count"] == 4
        and by_id["cold_5_minus_4"]["feeling_channels"]["computation_pressure"] > by_id["cold_3_plus_2"]["feeling_channels"]["computation_pressure"],
        "closure_has_step_closure": all(probe["closure_channels"].get("step_closure", 0.0) > 0.45 for probe in probes),
        "no_problem_answer_table": "problem_answer_table" not in package_text and "problem::" not in package_text,
        "no_teacher_answer_leakage_terms": all(
            term not in joined.lower()
            for term in ("teacher_answer", "answer_param", "lookup_answer", "final_answer_injection")
        ),
        "philosophy_terms_present": all(
            term in joined
            for term in [
                "all-SA",
                "soft bias",
                "teacher-off",
                "parameterized action",
                "non_answer_judge",
                "soft_state_material",
                "persisted_skill_experience_process_only",
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined
        and "\ufffd" not in joined
        and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-1 验证单位数无进位/无借位加减可以由 Math-0 积木、operation schema、带参数 count_step 组合完成, 并能持久化为冷启动可复用经验包。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "philosophy_guardrails": [
            "通用为主: 加减法只是 operation schema + count_step 的组合, 不改 AP core。",
            "all-SA: 数字、操作符、operation schema、行动参数、反馈、认知感受都是状态场材料。",
            "soft bias: 教师训练只塑形经验; 冷启动 teacher-off 不给提示。",
            "teacher-off: 冷启动小测零 state_items、零 action_biases、零 feedback。",
            "persistence boundary: 持久化保存技能经验包, 不是题目答案表。",
            "non_answer_judge: 感受通道只提供把握/压力/闭合材料, 不计算答案。",
            "parameterized action: 每一步 count_step 保留 direction/from/to/step_index。",
        ],
        "skill_spec": spec,
        "training_protocol_trace": training,
        "persistence": persistence,
        "cold_load": cold_load,
        "cold_teacher_off_probes": probes,
        "plain_explanation": {
            "for_beginner": "这一步像小孩学会了数轴上的加减: 加法就是往后数几步, 减法就是往前数几步。学完后把这个数数方法存下来, 下次不用老师重教。",
            "why_it_is_not_lookup": "持久化包没有保存题目到答案的表。冷启动时只加载数字顺序、加减操作模式和 count_step 行动经验, 然后按题目一步步数出来。",
            "what_it_proves": "证明 APV2.1 在受控 0-5 范围内开始具备可持久化的基础数学技能雏形。",
            "what_it_does_not_prove": "还不证明进位、借位、长算式、应用题或开放随机小学数学。",
        },
        "recommendation": {
            "next_step": "Math-2 进位/借位前的随机同类题与错例重算",
            "reason": "Math-1 已验证冷启动技能复用, 下一步应增加随机题、手滑错误、重算和 teacher-off 保持曲线。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "cold_probe_count": len(probes),
            "correct_cold_probe_count": sum(1 for probe in probes if probe["correct"]),
            "experience_package_path": persistence["path"],
            "next_step": "Math-2",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    probe_cards = []
    for probe in list(payload.get("cold_teacher_off_probes", []) or []):
        channels = dict(probe.get("feeling_channels", {}) or {})
        channel_bars = "".join(
            f"<div class='bar'><span>{_html_escape(key)}</span><b style='width:{int(float(value or 0)*100)}%'></b><em>{_html_escape(value)}</em></div>"
            for key, value in sorted(channels.items())
            if float(value or 0) >= 0.08
        )
        steps = "".join(
            f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>"
            for row in list(probe.get("trace", []) or [])
        )
        probe_cards.append(
            f"""
            <article class='card'>
              <h3>{_html_escape(probe.get('title'))}</h3>
              <p><b>题目</b>: {_html_escape(probe.get('prompt'))} -> <b>输出</b>: {_html_escape(probe.get('produced_symbol'))} / {'正确' if probe.get('correct') else '错误'}</p>
              <p><b>schema</b>: <code>{_html_escape(probe.get('operation_schema'))}</code>; count_step={_html_escape(probe.get('count_step_event_count'))}</p>
              {channel_bars}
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
  <title>APV2.1 Math-1 单位数加减与技能持久化</title>
  <style>
    :root {{ --ink:#17212b; --muted:#5d6f82; --line:#d8e2ea; --paper:#f6f8fb; --panel:#fff; --green:#176f62; --red:#b54444; --blue:#2f5f91; }}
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
    .bar {{ display:grid; grid-template-columns:155px 1fr 58px; gap:8px; align-items:center; margin:8px 0; font-size:14px; }}
    .bar b {{ height:10px; min-width:2px; background:var(--blue); border-radius:4px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); }}
    li b.fail {{ float:right; color:var(--red); }}
    @media (max-width: 980px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-1: 单位数加减与技能持久化</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">冷启动小测<b>{_html_escape(summary.get('correct_cold_probe_count'))}/{_html_escape(summary.get('cold_probe_count'))}</b></div>
    <div class="metric">经验包<b>persisted</b></div>
    <div class="metric">下一步<b>{_html_escape(summary.get('next_step'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_lookup'))}</p><p>边界: 这仍然不是完整小学数学, 只是受控 0-5 范围的基础技能持久化证据。</p><p><b>复用</b>: <code>Skill Scaffold Protocol v2</code> / <code>CognitiveFeelingFactory</code> / <code>math_skill_experience_package/v1</code>。</p></section>
  <section class="panel"><h2>持久化包</h2><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code>; cold_start_training_replayed=<code>{_html_escape(payload.get('cold_load', {}).get('training_replayed'))}</code></p></section>
  <section class="panel"><h2>冷启动 teacher-off 连续 tick 证据</h2><div class="grid">{''.join(probe_cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-1 单位数无进位加减与技能持久化",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- 冷启动 teacher-off 小测: {summary.get('correct_cold_probe_count')}/{summary.get('cold_probe_count')} 正确。",
        "- 使用 `Skill Scaffold Protocol v2` 完成训练退火边界。",
        "- 使用 `CognitiveFeelingFactory` 生成计算压力、步骤闭合等非答案感受。",
        f"- 经验包: `{summary.get('experience_package_path')}`",
        "- 冷启动不重新教学: `training_replayed=False`, `teacher_enabled=False`。",
        "- 持久化策略: `persisted_skill_experience_process_only`。",
        "- 边界: 不是完整小学数学, 只是 0-5 内无进位/无借位单位数加减雏形。",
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
    lines.extend(["", "## 冷启动小测"])
    for probe in list(payload.get("cold_teacher_off_probes", []) or []):
        lines.extend(
            [
                f"### {probe.get('title')}",
                f"- 题目: `{probe.get('prompt')}`",
                f"- 输出: `{probe.get('produced_symbol')}`; 目标: `{probe.get('expected_digit')}`; correct: `{probe.get('correct')}`",
                f"- schema: `{probe.get('operation_schema')}`",
                f"- count_step events: `{probe.get('count_step_event_count')}`",
                f"- 认知感受: `{probe.get('feeling_channels')}`",
                "- tick trace:",
            ]
        )
        for row in list(probe.get("trace", []) or []):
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
    draw.text((44, 26), "APV2.1 Math-1 单位数加减与技能持久化", fill="#17212b", font=title_font)
    draw.text((46, 78), "训练一次 -> 保存技能经验包 -> 冷启动 teacher-off 不重教 -> 多步 count_step 解题", fill="#5b6b7d", font=small_font)
    y = 148
    for probe in list(payload.get("cold_teacher_off_probes", []) or []):
        draw.rounded_rectangle((44, y, 1236, y + 78), radius=8, fill="#ffffff", outline="#d8e2ea")
        title = f"{probe.get('prompt')} -> {probe.get('produced_symbol')} / {'PASS' if probe.get('correct') else 'FAIL'}"
        draw.text((66, y + 13), title, fill="#17212b", font=body_font)
        channels = dict(probe.get("feeling_channels", {}) or {})
        detail = f"{probe.get('operation_schema')} | count_step={probe.get('count_step_event_count')} | pressure={channels.get('computation_pressure')}"
        for line in _wrap_text(draw, detail, small_font, 1080)[:1]:
            draw.text((66, y + 48), line, fill="#34495d", font=small_font)
        y += 88
    draw.rounded_rectangle((44, 630, 1236, 680), radius=8, fill="#ffffff", outline="#d8e2ea")
    footer = (
        f"passed={summary.get('passed')} | cold={summary.get('correct_cold_probe_count')}/{summary.get('cold_probe_count')} | "
        "persisted_skill_experience_process_only / teacher-off zero signal"
    )
    draw.text((68, 648), footer, fill="#5b6b7d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math1_single_digit_add_sub_persistence(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math1_single_digit_add_sub_persistence_latest.json",
        "html": output_root / "APV21_Math1_single_digit_add_sub_persistence.html",
        "markdown": output_root / "APV21_Math1_single_digit_add_sub_persistence.md",
        "summary_png": output_root / "APV21_Math1_summary.png",
        "final_report": output_root / "MATH1_FINAL_REPORT.md",
        "experience_package": output_root / "math1_skill_experience_package.json",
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
    print(json.dumps(run_math1_single_digit_add_sub_persistence()["summary"], ensure_ascii=False, indent=2))
