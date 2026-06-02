# APV2.1 Math-7 多位数竖式跨列传播与列处理链落地报告

日期: 2026-06-02

## 落地目标

Math-7 计划加载 Math-6 v6 经验包，验证同一竖式列处理链能否参数化扩展到三位数、四位数，并处理多列进位、连续借位和跨零借位。

## 落地边界

本轮不新增题库答案模块，不在 teacher-off prompt 阶段注入答案或动作偏置，不把多位数写成不可审计硬脚本。

## 实际落地文件

- `experiments/math7_multi_digit_vertical_add_sub.py`
- `scripts/run_math7_multi_digit_vertical_add_sub.py`
- `tests/test_math7_multi_digit_vertical_add_sub.py`
- `experiments/math7_multi_digit_vertical_add_sub/APV21_Math7_multi_digit_vertical_add_sub.html`
- `experiments/math7_multi_digit_vertical_add_sub/APV21_Math7_multi_digit_vertical_add_sub.md`
- `experiments/math7_multi_digit_vertical_add_sub/APV21_Math7_summary.png`
- `experiments/math7_multi_digit_vertical_add_sub/MATH7_FINAL_REPORT.md`
- `experiments/math7_multi_digit_vertical_add_sub/math7_skill_experience_package_v7.json`

## 实际结果

- practice_count: 16
- 加法/减法: 8/8
- 三位数/四位数: 7/9
- 多列传播题: 10
- 跨零借位题: 3
- 最终正确: 16/16
- 先错后修: 9
- reward/punishment: 16/9
- v7 经验包: `math_skill_experience_package/v7`
- 策略: `cumulative_skill_experience_multi_digit_vertical_column_chain_only`

## 典型能力点

本轮验证了:

- 同一列处理链从两位数扩展到 3/4 位。
- 加法中 `propagate_carry(from_column=N, to_column=N+1)` 可以跨多列传播。
- 减法中 `propagate_borrow(from_column=N+1, to_column=N)` 可以连续传播。
- 跨零借位不被当成单步魔法，而是多个 borrow feedback 进入状态场。
- 草稿回读仍然作为外部工作记忆参与修订。
- 错例通过 punishment -> reread -> recompute -> replace -> reward 修正。

## 实际验收命令

```text
python scripts\run_math7_multi_digit_vertical_add_sub.py
```

结果: `passed: true`。

```text
python -m py_compile experiments\math7_multi_digit_vertical_add_sub.py scripts\run_math7_multi_digit_vertical_add_sub.py tests\test_math7_multi_digit_vertical_add_sub.py
```

结果: 通过。

```text
python -m pytest -q tests\test_math7_multi_digit_vertical_add_sub.py
```

结果: `6 passed`，仅有 legacy `audioop` deprecation warning。

```text
python -m pytest -q tests\test_p1m1_skill_scaffold_protocol_v2.py tests\test_p1m2_cognitive_feeling_factory.py tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py
```

结果: `58 passed`，仅有 legacy `audioop` deprecation warning。

## 哲学验收结论

Math-7 没有把多位数计算写成题库答案表。

本轮保存的是:

- `column_index` / `place_value` 参数化列处理。
- `place_value::hundreds` 与 `place_value::thousands` 扩展材料。
- `action_chain::repeat_column_until_highest_place` 软后继偏置。
- `propagate_carry` 与 `propagate_borrow` 跨列行动反馈。
- 回读多位数竖式草稿。
- 错误后的局部/链式重算与替换。
- 正确、错误、修订正确后的奖惩反馈。

`repeat_column_chain` 不是硬循环调度器。它只是从两位数竖式经验和随机保持经验中抽出的可复用过程 SA。真正执行时，每一列仍然通过状态场、行动反馈、认知感受、奖惩和参数化行动闭环推进。

因此，本轮可以作为“通用过程跨参数空间迁移”的受控证据:

```text
两位数列处理链
-> 参数化 column_index/place_value
-> 三位/四位多列执行
-> carry/borrow 跨列传播
-> 草稿回读与局部修订
-> v7 经验包累计
```

这符合“通用为主、开放世界技能可迁移”的方向。
