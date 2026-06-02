# APV2.1 Math-8 多位数随机保持曲线与跨列技能稳定性设计

日期: 2026-06-02

## 目标

Math-8 的目标是在 Math-7 的 v7 多位数竖式经验包基础上，验证 3/4 位加减竖式能力能否在随机题流中保持、修订并逐渐稳定。

Math-7 证明的是受控样例中的跨列传播可行。Math-8 要进一步验证:

1. 多位数竖式不是只会 Math-7 的 16 道固定题。
2. `action_chain::repeat_column_until_highest_place` 可以在随机新题中被 teacher-off 召回。
3. 多列进位、连续借位、跨零借位在随机题中仍能进入状态场并被修订。
4. 随着练习，first-correct 提升，revision 降低，final-correct 保持。

## 实验形态

- 固定随机 seed，保证可复现。
- 4 个 round。
- 每 round 10 道随机多位数题。
- 总计 40 道。
- 包含 3 位和 4 位，加法和减法。
- 包含普通题、多列进位、多列借位、跨零借位。
- 大多数题必须不是 Math-7 固定样例。

## 过程

每道随机题仍按多 tick 多列竖式过程:

```text
perceive random multi-digit prompt
recall v7 multi-digit column chain
derive cognitive feelings
align columns
draw horizontal line
repeat:
  move focus to column N
  compute column N
  propagate carry/borrow if needed
  write column digit
  action feedback enters state field
reread whole vertical draft
compose result
feedback
revision if wrong
```

## 稳定性曲线

Math-8 的稳定性仍是软证据:

- 不关闭错误。
- 不写死后期正确。
- 不提前注入答案。
- 通过 `process_stability` 记录累计反馈后的软稳定性。
- 复杂题仍可能产生 slip，并通过回读重算修正。

## v8 经验包

输出:

```text
math_skill_experience_package/v8
```

策略:

```text
cumulative_skill_experience_multi_digit_random_retention_only
```

新增:

- `math8_random_practice_events`
- `math8_random_feedback_events`
- `math8_random_revision_events`
- `math8_retention_round_summaries`
- `math8_process_stability_events`

保留:

- Math-0 到 Math-7 的所有累计经验。
- 特别是 v7 的多位数位值、列链、跨列进位、跨列借位材料。

## 验收标准

- 设计、自审、落地报告均冷保存。
- 加载 Math-7 v7 包，输出 Math-8 v8 包。
- 至少 40 道随机多位数题、4 个 round。
- 至少 18 道加法、18 道减法。
- 至少 16 道三位数、16 道四位数。
- 至少 8 道多列进位/借位。
- 至少 4 道跨零借位。
- 大多数题不是 Math-7 固定样例。
- 所有 teacher-off prompt signal 为空。
- 所有最终结果正确。
- 至少 8 道题先错后修。
- 后半段 first-correct rate 高于前半段。
- 最后一轮 first-correct rate 高于第一轮。
- 最后一轮 revision count 低于第一轮。
- 每题 trace 必须包含多列 move/write/reread/compose。
- v8 包无题库答案表、无外部答案注入字段、无密钥和坏编码。

## 边界声明

Math-8 通过后，可以说明 APV2.1 多位数竖式能力在受控随机题流中具有保持曲线和稳定化趋势。

它仍不证明:

- 任意位数无上限。
- 乘法竖式。
- 除法竖式。
- 完整小学数学。

下一步建议 Math-9: 乘法表与乘法竖式前置积木。
