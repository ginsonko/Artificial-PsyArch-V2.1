# ColdSave Math-18 落地报告

## 落地计划

Math-18 将新增两位数除数局部估商/试商/调商实验模块、运行脚本、pytest 验收和展示产物。它继承 Math-17 经验包, 输出 v18 技能经验包。

## 关键实现点

- 题流: 8 轮, 每轮 10 题, 覆盖普通估商、过大调小、过小调大、零商位、高压力接近边界。
- 输入: 局部 `current_prefix / divisor`, 而不是完整两位数除法题答案。
- 行动链: `estimate_quotient_digit -> trial_multiply -> compare_product_to_prefix -> adjust_digit -> check_remainder_boundary`。
- 修订分流:
  - 提交前: 回读试乘后发现乘回过大或余数仍大于等于除数, 自行调商。
  - 提交后: 惩罚反馈不携带正确商位, 只触发重跑试乘比较链。
- 经验包: 只保存过程、调商、反馈、认知感受和曲线摘要。

## 待验收

```powershell
python scripts\run_math18_two_digit_divisor_trial_adjust.py
python -m pytest -q tests\test_math18_two_digit_divisor_trial_adjust.py
python -m pytest -q tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py tests\test_math8_multi_digit_random_retention.py tests\test_math9_multiplication_bricks.py tests\test_math10_two_digit_vertical_multiplication.py tests\test_math11_two_digit_multiplication_random_retention.py tests\test_math12_three_by_two_vertical_multiplication.py tests\test_math13_three_by_two_random_retention.py tests\test_math14_division_prebricks.py tests\test_math15_one_digit_vertical_division.py tests\test_math16_one_digit_division_random_retention.py tests\test_math17_zero_quotient_long_division.py tests\test_math18_two_digit_divisor_trial_adjust.py
```

## 实际验收结果

- `python scripts\run_math18_two_digit_divisor_trial_adjust.py`: passed = true。
- Math-18 数据: 80 道新随机 teacher-off 局部试商题, 8 轮。
- 覆盖: 调小样本 23, 调大样本 13, 零商位样本 8, 高压力样本 38。
- 最终正确: 80/80。
- 首次正确: 前半 0.375 -> 后半 0.775; 第一轮 0.3 -> 最后一轮 0.9。
- 修订: 共 34 次; 17 次提交前由回读/试乘/比较/余数边界自修, 17 次提交后由无答案 payload 的惩罚反馈触发重跑试商链。
- 提交正确: 63/80。
- 经验包: `experiments\math18_two_digit_divisor_trial_adjust\math18_skill_experience_package_v18.json`。
- `python -m pytest -q tests\test_math18_two_digit_divisor_trial_adjust.py`: 5 passed, 1 legacy `audioop` warning。
- Math-0 到 Math-18 链路回归: 108 passed, 1 legacy `audioop` warning。
- 产物审计: HTML / Markdown / JSON / final report / experience package / 1280x720 RGB PNG 全部存在; 未发现 API key 前缀模式、坏编码标记或禁用查询表术语。

## 结论

Math-18 通过。它证明 APV2.1 可以把两位数除数除法进一步拆成可迁移的局部试商调商积木: 先估商, 再试乘, 再通过乘回比较和余数边界调整。当前仍是前置积木实验, 不宣称完整两位数除法竖式已经完成; 下一步应进入 Math-19, 把该积木接入完整两位数除法竖式链条。
