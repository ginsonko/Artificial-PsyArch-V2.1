# APV2.1 Math-4 进位借位桥接与过程化计算设计

日期: 2026-06-02

## 目标

Math-4 的目标不是直接完成两位数竖式，而是把两位数竖式前最关键的两个基础动作先做成可学习、可回读、可奖惩塑形的通用桥接层:

1. 逢十进一: 个位从 9 再向前数一步时，产生 `carry::one_to_next_column`。
2. 不够借一: 个位不够减时，从十位借一，产生 `borrow::one_from_next_column`，让个位临时变成 `10 + ones`。
3. 过程书写: 不只写最终答案，还写 `carry/borrow`、个位结果、组合结果等过程行动。
4. 回读纠错: 如果第一次写错或漏进位/漏借位，收到惩罚后回读、重算、替换，修正后获得奖励。
5. v4 经验包继续累计 Math-3 的数字/顺序/奖惩/修订经验。

## 核心边界

Math-4 仍不做完整竖式、不做任意位数、不做乘法除法。

它只证明:

- 单列跨十加法可以产生进位过程。
- 两位数减一位数的不够减情况可以产生借位过程。
- 这些过程能以 SA、带参行动、行动反馈和奖惩经验进入状态场。

## 输入输出

输入:

```text
Math-3 math_skill_experience_package/v3
```

输出:

```text
Math-4 math_skill_experience_package/v4
```

v4 新增:

- `place_value_events`: ones/tens 位值积木。
- `carry_skill_events`: 逢十进一过程。
- `borrow_skill_events`: 不够借一过程。
- `math4_practice_events`: 进位/借位练习过程。
- `math4_feedback_events`: 正确、错误、修正后的反馈。
- `math4_revision_events`: 漏进位/漏借位/数字手滑后的回读重算修订。

## 进位过程

例子:

```text
8 + 7
8 -> 9
9 -> 0, carry::one_to_next_column = 1
0 -> 1 -> 2 -> 3 -> 4 -> 5
write ones digit 5
write carry marker 1
compose result 15
```

这里的关键不是答案 `15`，而是过程:

- `action::count_step(direction=forward, from=8, to=9)`
- `action::carry_one(from_column=ones, to_column=tens)`
- `action::count_step(direction=forward, from=9, to=0, carry_generated=true)`
- `action::write_digit(column=ones, digit=5)`
- `action::write_carry_marker(column=tens, digit=1)`
- `action::compose_result(tens=1, ones=5)`

## 借位过程

例子:

```text
13 - 8
个位 3 不够减 8
borrow::one_from_next_column
tens 1 -> 0
ones 3 -> 13
13 -> 12 -> 11 -> 10 -> 9 -> 8 -> 7 -> 6 -> 5
write ones digit 5
compose result 5
```

这里也不是保存 `13-8=5`，而是保存:

- `action::borrow_one(from_column=tens, to_column=ones)`
- `quantity::borrowed::13`
- `action::count_step(direction=backward, from_quantity=13, to_quantity=12)`
- `action::write_digit(column=ones, digit=5)`
- `action::compose_result(tens=0, ones=5)`

## 错例和奖惩

正确:

```text
write process
compose result
feedback reward
append practice/feedback events
```

错误:

```text
write wrong process or wrong result
feedback punishment
reread current written process
recompute carry/borrow and count steps
replace missing carry/borrow or wrong digit
compose corrected result
feedback reward
append punishment/revision/reward events
```

错误来源是行动执行噪声或过程遗漏:

- `slip_policy: action_execution_noise`
- `slip_policy: missing_carry_marker`
- `slip_policy: missing_borrow_regroup`

## 哲学护栏

- 通用为主: carry/borrow 是位值重组过程，不是题库答案规则。
- all-SA: carry、borrow、位值、过程动作、奖励、惩罚、违和、不确定、步骤闭合都可进入状态场。
- soft bias: 奖惩塑形后续行动倾向，不直接替换答案。
- teacher-off: 练习题阶段零 state_items、零 action_biases、零 feedback。
- parameterized action: count/carry/borrow/write/replace/compose 全部保留参数。
- persistence boundary: 经验包保存过程与后果，不保存题目答案表。

## 验收标准

- 设计、自审、落地报告均冷保存。
- 加载 Math-3 v3 包，输出 Math-4 v4 包。
- v4 包保留 0-9 数字和顺序关系。
- 新增 place value、carry、borrow 技能事件。
- 至少 8 道进位题、8 道借位题。
- 所有 teacher-off prompt signal 为空。
- 所有最终结果正确。
- 至少 4 道题先错后修。
- 进位题 trace 必须包含 `carry_one`。
- 借位题 trace 必须包含 `borrow_one`。
- 错例必须包含 punishment、reread、recompute、replace、reward。
- 经验包无题库答案表、无外部答案注入字段、无密钥、无坏编码。

## 边界声明

Math-4 通过后，只能说明 APV2.1 已经有了进位/借位桥接层，仍不能宣称已掌握完整两位数竖式、任意位数计算或完整小学数学。
