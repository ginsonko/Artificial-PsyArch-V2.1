# APV2.1 Math-10 两位数乘法竖式 teacher-off 组合实验设计

日期: 2026-06-02

## 目标

Math-10 的目标是在 Math-8 的加法列链和 Math-9 的乘法前置积木基础上，验证 APV2.1 能否在 teacher-off 下组合出完整两位数乘法竖式过程。

这一步要证明的不是“调用一个乘法函数得到结果”，而是:

1. 读入两位数乘法题。
2. 召回乘法竖式组合链。
3. 对个位乘数生成第一行部分积。
4. 对十位乘数生成第二行部分积。
5. 对第二行部分积进行位值平移。
6. 复用已有加法列链把两行部分积相加。
7. 回读完整草稿。
8. 如果出现手滑，能够惩罚、慢验证、重算局部链并替换。
9. 修订后获得奖励并写入 v10 经验包。

## 输入与教师边界

teacher-off 测试阶段只给题目:

```text
23 x 14
```

必须记录:

```json
{"state_items": [], "action_biases": [], "feedback": {}}
```

不能在 prompt 阶段注入:

- 乘积答案。
- 部分积答案。
- 行动序列强制提示。
- 哪一列该写什么。

训练/经验包中可以已有:

- Math-8 加法列链。
- Math-9 乘法表快召回。
- Math-9 重复加法慢验证。
- Math-9 部分积、位值平移、部分积相加。

这些都是后天经验材料，不是当前题答案参数。

## 过程 trace

每题需要多 tick 过程:

```text
perceive_two_digit_multiplication_prompt
recall_vertical_multiplication_composition_chain
derive_cognitive_feelings
align_vertical_multiplication_layout
write_first_partial_row
  move focus ones
  recall fact digit x ones_multiplier
  write partial digit
  propagate multiplication carry
write_second_partial_row
  move focus ones
  recall fact digit x tens_multiplier
  write partial digit
  propagate multiplication carry
shift_second_partial_row
add_partial_rows_with_existing_column_chain
reread_vertical_multiplication_draft
compose_vertical_multiplication_result
feedback
revision if wrong
```

## 错误与修订

为了验证拟人修错，不应全程完美。可允许以下手滑:

- 漏写第二行末尾 0。
- 忘记某个乘法 carry。
- 部分积相加时漏进位。
- 把邻近乘法事实召回错。

修订必须通过已有积木:

- 回读草稿。
- 重复加法或乘法事实慢验证。
- 重算受影响部分积行。
- 复用加法列链重算部分积相加。
- 替换对应行或结果。

## v10 经验包

输出:

```text
math_skill_experience_package/v10
```

策略:

```text
cumulative_skill_experience_two_digit_vertical_multiplication_only
```

新增:

- `math10_vertical_multiplication_practice_events`
- `math10_partial_row_events`
- `math10_place_shift_events`
- `math10_partial_sum_events`
- `math10_reread_revision_events`
- `math10_feedback_events`
- `math10_retention_round_summaries`

保留:

- Math-0 到 Math-9 的所有累计经验。

## 验收标准

- 设计、自审、落地报告均冷保存。
- 加载 Math-9 v9 包，输出 Math-10 v10 包。
- 至少 24 道两位数乘法 teacher-off 题。
- 至少 4 个 round。
- 所有题均有第一行部分积、第二行部分积、位值平移、部分积相加。
- 至少 8 个先错后修事件。
- 至少 8 个慢验证或局部重算事件。
- 所有最终结果正确。
- 后半段 first-correct 高于前半段。
- 最后一轮 first-correct 高于第一轮。
- 最后一轮 revision 低于第一轮。
- teacher-off prompt signal 全为空。
- v10 包不含题库答案表、教师答案、答案参数、外部答案注入。
- 生成展示页、Markdown 报告、PNG 摘要图。

## 边界声明

Math-10 通过后可以说明:

- APV2.1 在受控两位数乘法竖式中，已经能组合 Math-8/9 的积木形成完整过程。

仍不能说明:

- 任意多位乘法都稳定。
- 除法竖式已掌握。
- 应用题语言理解已掌握。
- 完整小学数学全部完成。

下一步建议 Math-11: 两位数乘法竖式随机保持曲线与 teacher-off 长题流。
