# ColdSave: LongRun-4 持久化冷/热加载一致性仪表盘自审修正

日期: 2026-05-31

## 1. 自审结论

LongRun-4 方案通过, 但必须做五个修正, 防止把持久化验收误写成真实部署完成或全量长跑完成。

## 2. 修正一: 未配置 PostgreSQL 不能判成认知失败

风险:

本机可能没有 `APV21_PG_DSN`、psycopg 或 pgvector。若直接判失败, 会把环境未配置误写成 AP 主链失败。

修正:

区分:

- `recording_contract_passed`: 轻量契约和 warm-load 复现必须通过。
- `real_postgres_ready`: 真实环境就绪才跑真实 smoke。
- `real_postgres_status`: 可为 `ready`, `skipped_not_configured`, `blocked_by_environment`。

## 3. 修正二: 不能全量读取历史进内存

风险:

为了测试简单, 可能直接把所有写入都读进 reader, 这会违背 AP 长期发展中弱设备友好的设计。

修正:

报告和测试必须检查 warm-load policy 包含:

```text
no_full_history_load
```

## 4. 修正三: 不能重放在线学习造成二次学习

风险:

如果 warm-load 旧 snapshot 时默认 replay online learning, 可能把旧经验重复学习, 扭曲 AP 的后天发展。

修正:

`replay_learning` 默认必须是 False, 并在测试中检查。

## 5. 修正四: action/feeling/feedback 仍是一等 SA

风险:

持久化测试可能只测 text cue/outcome, 忽略行动、感受、反馈。

修正:

测试 snapshot 必须包含:

- `action::avoid`
- `feeling::pressure`
- `action_feedback::avoid_success`

并检查它们在 `state_field_items` 中保留。

## 6. 修正五: 报告层不能写回认知

风险:

把 LongRun-3 结果读出来后, 可能诱惑把结论作为奖励/惩罚写回 AP。

修正:

LongRun-4 仍然固定:

```text
cognition_feedback = none
```

## 7. 最终验收文本要求

报告必须包含:

- `cognition_feedback = none`
- `no_full_history_load`
- `recording_contract_passed`
- `real_postgres_status`
- `C* virtual energy = 预测强烈度/把握, 不是发生次数`
- `小白解释`
- `哲学解释`
- `失败/边界区`
