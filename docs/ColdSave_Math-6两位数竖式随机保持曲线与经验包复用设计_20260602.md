# APV2.1 Math-6 两位数竖式随机保持曲线与经验包复用设计

日期: 2026-06-02

## 目标

Math-6 的目标是在 Math-5 的 v5 经验包基础上，验证两位数竖式能力是否能在更长随机题流中保持、复用、犯错、回读、修订并逐渐稳定。

Math-5 证明的是固定样例里的过程链可行。Math-6 要进一步证明:

1. AP 不是只记住 12 道样例。
2. v5 经验包中的数字、位值、进位、借位、竖式布局、行动反馈链可以迁移到随机新题。
3. teacher-off 阶段不注入答案、不注入动作偏置。
4. 奖惩只在行动之后出现，并通过行动后果塑形下一轮表现。
5. 随着多轮练习，first-correct 应提升，revision 应减少，final-correct 应保持。

## 实验形态

本轮使用固定随机种子生成可复现实验:

- 4 个 round。
- 每 round 12 道随机两位数加减。
- 每 round 包含加法、减法、进位、借位、无进位、无借位。
- 总计至少 48 道题。
- 题目尽量避开 Math-5 固定样例，证明迁移而不是背样例。

每道题仍按多 tick 竖式过程展开:

```text
perceive random prompt
recall v5 vertical process package
derive cognitive feelings
align columns
draw horizontal line
move focus to ones
compute ones
write carry/borrow if needed
write ones digit
move focus to tens
compute tens with carry/borrow context
write tens digit
reread vertical draft
compose vertical result
feedback
revision if wrong
```

## 稳定性曲线

Math-6 不是用硬规则让后面必然不出错，而是用一个可审计的软解释:

- round 越靠后，累计 reward 越多，`process_stability` 越高。
- 进位/借位、工作记忆负荷、计算压力会增加 slip 倾向。
- 惩罚后的回读与重算会把错误改正。
- 同类成功经验会让后续 first-correct 更容易出现。

这对应 AP 哲学里的:

```text
行动反馈 -> 状态场 -> 后继偏置 -> 行动后果预测 -> 奖惩塑形 -> 下一轮更稳定
```

不是外部脚本，也不是题库答案表。

## v6 经验包

Math-6 输出:

```text
math_skill_experience_package/v6
```

策略:

```text
cumulative_skill_experience_vertical_random_retention_only
```

新增:

- `math6_random_practice_events`
- `math6_random_feedback_events`
- `math6_random_revision_events`
- `math6_retention_round_summaries`
- `math6_process_stability_events`

保留:

- Math-0 数字/数量/顺序积木。
- Math-1/2/3 单位数加减与随机保持经验。
- Math-4 进位/借位桥接经验。
- Math-5 竖式布局、列对齐、视焦点移动、行动链抽取经验。

## Teacher-off 边界

随机题阶段必须保持:

```json
{"state_items": [], "action_biases": [], "feedback": {}}
```

评估器可以在行动之后给 reward/punishment，但不能在行动之前给答案、参数或动作偏置。

## 哲学护栏

- 通用为主: 随机题只测试通用竖式过程复用，不写题目答案规则。
- all-SA: 行动、行动反馈、认知感受、奖惩、文本草稿、进位/借位都是状态场材料。
- soft bias: 稳定性提升来自累计反馈，不是强制脚本。
- teacher-off: prompt 阶段教师完全关闭。
- parameterized action: 所有动作必须带参数。
- retention: 技能保持是经验包和近期反馈的软权重体现，不是永久硬编码。

## 验收标准

- 设计、自审、落地报告均冷保存。
- 加载 Math-5 v5 包，输出 Math-6 v6 包。
- 至少 48 道随机题、4 个 round。
- 至少 20 道加法、20 道减法。
- 至少 8 道进位、8 道借位。
- 随机题中大多数不是 Math-5 固定样例。
- 所有 teacher-off prompt signal 为空。
- 所有最终结果正确。
- 至少 8 道题先错后修。
- 后半段 first-correct rate 高于前半段。
- 最后一轮 first-correct rate 高于第一轮。
- 最后一轮 revision count 低于第一轮。
- 每道题都有 align/draw/focus/write/reread/compose。
- 错例有 punishment/reread/recompute/replace/reward。
- v6 包无题库答案表、无外部答案注入字段、无密钥和坏编码。

## 边界声明

Math-6 通过后，可以说明 APV2.1 的两位数竖式行动链在随机受控题流中具有保持和迁移雏形。

它仍不证明:

- 任意位数。
- 乘法竖式。
- 除法竖式。
- 开放世界数学完全稳定。

下一步建议是 Math-7: 多位数加减竖式，验证同一列处理链是否能自然扩展到更多列。
