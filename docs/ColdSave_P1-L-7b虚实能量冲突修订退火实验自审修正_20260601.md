# P1-L-7b 虚实能量冲突修订退火实验自审修正

日期: 2026-06-01

## 1. 自审目标

本自审用于约束 P1-L-7b 落地，防止为了让实验通过而损伤 AP 哲学。

核心要求:

```text
复用现有状态池 / Bn / Cn / C* / 行动后果 / 教育接口。
不新增外置纠错器。
不硬编码具体答案。
面向开放世界泛化学习，而不是面向单个 demo。
```

## 2. 可能的错误设计

### 2.1 错误: 直接比较 target_text

风险:

```text
实验会变成标准答案匹配，不是 AP 自主认知。
```

修正:

```text
训练阶段可以为了反馈计算使用 target_text，但不能把 target_text 作为 AP core 的行动参数来源。
报告中必须标注 target_text 属于外部教师/实验评价，不是 AP 内部标准答案。
```

### 2.2 错误: 高虚能量直接覆盖实能量

风险:

```text
AP 会乱改新词、专有名词和开放世界新组合。
```

修正:

```text
修改 drive 必须依赖当前回读文本框、局部冲突锚点、认知感受、行动后果预测。
没有回读文本框时，即使存在高虚能量候选，也不应触发 text_replace。
```

### 2.3 错误: 教师系统变成隐藏大脑

风险:

```text
teacher off 通过是假象，实际能力来自教师脚本。
```

修正:

```text
强辅助阶段可以给 params 示范。
弱辅助阶段减少 params。
只奖惩阶段不提供 action_bias / params。
teacher off 阶段必须 action_bias=0, teacher_feedback=0。
```

### 2.4 错误: 只教一个错字

风险:

```text
AP 学到的是“换->欢”，不是修订图景。
```

修正:

```text
训练要包含不同位置、不同 token、不同句子。
验收用没见过的新错例。
```

### 2.5 错误: 只奖励 commit

风险:

```text
AP 会强化“写完就交”，反而压过修订。
```

修正:

```text
有 unresolved conflict 时 commit 应被惩罚或降低 correctness。
replace 使冲突下降时应奖励。
冲突解决后 commit 才奖励。
```

## 3. 最小落地方案

### 3.1 先修 planner mismatch 桥

把 AP 自己 `text_insert` 手滑导致的:

```text
token != expected_token
```

纳入 `_output_mismatch_context`。这是桥接，不是新系统。

### 3.2 扩展 ActionParameterMemory

复用同一个参数记忆类，新增 text_replace 样本类型:

```text
action_id: action::text_replace
span
new_text
from_token
expected_token / candidate_token
conflict_index
utility
support
```

它只返回 soft drive/pressure bias，不直接决定行动。

### 3.3 实验层生成冲突教学场景

实验可以通过 motor slip 生成错配，但必须让修订行动仍由:

```text
planner -> selected_actions -> TextActionActuator.step
```

执行。

### 3.4 保留反例

反例必须纳入 pass conditions:

```text
陌生但合理文本不乱改。
未回读文本框不修改。
没有明显候选时不强行修改。
```

## 4. 验收要求

P1-L-7b 通过条件应至少包括:

```text
strong_scaffold 能修错。
weak_scaffold 有效强度下降。
feedback_only 无 action_bias。
teacher_off 无 action_bias 且新错例能修。
teacher_off 修订前存在 reread。
text_replace 参数不是固定脚本答案。
错着 commit 在训练阶段被惩罚。
反例不乱改。
```

若无法同时达到所有条件，报告必须诚实说明是哪一段能力不足。

## 5. 最终报告措辞

推荐表述:

```text
这证明 APV2.1 在受控草稿任务中，开始形成“回读后的虚实冲突 -> 局部修订 -> 更好反馈”的教育退火能力。
```

禁止表述:

```text
已经完成开放世界纠错。
已经具备完整语言理解。
已经脱离所有教学脚手架。
```
