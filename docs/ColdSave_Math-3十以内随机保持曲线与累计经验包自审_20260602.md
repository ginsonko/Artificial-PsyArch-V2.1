# APV2.1 Math-3 十以内随机保持曲线与累计经验包自审

日期: 2026-06-02

## 自审结论

Math-3 可以落地，但必须守住四个边界:

1. 扩展到 0-9 只能是数字/数量/顺序积木扩展，不能把题目答案写进包。
2. 多 seed 曲线只能统计趋势，不能伪装成真实长期数学能力。
3. 奖惩只能在行动后出现，不能在 teacher-off 题目阶段提供答案提示。
4. 熟练度估计只能作为解释性统计和行动噪声退火材料，不能变成隐藏规则控制器。

## 风险 1: 十以内题目变成查表

错误做法:

```text
7+2 -> 9
9-4 -> 5
```

正确做法:

```text
digit blocks 0-9
successor/predecessor edges
operation schema
parameterized count_step events
feedback/revision events
```

测试需要扫描经验包，确保不存在题库答案表和外部答案注入字段。

## 风险 2: 6-9 扩展绕过课程

如果只在代码中把 successor 改成 0-9，而没有记录 6-9 的学习事件，就无法说明“经验包越学越多”。

处理:

- v3 必须有 `digit_extension_events`。
- v3 必须有 `relation_extension_events`。
- 这些事件只记录数字、数量、视觉、音频和 successor/predecessor 关系，不记录练习题答案。

## 风险 3: 错误修订是外部答案替换

错误:

```text
teacher says wrong and provides correct digit
```

正确:

```text
punishment feedback
reread wrong candidate
recompute by count_step
replace with recomputed result
reward after revision
```

测试需要检查错例 trace 中存在 `reread_wrong_candidate`、`recompute_by_count_step`、`replace_digit_candidate`。

## 风险 4: 曲线过度宣称

Math-3 的保持曲线只能说明:

- 在受控十以内无进位/无借位范围内，初次正确率随累计经验和奖惩反馈改善。
- 最终正确率依靠回读重算修订保持。

不能宣称:

- 已经掌握小学数学。
- 已经会进位/借位。
- 已经会竖式。
- 已经证明 AGI。

## 哲学一致性检查

- all-SA: 奖励、惩罚、错误反馈、违和、不确定、修正行动、步骤闭合都进入可认知材料。
- soft bias: 反馈塑形后续倾向，不是硬规则。
- teacher-off: 练习阶段零 state_items、零 action_biases、零 feedback。
- parameterized action: 所有 count/write/replace 保留参数。
- humanlike tick: 错例修订必须是多 tick 过程。
- persistence boundary: 持久包保存过程经验，不保存答案表。

## 必须失败的情况

- 经验包出现题库答案表或外部答案注入字段。
- teacher-off 题目阶段出现 action_bias/state_items/feedback。
- 最终答案有错误。
- 错例没有惩罚或修订后没有奖励。
- 初次正确率没有任何改善趋势。
- `count_step` 次数与操作数不一致。
- 报告宣称完整小学数学或 AGI。
