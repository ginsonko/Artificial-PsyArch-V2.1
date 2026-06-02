from __future__ import annotations

from core.runtime.engine import APV21Runtime
from experiments.p1j13_short_term_echo_multimodal import run_p1j13_short_term_echo_multimodal
from experiments.p1j15_humanlike_echo_decay import run_p1j15_humanlike_echo_decay
from memory.short_term.echo_buffer import ShortTermEchoBuffer


def test_short_term_echo_buffer_marks_residue_and_decays() -> None:
    buffer = ShortTermEchoBuffer(max_age_ticks=4, decay=0.5, sensory_gain=0.2)
    buffer.observe_sensory_items(
        [
            {
                "sa_label": "text::apple",
                "display_text": "apple",
                "source_type": "external_text",
                "family": "text",
                "real_energy": 1.0,
            }
        ],
        tick_index=0,
    )

    first = buffer.build_echo_items(tick_index=1)
    second = buffer.build_echo_items(tick_index=2)
    third = buffer.build_echo_items(tick_index=3)
    first_copy = [row for row in first["items"] if row["sa_label"] == "text::apple"][0]
    second_copy = [row for row in second["items"] if row["sa_label"] == "text::apple"][0]
    third_copy = [row for row in third["items"] if row["sa_label"] == "text::apple"][0]

    assert first["applied"] is True
    assert first_copy["source_type"] == "sensory_echo"
    assert first_copy["anchor_meta"]["not_new_external_input"] is True
    assert first_copy["anchor_meta"]["origin_tick_index"] == 0
    assert first_copy["real_energy"] > second_copy["real_energy"] > third_copy["real_energy"] > 0.0


def test_short_term_echo_buffer_uses_humanlike_modality_lifetimes() -> None:
    buffer = ShortTermEchoBuffer()
    buffer.observe_sensory_items(
        [
            {
                "sa_label": "vision_obj::slot_0",
                "display_text": "vision",
                "source_type": "vision_numeric",
                "family": "vision_object",
                "real_energy": 1.0,
            },
            {
                "sa_label": "audio_event::current",
                "display_text": "audio",
                "source_type": "audio_numeric",
                "family": "audio_event",
                "real_energy": 1.0,
            },
        ],
        tick_index=0,
    )

    vision_4 = [
        row for row in buffer.build_echo_items(tick_index=4)["items"]
        if row["sa_label"] == "vision_obj::slot_0"
    ]
    vision_5 = [
        row for row in buffer.build_echo_items(tick_index=5)["items"]
        if row["sa_label"] == "vision_obj::slot_0"
    ]
    audio_12 = [
        row for row in buffer.build_echo_items(tick_index=12)["items"]
        if row["sa_label"] == "audio_event::current"
    ]

    assert vision_4
    assert not vision_5
    assert audio_12
    assert audio_12[0]["anchor_meta"]["policy_max_age_ticks"] >= 20


def test_runtime_short_term_echo_is_not_new_external_input() -> None:
    runtime = APV21Runtime()
    runtime.process_multimodal_tick("apple left", trace_mode="debug")
    echo_trace = runtime.process_multimodal_tick("", trace_mode="debug")
    rows = list(echo_trace["short_term_echo"]["items"])
    copy_rows = [row for row in rows if not str(row.get("sa_label", "")).startswith("echo::")]

    assert echo_trace["short_term_echo"]["applied"] is True
    assert any(row["source_type"] == "sensory_echo" for row in copy_rows)
    assert all((row.get("anchor_meta", {}) or {}).get("not_new_external_input") is True for row in copy_rows)
    assert not any(row["source_type"] == "external_text" for row in rows)


def test_p1j13_multimodal_echo_payloads_and_decay(tmp_path) -> None:
    result = run_p1j13_short_term_echo_multimodal(output_dir=tmp_path / "p1j13")
    passes = result["pass_conditions"]

    assert passes["sensory_echo_after_blank_tick"] is True
    assert passes["text_echo_present"] is True
    assert passes["vision_echo_present"] is True
    assert passes["audio_echo_present"] is True
    assert passes["text_sensory_echo_present"] is True
    assert passes["audio_sensory_echo_present"] is True
    assert passes["vision_payload_retained"] is True
    assert passes["audio_payload_retained"] is True
    assert passes["thought_echo_present"] is True
    assert passes["not_new_external_marked"] is True
    assert passes["echo_not_recorded_as_current_input"] is True
    assert passes["text_energy_decays"] is True


def test_p1j15_visual_echo_fades_before_audio_echo(tmp_path) -> None:
    result = run_p1j15_humanlike_echo_decay(output_dir=tmp_path / "p1j15")
    passes = result["pass_conditions"]

    assert passes["vision_echo_initially_present"] is True
    assert passes["vision_echo_gone_after_5_ticks"] is True
    assert passes["vision_echo_layer_not_dragging_after_5_ticks"] is True
    assert passes["audio_echo_initially_present"] is True
    assert passes["audio_echo_persists_past_visual_window"] is True
    assert passes["audio_echo_fades_over_time"] is True
    assert passes["audio_echo_eventually_gone"] is True
    assert passes["policy_exposes_modality_lifetimes"] is True
    assert passes["not_new_external_marked"] is True
