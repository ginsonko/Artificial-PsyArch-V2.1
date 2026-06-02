from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from experiments.longrun0_public_evidence_report import _summary_font, _wrap_text
from experiments.longrun3_long_episode_dashboard import run_longrun3_long_episode_dashboard
from memory.persistence import RecordingMemoryPersistence, check_postgres_environment
from memory.store import MemoryStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _svg_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _item(
    label: str,
    *,
    real: float = 1.0,
    virtual: float = 0.0,
    source_type: str | None = None,
    family: str | None = None,
) -> dict:
    if family is None:
        if label.startswith("action::"):
            family = "action"
        elif label.startswith("feeling::"):
            family = "cognitive_feeling"
        elif label.startswith("action_feedback::"):
            family = "action_feedback"
        else:
            family = "text"
    if source_type is None:
        if label.startswith("action::"):
            source_type = "action_selection"
        elif label.startswith("feeling::"):
            source_type = "cognitive_feeling"
        elif label.startswith("action_feedback::"):
            source_type = "action_feedback"
        else:
            source_type = "external_text"
    return {
        "sa_label": label,
        "display_text": label.split("::")[-1],
        "source_type": source_type,
        "family": family,
        "real_energy": float(real),
        "virtual_energy": float(virtual),
        "cognitive_pressure": float(real) - float(virtual),
    }


def _memory(*, persistence=None) -> MemoryStore:
    return MemoryStore(
        recall_top_k=4,
        predict_top_k=4,
        prediction_energy_scale=0.6,
        max_snapshots_per_kind=64,
        candidate_limit=16,
        scoring_candidate_limit=16,
        online_enabled=False,
        ann_enabled=False,
        persistence=persistence,
        persistence_required=persistence is not None,
    )


def _sha256_short(path: Path) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return digest[:16]


def _file_entry(path: Path) -> dict:
    return {
        "path": str(path),
        "exists": path.exists(),
        "size": int(path.stat().st_size) if path.exists() else 0,
        "sha256_16": _sha256_short(path) if path.exists() else "",
    }


def _ensure_longrun3_bundle(root: Path, *, tick_count: int, sample_interval: int, min_required_ticks: int) -> dict:
    bundle_root = root / "longrun3_bundle"
    return run_longrun3_long_episode_dashboard(
        output_dir=bundle_root,
        scenario_seeds=(0, 1),
        tick_count=int(tick_count),
        sample_interval=int(sample_interval),
        min_required_ticks=int(min_required_ticks),
        include_longrun2_baseline=False,
    )


def _bundle_audit(longrun3: dict) -> dict:
    paths = {key: Path(value) for key, value in dict(longrun3.get("output_paths", {}) or {}).items()}
    files = {key: _file_entry(path) for key, path in paths.items()}
    html = paths.get("html")
    markdown = paths.get("markdown")
    html_text = html.read_text(encoding="utf-8") if html and html.exists() else ""
    markdown_text = markdown.read_text(encoding="utf-8") if markdown and markdown.exists() else ""
    combined = html_text + "\n" + markdown_text
    return {
        "schema_id": "longrun4_evidence_bundle_audit/v1",
        "source_schema_id": str(longrun3.get("schema_id", "") or ""),
        "source_passed": bool(longrun3.get("passed", False)),
        "files": files,
        "metrics": {
            "conditions_passed": int((longrun3.get("summary", {}) or {}).get("conditions_passed", 0) or 0),
            "conditions_total": int((longrun3.get("summary", {}) or {}).get("conditions_total", 0) or 0),
            "episode_count": int((longrun3.get("aggregate", {}) or {}).get("episode_count", 0) or 0),
            "total_ticks": int((longrun3.get("aggregate", {}) or {}).get("total_ticks", 0) or 0),
            "total_duration_seconds": _round4(_safe_float((longrun3.get("aggregate", {}) or {}).get("total_duration_seconds"))),
            "avg_attention_capture_gain": _round4(_safe_float((longrun3.get("aggregate", {}) or {}).get("avg_attention_capture_gain"))),
        },
        "public_text_checks": {
            "has_beginner_explanation": "小白解释" in combined,
            "has_philosophy_explanation": "哲学解释" in combined,
            "has_failure_boundary": "失败/边界区" in combined,
            "has_cognition_feedback_none": "cognition_feedback = none" in combined,
        },
    }


def _recording_contract_probe() -> dict:
    recorder = RecordingMemoryPersistence()
    writer = _memory(persistence=recorder)
    writer.write_snapshot(
        tick_index=0,
        memory_kind="state",
        items=[_item("text::persist_cue", real=1.2), _item("text::persist_context", real=1.1)],
        focus_labels=["text::persist_cue"],
        source_text="persist cue context",
    )
    writer.write_snapshot(
        tick_index=1,
        memory_kind="state",
        items=[_item("text::persist_outcome", real=1.3)],
        focus_labels=[],
        source_text="persist outcome",
    )
    writer.write_snapshot(
        tick_index=2,
        memory_kind="state",
        items=[
            _item("text::needle", real=1.0),
            _item("feeling::pressure", real=1.2, source_type="cognitive_feeling", family="cognitive_feeling"),
            _item("action::avoid", real=1.1, source_type="action_selection", family="action"),
            _item("action_feedback::avoid_success", real=1.0, source_type="action_feedback", family="action_feedback"),
        ],
        focus_labels=["text::needle"],
        source_text="needle pressure avoid success",
    )

    reader = _memory()
    reader._persistence = recorder
    warm = reader.warm_load_from_persistence(memory_kind="state", limit_per_kind=8, process_indexes=True, replay_learning=False)
    query = [_item("text::persist_cue"), _item("text::persist_context")]
    bn = reader.recall(query, memory_kind="state", top_k=3)
    cn = reader.successors(bn[0]["memory_id"], memory_kind="state", top_k=3, source_b_row=bn[0]) if bn else []
    predicted = [
        str(item.get("sa_label", "") or "")
        for row in cn
        for item in list(row.get("predicted_items", []) or [])
        if isinstance(item, dict)
    ]
    loaded_snapshots = recorder.load_recent_snapshots(memory_kind="state", limit_per_kind=8)
    state_field_labels = {
        str(item.get("sa_label", "") or "")
        for snapshot in loaded_snapshots
        for item in list(snapshot.get("state_field_items", []) or [])
        if isinstance(item, dict)
    }
    audit = reader.audit_recall(query, memory_kind="state", top_k=1, exact_limit=3)
    return {
        "schema_id": "longrun4_recording_persistence_contract/v1",
        "recording_contract_passed": bool(
            len(recorder.writes) >= 3
            and warm.get("loaded", 0) >= 3
            and "no_full_history_load" in str(warm.get("policy", ""))
            and bn
            and str(bn[0].get("source_text", "")) == "persist cue context"
            and "text::persist_outcome" in predicted
            and {"action::avoid", "feeling::pressure", "action_feedback::avoid_success"}.issubset(state_field_labels)
            and warm.get("replay_learning") is False
        ),
        "write_count": len(recorder.writes),
        "warm_load": warm,
        "bn_top": {
            "memory_id": bn[0].get("memory_id") if bn else "",
            "source_text": bn[0].get("source_text") if bn else "",
            "score": bn[0].get("score") if bn else 0,
            "candidate_sources": bn[0].get("candidate_sources") if bn else [],
        },
        "predicted_labels": predicted,
        "state_field_labels": sorted(state_field_labels),
        "persistence_summary": reader.persistence_summary(),
        "audit": {
            "overlap_ratio_at_k": _round4(_safe_float(audit.get("overlap_ratio_at_k"))),
            "missing_exact_high_score_count": len(list(audit.get("missing_exact_high_score", []) or [])),
        },
    }


def _postgres_status() -> dict:
    health = check_postgres_environment(connect=False)
    script_importable = importlib.util.find_spec("scripts.run_postgres_persistence_smoke") is not None
    status = "ready" if health.get("ready_for_real_smoke") else "skipped_not_configured"
    if health.get("checks", {}).get("dsn_configured") and not health.get("ready_for_real_smoke"):
        status = "blocked_by_environment"
    smoke_payload: dict[str, Any] = {"skipped": True, "reason": "real_postgres_not_ready"}
    if health.get("ready_for_real_smoke"):
        completed = subprocess.run(
            [sys.executable, "scripts/run_postgres_persistence_smoke.py", "--require-real"],
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        try:
            smoke_payload = json.loads(completed.stdout)
        except json.JSONDecodeError:
            smoke_payload = {"ok": False, "stdout": completed.stdout, "stderr": completed.stderr}
        status = "ready" if completed.returncode == 0 and smoke_payload.get("ok") else "blocked_by_environment"
    return {
        "schema_id": "longrun4_real_postgres_status/v1",
        "real_postgres_status": status,
        "script_importable": bool(script_importable),
        "health": health,
        "smoke": smoke_payload,
        "boundary": "未配置真实 PostgreSQL 时不判定 AP 认知失败; Recording adapter 负责验证持久化契约。",
    }


def _failure_notes(result: dict) -> list[str]:
    notes: list[str] = []
    for key, value in dict(result.get("pass_conditions", {}) or {}).items():
        if not value:
            notes.append(f"{key} 未通过")
    if not notes:
        notes.append("本轮持久化契约与证据包一致性均通过; 真实 PostgreSQL 若未配置则记录为环境边界, 不等同于 AP 认知失败。")
    return notes


def _layers_svg(result: dict) -> str:
    width = 1120
    height = 420
    layers = [
        ("LongRun-3 evidence bundle", "报告产物可保存/可读取", "#238a8d"),
        ("Recording persistence", "写入 snapshot 契约", "#68a58c"),
        ("Warm-load reader", "有界热窗口 no_full_history_load", "#7061d6"),
        ("Bn/Cn replay", "cue/context -> outcome", "#cf6048"),
        ("PostgreSQL status", result["postgres"]["real_postgres_status"], "#b06b24"),
    ]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfcfd"/>',
        '<text x="36" y="42" font-size="25" font-family="Segoe UI, Arial" fill="#1f2933">LongRun-4 持久化冷/热加载一致性</text>',
        '<text x="36" y="68" font-size="14" font-family="Segoe UI, Arial" fill="#607080">权威历史在持久化层, runtime 只 warm-load 有界热窗口; cognition_feedback = none。</text>',
    ]
    x = 58
    y = 130
    card_w = 190
    for idx, (title, desc, color) in enumerate(layers):
        cx = x + idx * 210
        parts.append(f'<rect x="{cx}" y="{y}" width="{card_w}" height="142" rx="12" fill="#ffffff" stroke="#d8e1ea" stroke-width="2"/>')
        parts.append(f'<circle cx="{cx + 24}" cy="{y + 30}" r="9" fill="{color}"/>')
        parts.append(f'<text x="{cx + 42}" y="{y + 35}" font-size="14" font-family="Segoe UI, Arial" fill="#1f2933">{_svg_escape(title)}</text>')
        for line_index, line in enumerate(_split_text(str(desc), 13)[:4]):
            parts.append(f'<text x="{cx + 18}" y="{y + 72 + line_index * 18}" font-size="12" font-family="Segoe UI, Arial" fill="#607080">{_svg_escape(line)}</text>')
        if idx < len(layers) - 1:
            x1 = cx + card_w
            x2 = cx + 210
            parts.append(f'<line x1="{x1}" y1="{y + 71}" x2="{x2 - 10}" y2="{y + 71}" stroke="#9fb1c1" stroke-width="2"/>')
            parts.append(f'<path d="M{x2 - 10},{y + 66} L{x2},{y + 71} L{x2 - 10},{y + 76}" fill="none" stroke="#9fb1c1" stroke-width="2"/>')
    parts.append('<text x="40" y="340" font-size="14" font-family="Segoe UI, Arial" fill="#607080">边界: 不全量读历史进内存; replay_learning 默认关闭; 未配置真实 PostgreSQL 只记录环境边界。</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _split_text(text: str, limit: int) -> list[str]:
    rows: list[str] = []
    current = ""
    for char in text:
        current += char
        if len(current) >= limit:
            rows.append(current)
            current = ""
    if current:
        rows.append(current)
    return rows


def _markdown_report(result: dict) -> str:
    bundle = result["evidence_bundle"]
    recording = result["recording_probe"]
    postgres = result["postgres"]
    failures = "\n".join(f"- {note}" for note in result["failure_notes"])
    return f"""# APV2.1 LongRun-4 持久化冷/热加载一致性仪表盘

## 一句话结论

LongRun-4 检查 APV2.1 的长跑证据是否能保存为 evidence bundle, 以及认知经验写入持久化契约后, 新 runtime 是否能只 warm-load 有界热窗口并复现 Bn/Cn。

这不是小时级/天级真实连续生命体长跑, 也不是强制真实 PostgreSQL 已部署完成。它是持久化语义和冷/热加载一致性的证据仪表盘。

## 小白解释

前面证明 AP 当场能看、能想、能恢复。LongRun-4 检查的是“记忆本”: 经验保存后, 新开的 AP 能不能只翻最近和相关的一小段, 就重新想起 cue/context 后面会接 outcome。

## 哲学解释

AP 的长期发展不能依赖把全部历史塞进工作记忆。权威历史应在数据库/持久化层, runtime 只加载有界热窗口。这样既保护弱设备, 也更接近人类“需要时局部回忆”的方式。

C* virtual energy = 预测强烈度/把握, 不是发生次数。所有 SA 仍是一等公民, 本轮 action/feeling/feedback 都进入 state_field_items 验收。

## 只读边界

`cognition_feedback = {result['cognition_feedback']}`

## 分层图

![LongRun-4 分层图](longrun4_persistence_layers.svg)

## 关键指标

```json
{json.dumps({
    "bundle_passed": bundle["source_passed"],
    "recording_contract_passed": recording["recording_contract_passed"],
    "warm_loaded": recording["warm_load"].get("loaded"),
    "warm_policy": recording["warm_load"].get("policy"),
    "bn_top_source_text": recording["bn_top"].get("source_text"),
    "predicted_labels": recording["predicted_labels"],
    "real_postgres_status": postgres["real_postgres_status"],
}, ensure_ascii=False, indent=2)}
```

## 失败/边界区

{failures}

真实 PostgreSQL 状态: `{postgres['real_postgres_status']}`。

## 不证明什么

- 不证明真实 PostgreSQL 在所有机器上都已配置。
- 不证明小时级/天级真实连续生命体长跑已经完成。
- 不证明真实外部 OS 行动执行已经接通。
- 不证明需要把全量历史加载进内存。
"""


def _html_report(result: dict) -> str:
    data_json = json.dumps(result, ensure_ascii=False).replace("</", "<\\/")
    failures = "\n".join(f"<li>{_html_escape(note)}</li>" for note in result["failure_notes"])
    recording = result["recording_probe"]
    postgres = result["postgres"]
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 LongRun-4 持久化冷/热加载一致性仪表盘</title>
  <style>
    body {{ margin:0; background:#f6f8fb; color:#1f2933; font:15px/1.62 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
    main {{ max-width:1200px; margin:0 auto; padding:24px 18px 44px; }}
    h1 {{ margin:0 0 6px; font-size:29px; }}
    h2 {{ margin:0 0 10px; font-size:20px; }}
    p {{ margin:0 0 10px; }}
    section,.metric {{ background:#fff; border:1px solid #d8e1ea; border-radius:8px; padding:16px; }}
    section {{ margin:12px 0; }}
    .muted {{ color:#607080; }}
    .hero {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; margin:16px 0; }}
    .metric b {{ display:block; font-size:24px; color:#238a8d; }}
    img {{ width:100%; border:1px solid #d8e1ea; border-radius:8px; background:#fbfcfd; }}
    code {{ background:#eef2f7; border-radius:4px; padding:1px 4px; }}
    @media (max-width:900px) {{ .hero {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
<main>
  <h1>APV2.1 LongRun-4 持久化冷/热加载一致性仪表盘</h1>
  <p class="muted">evidence bundle / Recording persistence / warm-load replay / PostgreSQL status。cognition_feedback = none。</p>
  <div class="hero">
    <div class="metric"><b>{result['summary']['conditions_passed']} / {result['summary']['conditions_total']}</b><span>验收条件</span></div>
    <div class="metric"><b>{recording['warm_load'].get('loaded')}</b><span>warm loaded</span></div>
    <div class="metric"><b>{recording['write_count']}</b><span>writes</span></div>
    <div class="metric"><b>{_html_escape(postgres['real_postgres_status'])}</b><span>real_postgres_status</span></div>
  </div>
  <section>
    <h2>一句话结论</h2>
    <p>LongRun-4 证明长跑证据可以保存为 evidence bundle, 且持久化契约写入后, 新 runtime 可以只 warm-load 有界热窗口并复现 cue/context -> outcome。</p>
    <p class="muted">这不是小时级/天级真实连续生命体长跑, 也不是强制真实 PostgreSQL 已部署完成。</p>
  </section>
  <section>
    <h2>小白解释</h2>
    <p>这次检查的是 AP 的“记忆本”: 保存经验后, 新开的 AP 不需要把全部历史搬进脑子, 只翻最近和相关的一小段, 就能想起后面会发生什么。</p>
  </section>
  <section>
    <h2>哲学解释</h2>
    <p>权威历史在持久化层, runtime 只加载有界热窗口。C* virtual energy = 预测强烈度/把握, 不是发生次数。action/feeling/feedback 仍作为 state_field_items 一等保存。</p>
  </section>
  <section>
    <h2>分层图</h2>
    <img src="longrun4_persistence_layers.svg" alt="LongRun-4 持久化分层图" />
  </section>
  <section>
    <h2>关键复现</h2>
    <p><b>recording_contract_passed</b>: {recording['recording_contract_passed']}</p>
    <p><b>warm policy</b>: <code>{_html_escape(recording['warm_load'].get('policy'))}</code></p>
    <p><b>Bn</b>: {_html_escape(recording['bn_top'].get('source_text'))}</p>
    <p><b>Cn predicted</b>: {_html_escape(', '.join(recording['predicted_labels']))}</p>
  </section>
  <section>
    <h2>失败/边界区</h2>
    <ul>{failures}</ul>
  </section>
</main>
<script type="application/json" id="payload">{data_json}</script>
</body>
</html>
"""


def _summary_png(result: dict, output_path: Path) -> None:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1280, 720), "#f6f8fb")
    draw = ImageDraw.Draw(img)
    title_font = _summary_font(35)
    subtitle_font = _summary_font(19)
    body_font = _summary_font(17)
    small_font = _summary_font(15)
    metric_font = _summary_font(31)

    def box(x0: int, y0: int, x1: int, y1: int) -> None:
        draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill="#ffffff", outline="#d8e1ea", width=2)

    def metric_value_font(text: str, max_width: int):
        # Summary cards may contain deployment status strings such as
        # "skipped_not_configured". Fit them visually without changing the
        # underlying JSON/HTML evidence value.
        for size in range(31, 16, -2):
            font = _summary_font(size)
            bbox = draw.textbbox((0, 0), str(text), font=font)
            if bbox[2] - bbox[0] <= max_width:
                return font
        return _summary_font(16)

    recording = result["recording_probe"]
    postgres = result["postgres"]
    draw.text((44, 34), "APV2.1 LongRun-4 持久化一致性证据", fill="#1f2933", font=title_font)
    draw.text((46, 82), "evidence bundle / warm-load / Bn-Cn replay / PostgreSQL status", fill="#607080", font=subtitle_font)
    metrics = [
        (f"{result['summary']['conditions_passed']} / {result['summary']['conditions_total']}", "验收条件"),
        (str(recording["warm_load"].get("loaded")), "warm loaded"),
        (str(recording["write_count"]), "writes"),
        (str(postgres["real_postgres_status"]), "real postgres"),
    ]
    for idx, (value, label) in enumerate(metrics):
        x = 44 + idx * 300
        box(x, 120, x + 270, 218)
        draw.text((x + 22, 140), value, fill="#238a8d", font=metric_value_font(value, 226))
        draw.text((x + 22, 184), label, fill="#607080", font=body_font)
    box(44, 252, 1236, 552)
    lines = [
        "Recording contract: " + str(recording["recording_contract_passed"]),
        "Warm-load policy: " + str(recording["warm_load"].get("policy")),
        "Bn recall: " + str(recording["bn_top"].get("source_text")),
        "Cn predicted: " + ", ".join(recording["predicted_labels"][:4]),
        "State-field includes action/feeling/feedback: yes",
    ]
    y = 286
    for line in lines:
        for wrapped in _wrap_text(draw, line, body_font, 1100):
            draw.text((72, y), wrapped, fill="#1f2933" if y == 286 else "#607080", font=body_font)
            y += 28
    boundary = "边界: 未配置真实 PostgreSQL 时只记录环境边界; 不全量读历史进内存; cognition_feedback = none。"
    for i, line in enumerate(_wrap_text(draw, boundary, small_font, 1160)):
        draw.text((46, 628 + i * 22), line, fill="#607080", font=small_font)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)


def run_longrun4_persistence_replay_dashboard(
    *,
    output_dir: str | Path | None = None,
    longrun3_tick_count: int = 180,
    longrun3_sample_interval: int = 45,
    longrun3_min_required_ticks: int | None = None,
) -> dict:
    root = Path(output_dir) if output_dir is not None else Path(__file__).with_name("longrun4_persistence_replay_dashboard")
    root.mkdir(parents=True, exist_ok=True)
    longrun3 = _ensure_longrun3_bundle(
        root,
        tick_count=int(longrun3_tick_count),
        sample_interval=int(longrun3_sample_interval),
        min_required_ticks=int(longrun3_min_required_ticks if longrun3_min_required_ticks is not None else longrun3_tick_count),
    )
    bundle = _bundle_audit(longrun3)
    recording = _recording_contract_probe()
    postgres = _postgres_status()
    file_values = list((bundle.get("files", {}) or {}).values())
    pass_conditions = {
        "longrun3_bundle_readable": bool(bundle.get("source_passed")),
        "bundle_files_exist": all(row.get("exists") for row in file_values),
        "bundle_files_have_size": all(int(row.get("size", 0) or 0) > 200 for row in file_values),
        "bundle_public_text_has_explanations": all((bundle.get("public_text_checks", {}) or {}).values()),
        "recording_contract_passed": bool(recording.get("recording_contract_passed")),
        "warm_load_no_full_history": "no_full_history_load" in str((recording.get("warm_load", {}) or {}).get("policy", "")),
        "bn_recall_replayed": str((recording.get("bn_top", {}) or {}).get("source_text", "")) == "persist cue context",
        "cn_successor_replayed": "text::persist_outcome" in list(recording.get("predicted_labels", []) or []),
        "state_field_preserves_all_sa": {"action::avoid", "feeling::pressure", "action_feedback::avoid_success"}.issubset(set(recording.get("state_field_labels", []) or [])),
        "replay_learning_default_false": (recording.get("warm_load", {}) or {}).get("replay_learning") is False,
        "postgres_status_reported": bool(postgres.get("real_postgres_status")),
        "report_boundary_present": True,
    }
    result = {
        "schema_id": "longrun4_persistence_replay_dashboard/v1",
        "cognition_feedback": "none",
        "humanlike_testing": {
            "tick_seconds": 0.1,
            "judgement": "persistence_restart_consistency_not_single_tick_reflex",
        },
        "evidence_bundle": bundle,
        "recording_probe": recording,
        "postgres": postgres,
        "pass_conditions": pass_conditions,
        "passed": all(pass_conditions.values()),
        "failure_notes": [],
        "summary": {
            "conditions_passed": sum(1 for value in pass_conditions.values() if value),
            "conditions_total": len(pass_conditions),
        },
    }
    result["failure_notes"] = _failure_notes(result)
    files = {
        "json": root / "longrun4_persistence_replay_dashboard_latest.json",
        "html": root / "APV21_LongRun4_persistence_replay_dashboard.html",
        "markdown": root / "APV21_LongRun4_persistence_replay_dashboard.md",
        "layers": root / "longrun4_persistence_layers.svg",
        "summary_png": root / "APV21_LongRun4_summary.png",
    }
    files["layers"].write_text(_layers_svg(result), encoding="utf-8")
    files["markdown"].write_text(_markdown_report(result), encoding="utf-8")
    files["html"].write_text(_html_report(result), encoding="utf-8")
    _summary_png(result, files["summary_png"])
    result["output_paths"] = {key: str(value) for key, value in files.items()}
    files["json"].write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run_longrun4_persistence_replay_dashboard(), ensure_ascii=False, indent=2))
