from __future__ import annotations

import json
import os
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from education import LLMTeacherClient, LLMTeacherConfig
from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.p1l2_building_block_generalization import BAD_ENCODING_MARKERS
from experiments.p1l3_multi_building_block_generalization import _curriculum_blocks
from experiments.p1l5_long_random_generalization import DEFAULT_SEED, run_p1l5_long_random_generalization


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SEEDS = (DEFAULT_SEED, DEFAULT_SEED + 1, DEFAULT_SEED + 2)
GRADE_ORDER = ("exact", "near", "wrong")


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _enabled_live_judge() -> bool:
    return str(os.environ.get("APV21_LLM_TEACHER_ENABLE_LIVE_JUDGE", "") or "").strip().lower() in {"1", "true", "yes", "on"}


def _block_units(text: str, blocks: list[dict]) -> dict[str, tuple[str, ...]]:
    """Extract visible curriculum units from a committed phrase.

    This is deliberately used only by the post-output reference judge. It does
    not feed AP's action loop. The goal is to distinguish a childlike near word
    order from a truly wrong color/object/position binding.
    """

    units: dict[str, list[str]] = {"color": [], "object": [], "position": []}
    phrase = str(text or "")
    for block in blocks:
        kind = str(block.get("lesson_kind", "") or "")
        if kind not in units:
            continue
        example = str(block.get("teaching_example", "") or "")
        if example and example in phrase:
            units[kind].append(str(block.get("block_id", "") or example))
    return {key: tuple(value) for key, value in units.items()}


def reference_posthoc_judge(*, record: dict, blocks: list[dict]) -> dict:
    """Grade an already committed output without producing any AP actions."""

    committed = str(record.get("committed_text", "") or "")
    target = str(record.get("target_text", "") or "")
    near_variants = {str(row) for row in list(record.get("near_variants", []) or []) if str(row)}
    if committed == target:
        grade = "exact"
        rationale = "提交文本与目标完全一致。"
    elif committed in near_variants:
        grade = "near"
        rationale = "提交文本属于预先定义的近似语序, 意义接近但不是标准目标。"
    elif _block_units(committed, blocks) == _block_units(target, blocks) and any(_block_units(target, blocks).values()):
        grade = "near"
        rationale = "颜色/物体/位置核心绑定一致, 但表达顺序或助词不完全一致。"
    else:
        grade = "wrong"
        rationale = "颜色、物体或位置绑定不一致, 或缺少关键组成。"
    feedback = _feedback_for_grade(grade, source="reference_posthoc_judge")
    return {
        "schema_id": "p1l6_reference_posthoc_judge/v1",
        "available": True,
        "judge_kind": "reference",
        "grade": grade,
        "feedback": feedback,
        "rationale": rationale,
        "forbidden_fields_discarded": [],
        "meaning": "post-output judge only; no action or answer fields are returned to AP",
    }


def _feedback_for_grade(grade: str, *, source: str) -> dict:
    if grade == "exact":
        values = {"reward": 0.68, "punishment": 0.0, "correctness": 0.80, "confidence": 0.92}
    elif grade == "near":
        values = {"reward": 0.36, "punishment": 0.02, "correctness": 0.52, "confidence": 0.86}
    else:
        values = {"reward": 0.0, "punishment": 0.30, "correctness": 0.08, "confidence": 0.88}
    return {
        "schema_id": "posthoc_judge_feedback/v1",
        **values,
        "source": source,
        "notes": ["post_output_evaluation_only", f"grade={grade}"],
    }


def _extract_trial_records(seed_payload: dict, *, seed: int) -> list[dict]:
    records: list[dict] = []
    for episode in list(seed_payload.get("episodes", []) or []):
        if episode.get("trial_kind") == "multitask_pair":
            for segment in list(episode.get("segments", []) or []):
                trial = dict(segment.get("trial", {}) or {})
                scene = dict(segment.get("scene", {}) or {})
                records.append(_trial_record(seed=seed, episode_id=str(scene.get("episode_id", episode.get("episode_id", "")) or ""), trial=trial, target_text=str(segment.get("target_text", "") or "")))
            continue
        for trial in list(episode.get("trials", []) or []):
            records.append(_trial_record(seed=seed, episode_id=str(episode.get("episode_id", "") or ""), trial=dict(trial), target_text=str(episode.get("target_text", trial.get("target_text", "")) or "")))
    return records


def _trial_record(*, seed: int, episode_id: str, trial: dict, target_text: str) -> dict:
    rows = list(trial.get("rows", []) or [])
    evaluation = dict(trial.get("teacher_evaluation", {}) or {})
    details = list(trial.get("humanlike_details", []) or [])
    tick_start = int(rows[0].get("tick", trial.get("tick_offset", 0)) if rows else trial.get("tick_offset", 0) or 0)
    tick_end = int(rows[-1].get("tick", tick_start) if rows else tick_start)
    return {
        "schema_id": "p1l6_trial_commit_record/v1",
        "seed": int(seed),
        "episode_id": str(episode_id or ""),
        "trial_kind": str(trial.get("trial_kind", "") or ""),
        "target_text": str(target_text or trial.get("target_text", "") or ""),
        "committed_text": str(trial.get("final_committed_text", "") or ""),
        "near_variants": [str(row) for row in list(trial.get("near_variants", []) or []) if str(row)],
        "fake_teacher_grade": str(evaluation.get("grade", "") or "none"),
        "fake_teacher_feedback": dict(evaluation.get("feedback", {}) or {}),
        "tick_start": tick_start,
        "tick_end": tick_end,
        "row_count": len(rows),
        "trace_summary": {
            "first_reread_tick": int(trial.get("first_reread_tick", -1) or -1),
            "first_commit_tick": int(trial.get("first_commit_tick", -1) or -1),
            "reward_tick": int(trial.get("reward_tick", -1) or -1),
            "punishment_tick": int(trial.get("punishment_tick", -1) or -1),
            "humanlike_notes": [
                "; ".join(str(note) for note in list(detail.get("notes", []) or []))
                for detail in details[:5]
            ],
        },
    }


def _judge_all(records: list[dict], blocks: list[dict]) -> list[dict]:
    judged = []
    for record in records:
        reference = reference_posthoc_judge(record=record, blocks=blocks)
        fake_grade = str(record.get("fake_teacher_grade", "") or "")
        judged.append(
            {
                "schema_id": "p1l6_judged_commit/v1",
                **record,
                "reference_judge": reference,
                "reference_grade": reference["grade"],
                "judge_agrees_with_fake_teacher": fake_grade == reference["grade"],
                "forbidden_action_output_count": len(list(reference.get("forbidden_fields_discarded", []) or [])),
            }
        )
    return judged


def _maybe_live_llm_judge(records: list[dict], blocks: list[dict], *, max_samples: int) -> dict:
    config = LLMTeacherConfig.from_env()
    trace = config.public_trace()
    if not _enabled_live_judge():
        return {
            "schema_id": "p1l6_live_llm_judge_trace/v1",
            "status": "disabled",
            "reason": "set APV21_LLM_TEACHER_ENABLE_LIVE_JUDGE=1 to run optional live post-output judging",
            "config": trace,
            "sample_count": 0,
            "records": [],
        }
    if not config.base_url or not config.api_key:
        return {
            "schema_id": "p1l6_live_llm_judge_trace/v1",
            "status": "skipped_unconfigured",
            "reason": "base URL or API key is missing; config stays env-only",
            "config": trace,
            "sample_count": 0,
            "records": [],
        }
    client = LLMTeacherClient(config)
    rows = []
    errors = []
    for record in records[: max(0, int(max_samples))]:
        try:
            judged = client.judge_post_output(
                goal="grade APV2.1 committed output after the learner has already answered",
                taught_blocks=blocks,
                target_text=str(record.get("target_text", "") or ""),
                committed_text=str(record.get("committed_text", "") or ""),
                near_variants=list(record.get("near_variants", []) or []),
                trace_summary=dict(record.get("trace_summary", {}) or {}),
            )
            rows.append(
                {
                    "seed": record.get("seed"),
                    "episode_id": record.get("episode_id"),
                    "trial_kind": record.get("trial_kind"),
                    "committed_text": record.get("committed_text"),
                    "target_text": record.get("target_text"),
                    "fake_teacher_grade": record.get("fake_teacher_grade"),
                    "live_grade": judged.get("grade"),
                    "live_judge": judged,
                }
            )
        except Exception as exc:  # pragma: no cover - live network path is optional.
            errors.append({"episode_id": record.get("episode_id"), "error": str(exc)[:500]})
    return {
        "schema_id": "p1l6_live_llm_judge_trace/v1",
        "status": "completed" if rows and not errors else ("error" if errors else "no_samples"),
        "config": trace,
        "sample_count": len(rows),
        "records": rows,
        "errors": errors,
    }


def _confusion_matrix(judged_records: list[dict]) -> dict:
    matrix = {fake: {judge: 0 for judge in GRADE_ORDER} for fake in GRADE_ORDER}
    for record in judged_records:
        fake = str(record.get("fake_teacher_grade", "") or "wrong")
        judge = str(record.get("reference_grade", "") or "wrong")
        if fake not in matrix:
            matrix[fake] = {label: 0 for label in GRADE_ORDER}
        if judge not in matrix[fake]:
            matrix[fake][judge] = 0
        matrix[fake][judge] += 1
    return matrix


def _summary(*, seed_runs: list[dict], judged_records: list[dict], live_trace: dict, seeds: list[int]) -> dict:
    aggregate_grade_counts: dict[str, int] = {}
    for run in seed_runs:
        for grade, count in dict((run.get("summary", {}) or {}).get("grade_counts", {}) or {}).items():
            aggregate_grade_counts[str(grade)] = aggregate_grade_counts.get(str(grade), 0) + int(count)
    agreement_count = sum(1 for row in judged_records if bool(row.get("judge_agrees_with_fake_teacher", False)))
    agreement_rate = agreement_count / max(1, len(judged_records))
    matrix = _confusion_matrix(judged_records)
    aggregate_tick_span = sum(int((run.get("summary", {}) or {}).get("global_tick_end", 0) or 0) for run in seed_runs)
    wrong_attempts = sum(int((run.get("summary", {}) or {}).get("wrong_attempt_count", 0) or 0) for run in seed_runs)
    near_matches = sum(int((run.get("summary", {}) or {}).get("near_match_count", 0) or 0) for run in seed_runs)
    retry_rates = [_round4((run.get("summary", {}) or {}).get("retry_improvement_rate", 0.0)) for run in seed_runs]
    forbidden_count = sum(int(row.get("forbidden_action_output_count", 0) or 0) for row in judged_records)
    pass_conditions = {
        "seed_count_at_least_3": len(seed_runs) >= 3,
        "all_seed_runs_passed": all(bool((run.get("summary", {}) or {}).get("passed", False)) for run in seed_runs),
        "aggregate_tick_span_at_least_900": aggregate_tick_span >= 900,
        "aggregate_wrong_attempts_at_least_15": wrong_attempts >= 15,
        "aggregate_near_matches_at_least_12": near_matches >= 12,
        "all_retry_improvement_at_least_80pct": all(rate >= 0.80 for rate in retry_rates),
        "reference_agreement_at_least_95pct": agreement_rate >= 0.95,
        "judge_covers_exact_near_wrong": all(sum(matrix.get(label, {}).values()) > 0 for label in GRADE_ORDER),
        "posthoc_judge_has_no_action_fields": forbidden_count == 0,
        "llm_config_key_redacted": LLMTeacherConfig.from_env().public_trace().get("key_storage_policy") == "env_only_never_write_to_repo_or_artifacts",
        "live_llm_optional_not_required": str(live_trace.get("status", "")) in {"disabled", "skipped_unconfigured", "completed", "error", "no_samples"},
    }
    return {
        "schema_id": "p1l6_multiseed_judge_summary/v1",
        "passed": all(pass_conditions.values()),
        "seeds": seeds,
        "seed_count": len(seed_runs),
        "trial_count": len(judged_records),
        "aggregate_tick_span": aggregate_tick_span,
        "estimated_seconds": _round4(aggregate_tick_span * 0.1),
        "aggregate_grade_counts": aggregate_grade_counts,
        "aggregate_wrong_attempts": wrong_attempts,
        "aggregate_near_matches": near_matches,
        "retry_improvement_rates": retry_rates,
        "reference_agreement_count": agreement_count,
        "reference_agreement_rate": _round4(agreement_rate),
        "confusion_matrix_fake_vs_reference": matrix,
        "forbidden_action_output_count": forbidden_count,
        "live_llm_status": live_trace.get("status", "unknown"),
        "pass_conditions": pass_conditions,
    }


def _build_payload(*, seeds: list[int], target_episode_count: int, max_live_judge_samples: int, output_root: Path) -> dict:
    blocks = _curriculum_blocks()
    seed_runs = []
    judged_records: list[dict] = []
    for seed in seeds:
        seed_payload = run_p1l5_long_random_generalization(output_dir=output_root / f"seed_{seed}", seed=int(seed), target_episode_count=int(target_episode_count))
        records = _extract_trial_records(seed_payload, seed=int(seed))
        judged = _judge_all(records, blocks)
        judged_records.extend(judged)
        seed_runs.append(
            {
                "schema_id": "p1l6_seed_run_summary/v1",
                "seed": int(seed),
                "summary": dict(seed_payload.get("summary", {}) or {}),
                "output_paths": dict(seed_payload.get("output_paths", {}) or {}),
                "representative_cases": dict(seed_payload.get("representative_cases", {}) or {}),
                "bot_final_internal_sends_sample": list(seed_payload.get("bot_final_internal_sends", []) or [])[:12],
            }
        )
    live_trace = _maybe_live_llm_judge(judged_records, blocks, max_samples=max_live_judge_samples)
    summary = _summary(seed_runs=seed_runs, judged_records=judged_records, live_trace=live_trace, seeds=[int(seed) for seed in seeds])
    return {
        "schema_id": "p1l6_llm_judge_multiseed_stability/v1",
        "title": "APV2.1 P1-L-6 事后裁判一致性与多 seed 稳定性",
        "artifact_id": "p1l6_llm_judge_multiseed_stability",
        "philosophy": {
            "teacher_externality": "LLM/fake LLM remains outside AP core; post-output judging happens only after TextActionActuator commit",
            "posthoc_not_generation": "judge returns grade and feedback only, never action_biases, state_items, or text insertion parameters",
            "humanlike_tick_window": "1 tick ~= 0.1s; evidence is aggregated over multiple long episodes rather than a single reflex tick",
            "bounded_claim": "controlled curriculum multiseed generalization stability, not open-world strong language competence",
        },
        "plain_explanation": "这轮像让孩子连续做几套随机小测。AP 先自己写、停顿、回读、提交; 老师和裁判都只能在提交后批改。多 seed 通过说明它不是只在一个漂亮样本里成功。",
        "llm_teacher_config": LLMTeacherConfig.from_env().public_trace(),
        "live_llm_judge": live_trace,
        "curriculum_blocks": blocks,
        "seed_runs": seed_runs,
        "judged_commit_records": judged_records,
        "summary": summary,
    }


def run_p1l6_llm_judge_multiseed_stability(
    output_dir: str | Path | None = None,
    *,
    seeds: list[int] | tuple[int, ...] = DEFAULT_SEEDS,
    target_episode_count: int = 30,
    max_live_judge_samples: int = 6,
) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / "p1l6_llm_judge_multiseed_stability"
    output_root.mkdir(parents=True, exist_ok=True)
    seed_list = [int(seed) for seed in list(seeds)]
    payload = _build_payload(seeds=seed_list, target_episode_count=int(target_episode_count), max_live_judge_samples=int(max_live_judge_samples), output_root=output_root)
    json_path = output_root / "p1l6_llm_judge_multiseed_stability_latest.json"
    html_path = output_root / "APV21_P1L6_llm_judge_multiseed_stability.html"
    md_path = output_root / "APV21_P1L6_llm_judge_multiseed_stability.md"
    png_path = output_root / "APV21_P1L6_llm_judge_multiseed_stability_summary.png"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_markdown(payload), encoding="utf-8")
    html_path.write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, png_path)
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "html": str(html_path.resolve()),
        "markdown": str(md_path.resolve()),
        "summary_png": str(png_path.resolve()),
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 P1-L-6 事后裁判一致性与多 seed 稳定性",
        "",
        "- artifact_id: `p1l6_llm_judge_multiseed_stability`",
        f"- 通过: {summary.get('passed')}",
        f"- seeds: {', '.join(str(seed) for seed in summary.get('seeds', []))}",
        f"- trial: {summary.get('trial_count')}, tick: {summary.get('aggregate_tick_span')} ({summary.get('estimated_seconds')} 秒)",
        f"- grade counts: {summary.get('aggregate_grade_counts')}",
        f"- fake teacher vs reference judge 一致率: {summary.get('reference_agreement_rate')}",
        f"- live LLM judge: {summary.get('live_llm_status')}",
        "",
        "## 小白解释",
        str(payload.get("plain_explanation", "")),
        "",
        "## 每个 seed",
    ]
    for run in list(payload.get("seed_runs", []) or []):
        row = dict(run.get("summary", {}) or {})
        lines.append(
            f"- seed {run.get('seed')}: passed={row.get('passed')}, trial={row.get('trial_count')}, "
            f"tick={row.get('global_tick_end')}, grades={row.get('grade_counts')}, retry={row.get('retry_improvement_rate')}"
        )
    lines.extend(["", "## 事后裁判样例"])
    for record in list(payload.get("judged_commit_records", []) or [])[:36]:
        lines.append(
            f"- seed {record.get('seed')} {record.get('episode_id')} / {record.get('trial_kind')}: "
            f"`{record.get('committed_text')}` -> fake `{record.get('fake_teacher_grade')}`, "
            f"reference `{record.get('reference_grade')}` (目标 `{record.get('target_text')}`)"
        )
    lines.extend(["", "## 总体验收"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 边界"])
    lines.append("- 真实 LLM 裁判默认关闭; 默认 reference judge 证明的是裁判协议稳定性, 不是开放世界语义智能。")
    lines.append("- 裁判只在 AP 内部提交后批改, 不返回 action_biases/state_items/text params。")
    return "\n".join(lines) + "\n"


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    cards = "".join(
        f"<section class='card'><div class='label'>{_html_escape(label)}</div><div class='value'>{_html_escape(value)}</div><p>{_html_escape(note)}</p></section>"
        for label, value, note in [
            ("通过", summary.get("passed"), "总体验收"),
            ("seed", summary.get("seed_count"), "多随机种子"),
            ("tick", summary.get("aggregate_tick_span"), f"约 {summary.get('estimated_seconds')} 秒"),
            ("一致率", summary.get("reference_agreement_rate"), "fake teacher vs reference judge"),
        ]
    )
    seed_rows = "".join(
        f"<tr><td>{_html_escape(run.get('seed'))}</td><td>{_html_escape((run.get('summary', {}) or {}).get('passed'))}</td><td>{_html_escape((run.get('summary', {}) or {}).get('trial_count'))}</td><td>{_html_escape((run.get('summary', {}) or {}).get('global_tick_end'))}</td><td>{_html_escape((run.get('summary', {}) or {}).get('grade_counts'))}</td><td>{_html_escape((run.get('summary', {}) or {}).get('retry_improvement_rate'))}</td></tr>"
        for run in list(payload.get("seed_runs", []) or [])
    )
    judge_rows = "".join(
        f"<tr><td>{_html_escape(row.get('seed'))}</td><td>{_html_escape(row.get('episode_id'))}</td><td>{_html_escape(row.get('trial_kind'))}</td><td>{_html_escape(row.get('committed_text'))}</td><td>{_html_escape(row.get('target_text'))}</td><td>{_html_escape(row.get('fake_teacher_grade'))}</td><td>{_html_escape(row.get('reference_grade'))}</td></tr>"
        for row in list(payload.get("judged_commit_records", []) or [])[:90]
    )
    conditions = "".join(
        f"<li><code>{_html_escape(key)}</code><b>{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    matrix = json.dumps(summary.get("confusion_matrix_fake_vs_reference", {}), ensure_ascii=False, indent=2)
    live = dict(payload.get("live_llm_judge", {}) or {})
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>APV2.1 P1-L-6 多 seed 与事后裁判证据</title>
  <style>
    :root {{ color-scheme: light; --ink:#17212b; --muted:#60758a; --line:#d7e1ea; --bg:#f6f8fb; --accent:#265f73; --warn:#9b563a; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.62 "Microsoft YaHei","Segoe UI",Arial,sans-serif; }}
    header {{ background:#fff; border-bottom:1px solid var(--line); padding:34px 44px 22px; }}
    h1 {{ margin:0 0 10px; font-size:31px; letter-spacing:0; }}
    h2 {{ margin:0 0 12px; font-size:21px; }}
    p {{ color:var(--muted); }}
    main {{ max-width:1240px; margin:0 auto; padding:24px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; }}
    .card,.panel {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:16px; margin-bottom:16px; }}
    .label {{ color:var(--muted); font-size:13px; }}
    .value {{ font-size:24px; color:var(--accent); font-weight:700; word-break:break-word; }}
    .boundary {{ border-left:4px solid var(--warn); }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; margin:10px 0 18px; }}
    th,td {{ border-top:1px solid var(--line); padding:8px; vertical-align:top; text-align:left; }}
    th {{ background:#eef3f8; color:#405261; }}
    code,pre {{ background:#edf3f7; padding:2px 5px; border-radius:4px; white-space:pre-wrap; }}
    ul {{ line-height:1.8; }}
    li b {{ float:right; color:var(--accent); }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 P1-L-6 多 seed 与事后裁判证据</h1>
  <p>artifact: <code>p1l6_llm_judge_multiseed_stability</code>。AP 先连续写作并内部提交, 教师/裁判只在提交后评价。重点检查多个随机种子下是否稳定。</p>
</header>
<main>
  <section class="grid">{cards}</section>
  <section class="panel boundary"><h2>小白解释</h2><p>{_html_escape(payload.get('plain_explanation', ''))}</p><p>边界: 默认 reference judge 是协议审计, 真实 LLM 裁判为可选项; 二者都不参与 AP 写答案。</p></section>
  <section class="panel"><h2>每个 seed</h2><table><thead><tr><th>seed</th><th>通过</th><th>trial</th><th>tick</th><th>评价分布</th><th>retry</th></tr></thead><tbody>{seed_rows}</tbody></table></section>
  <section class="panel"><h2>fake teacher vs reference judge</h2><pre>{_html_escape(matrix)}</pre></section>
  <section class="panel"><h2>事后裁判样例</h2><table><thead><tr><th>seed</th><th>episode</th><th>trial</th><th>提交</th><th>目标</th><th>fake</th><th>reference</th></tr></thead><tbody>{judge_rows}</tbody></table></section>
  <section class="panel"><h2>真实 LLM 裁判状态</h2><p>status: <code>{_html_escape(live.get('status'))}</code>; sample_count: <code>{_html_escape(live.get('sample_count'))}</code>; key policy: <code>env only</code></p></section>
  <section class="panel"><h2>总体验收</h2><ul>{conditions}</ul></section>
</main>
</body>
</html>"""


def _summary_png(payload: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(31)
    body_font = _summary_font(21)
    small_font = _summary_font(17)
    metric_font = _summary_font(34)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 106), fill="#ffffff")
    draw.text((44, 26), "APV2.1 P1-L-6 多 seed 与事后裁判", font=title_font, fill="#17212b")
    draw.text((46, 70), f"seeds {summary.get('seeds')} / {summary.get('aggregate_tick_span')} tick / {summary.get('estimated_seconds')} 秒", font=small_font, fill="#60758a")
    metrics = [
        (str(summary.get("seed_count", 0)), "seed"),
        (str(summary.get("trial_count", 0)), "trial"),
        (str(summary.get("reference_agreement_rate", 0)), "裁判一致率"),
        (str(summary.get("aggregate_wrong_attempts", 0)), "错例惩罚"),
    ]
    x = 44
    for value, label in metrics:
        draw.rounded_rectangle((x, 136, x + 270, 236), radius=8, fill="#ffffff", outline="#d7e1ea")
        draw.text((x + 20, 154), value, font=metric_font, fill="#265f73")
        draw.text((x + 20, 202), label, font=body_font, fill="#60758a")
        x += 296
    y = 286
    for run in list(payload.get("seed_runs", []) or []):
        row = dict(run.get("summary", {}) or {})
        text = f"seed {run.get('seed')}: trial {row.get('trial_count')}, tick {row.get('global_tick_end')}, grades {row.get('grade_counts')}"
        for line in _wrap_text(draw, text, body_font, 1120):
            draw.text((72, y), line, font=body_font, fill="#17212b")
            y += 32
    y += 8
    for line in _wrap_text(draw, "结论: 多 seed 长程受控课程稳定, 事后裁判只批改 AP 已提交内容, 不代写答案。", small_font, 1120):
        draw.text((72, y), line, font=small_font, fill="#60758a")
        y += 26
    draw.rounded_rectangle((44, 612, 1236, 674), radius=8, fill="#ffffff", outline="#d7e1ea")
    draw.text((72, 632), f"passed={summary.get('passed')} | live_llm={summary.get('live_llm_status')} | key env-only", font=small_font, fill="#60758a")
    image.save(path)


if __name__ == "__main__":
    print(json.dumps(run_p1l6_llm_judge_multiseed_stability(), ensure_ascii=False, indent=2))
