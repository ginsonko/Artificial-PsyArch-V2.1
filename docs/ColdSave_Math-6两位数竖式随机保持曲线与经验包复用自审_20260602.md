# APV2.1 Math-6 两位数竖式随机保持曲线与经验包复用自审

日期: 2026-06-02

## 自审结论

Math-6 的方向符合 APV2.1 当前哲学: 它把 Math-5 的竖式过程放入更长随机题流中，观察经验包复用和行动反馈链稳定性，而不是新增一个“数学答案模块”。

## 风险 1: 随机题其实是伪随机题库

风险:

如果随机题被手工列死，实验就会退化成另一组固定样例。

缓解:

- 使用固定 seed 生成题目，保证可复现但不是手工答案表。
- 检查 Math-6 题目中大多数不在 Math-5 固定样例里。
- v6 包只保存过程、反馈和修订，不保存题目到答案的查表字段。

## 风险 2: 稳定性提升被写成硬规则

风险:

如果后几轮强行不给 slip，就像外部脚本调参，不像学习。

缓解:

- 将 `process_stability` 解释为累计反馈后的软稳定性材料。
- slip 倾向同时受 round、进位/借位复杂度、工作记忆负荷影响。
- 即使后期稳定性更高，仍保留潜在 slip 和回读修订机制。
- 通过报告说明这只是受控实验中的可审计近似，不是最终开放世界机制。

## 风险 3: Teacher-off 被破坏

风险:

随机题如果在 prompt 阶段给动作参数或正确答案，就破坏教育退火。

缓解:

- 每题 `teacher_off_signal` 必须等于 `{"state_items": [], "action_biases": [], "feedback": {}}`。
- reward/punishment 只在提交后产生。
- 禁止包内出现 `teacher_answer`、`answer_param`、`lookup_answer` 等字段。

## 风险 4: 过度宣称

Math-6 通过后只能说:

- 两位数竖式过程链可以在随机受控题流中复用。
- first-correct 稳定性有提升趋势。
- 错误后能通过回读、重算、替换修正。
- 经验包可以累计随机保持经验。

不能说:

- 已经掌握小学数学。
- 已经能做任意位数。
- 已经能开放世界自学所有技能。
- 已经证明 AGI。

## 关键哲学判断

随机保持曲线应该被看成“经验适用性与行动后果预测逐渐稳定”的证据，而不是“规则命中率”的证据。

AP 的优势不在于写死加减法公式，而在于:

```text
可感知题目
-> 可召回过程
-> 可执行带参行动
-> 可观察草稿
-> 可回读自身输出
-> 可用奖惩修正行动后果预测
-> 可把稳定过程压成技能经验包
```

这条链条未来可以迁移到桌宠、桌面操作、游戏、画画、具身控制等场景。

## 验收命令

```text
python scripts\run_math6_two_digit_vertical_random_retention.py
python -m py_compile experiments\math6_two_digit_vertical_random_retention.py scripts\run_math6_two_digit_vertical_random_retention.py tests\test_math6_two_digit_vertical_random_retention.py
python -m pytest -q tests\test_math6_two_digit_vertical_random_retention.py
python -m pytest -q tests\test_p1m1_skill_scaffold_protocol_v2.py tests\test_p1m2_cognitive_feeling_factory.py tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py
```
