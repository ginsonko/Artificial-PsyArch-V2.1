# APV2.1 Math-1 单位数无进位加减与技能持久化自审

日期: 2026-06-02

## 自审结论

Math-1 可以落地, 但必须把“学会基础数学能力并持久化”限定为可审计的技能经验包持久化, 不能偷换为题库答案缓存。

本轮合格结论应是:

> APV2.1 可以在 0-5 受控范围内, 通过已学数字/顺序积木和 `count_step` 操作 schema, 在冷启动 teacher-off 下解单位数无进位/无借位加减。

不能说:

> APV2.1 已经会完整小学数学。

## 风险 1: 把持久化做成题库

如果持久化包里出现:

```text
problem::2_plus_3 -> answer::5
problem::5_minus_3 -> answer::2
```

这会破坏实验意义。系统只是记住题库, 不是学会加减过程。

处理:

- 持久化包允许保存 `operation_schema::add_by_count_forward` 和 `operation_schema::subtract_by_count_backward`。
- 持久化包允许保存 successor/predecessor 边。
- 持久化包允许保存 count_step 行动后果。
- 持久化包禁止保存 `problem_answer_table`、`teacher_answer`、`answer_param`、`lookup_answer`。
- 测试中检查经验包和 teacher-off trace 不含这些字段。

## 风险 2: 冷启动时重新教学

如果冷启动阶段重新调用 `strong_scaffold/weak_scaffold/feedback_only`, 就不能证明“不用每次从头教”。

处理:

- 冷启动 runtime 只调用经验包 load。
- 冷启动 teacher-off 记录 `training_replayed: false`。
- 冷启动阶段 teacher intervention 必须为空。
- 测试检查 `cold_start_training_replayed is False`。

## 风险 3: 把答案藏进行动参数

错误:

```text
action::write_digit(params={answer: 5})
```

正确:

```text
action::count_step(params={direction: forward, from_digit: 2, to_digit: 3})
action::count_step(params={direction: forward, from_digit: 3, to_digit: 4})
action::count_step(params={direction: forward, from_digit: 4, to_digit: 5})
action::write_digit(params={digit_candidate: 5, source: count_step_result})
```

`digit_candidate` 可以是内部计数结果, 但不能来自教师答案参数。

处理:

- 每题记录所有 count_step。
- `write_digit.params.source` 必须是 `count_step_result` 或 `operation_traversal_result`。
- 测试检查无 `teacher_answer/answer_param/lookup_answer/final_answer_injection`。

## 风险 4: 只做一步题, 看不出组合能力

只做 `2+1` 或 `5-1` 太弱, 看不出多步组合。

处理:

- teacher-off 包含三步和四步题。
- `2+3` 必须走 3 次 forward count_step。
- `5-4` 必须走 4 次 backward count_step。
- 计算压力随步数增加而升高。

## 风险 5: 感受通道被当成计算器

`computation_pressure` 和 `quantity_grasp` 不能直接输出答案。

处理:

- 感受 trace 标记 `non_answer_judge/soft_state_material`。
- 答案来源必须是 operation schema + relation traversal。
- 感受只解释为什么需要继续数、重算或闭合。

## 风险 6: 过度贴近固定课程脚本

如果 teacher-off 小测全是训练原题, 就不能证明泛化。

处理:

- 训练例题和冷启动小测分开。
- 冷启动小测包含未训练组合: `1+3`, `2+3`, `5-3`, `3+2`, `5-4`。
- 结论只说“同类新题受控泛化”, 不说开放世界数学。

## 哲学一致性检查

- all-SA: 数字、顺序、操作 schema、行动、反馈、感受都可作为一等状态材料。
- soft bias: 教师只塑形经验, 不决定冷启动行为。
- teacher-off: 冷启动无教师 state、无行动提示、无反馈。
- parameterized action: 每一步 count_step 保留方向、起点、终点、步号。
- persistence boundary: 持久化层保存权威经验, 不是认知裁决器。
- humanlike tick: 不要求单 tick 出答案, 通过多 tick trace 观察过程。

## 本轮验收必须失败的情况

- 经验包出现 `problem_answer_table`。
- 冷启动重新训练。
- teacher-off 有 action_bias/state_items/feedback。
- `2+3` 少于 3 次 count_step。
- `5-4` 少于 4 次 count_step。
- 报告宣称完整小学数学。
