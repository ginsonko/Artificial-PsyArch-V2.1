from __future__ import annotations

import json
from pathlib import Path

from channels.task_feeling import TaskFeelingChannel
from core.runtime.engine import APV21Runtime
from memory.short_term.memory_window import ShortTermMemoryWindow


def _item(label: str, *, real: float = 1.0, family: str = "text", source_type: str = "external_text") -> dict:
    return {
        "sa_label": label,
        "display_text": label,
        "family": family,
        "source_type": source_type,
        "real_energy": real,
    }


def run_p1j17_unfinished_boredom_fulfillment(*, output_dir: str | Path | None = None) -> dict:
    """
    Evidence experiment for P1-J-17.

    The experiment intentionally uses small white-box probes rather than a fixed
    scripted task queue. It checks that unfinished thoughts are only a soft
    short-term recall bias, and that boredom/fulfillment are first-class feeling
    channels that can enter the live runtime trace.
    """

    window = ShortTermMemoryWindow(history_limit=8, max_age_ticks=24, default_recall_limit=2, fatigue_step=0.0)
    window.observe([_item("text::banana_now", real=1.55)], tick_index=4, source_kind="sensory", modality="text")
    window.observe([_item("text::alpha_thought", real=1.0), _item("text::alpha_next", real=0.55)], tick_index=1, source_kind="thought", modality="thought")
    before = window.recall(tick_index=5, limit=2, reason="ordinary_no_param", update_fatigue=False)
    mark = window.mark_unfinished(
        tick_index=6,
        labels=["text::alpha_thought"],
        successor_labels=["text::alpha_next"],
        reason="experiment_interrupted_clear_successor",
        strength=1.0,
    )
    after = window.recall(tick_index=7, limit=2, reason="unfinished_no_param", update_fatigue=False)
    late = window.recall(tick_index=18, limit=2, reason="unfinished_decayed", update_fatigue=False)

    channel = TaskFeelingChannel(min_activation=0.08)
    boredom_trace = channel.derive(
        tick_index=20,
        input_packet={"units": [], "normalized_text": ""},
        expected_text={"strength": 0.0, "top_share": 0.0, "dominance_gap": 0.0, "decisive": False},
        focus_continuation_trace={"recent_thought_readback": {"branch_end_score": 0.72, "drift_score": 0.0}},
        short_term_memory_trace={"window_size": 0, "active_event_count": 0, "last_recall": {"available": False}, "unfinished": {"top": []}},
        cognitive_feelings={"channels": {}},
        residual_summary={"total_unresolved_mass": 0.0, "count": 0},
        action_trace={"selected_actions": []},
    )
    fulfillment_trace = channel.derive(
        tick_index=21,
        input_packet={"units": [], "normalized_text": ""},
        expected_text={"strength": 0.72, "top_share": 0.72, "dominance_gap": 0.52, "decisive": True},
        focus_continuation_trace={"continuation_strength": 0.45, "recent_thought_readback": {"branch_end_score": 0.0, "drift_score": 0.0}},
        short_term_memory_trace={"last_recall": {"available": True, "selected_events": [{"score": 2.2}]}, "unfinished": {"top": [{"strength": 1.0}]}},
        cognitive_feelings={"channels": {}},
        residual_summary={"total_unresolved_mass": 0.1, "count": 1},
        action_trace={"selected_actions": [{"action_id": "action::continue_focus"}]},
    )

    runtime = APV21Runtime()
    runtime.process_text_tick("alpha beta gamma", trace_mode="debug")
    runtime.process_text_tick("delta epsilon", trace_mode="debug")
    runtime_trace = runtime.process_text_tick("", trace_mode="debug")

    before_labels = [label for event in before["selected_events"] for label in event.get("labels", [])]
    after_labels = [label for event in after["selected_events"] for label in event.get("labels", [])]
    late_alpha_boosts = [
        float((event.get("score_trace", {}) or {}).get("unfinished_boost", 0.0) or 0.0)
        for event in late.get("candidate_preview", [])
        if "text::alpha_thought" in list(event.get("labels", []) or [])
    ]
    pass_conditions = {
        "unfinished_mark_stored": bool(mark.get("stored", False)),
        "ordinary_no_param_can_prefer_recent_salience": "text::banana_now" in before_labels,
        "unfinished_no_param_recalls_interrupted_older_thought": "text::alpha_thought" in after_labels,
        "unfinished_boost_decays": bool(late_alpha_boosts and late_alpha_boosts[0] < 0.72),
        "boredom_item_emitted_when_quiet_empty": any(row.get("sa_label") == "feeling::boredom" for row in boredom_trace.get("items", [])),
        "fulfillment_item_emitted_when_continuable": any(row.get("sa_label") == "feeling::fulfillment" for row in fulfillment_trace.get("items", [])),
        "fulfillment_suppresses_boredom": float(fulfillment_trace["channels"].get("fulfillment", 0.0)) > float(fulfillment_trace["channels"].get("boredom", 0.0)),
        "runtime_task_feeling_visible": "task_feeling" in runtime_trace and runtime_trace["task_feeling"].get("schema_id") == "task_feeling_trace/v1",
        "runtime_feeling_channels_receive_task_feeling": any(
            key in dict(runtime_trace["cognitive_feelings"].get("channels", {}) or {})
            for key in ("boredom", "fulfillment", "task_available")
        ),
    }
    result = {
        "schema_id": "p1j17_unfinished_boredom_fulfillment_result/v1",
        "pass_conditions": pass_conditions,
        "window": {
            "before": before,
            "mark": mark,
            "after": after,
            "late": late,
        },
        "task_feelings": {
            "boredom": boredom_trace,
            "fulfillment": fulfillment_trace,
        },
        "runtime_summary": {
            "tick_index": runtime_trace.get("tick_index"),
            "task_feeling": runtime_trace.get("task_feeling", {}),
            "cognitive_feeling_channels": dict(runtime_trace.get("cognitive_feelings", {}).get("channels", {}) or {}),
            "emotion_cfs_deltas": dict(runtime_trace.get("emotion", {}).get("update", {}).get("cfs_deltas", {}) or {}),
            "selected_actions": [
                row.get("action_id")
                for row in list(runtime_trace.get("action", {}).get("selected_actions", []) or [])
                if isinstance(row, dict)
            ],
        },
    }
    if output_dir is not None:
        path = Path(output_dir)
        path.mkdir(parents=True, exist_ok=True)
        (path / "p1j17_unfinished_boredom_fulfillment_latest.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return result


if __name__ == "__main__":
    print(json.dumps(run_p1j17_unfinished_boredom_fulfillment(output_dir=Path(__file__).with_suffix("")), ensure_ascii=False, indent=2))
