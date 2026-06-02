# ColdSave Math-20 落地报告

## 落地计划

Math-20 新增两位数除数竖式随机保持曲线实验、运行脚本、pytest 验收和展示产物。它继承 Math-19 v19 经验包, 输出 v20 累计经验包。

## 关键实现点

- 题流: 10 轮, 每轮 12 题, 共 120 道新随机题。
- 能力来源: v19 两位数除数竖式除法经验包。
- 行动链: `bring_down -> trial_adjust -> multiply_back -> subtract -> boundary_check -> reread -> reverse_check -> submit`。
- 修订分流:
  - 提交前: 回读和反向验算触发局部重算。
  - 提交后: 惩罚反馈不携带答案, 只触发重跑完整链。
- 经验包: 保存随机保持过程、反馈、曲线和修订证据, 不保存答案表。

## 待验收

```powershell
python scripts\run_math20_two_digit_divisor_random_retention.py
python -m pytest -q tests\test_math20_two_digit_divisor_random_retention.py
python -m pytest -q tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py tests\test_math8_multi_digit_random_retention.py tests\test_math9_multiplication_bricks.py tests\test_math10_two_digit_vertical_multiplication.py tests\test_math11_two_digit_multiplication_random_retention.py tests\test_math12_three_by_two_vertical_multiplication.py tests\test_math13_three_by_two_random_retention.py tests\test_math14_division_prebricks.py tests\test_math15_one_digit_vertical_division.py tests\test_math16_one_digit_division_random_retention.py tests\test_math17_zero_quotient_long_division.py tests\test_math18_two_digit_divisor_trial_adjust.py tests\test_math19_two_digit_divisor_vertical_division.py tests\test_math20_two_digit_divisor_random_retention.py
```

## 已验收

2026-06-02 已完成 Math-20 落地与验收。

- `python scripts\run_math20_two_digit_divisor_random_retention.py`: passed true。
- 题流: 120 题 / 10 轮, 全部为新随机题, 不复用 Math-19 固定提示。
- 覆盖: 零商位 42, 三位商 72, 有余数 89, 整除 31, 高压力 77。
- 正确性: 最终正确 120/120; 提交正确 106/120; 首次正确 89/120。
- 学习趋势: first-correct 前半 0.5833 -> 后半 0.9; 第一轮 0.4167 -> 最后一轮 0.9167。
- 修订: 总修订 31, 提交前回读/重算自修 17, 提交后惩罚触发重跑 14。
- 过程证据: 竖式步骤 522, 嵌入式试商调商 312, 乘回 312, 相减 312, 反向验算 240, 余数边界检查 240。
- 奖惩: reward 120, punishment 14; punishment feedback 的 `answer_payload` 为空。
- `python -m py_compile experiments\math20_two_digit_divisor_random_retention.py scripts\run_math20_two_digit_divisor_random_retention.py`: 通过。
- `python -m pytest -q tests\test_math20_two_digit_divisor_random_retention.py`: 5 passed, 1 warning。
- Math-0 到 Math-20 全链条回归: 118 passed, 1 warning。
- warning 为 `legacy_apv2\sensors\hearing_sensor_v1.py` 的 `audioop` Python 3.13 deprecation warning, 与本轮 Math-20 无关。

## 产物

- `experiments\math20_two_digit_divisor_random_retention\APV21_Math20_two_digit_divisor_random_retention.html`
- `experiments\math20_two_digit_divisor_random_retention\APV21_Math20_two_digit_divisor_random_retention.md`
- `experiments\math20_two_digit_divisor_random_retention\MATH20_FINAL_REPORT.md`
- `experiments\math20_two_digit_divisor_random_retention\APV21_Math20_summary.png`
- `experiments\math20_two_digit_divisor_random_retention\math20_two_digit_divisor_random_retention_latest.json`
- `experiments\math20_two_digit_divisor_random_retention\math20_skill_experience_package_v20.json`

## 结论与边界

Math-20 证明了两位数除数竖式除法已经从 Math-19 的“组合能跑通”推进到“更长随机题流中可保持并趋稳”。它仍保持 teacher-off 输入为空、后置奖惩无答案 payload、经验包保存过程而非答案表的哲学边界。

边界是: 本轮仍是受控小学数学计算场景。它还没有覆盖应用题语义理解、小数除法、分数、单位换算和开放世界数学任务。下一步建议 Math-21: 除法应用题和验算式书写。
