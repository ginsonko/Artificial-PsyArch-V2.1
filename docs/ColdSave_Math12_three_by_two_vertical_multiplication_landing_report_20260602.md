# APV2.1 Math-12 三位数乘两位数竖式扩展落地报告

日期: 2026-06-02

## 落地目标

Math-12 加载 Math-11 v11 经验包，验证 APV2.1 能否把两位数乘法竖式链自然扩展到三位数乘两位数，并在 teacher-off 随机题流中保持回读、修订、奖惩闭环。

## 已落地文件

- `experiments/math12_three_by_two_vertical_multiplication.py`
- `scripts/run_math12_three_by_two_vertical_multiplication.py`
- `tests/test_math12_three_by_two_vertical_multiplication.py`
- `experiments/math12_three_by_two_vertical_multiplication/math12_three_by_two_vertical_multiplication_latest.json`
- `experiments/math12_three_by_two_vertical_multiplication/APV21_Math12_three_by_two_vertical_multiplication.html`
- `experiments/math12_three_by_two_vertical_multiplication/APV21_Math12_three_by_two_vertical_multiplication.md`
- `experiments/math12_three_by_two_vertical_multiplication/APV21_Math12_summary.png`
- `experiments/math12_three_by_two_vertical_multiplication/MATH12_FINAL_REPORT.md`
- `experiments/math12_three_by_two_vertical_multiplication/math12_skill_experience_package_v12.json`

## 哲学边界

本轮不新增外部乘法答案器，不在 teacher-off prompt 阶段注入答案、部分积或下一步动作提示。v12 经验包保存的是三位数乘两位数的过程、行动反馈、修订和 round 曲线，而不是题目答案表。

实际验收结果以运行 `scripts/run_math12_three_by_two_vertical_multiplication.py` 和 pytest 输出为准。
