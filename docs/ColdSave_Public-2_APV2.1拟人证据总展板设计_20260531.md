# ColdSave: Public-2 APV2.1 拟人证据总展板设计

日期: 2026-05-31

## 1. 本轮目标

Public-2 的目标是把 Public-1 的公开展示页升级为更完整的 APV2.1 拟人证据总展板, 新增 LongRun-5 的时间适用性证据, 形成一份更适合给路人、朋友、评论区读者和初次评审看的入口。

它不是新的 AP 认知模块, 也不是新的 runtime 行动规则。它是只读证据表达层:

```text
LongRun-2/3/4/5 已通过证据
-> Public-2 读取关键指标和边界
-> 生成 HTML / Markdown / 摘要 PNG / JSON
-> 不写回 AP runtime、状态池、记忆、行动器或学习层
```

固定边界:

```text
cognition_feedback = none
```

## 2. 为什么需要 Public-2

Public-1 已经能解释 LongRun-2/3/4, 但它缺少 LongRun-5 的长期时间语义。

LongRun-5 的意义很适合公开展示:

- 旧创伤仍可召回, 但当前适用性随天/月时间尺度变淡。
- 新回忆会参与同一召回竞争, 归一化后压低旧创伤的占比。
- 复健会让最近经验进入近因增益期, 出现“找回手感”。
- 旧惩罚的行动后果压迫感会随时间和新反馈下降, 使 drive 恢复空间增加。

这些不是单纯曲线技巧, 而是 AP 的经验系统哲学: 记忆不是被删除, 而是根据当前状态、时间、线索、新经验、疲劳和后果反馈重新分配影响力。

## 3. AP 哲学约束

Public-2 必须遵守以下基线:

1. `1 tick ~= 0.1s`。人类式行为看趋势窗口, 不是单 tick 反射。
2. `C* virtual energy = 预测强烈度/把握, 不是发生次数`。
3. 所有 SA 都是一等公民。外界输入、行动、感受、情绪、反馈、控制节点都可以共同形成状态场。
4. `state_field_items` 是主 Bn 召回视图; trace/关系视图只负责解释和审计, 不负责硬排除。
5. 展示页不改变认知。Public-2 必须保持 `cognition_feedback = none`。
6. 不能把内部行动 drive 说成真实 OS/鼠标键盘外部执行。
7. 不能把分钟级/稀疏采样证据说成小时级/天级真实连续生命体长跑。
8. 不能把当前原型包装成最终开放世界通用智能证明。
9. 必须承认当前原型仍有先天规则和工程脚手架, 但解释清楚它们不是全部能力来源。

## 4. 数据来源

Public-2 读取四个正式 JSON:

- `experiments/longrun2_integrated_evidence/longrun2_integrated_evidence_latest.json`
- `experiments/longrun3_long_episode_dashboard/longrun3_long_episode_dashboard_latest.json`
- `experiments/longrun4_persistence_replay_dashboard/longrun4_persistence_replay_dashboard_latest.json`
- `experiments/longrun5_temporal_applicability_dashboard/longrun5_temporal_applicability_latest.json`

读取策略:

- 指标从 JSON 中读取, 保证展示和真实实验产物一致。
- 面向路人的中文解释由 Public-2 自己生成, 不直接拼接旧源文件的大段文案。这样可以避免上游旧文案发生编码问题时污染公开展板。
- 源 JSON 的 `passed` 和 `cognition_feedback` 必须进入验收条件。

## 5. 展板结构

第一屏要直接给证据, 不能空泛营销化:

- 标题: `APV2.1 拟人认知证据总展板`
- 副标题: 白箱持续认知闭环, 不是一次性生成模型。
- 五个关键指标:
  - LongRun-2 综合能力代表项。
  - LongRun-3 连续拟人时间。
  - LongRun-3 平均异常抢占增益。
  - LongRun-4 持久化一致性。
  - LongRun-5 旧创伤适用性下降。

中段:

- `AP 是什么`
- `不是 Transformer, 但可以和 Transformer 互补`
- `不是纯规则系统, 但当前仍有规则脚手架`
- `四类拟人证据`
  1. 预测、注意、短期记忆、行动倾向。
  2. 长 episode 中的不注意、注意抢占、安静恢复。
  3. 持久化 warm-load 与 Bn/Cn replay。
  4. 时间抚平创伤、新回忆覆盖、复健找回手感。
- `LongRun-2 能力地图`
- `小白常见问题`
- `证明了什么 / 没证明什么`

后段:

- 源产物链接。
- 长期路线建议: 下一步应转向更长 episode、多 seed、真实数据库、真实多模态输入和公开复现实验, 而不是继续堆展示文案。

## 6. 验收标准

Public-2 通过需要:

1. 成功读取 LongRun-2/3/4/5 最新 JSON。
2. 四组 source `passed = true`。
3. 四组 source `cognition_feedback = none`。
4. 页面包含 `APV2.1`、`小白解释`、`哲学解释`。
5. 页面包含 `C* virtual energy = 预测强烈度/把握, 不是发生次数`。
6. 页面包含 `所有 SA 都是一等公民`。
7. 页面包含 `不是 Transformer`。
8. 页面包含 `不是纯规则系统`。
9. 页面包含 `当前原型仍有先天规则和工程脚手架`。
10. 页面包含 `不是最终开放世界通用智能证明`。
11. 页面包含 `内部行动节点 drive, 不是真实 OS/鼠标键盘外部执行`。
12. 页面包含 `真实 PostgreSQL` 边界。
13. 页面包含 `时间抚平创伤`、`新回忆覆盖`、`复健找回手感`。
14. HTML/Markdown/PNG/JSON 全部生成。
15. PNG 为 1280x720 RGB。
16. HTML/Markdown 不包含 `???`、`涓`、`锟` 等编码坏味道。

## 7. 非目标

本轮不做:

- 新 runtime 主链改动。
- 新学习算法。
- 新动作执行器。
- 真实 OS 控制。
- 真实 PostgreSQL 部署。
- 小时级/天级真实连续生命体长跑。
- 论文级最终结论。

Public-2 是“证据怎么讲清楚”的工作, 不是“让 AP 新学会什么”的工作。
