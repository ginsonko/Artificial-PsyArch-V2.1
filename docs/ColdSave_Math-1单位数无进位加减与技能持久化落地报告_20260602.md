# APV2.1 Math-1 单位数无进位加减与技能持久化落地报告

日期: 2026-06-02

## 本轮目标

Math-1 在 Math-0 数字/数量/顺序积木基础上, 验证 APV2.1 是否能:

1. 把加法理解为向后数若干步。
2. 把减法理解为向前数若干步。
3. 把这套基础技能保存成可审计经验包。
4. 在冷启动后不重新教学, 只加载经验包, teacher-off 完成同类新题。

## 落地文件

- 实验模块: `experiments/math1_single_digit_add_sub_persistence.py`
- 运行脚本: `scripts/run_math1_single_digit_add_sub_persistence.py`
- 测试文件: `tests/test_math1_single_digit_add_sub_persistence.py`
- 设计冷保存: `docs/ColdSave_Math-1单位数无进位加减与技能持久化设计_20260602.md`
- 自审冷保存: `docs/ColdSave_Math-1单位数无进位加减与技能持久化自审_20260602.md`
- 落地报告: `docs/ColdSave_Math-1单位数无进位加减与技能持久化落地报告_20260602.md`

运行后生成:

- 展示目录: `experiments/math1_single_digit_add_sub_persistence/`
- JSON: `math1_single_digit_add_sub_persistence_latest.json`
- HTML: `APV21_Math1_single_digit_add_sub_persistence.html`
- Markdown: `APV21_Math1_single_digit_add_sub_persistence.md`
- 摘要图: `APV21_Math1_summary.png`
- 展示报告: `MATH1_FINAL_REPORT.md`
- 技能经验包: `math1_skill_experience_package.json`

## 关键设计

### 1. 经验包只保存过程材料

经验包 schema:

```text
math_skill_experience_package/v1
```

持久化策略:

```text
persisted_skill_experience_process_only
```

允许保存:

- 0-5 数字积木。
- successor/predecessor 边。
- 加法 operation schema: `operation_schema::add_by_count_forward`。
- 减法 operation schema: `operation_schema::subtract_by_count_backward`。
- `action::count_step` 的行动后果经验。
- 训练阶段的过程事件。

禁止保存:

- 题目答案表。
- `teacher_answer`。
- `answer_param`。
- `lookup_answer`。
- teacher-off 行动提示。

### 2. 冷启动不重新教学

冷启动阶段:

- 只加载 `math1_skill_experience_package.json`。
- `training_replayed=False`。
- `teacher_enabled=False`。
- teacher-off 小测中 `state_items/action_biases/feedback` 均为空。

### 3. 解题必须走 count_step

例如 `2 + 3`:

```text
2 -> 3
3 -> 4
4 -> 5
```

例如 `5 - 4`:

```text
5 -> 4
4 -> 3
3 -> 2
2 -> 1
```

每一步都保留:

- direction
- from_digit
- to_digit
- step_index
- operation

## 冷启动 teacher-off 小测

- `1 + 3 = 4`
- `2 + 3 = 5`
- `5 - 3 = 2`
- `3 + 2 = 5`
- `5 - 4 = 1`

这些题不是训练原题, 需要通过持久化技能经验组合完成。

## 验收结果

目标验收项:

- 设计/自审/落地冷保存存在。
- 使用 `Skill Scaffold Protocol v2`。
- 使用 `CognitiveFeelingFactory`。
- 经验包写入磁盘。
- 冷启动不重新训练。
- teacher-off 零教师信号。
- 5 个冷启动小测全部正确。
- count_step 次数等于第二个操作数或减数。
- 三步/四步题计算压力更高。
- 无题目答案表。
- 无教师答案泄漏字段。

## 严谨结论

可以说:

- APV2.1 已经在受控 0-5 范围内展示了基础加减技能雏形。
- 该技能可以被保存成经验包, 冷启动后无需重新教学即可 teacher-off 复用。
- 解题过程不是题库查表, 而是 operation schema + relation traversal + parameterized count_step。

不能说:

- APV2.1 已经掌握完整小学数学。
- APV2.1 已经能稳定做开放随机应用题。
- 当前已经覆盖进位、借位、长算式、乘除法。

## 下一步

建议做 `Math-2`:

- 扩展随机同类题。
- 加入手滑错误和回读重算。
- 检查 teacher-off 下是否能发现算错并修正。
- 再进入进位/借位前, 先把无进位/无借位的随机题和错误修复闭环压实。
