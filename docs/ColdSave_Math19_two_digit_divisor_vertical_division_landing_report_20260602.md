# ColdSave Math-19 落地报告

## 落地计划

Math-19 新增完整两位数除数竖式除法组合实验、运行脚本、pytest 验收和展示产物。它继承 Math-18 经验包, 输出 v19 技能经验包。

## 关键实现点

- 题流: 7 轮, 每轮 10 题, 覆盖两位商、三位商、整除、有余数、零商位和高压力调商。
- 行动链: `bring_down -> trial_adjust -> multiply_back -> subtract -> boundary_check -> reread -> reverse_check -> submit`。
- 修订分流:
  - 提交前: 回读竖式和反向验算发现不闭合, 局部重跑试商/相减链。
  - 提交后: 惩罚反馈不携带正确答案, 只触发重跑完整竖式链。
- 经验包: 保存过程、局部调商、余数边界、回读修订和反馈曲线, 不保存按题目查答案表。

## 待验收

```powershell
python scripts\run_math19_two_digit_divisor_vertical_division.py
python -m pytest -q tests\test_math19_two_digit_divisor_vertical_division.py
python -m pytest -q tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py tests\test_math8_multi_digit_random_retention.py tests\test_math9_multiplication_bricks.py tests\test_math10_two_digit_vertical_multiplication.py tests\test_math11_two_digit_multiplication_random_retention.py tests\test_math12_three_by_two_vertical_multiplication.py tests\test_math13_three_by_two_random_retention.py tests\test_math14_division_prebricks.py tests\test_math15_one_digit_vertical_division.py tests\test_math16_one_digit_division_random_retention.py tests\test_math17_zero_quotient_long_division.py tests\test_math18_two_digit_divisor_trial_adjust.py tests\test_math19_two_digit_divisor_vertical_division.py
```

## 已验收

2026-06-02 已完成 Math-19 落地与验收。

- `python scripts\run_math19_two_digit_divisor_vertical_division.py`: passed true。
- 题流: 70 题 / 7 轮, 全部为新随机题, 不复用 Math-18 固定提示。
- 覆盖: 零商位 20, 三位商 41, 有余数 55, 整除 15, 高压力 43。
- 正确性: 最终正确 70/70; 提交正确 57/70; 首次正确 42/70。
- 学习趋势: first-correct 前半 0.3714 -> 后半 0.8286; 第一轮 0.3 -> 最后一轮 0.9。
- 修订: 总修订 28, 提交前回读/重算自修 15, 提交后惩罚触发重跑 13。
- 过程证据: 竖式步骤 307, 嵌入式试商调商 181, 乘回 181, 相减 181, 反向验算 140, 余数边界检查 140。
- 奖惩: reward 70, punishment 13; punishment feedback 的 `answer_payload` 为空。
- `python -m py_compile experiments\math19_two_digit_divisor_vertical_division.py scripts\run_math19_two_digit_divisor_vertical_division.py`: 通过。
- `python -m pytest -q tests\test_math19_two_digit_divisor_vertical_division.py`: 5 passed, 1 warning。
- Math-0 到 Math-19 全链条回归: 113 passed, 1 warning。
- warning 为 `legacy_apv2\sensors\hearing_sensor_v1.py` 的 `audioop` Python 3.13 deprecation warning, 与本轮 Math-19 无关。

## 产物

- `experiments\math19_two_digit_divisor_vertical_division\APV21_Math19_two_digit_divisor_vertical_division.html`
- `experiments\math19_two_digit_divisor_vertical_division\APV21_Math19_two_digit_divisor_vertical_division.md`
- `experiments\math19_two_digit_divisor_vertical_division\MATH19_FINAL_REPORT.md`
- `experiments\math19_two_digit_divisor_vertical_division\APV21_Math19_summary.png`
- `experiments\math19_two_digit_divisor_vertical_division\math19_two_digit_divisor_vertical_division_latest.json`
- `experiments\math19_two_digit_divisor_vertical_division\math19_skill_experience_package_v19.json`

## 结论与边界

Math-19 证明了两位数除数竖式除法可以由已有长除法流程和两位数试商调商积木组合出来。它不是答案表, teacher-off 阶段没有答案注入; 修订分为提交前的回读/反向验算自修和提交后的无答案惩罚触发重跑。

边界是: 这仍是受控小学数学场景的完整除法雏形, 还没有宣称小数、分数、单位换算、应用题和开放世界文字理解已经完成。下一步建议 Math-20: 两位数除数竖式随机保持曲线。
