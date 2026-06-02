# APV2.1 Math-8 多位数随机保持曲线与跨列技能稳定性落地报告

日期: 2026-06-02

## 落地目标

Math-8 计划加载 Math-7 v7 经验包，生成多轮随机 3/4 位竖式题流，验证多位数列处理链在 teacher-off 下的保持、迁移、回读修订和稳定化趋势。

## 落地边界

本轮不新增题库答案模块，不在 teacher-off prompt 阶段注入答案或动作偏置，不把随机保持曲线写成硬规则。

## 实际落地

已落地文件:

- `experiments/math8_multi_digit_random_retention.py`
- `scripts/run_math8_multi_digit_random_retention.py`
- `tests/test_math8_multi_digit_random_retention.py`
- `experiments/math8_multi_digit_random_retention/math8_multi_digit_random_retention_latest.json`
- `experiments/math8_multi_digit_random_retention/APV21_Math8_multi_digit_random_retention.html`
- `experiments/math8_multi_digit_random_retention/APV21_Math8_multi_digit_random_retention.md`
- `experiments/math8_multi_digit_random_retention/APV21_Math8_summary.png`
- `experiments/math8_multi_digit_random_retention/MATH8_FINAL_REPORT.md`
- `experiments/math8_multi_digit_random_retention/math8_skill_experience_package_v8.json`

Math-8 加载 Math-7 v7 经验包，输出 v8 经验包:

```text
schema_id: math_skill_experience_package/v8
policy: cumulative_skill_experience_multi_digit_random_retention_only
source_schema_id: math_skill_experience_package/v7
```

## 关键设计修正

首次运行暴露出一个材料覆盖问题: 随机题流虽然能跑通，但加法和三位题覆盖不足，跨零借位样本也不够清晰。修正时没有改竖式求解器、修订逻辑、奖惩逻辑或答案判断逻辑，只调整随机练习材料分布:

- 每 round 维持 10 道题。
- 加法/减法保持 5/5。
- 三位/四位保持 5/5。
- 三位加法限制为不溢出四位，避免输入覆盖被最终结果位数吞掉。
- 四位跨零借位采样保证能产生连续借位链，便于观察 `propagate_borrow`。

这个修正等价于老师安排练习册时确保每种难点都练到，不等价于给答案或写死成功。

## 实验结果

固定 seed:

```text
82026
```

最终摘要:

```text
passed: true
round_count: 4
practice_count: 40
add/subtract: 20/20
three/four digit: 20/20
multi propagation: 27
cross-zero borrow: 5
final correct: 40/40
revision count: 12
reward count: 40
punishment count: 12
first-half first-correct: 0.55
second-half first-correct: 0.85
round-1 first-correct: 0.50
round-4 first-correct: 0.90
round-1 revision: 5
round-4 revision: 1
```

Round 曲线:

| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 稳定性 |
|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 0.50 | 1.00 | 5 | 0.36 |
| 2 | 10 | 0.60 | 1.00 | 4 | 0.52 |
| 3 | 10 | 0.80 | 1.00 | 2 | 0.68 |
| 4 | 10 | 0.90 | 1.00 | 1 | 0.84 |

## 哲学符合性

Math-8 保持以下 APV2.1 哲学边界:

- 通用为主: 复用 Math-7 的多位数列处理链，不新增题目答案表。
- all-SA: 随机题、列、位值、行动、行动反馈、carry/borrow、认知感受、奖惩都可以作为状态场材料。
- teacher-off: 每道随机题 prompt 阶段 `state_items=[]`、`action_biases=[]`、`feedback={}`。
- 参数化行动: `move/write/propagate/recompute/replace` 均保留 column/place/carry/borrow 参数，不退化成裸行动节点。
- 奖惩闭环: 正确奖励、错误惩罚、修订后奖励都发生在行动提交之后，不提前提供答案。
- 保持曲线: `process_stability` 是累计反馈形成的软稳定性证据，不是强制脚本。

因此，Math-8 不是证明“AP 被写死会算这些题”，而是证明“已有多位数竖式技能在随机新题流里可以保持、出错、回读、修订，并在练习中逐渐稳定”。

## 小白解释

可以把 Math-8 理解成这样:

一个孩子前面已经学会了三四位加减法的竖式方法。现在老师不给提示，只连续出 40 道新题。孩子一开始会手滑，可能进位漏掉、借位链没处理完整；但它会回头读自己写的过程，发现不对，重算并改掉。练习到后面，它第一次就写对的比例越来越高，需要回头修的次数越来越少。

这里最重要的不是 40/40 全对，而是过程证据:

- 题目不是 Math-7 固定旧题。
- 错题有惩罚反馈。
- 修对后有奖励反馈。
- 每道题都有多 tick 的列处理过程。
- 后期首次正确率提高。
- 后期修订次数下降。

这比只输出一个答案更接近人类学习计算技能的过程。

## 验收命令

已通过:

```powershell
python scripts\run_math8_multi_digit_random_retention.py
python -m py_compile experiments\math8_multi_digit_random_retention.py scripts\run_math8_multi_digit_random_retention.py tests\test_math8_multi_digit_random_retention.py
python -m pytest -q tests\test_math8_multi_digit_random_retention.py
python -m pytest -q tests\test_p1m1_skill_scaffold_protocol_v2.py tests\test_p1m2_cognitive_feeling_factory.py tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py tests\test_math8_multi_digit_random_retention.py
```

验收结果:

```text
Math-8 single tests: 6 passed, 1 legacy audioop warning
Math-0..Math-8 regression: 64 passed, 1 legacy audioop warning
```

内容审计:

```powershell
# 扫描密钥前缀、问号乱码、替换字符和常见 mojibake 中文乱码。
# 扫描经验包和 latest JSON 中是否含题库答案表、教师答案、答案参数、答案注入等禁用字段。
```

结果:

- 密钥/坏编码扫描无命中。
- 经验包禁用答案表术语无命中。
- JSON 中只出现验收条件名 `no_lookup_or_teacher_answer_terms_in_package: true`，不是答案注入字段。

## 边界

Math-8 仍不证明:

- 任意位数无上限。
- 已掌握乘法竖式。
- 已掌握除法竖式。
- 已掌握完整小学数学。

但它把 Math-7 的“固定多位数竖式会做”推进到“随机多位数题流中能保持并稳定化”，这是继续做乘法表、乘法竖式和更长数学技能包之前很关键的一步。

## 下一步建议

下一步建议 Math-9: 乘法表与乘法竖式前置积木。

原因:

- 加减竖式列链已经在随机题流中稳定。
- 小学乘法需要先把乘法表、重复加法、位值平移、部分积相加等积木教出来。
- 仍应保持 teacher-off、奖惩后置、经验包累计、无答案表的边界。
