from __future__ import annotations

import io

from PIL import Image, ImageDraw

from core.action import ActionConsequencePlanner
from core.action.parameter_memory import ActionParameterMemory
from core.runtime.engine import APV21Runtime


def test_action_parameter_memory_learns_gaze_delta_style_from_feedback() -> None:
    memory = ActionParameterMemory(learning_rate=0.35, support_scale=0.25, max_drive_bias=0.3)
    selected = {
        "action_id": "action::move_gaze_to",
        "params": {"target": "vision_obj::right", "x": 0.78, "y": 0.32, "bbox_norm": [0.78, 0.32, 0.18, 0.22]},
        "predicted_outcome": {"reward": 0.1},
    }
    event = {
        "schema_id": "visual_gaze_control_event/v1",
        "tick_index": 2,
        "action_id": "action::move_gaze_to",
        "target": "vision_obj::right",
        "old_center_x": 0.50,
        "old_center_y": 0.50,
        "center_x": 0.78,
        "center_y": 0.32,
        "movement_distance": 0.332,
        "bbox_norm": [0.78, 0.32, 0.18, 0.22],
        "reason": "visual_attention_pressure_target",
    }

    estimate = memory.record(
        action_id="action::move_gaze_to",
        selected_action=selected,
        control_event=event,
        observed_feedback={"reward": 0.42, "punishment": 0.02, "correctness": 0.38, "confidence": 0.92},
        tick_index=2,
    )
    assert estimate["support"] > 0.0
    assert estimate["drive_bias"] > 0.0
    assert estimate["best_record"]["delta_norm"] == [0.28, -0.18]
    assert estimate["best_record"]["bbox_norm"] == [0.78, 0.32, 0.18, 0.22]

    similar = memory.estimate(
        action_id="action::move_gaze_to",
        proposed_params={"x": 0.80, "y": 0.30, "bbox_norm": [0.80, 0.30, 0.18, 0.22]},
        current_gaze={"center_x": 0.50, "center_y": 0.50},
    )
    assert similar["similarity"] > 0.88
    assert similar["drive_bias"] > 0.0


def test_visual_target_fatigue_softly_promotes_unseen_alternative() -> None:
    planner = _planner()
    seen = _visual_item("vision_obj::seen", x=0.50, y=0.32, precision=0.92, gain=0.86, cp=0.42)
    other = _visual_item("vision_obj::other", x=0.78, y=0.58, precision=0.22, gain=0.0, cp=0.36)

    first = planner.plan(
        tick_index=0,
        state_snapshot_items=[seen, other],
        attention_trace={"selected_labels": ["vision_obj::seen"], "selected_items": [{**seen, "focus_score": 1.3}], "ranked_items": [{**seen, "focus_score": 1.3}, {**other, "focus_score": 1.0}]},
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {"pressure": 0.1, "dissonance": 0.1, "grasp": 0.2}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
    )
    assert any(row["action_id"] == "action::hold_gaze" for row in first["candidates"])

    planner.record_feedback(
        selected_actions=[
            {
                "action_id": "action::hold_gaze",
                "actuator_id": "actuator::visual_gaze_center",
                "params": {"target": "vision_obj::seen", "bbox_norm": [0.50, 0.32, 0.18, 0.22]},
                "predicted_outcome": {},
            }
        ],
        observed_feedback={"reward": 0.30, "punishment": 0.02, "correctness": 0.30, "confidence": 0.9},
        parameter_events=[
            {
                "schema_id": "visual_gaze_control_event/v1",
                "tick_index": 0,
                "action_id": "action::hold_gaze",
                "target": "vision_obj::seen",
                "old_center_x": 0.50,
                "old_center_y": 0.32,
                "center_x": 0.50,
                "center_y": 0.32,
                "movement_distance": 0.0,
                "bbox_norm": [0.50, 0.32, 0.18, 0.22],
            }
        ],
    )

    second = planner.plan(
        tick_index=1,
        state_snapshot_items=[seen, other],
        attention_trace={"selected_labels": ["vision_obj::seen"], "selected_items": [{**seen, "focus_score": 1.3}], "ranked_items": [{**seen, "focus_score": 1.3}, {**other, "focus_score": 1.0}]},
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {"pressure": 0.1, "dissonance": 0.1, "grasp": 0.2}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
    )
    seen_move = next(row for row in second["candidates"] if row["action_id"] in {"action::hold_gaze", "action::zoom_visual_focus"} and row["params"].get("target") == "vision_obj::seen")
    assert any("target_fatigue=" in note and not note.endswith("0.0") for note in seen_move["notes"])
    assert second["drive_state"]["visual_target_fatigue"]["vision_obj::seen"] > 0.0
    visual_targets = [
        row
        for row in second["candidates"]
        if row["action_id"] in {"action::move_gaze_to", "action::hold_gaze", "action::zoom_visual_focus"}
    ]
    assert any(row["params"].get("target") == "vision_obj::other" for row in visual_targets)


def test_peripheral_orientation_pressure_can_interrupt_hold_gaze_outcome_bias() -> None:
    planner = _planner_with_outcome_bias()
    seen = _visual_item("vision_obj::seen", x=0.50, y=0.32, precision=0.92, gain=1.0, cp=0.70)
    seen["real_energy"] = 1.0
    other = _visual_item("vision_obj::other", x=0.82, y=0.55, precision=0.18, gain=0.0, cp=0.75)
    other["real_energy"] = 0.95
    other["anchor_meta"]["salience"] = 0.95
    other["numeric_features"]["vision.motion_vector"] = [0.12, 0.0, 0.12]

    for tick in range(2):
        planner.record_feedback(
            selected_actions=[
                {
                    "action_id": "action::hold_gaze",
                    "actuator_id": "actuator::visual_gaze_center",
                    "params": {"target": "vision_obj::seen", "bbox_norm": [0.50, 0.32, 0.18, 0.22]},
                    "predicted_outcome": {},
                }
            ],
            observed_feedback={"reward": 0.55, "punishment": 0.02, "correctness": 0.45, "confidence": 0.9},
            parameter_events=[],
        )
        planner._advance_tick(tick + 1)

    trace = planner.plan(
        tick_index=20,
        state_snapshot_items=[seen, other],
        attention_trace={
            "selected_labels": ["vision_obj::seen"],
            "selected_items": [{**seen, "focus_score": 2.0}],
            "ranked_items": [{**seen, "focus_score": 2.0}, {**other, "focus_score": 1.3}],
        },
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {"pressure": 0.45, "dissonance": 0.24, "grasp": 0.2}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
    )

    visual_domain = next(
        row
        for row in trace["competition_trace"]["domains"]
        if row["conflict_domain"] == "single_visual_center"
    )
    selected_visual = [
        row
        for row in trace["selected_actions"]
        if row["action_id"] in {"action::move_gaze_to", "action::hold_gaze"}
    ]
    assert visual_domain["winner_action_id"] == "action::move_gaze_to"
    assert selected_visual and selected_visual[0]["params"]["target"] == "vision_obj::other"
    assert selected_visual[0].get("visual_orientation_pressure", 0.0) > 0.0
    assert any(
        row["action_id"] == "action::hold_gaze" and row.get("visual_orientation_hold_discount", 0.0) > 0.0
        for row in trace["candidates"]
    )


def test_runtime_feedback_records_parameterized_visual_gaze_learning_event() -> None:
    runtime = APV21Runtime()
    image_bytes = _three_object_image_bytes()
    first = runtime.process_multimodal_tick("look", image_bytes=image_bytes, audio_bytes=None, trace_mode="debug")
    assert first["action"]["visual_gaze"]["events"]
    second = runtime.process_multimodal_tick("look", image_bytes=image_bytes, audio_bytes=None, trace_mode="debug")

    feedback = second["action_feedback"]
    assert feedback["applied"] is True
    assert feedback["planner_feedback"]["parameter_memory"]["schema_id"] == "action_parameter_memory/v1"
    events = feedback["structured_learning_events"]
    gaze_events = [
        event
        for event in events
        if event["event_type"] == "action_outcome"
        and event["evidence"].get("parameter_events")
    ]
    assert gaze_events
    evidence = gaze_events[0]["evidence"]
    assert evidence["parameter_events"][0]["schema_id"] == "visual_gaze_control_event/v1"
    assert "parameter_memory_estimate" in evidence


def _planner() -> ActionConsequencePlanner:
    return ActionConsequencePlanner(
        enabled=True,
        selection_threshold=0.10,
        max_selected_actions=4,
        fatigue_decay=0.90,
        fatigue_step=0.0,
        bias_learning_rate=0.0,
        bias_gain=0.0,
        confidence_gain=0.18,
        wait_base_drive=0.08,
        outcome_memory_support_scale=0.25,
    )


def _planner_with_outcome_bias() -> ActionConsequencePlanner:
    return ActionConsequencePlanner(
        enabled=True,
        selection_threshold=0.10,
        max_selected_actions=4,
        fatigue_decay=0.92,
        fatigue_step=0.0,
        bias_learning_rate=0.0,
        bias_gain=0.0,
        confidence_gain=0.18,
        wait_base_drive=0.08,
        outcome_memory_support_scale=0.25,
        outcome_memory_max_drive_bias=0.75,
    )


def _visual_item(label: str, *, x: float, y: float, precision: float, gain: float, cp: float) -> dict:
    return {
        "sa_label": label,
        "display_text": label,
        "family": "vision_object",
        "source_type": "vision_numeric",
        "real_energy": 0.74,
        "virtual_energy": 0.05,
        "cognitive_pressure": cp,
        "numeric_features": {"vision.motion_vector": [0.0, 0.0, 0.0]},
        "anchor_meta": {
            "bbox_norm": [x, y, 0.18, 0.22],
            "sampling_focus": {"precision": precision, "gain": gain, "distance": 1.0 - gain},
            "gaze_center_x": 0.50,
            "gaze_center_y": 0.32,
        },
    }


def _three_object_image_bytes() -> bytes:
    image = Image.new("RGB", (160, 100), (238, 240, 242))
    draw = ImageDraw.Draw(image)
    draw.rectangle((14, 26, 48, 74), fill=(60, 110, 220), outline=(20, 35, 70), width=3)
    draw.ellipse((65, 18, 95, 48), fill=(245, 190, 70), outline=(85, 65, 28), width=3)
    draw.rectangle((112, 20, 148, 80), fill=(230, 80, 58), outline=(70, 35, 28), width=3)
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()
