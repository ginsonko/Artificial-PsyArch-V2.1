from __future__ import annotations

from experiments.p1j20_inattention_attention_capture import run_p1j20_inattention_attention_capture


def test_p1j20_inattention_attention_capture_passes_all_conditions(tmp_path) -> None:
    result = run_p1j20_inattention_attention_capture(output_dir=tmp_path / "p1j20")

    assert result["summary"]["passed"] is True
    assert all(result["pass_conditions"].values())
    assert result["metrics"]["capture_move_drive"] > result["metrics"]["stable_move_drive"]
    assert {"left", "right"} & set(result["metrics"]["capture_zones"])
    assert {"unfinished_soft_recovery", "no_param_recent_context"} & set(result["metrics"]["quiet_recall_modes"])


def test_p1j20_gaze_moves_are_parameterized_and_not_text_hashes(tmp_path) -> None:
    result = run_p1j20_inattention_attention_capture(output_dir=tmp_path / "p1j20")
    rows = result["tick_rows"]

    selected_parameterized = [
        event
        for row in rows
        for event in row["gaze"]["events"]
        if event.get("action_id") == "action::move_gaze_to"
        and not event.get("skipped", False)
        and event.get("bbox_norm")
        and event.get("gaze_target_key")
    ]
    assert selected_parameterized
    assert not any(
        event.get("action_id") == "action::move_gaze_to"
        and str(event.get("target", "")).startswith("text::")
        and not event.get("skipped", False)
        for row in rows
        for event in row["gaze"]["events"]
    )
    assert any(
        candidate["has_params"]
        and candidate["score_components"]
        for row in rows
        for candidate in row["gaze"]["candidate_move_targets"]
    )


def test_p1j20_stable_phase_preserves_inner_thought_while_capture_phase_reorients(tmp_path) -> None:
    result = run_p1j20_inattention_attention_capture(output_dir=tmp_path / "p1j20")
    stable = [row for row in result["tick_rows"] if row["phase"] == "stable"]
    capture = [row for row in result["tick_rows"] if row["phase"] == "capture"]
    quiet = [row for row in result["tick_rows"] if row["phase"] == "quiet"]

    assert stable
    assert all(row["short_term"]["alpha_visible"] for row in stable)
    assert any(row["gaze"]["focus_zone"] in {"left", "right"} for row in capture)
    assert any(row["short_term"]["alpha_visible"] for row in quiet)
    assert all(
        row["competition_policy"] == "one_winner_per_conflict_domain_independent_threshold_no_global_topn_clip"
        for row in result["tick_rows"]
    )
