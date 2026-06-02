from __future__ import annotations

from channels.task_feeling import TaskFeelingChannel
from core.emotion.emotion_modulator import EmotionModulator
from core.runtime.engine import APV21Runtime
from experiments.p1j17_unfinished_boredom_fulfillment import run_p1j17_unfinished_boredom_fulfillment
from memory.short_term.memory_window import ShortTermMemoryWindow


def _item(label: str, *, real: float = 1.0, family: str = "text", source_type: str = "external_text") -> dict:
    return {
        "sa_label": label,
        "display_text": label,
        "family": family,
        "source_type": source_type,
        "real_energy": real,
    }


def test_unfinished_no_param_recall_biases_interrupted_older_event() -> None:
    window = ShortTermMemoryWindow(history_limit=8, max_age_ticks=24, default_recall_limit=2, fatigue_step=0.0)
    window.observe([_item("text::banana_now", real=1.55)], tick_index=4, source_kind="sensory", modality="text")
    window.observe([_item("text::alpha_thought", real=1.0), _item("text::alpha_next", real=0.55)], tick_index=1, source_kind="thought", modality="thought")

    before = window.recall(tick_index=5, limit=2, reason="ordinary_no_param", update_fatigue=False)
    mark = window.mark_unfinished(
        tick_index=6,
        labels=["text::alpha_thought"],
        successor_labels=["text::alpha_next"],
        reason="clear_successor_interrupted",
        strength=1.0,
    )
    after = window.recall(tick_index=7, limit=2, reason="unfinished_no_param", update_fatigue=False)

    before_labels = [label for event in before["selected_events"] for label in event.get("labels", [])]
    after_labels = [label for event in after["selected_events"] for label in event.get("labels", [])]
    assert mark["stored"] is True
    assert "text::banana_now" in before_labels
    assert "text::alpha_thought" in after_labels
    alpha_event = next(event for event in after["selected_events"] if "text::alpha_thought" in event.get("labels", []))
    assert alpha_event["score_trace"]["unfinished_boost"] > 0.0


def test_unfinished_boost_decays_and_recall_fatigue_still_applies() -> None:
    window = ShortTermMemoryWindow(history_limit=8, max_age_ticks=24, default_recall_limit=2, fatigue_step=0.5, fatigue_decay=0.8)
    window.observe([_item("text::alpha_thought", real=1.0)], tick_index=1, source_kind="thought", modality="thought")
    window.mark_unfinished(tick_index=2, labels=["text::alpha_thought"], reason="interrupted", strength=1.0)

    first = window.recall(tick_index=3, limit=2, reason="unfinished_no_param", update_fatigue=True)
    later = window.recall(tick_index=12, limit=2, reason="unfinished_decayed", update_fatigue=False)

    first_alpha = next(event for event in first["selected_events"] if "text::alpha_thought" in event.get("labels", []))
    later_alpha = next(event for event in later["candidate_preview"] if "text::alpha_thought" in event.get("labels", []))
    assert later_alpha["score_trace"]["unfinished_boost"] < first_alpha["score_trace"]["unfinished_boost"]
    assert later_alpha["score_trace"]["fatigue_penalty"] > 0.0


def test_task_feeling_channel_boredom_and_fulfillment_are_counterparts() -> None:
    channel = TaskFeelingChannel(min_activation=0.08)
    boredom = channel.derive(
        tick_index=10,
        input_packet={"units": [], "normalized_text": ""},
        expected_text={"strength": 0.0, "top_share": 0.0, "dominance_gap": 0.0, "decisive": False},
        focus_continuation_trace={"recent_thought_readback": {"branch_end_score": 0.75, "drift_score": 0.0}},
        short_term_memory_trace={"window_size": 0, "active_event_count": 0, "last_recall": {"available": False}, "unfinished": {"top": []}},
        cognitive_feelings={"channels": {}},
        residual_summary={"total_unresolved_mass": 0.0, "count": 0},
        action_trace={"selected_actions": []},
    )
    fulfillment = channel.derive(
        tick_index=11,
        input_packet={"units": [], "normalized_text": ""},
        expected_text={"strength": 0.7, "top_share": 0.7, "dominance_gap": 0.55, "decisive": True},
        focus_continuation_trace={"continuation_strength": 0.45, "recent_thought_readback": {"branch_end_score": 0.0, "drift_score": 0.0}},
        short_term_memory_trace={"last_recall": {"available": True, "selected_events": [{"score": 2.4}]}, "unfinished": {"top": [{"strength": 1.0}]}},
        cognitive_feelings={"channels": {}},
        residual_summary={"total_unresolved_mass": 0.1, "count": 1},
        action_trace={"selected_actions": [{"action_id": "action::continue_focus"}]},
    )

    assert any(item["sa_label"] == "feeling::boredom" for item in boredom["items"])
    assert any(item["sa_label"] == "feeling::fulfillment" for item in fulfillment["items"])
    assert fulfillment["channels"]["fulfillment"] > fulfillment["channels"]["boredom"]


def test_task_feeling_modulates_emotion_deltas() -> None:
    emotion = EmotionModulator()
    trace = emotion.update(cognitive_feelings={"channels": {"boredom": 0.5, "fulfillment": 0.7}})
    deltas = trace["cfs_deltas"]
    assert deltas["NOV"] > 0.0
    assert deltas["SER"] > 0.0
    assert deltas["FOC"] > 0.0


def test_runtime_exposes_task_feeling_before_emotion_and_action() -> None:
    runtime = APV21Runtime()
    runtime.process_text_tick("alpha beta gamma", trace_mode="debug")
    runtime.process_text_tick("delta epsilon", trace_mode="debug")
    trace = runtime.process_text_tick("", trace_mode="debug")

    assert trace["task_feeling"]["schema_id"] == "task_feeling_trace/v1"
    channels = dict(trace["cognitive_feelings"].get("channels", {}) or {})
    assert any(key in channels for key in ("boredom", "fulfillment", "task_available"))
    cfs_deltas = dict(trace["emotion"]["update"].get("cfs_deltas", {}) or {})
    if "boredom" in channels and channels["boredom"] > 0:
        assert cfs_deltas["NOV"] > 0.0
    assert "post_action_short_term_memory" in trace["task_feeling"]


def test_p1j17_experiment_passes(tmp_path) -> None:
    result = run_p1j17_unfinished_boredom_fulfillment(output_dir=tmp_path / "p1j17")
    assert all(result["pass_conditions"].values())
