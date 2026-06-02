# APV2.1 理论对齐清单

日期：2026-05-26

## 文档目标

本文档用于系统性对照 APV2.1 的理论目标与当前实现状态，明确标注：

1. ✅ **已完全实现** - 符合理论要求，可作为基线
2. 🟡 **已有最小实现但需升级** - 结构正确但语义强度不足
3. ⚠️ **部分实现但存在理论冲突** - 需要重构以对齐理论
4. ❌ **完全未实现** - 尚未落地

---

## 一、九大模块总体对照

### 1. 感受器 (Sensors)

| 子项 | 状态 | 说明 |
|------|------|------|
| 文本感受器 | 🟡 | 已有 `sensors/text/sensor.py`，但规则切分、预算、层次结构仍是 PHASE1_MINIMAL |
| 视觉感受器 | 🟡 | 已通过 `LegacyVisionBridge` 保留旧实现，但未接入新主链 SA 语义 |
| 听觉感受器 | 🟡 | 已通过 `LegacyAudioBridge` 保留旧实现，但未接入新主链 SA 语义 |
| 统一 SA 框架 | 🟡 | 文本已进入 SA，视觉/听觉仍在桥接层 |
| 可重建特征保留 | 🟡 | 视觉轮廓/色彩/亮度信息在 legacy 层保留，但新主链未正式消费 |

**总体评估**：文本感受器已接入新主链，视觉/听觉通过 legacy 桥接保留能力，但多模态统一 SA 语义尚未完成。

---

### 2. 状态池 (State Pool)

| 子项 | 状态 | 说明 |
|------|------|------|
| `real_energy` 字段 | ✅ | 已作为 `PoolEntry` 第一公民字段存在 |
| `virtual_energy` 字段 | ✅ | 已作为 `PoolEntry` 第一公民字段存在 |
| `cognitive_pressure` 字段 | ✅ | 已作为 `PoolEntry` 第一公民字段存在，由 `real - virtual` 计算 |
| 双能量更新语义 | 🟡 | 字段正确，但更新规则仍是 PHASE1_MINIMAL 简化版 |
| 预测错配记录 | ⚠️ | 尚未形成正式残差记录结构 |
| 认知感受投影 | 🟡 | 认知感受已作为 SA 写回状态池，但"投影"子系统未独立 |
| 模块拆分 | ❌ | 尚未拆分为 `entry_store / energy_update / query_view / attention_view / feeling_projection / prediction_trace` |
| 懒惰衰减 | ✅ | 已实现 `last_updated_tick` + `_touch_entry()` 懒惰衰减 |
| 固定预算维护 | ✅ | 已实现 `maintenance_budget` 固定增量维护 |
| R_state 多头读出 | ✅ | 已实现 `read_r_state()` 多头固定预算读出器 |

**总体评估**：双能量字段正确，懒惰衰减和固定预算已落地，但能量更新语义、预测痕迹、模块拆分仍需升级。

---

### 3. 数据库 (Memory Store)

| 子项 | 状态 | 说明 |
|------|------|------|
| posting 索引 | ✅ | 已实现 `PostingIndex` |
| bigram 支持 | ✅ | 已在 `_bigrams()` 中实现 |
| hash vector 嵌入 | ✅ | 已实现 `HashVectorIndex` 作为白箱底座 |
| FAISS/HNSW ANN | ✅ | 已实现 `FaissHnswIndex` 无全库扫描 |
| spacetime 后继索引 | ✅ | 已实现 `TransitionStore` |
| Bn 召回接口 | ✅ | 已实现 `recall_bn()` |
| Cn 后继接口 | ✅ | 已实现 `predict_cn()` |
| 快系统查询入口 | ✅ | 已通过 `recall_bn()` 支持全场查询 |
| 慢系统查询入口 | 🟡 | 已通过 `recall_bn()` 支持焦点查询，但焦点持续化仍需加强 |
| 白箱召回理由 | ✅ | 已实现 `candidate_sources` 和 `score_breakdown` |
| 增量缓存 | ✅ | 已实现 `query_vector_cache` 和 `candidate_cache` |
| 淘汰一致性 | ✅ | 已实现 tombstone + 条件 rebuild 策略 |

**总体评估**：记忆主链已从快照式升级为 posting + bigram + vector + transition 白箱召回，是当前最接近理论目标的模块。

---

### 4. 注意力 (Attention)

| 子项 | 状态 | 说明 |
|------|------|------|
| 能量增益机制 | 🟡 | 已有 `attention_gain` 字段和 `attention_gain_weight` |
| 降噪机制 | 🟡 | 已通过 `fatigue_weight` 实现简单抑制 |
| 焦点选择 | ✅ | 已实现 `AttentionSelector.select()` |
| 焦点维持 | 🟡 | 已有 `continuation_bias`，但焦点疲劳和持续化仍需加强 |
| 焦点疲劳 | 🟡 | 已有 `fatigue` 字段和 `focus_fatigue_step` |
| 外源打断 | 🟡 | 已通过 `real_energy` 外源输入实现隐式打断 |
| 内源持续演化 | 🟡 | 已有 `FocusBuffer` 支持焦点延续，但内源发展链仍需加强 |

**总体评估**：注意力选择已实现，焦点延续已有基础，但焦点持续化、疲劳、打断的强版本仍需升级。

---

### 5. 先天编码 (Innate Encoding)

| 子项 | 状态 | 说明 |
|------|------|------|
| 认知感受触发接口 | ✅ | 已通过 `CognitiveFeelingChannel` 实现 |
| 情绪触发接口 | 🟡 | 已预留 `core/emotion/` 目录，但尚未正式实现 |
| 行动触发接口 | ✅ | 已通过 `ActionConsequencePlanner` 实现 |
| 初始塑形力 | 🟡 | 已通过配置参数实现部分塑形 |
| 可被学到的对象 | 🟡 | 已通过 `OnlineEmbeddingStore` 支持学习，但事件构建仍需完善 |

**总体评估**：先天编码接口已部分落地，但不应被误读为"能力全部来自先天"。

---

### 6. 认知感受通道 (Cognitive Feeling Channels)

| 子项 | 状态 | 说明 |
|------|------|------|
| 惊 (surprise) | ✅ | 已实现并作为 SA 进入状态池 |
| 合理感 (coherence) | ✅ | 已实现并作为 SA 进入状态池 |
| 违和感 (dissonance) | ✅ | 已实现并作为 SA 进入状态池 |
| 正确感 (correctness) | ✅ | 已实现并作为 SA 进入状态池 |
| 把握感 (grasp) | ✅ | 已实现并作为 SA 进入状态池 |
| 期待 (expectation) | ✅ | 已实现并作为 SA 进入状态池 |
| 压力 (pressure) | ✅ | 已实现并作为 SA 进入状态池 |
| 感受 SA 写入记忆 | ✅ | 已通过 `memory.write_snapshot()` 写入 |
| 感受参与召回 | ✅ | 已通过 posting/vector 参与召回 |
| 感受参与焦点竞争 | ✅ | 已通过状态池能量参与注意力选择 |
| 与情绪调制接口 | ⚠️ | 情绪模块尚未正式实现 |
| 与行动偏置接口 | 🟡 | 已通过 `ActionConsequencePlanner` 消费 feelings，但调制链仍需加强 |

**总体评估**：认知感受通道已作为一等公民 SA 接入主链，是当前完成度最高的通道模块。

---

### 7. 情绪通道 (Emotion Channel)

| 子项 | 状态 | 说明 |
|------|------|------|
| 注意力资源调制 | ❌ | 尚未实现 |
| 行动阈值调制 | ❌ | 尚未实现 |
| 奖惩增益调制 | ❌ | 尚未实现 |
| 认知策略偏置 | ❌ | 尚未实现 |
| 慢量调制语义 | ❌ | 尚未实现 |

**总体评估**：情绪通道尚未正式落地，是当前最大的缺口之一。

---

### 8. 行动器与驱动力管理 (Action & Drive)

| 子项 | 状态 | 说明 |
|------|------|------|
| 行动器接口 | ✅ | 已实现 `ActionConsequencePlanner` 和 `TextActionActuator` |
| drive 生成 | 🟡 | 已有基础 drive 计算，但后果预测驱动仍需加强 |
| drive 竞争 | ✅ | 已实现 actuator 冲突消解 |
| drive 衰减 | ✅ | 已实现 `fatigue_decay` |
| drive 叠加 | 🟡 | 已有 `bias` 机制，但叠加规则仍需完善 |
| 行动反馈回流 | ✅ | 已实现 `record_feedback()` 和 feedback SA 写回状态池 |
| 后果预测评估 | ⚠️ | 已有雏形，但"相似状态 -> C* -> 奖惩评估 -> drive 调制"的强版本仍需对齐 |
| 行动经验进入记忆 | ✅ | 已通过 action SA 和 feedback SA 写入记忆 |

**总体评估**：行动系统已有基础框架，但后果预测驱动的强版本仍需升级。

---

### 9. 自适应调参器 (Adaptive Tuner)

| 子项 | 状态 | 说明 |
|------|------|------|
| 偏离监控 | ❌ | 尚未实现 |
| 长期统计调参 | ❌ | 尚未实现 |
| 环境适应 | ❌ | 尚未实现 |
| 回滚机制 | ❌ | 尚未实现 |

**总体评估**：自适应调参器尚未落地。

---

## 二、关键理论要求对照

### 2.1 快系统 / 慢系统必须真正拆开

| 要求 | 状态 | 说明 |
|------|------|------|
| 快系统：全场 -> Bn -> Cn | ✅ | 已实现 `_fast_recall()` 和 `_fast_predict()` |
| 慢系统：焦点 -> Bn' -> Cn' | 🟡 | 已实现 `_slow_recall()` 和 `_slow_predict()`，但焦点持续化仍需加强 |
| 两套链路独立 | ✅ | 已在 runtime 中明确分开 |
| 不只是权重偏置 | ✅ | 快慢系统使用不同查询源（全场 vs 焦点） |

**总体评估**：快慢双系统已结构性拆开，但慢系统的焦点持续发展仍需加强。

---

### 2.2 空 tick 必须被视为正式能力

| 要求 | 状态 | 说明 |
|------|------|------|
| 空 tick 不断链 | ✅ | 已实现 `process_multimodal_tick(text="")` |
| 冷启动 | ✅ | 已实现 `memory_bootstrap=True` |
| memory-only 恢复 | ✅ | 已通过虚能量恢复实现 |
| 焦点续写 | 🟡 | 已有 `FocusBuffer`，但续写链仍需加强 |
| 局部 replay | ⚠️ | 尚未正式实现 |

**总体评估**：空 tick 和冷启动已实现，焦点续写有基础，局部 replay 仍需落地。

---

### 2.3 学习嵌入只能做辅助分支

| 要求 | 状态 | 说明 |
|------|------|------|
| 不替代 Bn 主定义 | ✅ | learned similarity 只作为额外打分项 |
| 不替代 Cn 主定义 | ✅ | learned transition 只作为额外打分项 |
| 本地在线小成本 | ✅ | 已实现固定预算更新 |
| 训练信号来自闭环 | 🟡 | 已有共现和后继统计，但正负样本构建仍需完善 |
| 天然算力上限 | ✅ | 已实现 `token_limit` 和 `per_tick_update_limit` |
| 白箱可审计 | ✅ | 已实现 `learned_contributions` |

**总体评估**：在线学习嵌入已作为辅助分支接入，但事件构建仍需对齐详细设计方案。

---

### 2.4 时间感受与节奏感

| 要求 | 状态 | 说明 |
|------|------|------|
| 主观时间峰生成 | ✅ | 已实现 `TimeFeelingChannel` |
| 间隔变化感受 | ✅ | 已通过 time feeling 实现 |
| 节奏 pattern 感受 | ✅ | 已实现 `RhythmChannel` |
| 时间/节奏 SA 写回状态池 | ✅ | 已实现 |
| 对焦点延续影响 | 🟡 | 已有基础，但影响链仍需加强 |
| 对期待/压力影响 | 🟡 | 已通过 cognitive feelings 间接影响 |
| 时间偏置召回 | ✅ | 已实现 `_time_match()` 和 recall re-ranking |

**总体评估**：时间感受和节奏感已作为 SA 接入主链，时间偏置召回已实现。

---

## 三、当前最关键的理论短板

按理论风险排序：

### 1. 🔴 高优先级（阻碍理论目标实现）

1. **情绪通道完全缺失** - 无法实现中短期慢量调制
2. **状态池能量更新语义仍是简化版** - 双能量字段正确但更新规则不够强
3. **行动后果预测评估链未达强版本** - 缺少"相似状态 -> C* -> 奖惩评估 -> drive 调制"
4. **慢系统焦点持续化不足** - 焦点续写、replay、interruption 仍需加强
5. **预测错配未形成正式残差记录** - 无法支持强版本的预测修正

### 2. 🟡 中优先级（影响理论完整性）

1. **状态池未拆分为子模块** - 影响可维护性和可扩展性
2. **多模态新主链接线未完成** - 视觉/听觉仍在 legacy 桥接层
3. **在线学习嵌入事件构建不完整** - 缺少完整的正负样本构建策略
4. **自适应调参器完全缺失** - 无法实现长期环境适应
5. **局部 replay 未实现** - 影响内源持续演化能力

### 3. 🟢 低优先级（优化项）

1. **文本感受器仍是 PHASE1_MINIMAL** - 功能可用但需优化
2. **注意力选择仍是线性打分器** - 可用但不够精细
3. **观测台数据契约仍需完善** - 影响白箱审计体验

---

## 四、验收实验对照

### 4.1 四类关键实验

| 实验 | 状态 | 说明 |
|------|------|------|
| 同义桥接实验 | ✅ | 已通过 acceptance suite |
| 长距离依赖实验 | ✅ | 已通过 acceptance suite |
| 黄苹果实验 | ✅ | 已通过 acceptance suite |
| 手滑-纠错实验 | ✅ | 已通过 acceptance suite |

**总体评估**：四类关键实验已全部通过，证明主链结构正确。

---

### 4.2 白箱解释能力

| 要求 | 状态 | 说明 |
|------|------|------|
| 为什么这个 Bn 被召回 | ✅ | 已实现 `candidate_sources` 和 `score_breakdown` |
| 为什么这个 Cn 排前 | ✅ | 已实现 successor `score_breakdown` |
| 当前状态池双能量分布 | ✅ | 已在 `snapshot()` 中输出 |
| 当前焦点为什么在这里 | ✅ | 已在 `focus_trace` 中输出 `focus_score` 分解 |
| 学习嵌入贡献了多少 | ✅ | 已实现 `learned_contributions` |
| 感受通道如何参与 | ✅ | 已在 `feelings` 中输出 `derived_from` |

**总体评估**：白箱解释能力已基本具备，可支持理论审计。

---

## 五、总结

### 5.1 当前状态总评

APV2.1 当前状态可概括为：

1. ✅ **主链骨架已立住** - 双能量状态池、快慢双系统、空 tick、冷启动已结构性存在
2. ✅ **记忆主链已升级** - posting + bigram + vector + transition 白箱召回已落地
3. ✅ **认知感受已接入** - 作为一等公民 SA 进入主链
4. ✅ **时间/节奏感受已接入** - 作为 SA 进入主链并支持召回偏置
5. ✅ **行动系统已有框架** - 行动器、反馈回流已实现
6. ✅ **在线学习嵌入已接入** - 作为辅助分支增强召回
7. 🟡 **多模态能力已保留** - 通过 legacy 桥接保留，但新主链接线未完成
8. 🔴 **情绪通道完全缺失** - 是当前最大缺口
9. 🔴 **状态池/行动/慢系统仍需升级** - 结构正确但语义强度不足

### 5.2 与理论目标的对齐度

| 维度 | 对齐度 | 说明 |
|------|--------|------|
| 结构对齐 | 85% | 九大模块中 7 个已有实现或框架 |
| 语义对齐 | 60% | 多数模块仍是最小实现或简化版 |
| 完整性 | 70% | 核心链路已打通，但部分模块缺失 |
| 可扩展性 | 75% | 模块边界清晰，但部分模块仍需拆分 |

### 5.3 下一步优先级

基于理论风险，建议优先级：

1. **P0** - 落地情绪通道
2. **P0** - 升级状态池能量更新语义
3. **P0** - 升级行动后果预测评估链
4. **P1** - 加强慢系统焦点持续化
5. **P1** - 实现预测错配残差记录
6. **P1** - 拆分状态池为子模块
7. **P2** - 完成多模态新主链接线
8. **P2** - 完善在线学习嵌入事件构建
9. **P3** - 落地自适应调参器
10. **P3** - 实现局部 replay

---

## 六、附录：关键文件清单

### 6.1 核心运行时

- `core/runtime/engine.py` - 主运行时编排
- `core/state_pool/state_pool.py` - 双能量状态池
- `core/attention/selector.py` - 注意力选择器
- `core/cognition/sa_registry.py` - SA 注册表

### 6.2 记忆与召回

- `memory/store/memory_store.py` - 记忆主存储
- `memory/retrieval/posting_index.py` - posting 索引
- `memory/retrieval/hash_vector_index.py` - hash 向量索引
- `memory/retrieval/faiss_index.py` - FAISS ANN 索引
- `memory/spacetime/transition_store.py` - 后继转移存储
- `memory/embedding/online_store.py` - 在线学习嵌入
- `memory/short_term/focus_buffer.py` - 焦点缓冲

### 6.3 感受器与通道

- `sensors/text/sensor.py` - 文本感受器
- `sensors/vision/legacy_bridge.py` - 视觉桥接
- `sensors/audio/legacy_bridge.py` - 听觉桥接
- `channels/cognitive_feelings/channel.py` - 认知感受通道
- `channels/time/channel.py` - 时间感受通道
- `channels/rhythm/channel.py` - 节奏感受通道

### 6.4 行动与反馈

- `core/action/planner.py` - 行动后果规划器
- `core/action/text_actuator.py` - 文本行动执行器

### 6.5 观测与验收

- `observatory/trace_view.py` - 白箱追踪视图
- `experiments/acceptance_suite.py` - 验收测试套件
- `scripts/run_acceptance_suite.py` - 验收测试运行器

---

**最后更新**：2026-05-26
