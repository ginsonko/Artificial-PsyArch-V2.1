from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.p1l2_building_block_generalization import BAD_ENCODING_MARKERS
from experiments.p1l3_multi_building_block_generalization import run_p1l3_multi_building_block_generalization


EXPECTED_TARGETS = [
    "\u7ea2\u8272\u82f9\u679c",
    "\u84dd\u8272\u676f\u5b50\u5728\u53f3\u8fb9",
    "\u7eff\u8272\u5c0f\u7403\u5728\u5de6\u8fb9",
    "\u9ec4\u8272\u9999\u8549\u5728\u53f3\u8fb9",
]


def test_p1l3_multi_building_block_generalization_passes(tmp_path) -> None:
    payload = run_p1l3_multi_building_block_generalization(output_dir=tmp_path / "p1l3")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]
    assert payload["summary"]["final_committed_texts"] == EXPECTED_TARGETS


def test_p1l3_targets_are_unseen_and_not_in_scene_or_teacher_params(tmp_path) -> None:
    payload = run_p1l3_multi_building_block_generalization(output_dir=tmp_path / "p1l3")
    taught_examples = set(payload["training_story"]["taught_examples"])
    for episode in payload["episodes"]:
        target = episode["target"]
        assert target not in taught_examples
        assert target not in json.dumps(episode["scene"], ensure_ascii=False)
        for row in episode["rows"]:
            for bias in (row.get("teacher_intervention", {}) or {}).get("action_biases", []):
                assert target not in json.dumps(bias.get("params", {}), ensure_ascii=False)
        assert episode["pass_conditions"]["teacher_does_not_supply_final_answer"]


def test_p1l3_each_episode_has_humanlike_continuous_process(tmp_path) -> None:
    payload = run_p1l3_multi_building_block_generalization(output_dir=tmp_path / "p1l3")
    for episode in payload["episodes"]:
        rows = episode["rows"]
        selected_by_tick = {row["tick"]: row["selected_actions"] for row in rows}
        assert len(rows) >= episode["scene"]["min_ticks"]
        assert episode["first_reread_tick"] >= 0
        assert episode["first_full_commit_tick"] >= episode["first_reread_tick"]
        assert episode["reward_tick"] >= episode["first_full_commit_tick"]
        assert any("action::wait" in selected for selected in selected_by_tick.values())
        assert any("action::text_reread" in selected for selected in selected_by_tick.values())
        assert any(
            event["event_type"] == "commit" and event["token"] == episode["target"]
            for event in rows[-1]["text_events"]
        )
        assert rows[-1]["visible_text_after"] == ""
        assert rows[-1]["selected_actions"][0] == "action::text_commit"


def test_p1l3_sources_and_position_complexity_are_visible(tmp_path) -> None:
    payload = run_p1l3_multi_building_block_generalization(output_dir=tmp_path / "p1l3")
    position_episodes = [episode for episode in payload["episodes"] if episode["scene"].get("position_block")]
    assert len(position_episodes) >= 3
    for episode in payload["episodes"]:
        source_roles = [step["source_role"] for step in episode["phrase_plan"]]
        assert "color" in source_roles
        assert "object" in source_roles
        if episode["scene"].get("position_block"):
            assert "position" in source_roles
            assert len(episode["source_switch_events"]) >= 2
        else:
            assert len(episode["source_switch_events"]) >= 1


def test_p1l3_outputs_clean_artifacts(tmp_path) -> None:
    payload = run_p1l3_multi_building_block_generalization(output_dir=tmp_path / "p1l3")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    for text in (html, markdown, serialized):
        for target in EXPECTED_TARGETS:
            assert target in text
        assert "sk-" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"
