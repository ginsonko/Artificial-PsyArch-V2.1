from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from experiments.p1l2_building_block_generalization import BAD_ENCODING_MARKERS, TEXT_YELLOW_APPLE, run_p1l2_building_block_generalization


def test_p1l2_building_block_generalization_passes(tmp_path) -> None:
    payload = run_p1l2_building_block_generalization(output_dir=tmp_path / "p1l2")
    assert payload["summary"]["passed"], payload["summary"]["pass_conditions"]


def test_p1l2_final_internal_send_and_humanlike_ticks(tmp_path) -> None:
    payload = run_p1l2_building_block_generalization(output_dir=tmp_path / "p1l2")
    summary = payload["summary"]
    episode = payload["episode"]
    assert summary["final_committed_text"] == TEXT_YELLOW_APPLE
    assert payload["bot_final_internal_send"]["meaning"].endswith("not real external network send")
    assert episode["first_reread_tick"] >= 0
    assert episode["source_switch_tick"] > episode["first_reread_tick"]
    assert episode["first_full_commit_tick"] >= episode["source_switch_tick"]
    assert episode["reward_tick"] >= episode["first_full_commit_tick"]
    highlights = "\n".join(summary["humanlike_highlights"])
    assert "颜色积木切换到物体积木" in highlights
    assert "回读" in highlights
    assert "奖励未见组合" in highlights


def test_p1l2_teacher_does_not_supply_final_answer(tmp_path) -> None:
    payload = run_p1l2_building_block_generalization(output_dir=tmp_path / "p1l2")
    target = payload["summary"]["unseen_target"]
    assert target not in set(payload["episode"]["taught_examples"])
    teacher_params = [
        bias.get("params", {})
        for row in payload["episode"]["rows"]
        for bias in (row.get("teacher_intervention", {}) or {}).get("action_biases", [])
    ]
    assert all(target not in json.dumps(params, ensure_ascii=False) for params in teacher_params)
    assert payload["summary"]["pass_conditions"]["fake_llm_does_not_supply_final_answer"]


def test_p1l2_block_sources_are_visible(tmp_path) -> None:
    payload = run_p1l2_building_block_generalization(output_dir=tmp_path / "p1l2")
    rows = payload["episode"]["rows"]
    color_tokens = [row["expected_token"] for row in rows if row["source_block"] == "banana_yellow_color" and row["expected_token"]]
    object_tokens = [row["expected_token"] for row in rows if row["source_block"] == "object_apple_name" and row["expected_token"]]
    assert color_tokens == ["\u9ec4", "\u8272"]
    assert object_tokens == ["\u82f9", "\u679c"]
    assert rows[payload["summary"]["source_switch_tick"]]["source_block"] == "object_apple_name"


def test_p1l2_outputs_clean_artifacts(tmp_path) -> None:
    payload = run_p1l2_building_block_generalization(output_dir=tmp_path / "p1l2")
    paths = payload["output_paths"]
    for key in ("json", "html", "markdown", "summary_png"):
        path = Path(paths[key])
        assert path.exists(), key
        assert path.stat().st_size > 200, key
    html = Path(paths["html"]).read_text(encoding="utf-8")
    markdown = Path(paths["markdown"]).read_text(encoding="utf-8")
    serialized = Path(paths["json"]).read_text(encoding="utf-8")
    for text in (html, markdown, serialized):
        assert "黄色苹果" in text
        assert "sk-" not in text
        for marker in BAD_ENCODING_MARKERS:
            assert marker not in text
    with Image.open(paths["summary_png"]) as image:
        assert image.size == (1280, 720)
        assert image.mode == "RGB"

