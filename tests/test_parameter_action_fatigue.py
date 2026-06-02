from __future__ import annotations

from core.action import ActionConsequencePlanner
from core.action.registry import action_actuator_id


def _planner() -> ActionConsequencePlanner:
    return ActionConsequencePlanner(
        enabled=True,
        selection_threshold=0.32,
        max_selected_actions=4,
        fatigue_decay=0.84,
        fatigue_step=0.20,
        bias_learning_rate=0.0,
        bias_gain=0.0,
        confidence_gain=0.18,
        wait_base_drive=0.18,
    )


def test_same_parameter_action_gets_short_fatigue_but_different_params_do_not() -> None:
    planner = _planner()
    same_params = {
        "target_channel": "draft",
        "draft_signature": "黄色香蕉在右边",
        "task_context_signature": "scene-a",
    }
    other_params = {
        "target_channel": "draft",
        "draft_signature": "蓝色杯子在右边",
        "task_context_signature": "scene-a",
    }
    selected = [
        {
            "action_id": "action::text_commit",
            "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
            "params": same_params,
            "predicted_outcome": {"reward": 0.5, "correctness": 0.8, "punishment": 0.0, "confidence": 0.8},
        }
    ]
    planner.record_feedback(
        selected_actions=selected,
        observed_feedback={"reward": 0.5, "correctness": 0.8, "punishment": 0.0, "confidence": 0.8},
        parameter_events=[],
    )

    same = planner._parameter_action_fatigue_estimate(  # noqa: SLF001 - targeted white-box test for AP fatigue semantics.
        action_id="action::text_commit",
        actuator_id=action_actuator_id("action::text_commit", "actuator::text_editor"),
        params=same_params,
    )
    other = planner._parameter_action_fatigue_estimate(  # noqa: SLF001
        action_id="action::text_commit",
        actuator_id=action_actuator_id("action::text_commit", "actuator::text_editor"),
        params=other_params,
    )

    assert same["available"] is True
    assert same["fatigue"] > 0.0
    assert other["available"] is False
    assert other["fatigue"] == 0.0
    assert same["signature"] != other["signature"]


def test_parameter_action_fatigue_decays_over_ticks() -> None:
    planner = _planner()
    params = {"target_channel": "draft", "draft_signature": "我喜欢复盘", "task_context_signature": "scene-b"}
    planner.plan(
        tick_index=0,
        state_snapshot_items=[],
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
    )
    selected = [
        {
            "action_id": "action::text_commit",
            "actuator_id": action_actuator_id("action::text_commit", "actuator::text_editor"),
            "params": params,
            "predicted_outcome": {"reward": 0.4, "correctness": 0.7, "punishment": 0.0, "confidence": 0.8},
        }
    ]
    planner.record_feedback(
        selected_actions=selected,
        observed_feedback={"reward": 0.4, "correctness": 0.7, "punishment": 0.0, "confidence": 0.8},
        parameter_events=[],
    )
    before = planner._parameter_action_fatigue_estimate(  # noqa: SLF001
        action_id="action::text_commit",
        actuator_id=action_actuator_id("action::text_commit", "actuator::text_editor"),
        params=params,
    )["fatigue"]
    planner.plan(
        tick_index=10,
        state_snapshot_items=[],
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
    )
    after = planner._parameter_action_fatigue_estimate(  # noqa: SLF001
        action_id="action::text_commit",
        actuator_id=action_actuator_id("action::text_commit", "actuator::text_editor"),
        params=params,
    )["fatigue"]

    assert 0.0 < after < before
