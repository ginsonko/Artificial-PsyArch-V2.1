# ColdSave: LongRun-2 综合拟人证据仪表盘设计

日期: 2026-05-31

## 1. 目标

LongRun-2 的目标是把 LongRun-1 的长期证据仪表盘继续扩展成“综合拟人证据仪表盘”。

LongRun-1 已经覆盖:

- 预测误差基线。
- 多外界扰动 seed 下的连续注意。
- 稳定熟悉背景不抢注意, 异常输入更容易抢占注意。

LongRun-2 要继续接入三类更像人的能力证据:

1. 短期记忆与回想: 系统不是只能看眼前, 也能回想刚刚想过/看过/听过的东西。
2. 打断与恢复: 系统被外界打断后, 安静下来能继续之前没想完的思路。
3. 行动能动性: 系统不是只会识别, 还能把压力、期待、奖惩、习惯、满意度变成行动倾向。

## 2. AP 哲学边界

LongRun-2 仍然是只读证据聚合层, 不是新认知模块。

必须保持:

- `1 tick ~= 0.1s`。
- 拟人行为按趋势窗口判断, 不是单 tick 立刻反射。
- C* virtual energy 表示预测强烈度/把握, 不是发生次数。
- 所有 SA 仍是一等公民。行动、感受、情绪、反馈不应被排除在主认知哲学之外。
- 报告层 `cognition_feedback = none`。
- 仪表盘不写回 AP runtime、状态池、记忆、行动器或学习层。
- 代表项只汇总已有真实实验产物, 不为了展示而手写结果。

## 3. 面向小白的总解释

可以把 LongRun-2 展示成一个“认知闭环证据地图”:

```text
它能学会预测
-> 它能分配注意
-> 它能回想刚刚发生/想过的事
-> 它能在被打断后继续之前的思路
-> 它能把感觉和经验变成行动倾向
```

这比“某个模型答对一道题”更接近人类日常认知:

- 人类不是每个声音都看过去, 熟悉背景常常被忽略。
- 人类被打断后, 安静下来会想起“刚才我想到哪了”。
- 人类看到针头不只是识别“针头”, 还会预测疼、紧张, 并产生躲避倾向。
- 人类写完一段话后, 有时会觉得“差不多可以发了”, 也可能继续改。

## 4. 接入模块

### 4.1 LongRun-1 基础证据

继续复用:

- `experiments.longrun1_evidence_dashboard.run_longrun1_evidence_dashboard`

哲学意义:

LongRun-1 是底座, 说明 AP 在预测误差与注意抢占上有稳定趋势。

小白解释:

这相当于先证明“它不是每次都乱反应”, 而是在更长时间窗口里有稳定规律。

### 4.2 P1-J-16 短期记忆窗口

入口:

- `experiments.p1j16_short_term_memory_window.run_p1j16_short_term_memory_window`

哲学意义:

短期记忆不是长期数据库召回, 也不是全量回放。它像人类的“刚才脑子里还留着一点残响”, 会有滑动窗口、显著性、线索偏置和疲劳。

小白解释:

就像你刚刚看见苹果、听见一句话、脑子里想到一个词, 过几秒还能想起来一点, 但不会把全部历史都倒出来。

### 4.3 P1-J-18 打断恢复

入口:

- `experiments.p1j18_continuous_interruption_recovery.run_p1j18_continuous_interruption_recovery`

哲学意义:

未完成思路不是任务队列硬命令, 而是短期记忆和注意缓冲中的软偏置。打断后, 如果新任务结束且没有明显后继, 系统会更容易回到之前没想完的内容。

小白解释:

这像你刚想写一句话, 突然有人叫你, 回来后还能想起刚刚写到哪里。

### 4.4 needle 行动倾向闭环

入口:

- `experiments.needle_action_tendency_closure.run_needle_action_tendency_closure_experiment`

哲学意义:

看到针头后, 疼痛/压力/躲避不是写死规则, 而是历史后继预测进入 C*, 再由 planner 把行动 SA 的虚能量转成 drive。奖惩反馈还能进一步塑形行动倾向。

小白解释:

它不是只知道“这是针”, 而是会想起“这可能疼”, 并更想躲开。

### 4.5 草稿满意度与自主提交

入口:

- `experiments.runtime_spontaneous_commit_satisfaction.run_runtime_spontaneous_commit_satisfaction_experiment`

哲学意义:

“发送/提交”不是外部任务按钮硬触发, 而是行动竞争中的一个行动节点。习惯、任务锚、风险、后继偏置都会影响 commit drive。

小白解释:

这像人写完一句话后自己判断“可以发了”, 或者觉得还没写完、风险高, 就继续改或先不发。

## 5. 仪表盘输出

产物:

- `longrun2_integrated_evidence_latest.json`
- `APV21_LongRun2_integrated_evidence.html`
- `APV21_LongRun2_integrated_evidence.md`
- `longrun2_capability_map.svg`
- `APV21_LongRun2_summary.png`

报告结构:

1. 一句话结论。
2. 小白向 AP 解释。
3. 能力地图。
4. 每个能力模块的哲学解释。
5. 每个能力模块的小白解释。
6. 指标与证据路径。
7. 失败/边界区。
8. 下一步长期规划。

## 6. 验收标准

LongRun-2 通过需要:

1. LongRun-1 子仪表盘通过。
2. P1-J-16 短期记忆通过全部条件。
3. P1-J-18 打断恢复通过全部条件。
4. needle 行动倾向闭环通过全部条件。
5. runtime spontaneous commit 通过全部条件。
6. 报告 `cognition_feedback = none`。
7. 报告包含每个模块的哲学解释与小白解释。
8. 报告包含失败/边界区。
9. HTML/Markdown/JSON/SVG/PNG 全部生成。
10. 中文无问号乱码和常见 mojibake。

## 7. 非目标

本轮不做:

- 小时级/天级真实长跑。
- 真实 OS/鼠标键盘外部执行。
- 新数据库持久化迁移。
- 修改 AP 主认知链。

这些应该进入后续 LongRun-3 或 P1-H/P2 阶段。
