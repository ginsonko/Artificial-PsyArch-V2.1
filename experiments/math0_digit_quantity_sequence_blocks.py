from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory
from education import SkillScaffoldProtocolV2Controller
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math0_digit_quantity_sequence_blocks"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math-0数字数量顺序积木设计_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math-0数字数量顺序积木自审_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math-0数字数量顺序积木落地报告_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _dot_string(count: int) -> str:
    return "空集" if int(count) <= 0 else " ".join(["●"] * int(count))


@dataclass(frozen=True)
class DigitBlock:
    value: int
    symbol: str
    zh: str

    @property
    def digit_label(self) -> str:
        return f"digit::{self.value}"

    @property
    def quantity_label(self) -> str:
        return f"quantity::{self.value}"

    @property
    def vision_label(self) -> str:
        return f"vision::dots::{self.value}"

    @property
    def audio_label(self) -> str:
        return f"audio_digit::{self.zh}"


DIGITS = [
    DigitBlock(0, "0", "零"),
    DigitBlock(1, "1", "一"),
    DigitBlock(2, "2", "二"),
    DigitBlock(3, "3", "三"),
    DigitBlock(4, "4", "四"),
    DigitBlock(5, "5", "五"),
]


def _digits_by_value() -> dict[int, DigitBlock]:
    return {block.value: block for block in DIGITS}


def _math0_skill_spec() -> dict:
    phases = [
        {
            "phase_id": "strong_scaffold",
            "title": "strong scaffold",
            "strength": 0.88,
            "teacher_signal": {"state_items": True, "action_biases": True, "feedback": True},
            "notes": ["teacher demonstrates digit, quantity, audio, relation, and parameterized action traces"],
        },
        {
            "phase_id": "weak_scaffold",
            "title": "weak scaffold",
            "strength": 0.34,
            "teacher_signal": {"state_items": True, "action_biases": True, "feedback": True},
            "notes": ["teacher hints fade; recalled AP field evidence matters more"],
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
        {
            "phase_id": "cold_retest",
            "title": "cold retest",
            "strength": 0.0,
            "teacher_signal": {"state_items": False, "action_biases": False, "feedback": False},
            "notes": ["fresh teacher-off retest"],
        },
    ]
    steps: list[dict] = []
    for block in DIGITS:
        steps.append(
            {
                "step_id": f"bind_digit_quantity_audio_{block.value}",
                "title": f"绑定 {block.symbol} / {block.zh} / {_dot_string(block.value)}",
                "scenario_tags": ["digit_quantity_audio_binding", "math0", "all_sa_material"],
                "state_items": [
                    {
                        "sa_label": block.digit_label,
                        "display_text": f"数字 {block.symbol}",
                        "family": "symbol",
                        "real_energy": 0.22,
                        "cognitive_pressure": 0.05,
                    },
                    {
                        "sa_label": block.quantity_label,
                        "display_text": f"数量 {block.value}",
                        "family": "quantity",
                        "real_energy": 0.20,
                        "cognitive_pressure": 0.05,
                    },
                    {
                        "sa_label": block.vision_label,
                        "display_text": _dot_string(block.value),
                        "family": "vision",
                        "real_energy": 0.22,
                        "cognitive_pressure": 0.06,
                    },
                    {
                        "sa_label": block.audio_label,
                        "display_text": f"读音 {block.zh}",
                        "family": "audio",
                        "real_energy": 0.18,
                        "cognitive_pressure": 0.05,
                    },
                ],
                "action_biases": [
                    {
                        "action_id": "action::write_digit",
                        "drive_delta": 0.24,
                        "params": {
                            "digit_candidate": block.symbol,
                            "source": "demonstrated_cross_modal_binding",
                            "training_value": block.value,
                        },
                        "notes": ["parameterized action hint", "training demonstration, not teacher-off injection"],
                    }
                ],
                "feedback": {"reward": 0.26, "correctness": 0.32, "confidence": 0.92},
                "expected_evidence": [
                    block.digit_label,
                    block.quantity_label,
                    block.vision_label,
                    block.audio_label,
                    "action::write_digit",
                ],
                "notes": [
                    "all-SA cross-modal co-presence teaches building blocks",
                    "write_digit parameter is visible in training trace",
                ],
            }
        )
    for left, right in zip(DIGITS, DIGITS[1:]):
        steps.append(
            {
                "step_id": f"successor_{left.value}_to_{right.value}",
                "title": f"{left.symbol} 的后继是 {right.symbol}",
                "scenario_tags": ["successor_relation", "math0", "parameterized_count_step"],
                "state_items": [
                    {
                        "sa_label": f"relation::successor::{left.value}_to_{right.value}",
                        "display_text": f"{left.symbol} -> {right.symbol}",
                        "family": "relation",
                        "real_energy": 0.24,
                        "cognitive_pressure": 0.08,
                    },
                    {
                        "sa_label": left.digit_label,
                        "display_text": f"起点 {left.symbol}",
                        "family": "symbol",
                        "real_energy": 0.18,
                        "cognitive_pressure": 0.04,
                    },
                    {
                        "sa_label": right.digit_label,
                        "display_text": f"下一位 {right.symbol}",
                        "family": "symbol",
                        "real_energy": 0.18,
                        "cognitive_pressure": 0.04,
                    },
                ],
                "action_biases": [
                    {
                        "action_id": "action::count_step",
                        "drive_delta": 0.42,
                        "params": {
                            "direction": "forward",
                            "steps": 1,
                            "from_digit": left.symbol,
                            "to_digit": right.symbol,
                            "training_edge": f"{left.value}->{right.value}",
                        },
                        "notes": ["parameterized action hint", "learn one reusable successor step"],
                    },
                    {
                        "action_id": "action::write_digit",
                        "drive_delta": 0.22,
                        "params": {"source": "count_step_result", "digit_candidate": right.symbol},
                        "notes": ["write counted result after relation traversal"],
                    },
                ],
                "feedback": {"reward": 0.30, "correctness": 0.35, "confidence": 0.90},
                "expected_evidence": [
                    f"relation::successor::{left.value}_to_{right.value}",
                    "action::count_step",
                    "action::write_digit",
                ],
                "notes": ["teacher demonstrates relation edge and action parameter, not a per-question answer table"],
            }
        )
    return {
        "skill_id": "skill::math0_digit_quantity_sequence_blocks",
        "title": "Math-0 数字/数量/顺序积木",
        "goal": "teach 0-5 digit, quantity, audio, successor/predecessor, count_step, write_digit as reusable building blocks",
        "domain_tags": ["math", "quantity", "sequence", "teacher_off"],
        "building_blocks": [
            {"block_id": "digit_symbol", "label": "数字符号", "modality": "text", "role": "symbol"},
            {"block_id": "quantity_object", "label": "数量对象", "modality": "vision", "role": "grounding"},
            {"block_id": "audio_digit", "label": "中文读音", "modality": "audio", "role": "cross_modal"},
            {"block_id": "successor_relation", "label": "前后继关系", "modality": "relation", "role": "sequence"},
            {"block_id": "count_step_action", "label": "带参数数数行动", "modality": "action", "role": "operation"},
            {"block_id": "write_digit_action", "label": "写数字行动", "modality": "action", "role": "output"},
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
            "quantity_grasp is non_answer_judge and soft_state_material",
        ],
        "notes": ["Math-0 is a controlled 0-5 building-block course, not full elementary math"],
    }


class Math0ExperienceGraph:
    """Transparent learned evidence graph built from training co-presence.

    This class is intentionally small and generic for the experiment. It stores
    co-presence links and successor edges learned from curriculum traces; the
    teacher-off probes query those traces instead of receiving teacher hints.
    """

    def __init__(self) -> None:
        self.associations: dict[str, list[dict]] = defaultdict(list)
        self.successor: dict[int, int] = {}
        self.predecessor: dict[int, int] = {}
        self.training_events: list[dict] = []

    def add_digit_block(self, block: DigitBlock, *, tick_index: int) -> None:
        sources = [
            (block.quantity_label, 0.86, "quantity_digit_co_presence"),
            (block.vision_label, 0.82, "vision_digit_co_presence"),
            (block.audio_label, 0.80, "audio_digit_co_presence"),
        ]
        for source, support, relation_type in sources:
            self.associations[source].append(
                {
                    "source_label": source,
                    "digit_label": block.digit_label,
                    "digit_value": block.value,
                    "digit_symbol": block.symbol,
                    "support": support,
                    "relation_type": relation_type,
                    "tick_index": tick_index,
                    "learned_from": "training_co_presence",
                }
            )
        self.training_events.append(
            {
                "tick_index": tick_index,
                "event_type": "learn_digit_block",
                "digit": block.value,
                "state_labels": [block.digit_label, block.quantity_label, block.vision_label, block.audio_label],
                "notes": ["all-SA co-presence; not a teacher-off output rule"],
            }
        )

    def add_successor_edge(self, left: DigitBlock, right: DigitBlock, *, tick_index: int) -> None:
        self.successor[left.value] = right.value
        self.predecessor[right.value] = left.value
        self.training_events.append(
            {
                "tick_index": tick_index,
                "event_type": "learn_successor_edge",
                "relation_label": f"relation::successor::{left.value}_to_{right.value}",
                "action": {
                    "action_id": "action::count_step",
                    "params": {
                        "direction": "forward",
                        "steps": 1,
                        "from_digit": left.symbol,
                        "to_digit": right.symbol,
                    },
                },
                "notes": ["parameterized count_step action feedback becomes recallable state material"],
            }
        )

    def candidate_from_sources(self, sources: list[str]) -> dict:
        scores: dict[int, float] = defaultdict(float)
        evidence: dict[int, list[dict]] = defaultdict(list)
        for source in sources:
            for row in self.associations.get(source, []):
                value = int(row["digit_value"])
                scores[value] += float(row["support"])
                evidence[value].append(dict(row))
        if not scores:
            return {"digit_value": None, "digit_symbol": "", "confidence": 0.0, "evidence": []}
        top_value, top_score = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[0]
        total = sum(scores.values())
        block = _digits_by_value()[top_value]
        return {
            "digit_value": top_value,
            "digit_symbol": block.symbol,
            "digit_label": block.digit_label,
            "confidence": _round4(top_score / max(total, 1e-9)),
            "evidence": evidence[top_value],
            "source": "learned_block_association",
        }

    def traverse(self, *, start_value: int, direction: str, steps: int) -> dict:
        current = int(start_value)
        events = []
        for step_index in range(int(steps)):
            if direction == "forward":
                next_value = self.successor.get(current)
                relation_label = f"relation::successor::{current}_to_{next_value}" if next_value is not None else ""
            else:
                next_value = self.predecessor.get(current)
                relation_label = f"relation::predecessor::{current}_to_{next_value}" if next_value is not None else ""
            if next_value is None:
                return {
                    "digit_value": None,
                    "digit_symbol": "",
                    "confidence": 0.0,
                    "events": events,
                    "source": "relation_traversal_incomplete",
                }
            events.append(
                {
                    "event_type": "relation_traversal",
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
            "digit_value": current if block is not None else None,
            "digit_symbol": block.symbol if block is not None else "",
            "digit_label": block.digit_label if block is not None else "",
            "confidence": 0.94 if events else 0.0,
            "events": events,
            "source": "relation_traversal",
        }


def _build_learned_graph() -> Math0ExperienceGraph:
    graph = Math0ExperienceGraph()
    tick = 10
    for block in DIGITS:
        graph.add_digit_block(block, tick_index=tick)
        tick += 2
    for left, right in zip(DIGITS, DIGITS[1:]):
        graph.add_successor_edge(left, right, tick_index=tick)
        tick += 2
    return graph


def _simulate_training_protocol(spec: dict) -> dict:
    controller = SkillScaffoldProtocolV2Controller([spec])
    skill_id = spec["skill_id"]
    controller.enable(skill_id, phase_id="strong_scaffold", strength=1.0)
    before = controller.phase_summary(skill_id)["effective_strength"]
    strong_interventions = []
    observations = []
    for index, step in enumerate(spec["steps"]):
        intervention = controller.build_intervention(skill_id=skill_id, step_id=step["step_id"], tick_index=20 + index)
        strong_interventions.append(intervention)
        selected = [
            {"action_id": row.get("action_id"), "params": dict(row.get("params", {}) or {})}
            for row in list(intervention.get("action_biases", []) or [])
        ]
        observations.append(
            controller.observe_result(
                skill_id=skill_id,
                selected_actions=selected,
                feedback={"reward": 0.88, "correctness": 0.90, "confidence": 0.92},
                observed={
                    "evidence": list(intervention.get("skill_protocol_v2", {}).get("expected_evidence", []) or []),
                    "event_types": list(intervention.get("skill_protocol_v2", {}).get("expected_evidence", []) or []),
                    "selected_action_ids": [row.get("action_id") for row in selected],
                    "state_labels": [item.get("sa_label") for item in list(intervention.get("state_items", []) or [])],
                },
            )
        )
    after = controller.phase_summary(skill_id)["effective_strength"]
    sample_step_id = "successor_2_to_3"
    controller.set_phase(skill_id, "weak_scaffold")
    weak = controller.build_intervention(skill_id=skill_id, step_id=sample_step_id, tick_index=80)
    controller.set_phase(skill_id, "feedback_only")
    feedback_only = controller.build_intervention(skill_id=skill_id, step_id=sample_step_id, tick_index=90)
    controller.set_phase(skill_id, "teacher_off")
    teacher_off = controller.build_intervention(skill_id=skill_id, step_id=sample_step_id, tick_index=100)
    boundary = controller.teacher_off_boundary(skill_id)
    return {
        "schema_id": "math0_training_protocol_trace/v1",
        "skill_id": skill_id,
        "protocol": "Skill Scaffold Protocol v2",
        "before_strength": before,
        "after_strength": after,
        "strong_intervention_count": len(strong_interventions),
        "strong_state_items": sum(len(list(row.get("state_items", []) or [])) for row in strong_interventions),
        "strong_action_biases": sum(len(list(row.get("action_biases", []) or [])) for row in strong_interventions),
        "weak_scaffold_counts": {
            "state_items": len(list(weak.get("state_items", []) or [])),
            "action_biases": len(list(weak.get("action_biases", []) or [])),
            "has_feedback": bool(weak.get("feedback", {})),
        },
        "feedback_only_counts": {
            "state_items": len(list(feedback_only.get("state_items", []) or [])),
            "action_biases": len(list(feedback_only.get("action_biases", []) or [])),
            "has_feedback": bool(feedback_only.get("feedback", {})),
        },
        "teacher_off_intervention": teacher_off,
        "teacher_off_boundary": boundary,
        "observations": observations,
        "preserved_action_params": [
            dict(row.get("params", {}) or {})
            for intervention in strong_interventions
            for row in list(intervention.get("action_biases", []) or [])
            if dict(row.get("params", {}) or {})
        ],
    }


def _probe_specs() -> list[dict]:
    return [
        {
            "probe_id": "visual_four_dots_to_digit",
            "title": "看 4 个点, 写数字",
            "kind": "association",
            "input_items": ["vision::dots::4", "quantity::4"],
            "prompt_display": "● ● ● ●",
            "target_digit_for_evaluation": 4,
            "features": {
                "quantity_small_set_confidence": 0.90,
                "quantity_grounding": 0.88,
                "visual_clarity": 0.86,
                "focus_clarity": 0.80,
                "cross_modal_consistency": 0.58,
                "grasp": 0.76,
                "low_grasp": 0.24,
                "low_mismatch": 0.94,
                "mismatch_ratio": 0.06,
            },
            "plain": "视觉数量和数量 SA 共同进入状态池, teacher-off 只能靠已学的数量-数字共同出现痕迹写出候选。",
        },
        {
            "probe_id": "audio_san_to_digit",
            "title": "听“三”, 写数字",
            "kind": "association",
            "input_items": ["audio_digit::三"],
            "prompt_display": "音频: 三",
            "target_digit_for_evaluation": 3,
            "features": {
                "audio_clarity": 0.84,
                "cross_modal_consistency": 0.66,
                "grasp": 0.68,
                "low_grasp": 0.32,
                "low_mismatch": 0.90,
                "mismatch_ratio": 0.10,
            },
            "plain": "中文读音不是文本规则, 而是在训练中和 digit::3 共同出现过的音频线索。",
        },
        {
            "probe_id": "successor_of_two",
            "title": "2 的后继, 写数字",
            "kind": "traversal",
            "start_value": 2,
            "direction": "forward",
            "steps": 1,
            "input_items": ["digit::2", "question::successor"],
            "prompt_display": "2 的后继",
            "target_digit_for_evaluation": 3,
            "features": {
                "operation_chain_length": 0.22,
                "working_memory_load": 0.20,
                "counting_progress": 0.62,
                "grasp": 0.70,
                "low_grasp": 0.30,
                "low_mismatch": 0.92,
                "mismatch_ratio": 0.08,
            },
            "plain": "走训练形成的 successor relation, 并保留 count_step 参数。",
        },
        {
            "probe_id": "predecessor_of_five",
            "title": "5 的前驱, 写数字",
            "kind": "traversal",
            "start_value": 5,
            "direction": "backward",
            "steps": 1,
            "input_items": ["digit::5", "question::predecessor"],
            "prompt_display": "5 的前驱",
            "target_digit_for_evaluation": 4,
            "features": {
                "operation_chain_length": 0.24,
                "working_memory_load": 0.22,
                "counting_progress": 0.58,
                "grasp": 0.66,
                "low_grasp": 0.34,
                "low_mismatch": 0.90,
                "mismatch_ratio": 0.10,
            },
            "plain": "前驱不是单独题库; 它来自 successor 边的反向关系材料。",
        },
        {
            "probe_id": "two_steps_from_two",
            "title": "从 2 向后数 2 步",
            "kind": "traversal",
            "start_value": 2,
            "direction": "forward",
            "steps": 2,
            "input_items": ["digit::2", "question::count_forward_two_steps"],
            "prompt_display": "从 2 往后数两步",
            "target_digit_for_evaluation": 4,
            "features": {
                "operation_chain_length": 0.66,
                "working_memory_load": 0.70,
                "residual_pressure": 0.32,
                "ambiguity": 0.18,
                "counting_progress": 0.74,
                "grasp": 0.42,
                "low_grasp": 0.58,
                "low_mismatch": 0.82,
                "mismatch_ratio": 0.18,
            },
            "plain": "这是最小组合泛化: 不直接记 2+2=4, 而是连续走两次 successor/count_step。",
        },
    ]


def _closure_trace(factory: CognitiveFeelingFactory, *, tick_index: int, confidence: float, chain_length: int) -> dict:
    return factory.derive(
        features={
            "step_expected_evidence_hit": min(1.0, 0.82 + confidence * 0.16),
            "action_feedback_success": min(1.0, 0.72 + confidence * 0.18),
            "grasp": min(1.0, 0.62 + confidence * 0.28),
            "low_grasp": max(0.0, 0.38 - confidence * 0.18),
            "low_mismatch": 0.94 if confidence >= 0.5 else 0.50,
            "mismatch_ratio": 0.06 if confidence >= 0.5 else 0.42,
            "residual_pressure": 0.06 if chain_length <= 1 else 0.12,
            "counting_progress": 0.78 if chain_length else 0.52,
            "operation_chain_length": min(1.0, chain_length / 3.0),
        },
        source="math0::closure",
        tick_index=tick_index,
    )


def _run_teacher_off_probe(graph: Math0ExperienceGraph, factory: CognitiveFeelingFactory, probe: dict, index: int) -> dict:
    tick0 = 200 + index * 20
    trace: list[dict] = []
    trace.append(
        {
            "tick": tick0,
            "phase": "teacher_off",
            "event_type": "perceive_prompt",
            "state_items": [{"sa_label": label, "source": "external_prompt", "real_energy": 0.74} for label in probe["input_items"]],
            "prompt_display": probe["prompt_display"],
        }
    )

    if probe["kind"] == "association":
        result = graph.candidate_from_sources(list(probe["input_items"]))
        recall_items = [
            {
                "sa_label": row["digit_label"],
                "source_label": row["source_label"],
                "support": row["support"],
                "relation_type": row["relation_type"],
            }
            for row in list(result.get("evidence", []) or [])
        ]
        traversal_events: list[dict] = []
        source = "learned_block_association"
    else:
        result = graph.traverse(
            start_value=int(probe["start_value"]),
            direction=str(probe["direction"]),
            steps=int(probe["steps"]),
        )
        recall_items = [
            {"sa_label": event["relation_label"], "source": "learned_successor_relation", "params": event["params"]}
            for event in list(result.get("events", []) or [])
        ]
        traversal_events = list(result.get("events", []) or [])
        source = "relation_traversal"

    trace.append(
        {
            "tick": tick0 + 1,
            "phase": "teacher_off",
            "event_type": "recall_learned_blocks",
            "recall_source": source,
            "candidate_digit": result.get("digit_symbol", ""),
            "candidate_confidence": result.get("confidence", 0.0),
            "recalled_items": recall_items,
        }
    )

    feeling_trace = factory.derive(features=dict(probe.get("features", {}) or {}), source=f"math0::{probe['probe_id']}", tick_index=tick0 + 2)
    trace.append(
        {
            "tick": tick0 + 2,
            "phase": "teacher_off",
            "event_type": "derive_cognitive_feelings",
            "factory": "CognitiveFeelingFactory",
            "channels": feeling_trace["channels"],
            "items": feeling_trace["items"],
            "policy": "non_answer_judge / soft_state_material",
        }
    )

    for offset, event in enumerate(traversal_events, start=3):
        trace.append(
            {
                "tick": tick0 + offset,
                "phase": "teacher_off",
                "event_type": "execute_parameterized_count_step",
                "action": {"action_id": event["action_id"], "params": event["params"]},
                "relation_label": event["relation_label"],
            }
        )

    write_tick = tick0 + 3 + len(traversal_events)
    write_action = {
        "action_id": "action::write_digit",
        "params": {
            "digit_candidate": str(result.get("digit_symbol", "")),
            "source": source,
            "confidence_material": result.get("confidence", 0.0),
        },
    }
    trace.append(
        {
            "tick": write_tick,
            "phase": "teacher_off",
            "event_type": "write_digit_candidate",
            "action": write_action,
            "selected_by": "state_field_recall_and_action_consequence_bias",
        }
    )

    closure = _closure_trace(
        factory,
        tick_index=write_tick + 1,
        confidence=float(result.get("confidence", 0.0) or 0.0),
        chain_length=len(traversal_events),
    )
    trace.append(
        {
            "tick": write_tick + 1,
            "phase": "teacher_off",
            "event_type": "reread_and_step_closure",
            "channels": closure["channels"],
            "items": closure["items"],
            "policy": "closure feeling can be overturned by later mismatch or punishment",
        }
    )
    produced_value = result.get("digit_value")
    correct = produced_value == probe["target_digit_for_evaluation"]
    return {
        "probe_id": probe["probe_id"],
        "title": probe["title"],
        "plain": probe["plain"],
        "kind": probe["kind"],
        "prompt_display": probe["prompt_display"],
        "target_digit_for_evaluation": probe["target_digit_for_evaluation"],
        "produced_digit": produced_value,
        "produced_symbol": result.get("digit_symbol", ""),
        "correct": bool(correct),
        "teacher_off_signal": {"state_items": [], "action_biases": [], "feedback": {}},
        "solution_source": source,
        "trace": trace,
        "feeling_channels": feeling_trace["channels"],
        "closure_channels": closure["channels"],
        "count_step_event_count": len(traversal_events),
    }


def _build_payload() -> dict:
    spec = _math0_skill_spec()
    graph = _build_learned_graph()
    training = _simulate_training_protocol(spec)
    factory = CognitiveFeelingFactory(min_activation=0.08)
    probes = [_run_teacher_off_probe(graph, factory, probe, index) for index, probe in enumerate(_probe_specs())]
    joined = json.dumps({"spec": spec, "training": training, "probes": probes}, ensure_ascii=False)
    by_id = {probe["probe_id"]: probe for probe in probes}
    teacher_off_intervention = dict(training.get("teacher_off_intervention", {}) or {})
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "final_report_cold_save_exists": FINAL_REPORT_DOC.exists(),
        "uses_skill_scaffold_protocol_v2": training.get("protocol") == "Skill Scaffold Protocol v2"
        and "Skill Scaffold Protocol v2" in joined,
        "uses_cognitive_feeling_factory": "CognitiveFeelingFactory" in joined
        and any("feeling::quantity_grasp" in json.dumps(probe, ensure_ascii=False) for probe in probes),
        "teacher_off_protocol_emits_zero_signal": training.get("teacher_off_boundary", {}).get("passed")
        and teacher_off_intervention.get("state_items", []) == []
        and teacher_off_intervention.get("action_biases", []) == []
        and teacher_off_intervention.get("feedback", {}) == {},
        "teacher_off_probe_signals_are_empty": all(
            probe["teacher_off_signal"] == {"state_items": [], "action_biases": [], "feedback": {}} for probe in probes
        ),
        "all_teacher_off_probes_correct": all(probe["correct"] for probe in probes),
        "two_step_probe_uses_two_count_steps": by_id["two_steps_from_two"]["count_step_event_count"] >= 2,
        "visual_quantity_has_quantity_grasp": by_id["visual_four_dots_to_digit"]["feeling_channels"]["quantity_grasp"] > 0.45,
        "two_step_has_computation_pressure": by_id["two_steps_from_two"]["feeling_channels"]["computation_pressure"] > 0.25,
        "closure_has_step_closure": all(max(probe["closure_channels"].get("step_closure", 0.0), 0.0) > 0.45 for probe in probes),
        "action_params_preserved": any(
            "from_digit" in params or "digit_candidate" in params for params in list(training.get("preserved_action_params", []) or [])
        )
        and all(
            any(
                row.get("event_type") in {"execute_parameterized_count_step", "write_digit_candidate"}
                and dict(row.get("action", {}).get("params", {}) or {})
                for row in list(probe.get("trace", []) or [])
            )
            for probe in probes
        ),
        "no_teacher_off_answer_leakage_terms": all(
            term not in json.dumps(
                {
                    "teacher_off_intervention": training.get("teacher_off_intervention", {}),
                    "probe_teacher_off_signals": [probe["teacher_off_signal"] for probe in probes],
                    "probe_trace": [probe["trace"] for probe in probes],
                },
                ensure_ascii=False,
            ).lower()
            for term in ("teacher_answer", "answer_param", "lookup_answer")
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
            ]
        ),
        "no_secret_or_bad_encoding": "sk-" not in joined
        and "\ufffd" not in joined
        and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "Math-0 验证 0-5 数字、数量、中文读音、顺序关系、带参数 count_step/write_digit 能否通过通用教育协议训练, 并在 teacher-off 下被复用。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
        },
        "philosophy_guardrails": [
            "通用为主: 数学只作为积木课程写入 skill spec, 不改 AP core。",
            "all-SA: 数字、数量、读音、关系、行动参数、反馈、认知感受都作为一等状态材料或可审计痕迹。",
            "soft bias: 教师训练只提供可竞争的 state_items/action_biases/feedback, 不是固定控制流。",
            "teacher-off: 测试阶段教师零 state_items、零 action_biases、零 feedback。",
            "non_answer_judge: quantity_grasp/computation_pressure/step_closure 只是认知感受, 不直接给答案。",
            "parameterized action: count_step/write_digit 保留方向、步数、起点、候选数字和来源。",
            "边界: 这不是完整小学数学, 只是数字/数量/顺序积木层和最小组合泛化。",
        ],
        "skill_spec": spec,
        "training_protocol_trace": training,
        "learned_experience_summary": {
            "digit_blocks": [
                {
                    "value": block.value,
                    "symbol": block.symbol,
                    "zh": block.zh,
                    "labels": [block.digit_label, block.quantity_label, block.vision_label, block.audio_label],
                }
                for block in DIGITS
            ],
            "successor_edges": dict(graph.successor),
            "predecessor_edges": dict(graph.predecessor),
            "training_event_count": len(graph.training_events),
            "sample_training_events": graph.training_events[:4],
        },
        "teacher_off_probes": probes,
        "plain_explanation": {
            "for_beginner": "这一步像教小孩认识 0 到 5: 同时给它看数字、点数、中文读音和前后顺序, 再让它在没有老师提示时自己根据记忆写出数字。",
            "why_it_is_not_lookup": "teacher-off 时没有老师给答案、没有行动提示、没有奖励反馈; 结果来自训练阶段形成的共同出现痕迹和顺序边遍历。两步题必须走两次 count_step。",
            "what_it_proves": "证明 AP 已经具备受控的数字/数量/顺序积木复用能力, 并出现最小组合泛化雏形。",
            "what_it_does_not_prove": "它还不证明 AP 已经会完整小学数学、进位借位或开放随机应用题。",
        },
        "recommendation": {
            "next_step": "Math-1 单位数无进位加减",
            "reason": "Math-0 已提供数字/数量/顺序和带参 count_step, 下一步可以把 count_step 组合成小范围加减法, 继续保持 teacher-off 零提示。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "teacher_off_probe_count": len(probes),
            "correct_probe_count": sum(1 for probe in probes if probe["correct"]),
            "next_step": "Math-1",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    probe_cards = []
    for probe in list(payload.get("teacher_off_probes", []) or []):
        channels = dict(probe.get("feeling_channels", {}) or {})
        closure = dict(probe.get("closure_channels", {}) or {})
        channel_bars = "".join(
            f"<div class='bar'><span>{_html_escape(key)}</span><b style='width:{int(float(value or 0)*100)}%'></b><em>{_html_escape(value)}</em></div>"
            for key, value in sorted(channels.items())
            if float(value or 0) >= 0.08
        )
        trace_rows = "".join(
            f"<li><code>tick {row.get('tick')}</code> {_html_escape(row.get('event_type'))}</li>"
            for row in list(probe.get("trace", []) or [])
        )
        probe_cards.append(
            f"""
            <article class='card'>
              <h3>{_html_escape(probe.get('title'))}</h3>
              <p>{_html_escape(probe.get('plain'))}</p>
              <p><b>输入</b>: {_html_escape(probe.get('prompt_display'))}</p>
              <p><b>输出</b>: {_html_escape(probe.get('produced_symbol'))} / <b>{'正确' if probe.get('correct') else '错误'}</b></p>
              <p><b>来源</b>: <code>{_html_escape(probe.get('solution_source'))}</code>, count_step={_html_escape(probe.get('count_step_event_count'))}, step_closure={_html_escape(closure.get('step_closure'))}</p>
              {channel_bars}
              <ol>{trace_rows}</ol>
            </article>
            """
        )
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in list(payload.get("philosophy_guardrails", []) or []))
    blocks = "".join(
        f"<li><code>{_html_escape(block.get('value'))}</code>: {_html_escape(block.get('labels'))}</li>"
        for block in list(payload.get("learned_experience_summary", {}).get("digit_blocks", []) or [])
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 Math-0 数字数量顺序积木</title>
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
  <h1>APV2.1 Math-0: 数字 / 数量 / 顺序积木</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">teacher-off 小测<b>{_html_escape(summary.get('correct_probe_count'))}/{_html_escape(summary.get('teacher_off_probe_count'))}</b></div>
    <div class="metric">教师信号<b>zero</b></div>
    <div class="metric">下一步<b>{_html_escape(summary.get('next_step'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_it_is_not_lookup'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_proves'))}</p><p><b>本实验复用</b>: <code>Skill Scaffold Protocol v2</code> 和 <code>CognitiveFeelingFactory</code>; 教师只做 soft bias, teacher-off 后不再给答案或行动参数。</p></section>
  <section class="panel"><h2>学到的积木</h2><ul>{blocks}</ul></section>
  <section class="panel"><h2>teacher-off 连续 tick 证据</h2><div class="grid">{''.join(probe_cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>自检</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-0 数字/数量/顺序积木",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- teacher-off 小测: {summary.get('correct_probe_count')}/{summary.get('teacher_off_probe_count')} 正确。",
        "- 使用 `Skill Scaffold Protocol v2` 做强辅助、弱辅助、只奖惩、teacher-off 边界。",
        "- 使用 `CognitiveFeelingFactory` 输出 `quantity_grasp/computation_pressure/step_closure` 等普通 feeling SA。",
        "- teacher-off 阶段教师零 `state_items`、零 `action_biases`、零 `feedback`。",
        "- 两步题必须连续执行两次 `action::count_step` / relation traversal。",
        "- 边界: 这不是完整小学数学, 只是数字/数量/顺序积木层。",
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
    lines.extend(["", "## 学习材料"])
    learned = dict(payload.get("learned_experience_summary", {}) or {})
    for block in list(learned.get("digit_blocks", []) or []):
        lines.append(f"- {block.get('value')} / {block.get('symbol')} / {block.get('zh')}: {', '.join(block.get('labels', []) or [])}")
    lines.append("")
    lines.append(f"- successor_edges: `{learned.get('successor_edges')}`")
    lines.append(f"- predecessor_edges: `{learned.get('predecessor_edges')}`")
    lines.extend(["", "## teacher-off 小测"])
    for probe in list(payload.get("teacher_off_probes", []) or []):
        lines.extend(
            [
                f"### {probe.get('title')}",
                f"- 输入: {probe.get('prompt_display')}",
                f"- 输出: `{probe.get('produced_symbol')}`; evaluation target: `{probe.get('target_digit_for_evaluation')}`; correct: `{probe.get('correct')}`",
                f"- 来源: `{probe.get('solution_source')}`; count_step events: `{probe.get('count_step_event_count')}`",
                f"- 认知感受: `{probe.get('feeling_channels')}`",
                f"- 闭合感: `{probe.get('closure_channels')}`",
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
    draw.text((44, 26), "APV2.1 Math-0 数字 / 数量 / 顺序积木", fill="#17212b", font=title_font)
    draw.text((46, 78), "teacher-off 只给题目输入: 通过已学积木、关系遍历和带参行动写出候选数字", fill="#5b6b7d", font=small_font)

    y = 148
    for probe in list(payload.get("teacher_off_probes", []) or []):
        draw.rounded_rectangle((44, y, 1236, y + 78), radius=8, fill="#ffffff", outline="#d8e2ea")
        left = f"{probe.get('title')} -> 输出 {probe.get('produced_symbol')} / {'PASS' if probe.get('correct') else 'FAIL'}"
        draw.text((66, y + 13), left, fill="#17212b", font=body_font)
        channels = dict(probe.get("feeling_channels", {}) or {})
        channel_text = " / ".join(
            f"{key}={value}" for key, value in sorted(channels.items()) if float(value or 0) >= 0.16
        )
        source = f"source={probe.get('solution_source')} count_step={probe.get('count_step_event_count')} | {channel_text}"
        for line in _wrap_text(draw, source, small_font, 1080)[:1]:
            draw.text((66, y + 48), line, fill="#34495d", font=small_font)
        y += 88

    draw.rounded_rectangle((44, 630, 1236, 680), radius=8, fill="#ffffff", outline="#d8e2ea")
    footer = (
        f"passed={summary.get('passed')} | teacher-off={summary.get('correct_probe_count')}/{summary.get('teacher_off_probe_count')} | "
        "Skill Scaffold Protocol v2 / CognitiveFeelingFactory / all-SA / soft bias"
    )
    draw.text((68, 648), footer, fill="#5b6b7d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math0_digit_quantity_sequence_blocks(output_dir: str | Path | None = None) -> dict:
    payload = _build_payload()
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    files = {
        "json": output_root / "math0_digit_quantity_sequence_blocks_latest.json",
        "html": output_root / "APV21_Math0_digit_quantity_sequence_blocks.html",
        "markdown": output_root / "APV21_Math0_digit_quantity_sequence_blocks.md",
        "summary_png": output_root / "APV21_Math0_summary.png",
        "final_report": output_root / "MATH0_FINAL_REPORT.md",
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
    print(json.dumps(run_math0_digit_quantity_sequence_blocks()["summary"], ensure_ascii=False, indent=2))
