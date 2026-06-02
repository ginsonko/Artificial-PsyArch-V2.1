# ColdSave: P1-L-1 技能脚手架教育协议 runtime 化设计

日期: 2026-05-31  
性质: 设计 / 自审前方案 / runtime 落地依据  
目标技能: `skill::draft_reread_before_commit`

## 1. 本轮要解决什么

APV2.1 已经有文本写入、回读、局部修订、满意度、内部 commit、行动反馈和 outcome memory。缺口是: “老师临时扶一把”的技能脚手架还没有进入 runtime。

本轮目标不是写一个固定回复脚本, 而是建立一个通用的小协议:

```text
临时教学脚手架给行动 drive 软偏置
-> planner 仍按行动器冲突域自行选择
-> TextActionActuator 正常执行写/回读/修订/commit
-> action / text_action / skill_scaffold / feedback 都作为 SA 进入状态场
-> 反馈进入 ActionOutcomeMemory
-> 多次成功后 scaffold strength 衰减
-> 关闭 scaffold 后看后天行动倾向是否仍保留
```

## 2. AP 哲学边界

### 2.1 不能做什么

不能直接把最终句子写死进技能。  
不能绕过 planner 直接执行步骤。  
不能绕过 SafetyGate 做真实外部发送。  
不能把技能脚手架变成永久强制规则。  
不能把 action/feedback 从主状态场排除。

### 2.2 必须做什么

所有 `skill_scaffold::*`、`action::*`、`text_action::*`、`action_feedback::*` 都是 SA 一等公民。它们可以进入 `state_field_items` 所代表的主认知场, 也可以参与未来 Bn/Cn 的整体直觉召回。

trace 的作用是白箱解释, 不是硬过滤。脚手架的作用是临时给 drive 偏置, 不是替代 AP 自己的认知。

## 3. 为什么先做草稿回读再发送

`draft_reread_before_commit` 足够短, 但覆盖了关键拟人链条:

```text
写一点
-> 停一下
-> 回头看自己写了什么
-> 发现不顺/错字时局部改
-> 后继不明显且读起来满足时 commit
```

这比直接做“数数”更稳。数数依赖视觉搜索、数字顺序、文本输出、停止判断和多步行动参数学习; 如果先上数数, 很难区分是技能协议有效, 还是演示脚本刚好跑通。

## 4. runtime 对象

新增 `SkillScaffoldController`。

职责:

1. 管理技能开启/关闭。
2. 根据当前草稿状态、C* 后继、认知感受生成软 action bias。
3. 发出 `skill_scaffold::*` 状态场 item。
4. 记录每一步是否被 planner 选择。
5. 根据成功/失败反馈估计 mastery。
6. 根据 mastery 让 scaffold strength 渐隐。

它不负责:

1. 生成最终文本内容。
2. 直接执行行动。
3. 直接改记忆距离。
4. 代替 ActionOutcomeMemory。
5. 代替 SafetyGate。

## 5. 技能步骤语义

本轮技能步骤为软建议, 不是强脚本:

| step | 触发图景 | 建议行动 | 设计意义 |
|---|---|---|---|
| `continue_from_cstar` | C* 有明显文本后继 | `action::text_insert(token=expected_token)` | 让内容来自 AP 当前预测场, 不是脚手架写答案 |
| `review_after_write` | 刚写完或修改完 | `action::text_reread(span=all)` | 模拟人写一点后回看 |
| `revise_after_reread` | 回读后发现错配 | `action::text_replace(new_text=expected_token)` | 用当前预测场修正局部错误 |
| `commit_after_reread` | 已回读、后继不强、满足度较高 | `action::text_commit` | 发送/提交是行动倾向, 不是外部真实发送 |
| `wait_when_ambiguous` | 多个后继差不多 | `action::wait` | 不确定时停一下, 给状态场继续发展空间 |

## 6. 验收设计

本轮实验分三段:

1. baseline: 不开 scaffold, 观察草稿流程较弱。
2. scaffold training: 开 scaffold 多次演示, 每一步正常走 planner/action/feedback。
3. scaffold off retention: 关闭 scaffold, 用同一个 planner 的 outcome memory 观察是否仍出现回读、修订、commit 倾向。

验收标准:

| 项目 | 通过标准 |
|---|---|
| 软偏置 | scaffold 只输出 action bias, 不直接执行 |
| 内容非硬编码 | 插入内容来自 C* expected token, skill 不保存最终句子 |
| 回读存在 | commit 前至少出现一次 `text_reread` |
| 局部修订 | 注入一次手滑后能出现 replace/revision |
| 内部发送可见 | 最终有 `text_action::commit`, 并显示 committed text |
| 渐隐 | success 后 effective strength 下降 |
| 关闭后保持 | scaffold off 后仍高于 baseline, 且能 commit |
| 全 SA | `skill_scaffold::*`、action、text_action、feedback 都进入证据 payload |
| 安全边界 | commit 标记为内部草稿闭合, 不是真实外发 |

## 7. 本轮面向用户可看的证据

实验将生成:

```text
experiments/p1l1_skill_scaffold_draft_commit/APV21_P1L1_skill_scaffold_draft_commit.html
experiments/p1l1_skill_scaffold_draft_commit/p1l1_skill_scaffold_draft_commit_latest.json
```

展示内容:

- bot 最终内部 commit 的文本。
- 每个关键 tick 的 selected action。
- 什么时候写、什么时候停、什么时候回读、什么时候修订、什么时候 commit。
- scaffold strength 如何下降。
- scaffold off 后是否仍能保留习惯。

## 8. 风险

风险一: 如果脚手架偏置太强, 会像硬脚本。  
应对: 只加 drive_delta, planner 仍可不选; 页面展示 selected 与 suppressed。

风险二: 如果插入内容写在 skill 里, 会破坏哲学。  
应对: `text_insert` token 只能来自 planner 当前 expected token / C* 后继。

风险三: 如果只做页面不做测试, 证据不严谨。  
应对: pytest 验证 pass conditions、输出文件、最终文本、回读/修订/commit 顺序。

风险四: 如果把 commit 当真实发送, 会越过安全边界。  
应对: 明确保留 `commit_is_internal_buffer_trace_only` 与 SafetyGate 边界。

## 9. 结论

本轮实现应当把技能脚手架变成“拟人教育协议”的第一块 runtime 石头。它的价值不是让 AP 完成一个固定句子, 而是证明:

```text
AP 可以被临时扶着做技能流程
流程中的行动和反馈会进入自己的认知
脚手架可以逐渐退场
退场后仍留下后天行动倾向
```

