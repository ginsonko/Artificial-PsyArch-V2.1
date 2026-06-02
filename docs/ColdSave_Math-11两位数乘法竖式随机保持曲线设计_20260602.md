# APV2.1 Math-11 两位数乘法竖式随机保持曲线设计

日期: 2026-06-02

## 目标

Math-10 证明 APV2.1 能在受控题流中把 Math-8/9 的积木组合成两位数乘法竖式。Math-11 要进一步验证:

1. 两位数乘法竖式不是只适配 Math-10 的固定题。
2. 随机新题流中仍能 teacher-off 组合完整竖式过程。
3. 随着练习，first-correct 提升。
4. 随着练习，revision 降低。
5. 错误仍能通过回读、局部重算、替换和奖惩闭环修正。

## 实验形态

- 加载 Math-10 v10 经验包。
- 生成 Math-11 v11 经验包。
- 固定随机 seed，保证可复现。
- 5 个 round。
- 每 round 8 道两位数乘法。
- 总计 40 道。
- 覆盖普通题、mixed carry、carry-heavy。
- 题目不直接复用 Math-10 的固定题。

## teacher-off 边界

每道随机题 prompt 只包含:

```text
两位数 x 两位数
```

必须保持:

```json
{"state_items": [], "action_biases": [], "feedback": {}}
```

不能输入:

- 最终乘积。
- 第一行部分积。
- 第二行部分积。
- 位值平移结果。
- 哪一步该做什么的教师提示。

## 过程

每题仍要展开完整竖式:

```text
perceive random two-digit multiplication prompt
recall vertical multiplication composition chain
derive cognitive feelings
write first partial row
write second partial row
shift second partial row
add partial rows with existing addition chain
reread draft
compose result
feedback
revision if wrong
```

## 稳定性曲线

Math-11 的核心不是最终全对，而是保持曲线:

- `first_half_first_correct_rate < second_half_first_correct_rate`
- `first_round_first_correct_rate < last_round_first_correct_rate`
- `first_round_revision_count > last_round_revision_count`
- 每一轮最终正确率保持 1.0

过程稳定度仍是软证据:

```text
soft_two_digit_vertical_multiplication_retention_weight_not_hard_rule
```

它只表示经验越来越熟，不是关闭错误或强行给答案。

## v11 经验包

输出:

```text
math_skill_experience_package/v11
```

策略:

```text
cumulative_skill_experience_two_digit_vertical_multiplication_retention_only
```

新增:

- `math11_random_vertical_multiplication_practice_events`
- `math11_partial_row_events`
- `math11_place_shift_events`
- `math11_partial_sum_events`
- `math11_local_recompute_events`
- `math11_revision_events`
- `math11_feedback_events`
- `math11_retention_round_summaries`
- `math11_process_stability_events`

## 验收标准

- 设计、自审、落地报告均冷保存。
- 加载 Math-10 v10 包，输出 Math-11 v11 包。
- 至少 40 道随机两位数乘法题。
- 至少 5 个 round。
- 至少 12 个 carry-heavy 或高工作记忆压力样本。
- 大多数题不是 Math-10 固定题。
- 所有 teacher-off prompt signal 为空。
- 所有最终结果正确。
- 至少 10 个先错后修事件。
- 至少 10 个局部重算事件。
- 所有题都有第一行部分积、第二行部分积、位值平移、部分积相加、回读、提交。
- 后半段 first-correct 高于前半段。
- 最后一轮 first-correct 高于第一轮。
- 最后一轮 revision 低于第一轮。
- v11 包无题目答案表、教师答案、答案参数、外部答案注入字段。
- 输出展示页、Markdown 报告、PNG 摘要图。

## 边界声明

Math-11 通过后，可以说:

- 两位数乘法竖式在受控随机题流中出现保持和稳定化趋势。

仍不能说:

- 任意多位乘法已稳定。
- 除法竖式已掌握。
- 应用题语言理解已掌握。
- 完整小学数学全部完成。

下一步建议 Math-12: 三位数乘两位数/多位乘法竖式扩展，或先做 Math-Public 小学数学白箱证据展示页。
