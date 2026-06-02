# APV2.1 Math-9 乘法表与乘法竖式前置积木自审

日期: 2026-06-02

## 自审结论

Math-9 可以落地，但必须把“乘法表事实”与“答案查表”区分开。

在人类学习里，九九乘法表本来就是被背诵、练习、奖励、纠错后形成的快系统材料。AP 中也可以保存乘法事实经验，但保存方式必须是状态场共现、行动过程、反馈和修订事件，而不是外部 evaluator 在 teacher-off 时把答案塞给行动。

## 风险 1: 乘法表退化成答案表

风险:

- 直接保存 `problem -> answer` 字段。
- teacher-off 时根据 prompt 查表返回答案。

规避:

- 训练事件保存为 `multiplication_fact_coactivation`、`speech_phrase`、`repeated_addition_trace`、`feedback_sa`。
- teacher-off trace 必须显示 `recall_multiplication_fact_candidate`，并在低把握/手滑时显示 `run_repeated_addition_verify`。
- 禁用字段扫描包含 `problem_answer_table`、`teacher_answer`、`answer_param`、`lookup_answer`、`final_answer_injection`。

## 风险 2: 过早宣称完整乘法竖式

风险:

- Math-9 只是前置积木，却被描述成完整两位数乘法竖式。

规避:

- 报告中只称为“乘法竖式前置积木”。
- 部分积和位值平移只是 Math-10 的材料准备。
- 边界明确写出不证明任意多位乘法。

## 风险 3: 重复加法验证变成慢答案器

风险:

- 每题都用乘法运算直接算答案，再包装成重复加法。

规避:

- trace 中保留每次加法累加步骤。
- 重复加法验证事件包含 addend、repeat_count、running_totals。
- 作为低把握或手滑后的慢验证通道，而不是唯一隐藏答案来源。

## 风险 4: 不符合开放世界通用性

风险:

- 为乘法单独设计不可复用动作。

规避:

- 复用已有数学动作风格: `move_math_focus`、`write_column_digit`、`reread_*`、`recompute_*`、`replace_*`。
- 新动作保持带参: `repeat_add(addend, times)`、`shift_place(value, places)`、`write_partial_product(row, place_shift)`。
- 这些动作后续可用于乘法竖式、应用题、桌面草稿计算等开放场景。

## 风险 5: teacher-off 不纯

风险:

- 随机探测阶段仍有教师 hint、action bias 或反馈。

规避:

- 每道 teacher-off probe 记录:

```json
{"state_items": [], "action_biases": [], "feedback": {}}
```

- 奖惩只在提交后进入 feedback event。

## 应落地的强证据

Math-9 最好展示:

- 乘法表训练积木确实覆盖 1-9。
- 随机 teacher-off 探测不是按训练顺序。
- 错误时有惩罚。
- 修订时出现重复加法验证和替换动作。
- 部分积事件包含 factor、digit、place、carry。
- 位值平移事件包含 shift_places。
- 部分积相加复用已有加法列链。
- 后期 first-correct 提升、revision 降低。

## 是否符合 AP 哲学

符合，前提是:

- 乘法表经验被当作后天学习材料，而不是外部答案模块。
- 乘法前置动作都是带参行动。
- 行动反馈、认知感受、奖惩均可作为 first-class SA 进入状态场。
- 后继偏置是软偏置，不是硬脚本。

因此可以继续落地。
