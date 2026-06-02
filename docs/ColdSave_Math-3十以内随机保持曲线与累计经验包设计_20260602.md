# APV2.1 Math-3 十以内随机保持曲线与累计经验包设计

日期: 2026-06-02

## 目标

Math-3 的目标是在 Math-2 已经证明 0-5 无进位/无借位加减、奖惩反馈和错例修订之后，继续验证:

1. 数字与顺序积木可以从 0-5 扩展到 0-9。
2. teacher-off 随机同类题可以覆盖十以内无进位加法、无借位减法。
3. 经验包可以继续累计，越练越多，而不是覆盖旧经验。
4. 正确提交产生奖励反馈，错误提交产生惩罚反馈，惩罚后 AP 通过回读、重算、替换来修正，修正后再次获得奖励。
5. 多 seed / 多轮练习中，初次正确率应随着经验和奖惩反馈逐步上升，最终正确率保持为 100%。

本轮仍不做进位、借位、竖式、乘法和除法。它是 Math-4 进位借位之前的十以内地基。

## 核心设计

### 1. 输入输出

输入:

```text
Math-2 math_skill_experience_package/v2
```

输出:

```text
Math-3 math_skill_experience_package/v3
```

v3 需要保留 Math-2 的基础经验，并追加:

- `digit_extension_events`: 6、7、8、9 的数字/数量/视觉/音频积木扩展。
- `relation_extension_events`: 5->6、6->7、7->8、8->9 以及反向 predecessor。
- `math3_practice_events`: 本轮随机题过程经验。
- `math3_feedback_events`: 正确/错误/修正后的奖惩反馈。
- `math3_revision_events`: 错误后回读、重算、替换的修订过程。
- `retention_round_summaries`: 每个 seed/round 的初次正确率、最终正确率、修订数、mastery 变化。

### 2. 数字 6-9 的教学方式

6-9 不是直接写进答案表，而是作为数字和顺序积木进入经验包:

```text
digit::6 / quantity::6 / vision::dots::6 / audio_digit::六
relation::successor::5_to_6
relation::successor::6_to_7
relation::successor::7_to_8
relation::successor::8_to_9
```

这相当于人类继续学会更大的数字，而不是学会具体题目的答案。

### 3. 解题机制

仍使用 Math-1/2 已经验证过的通用 schema:

```text
add: repeat count_step forward by right operand
subtract: repeat count_step backward by right operand
```

例如:

```text
6 + 3
6 -> 7 -> 8 -> 9
write_digit(9)
```

```text
9 - 4
9 -> 8 -> 7 -> 6 -> 5
write_digit(5)
```

题目本身不提供答案。teacher-off 阶段的 `state_items/action_biases/feedback` 必须为空。

### 4. 奖惩和修订闭环

正确:

```text
write candidate
feedback reward
append feedback_event
append practice_event
```

错误:

```text
write wrong candidate
feedback punishment
feeling::uncertainty / feeling::dissonance 上升
reread wrong candidate
recompute by count_step
replace candidate
feedback reward
append punishment feedback
append revision event
append correction reward
```

错误来源仍模拟为开放世界中的行动执行噪声:

```text
slip_policy: action_execution_noise
```

### 5. 保持曲线

Math-3 不只看一组题是否会做，而是看多轮练习后的趋势:

- `first_correct_rate`: 初次写出的正确率。
- `final_correct_rate`: 修正后的最终正确率。
- `revision_count`: 本轮错例修订次数。
- `mastery_before/mastery_after`: 奖惩和修订经验累计后的熟练度估计。

预期:

```text
round 1: 可能有较多手滑，需要修订
round 2: 初次正确率上升
round 3: 错例减少
round 4: 接近稳定
```

注意: mastery 只是报告中的可解释统计，不是新的硬规则系统。真正保留到经验包的是过程、反馈、修订、行动参数和顺序关系。

## 哲学护栏

- 通用为主: 继续使用数字积木、顺序关系和 `count_step`，不增加题目答案规则。
- all-SA: 数字、关系、行动、奖惩、违和、不确定、步骤闭合都可成为状态场材料。
- soft bias: 奖惩只塑形未来行动倾向，不直接替换答案。
- teacher-off: 随机练习阶段没有教师状态提示、行动提示或答案提示。
- parameterized action: `count_step/write_digit/replace_digit` 全部保留参数。
- persistence boundary: 经验包累计过程和后果，不保存题目答案表。

## 验收标准

- 设计、自审、落地报告均冷保存。
- 加载 Math-2 经验包，输出 v3 累计经验包。
- v3 保留 Math-2 旧经验，并新增 6-9 数字/顺序积木。
- 至少 4 个 seed/round，至少 40 道十以内无进位/无借位随机题。
- 所有 practice 阶段 teacher-off signal 为空。
- 所有最终答案正确。
- 至少若干题先错后修，并记录 punishment/revision/reward。
- `count_step` 次数等于右操作数或减数。
- 初次正确率后半程高于前半程。
- v3 包无题库答案表、无外部答案注入字段、无密钥和坏编码。

## 边界

Math-3 通过后，只能证明十以内无进位/无借位加减的多轮保持和经验累计，不能宣称已经掌握进位、借位、竖式或完整小学数学。
