# APV2.1 Math-9 乘法表与乘法竖式前置积木设计

日期: 2026-06-02

## 目标

Math-9 的目标不是直接证明完整两位数乘法竖式，而是在 Math-8 多位数加减竖式保持通过后，建立乘法竖式所需的前置积木:

1. 乘法表快召回。
2. 重复加法慢验证。
3. 位值平移。
4. 部分积生成。
5. 部分积相加。

这些积木需要进入累计经验包，供后续 Math-10 两位数乘法竖式使用。

## 哲学边界

Math-9 必须保持 APV2.1 的通用学习边界:

- 不新增题目答案表。
- 不在 teacher-off prompt 阶段注入答案。
- 不把乘法写成固定 if-else。
- 训练期可以有教师演示、短语输入、视觉/文本积木、奖惩反馈。
- teacher-off 测试期只给题目，`state_items=[]`、`action_biases=[]`、`feedback={}`。
- 奖惩只在行动提交后出现。
- 经验包保存的是共现、过程、行动反馈、修订和稳定曲线，而不是隐藏答案参数。

## 实验结构

### 阶段 A: 乘法表积木教学

教学期输入类似:

```text
3 x 4
三四十二
3 + 3 + 3 + 3 = 12
reward
```

这会形成状态场材料:

- `factor::3`
- `factor::4`
- `operator::multiply`
- `product_quantity::12`
- `speech_phrase::三四十二`
- `process_schema::repeated_addition`
- `action_feedback::multiplication_fact_correct`

注意: 这里保存的是乘法事实的学习事件和过程共现，不叫题库答案表，也不在 teacher-off 时作为答案参数注入。

### 阶段 B: teacher-off 乘法表随机探测

teacher-off 只输入随机乘法 prompt:

```text
7 x 8
```

AP 过程:

```text
perceive multiplication prompt
recall multiplication fact candidate
derive cognitive feelings
if grasp low or slip:
  run repeated_addition_verify
write product candidate
reread product
feedback
revision if wrong
```

验收重点:

- 随机题不是训练顺序。
- 可出现手滑。
- 错误后通过重复加法慢验证修正。
- 后期 first-correct 提升，revision 降低。

### 阶段 C: 乘法竖式前置积木

乘法竖式不应突然长成一个完整黑箱。Math-9 先拆出前置动作:

```text
23 x 4
ones: 3 x 4 = 12, write 2 carry 1
tens: 2 x 4 + carry 1 = 9
result: 92
```

以及位值平移:

```text
23 x 40
23 x 4 = 92
shift one place -> 920
```

以及部分积相加:

```text
23 x 14
partial row 1: 23 x 4 = 92
partial row 2: 23 x 1 shifted tens = 230
sum partials: 322
```

Math-9 可以测试这些前置积木，但边界上仍称为“乘法竖式前置”，不宣称完整随机乘法竖式已经稳定。

## v9 经验包

输出:

```text
math_skill_experience_package/v9
```

策略:

```text
cumulative_skill_experience_multiplication_bricks_only
```

新增事件:

- `math9_multiplication_fact_training_events`
- `math9_table_probe_events`
- `math9_repeated_addition_verify_events`
- `math9_partial_product_events`
- `math9_place_shift_events`
- `math9_partial_sum_events`
- `math9_feedback_events`
- `math9_revision_events`
- `math9_retention_round_summaries`

保留:

- Math-0 到 Math-8 的数字、数量、顺序、加减、进位、借位、位值、列处理链和随机保持经验。

## 验收标准

- 设计、自审、落地报告均冷保存。
- 加载 Math-8 v8 包，输出 Math-9 v9 包。
- 至少覆盖 1-9 乘法事实训练。
- 至少 36 道 teacher-off 乘法表随机探测。
- 至少 12 个重复加法慢验证事件。
- 至少 12 个部分积事件。
- 至少 8 个位值平移事件。
- 至少 6 个部分积相加事件。
- teacher-off prompt signal 全为空。
- 最终结果全部正确。
- 至少 8 个先错后修事件。
- 后半段 first-correct 高于前半段。
- 最后一轮 first-correct 高于第一轮。
- 最后一轮 revision 低于第一轮。
- v9 包不含题库答案表、教师答案、答案参数、答案注入字段。
- 输出展示页、Markdown 报告、PNG 摘要图。

## 边界声明

Math-9 通过后可以说明:

- APV2.1 已形成乘法表、重复加法验证、位值平移、部分积、部分积相加的受控前置积木。
- 这些积木可为后续两位数乘法竖式服务。

仍不能说明:

- 任意多位乘法竖式已经掌握。
- 除法竖式已经掌握。
- 完整小学数学已经掌握。

下一步建议 Math-10: 两位数乘法竖式 teacher-off 组合实验。
