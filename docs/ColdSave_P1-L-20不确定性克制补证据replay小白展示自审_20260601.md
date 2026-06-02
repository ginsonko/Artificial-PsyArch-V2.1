# APV2.1 P1-L-20 自审: 不确定性克制与补证据 replay 小白展示

日期: 2026-06-01

## 审查结论

P1-L-20 可以落地, 但必须保持为只读 replay 展示。它不应该成为新的 planner、teacher 或状态池逻辑。

## 哲学一致性检查

- 全 SA 一等公民: P1-L-20 只展示 P1-L-19 trace 中已有的视觉、听觉、草稿、行动、感受、证据缺口等材料, 不额外排除行动/感受节点。
- 软偏置而非硬规则: P1-L-20 不新增 "遇到模糊就必须等待" 的规则, 只解释 P1-L-19 中 action drive 和 selected actions 的实际结果。
- teacher-off 边界: 展示必须保留 teacher_action_bias/state_items/feedback 都为 0 的证据。
- 开放世界取向: 页面要强调 "把握不足时补证据" 是开放世界能力, 而不是为了展示页制造的保守策略。
- 情绪面板边界: 犹豫、谨慎、安心等标签只能作为展示解释, 不能被写回 AP 认知或训练数据。

## 风险与处理

1. 风险: 小白页面过度拟人化, 让人误解为 AP 已经具备完整人类情绪。
   处理: 页面和报告明确写清 "情绪标签是对认知感受通道的展示解释"。

2. 风险: replay 重组数据时不小心改变源实验结论。
   处理: P1-L-20 只读 P1-L-19 JSON; 如果源 JSON 不存在, 才运行 P1-L-19 生成源 trace; 生成后不把 P1-L-20 内容回写源实验。

3. 风险: 视觉漂亮但证据不严谨。
   处理: 每个结论卡都引用具体 trace 字段, 包括 commit text、uncertainty action ticks、teacher-off counts、resolution_tick 和 commit_tick。

4. 风险: 中文编码再次出现问号或替换符。
   处理: 所有文本以 UTF-8 写入; 测试扫描 HTML/Markdown/JSON/报告中的 API key、replacement char 和坏编码标记。

## 最小落地范围

新增:

- `experiments/p1l20_uncertainty_restraint_replay_showcase.py`
- `scripts/run_p1l20_uncertainty_restraint_replay_showcase.py`
- `tests/test_p1l20_uncertainty_restraint_replay_showcase.py`
- `experiments/p1l20_uncertainty_restraint_replay_showcase/` 输出目录

不修改:

- `core/action/planner.py`
- `core/runtime/*`
- `education/*`
- P1-L-19 源实验逻辑

## 通过门槛

只有当 P1-L-20 自身测试通过, 且 P1-L-19 关键回归仍通过, 才能认为本轮完成。
