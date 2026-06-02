# APV2.1 Math-1 单位数无进位加减与技能持久化设计

日期: 2026-06-02

## 目标

Math-1 的目标是在 Math-0 数字/数量/顺序积木基础上, 验证两个能力:

1. AP 能通过 `count_step` 组合完成 0-5 范围内的单位数无进位加法和无借位减法。
2. 训练后能把基础数学技能经验持久化; 冷启动的新 runtime 不重新教学, 只加载持久化经验包, 仍能在 teacher-off 下完成同类新题。

本轮仍然是受控原型实验, 不宣称完整小学数学。

## 核心图景

### 1. 加法不是答案表

错误做法:

```text
if "2+3": answer = "5"
```

正确做法:

```text
perceive digit::2, operator::add, digit::3
recall operation_schema::add_by_count_forward
current = 2
count_step forward: 2 -> 3
count_step forward: 3 -> 4
count_step forward: 4 -> 5
write_digit 5
reread_and_step_closure
```

### 2. 减法不是答案表

错误做法:

```text
if "5-3": answer = "2"
```

正确做法:

```text
perceive digit::5, operator::subtract, digit::3
recall operation_schema::subtract_by_count_backward
current = 5
count_step backward: 5 -> 4
count_step backward: 4 -> 3
count_step backward: 3 -> 2
write_digit 2
reread_and_step_closure
```

### 3. 持久化保存的是经验, 不是题库

允许持久化:

- 数字/数量/读音积木。
- successor/predecessor 边。
- `action::count_step` 的方向、起点、终点、步数参数痕迹。
- `operation_schema::add_by_count_forward`。
- `operation_schema::subtract_by_count_backward`。
- 训练示例中的行动后果反馈。
- 认知感受生成所需的非答案特征, 如步骤长度、工作记忆压力、步骤闭合。

禁止持久化为 teacher-off 答案器:

- 不保存 `problem -> answer` 题库表。
- 不保存 `teacher_answer`。
- 不保存 `answer_param`。
- 不保存 `lookup_answer`。
- teacher-off 新题不能由教师注入 `state_items/action_biases/feedback`。

### 4. 冷启动复测

冷启动复测必须满足:

- 新 runtime 不重新调用训练课程。
- 只加载 `math_skill_experience_package/v1`。
- 加载后仍要通过状态场召回、operation schema、关系遍历、带参行动、多 tick trace 来解题。
- teacher-off 信号为零。
- 解题过程可审计, 能看到每一步 `count_step`。

## 教学课程

训练材料不覆盖所有题目, 只教积木和操作模式:

- Math-0 数字/数量/顺序积木: 0,1,2,3,4,5。
- 加法操作示例:
  - 1 + 1: 从 1 向后数 1 步。
  - 2 + 1: 从 2 向后数 1 步。
  - 2 + 2: 从 2 向后数 2 步。
  - 3 + 1: 从 3 向后数 1 步。
- 减法操作示例:
  - 3 - 1: 从 3 向前数 1 步。
  - 4 - 1: 从 4 向前数 1 步。
  - 4 - 2: 从 4 向前数 2 步。
  - 5 - 2: 从 5 向前数 2 步。

teacher-off 冷启动新题:

- 1 + 3 = 4。
- 2 + 3 = 5。
- 5 - 3 = 2。
- 3 + 2 = 5。
- 5 - 4 = 1。

这些题不应作为完整 `problem -> answer` 表被持久化; 它们需要通过多步 successor/predecessor 遍历得到。

## 认知感受

Math-1 复用 P1-M-2 `CognitiveFeelingFactory`:

- 步数越长, `computation_pressure` 越高。
- 小范围清晰数字, `quantity_grasp` 可以较高。
- 写出候选后回读一致, `step_closure` 上升。
- 如果将来出现越界、证据不足或步骤冲突, `uncertainty/evidence_gap` 应上升, 推动重算或请求补证据。

## 验收标准

- 设计、自审、落地报告均冷保存。
- 训练阶段使用 P1-M-1 `Skill Scaffold Protocol v2`。
- 感受阶段使用 P1-M-2 `CognitiveFeelingFactory`。
- 经验包写入磁盘, schema 为 `math_skill_experience_package/v1`。
- 冷启动加载经验包, 不重新训练。
- teacher-off 小测全程零 `state_items/action_biases/feedback`。
- 新题全部正确。
- 每题 `count_step` 次数等于第二个操作数或减数。
- 至少一个三步题出现更高计算压力。
- 报告明确: 这不是完整小学数学, 只是无进位/无借位单位数加减雏形。
