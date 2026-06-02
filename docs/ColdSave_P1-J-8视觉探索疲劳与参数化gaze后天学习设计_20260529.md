# P1-J-8 视觉探索疲劳与参数化 gaze 后天学习设计与自审

日期: 2026-05-29

## 目标

P1-J-6 已经打通了“视觉对象 -> 注意/认知压 -> gaze action -> 下一 tick 视焦点采样变化”。P1-J-7 让观测台可以连续回放多 tick, 看到 gaze 流动和音频连续变化。

本轮要补上两个关键闭环:

1. 视觉探索疲劳: 当 AP 已经连续看清一个对象, 且该对象的 focus gain/precision 很高时, 不应该永远盯着同一个对象。它应该像人一样在看清后逐渐降低继续盯住的倾向, 给其它仍有认知压、外围低清晰度或运动的对象机会。
2. 参数化 gaze 后天学习: 后天学习不能只学 `action::move_gaze_to` 这个裸行动节点。它应该学习“行动类别 + 参数 + 反馈”, 例如从旧视焦点向右上移动多少、移动到某个 bbox 中心、这次移动是否让视觉证据变清楚。之后在类似视觉状态中, 这种带参数的行动样式可以给 planner 一个软偏置。

这一步要把“先天触发”和“后天学习”连起来: 初期仍由认知压/注意力触发 gaze, 成功行动经过反馈进入参数化行动记忆, 以后再遇到相似状态时, 后天经验可以参与决定怎么移动视线。

## AP 哲学对齐

1. 不是固定扫视脚本。不会写“先看左再看右”或“红色优先”。
2. 所有 SA 仍是一等公民。视觉对象、行动节点、反馈节点、控制节点都会进入状态池; 这里新增的只是行动参数学习视图, 不是排除式概念层。
3. 快系统可以直觉式地“看到这个就想往那边看”, 不要求逻辑解释完整。参数化行动记忆就是这种行动直觉的后天来源。
4. 慢系统/观测台只解释过程。gaze fatigue、delta、target、feedback 都要白箱可见, 但 trace 不反过来硬控认知。
5. 人类尺度按 5-10 tick 判断。单 tick 没转移不是失败; 观察窗口内出现“看清 -> 疲劳 -> 其它目标赢得竞争”的趋势即可。

## 现状

已有:

- `ActionConsequencePlanner._visual_gaze_target_context()` 根据注意分数、认知压、显著性、外围低清晰度、运动等信号选择一个视觉目标。
- planner 生成 `action::move_gaze_to` / `action::hold_gaze` / `action::zoom_visual_focus`。
- `VisualGazeActuator` 可根据 `x/y` 或 `bbox_norm` 执行 gaze 移动, 并记录 old/new center、movement distance。
- runtime 下一 tick 会消费 pending action feedback, `ActionOutcomeMemory` 按 action_id 学习 reward/punishment。
- P1-J-7 回放帧已经保存 gaze delta, 但这还只是观测台证据, 没有进入 runtime 的后天参数学习。

缺口:

- 目标选择始终偏向当前最强对象, 看清后缺少“腻/累/该看别处”的短期探索机制。
- `ActionOutcomeMemory` 只按 action_id 聚合, 无法学习“move_gaze_to 的参数样式”。
- pending feedback 的 causal window 还没有把 visual gaze event 参数传给结构化学习事件。
- 后天参数经验还没有反向影响 planner 的 gaze candidate。

## 设计

### 1. 视觉探索疲劳

在 `ActionConsequencePlanner` 内增加短期 `visual_target_fatigue`:

- key: 视觉目标 label。
- 每 tick 按现有 action fatigue 类似逻辑衰减。
- 当某目标连续高 gain/high precision 且被 `hold_gaze` 或 `zoom_visual_focus` 选中时, 增加该目标疲劳。
- 在 `_visual_gaze_target_context()` 中, fatigue 不硬排除目标, 而是:
  - 从该目标 score 中扣一部分。
  - 给 score_components 增加 `target_fatigue`。
  - 在 alternatives 中保留被疲劳压低的对象, 方便观测。

语义:

疲劳不是“看过就不能看”, 而是“已经看清的对象短期内少占一点行动预算”。如果它仍然有强认知压/运动/意外, 仍可继续赢。

### 2. 参数化行动记忆

新增 `ActionParameterMemory`。

它是行动后果学习的一部分, 但粒度比 `ActionOutcomeMemory` 更细:

- `ActionOutcomeMemory`: 学某个 action_id 总体好不好。
- `ActionParameterMemory`: 学某个 action_id 的参数样式在什么反馈下更常成功。

对 gaze action 记录:

- `action_id`
- `target`
- `old_center_norm`
- `new_center_norm`
- `delta_norm`
- `movement_distance`
- `bbox_norm`
- `reason`
- `observed_feedback`
- `utility`
- `support`

它不写概念嵌入, 不改变词义/视觉概念距离。它只给行动参数提供后天偏置。

### 3. 后天参数偏置如何参与 planner

在 planner 生成视觉 gaze candidates 前:

1. 从当前视觉目标的 `x/y/bbox` 与当前 gaze state 推导一个 live delta。
2. 查询 `ActionParameterMemory.estimate(action_id="action::move_gaze_to", proposed_params=...)`。
3. 如果历史中类似 delta/目标移动样式成功过:
   - 增加 move_gaze_to base_drive。
   - 在 params 中写入 `learned_parameter_hint`。
   - notes 加 `parameter_memory_bias`。
4. 如果类似样式失败/惩罚较多:
   - 降低 drive 或提高 predicted pressure。

这仍然是软偏置, 不会覆盖认知压/注意力主导的先天触发。

### 4. runtime feedback 接线

当前 runtime 在动作发生后生成 `visual_gaze_control_event/v1`, 但 pending feedback 只保存 selected_actions、feedback_context 和 causal_window。

本轮要把 visual gaze events 放进:

- `action_trace["feedback_context"]["visual_gaze_events"]`
- `action_causal_window["visual_gaze_events"]`

下一 tick `_consume_pending_action_feedback()` 中:

- `ActionOutcomeMemory.record(...)` 仍按 action_id 更新总体行动趋向。
- `ActionParameterMemory.record(...)` 使用 selected_action params + visual_gaze_events + observed_feedback 更新参数化行动样式。
- `_structured_action_outcome_events()` 增加 parameter evidence, 作为白箱审计事件。

### 5. 观测台/回放显示

P1-J-7 已经显示 gaze delta。P1-J-8 需要扩展:

- timeline/播放 frame 展示 fatigue 或 learned parameter hint。
- render model 不参与认知, 只展示 runtime trace。

## 验收标准

1. 单元测试: 连续看清同一个目标后, planner 对该目标产生 `target_fatigue`, 其它视觉对象有机会成为 best target。
2. 单元测试: `ActionParameterMemory` 能记录 gaze delta + feedback, 并对相似 proposed delta 返回正向 drive bias。
3. runtime 测试: gaze action 后下一 tick feedback trace 含 `action_parameter_memory` 和 structured event。
4. 观测台/API: 连续 Capture 8 后播放 buffer 中 gaze_delta 仍存在, timeline 能看到 fatigue/learned hint 字段。
5. 边界测试: 参数记忆不写概念嵌入, 不改变 `state_field_items` 的一等公民原则。
6. 回归: `python -m pytest -q tests` 通过。

## 自审与加强

风险 1: 视觉疲劳变成硬编码扫视。

处理: fatigue 只扣分, 不指定下一个目标。下一个目标仍由当前状态池、注意力、认知压、运动、外围清晰度竞争产生。

风险 2: 后天参数学习变成隐藏规则。

处理: `ActionParameterMemory` 只从真实 selected action + actuator event + feedback 学习, 不预置“向右/向左”的规则。估计结果进入 candidate notes/params, 可审计。

风险 3: 把行动参数学习和概念学习重新割裂成不符合 AP 哲学的特权层。

处理: 状态池里仍一视同仁。行动、控制、反馈 SA 都进入状态池。参数记忆只是行动器需要的连续参数读写器, 类似文本 cursor/span 或视觉 bbox, 是为了让行动能够可学习地落到具体参数, 不是为了把行动排除出认知。

风险 4: 单 tick 转移不明显。

处理: 验收按 5-10 tick。允许 hold gaze 一段时间; 只要在看清且疲劳积累后, 其它对象竞争力上升, 就符合拟人预期。

风险 5: 学到裸动作, 没学参数。

处理: 测试必须断言 `delta_norm`、old/new center、bbox、target、feedback 进入 parameter memory evidence。没有这些参数, 不算通过。

结论: 方案符合 AP 的“先天点火 + 后天经验塑形 + 软竞争 + 白箱可解释”哲学, 可以落地。
