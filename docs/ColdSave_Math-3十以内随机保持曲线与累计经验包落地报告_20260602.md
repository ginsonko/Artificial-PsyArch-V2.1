# APV2.1 Math-3 十以内随机保持曲线与累计经验包落地报告

日期: 2026-06-02

## 落地目标

Math-3 在 Math-2 的累计经验包基础上继续扩展到十以内无进位/无借位加减。它重点验证:

- 6、7、8、9 可以作为数字/数量/视觉/音频积木进入经验包。
- 5->6、6->7、7->8、8->9 及反向 predecessor 可以作为顺序关系进入经验包。
- 随机练习阶段 teacher-off，不提供答案提示。
- 正确提交后奖励，错误提交后惩罚，回读重算修订后再次奖励。
- 多 seed / 多 round 下初次正确率呈改善趋势，最终正确率依靠自修订保持。

## 落地边界

本轮不做进位、借位、竖式、乘法、除法，也不宣称完整小学数学。

经验包保存的是:

- 数字积木。
- 顺序关系。
- 带参 `count_step` 过程。
- 写入、替换、修订行动。
- 奖励、惩罚和行动反馈。
- 每轮保持曲线统计。

经验包不保存题目答案表，不保存外部答案注入字段。

## 哲学一致性

- all-SA: 数字、关系、行动、奖励、惩罚、违和、不确定、步骤闭合都可成为状态场材料。
- soft bias: 奖惩只塑形未来倾向，不直接替换答案。
- teacher-off: 随机题阶段零 state_items、零 action_biases、零 feedback。
- parameterized action: `count_step/write_digit/replace_digit` 保留参数。
- persistence boundary: 累计过程经验，不导出题库答案。

## 验收预期

- 至少 4 个 round。
- 至少 40 道随机题。
- 所有最终答案正确。
- 至少 8 道题先错后修。
- 初次正确率后半程高于前半程。
- 经验包 schema 为 `math_skill_experience_package/v3`。
- policy 为 `cumulative_skill_experience_process_feedback_revision_retention_only`。

## 下一步

Math-3 通过后，进入 Math-4: 逢十进一与不够借一。Math-4 应把 `carry::one_to_next_column`、`borrow::one_from_next_column` 等作为一等 SA 和带参行动材料接入，为两位数竖式计算做准备。
