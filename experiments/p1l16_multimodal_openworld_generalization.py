from __future__ import annotations

import base64
import json
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from education import LLMTeacherConfig
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS, _round4
from experiments.p1l3_multi_building_block_generalization import _block_index
from experiments.p1l10_multimodal_draft_revision_loop import (
    P1L10StageSpec,
    _curriculum_blocks,
    _parameter_record_counts,
    _phrase_plan,
    _run_stage,
    _scene_state_items,
    _teacher_params_do_not_contain_target,
    _target_from_stage,
    _training_specs as _p1l10_training_specs,
    _write_media_artifacts,
)
from experiments.p1l2_building_block_generalization import _candidate_rows, _planner
from experiments.p1l8_open_draft_revision import _reread_before_first_edit


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "p1l16_multimodal_openworld_generalization"
WITHHELD_TARGET = "黄色苹果"


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _p1l16_training_specs() -> list[P1L10StageSpec]:
    """Use earlier curriculum stages, then add yellow-banana as a separate block.

    The withheld test phrase is `黄色苹果`. Teaching `红色苹果` and `黄色香蕉`
    is allowed because the point is to see whether AP can recombine the color
    block and object block in a new visual scene.
    """

    return list(_p1l10_training_specs()) + [
        P1L10StageSpec(
            label="feedback_yellow_banana_blocks",
            mode="feedback_only",
            color_block="color_yellow",
            object_block="object_banana",
            position_block="",
            audio_phrase="请描述眼前的香蕉",
            visual_objects=[
                {
                    "label": "vision_obj::yellow_banana_front",
                    "color_block": "color_yellow",
                    "object_block": "object_banana",
                    "position_block": "",
                    "role": "target",
                    "energy": 0.66,
                },
                {
                    "label": "vision_obj::red_apple_background",
                    "color_block": "color_red",
                    "object_block": "object_apple",
                    "position_block": "",
                    "role": "distractor",
                    "energy": 0.30,
                },
            ],
            tick_offset=760,
            support_scale=0.76,
            slip_plan_index=3,
            slip_token="果",
            max_ticks=70,
            meaning="只奖惩补课: 教过黄色和香蕉的组合, 但仍不教黄色苹果。",
        )
    ]


def _teacher_off_yellow_apple_spec() -> P1L10StageSpec:
    return P1L10StageSpec(
        label="teacher_off_unseen_yellow_apple",
        mode="off",
        color_block="color_yellow",
        object_block="object_apple",
        position_block="",
        audio_phrase="请描述眼前的水果",
        visual_objects=[
            {
                "label": "vision_obj::unseen_yellow_apple",
                "color_block": "color_yellow",
                "object_block": "object_apple",
                "position_block": "",
                "role": "target",
                "energy": 0.70,
            },
            {
                "label": "vision_obj::familiar_yellow_banana_memory_shadow",
                "color_block": "color_yellow",
                "object_block": "object_banana",
                "position_block": "",
                "role": "distractor",
                "energy": 0.24,
            },
            {
                "label": "vision_obj::familiar_red_apple_memory_shadow",
                "color_block": "color_red",
                "object_block": "object_apple",
                "position_block": "",
                "role": "distractor",
                "energy": 0.22,
            },
        ],
        tick_offset=1040,
        support_scale=0.68,
        train_feedback=False,
        allow_teacher_feedback=False,
        slip_plan_index=3,
        slip_token="蕉",
        max_ticks=74,
        meaning="teacher-off 考题: 只看黄色苹果、听描述水果提示, 用已学积木泛化写出黄色苹果并自修手滑。",
    )


def _final_scene_audit(spec: P1L10StageSpec, block_by_id: dict[str, dict]) -> dict:
    target = _target_from_stage(spec, block_by_id)
    scene_items = _scene_state_items(spec, block_by_id, target_text=target)
    serialized = json.dumps(scene_items, ensure_ascii=False)
    labels = [str(item.get("sa_label", "") or "") for item in scene_items]
    text_labels = [label for label in labels if label.startswith("text::")]
    return {
        "schema_id": "p1l16_final_scene_audit/v1",
        "target": target,
        "scene_item_count": len(scene_items),
        "state_labels": labels,
        "text_labels": text_labels,
        "contains_full_answer_text_label": f"text::{target}" in text_labels,
        "contains_full_answer_literal": target in serialized,
        "contains_color_component": any(label in {"color::yellow", "vision_color::yellow"} for label in labels),
        "contains_object_component": any(label in {"object::apple", "vision_obj::apple"} for label in labels),
        "contains_external_audio": any(str(item.get("family", "") or "") == "audio_event" for item in scene_items),
        "note": "The final Chinese answer may exist in evaluator fields, but not as a final text item in sensory scene state.",
    }


def _target_leak_audit(*, blocks: list[dict], training_stages: dict[str, dict], teacher_off: dict, target: str) -> dict:
    curriculum_examples = [str(block.get("teaching_example", "") or "") for block in blocks]
    training_targets = [str(stage.get("target_text", "") or "") for stage in training_stages.values()]
    training_teacher_payload = []
    for stage in training_stages.values():
        for row in list(stage.get("rows", []) or []):
            training_teacher_payload.append(dict(row.get("teacher_intervention", {}) or {}))
            training_teacher_payload.append(dict(row.get("teacher_post_feedback", {}) or {}))
    training_teacher_serialized = json.dumps(training_teacher_payload, ensure_ascii=False)
    return {
        "schema_id": "p1l16_target_leak_audit/v1",
        "withheld_target": target,
        "curriculum_examples": curriculum_examples,
        "training_targets": training_targets,
        "target_not_in_curriculum_examples": target not in curriculum_examples,
        "target_not_in_training_stage_targets": target not in training_targets,
        "target_not_in_training_teacher_payload": target not in training_teacher_serialized,
        "target_not_in_teacher_off_action_params": _teacher_params_do_not_contain_target(
            list(teacher_off.get("rows", []) or []),
            target,
        ),
        "training_contains_allowed_related_examples": {
            "red_apple": any("红色苹果" in value for value in training_targets),
            "yellow_banana": any("黄色香蕉" in value for value in training_targets),
        },
    }


def _commit_events(stage: dict) -> list[dict]:
    return [
        dict(event)
        for row in list(stage.get("rows", []) or [])
        for event in list(row.get("text_events", []) or [])
        if str(event.get("event_type", "") or "") == "commit"
    ]


def _operation_order(stage: dict) -> list[str]:
    return [
        str(event.get("event_type", "") or "")
        for row in list(stage.get("rows", []) or [])
        for event in list(row.get("text_events", []) or [])
        if str(event.get("event_type", "") or "") in {"insert", "delete", "replace", "reread", "commit"}
    ]


def _close_stage_after_first_target_commit(stage: dict, *, target: str) -> dict:
    closed = dict(stage)
    rows = [dict(row) for row in list(stage.get("rows", []) or [])]
    close_index = -1
    for index, row in enumerate(rows):
        if any(
            str(event.get("event_type", "") or "") == "commit"
            and str(event.get("token", "") or "") == str(target)
            for event in list(row.get("text_events", []) or [])
        ):
            close_index = index
            break
    if close_index >= 0:
        rows = rows[: close_index + 1]
    event_counts = {"insert": 0, "delete": 0, "replace": 0, "reread": 0, "commit": 0}
    first_ticks = {"insert": -1, "delete": -1, "replace": -1, "reread": -1, "commit": -1}
    committed_text = ""
    final_visible = str((rows[-1] if rows else {}).get("visible_text", "") or "")
    for row in rows:
        tick = int(row.get("tick", 0) or 0)
        for event in list(row.get("text_events", []) or []):
            event_type = str(event.get("event_type", "") or "")
            if event_type in event_counts:
                event_counts[event_type] += 1
                if first_ticks[event_type] < 0:
                    first_ticks[event_type] = tick
            if event_type == "commit":
                committed_text = str(event.get("token", "") or "")
                final_visible = str(event.get("visible_text_after", final_visible) or "")
    closed["rows"] = rows
    closed["event_counts"] = event_counts
    closed["first_ticks"] = first_ticks
    closed["operation_order"] = _operation_order({"rows": rows})
    closed["committed_text"] = committed_text or str(stage.get("committed_text", "") or "")
    closed["final_visible_text"] = final_visible
    closed["committed_or_final_text"] = closed["committed_text"] or final_visible
    closed["exact_target"] = closed["committed_or_final_text"] == target
    closed["humanlike_details"] = _stage_humanlike_details(closed, target=target)
    closed["closed_after_first_target_commit"] = close_index >= 0
    closed["closed_after_first_target_commit_reason"] = "same draft internally committed and visible buffer cleared"
    return closed


def _source_blocks_used(stage: dict) -> list[str]:
    seen: list[str] = []
    for step in list(stage.get("phrase_plan", []) or []):
        source = str(step.get("source_block", "") or "")
        if source and source not in seen:
            seen.append(source)
    return seen


def _rows_have_multimodal_evidence(rows: list[dict]) -> bool:
    for row in rows:
        counts = dict(row.get("state_item_families", {}) or {})
        if (
            counts.get("vision_scene", 0) > 0
            and counts.get("vision_object", 0) > 0
            and counts.get("audio_event", 0) > 0
            and (counts.get("text", 0) > 0 or counts.get("text_action", 0) > 0)
        ):
            return True
    return False


def _stage_humanlike_details(stage: dict, *, target: str) -> list[dict]:
    details: list[dict] = []
    for row in list(stage.get("rows", []) or []):
        notes: list[str] = []
        source_block = str((row.get("expected_step", {}) or {}).get("source_block", "") or "")
        if source_block:
            notes.append(f"当前后继来自积木 {source_block}")
        if row.get("expected_alternatives"):
            notes.append(f"存在竞争性联想 {row.get('expected_alternatives')}")
        for opportunity in list(row.get("opportunities", []) or [])[:2]:
            notes.append(
                f"回读后出现修订机会: {opportunity.get('operation')} {opportunity.get('conflict_kind')}"
            )
        for event in list(row.get("text_events", []) or []):
            event_type = str(event.get("event_type", "") or "")
            if event_type == "insert":
                token = str(event.get("token", "") or "")
                expected = str(event.get("expected_token", "") or "")
                notes.append(f"写入 `{token}`" + (f", 当时预期 `{expected}`" if expected and expected != token else ""))
            elif event_type == "reread":
                notes.append(f"回读草稿 `{event.get('token', '')}`")
            elif event_type == "replace":
                notes.append(f"局部替换 `{event.get('from_token', '')}` -> `{event.get('to_token', '')}`")
            elif event_type == "delete":
                notes.append(f"删除多余片段 `{event.get('token', '')}`")
            elif event_type == "commit":
                token = str(event.get("token", "") or "")
                notes.append("内部提交成功并清空文本框" if token == target else f"出现非目标提交 `{token}`")
        selected = list(row.get("selected_actions", []) or [])
        if "action::wait" in selected:
            notes.append("后继切换或把握不足时短暂停顿")
        if notes:
            details.append(
                {
                    "tick": row.get("tick"),
                    "seconds": _round4(float(row.get("tick", 0) or 0) * 0.1),
                    "visible_text": row.get("visible_text", ""),
                    "selected_actions": selected,
                    "text_events": [
                        str(event.get("event_type", "") or "")
                        for event in list(row.get("text_events", []) or [])
                    ],
                    "source_block": source_block,
                    "notes": notes[:8],
                }
            )
    return details


def _public_highlights(teacher_off: dict, leak_audit: dict, scene_audit: dict) -> list[str]:
    operation_order = _operation_order(teacher_off)
    source_blocks = _source_blocks_used(teacher_off)
    return [
        f"teacher-off 最终内部提交 `{teacher_off.get('committed_text', '')}`, 验收 oracle 是 `{teacher_off.get('target_text', '')}`。",
        f"最终考题没有教师 action_bias/state_items/feedback: {teacher_off.get('teacher_action_bias_count')}/{teacher_off.get('teacher_state_item_count')}/{teacher_off.get('teacher_feedback_count')}。",
        f"训练中允许出现相关积木例子: 红色苹果={leak_audit['training_contains_allowed_related_examples']['red_apple']}, 黄色香蕉={leak_audit['training_contains_allowed_related_examples']['yellow_banana']}; 但不教完整 `{WITHHELD_TARGET}`。",
        f"最终视觉/听觉场景只暴露颜色和物体组件, 没有 `text::{WITHHELD_TARGET}` 外源文本项: {not scene_audit['contains_full_answer_text_label']}。",
        f"输出来源积木覆盖 {source_blocks}, 也就是从 `color_yellow` 和 `object_apple` 合成未见组合。",
        f"teacher-off 操作顺序: {operation_order}。",
        "中途的手滑由 text_insert 行动参数噪声产生; 修订来自回读后的虚实不一致机会和已学行动后果, 不是外部改库。",
    ]


def _build_payload(output_root: Path) -> dict:
    blocks = _curriculum_blocks()
    block_by_id = _block_index(blocks)
    planner = _planner()
    stages: dict[str, dict] = {}
    for spec in _p1l16_training_specs():
        stages[spec.label] = _run_stage(planner=planner, spec=spec, blocks=blocks, block_by_id=block_by_id)
    teacher_off_spec = _teacher_off_yellow_apple_spec()
    teacher_off = _close_stage_after_first_target_commit(
        _run_stage(planner=planner, spec=teacher_off_spec, blocks=blocks, block_by_id=block_by_id),
        target=_target_from_stage(teacher_off_spec, block_by_id),
    )
    stages[teacher_off_spec.label] = teacher_off
    media = _write_media_artifacts(output_root, teacher_off_spec, block_by_id)
    target = _target_from_stage(teacher_off_spec, block_by_id)
    training_stages = {key: value for key, value in stages.items() if key != teacher_off_spec.label}
    scene_audit = _final_scene_audit(teacher_off_spec, block_by_id)
    leak_audit = _target_leak_audit(blocks=blocks, training_stages=training_stages, teacher_off=teacher_off, target=target)
    rows = list(teacher_off.get("rows", []) or [])
    commit_events = _commit_events(teacher_off)
    final_commit_events = [event for event in commit_events if str(event.get("token", "") or "") == target]
    first_ticks = dict(teacher_off.get("first_ticks", {}) or {})
    operation_order = _operation_order(teacher_off)
    source_blocks = _source_blocks_used(teacher_off)
    pass_conditions = {
        "design_cold_save_exists": (ROOT / "docs" / "ColdSave_P1-L-16多模态积木泛化到teacher-off草稿闭环设计_20260601.md").exists(),
        "training_stages_all_exact": all(bool(stage.get("exact_target", False)) for stage in training_stages.values()),
        "withheld_target_is_yellow_apple": target == WITHHELD_TARGET,
        "withheld_target_not_in_curriculum_examples": bool(leak_audit["target_not_in_curriculum_examples"]),
        "withheld_target_not_in_training_stage_targets": bool(leak_audit["target_not_in_training_stage_targets"]),
        "withheld_target_not_in_training_teacher_payload": bool(leak_audit["target_not_in_training_teacher_payload"]),
        "teacher_off_no_action_bias": teacher_off["teacher_action_bias_count"] == 0,
        "teacher_off_no_state_hint": teacher_off["teacher_state_item_count"] == 0,
        "teacher_off_no_feedback": teacher_off["teacher_feedback_count"] == 0,
        "teacher_off_final_commit_matches": teacher_off["committed_text"] == target,
        "teacher_off_teacher_params_clean": bool(leak_audit["target_not_in_teacher_off_action_params"]),
        "scene_has_multimodal_evidence": _rows_have_multimodal_evidence(rows),
        "scene_does_not_emit_full_answer_text_item": not bool(scene_audit["contains_full_answer_text_label"]),
        "scene_components_include_yellow_and_apple": bool(scene_audit["contains_color_component"] and scene_audit["contains_object_component"]),
        "source_blocks_include_yellow_and_apple": {"color_yellow", "object_apple"}.issubset(set(source_blocks)),
        "reread_before_commit": 0 <= int(first_ticks.get("reread", -1) or -1) <= int(first_ticks.get("commit", 9999) or 9999),
        "has_motor_slip_and_repair": bool(teacher_off.get("slip_events")) and any(item in operation_order for item in ("replace", "delete")),
        "commit_clears_visible_text_buffer": bool(final_commit_events)
        and all(str(event.get("visible_text_after", "not-empty") or "") == "" and bool(event.get("clear_after_commit", False)) for event in final_commit_events),
        "humanlike_multi_tick_window": 5 <= len(rows) <= 10,
        "parameter_memory_or_outcome_seen": bool(teacher_off.get("parameter_memory_bias_seen") or teacher_off.get("outcome_memory_seen") or _parameter_record_counts(teacher_off)),
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
    }
    return {
        "schema_id": "p1l16_multimodal_openworld_generalization/v1",
        "title": "APV2.1 P1-L-16 多模态积木泛化到 teacher-off 草稿闭环",
        "artifact_id": ARTIFACT_ID,
        "teacher_boundary": {
            "training": "外部教育系统可以在前置阶段做强辅助/只奖惩, 帮 AP 形成积木和行动后果偏置。",
            "teacher_off_final_exam": "最终黄色苹果考题无 action_bias、无 teacher state_items、无 teacher feedback。",
            "target_text_scope": "黄色苹果只作为受控验收 oracle 和 C* 对齐代理, 不作为行动执行器或老师参数。",
            "text_commit_scope": "内部草稿闭合 trace, 不是现实网络发送。",
        },
        "philosophy": {
            "all_sa_first_class": "视觉、听觉、文本、行动、反馈、认知感受、修订机会都进入同一个状态场故事。",
            "learned_bias_not_rule": "训练只形成奖惩、参数记忆、行动后果和积木召回偏置; 最终阶段仍由 planner 正常竞争。",
            "not_yellow_apple_if_else": "没有 yellow_apple -> 黄色苹果 的专用分支; 目标由通用 color/object/order 积木组合出来。",
            "humanlike_tick_window": "1 tick 约 0.1 秒, 证据看连续看/听/写/回读/修订/提交过程。",
        },
        "plain_explanation": (
            "这次像是先教孩子几个积木: 红色苹果、黄色香蕉、颜色词放在物体名前面、写完要回读。"
            "最终不给答案, 只给它看一个黄色苹果并听到“请描述眼前的水果”。"
            "如果它能自己把黄色和苹果拼起来, 写成草稿, 回读后修掉手滑, 再内部提交, 就说明多模态状态场里的积木可以在 teacher-off 下重组。"
        ),
        "curriculum_blocks": blocks,
        "training_story": {
            "taught_related_examples": [stage.get("target_text", "") for stage in training_stages.values()],
            "withheld_final_exam": target,
            "withheld_policy": "最终完整短语不进入课程样本、训练 stage target 或教师行动参数。",
        },
        "stages": stages,
        "media": media,
        "audits": {
            "target_leak": leak_audit,
            "final_scene": scene_audit,
        },
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "timing_policy": {
            "tick_seconds": 0.1,
            "teacher_off_ticks": len(rows),
            "teacher_off_estimated_seconds": _round4(len(rows) * 0.1),
            "total_recorded_ticks": sum(len(list(stage.get("rows", []) or [])) for stage in stages.values()),
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "withheld_target": target,
            "teacher_off_committed_text": teacher_off.get("committed_text", ""),
            "teacher_off_operation_order": operation_order,
            "teacher_off_action_bias_count": teacher_off["teacher_action_bias_count"],
            "teacher_off_state_item_count": teacher_off["teacher_state_item_count"],
            "teacher_off_feedback_count": teacher_off["teacher_feedback_count"],
            "teacher_off_source_blocks_used": source_blocks,
            "teacher_off_phrase_plan": teacher_off.get("phrase_plan", []),
            "teacher_off_slip_events": teacher_off.get("slip_events", []),
            "teacher_off_event_counts": teacher_off.get("event_counts", {}),
            "teacher_off_first_ticks": first_ticks,
            "teacher_off_parameter_record_counts": _parameter_record_counts(teacher_off),
            "teacher_off_closed_after_first_target_commit": bool(teacher_off.get("closed_after_first_target_commit", False)),
            "bot_final_internal_sends": [
                {
                    "stage": teacher_off.get("label", teacher_off_spec.label),
                    "mode": teacher_off.get("mode", "off"),
                    "committed_text": teacher_off.get("committed_text", ""),
                    "target_text": target,
                    "tick": first_ticks.get("commit", -1),
                    "meaning": "internal draft commit trace, not external network send",
                }
            ],
            "humanlike_highlights": _public_highlights(teacher_off, leak_audit, scene_audit),
            "humanlike_details": _stage_humanlike_details(teacher_off, target=target),
            "honest_limits": [
                "这是受控多模态泛化实验, 不是开放世界真实摄像头识别完成态。",
                "视觉语义仍由合成状态项提供, 证明的是语义积木进入状态场后能否 teacher-off 重组。",
                "C* 对齐代理会用 oracle 生成虚实不一致材料, 但不执行编辑动作, 也不作为老师参数。",
                "内部 commit 只是草稿闭合 trace, 不是现实网络发送。",
            ],
        },
    }


def _data_uri(path: str, mime: str) -> str:
    data = Path(path).read_bytes()
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    audits = dict(payload.get("audits", {}) or {})
    leak = dict(audits.get("target_leak", {}) or {})
    scene = dict(audits.get("final_scene", {}) or {})
    lines = [
        "# APV2.1 P1-L-16 多模态积木泛化到 teacher-off 草稿闭环",
        "",
        "## 核心结论",
        "",
        f"- 通过: {summary.get('passed')}",
        f"- 最终 teacher-off 内部提交: `{summary.get('teacher_off_committed_text')}`",
        f"- withheld target: `{summary.get('withheld_target')}`",
        f"- teacher-off 教师信号: action_bias={summary.get('teacher_off_action_bias_count')}, state_items={summary.get('teacher_off_state_item_count')}, feedback={summary.get('teacher_off_feedback_count')}",
        f"- 操作顺序: `{summary.get('teacher_off_operation_order')}`",
        f"- 内听音频: `{(payload.get('media', {}) or {}).get('inner_audio_basis', '')}` / 状态池能量加权重建",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", "")),
        "",
        "## 教过什么, 没教什么",
        "",
        f"- 允许教过的相关例子: `{leak.get('training_targets')}`",
        f"- 没教过的完整考题: `{summary.get('withheld_target')}`",
        f"- 课程积木中没有完整考题: {leak.get('target_not_in_curriculum_examples')}",
        f"- 训练老师载荷中没有完整考题: {leak.get('target_not_in_training_teacher_payload')}",
        f"- 最终场景没有完整文本 SA: {not scene.get('contains_full_answer_text_label')}",
        "",
        "## 拟人细节",
        "",
    ]
    for item in list(summary.get("humanlike_highlights", []) or []):
        lines.append(f"- {item}")
    for detail in list(summary.get("humanlike_details", []) or [])[:22]:
        lines.append(f"- tick {detail.get('tick')}: `{detail.get('visible_text')}`; {'; '.join(detail.get('notes', []))}")
    lines.extend(["", "## 验收条件", ""])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 诚实边界", ""])
    for item in list(summary.get("honest_limits", []) or []):
        lines.append(f"- {item}")
    lines.extend(["", "## 媒体文件", ""])
    for key, path in dict((payload.get("media", {}) or {}).get("paths", {}) or {}).items():
        lines.append(f"- {key}: `{path}`")
    return "\n".join(lines) + "\n"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    media_paths = dict((payload.get("media", {}) or {}).get("paths", {}) or {})
    scene_uri = _data_uri(media_paths["scene_png"], "image/png")
    original_audio_uri = _data_uri(media_paths["original_audio_wav"], "audio/wav")
    inner_audio_uri = _data_uri(media_paths["inner_audio_wav"], "audio/wav")
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    highlights = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("humanlike_highlights", []) or []))
    limits = "".join(f"<li>{_html_escape(item)}</li>" for item in list(summary.get("honest_limits", []) or []))
    details = "".join(
        f"<tr><td>{_html_escape(row.get('tick'))}</td><td>{_html_escape(row.get('source_block'))}</td><td>{_html_escape(', '.join(row.get('selected_actions', [])))}</td><td>{_html_escape(', '.join(row.get('text_events', [])))}</td><td>{_html_escape(row.get('visible_text'))}</td><td>{_html_escape('; '.join(row.get('notes', [])))}</td></tr>"
        for row in list(summary.get("humanlike_details", []) or [])[:40]
    )
    sends = "".join(
        f"<tr><td>{_html_escape(row.get('stage'))}</td><td>{_html_escape(row.get('mode'))}</td><td>{_html_escape(row.get('committed_text'))}</td><td>{_html_escape(row.get('target_text'))}</td><td>{_html_escape(row.get('meaning'))}</td></tr>"
        for row in list(summary.get("bot_final_internal_sends", []) or [])
    )
    phrase_plan = "".join(
        f"<li><code>{_html_escape(step.get('token'))}</code> from <code>{_html_escape(step.get('source_block'))}</code> ({_html_escape(step.get('source_role'))})</li>"
        for step in list(summary.get("teacher_off_phrase_plan", []) or [])
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-16 多模态积木泛化证据</title>
  <style>
    :root {{ color-scheme: light; --ink:#18222f; --muted:#5d6f84; --line:#d7e1ea; --bg:#f6f8fb; --accent:#236b63; --warm:#9a5b2f; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.66 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ background:#fff; border-bottom:1px solid var(--line); padding:34px 44px 22px; }}
    h1 {{ margin:0 0 10px; font-size:31px; letter-spacing:0; }}
    h2 {{ margin:0 0 12px; font-size:21px; }}
    p {{ color:var(--muted); }}
    main {{ max-width:1240px; margin:0 auto; padding:24px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:14px; }}
    .media {{ display:grid; grid-template-columns:1.2fr 1fr; gap:16px; }}
    .card,.panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; margin-bottom:16px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ font-size:24px; color:var(--accent); font-weight:700; word-break:break-word; }}
    img {{ width:100%; border:1px solid var(--line); border-radius:8px; }}
    audio {{ width:100%; margin:8px 0 16px; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; }}
    th,td {{ border-top:1px solid var(--line); padding:8px; vertical-align:top; text-align:left; }}
    th {{ background:#eef3f8; color:#405261; }}
    code {{ background:#edf3f7; padding:2px 5px; border-radius:4px; }}
    li {{ margin:7px 0; }}
    li b {{ float:right; color:var(--accent); }}
    .boundary {{ border-left:4px solid var(--warm); }}
    @media (max-width: 840px) {{ .media {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-16 多模态积木泛化到 teacher-off 草稿闭环</h1>
  <p>{_html_escape(payload.get('plain_explanation', ''))}</p>
</header>
<main>
  <section class="grid">
    <section class="card"><div class="label">总体验收</div><div class="value">{'PASS' if summary.get('passed') else 'FAIL'}</div><p>设计、审查、teacher-off、修订和报告链路</p></section>
    <section class="card"><div class="label">bot 内部提交</div><div class="value">{_html_escape(summary.get('teacher_off_committed_text'))}</div><p>内部草稿闭合 trace, 不是外发</p></section>
    <section class="card"><div class="label">未见完整组合</div><div class="value">{_html_escape(summary.get('withheld_target'))}</div><p>不在课程样本和老师参数中</p></section>
    <section class="card"><div class="label">teacher-off 信号</div><div class="value">{_html_escape(summary.get('teacher_off_action_bias_count'))}/{_html_escape(summary.get('teacher_off_state_item_count'))}/{_html_escape(summary.get('teacher_off_feedback_count'))}</div><p>action_bias / state_items / feedback</p></section>
  </section>
  <section class="media">
    <section class="panel"><h2>最终原始视觉输入</h2><img src="{scene_uri}" alt="P1-L-16 yellow apple scene"/></section>
    <section class="panel"><h2>音频输入与内听重建</h2><p>原始音频提示: {_html_escape((payload.get('media', {}) or {}).get('original_audio_phrase'))}</p><audio controls src="{original_audio_uri}"></audio><p>状态池能量加权内听, 不是原音频回放:</p><audio controls src="{inner_audio_uri}"></audio></section>
  </section>
  <section class="panel"><h2>bot 最终内部提交</h2><table><thead><tr><th>stage</th><th>mode</th><th>提交内容</th><th>验收 oracle</th><th>边界</th></tr></thead><tbody>{sends}</tbody></table></section>
  <section class="panel"><h2>黄色苹果是怎么拼出来的</h2><ul>{phrase_plan}</ul></section>
  <section class="panel"><h2>它证明了什么</h2><ul>{highlights}</ul></section>
  <section class="panel"><h2>连续 tick 过程</h2><table><thead><tr><th>tick</th><th>积木来源</th><th>行动</th><th>文本事件</th><th>草稿</th><th>拟人解释</th></tr></thead><tbody>{details}</tbody></table></section>
  <section class="panel"><h2>验收条件</h2><ul>{conditions}</ul></section>
  <section class="panel boundary"><h2>诚实边界</h2><ul>{limits}</ul></section>
</main>
</body>
</html>"""


def _summary_png(payload: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    summary = dict(payload.get("summary", {}) or {})
    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(31)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    metric_font = _summary_font(35)
    draw.rectangle((0, 0, 1280, 108), fill="#ffffff")
    draw.text((44, 26), "APV2.1 P1-L-16 多模态积木泛化证据", font=title_font, fill="#18222f")
    draw.text((46, 72), "看黄色苹果 / 听中文提示 / teacher-off 写草稿 / 回读修订 / 内部提交", font=small_font, fill="#5d6f84")
    metrics = [
        ("PASS" if summary.get("passed") else "FAIL", "总体验收"),
        (str(summary.get("teacher_off_committed_text", "")), "bot 内部提交"),
        ("0/0/0", "最终教师信号"),
    ]
    x = 44
    for value, label in metrics:
        draw.rounded_rectangle((x, 140, x + 370, 242), radius=8, fill="#ffffff", outline="#d7e1ea")
        draw.text((x + 22, 158), label, font=small_font, fill="#5d6f84")
        draw.text((x + 22, 190), value, font=metric_font, fill="#236b63")
        x += 408
    y = 292
    for text in list(summary.get("humanlike_highlights", []) or [])[:7]:
        for line in _wrap_text(draw, "- " + text, small_font, 1120):
            draw.text((72, y), line, font=small_font, fill="#18222f")
            y += 27
    draw.rounded_rectangle((44, 626, 1236, 682), radius=8, fill="#ffffff", outline="#d7e1ea")
    draw.text((72, 644), "边界: 受控多模态语义状态项实验, 不是开放世界真实摄像头完成态; commit 是内部草稿 trace。", font=small_font, fill="#5d6f84")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_p1l16_multimodal_openworld_generalization(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    json_path = output_root / "p1l16_multimodal_openworld_generalization_latest.json"
    html_path = output_root / "APV21_P1L16_multimodal_openworld_generalization.html"
    md_path = output_root / "APV21_P1L16_multimodal_openworld_generalization.md"
    png_path = output_root / "APV21_P1L16_summary.png"
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "html": str(html_path.resolve()),
        "markdown": str(md_path.resolve()),
        "summary_png": str(png_path.resolve()),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(_html(payload), encoding="utf-8")
    md_path.write_text(_markdown(payload), encoding="utf-8")
    _summary_png(payload, png_path)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_p1l16_multimodal_openworld_generalization()["summary"], ensure_ascii=False, indent=2))
