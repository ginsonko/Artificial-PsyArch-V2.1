# APV2.1 Math-4 进位借位桥接与过程化计算落地报告

日期: 2026-06-02

## 落地目标

Math-4 在 Math-3 的十以内经验包基础上，新增进位与借位桥接层:

- `carry::one_to_next_column`
- `borrow::one_from_next_column`
- `action::carry_one`
- `action::borrow_one`
- `place_value::ones`
- `place_value::tens`

这些对象都作为可学习、可回读、可被奖惩塑形的过程材料进入经验包。

## 落地边界

本轮不宣称完整竖式、任意位数、乘法、除法或完整小学数学。

经验包保存的是:

- 位值积木。
- 进位/借位过程 schema。
- 带参 count/carry/borrow/write/replace/compose 行动。
- 奖励、惩罚、修订反馈。

经验包不保存题目答案表。

## 验收预期

- 至少 8 道进位题、8 道借位题。
- 所有 teacher-off prompt signal 为空。
- 所有最终结果正确。
- 至少 4 道题先错后修。
- 进位题 trace 有 `carry_one`。
- 借位题 trace 有 `borrow_one`。
- 错例 trace 有惩罚、回读、重算、替换、修正奖励。
- v4 包无题库答案表、无外部答案注入字段、无密钥和坏编码。

## 下一步

Math-4 通过后，进入 Math-5: 两位数加减竖式。Math-5 应把 place value、carry、borrow 接到正式列对齐、草稿书写、回读复核和提交流程。
