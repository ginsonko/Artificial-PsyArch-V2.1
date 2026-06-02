# APV2.1 Math-9 乘法表与乘法竖式前置积木落地报告

日期: 2026-06-02

## 落地目标

Math-9 计划加载 Math-8 v8 经验包，建立乘法表、重复加法验证、位值平移、部分积和部分积相加的前置积木，为 Math-10 两位数乘法竖式准备。

## 落地边界

本轮不新增题库答案模块，不在 teacher-off prompt 阶段注入答案或动作偏置，不宣称完整多位乘法竖式已经稳定。

## 实际落地

已落地文件:

- `experiments/math9_multiplication_bricks.py`
- `scripts/run_math9_multiplication_bricks.py`
- `tests/test_math9_multiplication_bricks.py`
- `experiments/math9_multiplication_bricks/math9_multiplication_bricks_latest.json`
- `experiments/math9_multiplication_bricks/APV21_Math9_multiplication_bricks.html`
- `experiments/math9_multiplication_bricks/APV21_Math9_multiplication_bricks.md`
- `experiments/math9_multiplication_bricks/APV21_Math9_summary.png`
- `experiments/math9_multiplication_bricks/MATH9_FINAL_REPORT.md`
- `experiments/math9_multiplication_bricks/math9_skill_experience_package_v9.json`

Math-9 加载 Math-8 v8 经验包，输出 v9 经验包:

```text
schema_id: math_skill_experience_package/v9
policy: cumulative_skill_experience_multiplication_bricks_only
source_schema_id: math_skill_experience_package/v8
```

## 关键实现

Math-9 被拆成五类前置积木:

1. 乘法事实训练: 1-9 x 1-9 共 81 个事实共现事件。
2. 乘法表 teacher-off 探测: 4 轮、每轮 12 道随机乘法题，共 48 道。
3. 重复加法慢验证: 初次输出错误或把握不足时，使用 `repeat_add(addend, repeat_count)` 慢慢验算。
4. 部分积: 使用 `multiply_each_column_with_carry` 写单行部分积。
5. 位值平移与部分积相加: 使用 `shift_place(value, places)` 和已有加法列链 `repeat_column_until_highest_place`。

这不是完整乘法竖式硬脚本，而是为 Math-10 准备可复用的乘法竖式材料。

## 实验结果

固定 seed:

```text
92026
```

最终摘要:

```text
passed: true
fact_training_count: 81
table_probe_count: 48
hard_fact_count: 9
table_final_correct_count: 48/48
table_revision_count: 12
repeated_addition_verify_count: 12
partial_product/place_shift/partial_sum: 12/6/6
reward_count: 66
punishment_count: 12
first-half first-correct: 0.625
second-half first-correct: 0.875
round-1 first-correct: 0.5833
round-4 first-correct: 0.9167
round-1 revision: 5
round-4 revision: 1
```

Round 曲线:

| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 稳定性 |
|---:|---:|---:|---:|---:|---:|
| 1 | 12 | 0.5833 | 1.0000 | 5 | 0.38 |
| 2 | 12 | 0.6667 | 1.0000 | 4 | 0.53 |
| 3 | 12 | 0.8333 | 1.0000 | 2 | 0.68 |
| 4 | 12 | 0.9167 | 1.0000 | 1 | 0.83 |

## 典型证据

正确快召回样例:

```text
7 x 4
口诀: 四七二十八
first: 28
final: 28
trace: perceive -> recall fact candidate -> derive feelings -> write -> reread -> reward
```

手滑后慢验证样例:

```text
6 x 8
口诀: 六八四十八
first: 40
final: 48
trace: perceive -> recall fact candidate -> derive feelings -> write -> reread -> punishment -> repeat_add verify -> replace -> reward
```

前置乘法竖式积木样例:

```text
23 x 4 -> partial product 92
25 x 9 shifted 1 -> raw 225, shifted 2250
92 + 230 -> partial sum 322
```

这些 trace 能看到:

- 快系统候选召回。
- 认知感受派生。
- 输出候选。
- 回读候选。
- 错误惩罚。
- 重复加法慢验证。
- 替换修订。
- 修订后奖励。
- 部分积/位值平移/部分积相加的带参行动。

## 哲学符合性

Math-9 保持以下 APV2.1 哲学边界:

- 通用为主: 乘法表、重复加法、位值平移、部分积和部分积相加都是可复用积木。
- all-SA: 因子、乘号、乘法短语、数量、重复加法过程、部分积、位值平移、行动反馈、认知感受、奖惩都可以进入状态场。
- soft bias: 乘法事实是后天共现和反馈形成的快召回材料，不是硬规则。
- teacher-off: 随机探测阶段 `state_items=[]`、`action_biases=[]`、`feedback={}`。
- 参数化行动: `repeat_add/shift_place/write_partial_product/add_partial_rows` 均保留 factor/repeat/place/row/column 参数。
- 奖惩闭环: 正确奖励、错误惩罚、修订后奖励均在行动提交之后进入状态场。
- 经验包边界: v9 保存过程、反馈、修订和曲线，不保存外部求解器分发表。

因此，Math-9 证明的是“乘法竖式前置积木已经形成雏形”，不是“完整乘法竖式已被写死”。

## 小白解释

可以把 Math-9 理解成这样:

孩子开始背乘法表。刚开始它有时会把 `6 x 8` 写成 `40` 这种邻近错误，但读回自己的候选后，发现不稳，就退回到重复加法: `8 + 8 + 8 + 8 + 8 + 8 = 48`，然后把结果改成 `48`。练习到后面，它第一次就写对的比例越来越高，需要修订的次数越来越少。

同时，它不是只会一句口诀。它还练了未来乘法竖式需要的结构:

- 单个数位相乘形成部分积。
- 有进位时把 carry 传到下一列。
- 乘十位时进行位值平移。
- 多个部分积再用已有加法列链相加。

所以它更像是在学“怎么算乘法”，而不是只会背一个答案。

## 验收命令

已通过:

```powershell
python scripts\run_math9_multiplication_bricks.py
python -m py_compile experiments\math9_multiplication_bricks.py scripts\run_math9_multiplication_bricks.py tests\test_math9_multiplication_bricks.py
python -m pytest -q tests\test_math9_multiplication_bricks.py
python -m pytest -q tests\test_p1m1_skill_scaffold_protocol_v2.py tests\test_p1m2_cognitive_feeling_factory.py tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py tests\test_math8_multi_digit_random_retention.py tests\test_math9_multiplication_bricks.py
```

验收结果:

```text
Math-9 single tests: 6 passed, 1 legacy audioop warning
Math-0..Math-9 regression: 70 passed, 1 legacy audioop warning
```

内容审计:

```text
密钥/坏编码/mojibake 扫描: 无命中
经验包禁用答案注入字段扫描: 无命中
```

## 边界

Math-9 仍不证明:

- 完整两位数乘法竖式已经稳定。
- 任意位数乘法已经掌握。
- 除法竖式已经掌握。
- 完整小学数学已经掌握。

它证明的是:

- 乘法表可以作为后天经验形成快召回材料。
- 快召回出错时可退回重复加法慢验证。
- 部分积、位值平移和部分积相加已经以白箱带参动作形式进入经验包。
- 这些积木具备继续组合成乘法竖式的基础。

## 下一步建议

下一步建议 Math-10: 两位数乘法竖式 teacher-off 组合实验。

原因:

- Math-8 已有加法列链。
- Math-9 已有乘法表、部分积、位值平移和部分积相加。
- Math-10 可以测试这些积木能否在 teacher-off 下组合成完整两位数乘法竖式，并保留错误、回读、慢验证、修订和奖惩闭环。
