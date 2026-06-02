from __future__ import annotations

from experiments.continuous_multimodal_prediction_error import run_continuous_multimodal_prediction_error_experiment


def test_continuous_multimodal_prediction_error_suite_passes() -> None:
    payload = run_continuous_multimodal_prediction_error_experiment()
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_multimodal_prediction_error_trend_improves_after_experience() -> None:
    payload = run_continuous_multimodal_prediction_error_experiment()
    trend = payload["trend"]
    assert trend["final_error"] < trend["initial_error"]
    assert trend["second_half_error_avg"] < trend["first_half_error_avg"]
    assert trend["final_correct_virtual"] > trend["initial_correct_virtual"]
    assert trend["final_correct_virtual"] > trend["final_top1_correct_virtual"]
    assert trend["final_error"] < 0.8836


def test_calm_reset_recalls_multimodal_target_and_c_successor() -> None:
    payload = run_continuous_multimodal_prediction_error_experiment()
    reset = payload["reset_probe"]
    assert reset["bn_top_is_target"]
    assert reset["cn_predicts_safe_successor"]
    assert reset["cn_predicts_reward"]
    assert payload["training"]["latest_memory_tick_before_calm"] == payload["training"]["latest_memory_tick_after_calm"]


def test_relation_numeric_and_learning_evidence_are_visible() -> None:
    payload = run_continuous_multimodal_prediction_error_experiment()
    channels = payload["channel_evidence"]
    assert set(channels["relation_channels"]) & {"text_order", "vision_spatial", "vision_motion", "audio_order", "audio_rhythm"}
    assert set(channels["numeric_channels"]) & {"vision.shape", "vision.color", "vision.position", "vision.motion_vector", "audio.band", "audio.rhythm"}

    reset = payload["reset_probe"]
    assert reset["target_similarity"] > reset["noise_similarity"]
    assert reset["negative_similarity"] < 0.0

    structured = payload["structured_learning_events"]
    total_by_type = structured["total_by_type"]
    total_by_layer = structured["total_by_layer"]
    assert total_by_type["prediction_error_positive"] > 0
    assert total_by_type["prediction_error_negative"] > 0
    assert total_by_type["order_transition"] > 0
    assert total_by_type["multimodal_binding"] > 0
    assert total_by_layer["content_recognition_embedding"] > 0
    assert total_by_layer["relation_order_embedding"] > 0
    assert total_by_layer["multimodal_binding_embedding"] > 0


def test_contrast_and_time_context_checks_prevent_label_only_shortcuts() -> None:
    payload = run_continuous_multimodal_prediction_error_experiment()
    contrast = payload["contrast_query"]["bn"]
    assert contrast and "contrast_scene" in contrast[0]["source_text"]

    time_rows = payload["time_context"]["bn"]
    assert any("target_frame_2" in row["source_text"] and row["time_match"] > 0.0 for row in time_rows)
    assert payload["training"]["asset_shortcut_used"] is False
