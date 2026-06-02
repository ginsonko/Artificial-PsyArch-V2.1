# APV2.1 Math-4 进位借位桥接与过程化计算自审

日期: 2026-06-02

## 自审结论

Math-4 可以落地，但必须防止三种退化:

1. 把跨十题做成答案表。
2. 把 carry/borrow 做成隐藏规则而不是状态场材料和带参行动。
3. 把过程修订写成外部答案替换，而不是 AP 自己回读重算。

## 风险 1: 进位/借位变成题库查表

错误:

```text
8+7 -> 15
13-8 -> 5
```

正确:

```text
8 -> 9 -> carry -> 0 -> 1 -> ...
3 不够减 8 -> borrow -> 13 -> 12 -> ...
```

验收要看 trace 和 v4 包，而不是只看最终答案。

## 风险 2: carry/borrow 没有成为一等 SA

如果 carry/borrow 只在函数内部作为布尔变量存在，就不符合 AP 图景。

处理:

- 输出 `carry::one_to_next_column`。
- 输出 `borrow::one_from_next_column`。
- 输出 `action::carry_one` 和 `action::borrow_one` 的参数。
- 输出 `feeling::computation_pressure`、`feeling::uncertainty`、`feeling::step_closure` 等认知感受材料。

## 风险 3: teacher-off 仍然被提示

练习阶段不能给:

- correct answer。
- direct action bias。
- teacher state item。
- teacher feedback before action。

反馈只能在 AP 写出候选过程/结果之后出现。

## 风险 4: 修订不是重算

错例必须展示:

```text
punishment
reread_written_process
recompute_carry_or_borrow
replace_process_or_digit
compose_corrected_result
reward
```

如果直接替换成正确结果，应判失败。

## 风险 5: 过度宣称

Math-4 只能证明进位借位桥接，不证明:

- 完整竖式。
- 任意位数。
- 乘除法。
- 完整小学数学。
- AGI。

## 哲学一致性检查

- all-SA: carry/borrow/action/feedback/feeling 全部可作为状态场材料。
- soft bias: 奖惩塑形，不硬控。
- teacher-off: 题目阶段零提示。
- parameterized action: 所有动作保留参数。
- humanlike tick: 写错、回读、重算、替换是多 tick 过程。
- persistence boundary: v4 包保存过程，不保存答案表。

## 必须失败的情况

- v4 包出现题库答案表或外部答案注入字段。
- 进位题没有 `carry_one`。
- 借位题没有 `borrow_one`。
- 错例没有惩罚或修正奖励。
- 错例没有回读重算过程。
- teacher-off prompt 阶段出现提示。
- 报告宣称完整小学数学或 AGI。
