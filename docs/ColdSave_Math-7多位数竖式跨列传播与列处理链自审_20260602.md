# APV2.1 Math-7 多位数竖式跨列传播与列处理链自审

日期: 2026-06-02

## 自审结论

Math-7 的方向符合 APV2.1 的通用设计目标: 它不应该新增百位/千位专用硬规则，而应该把已有列处理链参数化到更多列。

## 风险 1: 把多位数写成外部循环脚本

风险:

如果实验只是 for-loop 从个位算到千位，表面像 AP 会多位数，实质像外部脚本。

缓解:

- trace 必须显式记录每次 `move_math_focus(column_index=N)`。
- 每列写入后必须有 `action_feedback_enter_state_field`。
- 下一列移动由 `successor_bias_recall_next_column_action` 表示为软后继偏置。
- `action_chain::repeat_column_until_highest_place` 只作为经验材料，不作为硬调度器。

## 风险 2: 结果来自答案注入

风险:

多位数题如果由评估器提前给正确结果，就破坏 teacher-off。

缓解:

- prompt 阶段 `teacher_off_signal` 必须为空。
- 奖惩只在结果写出后出现。
- 修订来自回读草稿、重算受影响列。
- v7 包不得出现 `teacher_answer`、`answer_param`、`lookup_answer`、`final_answer_injection` 等字段。

## 风险 3: 跨零借位过度简化

风险:

跨零借位容易被写成单步魔法，而不是连续传播。

缓解:

- 跨零借位 trace 必须出现多个 `propagate_borrow`。
- 借位链中应记录 from_column/to_column、before/after digit。
- 错例可设计为漏掉借位传播，然后回读重算。

## 风险 4: 过度宣称

Math-7 通过后只能说:

- 受控多位数加减竖式可行。
- 同一列处理链可参数化扩展到 3/4 位。
- 多列进位/借位传播能被 trace 和经验包保存。
- 错误后能回读、重算、替换。

不能说:

- 已掌握任意位数。
- 已掌握乘除法。
- 已证明完整小学数学。
- 已证明开放世界 AGI。

## 哲学判断

本轮最重要的理论点是:

```text
技能泛化不是凭空出现新规则,
而是已有 SA/行动/反馈/感受关系在新参数空间中重复成功,
再被奖惩塑形和经验包压缩。
```

多位数竖式是一个非常合适的检验对象，因为它天然要求:

- 同一行动跨列重复。
- 上一列结果影响下一列。
- 草稿作为外部工作记忆被回读。
- 错误会局部污染后续列，需要回头修订。

## 验收命令

```text
python scripts\run_math7_multi_digit_vertical_add_sub.py
python -m py_compile experiments\math7_multi_digit_vertical_add_sub.py scripts\run_math7_multi_digit_vertical_add_sub.py tests\test_math7_multi_digit_vertical_add_sub.py
python -m pytest -q tests\test_math7_multi_digit_vertical_add_sub.py
python -m pytest -q tests\test_p1m1_skill_scaffold_protocol_v2.py tests\test_p1m2_cognitive_feeling_factory.py tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py
```
