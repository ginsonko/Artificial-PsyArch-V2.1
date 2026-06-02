from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.p1l2_building_block_generalization import BAD_ENCODING_MARKERS
from experiments.p1l4_noisy_multimodal_generalization import run_p1l4_noisy_multimodal_generalization


def test_p1l4_noisy_multimodal_generalization_passes(tmp_path) -> None:
    payload = run_p1l4_noisy_multimodal_generalization(output_dir=tmp_path / "p1l4")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]
    assert payload["summary"]["trial_count"] >= 7


def test_p1l4_wrong_attempt_is_punished_then_retry_succeeds(tmp_path) -> None:
    payload = run_p1l4_noisy_multimodal_generalization(output_dir=tmp_path / "p1l4")
    episode = next(row for row in payload["episodes"] if row["episode_id"] == "E3_wrong_then_retry_red_apple")
    wrong_trial, retry_trial = episode["trials"]
    wrong_eval = wrong_trial["teacher_evaluation"]
    retry_eval = retry_trial["teacher_evaluation"]
    assert wrong_trial["final_committed_text"] == "蓝色苹果"
    assert wrong_eval["grade"] == "wrong"
    assert wrong_eval["feedback"]["punishment"] > 0
    assert wrong_trial["punishment_tick"] >= wrong_trial["first_commit_tick"] >= 0
    assert retry_trial["final_committed_text"] == "红色苹果"
    assert retry_eval["grade"] == "exact"
    assert retry_eval["feedback"]["reward"] > 0.6


def test_p1l4_near_match_gets_partial_reward_below_exact(tmp_path) -> None:
    payload = run_p1l4_noisy_multimodal_generalization(output_dir=tmp_path / "p1l4")
    near_episode = next(row for row in payload["episodes"] if row["episode_id"] == "E4_near_match_blue_cup_right")
    near_trial = near_episode["trials"][0]
    near_feedback = near_trial["teacher_evaluation"]["feedback"]
    exact_rewards = [
        trial["teacher_evaluation"]["feedback"]["reward"]
        for episode in payload["episodes"]
        for trial in episode["trials"]
        if trial["teacher_evaluation"].get("grade") == "exact"
    ]
    assert near_trial["final_committed_text"] == "在右边蓝色杯子"
    assert near_trial["teacher_evaluation"]["grade"] == "near"
    assert 0 < near_feedback["reward"] < max(exact_rewards)
    assert 0 < near_feedback["correctness"] < 0.8


def test_p1l4_visual_distractor_competition_is_visible(tmp_path) -> None:
    payload = run_p1l4_noisy_multimodal_generalization(output_dir=tmp_path / "p1l4")
    episode = next(row for row in payload["episodes"] if row["episode_id"] == "E2_visual_distractor_red_apple_vs_blue_cup")
    trial = episode["trials"][0]
    rows_with_competition = [row for row in trial["rows"] if len(row["expected_alternatives"]) >= 2]
    assert rows_with_competition
    assert episode["final_committed_text"] == "红色苹果"
    assert episode["pass_conditions"]["distractor_alternatives_visible"]


def test_p1l4_multitask_interference_has_two_internal_commits(tmp_path) -> None:
    payload = run_p1l4_noisy_multimodal_generalization(output_dir=tmp_path / "p1l4")
    multitask = payload["multitask_episode"]
    assert multitask["passed"], multitask["pass_conditions"]
    assert multitask["final_committed_texts"] == ["绿色小球在左边", "黄色香蕉在右边"]
    for segment in multitask["segments"]:
        trial = segment["trial"]
        assert trial["teacher_evaluation"]["grade"] == "exact"
        assert len(trial["rows"]) >= segment["scene"]["min_ticks"]
        assert trial["first_reread_tick"] <= trial["first_commit_tick"]


def test_p1l4_targets_not_in_scene_or_teacher_action_params(tmp_path) -> None:
    payload = run_p1l4_noisy_multimodal_generalization(output_dir=tmp_path / "p1l4")
    taught_examples = set(payload["training_story"]["taught_examples"])
    for episode in payload["episodes"]:
        target = episode["target_text"]
        assert target not in taught_examples
        assert target not in json.dumps(episode["scene"], ensure_ascii=False)
        for trial in episode["trials"]:
            for row in trial["rows"]:
                for bias in (row.get("teacher_intervention", {}) or {}).get("action_biases", []):
                    serialized_params = json.dumps(bias.get("params", {}), ensure_ascii=False)
                    assert target not in serialized_params
                    for near_variant in episode.get("near_variants", []):
                        assert near_variant not in serialized_params


def test_p1l4_rule_vs_learning_boundary_is_explicit(tmp_path) -> None:
    payload = run_p1l4_noisy_multimodal_generalization(output_dir=tmp_path / "p1l4")
    boundary = payload["rule_vs_learning_boundary"]
    assert boundary["not_pure_if_else"]
    assert boundary["still_controlled"]
    assert boundary["ap_runtime_contribution"]
    assert "curriculum successor source is controlled and deterministic" in boundary["still_controlled"]


def test_p1l4_outputs_clean_artifacts(tmp_path) -> None:
    payload = run_p1l4_noisy_multimodal_generalization(output_dir=tmp_path / "p1l4")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    for text in (html, markdown, serialized):
        assert "sk-" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
        for expected in ["蓝色苹果", "在右边蓝色杯子", "绿色小球在左边", "黄色香蕉在右边"]:
            assert expected in text
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"

