# APV2.1 Math-5 两位数加减竖式与组合行动链设计

日期: 2026-06-02

## 目标

Math-5 的目标是在 Math-4 的进位/借位桥接层之上，验证 APV2.1 是否能把两位数加减法拆成连续、多 tick、可回读、可奖惩塑形的竖式行动链:

1. 读入题目，形成数字、符号、位值、任务压力、把握感等状态场材料。
2. 召回竖式布局过程，而不是召回答案。
3. 对齐个位/十位，画横线，移动数学视焦点。
4. 先计算个位，再根据进位/借位影响十位。
5. 写下每列结果、进位/借位痕迹、组合结果。
6. 回读竖式草稿，若产生违和/低把握/奖惩反馈，则重算受影响列并替换。
7. 将成功或失败的行动后果写入累计经验包。

本轮输出 `math_skill_experience_package/v5`，它继承 v4 的 0-9 数字、顺序关系、进位、借位、奖惩、修订经验，并新增竖式布局、列对齐、焦点移动、列写入、组合行动链材料。

## 核心哲学

### 竖式不是题库

本实验不保存题目到结果的查表，不使用外部答案参数，不让教师在 teacher-off 阶段注入动作偏置或结果。

竖式被表达为过程:

```text
perceive prompt
recall vertical process schema
align columns
draw horizontal line
move focus to ones column
count/recompute ones
carry or borrow if needed
write ones digit
move focus to tens column
count/recompute tens with carry/borrow effect
write tens digit
reread vertical draft
compose result
feedback
```

### 行动 SA 与组合行动链

用户提出的问题是: 如果技能需要设计行动 SA，那么 AP 是否能自己“长出”组合行动 SA?

本轮采用的理论判断是:

1. AP 不一定需要先凭空生成一个显式 `action_combo::*` 节点，才能表现出组合技能。
2. 更自然的路径是:

```text
action::align_columns 执行
-> action_feedback::align_columns_done 进入状态场
-> B/C 后继偏置召回 action::draw_horizontal_line
-> draw feedback 进入状态场
-> 后继偏置召回 action::move_math_focus(column=ones)
-> focus feedback 进入状态场
-> 后继偏置召回 count/carry/borrow/write
-> 多次成功后形成稳定行动链
```

这是一种隐式组合行动: 没有硬调度器，也没有外部任务队列，但连续的行动反馈、状态场召回、后继偏置、奖惩塑形让下一步行动越来越容易出现。

3. 当一段链条重复成功、可迁移、可压缩时，可以被抽取为显式的 `process_schema::*` 或 `action_chain::*` 经验材料。
4. 这个显式材料不是硬执行器，只是更容易召回的压缩经验。开放世界里仍然允许它失败、退火、被新的奖惩修正、和其它行动竞争。

因此 AP 应该同时支持两条路径:

- 隐式涌现: 靠行动反馈 + 状态场召回 + 后继偏置 + 奖惩，逐步形成习惯链。
- 显式抽取: 把高成功、高复用的链条冷保存成 `process_schema` / `action_chain`，提高教学、迁移、审计和技能包共享效率。

这不破坏 AP 哲学，因为组合行动不是外部 if-else 规则，而是状态场中可被召回、可被疲劳、可被奖惩、可被覆盖的 SA 材料。

## 两位数加法过程

例子:

```text
28 + 17

  28
+ 17
----
```

过程:

1. 个位焦点: `8 + 7`。
2. 8 -> 9。
3. 9 -> 0，产生 `carry::one_to_next_column`。
4. 继续数到 5，写个位 5。
5. 十位焦点: `2 + 1 + carry(1)`。
6. 2 -> 3 -> 4，写十位 4。
7. 回读草稿 `45`，把握感提高，提交结果。

如果第一次漏进位，可能写成 `35`:

```text
punishment feedback
reread vertical draft
mismatch/low_grasp/computation_pressure 上升
recompute ones carry
replace tens digit 3 -> 4
reward feedback after revision
```

## 两位数减法过程

例子:

```text
53 - 28

  53
- 28
----
```

过程:

1. 个位焦点: `3 - 8`。
2. 个位不够，产生 `borrow::one_from_next_column`。
3. 十位 5 -> 4，个位 3 -> 13。
4. 13 向后数 8 步得到 5，写个位 5。
5. 十位焦点: `4 - 2`。
6. 4 -> 3 -> 2，写十位 2。
7. 回读草稿 `25`，提交结果。

如果第一次忘记借位影响十位，可能写成 `35`，之后通过回读和惩罚触发重算并替换。

## 新增经验材料

v5 新增:

- `vertical_layout_events`
- `column_alignment_events`
- `math_focus_movement_events`
- `draft_process_events`
- `action_chain_abstraction_events`
- `math5_practice_events`
- `math5_feedback_events`
- `math5_revision_events`

关键 SA / action:

- `layout::vertical_equation`
- `column::ones`
- `column::tens`
- `action::align_columns`
- `action::draw_horizontal_line`
- `action::move_math_focus`
- `action::write_column_digit`
- `action::write_carry_marker`
- `action::write_borrow_regroup`
- `action::reread_vertical_draft`
- `action::compose_vertical_result`
- `action::replace_vertical_digit_or_carry`
- `process_schema::vertical_add_two_digit`
- `process_schema::vertical_subtract_two_digit`
- `action_chain::vertical_add_columns`
- `action_chain::vertical_subtract_columns`

## Teacher-off 边界

练习题阶段必须保持:

```json
{"state_items": [], "action_biases": [], "feedback": {}}
```

奖励/惩罚只允许在行动提交后出现，作为未来召回和行动后果预测的塑形材料，不允许提前注入结果。

## 验收标准

- 设计、自审、落地报告均冷保存。
- 加载 Math-4 v4 包，输出 Math-5 v5 包。
- v5 包保留 0-9 数字、进位、借位、位值经验。
- 新增竖式布局、列对齐、焦点移动、草稿写入和组合行动链抽取事件。
- 至少 5 道两位数加法、5 道两位数减法。
- 至少 2 道进位、2 道借位。
- 所有 teacher-off prompt signal 为空。
- 所有最终结果正确。
- 至少 4 道题先错后修。
- 每道题 trace 必须包含 align、draw、move focus、write column digit、reread、compose。
- 错例 trace 必须包含 punishment、reread、recompute affected column、replace、reward。
- 经验包无题库答案表、无外部答案注入字段、无密钥和坏编码。

## 边界声明

Math-5 通过后，可以说明 APV2.1 已经能把两位数加减法表达为多 tick 竖式过程链，并能把行动链经验累计下来。

它仍不等于:

- 任意位数加减法完全掌握。
- 乘法竖式/除法竖式掌握。
- 完整小学数学掌握。
- 开放世界数学能力已经稳定。

下一步应进入 Math-6: 更长随机两位数竖式保持曲线与经验包复用，随后再进入多位数、乘法表、乘法竖式、除法竖式。
