# ColdSave Math-17 落地报告

## 落地计划

Math-17 将新增一个独立实验模块、运行脚本、pytest 验收和展示材料。它继承 Math-16 的经验包，并输出 v17 技能经验包。

## 关键实现点

- 题流：8 轮，每轮 10 题，包含中间零商位、双零桥接、普通长除法和高压力有余数题。
- 行动链：继续使用一位数除数竖式除法的参数化行动链。
- 零商位材料：记录 `preserve_zero_quotient_place`、`zero_place_pressure`、`place_value_gap`。
- 修订分流：
  - 提交前：回读和反向验算发现不闭合，插入缺失零商位。
  - 提交后：惩罚反馈不携带正确结果，只触发重算链和位值保持偏置。
- 报告：输出面向小白的解释、典型案例、轮次曲线和哲学护栏。

## 待验收

代码落地后运行：

```powershell
python scripts\run_math17_zero_quotient_long_division.py
python -m pytest -q tests\test_math17_zero_quotient_long_division.py
python -m pytest -q tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_vertical_add_sub_prebricks.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py tests\test_math8_multi_digit_random_retention.py tests\test_math9_multiplication_bricks.py tests\test_math10_two_digit_vertical_multiplication.py tests\test_math11_two_digit_multiplication_random_retention.py tests\test_math12_three_by_two_vertical_multiplication.py tests\test_math13_three_by_two_random_retention.py tests\test_math14_division_prebricks.py tests\test_math15_one_digit_vertical_division.py tests\test_math16_one_digit_division_random_retention.py tests\test_math17_zero_quotient_long_division.py
```

## 实际验收结果

- `python scripts\run_math17_zero_quotient_long_division.py`: passed = true。
- Math-17 数据: 80 道新随机 teacher-off 题, 8 轮, 48 道零商位题, 71 道高压力题。
- 最终正确: 80/80。
- 首次正确: 前半 0.2 -> 后半 0.725; 第一轮 0.1 -> 最后一轮 0.9。
- 漏 0: 共 28 次; 12 次提交前由回读/验算/位值缺口自修, 16 次提交后由无答案 payload 的惩罚反馈触发重算修订。
- 修订: 第一轮 9 次 -> 最后一轮 1 次。
- 经验包: `experiments\math17_zero_quotient_long_division\math17_skill_experience_package_v17.json`。
- `python -m pytest -q tests\test_math17_zero_quotient_long_division.py`: 5 passed, 1 legacy `audioop` warning。
- Math-0 到 Math-17 链路回归: 103 passed, 1 legacy `audioop` warning。
- 产物审计: HTML / Markdown / JSON / final report / experience package / 1280x720 RGB PNG 全部存在; 未发现 API key 前缀模式、坏编码标记或禁用查询表术语。

## 结论

Math-17 通过。它证明一位数除数竖式除法链条已经可以扩展到更长被除数和中间零商位这种更像儿童学习难点的结构压力场景。当前证据仍然是受控实验, 不宣称完整小学除法全部完成; 下一步应进入 Math-18, 准备两位数除数所需的估商、试商和调商积木。
