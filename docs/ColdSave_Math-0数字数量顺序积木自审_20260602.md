# APV2.1 Math-0 数字/数量/顺序积木自审

日期: 2026-06-02

## 自审结论

Math-0 可以落地, 但必须严格限定为“数字/数量/顺序积木层”的受控实验。它验证 AP 是否能在 teacher-off 下复用训练阶段形成的多模态关联、顺序关系和带参行动痕迹, 不验证完整小学数学能力。

## 主要风险与处理

### 风险 1: 退化成题库查表

错误做法是把 teacher-off 输入直接映射成答案:

```text
visual_quantity_4 -> answer 4
audio_san -> answer 3
successor_of_2 -> answer 3
```

这会破坏 AP “靠经验状态场、召回、行动后果和多 tick 过程泛化”的目标。

处理方式:

- 训练阶段把数字符号、数量对象、中文读音、顺序关系、`count_step`、`write_digit` 和反馈同时作为经验材料出现。
- teacher-off 阶段不得由教师提供 `state_items/action_biases/feedback`。
- teacher-off 的输出必须记录来源: `learned_block_association`、`relation_traversal`、`parameterized_count_step`。
- 两步计数必须显式走两次 successor 边, 不能直接从 2 跳到 4。

### 风险 2: 把 `quantity_grasp` 当成答案器

`quantity_grasp` 只表示“当前数量证据是否容易被把握”, 不是数字答案。

处理方式:

- 小数量清晰时允许 `quantity_grasp` 高。
- 步骤更长时允许 `computation_pressure` 上升。
- 输出数字仍然必须来自已学习的数量/数字绑定或顺序关系遍历。
- 测试中检查 `quantity_grasp` trace 不包含 `answer_value/final_answer` 语义。

### 风险 3: teacher-off 泄漏答案

如果 teacher-off 仍有教师 state、行动提示或反馈, 实验就只是老师扶着走。

处理方式:

- 使用 P1-M-1 `Skill Scaffold Protocol v2` 的 teacher-off gate。
- 每个 probe 检查 `state_items == []`、`action_biases == []`、`feedback == {}`。
- teacher-off trace 中不允许出现 `teacher_answer`、`answer_param`、`lookup_answer` 等字段。

### 风险 4: 行动参数丢失

数学行动如果只剩 `action::count_step`, 不保留方向、起点、步数、来源, 后续无法泛化到更复杂数学。

处理方式:

- 每次 `count_step` 都记录 `direction/from_digit/to_digit/step_index`。
- 每次 `write_digit` 都记录 `source/digit_candidate/confidence_material`。
- teacher-off 的参数来自已学状态和当前遍历结果, 不是教师注入。

### 风险 5: 单 tick 反射式验收

APV2.1 的拟人基线是 1 tick 约 0.1 秒, 人类式认知通常需要多个 tick 展开。数学小题也不应要求单 tick 反射完成。

处理方式:

- 每个 probe 输出多 tick trace: 感知、召回、感受、关系/计数、写入、回读闭合。
- 两步计数 probe 至少包含两次 `count_step` 或 relation traversal。

### 风险 6: 过度宣称

Math-0 即使通过, 也不能说 AP 已经会小学数学。

正确结论:

- 可以说: 受控 0-5 数字/数量/读音/顺序积木在 teacher-off 下可以被复用。
- 可以说: 两步 successor 组合展示了最小数学泛化雏形。
- 不能说: 已经能稳定解决开放随机小学数学题。

## 哲学一致性检查

- 全 SA 一等公民: 数字、数量、音频读音、关系、行动、反馈、认知感受都作为状态材料或痕迹参与。
- 教师是外部系统: 教师只在训练阶段提供软材料、软行动倾向和奖惩, 不写 AP core。
- 软偏置可退化: teacher-off 关闭后, 只保留训练形成的经验痕迹。
- 带参行动保留: `count_step` 和 `write_digit` 都记录参数。
- 感受非裁决: `quantity_grasp/computation_pressure/step_closure` 只影响召回和行动竞争, 不直接决定答案。

## 通过条件

- 设计冷保存存在。
- 自审冷保存存在。
- 实验使用 P1-M-1 `Skill Scaffold Protocol v2`。
- 实验使用 P1-M-2 `CognitiveFeelingFactory`。
- teacher-off 五个 probe 全部正确。
- teacher-off 零教师信号。
- 两步计数有两次关系遍历或计数行动。
- 输出报告清楚说明边界和风险。
