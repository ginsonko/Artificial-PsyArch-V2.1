# APV2.1 Math-10 两位数乘法竖式 teacher-off 组合实验自审

日期: 2026-06-02

## 自审结论

Math-10 可以落地，但必须把“计算结果”与“乘法竖式过程证据”分开。验收重点不是最终乘积，而是过程是否由已学积木组合而来。

## 风险 1: 退化为直接乘法答案器

风险:

- 代码用 `a * b` 直接生成结果，再生成漂亮 trace。

规避:

- 实际 trace 和经验包必须保存两行部分积。
- 第二行必须保存 `place_shift=1`。
- 最终结果必须来自 `partial_row_ones + shifted_partial_row_tens` 的加法列链。
- 测试检查 `write_first_partial_row`、`write_second_partial_row`、`shift_second_partial_row`、`add_partial_rows_with_existing_column_chain`。

## 风险 2: 把行动序列硬调度成脚本

风险:

- 强制所有题按固定隐藏 scheduler 跑，不体现后继偏置/行动反馈。

规避:

- trace 中每个阶段都保留 `action_feedback_enter_state_field` 和 `successor_bias_recall_next_*`。
- 报告中说明这是受控实验的过程 trace，后续 Math-11 还要做随机保持和更长题流。

## 风险 3: teacher-off 不纯

风险:

- 当前题 prompt 携带部分积、答案、行动提示。

规避:

- 每题 prompt 只包含 `left x right`。
- `teacher_off_signal` 必须为空。
- 奖惩只在提交后出现。

## 风险 4: 过度宣称

风险:

- Math-10 通过后直接宣称完整小学乘法或任意位数乘法。

规避:

- 只称为“两位数乘法竖式 teacher-off 组合实验”。
- 下一步仍需 Math-11 随机保持曲线。
- 任意多位数乘法、除法、应用题另行验证。

## 哲学符合性

符合 AP 哲学的条件:

- all-SA: 题目、部分积、行、位值平移、行动、行动反馈、认知感受、奖惩都进入状态场材料。
- soft bias: 组合链是后天经验形成的后继偏置，不是硬规则。
- parameterized action: 所有动作保留 row/column/factor/place/carry 参数。
- teacher-off: prompt 阶段零教师输入。
- feedback after action: 奖惩后置。

如果落地时满足这些条件，就不会损伤 AP 的开放世界目标。
