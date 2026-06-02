# APV2.1 Math-0 数字/数量/顺序积木落地报告

日期: 2026-06-02

## 本轮目标

在 P1-M-1 `Skill Scaffold Protocol v2` 和 P1-M-2 `CognitiveFeelingFactory` 之后, 落地第一个数学基础积木实验:

- 训练 0-5 的数字符号。
- 训练 0-5 的视觉数量对象。
- 训练中文读音: 零、一、二、三、四、五。
- 训练 successor/predecessor 顺序关系。
- 训练带参 `action::count_step` 和 `action::write_digit`。
- teacher-off 下只给题目输入, 检查 AP 是否能复用已学积木。

## 落地文件

- 实验模块: `experiments/math0_digit_quantity_sequence_blocks.py`
- 运行脚本: `scripts/run_math0_digit_quantity_sequence_blocks.py`
- 测试文件: `tests/test_math0_digit_quantity_sequence_blocks.py`
- 展示目录: `experiments/math0_digit_quantity_sequence_blocks/`
- JSON: `experiments/math0_digit_quantity_sequence_blocks/math0_digit_quantity_sequence_blocks_latest.json`
- HTML: `experiments/math0_digit_quantity_sequence_blocks/APV21_Math0_digit_quantity_sequence_blocks.html`
- Markdown: `experiments/math0_digit_quantity_sequence_blocks/APV21_Math0_digit_quantity_sequence_blocks.md`
- 摘要图: `experiments/math0_digit_quantity_sequence_blocks/APV21_Math0_summary.png`
- 展示报告: `experiments/math0_digit_quantity_sequence_blocks/MATH0_FINAL_REPORT.md`

## 设计实现

### 1. 通用教育协议

实验使用 `SkillScaffoldProtocolV2Controller`。

训练阶段:

- `strong_scaffold`: 教师展示数字/数量/读音/关系和带参行动。
- `weak_scaffold`: 教师提示减弱。
- `feedback_only`: 教师只给反馈。
- `teacher_off`: 教师零 `state_items/action_biases/feedback`。

### 2. 透明经验结构

实验用 `Math0ExperienceGraph` 保存训练阶段的经验痕迹:

- 数字、数量、视觉点数、中文读音的共同出现关联。
- successor 边。
- predecessor 由 successor 边反向得到。
- count_step 的参数痕迹。

这不是 teacher-off 答案注入。teacher-off 时它只作为已学经验证据被查询, 并且 trace 会标明来源是 `learned_block_association` 或 `relation_traversal`。

### 3. 认知感受

实验使用 `CognitiveFeelingFactory` 输出:

- `feeling::quantity_grasp`
- `feeling::computation_pressure`
- `feeling::step_closure`
- `feeling::uncertainty`
- `feeling::sensory_clarity`

这些感受都带有 `non_answer_judge` / `soft_state_material` 语义。它们不是答案器, 只是状态池材料和行动竞争偏置。

## teacher-off 小测

1. 看 4 个点, 写数字 4。
2. 听“三”, 写数字 3。
3. 给 2 的后继, 写 3。
4. 给 5 的前驱, 写 4。
5. 从 2 向后数 2 步, 写 4。

第 5 个是最小组合泛化: 它必须经过 `2 -> 3` 和 `3 -> 4` 两次关系遍历, 不能直接跳答案。

## 验收结果

脚本输出:

```text
python scripts\run_math0_digit_quantity_sequence_blocks.py
passed: true
teacher_off_probe_count: 5
correct_probe_count: 5
next_step: Math-1
```

自动测试覆盖:

- 设计/自审/落地冷保存存在。
- 使用 `Skill Scaffold Protocol v2`。
- 使用 `CognitiveFeelingFactory`。
- teacher-off 协议零教师信号。
- teacher-off probe 零教师信号。
- 5 个 teacher-off 小测全部正确。
- 两步计数至少两次 `count_step`。
- 小数量场景有 `quantity_grasp`。
- 两步计数场景有 `computation_pressure`。
- 每个 probe 回读后有 `step_closure`。
- 行动参数被保留。
- 无 `teacher_answer`、`answer_param`、`lookup_answer` 泄漏。
- 无 API key 和坏编码标记。

## 结论

Math-0 通过。

可以严谨地说:

- APV2.1 当前已经有一个受控的数字/数量/读音/顺序积木实验。
- 在 teacher-off 下, 它能复用训练阶段形成的共同出现痕迹和关系遍历。
- 两步 successor 展示了最小组合泛化雏形。
- 实验保持 all-SA、soft bias、teacher-off、parameterized action 和 non_answer_judge 边界。

不能过度宣称:

- 这还不是完整小学数学。
- 这还不是开放随机应用题。
- 这还没有证明进位、借位、长算式或真实视觉识别。

## 下一步

建议进入 `Math-1 单位数无进位加减`:

- 继续复用 `count_step`。
- 只做小范围受控加减。
- teacher-off 不给答案或行动提示。
- 检查 AP 是否能把 successor/predecessor 组合成加法/减法过程。
- 必须保留多 tick trace、回读、重算、步骤闭合和错误修正证据。
