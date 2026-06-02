from __future__ import annotations

from experiments.continuous_multimodal_calm_reset import run_continuous_multimodal_calm_reset_experiment


def test_continuous_multimodal_calm_reset_suite_passes() -> None:
    payload = run_continuous_multimodal_calm_reset_experiment()
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_reset_query_recalls_target_b_and_safe_c_successor() -> None:
    payload = run_continuous_multimodal_calm_reset_experiment()
    reset = payload["calm_reset_query"]
    assert "target_scene" in reset["target_bn"][0]["source_text"]
    predicted = [label for row in reset["target_cn"] for label in row["predicted_labels"]]
    assert "text::safe_successor" in predicted
    assert "signal::reward::safe_outcome" in predicted
    assert predicted[0] != "text::wrong_successor"


def test_shared_labels_are_disambiguated_by_relation_and_numeric_channels() -> None:
    payload = run_continuous_multimodal_calm_reset_experiment()
    reset = payload["calm_reset_query"]
    target_top = reset["target_bn"][0]
    contrast_top = reset["contrast_bn"][0]
    assert "target_scene" in target_top["source_text"]
    assert "contrast_scene" in contrast_top["source_text"]
    assert target_top["relative_relation_score"] > 0.0
    assert target_top["numeric_score"] > 0.0
    assert set(target_top["relation_channels"]) & {"text_order", "vision_spatial", "vision_motion", "audio_order", "audio_rhythm"}
    assert set(target_top["numeric_channels"]) & {"vision.shape", "vision.color", "vision.motion_vector", "vision.position", "audio.band", "audio.rhythm"}


def test_online_pressure_learning_and_time_context_are_visible() -> None:
    payload = run_continuous_multimodal_calm_reset_experiment()
    training = payload["training"]
    assert training["target_support_by_episode"][-1] > training["target_support_by_episode"][0]
    assert training["negative_support_by_episode"][-1] > training["negative_support_by_episode"][0]
    assert training["target_similarity"] > training["noise_similarity"]
    assert training["negative_similarity"] < 0.0

    correct_bn = payload["time_context"]["correct_time_bn"]
    wrong_bn = payload["time_context"]["wrong_time_bn"]
    correct_target = next(row for row in correct_bn if "target_scene" in row["source_text"])
    wrong_target = next(row for row in wrong_bn if "target_scene" in row["source_text"])
    assert correct_target["time_match"] > wrong_target["time_match"]


def test_structured_learning_layers_cover_main_ap_paths() -> None:
    payload = run_continuous_multimodal_calm_reset_experiment()
    structured = payload["online_learning"]["structured_learning_events"]
    total_by_type = structured["total_by_type"]
    total_by_layer = structured["total_by_layer"]
    assert total_by_type["prediction_error_positive"] > 0
    assert total_by_type["prediction_error_negative"] > 0
    assert total_by_type["order_transition"] > 0
    assert total_by_type["multimodal_binding"] > 0
    assert total_by_layer["content_recognition_embedding"] > 0
    assert total_by_layer["relation_order_embedding"] > 0
    assert total_by_layer["multimodal_binding_embedding"] > 0
