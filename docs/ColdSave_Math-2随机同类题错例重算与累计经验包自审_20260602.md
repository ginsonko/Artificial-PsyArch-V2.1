# APV2.1 Math-2 随机同类题、错例重算与累计经验包自审

日期: 2026-06-02

## 自审结论

Math-2 可以落地, 但必须守住两个边界:

1. 累计经验包只能累计过程经验、反馈经验和修正经验, 不能累计题库答案。
2. 奖惩反馈只能塑形后续行动倾向, 不能代替 AP 自己回读、重算和替换。

## 风险 1: 累计包变成题库

如果每做一道题都保存:

```text
0+4 -> 4
4-3 -> 1
```

那么“越学越多”只是题库变大, 不是技能增强。

处理:

- 包内追加的是 `practice_events`、`feedback_events`、`revision_events`。
- 事件记录可以保存题目显示文本用于审计, 但不得保存 `exercise_result_lookup`。
- 解题仍通过 operation schema + relation traversal + count_step 完成。
- 测试检查禁词和禁字段。

## 风险 2: 惩罚反馈直接替 AP 改答案

错误:

```text
teacher says wrong, replace answer with correct one
```

正确:

```text
teacher feedback: punishment
state pool gets action_feedback::arithmetic_wrong
feeling::uncertainty / dissonance rises
reread current draft
recompute using count_step
replace candidate based on recomputed result
commit corrected candidate
teacher feedback: reward
```

处理:

- 错误题 trace 必须包含 `reread_wrong_candidate`、`recompute_by_count_step`、`replace_digit_candidate`。
- replacement 的来源必须是 `recomputed_count_step_result`, 不是 teacher answer。
- 惩罚反馈只作为 `action_feedback`/奖惩经验写入。

## 风险 3: 手滑设计过硬

如果固定某两题一定错, 可能看起来像脚本。

处理:

- 本轮作为受控实验可以指定 slip cases, 但 trace 中要标注 `slip_policy: action_execution_noise`。
- 手滑只影响第一次写入候选, 不影响重算路径。
- 后续 Math-3 应改成多 seed 随机 slip。

## 风险 4: 奖惩没有进入经验包

如果正确/错误反馈只在报告中显示, 没有写入经验包, 就不能说学习闭环在累计。

处理:

- 每题最终提交后追加 feedback event。
- 错误题追加 punishment event 和 revision event。
- 修正成功追加 reward event。
- `mastery_summary` 统计 reward_count、punishment_count、revision_count。

## 风险 5: count_step 被跳过

Math-2 仍必须证明它是在数, 不是直接写答案。

处理:

- 每题 trace 中 count_step 次数等于右操作数或减数。
- 错误题重算也必须走完整 count_step。
- 测试检查 `4-3` 有 3 步, `1+4` 有 4 步。

## 哲学一致性检查

- all-SA: 正确反馈、错误反馈、惩罚、奖励、违和、不确定、行动修正都可作为状态场材料。
- soft bias: 奖惩改变经验权重, 不成为硬规则。
- teacher-off: 题目阶段无教师提示; 反馈只在行动后出现。
- parameterized action: `count_step`、`write_digit`、`replace_digit` 都保留参数。
- persistence boundary: 持久化保存过程经验, 不是认知裁决器。
- humanlike tick: 错误修正必须是多 tick 过程, 不要求单 tick 修好。

## 必须失败的情况

- 经验包出现答案查表字段。
- 错误题没有 punishment event。
- 修正题没有 reward event。
- 错误题没有回读或重算 trace。
- teacher-off 题目阶段出现 action_bias/state_items/feedback。
- count_step 次数不等于题目要求。
- 报告宣称完整小学数学。
