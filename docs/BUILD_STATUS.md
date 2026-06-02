# APV2.1 构建状态

**最后更新**：2026-05-27

---

## 当前进度

### 已完成阶段

#### ✅ 阶段 0：基线固化（已完成）
- 理论对照清单
- 关键短板识别
- 实施路线图

#### ✅ 阶段 1：情绪通道落地（已完成，2026-05-26）
- 8 通道拟人 NT 系统
- 向基线衰减机制
- 软饱和公式
- CFS/Rwd/Pun → NT 映射
- NT → 调制参数输出
- 主链接入
- 白箱输出
- 测试验收

**详细报告**：[STAGE1_EMOTION_CHANNEL_REPORT.md](./STAGE1_EMOTION_CHANNEL_REPORT.md)

### 进行中阶段

#### 🔄 阶段 2：状态池能量更新语义升级（已落地核心闭环，继续增强）
- 已完成：预测验证 trace、正式 residual bucket、懒惰衰减、固定预算维护、R_state 多头读出、默认 1024+ SA 级 fast query 预算
- 仍需增强：状态池子模块拆分、感受/时间对注意力权重的分解式白箱调制、memory-only recovery 语义细化
- 负责模块：`core/state_pool/`

#### 🔄 阶段 2B：慢系统焦点持续化与局部 replay（后端主链已落地，继续增强）
- 已完成：`FocusBuffer` episode 化、continuation/replay query 分层、`focus_continuation_trace/v1`
- 已接入：慢系统 `Bn'/Cn'` 使用 current focus + continuation + bounded replay，但仍保持 `memory_kind="focus"`
- 已接入：summary trace 与 `reconstruct_tick_observatory` 暴露焦点 episode/replay 信息
- 仍需增强：interruption/resumption、长期 replay 治理、内心想法/画面/听觉前端展示
- 负责模块：`memory/short_term/`、`core/runtime/`、`observatory/`

#### 🔄 阶段 3：行动后果预测评估链强化（已开始）
- 已完成：`ActionConsequenceEvaluator` 读取相似状态后继里的 `action_feedback`，形成 `action_consequence_trace/v1`
- 已接入：planner 以 support-gated 方式融合经验 reward/punishment/correctness/pressure，并在候选 action 中输出 `experience_support`
- 已完成：有界多步 C* 推演与 `action_causal_window/v1` 因果窗口
- 已完成：`ActionOutcomeMemory` 长期统计反复成功/失败，输出 outcome drive bias；惩罚反馈以 virtual_energy 进入状态池
- 仍需增强：更细 outcome 分类、外部奖惩接口、行动冲突动力学、长期调参器接入

---

## 理论对齐度

| 维度 | 当前 | 目标 | 差距 | 变化 |
|------|------|------|------|------|
| 结构对齐 | 89% | 100% | 11% | ↑ |
| 语义对齐 | 72% | 95% | 23% | ↑ |
| 完整性 | 82% | 100% | 18% | ↑ |
| 可扩展性 | 80% | 95% | 15% | ↑ |

---

## 九大模块状态

### 1. 状态池（双能量）
- **状态**：🟡 核心语义已升级，仍需拆分和增强
- **当前**：字段正确；预测验证、残差桶、R_state 固定预算、多头读出已接入
- **下一步**：子模块拆分、感受调制项白箱化、memory-only recovery 细化

### 2. 快系统 / 慢系统
- **状态**：✅ 已实现
- **当前**：主链已立住
- **下一步**：阶段 4 焦点持续化

### 3. 记忆召回
- **状态**：✅ 已实现
- **当前**：posting + bigram + sequence + 独立 FAISS/HNSW ANN + transition；state/focus 分库召回与同类 Cn 后继
- **下一步**：阶段 6 学习嵌入事件构建

### 4. 注意力选择
- **状态**：✅ 已实现
- **当前**：支持情绪调制
- **下一步**：无

### 5. 认知感受
- **状态**：✅ 已实现
- **当前**：7 种感受作为一等公民
- **下一步**：无

### 6. 情绪通道
- **状态**：✅ 已实现（2026-05-26，重新实现）
- **当前**：8 通道拟人 NT 系统 + 向基线衰减 + 软饱和 + 调制接口
- **下一步**：无

### 7. 时间 / 节奏感受
- **状态**：✅ 已实现
- **当前**：时间感受和节奏感受已接入
- **下一步**：无

### 8. 行动系统
- **状态**：🟡 强版本核心闭环已落地，继续增强
- **当前**：支持情绪调制、行动反馈回流、相似状态后继 action_feedback 经验读出、有界多步 C*、行动因果窗口、长期 outcome memory、反复成败 drive 塑形、惩罚虚能量反馈
- **下一步**：更细 outcome 分类、外部奖惩接口、行动冲突动力学、长期调参器接入

### 9. 在线学习嵌入
- **状态**：🟡 需完善
- **当前**：基础实现
- **下一步**：阶段 6 事件构建完善

---

## 关键短板状态

### P0 级（必须立即解决）

1. ✅ **情绪通道完全缺失** - 已解决（2026-05-26，重新实现为 8 通道拟人 NT 系统）
2. 🔄 **状态池能量更新语义仍是简化版** - 核心闭环已升级，剩余为模块拆分与语义增强
3. 🔄 **行动后果预测评估链未达强版本** - 已接入相似状态后继反馈评估、有界多步 C* 和因果窗口，继续补负样本与长期调参

### P1 级（影响理论完整性）

4. ⏳ **慢系统焦点持续化不足**
5. ✅ **预测错配未形成正式残差记录** - 已通过 `ResidualTracker` 与 `prediction_energy_trace/v1` 解决
6. ⏳ **状态池未拆分为子模块**

### P2 级（优化项）

7. 🔄 **多模态新主链接线未完成** - native numeric sensor / NumericFeatureIndex 已落地，剩余真实素材鲁棒性、内心重建前端与更强 handle 学习
8. 🔄 **在线学习嵌入事件构建不完整** - 定向能量学习和多模态 handle continuity 已落地，剩余更完整事件分类与长期治理
9. 🔄 **自适应调参器完全缺失** - 保守观察/建议层已落地，剩余消费端接入与长期持久化
10. 🔄 **局部 replay 强版本继续增强** - 后端 focus continuation/replay query 已落地，剩余 interruption/resumption、长期 replay 治理与前端展示

---

## 验收实验状态

### 四类核心实验

1. ✅ **同义桥接实验** - 通过
2. ✅ **长距离依赖实验** - 通过
3. ✅ **黄苹果实验** - 通过
4. ✅ **手滑-纠错实验** - 通过

---

## 近期里程碑

| 里程碑 | 预计完成 | 状态 |
|--------|---------|------|
| M1：情绪通道落地 | Day 3 | ✅ 已完成 |
| M2：状态池语义升级 | Day 7 | 🔄 核心闭环已落地，继续增强 |
| M3：行动后果评估强化 | Day 12 | 🔄 多步 C*、因果窗口、长期 outcome memory 已落地，继续增强 |

---

## 最近更新

### 2026-05-26
- ✅ 完成阶段 1：情绪通道落地（重新实现）
- ✅ 实现 8 通道拟人 NT 系统（DA, ADR, OXY, SER, END, COR, NOV, FOC）
- ✅ 实现向基线衰减机制（不是向 0）
- ✅ 实现软饱和公式（防止通道打满）
- ✅ 实现 CFS → NT 映射
- ✅ 实现 Rwd/Pun → NT 映射
- ✅ 实现 NT → 调制参数输出（attention, hdb, action）
- ✅ 接入主链（注意力 + 行动）
- ✅ 白箱输出完整
- ✅ 测试全部通过
- 📊 完整性保持 75%

### 2026-05-27
- ✅ `expectation_pressure` 独立通道已接入状态池、行动、thought_view 与 explainability
- ✅ 修复 residual `first_tick=0` 被误显示为 `-1` 的边界问题
- ✅ 预测 trace / residual summary 已反哺认知感受与行动驱动
- ✅ 修复 `expectation_pressure` 作为 derived channel 抢占 successor core payload 的问题
- ✅ 手滑-纠错实验恢复 pass，`replay_recent_context` 能触发 `text_action::revise`
- ✅ 新增 `ActionConsequenceEvaluator`：相似状态 -> Cn 后继 -> action_feedback -> 经验奖惩估计 -> drive 调制
- ✅ 行动后果评估升级为有界多步 C*：`max_horizon=3`、`branching=3`、`max_successor_rows=12`
- ✅ 新增 `action_causal_window/v1`：记录 action -> outcome window，并写入 `action_feedback` 的 `anchor_meta`
- ✅ consequence evidence 暴露 `outcome_window_count` / `outcome_windows`，能解释经验奖惩来自哪个行动窗口
- ✅ 新增测试 `test_action_consequence_trace_uses_successor_feedback_evidence`
- ✅ 新增测试 `test_action_consequence_trace_keeps_bounded_multistep_paths`
- ✅ 新增测试 `test_action_feedback_preserves_causal_window_for_future_learning`
- ✅ 新增 `ActionOutcomeMemory`：长期统计 action reward/punishment/correctness/pressure，形成 support-gated drive bias
- ✅ 惩罚反馈以 `virtual_energy` 进入 `action_feedback::*`，奖励/正确性以 `real_energy` 进入，奖惩塑形不污染概念学习
- ✅ 新增 `action_outcome_learning` 实验：反复失败抑制 drive，反复成功增强 drive，惩罚虚能量可白箱解释
- ✅ 新增 APV2.1-native 观测台事后重建：`reconstruct_tick_observatory` 展开 Bn/Cn、能量、焦点、行动后果、内心世界
- ✅ 新增 `AdaptiveTuner`：长期 EMA 指标、支持度门控、有界 modulation 建议、回滚保护；runtime trace 已暴露 `tuner`
- ✅ 慢系统焦点持续化与局部 replay 后端落地：`FocusBuffer` episode、`focus_continuation_trace/v1`、current_focus / focus_continuation / focus_replay 三类 query 来源
- ✅ 观测台事后重建已暴露慢系统 focus continuation/replay；修复 `tick_index=0` / `episode_id=0` 误显示为 `-1` 的白箱边界
- ✅ B/C 主链强化：state/focus 独立 ANN、sequence posting、1024+ SA 级 `R_state` fast query、手滑纠错 replay 优先级恢复
- ✅ 性能热路径优化：`PoolEntry.as_dict()` 去除 dataclass 深拷贝；SARegistry phrase competition 改为索引查找；snapshot features / energy profile 增加写入期缓存
- ⚠️ 性能现状：保守档可接近 100ms；512/1024 级连续大输入仍需继续优化，不应虚标为已稳定 100ms
- ✅ 冷保存：[ColdSave_BC主链召回语义与参数策略_20260527.md](ColdSave_BC主链召回语义与参数策略_20260527.md)
- ✅ 验证：`python -m pytest -q tests`（71 passed）
- ✅ 验证：`python -m pytest -q tests\test_phase1_text_chain.py -k "focus or slow or replay"`（8 passed）
- ✅ 验证：`python test_emotion_8channel.py`（passed）
- ✅ 验证：`python test_acceptance.py`（passed）
- ✅ 验证：`python scripts\run_acceptance_suite.py`（四实验全部 pass）
- ✅ 验证：`python scripts\run_action_outcome_learning.py`（passed）
- ✅ 验证：`python scripts\run_energy_learning_stability.py`（passed）
- ✅ 验证：`python scripts\run_numeric_multimodal_recall.py`（passed）

---

**下一步行动**：接入调参器消费端、长期数据治理与索引一致性；随后推进 APV2.1-native 内心重建前端。
