from __future__ import annotations

import io

from PIL import Image, ImageDraw

from core.action import ActionConsequencePlanner, VisualGazeActuator
from core.action.registry import action_actuator_id
from sensors.vision.numeric_sensor import NativeVisionNumericSensor


def test_planner_turns_visual_attention_pressure_into_gaze_target_candidate() -> None:
    planner = ActionConsequencePlanner(
        enabled=True,
        selection_threshold=0.10,
        max_selected_actions=4,
        fatigue_decay=0.9,
        fatigue_step=0.0,
        bias_learning_rate=0.0,
        bias_gain=0.0,
        confidence_gain=0.18,
        wait_base_drive=0.08,
    )
    visual_item = {
        "sa_label": "vision_obj::slot_1",
        "display_text": "right visual object",
        "family": "vision_object",
        "source_type": "vision_numeric",
        "real_energy": 0.92,
        "virtual_energy": 0.03,
        "cognitive_pressure": 0.89,
        "numeric_features": {"vision.motion_vector": [0.05, 0.01, 0.0]},
        "anchor_meta": {
            "bbox_norm": [0.78, 0.32, 0.18, 0.22],
            "sampling_focus": {"precision": 0.25, "gain": 0.0, "distance": 0.46},
        },
    }

    trace = planner.plan(
        tick_index=3,
        state_snapshot_items=[visual_item],
        attention_trace={
            "selected_labels": ["vision_obj::slot_1"],
            "selected_items": [{**visual_item, "focus_score": 1.4}],
            "ranked_items": [{**visual_item, "focus_score": 1.4}],
        },
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {"pressure": 0.12, "dissonance": 0.18, "grasp": 0.2}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
    )

    move = next(row for row in trace["candidates"] if row["action_id"] == "action::move_gaze_to")
    assert move["params"]["target"] == "vision_obj::slot_1"
    assert move["params"]["x"] == 0.78
    assert move["params"]["y"] == 0.32
    assert move["params"]["bbox_norm"] == [0.78, 0.32, 0.18, 0.22]
    assert "cognition_driven_visual_gaze" in move["notes"]
    assert move["params"]["score_components"]["positive_pressure"] > 0.0
    assert any(row["action_id"] == "action::move_gaze_to" for row in trace["selected_actions"])


def test_bbox_gaze_action_changes_next_tick_foveated_sampling_precision() -> None:
    sensor = NativeVisionNumericSensor(max_objects=4)
    image_bytes = _two_object_image_bytes()

    peripheral = sensor.ingest_image_bytes(
        image_bytes,
        tick_index=0,
        focus_state={"center_x": 0.18, "center_y": 0.50, "scale": 0.50},
    )
    right_before = _closest_object(peripheral["inner_vision"]["object_reconstruction"], target_x=0.78, target_y=0.50)

    actuator = VisualGazeActuator()
    visual_trace = actuator.step(
        tick_index=1,
        selected_actions=[
            {
                "action_id": "action::move_gaze_to",
                "actuator_id": action_actuator_id("action::move_gaze_to", "actuator::visual_gaze_center"),
                "drive": 1.0,
                "effective_decisiveness": 0.72,
                "params": {
                    "target": "vision_obj::right",
                    "bbox_norm": [0.78, 0.50, 0.18, 0.42],
                    "reason": "test_visual_attention_pressure_target",
                },
            }
        ],
        attention_trace={"selected_labels": ["vision_obj::right"]},
    )
    event = visual_trace["events"][0]
    assert event["center_x"] == 0.78
    assert event["center_y"] == 0.5
    assert event["movement_distance"] > 0.0
    assert event["reason"] == "test_visual_attention_pressure_target"

    focused = sensor.ingest_image_bytes(image_bytes, tick_index=2, focus_state=actuator.state())
    right_after = _closest_object(focused["inner_vision"]["object_reconstruction"], target_x=0.78, target_y=0.50)

    assert right_after["sampling_focus"]["precision"] > right_before["sampling_focus"]["precision"]
    assert right_after["sampling_focus"]["gain"] > right_before["sampling_focus"]["gain"]
    assert "vision.object.focus_detail_patch" in right_after["reconstruction_payload"]["channels"]


def _two_object_image_bytes() -> bytes:
    image = Image.new("RGB", (140, 90), (238, 240, 242))
    draw = ImageDraw.Draw(image)
    draw.rectangle((14, 24, 46, 66), fill=(60, 110, 220), outline=(24, 38, 70), width=3)
    draw.rectangle((94, 22, 124, 68), fill=(230, 80, 58), outline=(70, 35, 28), width=3)
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _closest_object(objects: list[dict], *, target_x: float, target_y: float) -> dict:
    assert objects
    return min(
        [dict(row) for row in objects],
        key=lambda row: (
            (float((row.get("bbox_norm", [0.5, 0.5]) or [0.5, 0.5])[0]) - target_x) ** 2
            + (float((row.get("bbox_norm", [0.5, 0.5]) or [0.5, 0.5])[1]) - target_y) ** 2
        ),
    )
