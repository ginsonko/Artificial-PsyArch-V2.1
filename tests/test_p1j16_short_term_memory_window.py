from __future__ import annotations

from core.runtime.engine import APV21Runtime
from experiments.p1j16_short_term_memory_window import run_p1j16_short_term_memory_window
from memory.short_term.memory_window import ShortTermMemoryWindow


def _item(label: str, *, family: str = "text", source_type: str = "external_text", real: float = 1.0, gain: float = 0.0, pressure: float = 0.0) -> dict:
    return {
        "sa_label": label,
        "display_text": label,
        "family": family,
        "source_type": source_type,
        "real_energy": real,
        "attention_gain": gain,
        "cognitive_pressure": pressure,
    }


def test_short_term_memory_window_recalls_partial_salient_multimodal_segment() -> None:
    window = ShortTermMemoryWindow(history_limit=8, max_age_ticks=8, default_recall_limit=3)
    window.observe([_item("text::old_low", real=0.2)], tick_index=0, source_kind="sensory", modality="text")
    window.observe([_item("vision_obj::bright", family="vision_object", source_type="vision_numeric", real=1.4, pressure=0.4)], tick_index=1, source_kind="sensory", modality="vision")
    window.observe([_item("audio_event::voice", family="audio_event", source_type="audio_numeric", real=1.1, gain=0.5)], tick_index=2, source_kind="sensory", modality="audio")
    window.observe([_item("text::thought", real=0.9, pressure=0.2)], tick_index=3, source_kind="thought", modality="thought")

    recall = window.recall(tick_index=4, limit=3, reason="no_cue")
    labels = [row["sa_label"] for row in recall["selected_items"]]

    assert recall["available"] is True
    assert recall["candidate_count"] == 4
    assert 0 < len(labels) <= 3
    assert "text::old_low" not in labels
    assert recall["policy"] == "partial_salient_or_cued_short_term_recall_with_soft_fatigue"


def test_short_term_memory_window_fatigue_softly_penalizes_repeated_recall() -> None:
    window = ShortTermMemoryWindow(history_limit=8, max_age_ticks=8, default_recall_limit=2, fatigue_step=1.0, fatigue_decay=0.75)
    window.observe([_item("text::alpha", real=1.4)], tick_index=0, source_kind="thought", modality="thought")
    window.observe([_item("text::beta", real=1.2)], tick_index=1, source_kind="thought", modality="thought")

    first = window.recall(tick_index=2, limit=2)
    second = window.recall(tick_index=3, limit=2)
    penalized = [
        event
        for event in second["candidate_preview"]
        if float((event.get("score_trace", {}) or {}).get("fatigue_penalty", 0.0) or 0.0) > 0.0
    ]

    assert first["fatigue_updated"] is True
    assert second["fatigue"]["active_count"] >= 1
    assert penalized


def test_short_term_memory_window_cue_bias_can_recall_older_related_event() -> None:
    window = ShortTermMemoryWindow(history_limit=8, max_age_ticks=8, default_recall_limit=3)
    window.observe([_item("text::banana_recent", real=1.5)], tick_index=4, source_kind="sensory", modality="text")
    window.observe([_item("text::apple_old", real=0.9), _item("vision_obj::apple_old", family="vision_object", source_type="vision_numeric", real=0.8)], tick_index=1, source_kind="sensory", modality="vision")

    recall = window.recall(tick_index=5, cues=[{"sa_label": "text::apple", "family": "text"}], limit=3)
    labels = [label for event in recall["selected_events"] for label in event.get("labels", [])]

    assert any("apple_old" in label for label in labels)


def test_runtime_short_term_memory_trace_and_control_rows() -> None:
    runtime = APV21Runtime()
    runtime.process_text_tick("alpha beta gamma", trace_mode="debug")
    runtime.process_text_tick("delta epsilon", trace_mode="debug")
    trace = runtime.process_text_tick("", trace_mode="debug")

    stm = trace["short_term_memory"]
    assert stm["schema_id"] == "short_term_memory_window_trace/v1"
    assert stm["window_size"] >= 2
    assert stm["last_recall"]["schema_id"] == "short_term_memory_recall_trace/v1"
    candidate = next(row for row in trace["action"]["candidates"] if row["action_id"] == "action::recall_recent_context")
    assert "short_term_memory_self_observation" in candidate["notes"]
    if stm["last_recall"]["available"]:
        control_rows = [
            row
            for row in trace["action"]["control_items"]
            if (row.get("anchor_meta") or {}).get("control_kind") == "short_term_memory_recall"
        ]
        assert control_rows


def test_p1j16_short_term_memory_window_experiment(tmp_path) -> None:
    result = run_p1j16_short_term_memory_window(output_dir=tmp_path / "p1j16")
    assert all(result["pass_conditions"].values())
