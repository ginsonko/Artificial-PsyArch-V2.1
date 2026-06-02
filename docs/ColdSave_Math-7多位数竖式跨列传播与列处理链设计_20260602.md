# APV2.1 Math-7 多位数竖式跨列传播与列处理链设计

日期: 2026-06-02

## 目标

Math-7 的目标是在 Math-6 的 v6 随机保持经验包基础上，验证两位数竖式中已经形成的列处理链能否扩展到三位数、四位数。

本轮重点不是教 AP 新的“百位公式”或“千位公式”，而是验证同一个过程是否可以参数化迁移:

```text
align columns
draw line
move focus to column 0
compute/write column 0
carry/borrow context propagates to column 1
move focus to column 1
compute/write column 1
...
reread whole vertical draft
compose multi-digit result
feedback/revision
```

也就是说，位数增加时，变化的应该是 `column_index`、`place_value`、`carry_in`、`borrow_in` 等参数，而不是新增硬脚本。

## 实验范围

Math-7 使用受控多位数样例:

- 三位数加法。
- 四位数加法。
- 三位数减法。
- 四位数减法。
- 含无进位/无借位、单列进位/借位、连续进位/连续借位、跨零借位。

样例数量至少 16 道，其中加法不少于 8，道减法不少于 8，道多列进位/借位不少于 6。

## 核心过程

### 加法

例子:

```text
  678
+ 459
-----
 1137
```

过程:

1. 个位: 8 + 9 = 17，写 7，carry 1。
2. 十位: 7 + 5 + carry 1 = 13，写 3，carry 1。
3. 百位: 6 + 4 + carry 1 = 11，写 1，carry 1。
4. 新千位: carry 1，写 1。
5. 回读草稿 1137，闭合。

### 减法

例子:

```text
 1002
-  789
------
  213
```

过程:

1. 个位: 2 不够减 9，向十位借；十位为 0，需要继续向百位/千位传播借位。
2. 十位和百位的借位反馈进入状态场，成为下一列计算上下文。
3. 每列写入后回读草稿。
4. 若漏掉跨零借位，触发低把握/违和/惩罚，回读并重算受影响列。

## 新增经验材料

v7 输出:

```text
math_skill_experience_package/v7
```

策略:

```text
cumulative_skill_experience_multi_digit_vertical_column_chain_only
```

新增:

- `multi_digit_place_value_events`
- `multi_digit_column_chain_events`
- `multi_digit_carry_propagation_events`
- `multi_digit_borrow_propagation_events`
- `math7_practice_events`
- `math7_feedback_events`
- `math7_revision_events`

关键 SA / action:

- `place_value::hundreds`
- `place_value::thousands`
- `column::0` / `column::1` / `column::2` / `column::3`
- `action::move_math_focus(column_index=N)`
- `action::write_column_digit(column_index=N, digit=D)`
- `action::propagate_carry(from_column=N, to_column=N+1)`
- `action::propagate_borrow(from_column=N+1, to_column=N)`
- `process_schema::multi_digit_vertical_add`
- `process_schema::multi_digit_vertical_subtract`
- `action_chain::repeat_column_until_highest_place`

## Teacher-off 边界

多位数练习题阶段仍必须保持:

```json
{"state_items": [], "action_biases": [], "feedback": {}}
```

奖励/惩罚只在提交后出现，不提前携带答案或行动参数。

## 哲学护栏

- 通用为主: 多位数能力来自同一个列处理链参数化扩展，不是新增题型规则。
- all-SA: 列、位值、carry/borrow、行动、行动反馈、认知感受、奖惩均可进入状态场。
- soft bias: 多列重复是行动反馈链带来的软后继偏置，不是硬循环调度器。
- parameterized action: 所有动作必须携带 column/place/carry/borrow 参数。
- teacher-off: prompt 阶段完全关闭教师。
- persistence boundary: v7 保存过程、反馈、修订和跨列传播，不保存题目答案表。

## 验收标准

- 设计、自审、落地报告均冷保存。
- 加载 Math-6 v6 包，输出 Math-7 v7 包。
- 至少 16 道多位数题。
- 至少 8 道加法、8 道减法。
- 至少 6 道三位数、6 道四位数。
- 至少 6 道多列进位/借位。
- 至少 2 道跨零借位。
- 所有 teacher-off prompt signal 为空。
- 所有最终结果正确。
- 至少 5 道题先错后修。
- 每道题 trace 必须包含多次 `move_math_focus` 和 `write_column_digit`。
- 加法多列题 trace 必须包含 `propagate_carry`。
- 减法多列题 trace 必须包含 `propagate_borrow`。
- 错例必须包含 punishment/reread/recompute/replace/reward。
- v7 包无题库答案表、无外部答案注入字段、无密钥和坏编码。

## 边界声明

Math-7 通过后，可以说明 APV2.1 的竖式列处理链能在受控环境中扩展到多位数，并具备跨列进位/借位传播、回读修订和经验包累计。

它仍不证明:

- 任意长度无上限计算。
- 乘法竖式。
- 除法竖式。
- 小学数学完整掌握。

下一步建议 Math-8: 多位数随机保持曲线，验证 Math-7 的多位数能力是否能在随机题流中稳定。
