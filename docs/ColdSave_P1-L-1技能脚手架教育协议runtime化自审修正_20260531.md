# ColdSave: P1-L-1 技能脚手架教育协议 runtime 化自审修正

日期: 2026-05-31  
性质: 设计自审 / 哲学边界加强

## 1. 对初版方案的审查

初版方案方向正确, 但需要三处加强:

1. 旧设计文档里曾有 “action/feedback/skill 不进入 concept core learning” 的历史口径。本轮不能把它理解成从认知场排除。正确口径是: 所有 SA 都能进入主状态场; trace/relation/anchor 只是解释和索引视图。
2. `draft_reread_before_commit` 容易被误写成固定短句模板。必须确保脚手架只知道“下一步该回读/修订/commit”, 不知道“最终要说哪句话”。
3. `text_commit` 在 registry 中属于 external 边界, 但当前 TextActionActuator 只做内部草稿 commit trace。本轮报告必须明确它不是 OS/网络/真实发送。

## 2. 修正后的实现要求

### 2.1 bias 结构

脚手架输出应复用 planner 现有 `innate_action_biases` 兼容格式, 但 note/source 标明:

```text
skill_scaffold_bias
skill_id=skill::draft_reread_before_commit
step_id=...
soft_drive_bias_only
```

这样既不扩散 planner 接口, 又能保持白箱 trace。

### 2.2 内容来源

`action::text_insert` 与 `action::text_replace` 的文本参数只能来自当前 C* expected token。

如果没有 expected token:

- 不允许 scaffold 生成 insert/replace 内容。
- 只能建议 reread/wait/commit 这类不引入新内容的行动。

### 2.3 渐隐

effective strength:

```text
effective_strength = base_strength * (1 - 0.72 * mastery_estimate)
```

其中 mastery 由成功步数、失败步数、无脚手架保持结果共同估计。这样教学成功越多, 脚手架越弱, 保留给后天行动记忆更多空间。

### 2.4 保持率

关闭 scaffold 后的 episode 必须使用同一个 planner 的 outcome memory, 但不再给 scaffold bias。若仍能回读并 commit, 才能说有后天保持迹象。

## 3. 本轮不做的事

不做真实外部发送。  
不做数数。  
不做视觉搜索技能。  
不做 LLM teacher。  
不把 scaffold 接成永久默认开启。

这些不是否定, 而是为了先把最小教育协议闭环做稳。

## 4. 自审结论

修正后方案符合 AP 哲学:

- 一等公民状态场不被损伤。
- 脚手架是临时教育, 不是替代认知。
- 行动仍由 planner/action actuator/feedback/outcome memory 主链完成。
- 结果可解释、可关闭、可渐隐、可验收。

