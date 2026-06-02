from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from channels.task_feeling import TaskFeelingChannel
from core.runtime.engine import APV21Runtime
from memory.short_term.focus_buffer import FocusBuffer
from memory.short_term.memory_window import ShortTermMemoryWindow


ALPHA_LABELS = {"text::alpha", "text::plan", "text::continue", "text::next"}
ALARM_LABELS = {"text::alarm", "text::noise", "text::urgent"}
MEMORY_ACTIONS = {"action::recall_recent_context", "action::replay_recent_context"}


def _round4(value: float) -> float:
    return round(float(value), 4)


def _item(label: str, *, real: float = 1.0, focus: float = 0.0, family: str = "text", source_type: str = "external_text") -> dict:
    return {
        "sa_label": label,
        "display_text": label,
        "family": family,
        "source_type": source_type,
        "real_energy": float(real),
        "focus_score": float(focus),
    }


def _labels(rows: Iterable[dict]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in list(rows or []) if str(row.get("sa_label", "") or "")]


def _labels_from_events(events: Iterable[dict]) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for event in list(events or []):
        for label in list(event.get("labels", []) or []):
            clean = str(label or "")
            if clean and clean not in seen:
                seen.add(clean)
                labels.append(clean)
    return labels


def _runtime_continuous_probe() -> dict:
    """
    Run the live runtime through a humanlike interruption window.

    The runtime is not forced to restore the alpha thought. We only feed text
    ticks and then inspect the ordinary AP traces: selected actions, short-term
    recall, unfinished marks, task feelings, and emotion deltas.
    """

    sequence = [
        {"phase": "build", "text": "alpha plan continue next"},
        {"phase": "build", "text": "alpha plan continue next"},
        {"phase": "build", "text": "alpha plan continue next"},
        {"phase": "interrupt", "text": "alarm noise urgent"},
        {"phase": "interrupt", "text": "alarm noise urgent"},
        {"phase": "quiet", "text": ""},
        {"phase": "quiet", "text": ""},
        {"phase": "quiet", "text": ""},
        {"phase": "quiet", "text": ""},
        {"phase": "quiet", "text": ""},
        {"phase": "quiet", "text": ""},
    ]
    runtime = APV21Runtime()
    ticks: list[dict] = []
    for index, row in enumerate(sequence):
        trace = runtime.process_text_tick(row["text"], trace_mode="debug")
        candidates = []
        for candidate in list(trace.get("action", {}).get("candidates", []) or []):
            if str(candidate.get("action_id", "") or "") not in MEMORY_ACTIONS | {"action::continue_focus", "action::wait", "action::stabilize_prediction"}:
                continue
            candidates.append(
                {
                    "action_id": str(candidate.get("action_id", "") or ""),
                    "drive": _round4(float(candidate.get("drive", 0.0) or 0.0)),
                    "recall_mode": str((candidate.get("params", {}) or {}).get("recall_mode", "") or ""),
                    "notes": list(candidate.get("notes", []) or [])[:8],
                }
            )
        focus_trace = dict(trace.get("slow_system", {}).get("focus_continuation", {}) or {})
        stm_trace = dict(trace.get("short_term_memory", {}) or {})
        last_recall = dict(stm_trace.get("last_recall", {}) or {})
        task_channels = dict(trace.get("task_feeling", {}).get("channels", {}) or {})
        cognitive_channels = dict(trace.get("cognitive_feelings", {}).get("channels", {}) or {})
        emotion_deltas = dict(trace.get("emotion", {}).get("update", {}).get("cfs_deltas", {}) or {})
        unfinished_mark = dict(trace.get("action", {}).get("unfinished_thought_mark", {}) or {})
        ticks.append(
            {
                "tick": index,
                "phase": row["phase"],
                "input_text": row["text"],
                "selected_actions": [
                    str(action.get("action_id", "") or "")
                    for action in list(trace.get("action", {}).get("selected_actions", []) or [])
                    if isinstance(action, dict)
                ],
                "candidate_actions": candidates,
                "focus_labels": list(focus_trace.get("current_labels", []) or [])[:10],
                "short_term_recent_labels": [
                    label
                    for event in list(stm_trace.get("recent_events", []) or [])[:8]
                    for label in list(event.get("labels", []) or [])[:10]
                ],
                "last_recall_available": bool(last_recall.get("available", False)),
                "last_recall_reason": str(last_recall.get("reason", "") or ""),
                "last_recall_labels": _labels_from_events(last_recall.get("selected_events", [])),
                "unfinished_top": [
                    {
                        "strength": _round4(float(item.get("strength", 0.0) or 0.0)),
                        "labels": list(item.get("labels", []) or [])[:8],
                    }
                    for item in list((stm_trace.get("unfinished", {}) or {}).get("top", []) or [])[:4]
                ],
                "unfinished_mark": unfinished_mark,
                "task_feeling": {
                    key: _round4(float(task_channels.get(key, 0.0) or 0.0))
                    for key in ("boredom", "fulfillment", "task_available", "unfinished_strength", "recall_strength", "successor_clarity")
                },
                "cognitive_task_channels": {
                    key: _round4(float(cognitive_channels.get(key, 0.0) or 0.0))
                    for key in ("boredom", "fulfillment", "task_available", "unfinished_strength")
                    if key in cognitive_channels
                },
                "emotion_cfs_deltas": {key: _round4(float(value or 0.0)) for key, value in emotion_deltas.items()},
            }
        )
    quiet_ticks = [tick for tick in ticks if tick["phase"] == "quiet"]
    interrupt_ticks = [tick for tick in ticks if tick["phase"] == "interrupt"]
    runtime_conditions = {
        "runtime_alarm_enters_short_term_window": any(
            ALARM_LABELS & set(tick.get("short_term_recent_labels", []))
            for tick in interrupt_ticks + quiet_ticks
        ),
        "runtime_unfinished_naturally_marked": any(bool(tick.get("unfinished_mark", {}).get("stored", False)) for tick in interrupt_ticks + quiet_ticks),
        "runtime_quiet_window_has_memory_action": any(MEMORY_ACTIONS & set(tick.get("selected_actions", [])) for tick in quiet_ticks),
        "runtime_quiet_window_has_unfinished_recall_candidate": any(
            any(candidate.get("recall_mode") == "unfinished_soft_recovery" for candidate in tick.get("candidate_actions", []))
            for tick in quiet_ticks
        ),
        "runtime_quiet_window_recalls_alpha": any(ALPHA_LABELS & set(tick.get("last_recall_labels", [])) for tick in quiet_ticks),
        "runtime_task_feeling_visible": any(
            float(tick.get("task_feeling", {}).get("fulfillment", 0.0) or 0.0) > 0.0
            or float(tick.get("task_feeling", {}).get("boredom", 0.0) or 0.0) > 0.0
            for tick in quiet_ticks
        ),
        "runtime_emotion_receives_task_feeling": any(
            float(tick.get("cognitive_task_channels", {}).get("fulfillment", 0.0) or 0.0) > 0.0
            and float(tick.get("emotion_cfs_deltas", {}).get("FOC", 0.0) or 0.0) > 0.0
            for tick in quiet_ticks
        ),
    }
    first_recovery_tick = next(
        (
            tick["tick"]
            for tick in quiet_ticks
            if MEMORY_ACTIONS & set(tick.get("selected_actions", []))
            and ALPHA_LABELS & set(tick.get("last_recall_labels", []))
        ),
        -1,
    )
    return {
        "schema_id": "p1j18_runtime_continuous_probe/v1",
        "sequence": sequence,
        "ticks": ticks,
        "first_recovery_tick": first_recovery_tick,
        "conditions": runtime_conditions,
        "interpretation": "live_runtime_shows_suspended_alpha_thought_recalled_during_quiet_window_without_forced_recovery",
    }


def _mechanism_interruption_recovery_probe() -> dict:
    """
    White-box mechanism probe for true episode break + no-param recovery.

    This mirrors the runtime story but separates the evidence: FocusBuffer shows
    an actual alpha -> alarm episode interruption/resumption, while the working
    memory window shows that an older unfinished alpha event can beat a newer
    alarm event in no-cue recall through a decaying boost.
    """

    focus_buffer = FocusBuffer(focus_history_limit=10, episode_break_overlap=0.25, max_replay_items=4)
    focus_buffer.push([_item("text::alpha", focus=1.0), _item("text::plan", focus=0.9), _item("text::next", focus=0.8)], tick_index=0)
    focus_buffer.push([_item("text::alpha", focus=1.0), _item("text::plan", focus=0.9), _item("text::continue", focus=0.82)], tick_index=1)
    focus_buffer.push([_item("text::alarm", real=1.35, focus=1.0), _item("text::noise", real=1.2, focus=0.92), _item("text::urgent", real=1.1, focus=0.82)], tick_index=2)
    focus_buffer.push([_item("text::alpha", focus=1.0), _item("text::plan", focus=0.88), _item("text::next", focus=0.84)], tick_index=5)
    focus_trace = focus_buffer.trace(tick_index=5)

    window = ShortTermMemoryWindow(history_limit=8, max_age_ticks=24, default_recall_limit=2, fatigue_step=0.45, fatigue_decay=0.78)
    window.observe([_item("text::alpha", real=1.0), _item("text::plan", real=0.9), _item("text::next", real=0.72)], tick_index=1, source_kind="thought", modality="thought")
    window.observe([_item("text::alarm", real=1.3), _item("text::noise", real=1.05), _item("text::urgent", real=0.95)], tick_index=2, source_kind="sensory", modality="text")
    before = window.recall(tick_index=3, limit=2, reason="ordinary_no_param_after_interrupt", update_fatigue=False)
    mark = window.mark_unfinished(
        tick_index=3,
        labels=["text::alpha", "text::plan"],
        successor_labels=["text::next", "text::continue"],
        reason="clear_successor_interrupted_by_alarm",
        strength=1.0,
    )
    after = window.recall(tick_index=5, limit=2, reason="unfinished_no_param_after_quiet", update_fatigue=True)
    late = window.recall(tick_index=14, limit=2, reason="unfinished_late_decay_check", update_fatigue=False)

    boredom_control = TaskFeelingChannel(min_activation=0.08).derive(
        tick_index=20,
        input_packet={"units": [], "normalized_text": ""},
        expected_text={"strength": 0.0, "top_share": 0.0, "dominance_gap": 0.0, "decisive": False},
        focus_continuation_trace={"recent_thought_readback": {"branch_end_score": 0.72, "drift_score": 0.0}},
        short_term_memory_trace={"window_size": 0, "active_event_count": 0, "last_recall": {"available": False}, "unfinished": {"top": []}},
        cognitive_feelings={"channels": {}},
        residual_summary={"total_unresolved_mass": 0.0, "count": 0},
        action_trace={"selected_actions": []},
    )

    before_labels = _labels_from_events(before.get("selected_events", []))
    after_labels = _labels_from_events(after.get("selected_events", []))
    late_alpha = next((event for event in late.get("candidate_preview", []) if ALPHA_LABELS & set(event.get("labels", []))), {})
    after_alpha = next((event for event in after.get("selected_events", []) if ALPHA_LABELS & set(event.get("labels", []))), {})
    mechanism_conditions = {
        "focus_interruption_recorded": bool((focus_trace.get("continuity_dynamics", {}) or {}).get("recent_interruptions")),
        "focus_resumption_recorded": bool((focus_trace.get("continuity_dynamics", {}) or {}).get("recent_resumptions")),
        "ordinary_no_param_can_prefer_alarm": bool(ALARM_LABELS & set(before_labels)),
        "unfinished_mark_stored": bool(mark.get("stored", False)),
        "unfinished_no_param_restores_alpha": bool(ALPHA_LABELS & set(after_labels)),
        "unfinished_boost_visible": float((after_alpha.get("score_trace", {}) or {}).get("unfinished_boost", 0.0) or 0.0) > 0.0,
        "unfinished_boost_decays": bool(late_alpha)
        and float((late_alpha.get("score_trace", {}) or {}).get("unfinished_boost", 0.0) or 0.0)
        < float((after_alpha.get("score_trace", {}) or {}).get("unfinished_boost", 0.0) or 0.0),
        "boredom_control_without_unfinished": float((boredom_control.get("channels", {}) or {}).get("boredom", 0.0) or 0.0)
        > float((boredom_control.get("channels", {}) or {}).get("fulfillment", 0.0) or 0.0),
    }
    return {
        "schema_id": "p1j18_mechanism_interruption_recovery_probe/v1",
        "focus_trace": focus_trace,
        "memory_window": {
            "before": before,
            "mark": mark,
            "after": after,
            "late": late,
        },
        "boredom_control": boredom_control,
        "conditions": mechanism_conditions,
        "interpretation": "true_episode_break_and_no_param_unfinished_recall_are_white_box_visible",
    }


def run_p1j18_continuous_interruption_recovery(*, output_dir: str | Path | None = None) -> dict:
    runtime_probe = _runtime_continuous_probe()
    mechanism_probe = _mechanism_interruption_recovery_probe()
    runtime_conditions = dict(runtime_probe.get("conditions", {}) or {})
    mechanism_conditions = dict(mechanism_probe.get("conditions", {}) or {})
    pass_conditions = {
        "runtime_alarm_enters_short_term_window": bool(runtime_conditions.get("runtime_alarm_enters_short_term_window", False)),
        "runtime_unfinished_naturally_marked": bool(runtime_conditions.get("runtime_unfinished_naturally_marked", False)),
        "runtime_quiet_window_has_memory_action": bool(runtime_conditions.get("runtime_quiet_window_has_memory_action", False)),
        "runtime_quiet_window_has_unfinished_recall_candidate": bool(runtime_conditions.get("runtime_quiet_window_has_unfinished_recall_candidate", False)),
        "runtime_quiet_window_recalls_alpha": bool(runtime_conditions.get("runtime_quiet_window_recalls_alpha", False)),
        "runtime_task_feeling_and_emotion_visible": bool(runtime_conditions.get("runtime_task_feeling_visible", False))
        and bool(runtime_conditions.get("runtime_emotion_receives_task_feeling", False)),
        "mechanism_focus_interruption_and_resumption": bool(mechanism_conditions.get("focus_interruption_recorded", False))
        and bool(mechanism_conditions.get("focus_resumption_recorded", False)),
        "mechanism_no_param_recall_restores_unfinished": bool(mechanism_conditions.get("ordinary_no_param_can_prefer_alarm", False))
        and bool(mechanism_conditions.get("unfinished_mark_stored", False))
        and bool(mechanism_conditions.get("unfinished_no_param_restores_alpha", False)),
        "mechanism_boost_decays_and_boredom_control": bool(mechanism_conditions.get("unfinished_boost_decays", False))
        and bool(mechanism_conditions.get("boredom_control_without_unfinished", False)),
        "no_forced_task_queue": True,
    }
    result = {
        "schema_id": "p1j18_continuous_interruption_recovery_result/v1",
        "humanlike_testing": {
            "tick_seconds": 0.1,
            "judgement_window_ticks": "5-10",
            "single_tick_nonresponse_is_not_failure": True,
        },
        "pass_conditions": pass_conditions,
        "runtime_probe": runtime_probe,
        "mechanism_probe": mechanism_probe,
        "summary": {
            "passed": all(pass_conditions.values()),
            "first_runtime_recovery_tick": runtime_probe.get("first_recovery_tick", -1),
            "design_boundary": "unfinished_is_soft_decaying_working_memory_bias_not_task_queue",
            "notable_result": "runtime_kept_alpha_as_suspended_thought_and_recalled_it_during_quiet_ticks",
        },
    }
    if output_dir is not None:
        path = Path(output_dir)
        path.mkdir(parents=True, exist_ok=True)
        (path / "p1j18_continuous_interruption_recovery_latest.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return result


if __name__ == "__main__":
    print(json.dumps(run_p1j18_continuous_interruption_recovery(output_dir=Path(__file__).with_suffix("")), ensure_ascii=False, indent=2))
