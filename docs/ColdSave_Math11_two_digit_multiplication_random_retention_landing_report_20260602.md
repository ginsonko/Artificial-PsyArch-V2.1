# APV2.1 Math-11 两位数乘法竖式随机保持曲线落地报告

日期: 2026-06-02

## 落地目标

Math-11 加载 Math-10 v10 经验包，生成更长的两位数乘法随机题流，验证 APV2.1 的两位数乘法竖式技能是否能在 teacher-off 条件下随练习出现保持曲线。

## 已落地文件

- `experiments/math11_two_digit_multiplication_random_retention.py`
- `scripts/run_math11_two_digit_multiplication_random_retention.py`
- `tests/test_math11_two_digit_multiplication_random_retention.py`
- `experiments/math11_two_digit_multiplication_random_retention/math11_two_digit_multiplication_random_retention_latest.json`
- `experiments/math11_two_digit_multiplication_random_retention/APV21_Math11_two_digit_multiplication_random_retention.html`
- `experiments/math11_two_digit_multiplication_random_retention/APV21_Math11_two_digit_multiplication_random_retention.md`
- `experiments/math11_two_digit_multiplication_random_retention/APV21_Math11_summary.png`
- `experiments/math11_two_digit_multiplication_random_retention/MATH11_FINAL_REPORT.md`
- `experiments/math11_two_digit_multiplication_random_retention/math11_skill_experience_package_v11.json`

## 哲学边界

本轮不新增外部乘法答案器，不在 teacher-off prompt 阶段注入答案、部分积或下一步动作提示。v11 经验包保存的是随机保持过程、行动反馈、修订和 round 曲线，而不是题目答案表。

实际验收结果以运行 `scripts/run_math11_two_digit_multiplication_random_retention.py` 和 pytest 输出为准。
