# APV2.1 LongRun-4 持久化冷/热加载一致性仪表盘

## 一句话结论

LongRun-4 检查 APV2.1 的长跑证据是否能保存为 evidence bundle, 以及认知经验写入持久化契约后, 新 runtime 是否能只 warm-load 有界热窗口并复现 Bn/Cn。

这不是小时级/天级真实连续生命体长跑, 也不是强制真实 PostgreSQL 已部署完成。它是持久化语义和冷/热加载一致性的证据仪表盘。

## 小白解释

前面证明 AP 当场能看、能想、能恢复。LongRun-4 检查的是“记忆本”: 经验保存后, 新开的 AP 能不能只翻最近和相关的一小段, 就重新想起 cue/context 后面会接 outcome。

## 哲学解释

AP 的长期发展不能依赖把全部历史塞进工作记忆。权威历史应在数据库/持久化层, runtime 只加载有界热窗口。这样既保护弱设备, 也更接近人类“需要时局部回忆”的方式。

C* virtual energy = 预测强烈度/把握, 不是发生次数。所有 SA 仍是一等公民, 本轮 action/feeling/feedback 都进入 state_field_items 验收。

## 只读边界

`cognition_feedback = none`

## 分层图

![LongRun-4 分层图](longrun4_persistence_layers.svg)

## 关键指标

```json
{
  "bundle_passed": true,
  "recording_contract_passed": true,
  "warm_loaded": 3,
  "warm_policy": "bounded_hot_window_loaded_from_authoritative_persistence;no_full_history_load",
  "bn_top_source_text": "persist cue context",
  "predicted_labels": [
    "text::persist_outcome",
    "text::persist_outcome"
  ],
  "real_postgres_status": "skipped_not_configured"
}
```

## 失败/边界区

- 本轮持久化契约与证据包一致性均通过; 真实 PostgreSQL 若未配置则记录为环境边界, 不等同于 AP 认知失败。

真实 PostgreSQL 状态: `skipped_not_configured`。

## 不证明什么

- 不证明真实 PostgreSQL 在所有机器上都已配置。
- 不证明小时级/天级真实连续生命体长跑已经完成。
- 不证明真实外部 OS 行动执行已经接通。
- 不证明需要把全量历史加载进内存。
