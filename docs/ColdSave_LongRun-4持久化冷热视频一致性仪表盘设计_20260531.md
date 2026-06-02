# ColdSave: LongRun-4 持久化冷/热加载一致性仪表盘设计

日期: 2026-05-31

## 1. 目标

LongRun-4 的目标是把 LongRun-3 的分钟级长 episode 证据继续推进到“持久化与重启一致性”层面。

LongRun-3 证明了在连续场景中, AP 能表现出稳定不注意、异常抢占和安静恢复。LongRun-4 要回答另一个更工程化也更长期的问题:

```text
这些经验写入权威持久化层后
-> runtime 重启或新建 reader
-> 只 warm-load 有界热窗口
-> Bn/Cn 召回和后继预测是否还能复现
-> 长跑报告是否能保存为证据包并重新读取
```

## 2. AP 哲学边界

LongRun-4 仍然是证据/持久化验收层, 不是新认知模块。

必须保持:

- `1 tick ~= 0.1s`。
- 拟人行为按趋势窗口判断, 不是单 tick 反射。
- C* virtual energy 表示预测强烈度/把握, 不是发生次数。
- 所有 SA 仍是一等公民, 包括 action/feeling/emotion/feedback。
- `cognition_feedback = none`。
- 仪表盘不把报告结论写回 AP 认知。
- 持久化层是权威历史, runtime 只 warm-load 有界热窗口, 不要求弱设备把全库读进内存。

## 3. 为什么要做 LongRun-4

AP 如果要长期发展, 不能只在一次运行里看起来像人。它还要能:

1. 把认知经历写成可复原的白箱证据。
2. 重启后只加载必要热窗口, 而不是全量历史塞进内存。
3. 重新召回关键 Bn, 并沿着 successor 得到 Cn。
4. 记录真实 PostgreSQL 环境是否就绪, 没就绪也要清楚说明边界。
5. 把长跑产物本身保存为可审计 evidence bundle。

这对应人类长期记忆和短期工作记忆的区别: 人不会把一生所有经历都同时塞进工作记忆, 而是在需要时召回局部相关片段。

## 4. 小白解释

可以把 LongRun-4 解释成:

```text
前面证明 AP 当场能看、能想、能恢复。
这次要检查它的“记忆本”和“重启后再想起来”的能力。
它不需要把所有记忆都搬到脑子最前台, 只要能从硬盘/数据库里取回最近和相关的部分,
然后重新想起 cue -> context -> outcome 这样的经验链条。
```

## 5. 三层验收

### 5.1 Evidence bundle 持久化

把 LongRun-3 的正式报告产物读取为证据包, 记录:

- JSON/HTML/Markdown/SVG/PNG 是否存在。
- 文件大小与摘要 hash。
- 关键指标是否可重新读取。
- 是否包含小白解释、哲学解释、失败/边界区。

意义:

这证明“报告不是控制台临时结果”, 而是能被保存和审计的证据对象。

### 5.2 Recording persistence 冷/热加载复现

使用 `RecordingMemoryPersistence` 写入一组可控的 AP 经验:

```text
tick 0: cue + context
tick 1: outcome
tick 2: action/feeling/feedback 混合状态场
```

然后新建 MemoryStore reader, 从 persistence 只 warm-load 有界热窗口, 检查:

- loaded 数量正确。
- policy 明确 `no_full_history_load`。
- Bn 能召回 cue + context。
- Cn successor 能预测 outcome。
- action/feeling/feedback 仍作为 state_field_items 保存和加载。
- replay_learning 默认关闭, 避免重复学习旧经验。

意义:

这证明主认知场信息能跨 runtime 重建, 而不是只活在一次 Python 对象里。

### 5.3 PostgreSQL 环境健康

调用现有 `check_postgres_environment(connect=False)` 和脚本可导入性检查。

如果没有配置 `APV21_PG_DSN`, 不把它判成 AP 认知失败, 而是标记:

```text
real_postgres_status = skipped_not_configured
```

意义:

真实 PostgreSQL 是最终权威后端, 但本地环境未配置时, LongRun-4 仍可用 Recording adapter 验证契约和 warm-load 语义。

## 6. 输出产物

- `longrun4_persistence_replay_dashboard_latest.json`
- `APV21_LongRun4_persistence_replay_dashboard.html`
- `APV21_LongRun4_persistence_replay_dashboard.md`
- `longrun4_persistence_layers.svg`
- `APV21_LongRun4_summary.png`

## 7. 验收标准

LongRun-4 通过需要:

1. LongRun-3 evidence bundle 可读取。
2. LongRun-3 bundle 中 `passed = true`。
3. bundle 文件都存在且大小合理。
4. Recording persistence 写入不少于 3 个 snapshot。
5. warm-load 只加载有界窗口, policy 包含 `no_full_history_load`。
6. warm-loaded reader 能召回 cue/context Bn。
7. warm-loaded reader 能沿 successor 预测 outcome。
8. state_field_items 中包含 action/feeling/feedback 一等 SA。
9. replay_learning 默认为 False。
10. PostgreSQL 环境健康报告可生成, 即使没有 DSN 也给出清晰边界。
11. 报告包含小白解释、哲学解释、失败/边界区。
12. HTML/Markdown/SVG/PNG/JSON 全部生成且无乱码。

## 8. 非目标

本轮不做:

- 强制要求本机真实 PostgreSQL 已配置。
- 小时级/天级真实连续生命体长跑。
- 修改 AP 主认知链。
- 把全部历史加载进内存。
- 真实 OS/鼠标键盘外部执行。

LongRun-4 的重点是“长期证据和持久化语义可复查”, 不是扩大系统权力。
