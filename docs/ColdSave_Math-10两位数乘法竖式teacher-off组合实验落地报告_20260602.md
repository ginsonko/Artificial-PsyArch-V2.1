# APV2.1 Math-10 两位数乘法竖式 teacher-off 组合实验落地报告

日期: 2026-06-02

## 落地目标

Math-10 计划加载 Math-9 v9 经验包，测试 APV2.1 是否能在 teacher-off 下组合乘法表、部分积、位值平移和加法列链，完成两位数乘法竖式。

## 落地边界

本轮不新增外部乘法答案器，不在 teacher-off prompt 阶段注入答案、部分积或行动提示，不宣称任意多位乘法或除法能力。

## 实际落地

已落地文件:

- `experiments/math10_two_digit_vertical_multiplication.py`
- `scripts/run_math10_two_digit_vertical_multiplication.py`
- `tests/test_math10_two_digit_vertical_multiplication.py`
- `experiments/math10_two_digit_vertical_multiplication/math10_two_digit_vertical_multiplication_latest.json`
- `experiments/math10_two_digit_vertical_multiplication/APV21_Math10_two_digit_vertical_multiplication.html`
- `experiments/math10_two_digit_vertical_multiplication/APV21_Math10_two_digit_vertical_multiplication.md`
- `experiments/math10_two_digit_vertical_multiplication/APV21_Math10_summary.png`
- `experiments/math10_two_digit_vertical_multiplication/MATH10_FINAL_REPORT.md`
- `experiments/math10_two_digit_vertical_multiplication/math10_skill_experience_package_v10.json`

Math-10 加载 Math-9 v9 经验包，输出 v10 经验包:

```text
schema_id: math_skill_experience_package/v10
policy: cumulative_skill_experience_two_digit_vertical_multiplication_only
source_schema_id: math_skill_experience_package/v9
```

## 关键实现

每道题都按完整竖式过程展开:

```text
perceive prompt
recall vertical multiplication composition chain
derive cognitive feelings
align vertical multiplication layout
write first partial row
write second partial row
shift second partial row
add partial rows with existing addition column chain
reread vertical multiplication draft
compose result
feedback
revision if wrong
```

其中:

- 第一行部分积来自 Math-9 的 `multiply_each_column_with_carry`。
- 第二行部分积同样来自列乘法，但必须执行 `shift_place(value, 1)`。
- 两行部分积相加复用 Math-8 的 `repeat_column_until_highest_place` 加法列链。
- 错误时先惩罚，再通过局部重算链重算部分积、平移或部分积相加，最后替换结果并获得修订后奖励。

## 实验结果

固定 seed:

```text
102026
```

最终摘要:

```text
passed: true
practice_count: 24
final_correct_count: 24/24
revision_count: 9
local_recompute_count: 9
partial_row/place_shift/partial_sum: 48/24/24
reward_count: 24
punishment_count: 9
first-half first-correct: 0.50
second-half first-correct: 0.75
round-1 first-correct: 0.50
round-4 first-correct: 0.8333
round-1 revision: 3
round-4 revision: 1
```

Round 曲线:

| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 稳定性 |
|---:|---:|---:|---:|---:|---:|
| 1 | 6 | 0.50 | 1.00 | 3 | 0.36 |
| 2 | 6 | 0.50 | 1.00 | 3 | 0.52 |
| 3 | 6 | 0.6667 | 1.00 | 2 | 0.68 |
| 4 | 6 | 0.8333 | 1.00 | 1 | 0.84 |

## 典型证据

正常完成样例:

```text
   62
x  45
-----
  310
 2480
-----
 2790
```

trace 可见:

```text
perceive_two_digit_multiplication_prompt
recall_vertical_multiplication_composition_chain
write_first_partial_row
write_second_partial_row
shift_second_partial_row
add_partial_rows_with_existing_column_chain
reread_vertical_multiplication_draft
compose_vertical_multiplication_result
reward_feedback
```

手滑后局部重算样例:

```text
   78
x  46
-----
  468
 3120
-----
 3588
```

初次结果:

```text
3548
```

修订后:

```text
3588
```

trace 可见:

```text
punishment_feedback
local_recompute_affected_vertical_multiplication_chain
replace_vertical_multiplication_result
reward_feedback_after_revision
```

这说明它不是只输出最终答案，而是能看到中间过程、手滑、回读、重算和替换。

## 哲学符合性

Math-10 保持以下 APV2.1 哲学边界:

- 通用为主: 两位数乘法竖式由 Math-9 部分积/位值平移和 Math-8 加法列链组合，不新增外部乘法答案器。
- all-SA: 题目、行、列、部分积、位值平移、部分积相加、行动反馈、认知感受、奖惩都可以进入状态场。
- soft bias: 竖式组合链是后天经验形成的软后继偏置，不是硬调度器。
- teacher-off: 当前题 prompt 阶段 `state_items=[]`、`action_biases=[]`、`feedback={}`。
- 参数化行动: `partial_row/shift_place/add_partial_rows/recompute/replace` 全部保留 row/column/factor/place/carry 参数。
- 奖惩闭环: 正确奖励、错误惩罚、修订后奖励均在行动提交之后进入状态场。
- 经验包边界: v10 保存过程、反馈、修订和曲线，不保存题目答案表。

因此，Math-10 证明的是“AP 能把已有积木组合成受控两位数乘法竖式过程”，不是“AP 内置了一个乘法答案器”。

## 小白解释

可以把 Math-10 理解成这样:

孩子已经会乘法表，也会写部分积。现在它开始真正列两位数乘法竖式。比如 `62 x 45`，它先算 `62 x 5 = 310`，再算 `62 x 4 = 248`，因为这个 4 在十位，所以写成 `2480`，最后把 `310 + 2480` 加起来得到 `2790`。

有时候它会手滑，比如部分积进位错了或相加时漏了 carry。它会回头读自己的草稿，产生不确定或违和，触发局部重算，重算后把错误结果替换掉。这个过程比只给一个答案更像人类学习数学。

## 验收命令

已通过:

```powershell
python scripts\run_math10_two_digit_vertical_multiplication.py
python -m py_compile experiments\math10_two_digit_vertical_multiplication.py scripts\run_math10_two_digit_vertical_multiplication.py tests\test_math10_two_digit_vertical_multiplication.py
python -m pytest -q tests\test_math10_two_digit_vertical_multiplication.py
python -m pytest -q tests\test_p1m1_skill_scaffold_protocol_v2.py tests\test_p1m2_cognitive_feeling_factory.py tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py tests\test_math8_multi_digit_random_retention.py tests\test_math9_multiplication_bricks.py tests\test_math10_two_digit_vertical_multiplication.py
```

验收结果:

```text
Math-10 single tests: 6 passed, 1 legacy audioop warning
Math-0..Math-10 regression: 76 passed, 1 legacy audioop warning
```

内容审计:

```text
密钥/坏编码/mojibake 扫描: 无命中
经验包禁用答案注入字段扫描: 无命中
```

## 边界

Math-10 仍不证明:

- 任意多位乘法已经稳定。
- 两位数乘法在长随机题流中已经稳定保持。
- 除法竖式已经掌握。
- 应用题语言理解已经掌握。
- 完整小学数学全部完成。

它证明的是:

- AP 能在 teacher-off 下组合 Math-8/9 的积木完成受控两位数乘法竖式。
- 中间过程是白箱的。
- 错误可以通过回读、局部重算和替换修订。
- 奖惩后置、行动反馈、认知感受和参数化行动闭环仍然保留。

## 下一步建议

下一步建议 Math-11: 两位数乘法竖式随机保持曲线。

原因:

- Math-10 已证明受控组合过程可行。
- 还需要像 Math-8 那样做更长随机题流，观察 first-correct 是否继续提升、revision 是否继续下降。
- 通过 Math-11 后，才能更有把握地说“两位数乘法竖式技能已经稳定保持”。
