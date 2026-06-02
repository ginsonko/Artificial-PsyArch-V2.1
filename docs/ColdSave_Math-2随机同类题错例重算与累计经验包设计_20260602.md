# APV2.1 Math-2 随机同类题、错例重算与累计经验包设计

日期: 2026-06-02

## 目标

Math-2 的目标是在 Math-1 已经形成并持久化基础加减经验包之后, 继续验证三件事:

1. 经验包可以累计学习, 新经验追加进去, 而不是每次覆盖或从头教学。
2. teacher-off 下遇到随机同类题, AP 可以用已有 operation schema 和 `count_step` 解题。
3. 行动结果会产生奖惩反馈: 正确写入奖励经验, 错误写入惩罚经验, 并通过回读、违和感、重算、替换形成修正经验。

本轮仍不进入进位/借位, 只压实无进位/无借位单位数加减的泛化、反馈和修正闭环。

## 核心设计

### 1. 累计经验包

输入:

```text
Math-1 math_skill_experience_package/v1
```

输出:

```text
Math-2 math_skill_experience_package/v2
```

v2 包应保留 Math-1 已有内容, 并追加:

- `feedback_events`: 每次提交后的奖励/惩罚反馈。
- `revision_events`: 错误后回读、发现违和、重算、替换的过程。
- `practice_events`: 本轮随机同类题的过程经验。
- `mastery_summary`: 正确率、修正率、奖励次数、惩罚次数、累计事件数。

### 2. 不允许变成答案表

禁止:

- 保存题目到答案的直接映射。
- teacher-off 给答案参数。
- 错误后由外部校验器直接替换答案。

允许:

- 用教师/裁判在动作完成后给 reward/punishment。
- 记录 `action_feedback::arithmetic_correct` 或 `action_feedback::arithmetic_wrong`。
- 错误后由 AP 自己的回读/违和/重算/替换链条修正。

### 3. 奖惩闭环

正确时:

```text
commit candidate
feedback: reward=positive
append feedback_event(correct)
append action_outcome(reward)
```

错误时:

```text
commit candidate
feedback: punishment=positive
feeling::dissonance / feeling::uncertainty 上升
reread
recompute by count_step
replace candidate
commit corrected candidate
feedback: reward=positive
append punishment event
append revision event
append reward event
```

### 4. 错误来源

错误不来自 teacher 答案注入, 而是模拟开放环境中的行动手滑或工作记忆中间态:

- `slip_policy: action_execution_noise`
- 写候选数字时偏移一步。
- 回读后发现与重算结果不一致。

这符合之前草稿修订实验中的“手滑 -> 回读 -> 修正”哲学。

## teacher-off 随机同类题

本轮建议题目:

- `0 + 4 = 4`
- `4 + 1 = 5`
- `5 - 0 = 5`
- `4 - 3 = 1`
- `1 + 4 = 5`
- `5 - 2 = 3`

其中至少两题注入手滑候选, 让 AP 先写错、再回读重算修正。

## 认知感受

复用 `CognitiveFeelingFactory`:

- 步数多时 `computation_pressure` 更高。
- 手滑后 `uncertainty/evidence_gap` 上升。
- 修正后 `step_closure` 上升。
- 正确反馈后奖励经验增强对应过程。
- 错误反馈后惩罚经验降低相同错误候选的后续驱动。

## 验收标准

- 设计、自审、落地报告均冷保存。
- 从 Math-1 经验包加载, 不重新训练 Math-1。
- 输出 Math-2 累计经验包。
- Math-2 包保留 Math-1 schema 和旧 action_outcomes。
- Math-2 包新增 feedback_events/revision_events/practice_events。
- teacher-off 随机题全部最终正确。
- 至少两题出现先错后修正。
- 错误题必须有 punishment event。
- 修正后必须有 reward event。
- count_step 次数与题目步骤一致。
- 经验包事件数增加。
- 无题目答案表、无 teacher answer、无 answer param、无 lookup answer。

## 边界

Math-2 通过后, 只能说明 APV2.1 在 0-5 无进位/无借位加减上具备更强的受控泛化、反馈学习和修正闭环。仍不能宣称完整小学数学、进位借位、应用题或开放环境数学能力。
