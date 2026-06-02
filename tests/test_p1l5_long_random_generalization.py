from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.p1l2_building_block_generalization import BAD_ENCODING_MARKERS
from experiments.p1l5_long_random_generalization import DEFAULT_SEED, run_p1l5_long_random_generalization


def test_p1l5_long_random_generalization_passes(tmp_path) -> None:
    payload = run_p1l5_long_random_generalization(output_dir=tmp_path / "p1l5")
    summary = payload["summary"]
    assert summary["passed"], summary["pass_conditions"]
    assert summary["seed"] == DEFAULT_SEED
    assert summary["episode_count"] >= 30
    assert summary["trial_count"] >= 39
    assert summary["global_tick_end"] >= 300


def test_p1l5_has_wrong_near_distractor_and_multitask_evidence(tmp_path) -> None:
    payload = run_p1l5_long_random_generalization(output_dir=tmp_path / "p1l5")
    summary = payload["summary"]
    assert summary["wrong_attempt_count"] >= 5
    assert summary["near_match_count"] >= 4
    assert summary["distractor_competition_count"] >= 6
    assert summary["multitask_pair_count"] >= 3
    assert summary["retry_improvement_rate"] >= 0.8
    assert summary["grade_counts"]["wrong"] == summary["wrong_attempt_count"]


def test_p1l5_wrong_attempts_are_punished_and_retries_exact(tmp_path) -> None:
    payload = run_p1l5_long_random_generalization(output_dir=tmp_path / "p1l5")
    wrong_episodes = [episode for episode in payload["episodes"] if episode["trial_kind"] == "wrong_then_retry"]
    assert len(wrong_episodes) >= 5
    for episode in wrong_episodes:
        wrong_trial, retry_trial = episode["trials"]
        wrong_eval = wrong_trial["teacher_evaluation"]
        retry_eval = retry_trial["teacher_evaluation"]
        assert wrong_eval["grade"] == "wrong"
        assert wrong_eval["feedback"]["punishment"] > 0
        assert retry_eval["grade"] == "exact"
        assert retry_eval["feedback"]["reward"] >= 0.6


def test_p1l5_near_reward_is_partial_not_full(tmp_path) -> None:
    payload = run_p1l5_long_random_generalization(output_dir=tmp_path / "p1l5")
    near_trials = [
        trial
        for episode in payload["episodes"]
        if episode["trial_kind"] == "near"
        for trial in episode["trials"]
    ]
    assert len(near_trials) >= 4
    for trial in near_trials:
        feedback = trial["teacher_evaluation"]["feedback"]
        assert trial["teacher_evaluation"]["grade"] == "near"
        assert 0 < feedback["reward"] < 0.68
        assert 0 < feedback["correctness"] < 0.8


def test_p1l5_global_ticks_are_monotonic(tmp_path) -> None:
    payload = run_p1l5_long_random_generalization(output_dir=tmp_path / "p1l5")
    ticks = []
    for episode in payload["episodes"]:
        if episode["trial_kind"] == "multitask_pair":
            for segment in episode["segments"]:
                ticks.extend(row["tick"] for row in segment["trial"]["rows"])
        else:
            for trial in episode["trials"]:
                ticks.extend(row["tick"] for row in trial["rows"])
    assert ticks == sorted(ticks)
    assert len(set(ticks)) == len(ticks)
    assert ticks[-1] + 1 == payload["summary"]["global_tick_end"]


def test_p1l5_targets_not_in_scene_or_teacher_action_params(tmp_path) -> None:
    payload = run_p1l5_long_random_generalization(output_dir=tmp_path / "p1l5")
    taught = set(payload["training_story"]["taught_examples"])
    for episode in payload["episodes"]:
        if episode["trial_kind"] == "multitask_pair":
            for segment in episode["segments"]:
                scene = segment["scene"]
                target = segment["target_text"]
                assert target not in taught
                assert target not in json.dumps(scene, ensure_ascii=False)
                _assert_target_not_in_trial_params(segment["trial"], target)
            continue
        target = episode["target_text"]
        assert target not in taught
        assert target not in json.dumps(episode["scene"], ensure_ascii=False)
        for trial in episode["trials"]:
            _assert_target_not_in_trial_params(trial, target)


def _assert_target_not_in_trial_params(trial: dict, target: str) -> None:
    for row in trial["rows"]:
        for bias in (row.get("teacher_intervention", {}) or {}).get("action_biases", []):
            assert target not in json.dumps(bias.get("params", {}), ensure_ascii=False)


def test_p1l5_outputs_clean_artifacts(tmp_path) -> None:
    payload = run_p1l5_long_random_generalization(output_dir=tmp_path / "p1l5")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    for text in (html, markdown):
        assert "sk-" not in text
        assert "长程随机泛化压力测试" in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
        assert "\ufffd" not in text
    assert "sk-" not in serialized
    assert "p1l5_long_random_generalization/v1" in serialized
    assert "global_tick_end" in serialized
    for marker in BAD_ENCODING_MARKERS:
        assert marker not in serialized
    assert "\ufffd" not in serialized
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"
