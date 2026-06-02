# APV2.1 Math-11 两位数乘法竖式随机保持曲线自审

日期: 2026-06-02

## 自审结论

Math-11 是 Math-10 的合理下一步。Math-10 证明组合过程可行，Math-11 测的是这个组合技能能否在随机新题流中保持和稳定。该实验不新增外部乘法答案器，不把答案作为 teacher prompt 注入，也不以固定题库通过验收。

## 风险 1: 变成更大的题库

风险:

- 随机题最终结果被保存成 prompt 阶段可查的答案表。

规避:

- v11 经验包保存过程、反馈、修订、稳定度和 round 曲线。
- 测试扫描 forbidden terms: `problem_answer_table`、`teacher_answer`、`answer_param`、`lookup_answer`、`exercise_result_lookup`、`final_answer_injection`。
- teacher-off signal 必须严格为空。

## 风险 2: 用硬规则伪造稳定

风险:

- 后期直接关闭错误或强制提交正确结果。

规避:

- process_stability 只作为软证据记录。
- 仍保留 slip_drive、回读、局部重算、replace 和奖惩反馈。
- 验收不仅看最终正确，还看 first-correct 曲线和 revision 曲线。

## 风险 3: 随机题过简单

风险:

- 全是无 carry 简单题，不能证明竖式稳定。

规避:

- 每轮混入 carry-heavy 和 mixed-carry。
- 验收要求 carry-heavy 或高压力样本数量。
- trace 中保留 multiplication carry、partial sum carry 和位值平移证据。

## 风险 4: 过度宣称

风险:

- Math-11 通过后直接宣称完整小学数学或任意位数乘法。

规避:

- 只称“两位数乘法竖式随机保持曲线”。
- 三位数乘两位数、除法、应用题、真实语言题仍需另行验证。

## 哲学符合性

Math-11 保留 AP 图景:

- all-SA 一等公民。
- teacher-off 边界清晰。
- 奖惩后置。
- 带参行动保留参数。
- 经验包累计而不是外置规则表。
- 稳定度是软偏置证据而不是强制脚本。

结论: 可以落地。
