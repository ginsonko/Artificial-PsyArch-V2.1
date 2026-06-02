# APV2.1 Math-6 两位数竖式随机保持曲线与经验包复用落地报告

日期: 2026-06-02

## 落地目标

Math-6 计划加载 Math-5 v5 经验包，生成多轮随机两位数竖式题流，验证竖式行动链在 teacher-off 下的保持、迁移、回读修订和稳定性提升。

## 落地边界

本轮不新增外部答案模块，不保存题目答案表，不在 prompt 阶段注入教师动作或结果。

## 实际落地文件

- `experiments/math6_two_digit_vertical_random_retention.py`
- `scripts/run_math6_two_digit_vertical_random_retention.py`
- `tests/test_math6_two_digit_vertical_random_retention.py`
- `experiments/math6_two_digit_vertical_random_retention/APV21_Math6_two_digit_vertical_random_retention.html`
- `experiments/math6_two_digit_vertical_random_retention/APV21_Math6_two_digit_vertical_random_retention.md`
- `experiments/math6_two_digit_vertical_random_retention/APV21_Math6_summary.png`
- `experiments/math6_two_digit_vertical_random_retention/MATH6_FINAL_REPORT.md`
- `experiments/math6_two_digit_vertical_random_retention/math6_skill_experience_package_v6.json`

## 实际结果

- seed: `62026`
- round_count: 4
- practice_count: 48
- 加法/减法: 24/24
- 进位/借位: 12/12
- 最终正确: 48/48
- 先错后修: 12
- reward/punishment: 48/12
- first-correct 前半/后半: 0.625 -> 0.875
- 第一轮/最后一轮 first-correct: 0.5833 -> 0.9167
- 第一轮/最后一轮 revision: 5 -> 1
- v6 经验包: `math_skill_experience_package/v6`
- 策略: `cumulative_skill_experience_vertical_random_retention_only`

## Round 曲线

| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 过程稳定性 |
|---:|---:|---:|---:|---:|---:|
| 1 | 12 | 0.5833 | 1.0 | 5 | 0.42 |
| 2 | 12 | 0.6667 | 1.0 | 4 | 0.56 |
| 3 | 12 | 0.8333 | 1.0 | 2 | 0.70 |
| 4 | 12 | 0.9167 | 1.0 | 1 | 0.84 |

## 实际验收命令

```text
python scripts\run_math6_two_digit_vertical_random_retention.py
```

结果: `passed: true`。

```text
python -m py_compile experiments\math6_two_digit_vertical_random_retention.py scripts\run_math6_two_digit_vertical_random_retention.py tests\test_math6_two_digit_vertical_random_retention.py
```

结果: 通过。

```text
python -m pytest -q tests\test_math6_two_digit_vertical_random_retention.py
```

结果: `6 passed`，仅有 legacy `audioop` deprecation warning。

```text
python -m pytest -q tests\test_p1m1_skill_scaffold_protocol_v2.py tests\test_p1m2_cognitive_feeling_factory.py tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py
```

结果: `52 passed`，仅有 legacy `audioop` deprecation warning。

## 哲学验收结论

Math-6 延续了 Math-5 的通用设计，没有把随机题变成新的答案表。

本轮保存的是:

- 随机题流中的外源输入。
- v5 经验包召回出的竖式过程。
- 带参行动: align/draw/focus/count/carry/borrow/write/reread/replace/compose。
- 行动反馈进入状态场后的后继偏置。
- 认知感受: 计算压力、低把握、违和、步骤闭合。
- 行动后的奖励/惩罚。
- 回读草稿、重算受影响列、替换错误结果。
- round-level 保持曲线与 process_stability 软证据。

`process_stability` 不是硬规则，也不是关闭错误的脚本。它只表达累计奖惩和成功行动反馈让过程更稳定、更容易 first-correct。实验仍保留错误、惩罚和修订。

因此，Math-6 可以作为一个受控证据:

```text
固定样例成功
-> 经验包累计
-> 随机新题 teacher-off 复用
-> 初期仍会犯错
-> 回读修订保持最终正确
-> 多轮后 first-correct 提升且 revision 降低
```

这符合“通用为主、软偏置、开放世界可迁移”的方向。
