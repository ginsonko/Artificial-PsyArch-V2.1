from __future__ import annotations

from pathlib import Path

from core.runtime.engine import APV21Runtime
from memory.short_term.memory_window import ShortTermMemoryWindow


def _item(label: str, *, family: str = "text", source_type: str = "external_text", real: float = 1.0, pressure: float = 0.0, gain: float = 0.0) -> dict:
    return {
        "sa_label": label,
        "display_text": label.removeprefix("text::").removeprefix("vision_obj::").removeprefix("audio_event::"),
        "family": family,
        "source_type": source_type,
        "real_energy": real,
        "cognitive_pressure": pressure,
        "attention_gain": gain,
    }


def run_p1j16_short_term_memory_window(output_dir: str | Path | None = None) -> dict:
    window = ShortTermMemoryWindow(history_limit=12, max_age_ticks=12, fatigue_step=0.85, fatigue_decay=0.70, default_recall_limit=3)
    window.observe([_item("text::quiet_old", real=0.2)], tick_index=0, source_kind="sensory", modality="text")
    window.observe([_item("vision_obj::apple_left", family="vision_object", source_type="vision_numeric", real=1.6, pressure=0.4)], tick_index=1, source_kind="sensory", modality="vision")
    window.observe([_item("audio_event::voice_apple", family="audio_event", source_type="audio_numeric", real=1.2, gain=0.6)], tick_index=2, source_kind="sensory", modality="audio")
    window.observe([_item("text::branch_end", real=0.9, pressure=0.3)], tick_index=3, source_kind="thought", modality="thought")
    first = window.recall(tick_index=4, limit=3, reason="no_cue_salient")
    second = window.recall(tick_index=5, limit=3, reason="fatigue_second")

    cued = ShortTermMemoryWindow(history_limit=12, max_age_ticks=12, fatigue_step=0.1, default_recall_limit=3)
    cued.observe([_item("text::banana_recent", real=1.4)], tick_index=4, source_kind="sensory", modality="text")
    cued.observe([_item("text::apple_old", real=0.8), _item("vision_obj::apple_old", family="vision_object", source_type="vision_numeric", real=0.8)], tick_index=1, source_kind="sensory", modality="vision")
    cued_recall = cued.recall(tick_index=5, cues=[{"sa_label": "text::apple", "family": "text"}], limit=3, reason="cue_apple")

    runtime = APV21Runtime()
    runtime.process_text_tick("alpha beta gamma", trace_mode="debug")
    runtime.process_text_tick("visual apple memory", trace_mode="debug")
    trace = runtime.process_text_tick("", trace_mode="debug")
    short_term_trace = dict(trace.get("short_term_memory", {}) or {})
    recall_control_rows = [
        row
        for row in list((trace.get("action", {}) or {}).get("control_items", []) or [])
        if str((row.get("anchor_meta", {}) or {}).get("control_kind", "") or "") == "short_term_memory_recall"
    ]
    candidate = next(
        (
            row
            for row in list((trace.get("action", {}) or {}).get("candidates", []) or [])
            if str(row.get("action_id", "") or "") == "action::recall_recent_context"
        ),
        {},
    )

    pass_conditions = {
        "window_records_multimodal_events": short_term_trace.get("window_size", 0) >= 2,
        "no_cue_recall_partial_not_whole_window": 0 < len(first.get("selected_items", [])) < 4 and first.get("candidate_count", 0) >= 4,
        "fatigue_changes_or_penalizes_repeated_recall": bool(second.get("fatigue", {}).get("active_count", 0) >= 1)
        and (
            [event.get("event_id") for event in first.get("selected_events", [])]
            != [event.get("event_id") for event in second.get("selected_events", [])]
            or any(
                float((event.get("score_trace", {}) or {}).get("fatigue_penalty", 0.0) or 0.0) > 0.0
                for event in second.get("candidate_preview", [])
            )
        ),
        "cue_bias_recalls_related_older_segment": any("apple_old" in label for event in cued_recall.get("selected_events", []) for label in event.get("labels", [])),
        "runtime_trace_exposes_short_term_memory": short_term_trace.get("schema_id") == "short_term_memory_window_trace/v1",
        "runtime_recall_candidate_available": bool(candidate) and "multimodal_short_term_memory" in list(candidate.get("notes", []) or []),
        "runtime_control_rows_written_when_selected": bool(recall_control_rows) or bool(short_term_trace.get("last_recall", {}).get("available", False)),
    }
    result = {
        "schema_id": "p1j16_short_term_memory_window_result/v1",
        "pass_conditions": pass_conditions,
        "first_recall": first,
        "second_recall": second,
        "cued_recall": cued_recall,
        "runtime_short_term_memory": short_term_trace,
        "runtime_recall_candidate": candidate,
        "runtime_recall_control_rows": recall_control_rows[:8],
    }
    if output_dir is not None:
        import json

        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "p1j16_short_term_memory_window_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    import json

    print(json.dumps(run_p1j16_short_term_memory_window(), ensure_ascii=False, indent=2))
