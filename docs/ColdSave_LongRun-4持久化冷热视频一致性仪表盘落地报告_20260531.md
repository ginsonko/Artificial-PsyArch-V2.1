# ColdSave: LongRun-4 持久化冷/热加载一致性仪表盘落地报告

日期: 2026-05-31

## 1. 本轮完成

LongRun-4 已落地为 APV2.1 的“持久化冷/热加载一致性仪表盘”。它接在 LongRun-3 后面, 不继续扩外部行动能力, 而是检查长跑证据与认知经验能否被保存、重新读取、并在新 runtime 中复现核心 Bn/Cn。

本轮核心链路:

```text
LongRun-3 evidence bundle
+ RecordingMemoryPersistence 写入契约
+ MemoryStore warm-load 有界热窗口
+ Bn 召回 cue/context
+ Cn successor 预测 outcome
+ PostgreSQL 环境健康状态
-> LongRun-4 持久化一致性仪表盘
```

本轮保持 `cognition_feedback = none`: 报告只读取和验证证据, 不把报告结论写回 AP runtime、状态池、记忆、行动器或学习层。

## 2. 设计与自审冷保存

- `docs/ColdSave_LongRun-4持久化冷热视频一致性仪表盘设计_20260531.md`
- `docs/ColdSave_LongRun-4持久化冷热视频一致性仪表盘自审修正_20260531.md`

关键自审约束:

1. 未配置真实 PostgreSQL 不能判成 AP 认知失败。
2. warm-load 必须是有界热窗口, 不能全量读历史进内存。
3. warm-load 默认 `replay_learning = False`, 避免重复学习旧经验。
4. action/feeling/feedback 仍是一等 SA, 必须进入 `state_field_items` 验收。
5. 报告层固定 `cognition_feedback = none`。

## 3. 代码落地

新增:

- `experiments/longrun4_persistence_replay_dashboard.py`
- `scripts/run_longrun4_persistence_replay_dashboard.py`
- `tests/test_longrun4_persistence_replay_dashboard.py`

修改:

- `docs/APV2.1实验总表_20260530.md`
  - 增加 LongRun-4 仪表盘入口。

实现说明:

- Evidence bundle 审计会读取 LongRun-3 的 JSON/HTML/Markdown/SVG/PNG, 检查文件存在、大小、hash、关键解释文本和核心指标。
- Recording persistence probe 写入 3 个 snapshot:
  - `persist cue context`
  - `persist outcome`
  - `needle pressure avoid success`
- 新建 reader 后只执行 bounded warm-load, policy 必须包含 `no_full_history_load`。
- Bn 必须召回 `persist cue context`。
- Cn successor 必须预测 `text::persist_outcome`。
- `action::avoid`, `feeling::pressure`, `action_feedback::avoid_success` 必须保留在 `state_field_items`。
- PostgreSQL 真实环境未配置时记录 `skipped_not_configured`, 不作为 AP 认知失败。

## 4. 正式产物

默认正式产物:

- `experiments/longrun4_persistence_replay_dashboard/longrun4_persistence_replay_dashboard_latest.json`
- `experiments/longrun4_persistence_replay_dashboard/APV21_LongRun4_persistence_replay_dashboard.html`
- `experiments/longrun4_persistence_replay_dashboard/APV21_LongRun4_persistence_replay_dashboard.md`
- `experiments/longrun4_persistence_replay_dashboard/longrun4_persistence_layers.svg`
- `experiments/longrun4_persistence_replay_dashboard/APV21_LongRun4_summary.png`

子产物:

- `experiments/longrun4_persistence_replay_dashboard/longrun3_bundle/*`

## 5. 实际结果

正式脚本:

```text
python scripts\run_longrun4_persistence_replay_dashboard.py
```

结果:

```json
{
  "passed": true,
  "json_path": "experiments\\longrun4_persistence_replay_dashboard\\longrun4_persistence_replay_dashboard_latest.json",
  "html_path": "experiments\\longrun4_persistence_replay_dashboard\\APV21_LongRun4_persistence_replay_dashboard.html",
  "markdown_path": "experiments\\longrun4_persistence_replay_dashboard\\APV21_LongRun4_persistence_replay_dashboard.md",
  "summary_png_path": "experiments\\longrun4_persistence_replay_dashboard\\APV21_LongRun4_summary.png",
  "real_postgres_status": "skipped_not_configured"
}
```

正式默认 run 摘要:

```text
conditions: 12 / 12
LongRun-3 bundle conditions: 10 / 10
LongRun-3 bundle total_ticks: 480
LongRun-3 bundle duration_seconds: 48.0
LongRun-3 bundle avg_attention_capture_gain: 0.625
recording_contract_passed: True
warm_loaded: 3
warm_policy: bounded_hot_window_loaded_from_authoritative_persistence;no_full_history_load
replay_learning: False
Bn top: persist cue context
Cn predicted: text::persist_outcome
real_postgres_status: skipped_not_configured
```

产物大小:

```text
longrun4_persistence_replay_dashboard_latest.json: 6963 bytes
APV21_LongRun4_persistence_replay_dashboard.html: 8502 bytes
APV21_LongRun4_persistence_replay_dashboard.md: 2138 bytes
longrun4_persistence_layers.svg: 3614 bytes
APV21_LongRun4_summary.png: 63172 bytes
```

## 6. 哲学解释

LongRun-4 的意义是把 AP 的长期发展问题从“当场表现”推进到“记忆能否持续存在并被重建”。

1. 权威历史不应等同于工作记忆。AP 可以把长期历史放在 PostgreSQL/持久化层, runtime 只 warm-load 近期和相关的热窗口。
2. 不全量读内存是重要哲学和工程边界。人类不会把一生所有经历同时放到意识前台, AP 也不应该为了测试方便把全库塞进 runtime。
3. Bn/Cn 能复现说明经验链条不仅存在于一次运行中的 Python 对象, 也能通过持久化契约被新 reader 重建。
4. action/feeling/feedback 一等保存说明持久化层没有把 AP 退化成纯文本记忆库。行动、感受、反馈仍然是状态场的一部分。
5. `replay_learning = False` 防止旧经验在重启加载时被重复学习, 避免扭曲后天发展。

这和 AP 的“像人”目标一致: 人的长期记忆不是每一秒都全量展开, 而是在当前需要时局部回忆; 旧经验会影响现在, 但不会因为回忆一次就自动当成新发生一次。

## 7. 小白解释

如果给完全不了解 AP 的人看, 可以这样讲:

前面的 LongRun 证明 AP 当场能看、能被异常吸引、能回到刚才没想完的内容。LongRun-4 检查的是“这些经历能不能保存下来, 下次重新打开还能想起来”。

这就像一个人做完事写进记忆本。下次再遇到类似线索时, 不需要把整本日记从头到尾背一遍, 只要翻到最近和相关的几页, 就能想起“这个线索后面通常会发生什么”。

本轮结果说明:

- 证据报告可以被保存成可审计文件。
- 经验可以写入持久化契约。
- 新 runtime 可以只加载 3 条热窗口经验。
- 它能召回 `persist cue context`。
- 它能预测后继 `text::persist_outcome`。
- 行动、压力感受、行动反馈没有丢。

## 8. 验收

编译:

```text
python -m py_compile experiments\longrun4_persistence_replay_dashboard.py scripts\run_longrun4_persistence_replay_dashboard.py
```

结果:

```text
通过, 无编译错误。
```

LongRun-4 专项:

```text
python -m pytest tests\test_longrun4_persistence_replay_dashboard.py -q
```

结果:

```text
5 passed, 1 warning
```

相邻回归:

```text
python -m pytest tests\test_longrun4_persistence_replay_dashboard.py tests\test_longrun3_long_episode_dashboard.py tests\test_p1h_postgres_persistence_and_audit.py tests\test_p1h2_postgres_warm_load.py tests\test_p1h3_postgres_environment_health.py -q
```

结果:

```text
28 passed, 1 skipped, 1 warning
```

说明:

- `1 skipped` 是真实 PostgreSQL roundtrip 测试, 需要 `APV21_PG_DSN` 和 psycopg/pgvector 环境。
- 本轮 Recording 契约和 warm-load 复现已通过。
- warning 来自 legacy APV2 hearing sensor 使用 Python `audioop`, 与本轮逻辑无关。

编码检查:

```text
HTML/Markdown/SVG 均未发现问号串或常见中文 mojibake 乱码标记。
```

## 9. 当前边界

LongRun-4 仍然有明确边界:

1. 本机未配置真实 PostgreSQL, 所以真实 PostgreSQL 状态是 `skipped_not_configured`。
2. 本轮验证了持久化契约和 warm-load 复现, 不等于完成生产级数据库压测。
3. 本轮不是小时级/天级真实连续生命体长跑。
4. 本轮不涉及真实 OS/鼠标键盘外部执行。
5. 本轮没有把所有历史加载进内存, 这正是设计目标, 不是缺陷。

## 10. 下一步建议

下一步建议有两条路径:

1. 如果要继续增强硬证据, 做 LongRun-5: 配置真实 PostgreSQL 后, 运行真实 DB roundtrip + LongRun-3/4 长跑复测, 输出真实数据库版持久化证据。
2. 如果要偏展示传播, 做 Public-1: 把 LongRun-2/3/4 的关键图、replay 片段、小白解释整合成一个公开展示页面, 方便发动态、做视频、给朋友看。

我更建议先做 Public-1。现在证据已经连续堆起来了, 需要一个更漂亮、更直观的展示入口, 把“AP 到底证明了什么”讲清楚。
