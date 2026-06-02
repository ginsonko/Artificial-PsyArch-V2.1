# APV2.1 Math-8 多位数随机保持曲线与跨列技能稳定性自审

日期: 2026-06-02

## 自审结论

Math-8 是 Math-7 的合理下一步: 把受控多位数样例推进到随机保持曲线。它符合“通用为主、软偏置、开放世界可迁移”的方向。

## 风险 1: 伪随机题库

风险:

如果题目是手写列表，就会退化成新题库。

缓解:

- 用固定 seed 生成，保证可复现但不是手工题库。
- 检查题目与 Math-7 固定样例交集很小。
- v8 包不保存题目到答案的查表字段。

## 风险 2: 后期稳定性被硬写死

风险:

如果最后一轮强制不出错，就不是学习曲线。

缓解:

- slip 倾向同时受 round、位数、carry/borrow 复杂度影响。
- `process_stability` 只作为软证据，不是关闭错误的硬开关。
- 所有错误仍通过回读、重算、替换修正。

## 风险 3: 跨零借位太少

风险:

随机生成可能不足以覆盖跨零借位。

缓解:

- 生成器必须显式混入跨零借位类型，但题目数值仍随机。
- trace 检查 `propagate_borrow` 多次出现。

## 风险 4: 过度宣称

Math-8 通过后只能说:

- 多位数竖式在受控随机题流中表现出保持曲线。
- first-correct 提升，revision 降低，final-correct 保持。
- 多列进位/借位和跨零借位能被回读修订。

不能说:

- 已掌握完整小学数学。
- 已掌握乘法/除法。
- 已证明 AGI。

## 验收命令

```text
python scripts\run_math8_multi_digit_random_retention.py
python -m py_compile experiments\math8_multi_digit_random_retention.py scripts\run_math8_multi_digit_random_retention.py tests\test_math8_multi_digit_random_retention.py
python -m pytest -q tests\test_math8_multi_digit_random_retention.py
python -m pytest -q tests\test_p1m1_skill_scaffold_protocol_v2.py tests\test_p1m2_cognitive_feeling_factory.py tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py tests\test_math8_multi_digit_random_retention.py
```
