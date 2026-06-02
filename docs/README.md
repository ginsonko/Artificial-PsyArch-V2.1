# APV2.1 文档索引

**最后更新**：2026-05-28  
**用途**：快速找到所需文档

---

## 📚 文档导航

### 性能与主链冷保存

- `ColdSave_BC主链召回语义与参数策略_20260527.md`：B/C 主链召回定义、state/focus 分库、1024+ SA 口径。
- `ColdSave_1024SA性能热点与优化记录_20260527.md`：1024 SA profile、热点结论、已完成优化、后续性能路线。
- `ColdSave_白箱日志轻量化与高性能观测设计_20260527.md`：summary/debug/detail 三层白箱、增量缓存、append-only 日志与非 Python 加速路线。
- `ColdSave_能量驱动在线学习与奖惩行动塑形分离_20260527.md`：在线学习转向实/虚能量与认知压驱动，奖惩保留在行动塑形链路。
- `ColdSave_能量学习长期稳定性实验_20260527.md`：定向能量学习的长期稳定性实验、指标、调参依据。
- `ColdSave_多模态数值召回与黄苹果实验_20260527.md`：native numeric sensor / NumericFeatureIndex 当前落地状态与黄苹果通道化召回实验。
- `ColdSave_行动后果长期学习与奖惩塑形_20260527.md`：长期 outcome memory、反复成败对 drive 的塑形、惩罚虚能量语义与验证结果。
- `ColdSave_APV2.1_native观测台事后重建_20260527.md`：summary refs 事后展开 Bn/Cn、能量、焦点、行动后果、内心世界的观测台数据契约。
- `ColdSave_自适应调参器保守闭环_20260527.md`：长期稳态指标、支持度门控、有界 modulation 建议与回滚策略。
- `ColdSave_慢系统焦点持续化与局部replay_20260527.md`：FocusBuffer episode、慢系统 continuation/replay query、Bn'/Cn' 观测契约与验证结果。
- `ColdSave_慢系统后继偏置设计评估_20260527.md`：上一 tick 注意焦点窗口如何形成下一 tick 焦点续写 bias 的设计评估。
- `ColdSave_慢系统后继偏置落地记录_20260527.md`：`FocusSuccessorBias` 接入 runtime，包含唯一后继、多分支弱化、强现实刺激覆盖和 76 项回归结果。
- `ColdSave_信息相对关系在线学习统计模型设计_20260527.md`：从后继偏置升级为文本/音频/视觉统一相对关系学习层的总体设计。
- `ColdSave_信息相对关系在线学习统计模型_v2施工方案_20260527.md`：相对关系层的 v2 施工方案，明确“统一在线证据框架 + 多个专门统计视图”的边界，以及文本语序、音频时间/音高、视觉空间/运动、多模态绑定、Bn/Cn 接入和验收实验。
- `ColdSave_信息相对关系文本语序层落地记录_20260527.md`：`RelativeRelationStore` 文本语序层落地记录，包含 Bn/Bn' 接入、白箱 trace、性能边界和 73 项回归结果。
- `ColdSave_焦点顺序稳定化落地记录_20260527.md`：注意力原始胜出与慢系统焦点记忆顺序分离，恢复外源文本相对顺序，同时保留认知感受/时间感受作为合法焦点。
- `ColdSave_音频视觉相对关系施工前设计_20260527.md`：施工前算法论证，明确音频/视觉关系学习的数据来源、抽取时机、视觉空间/运动算法、音频趋势算法、Bn/Cn/观测台使用边界和性能预算。
- `ColdSave_相对关系作为结构召回通道纠偏_20260527.md`：纠正“白箱辅助层”误读，明确相对关系是可解释的结构召回通道，必须参与 B/B' 归一化权重与 C/C' 虚能量分配偏置。
- `ColdSave_BC归一化权重与预测能量分配落地记录_20260527.md`：B/B' 归一化权重、per-B 把握/匹配效率、B 有效能量软上限、C/C' 总量分配式预测虚能量和验收结果。
- `ColdSave_注意焦点Family预算与复杂感调制设计_20260527.md`：慢系统焦点窗口 family 上限、raw attention 与 balanced focus 分离、复杂感/简单感短期调制设计。
- `ColdSave_复杂感与简单感trace_only通道落地记录_20260528.md`：复杂感/简单感 runtime load 感受 SA、trace-only suggestion、状态池/记忆/tuner 接入与验收记录。
- `ColdSave_短期运行控制器v1落地记录_20260528.md`：复杂感/简单感消费端 v1，以上一 tick 的 runtime load 调制非语义读出、索引维护和 trace 预算。
- `ColdSave_音频视觉相对关系与内心重建设计总案_20260528.md`：音频/视觉相对关系层施工前总案，说明信息来源、处理链路、学习位置、通道价值、内心画面/音频重建能力与验收标准。
- `ColdSave_焦点高精采样与B召回补全内心重建设计_20260528.md`：下一版多模态重建扩展，定义状态池轻量 SA、焦点高精采样、原始/近原始资产引用、B 召回补全和观测台分层重建。
- `ColdSave_关闭原始资产捷径与状态池内心回放_20260528.md`：纠偏记录，明确默认关闭资产层，观测台只能从状态池 SA/数值通道重建内心画面和合成内心音频。
- `ColdSave_APV2.1拟人时间尺度与测试哲学_20260528.md`：全局测试哲学，确立 1 tick 约 0.1 秒、拟人行为用 5 到 10 tick 连续观察窗口验收，区分工程信号与拟人行为趋势，避免单 tick 机器式硬验收。
- `ColdSave_多模态SA通道与本地在线学习嵌入设计_20260528.md`：下一版施工基线，严谨定义视觉/听觉/文本 SA 通道、焦点高精数值场、B/C 分层内心重建、本地在线学习嵌入层，以及“禁止原始资产回放捷径”的边界。
- `ColdSave_先天规则全量预期与行动器注册总设计_20260528.md`：P0-1 施工前审阅稿，定义 APV2.1 先天编码引擎、全量先天规则预期、八情绪通道触发/影响、行动器冲突域、行动节点注册、疲劳机制与后天主动触发闭环。
- `ColdSave_先天规则引擎P0-1落地记录_20260528.md`：P0-1 落地记录，记录 InnateCodingEngine、行动器/行动节点注册表、SafetyGate、runtime 接入、后天行动学习边界与测试验收。
- `ColdSave_期待压力B锚验证与先天学习事件路由P0-2落地记录_20260528.md`：P0-2 落地记录，补上期待/压力 B-anchor 跨 tick 验证、先天 learning_event 路由、C 预测包行动后果证据和概念学习保护边界。
- `ColdSave_P0-3至P0-5期待压力行动安全观测闭环落地记录_20260528.md`：P0-3 至 P0-5 落地记录，补上 `action::recall_by_expectation` 消费 B 锚、压力锚 SafetyGate 联动、标准外部反馈入口、观测台锚视图和自适应调参器锚指标。
- `ColdSave_先天规则全量闭环落地记录_20260528.md`：全量先天规则表整体闭环落地记录，补上 `action_bias` 独立消费、跨 tick 注意力偏置、视觉/听觉焦点控制行动器、安全门 require_review 阻断、AF-005 惩罚实/虚能量语义和 115 项回归验收。
- `ColdSave_先天规则逐条闭环验证报告_20260528.md`：严格验证报告，逐条核验 77 条先天规则的触发、输出、下游消费、闭环等级与缺口，并记录 9 个代表性闭环场景结果。
- `ColdSave_P0行动语义强闭环施工前设计_20260528.md`：下一步施工前设计，定义 `focus_anchor/release_focus/recall_by_timefelt/replay_episode/wait`、文本 cursor/span、行动竞争动力学与反馈学习边界。
- `ColdSave_P0-A注意力行动控制强闭环详细设计_20260528.md`：P0-A 施工前详细设计，细化 `focus_anchor/inspect_residual/continue_focus/release_focus/diverge_attention` 的信息来源、控制 SA、下一 tick 注意力/慢系统消费、反馈学习边界和验收测试。
- `ColdSave_P0-A注意力行动控制强闭环落地记录_20260528.md`：P0-A 落地记录，新增 ActionControlEffectRouter、跨 tick action attention controls、slow query hints、focus family 调制、action_control 概念学习保护与 125 项回归验收。
- `ColdSave_多模态资产层与分层内心重建v1落地记录_20260528.md`：历史偏航记录。其资产层/asset_ref 内心回放方案已被“状态池数值通道重建”边界取代。
- `ColdSave_多模态资产持久化与焦点高精采样v2落地记录_20260528.md`：历史偏航记录。资产 payload/焦点 tile/WAV 窗口不再作为默认内心回放来源。
- `ColdSave_观测台分层内心渲染模型v1落地记录_20260528.md`：APV2.1-native 渲染模型、静态 HTML 导出、视觉 canvas 与音频 waveform/频段面板的 v1 落地记录。
- `ColdSave_APV2.1_native观测台localhost服务v1落地记录_20260528.md`：历史偏航记录，其中 asset API 作为内心回放来源的部分已废弃。
- `ColdSave_观测台音频真实WAV重建与播放v2落地记录_20260528.md`：历史偏航记录。真实 WAV payload 播放已被状态池数值合成播放取代。

### 🚀 新手必读（按顺序阅读）

1. **[快速上手指南](QUICK_START.md)** ⭐⭐⭐
   - 5 分钟了解项目
   - 快速运行示例
   - 关键概念速查
   - 常见任务
   - **推荐首先阅读**

2. **[项目状态与路线图](PROJECT_STATUS_AND_ROADMAP.md)** ⭐⭐⭐
   - 项目概述与目标
   - 九大核心模块状态
   - 已完成的工作
   - 待完成的工作（详细）
   - 每个阶段的注意事项
   - **了解全局必读**

3. **[技术实现指南](TECHNICAL_IMPLEMENTATION_GUIDE.md)** ⭐⭐⭐
   - 代码结构详解
   - 主 Tick 流程详解
   - 核心模块实现细节
   - 配置系统
   - 测试系统
   - 常见问题与解决方案
   - **开始编码前必读**

---

### 📊 项目状态

4. **[构建状态](BUILD_STATUS.md)** ⭐⭐
   - 当前进度
   - 九大模块状态
   - 关键短板状态
   - 理论对齐度
   - 验收实验状态
   - 最近更新
   - **了解当前状态**

---

### 📝 阶段报告

5. **[阶段 1 完成报告](STAGE1_EMOTION_CHANNEL_REPORT.md)** ⭐⭐
   - 8 通道拟人 NT 系统详细说明
   - 实现内容
   - 验收结果
   - 理论对齐
   - 测试输出示例
   - **了解情绪系统实现**

6. **[8 通道 NT 实现总结](8CHANNEL_NT_SUMMARY.md)** ⭐
   - 问题回顾
   - 解决方案
   - 验证结果
   - 与 PA 原型对比
   - 经验教训
   - **了解情绪系统设计决策**

7. **[阶段 3 行动后果评估链进展报告](STAGE3_ACTION_CONSEQUENCE_EVALUATION_REPORT.md)** ⭐⭐
   - `ActionConsequenceEvaluator`
   - 相似状态后继 action_feedback 经验读出
   - `action_consequence_trace/v1`
   - 四实验回归结果
   - **了解行动后果评估当前落地状态**

8. **[B/C 主链召回语义与参数策略冷保存](ColdSave_BC主链召回语义与参数策略_20260527.md)** ⭐⭐⭐
   - Bn/Cn 与 Bn'/Cn' 的严格定义
   - state/focus 分库、同类 successor 后继
   - 1024+ SA 级 R_state / memory snapshot 参数口径
   - feelings/time 进入认知但 Cn payload 分层的边界
   - **改记忆、状态池、注意力前必读**

---

### 📋 理论文档

9. **[理论对照清单](THEORY_ALIGNMENT_CHECKLIST.md)**
   - 理论对齐度评估
   - 九大模块对照
   - 差距分析

10. **[关键短板与路线图](CRITICAL_GAPS_AND_ROADMAP.md)**
   - 10 个关键短板
   - 优先级划分（P0/P1/P2）
   - 实施路线图

11. **[执行总计划](EXECUTION_MASTER_PLAN.md)**
   - 9 个阶段详细计划
   - 每个阶段的时间估算
   - 依赖关系

---

## 🎯 按需求查找文档

### 我想了解项目

→ 阅读 [快速上手指南](QUICK_START.md)  
→ 阅读 [项目状态与路线图](PROJECT_STATUS_AND_ROADMAP.md)

### 我想开始编码

→ 阅读 [技术实现指南](TECHNICAL_IMPLEMENTATION_GUIDE.md)  
→ 查看 [构建状态](BUILD_STATUS.md) 了解当前进度  
→ 参考 [阶段 1 完成报告](STAGE1_EMOTION_CHANNEL_REPORT.md) 了解已完成的工作

### 我想了解情绪系统

→ 阅读 [阶段 1 完成报告](STAGE1_EMOTION_CHANNEL_REPORT.md)  
→ 阅读 [8 通道 NT 实现总结](8CHANNEL_NT_SUMMARY.md)  
→ 查看代码 `core/emotion/emotion_state.py` 和 `core/emotion/emotion_modulator.py`

### 我想了解下一步做什么

→ 阅读 [项目状态与路线图](PROJECT_STATUS_AND_ROADMAP.md) 的"待完成的工作"部分  
→ 阅读 [构建状态](BUILD_STATUS.md) 的"关键短板状态"部分  
→ 阅读 [关键短板与路线图](CRITICAL_GAPS_AND_ROADMAP.md)

### 我遇到了问题

→ 查看 [技术实现指南](TECHNICAL_IMPLEMENTATION_GUIDE.md) 的"常见问题与解决方案"部分  
→ 查看测试文件 `test_emotion_8channel.py` 和 `test_acceptance.py`  
→ 参考 PA 原型 `H:\PA原型测试\Artificial-PsyArch\`

---

## 📁 文档文件列表

```
docs/
├── README.md                              # 本文档（索引）
├── QUICK_START.md                         # 快速上手指南 ⭐⭐⭐
├── PROJECT_STATUS_AND_ROADMAP.md          # 项目状态与路线图 ⭐⭐⭐
├── TECHNICAL_IMPLEMENTATION_GUIDE.md      # 技术实现指南 ⭐⭐⭐
├── BUILD_STATUS.md                        # 构建状态 ⭐⭐
├── STAGE1_EMOTION_CHANNEL_REPORT.md       # 阶段 1 完成报告 ⭐⭐
├── 8CHANNEL_NT_SUMMARY.md                 # 8 通道 NT 实现总结 ⭐
├── THEORY_ALIGNMENT_CHECKLIST.md          # 理论对照清单
├── CRITICAL_GAPS_AND_ROADMAP.md           # 关键短板与路线图
└── EXECUTION_MASTER_PLAN.md               # 执行总计划
```

---

## 🔗 外部参考资料

### PA 原型（重要参考）

- **位置**：`H:\PA原型测试\Artificial-PsyArch\`
- **重点文件**：
  - `emotion/docs/NT八通道详细设计与现状报告_2026-04-28.md`
  - `emotion/main.py`

### 旧仓库（选择性参考）

- **位置**：`H:\AP原型实验第二期\APV2.1版本原型测试\legacy_apv2\`
- **注意**：旧仓库代码质量参差不齐，选择性参考，不要照搬

---

## 📝 文档更新记录

### 2026-05-28
- ✅ 完成先天规则全量表整体闭环落地：`action_bias` 从行动节点拆出、`attention_bias` 跨 tick 消费、视觉/听觉焦点行动器、安全门 require_review 阻断、AF-005 惩罚能量语义修正，115 项测试通过
- ✅ 落地 P0-3 至 P0-5 期待/压力行动、安全与观测闭环：`recall_by_expectation` 消费 B 锚、pressure anchor 进入 SafetyGate、外部反馈 signal 接口、观测台锚视图、自适应调参器锚指标，108 项测试通过
- ✅ 落地 P0-2 期待/压力 B 锚验证与先天 learning_event 路由：B-anchor 跨 tick 验证、action_feedback 后果证据进入 C 预测包、概念学习保护边界、102 项测试通过
- ✅ 落地 P0-1 InnateCodingEngine 主链：规则表/疲劳/行动节点/情绪增量/SafetyGate/runtime trace/测试覆盖
- ✅ 新增先天规则全量预期与行动器注册总设计，作为 P0-1 InnateCodingEngine + DriveManager 的施工前审阅基线
- ✅ 新增多模态 SA 通道与本地在线学习嵌入设计总案，作为下一版视觉/听觉内心重建与在线学习施工基线
- ✅ 明确原始图片/WAV/asset payload 不能作为默认内心回放来源，只能从状态池/记忆数值通道重建
- ✅ 标记多模态资产层相关文档为历史偏航记录，后续以数值 SA 通道方案继续

### 2026-05-27
- ✅ 创建文档索引（本文档）
- ✅ 新增行动后果长期学习与奖惩塑形冷保存
- ✅ 新增 APV2.1-native 观测台事后重建冷保存
- ✅ 新增自适应调参器保守闭环冷保存
- ✅ 新增信息相对关系在线学习统计模型 v2 施工方案冷保存
- ✅ 新增信息相对关系文本语序层落地记录
- ✅ 新增慢系统后继偏置落地记录
- ✅ 新增焦点顺序稳定化落地记录
- ✅ 新增音频/视觉相对关系施工前设计
- ✅ 新增相对关系结构召回通道理论纠偏

### 2026-05-26
- ✅ 创建快速上手指南
- ✅ 创建项目状态与路线图
- ✅ 创建技术实现指南
- ✅ 更新构建状态
- ✅ 更新阶段 1 完成报告
- ✅ 创建 8 通道 NT 实现总结

---

## 💡 使用建议

### 第一次接触项目

1. 读 [快速上手指南](QUICK_START.md)（10 分钟）
2. 读 [项目状态与路线图](PROJECT_STATUS_AND_ROADMAP.md)（30 分钟）
3. 运行测试确保环境正常
4. 读 [技术实现指南](TECHNICAL_IMPLEMENTATION_GUIDE.md)（1 小时）
5. 开始编码

### 开始新阶段

1. 读 [项目状态与路线图](PROJECT_STATUS_AND_ROADMAP.md) 中该阶段的详细说明
2. 读 [关键短板与路线图](CRITICAL_GAPS_AND_ROADMAP.md) 了解背景
3. 参考 PA 原型的相关实现
4. 列出具体实现步骤
5. 开始编码

### 遇到问题

1. 查看 [技术实现指南](TECHNICAL_IMPLEMENTATION_GUIDE.md) 的常见问题部分
2. 查看相关测试文件
3. 打印 trace 和 explainability 调试
4. 参考 PA 原型

---

## ⚠️ 重要提醒

1. **不要自作主张**：严格参考 PA 原型和理论文档
2. **测试先行**：每次修改后都要运行测试
3. **保持白箱**：所有决策都要可追踪、可解释
4. **更新文档**：完成工作后及时更新文档

---

**最后更新**：2026-05-28  
**维护者**：APV2.1 开发团队  
**状态**：✅ 阶段 1 已完成，准备进入阶段 2
