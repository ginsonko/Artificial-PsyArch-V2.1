# APV2.1 Math-5 两位数加减竖式与组合行动链落地报告

日期: 2026-06-02

## 落地目标

Math-5 在 Math-4 的进位/借位桥接层上，新增两位数竖式过程:

- 列对齐。
- 画横线。
- 数学视焦点移动到个位/十位。
- 个位先算。
- 进位/借位痕迹写入草稿。
- 十位带着进位/借位上下文再算。
- 回读竖式草稿。
- 错误时重算受影响列并替换。
- 正确/错误/修订正确都进入奖惩反馈和累计经验包。

## 组合行动链解释

本轮不把组合行动写成外部硬调度器。

`action_chain::vertical_add_columns` 与 `action_chain::vertical_subtract_columns` 只是由连续成功行动反馈抽取出来的软经验材料。它们表示:

```text
align feedback
-> draw feedback
-> focus ones feedback
-> count/carry/borrow feedback
-> write feedback
-> focus tens feedback
-> reread feedback
```

后续召回时，这条链只会提高相邻行动更容易出现的倾向，不会强制 AP 必须按固定脚本执行。

## 验收预期

- 至少 5 道加法、5 道减法。
- 至少 2 道进位、2 道借位。
- 所有 teacher-off prompt signal 为空。
- 所有最终结果正确。
- 至少 4 道题先错后修。
- 每道题有 align/draw/focus/write/reread/compose。
- 错例有 punishment/reread/recompute/replace/reward。
- v5 包无题库答案表、无外部答案注入字段、无密钥和坏编码。

## 边界

Math-5 通过后，只能说明两位数加减竖式过程链在受控环境中可累计、可回读、可修订。

它还不能证明任意位数数学、乘法竖式、除法竖式或完整小学数学能力。

## 实际落地结果

本轮已落地:

- `experiments/math5_vertical_two_digit_add_sub.py`
- `scripts/run_math5_vertical_two_digit_add_sub.py`
- `tests/test_math5_vertical_two_digit_add_sub.py`
- `experiments/math5_vertical_two_digit_add_sub/APV21_Math5_vertical_two_digit_add_sub.html`
- `experiments/math5_vertical_two_digit_add_sub/APV21_Math5_vertical_two_digit_add_sub.md`
- `experiments/math5_vertical_two_digit_add_sub/APV21_Math5_summary.png`
- `experiments/math5_vertical_two_digit_add_sub/MATH5_FINAL_REPORT.md`
- `experiments/math5_vertical_two_digit_add_sub/math5_skill_experience_package_v5.json`

实际结果:

- 练习题: 12
- 加法/减法: 6/6
- 进位/借位: 3/3
- 最终正确: 12/12
- 先错后修: 6
- reward/punishment: 12/6
- 输出经验包: `math_skill_experience_package/v5`
- 经验包策略: `cumulative_skill_experience_vertical_column_action_chain_only`

## 实际验收命令

```text
python scripts\run_math5_vertical_two_digit_add_sub.py
```

结果: `passed: true`。

```text
python -m py_compile experiments\math5_vertical_two_digit_add_sub.py scripts\run_math5_vertical_two_digit_add_sub.py tests\test_math5_vertical_two_digit_add_sub.py
```

结果: 通过。

```text
python -m pytest -q tests\test_math5_vertical_two_digit_add_sub.py
```

结果: `6 passed`，仅有 legacy `audioop` deprecation warning。

```text
python -m pytest -q tests\test_p1m1_skill_scaffold_protocol_v2.py tests\test_p1m2_cognitive_feeling_factory.py tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py
```

结果: `46 passed`，仅有 legacy `audioop` deprecation warning。

## 哲学验收结论

Math-5 没有把两位数加减写成题库答案表。

本轮保存的是:

- 数字、位值、进位、借位等已有经验。
- 竖式布局、列对齐、画线、数学视焦点移动。
- 个位/十位局部计算过程。
- 草稿回读、违和/低把握等认知感受材料。
- 行动反馈进入状态场后触发下一步行动的软后继偏置。
- 错误后的惩罚、重算、替换、修订奖励。
- 从重复成功链条中抽取的 `action_chain::*` 软经验。

`action_chain::*` 不是硬调度器。它只是更容易被快系统召回的过程经验，仍然会受状态场、疲劳、奖惩、把握感和新经验影响。

因此，用户提出的“AP 是否能隐式长出组合行动”在本轮得到一个受控雏形支持:

```text
行动执行
-> 行动反馈进入状态场
-> 后继偏置召回下一步带参行动
-> 新行动反馈继续进入状态场
-> 奖惩塑形整条链
-> 多次成功后可抽取为 action_chain/process_schema 软经验
```

这条路径符合开放世界目标: 教师和工程接口可以加速教学，但长期能力不应依赖外部硬脚本。
