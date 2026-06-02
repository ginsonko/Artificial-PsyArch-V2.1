# APV2.1 Math-0 数字/数量/顺序积木设计

日期: 2026-06-02

## 目标

Math-0 的目标不是证明 AP 已经会完整小学数学, 而是做第一层数学积木教学:

- 数字符号。
- 数量对象。
- 中文读音。
- 数字顺序 successor/predecessor。
- 带参行动 `count_step`。
- 带参行动 `write_digit`。
- 回读/闭合/不确定/计算压力等认知感受。

本轮只覆盖 0-5 的小范围受控课程, 验证 AP 图景下“先教积木, 再 teacher-off 做小范围泛化”的链条是否通顺。

## 核心哲学

### 1. 不是题库查表

不能写:

```text
if quantity == 3: answer = "3"
```

正确做法是让课程把以下关联作为经验材料进入状态场:

```text
digit::3
quantity::3
audio::san
relation::successor::2_to_3
action::count_step(params={from:2, direction:forward, steps:1})
action::write_digit(params={source:counted_quantity})
feedback::correct
```

teacher-off 时, AP 只能依靠已学习的关联、顺序关系、带参行动后果和认知感受进行输出。

### 2. 数量把握感不是答案器

P1-M-2 的 `quantity_grasp` 只表示“当前数量状态有没有把握”。

当数量小且视觉清晰时, 它可以高。

当数量多、遮挡或步骤长时, 它应下降, 并伴随 `computation_pressure`、`uncertainty`、`evidence_gap` 上升。

### 3. 行动必须带参数

Math-0 中每次计数和写数字都应保留参数:

```text
action::count_step
  direction: forward
  steps: 1
  from_digit: "2"
  to_digit: "3"

action::write_digit
  source: counted_quantity
  digit_candidate: "3"
```

参数不是 teacher-off 答案注入。训练阶段参数用于演示和反馈; teacher-off 阶段不得由教师注入答案参数。

### 4. 多 tick 拟人过程

每个 tick 约 0.1 秒。Math-0 不要求单 tick 反射答题。

teacher-off 应展示:

1. 看到/听到题目。
2. 召回数字/数量/顺序积木。
3. 出现数量把握或计算压力。
4. 执行 count_step 或 relation traversal。
5. 写出候选数字。
6. 回读/闭合。

### 5. 教师退火边界

课程阶段:

- `strong_scaffold`: 教师演示积木和带参行动。
- `weak_scaffold`: 教师提示变弱。
- `feedback_only`: 教师只给奖惩。
- `teacher_off`: 教师不提供 state_items/action_biases/feedback。

teacher-off 测试必须检查:

- 无教师 state_items。
- 无教师 action_biases。
- 无教师 feedback。
- 答案不作为教师参数传入。

## 本轮最小课程

训练范围:

- 数字: 0, 1, 2, 3, 4, 5。
- 中文读音: 零、一、二、三、四、五。
- 数量对象: 0-5 个点。
- 顺序关系: 0->1->2->3->4->5。

teacher-off 小测:

1. 看 4 个点, 写数字。
2. 听“三”, 写数字。
3. 给 `2` 的后继, 写 `3`。
4. 给 `5` 的前驱, 写 `4`。
5. 从 2 向后数 2 步, 写 `4`。

其中第 5 个是组合泛化: 训练中学过每一步 successor, 但测试需要连续执行两次 count_step。

## 验收标准

- 课程使用 P1-M-1 Skill Scaffold Protocol v2。
- 认知感受使用 P1-M-2 CognitiveFeelingFactory。
- teacher-off 阶段三类教师信号为 0。
- 输出来自 learned associations / relation traversal / count_step trace, 不是固定 if-else 答案。
- 每个 probe 有多 tick 过程 trace。
- 小数量场景出现 `quantity_grasp`。
- 两步计数场景出现 `computation_pressure` 和 `step_closure`。
- 最终 teacher-off probes 全部正确。
- 报告明确边界: 这不是完整小学数学, 只是 Math-0 积木层。

## 不做

- 不做加减法题。
- 不做进位/借位。
- 不做真实视觉识别。
- 不接真实 LLM。
- 不宣称开放随机小学题稳定正确。
