from __future__ import annotations

from experiments.numeric_multimodal_recall import run_numeric_multimodal_recall_experiment


def test_numeric_multimodal_recall_suite_passes() -> None:
    payload = run_numeric_multimodal_recall_experiment()
    assert payload["summary"]["passed"]


def test_yellow_apple_recalls_apple_by_shape_and_banana_by_color() -> None:
    payload = run_numeric_multimodal_recall_experiment()
    interpretation = payload["interpretation"]
    assert interpretation["apple_shape_score"] > interpretation["apple_color_score"]
    assert interpretation["banana_color_score"] > interpretation["banana_shape_score"]


def test_numeric_multimodal_recall_is_label_overlap_free_and_white_boxed() -> None:
    payload = run_numeric_multimodal_recall_experiment()
    rows = payload["rows"]
    assert rows
    assert all(row["label_overlap"] == 0 for row in rows)
    assert all(row["numeric_channels"] for row in rows)
    assert any(row["source_text"] == "red apple memory" for row in rows)
    assert any(row["source_text"] == "yellow banana memory" for row in rows)


def test_numeric_feature_index_uses_channel_buckets() -> None:
    payload = run_numeric_multimodal_recall_experiment()
    buckets = payload["summary"]["numeric_index"]["buckets"]
    assert "state:vision.shape" in buckets
    assert "state:vision.color" in buckets
    assert buckets["state:vision.shape"]["count"] >= 3
    assert buckets["state:vision.color"]["count"] >= 3
