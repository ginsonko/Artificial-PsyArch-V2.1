# APV2.1 技术实现指南

**最后更新**：2026-05-26  
**目标读者**：接手项目的 AI 模型或开发者

---

## 一、代码结构概览

### 1.1 目录结构

```
APV2.1版本原型测试/
├── core/                      # 核心模块
│   ├── runtime/              # 运行时引擎
│   │   └── engine.py         # 主引擎（APV21Runtime）
│   ├── state_pool/           # 状态池
│   │   └── state_pool.py     # 双能量状态池
│   ├── attention/            # 注意力系统
│   │   └── selector.py       # 注意力选择器
│   ├── action/               # 行动系统
│   │   └── planner.py        # 行动规划器
│   ├── emotion/              # 情绪系统（8 通道 NT）
│   │   ├── emotion_state.py  # NT 状态表示
│   │   └── emotion_modulator.py  # NT 调制器
│   └── cognition/            # 认知模块
│       ├── feeling.py        # 认知感受
│       ├── time_feeling.py   # 时间感受
│       └── rhythm.py         # 节奏感受
├── memory/                   # 记忆系统
│   ├── store/               # 记忆存储
│   │   └── memory_store.py  # 记忆存储主类
│   ├── short_term/          # 短期记忆
│   │   └── focus_buffer.py  # 焦点缓冲
│   └── embedding/           # 在线学习嵌入
│       └── online_embedding.py
├── sensors/                 # 传感器
│   └── text_sensor.py       # 文本传感器
├── config/                  # 配置
│   └── defaults.py          # 默认配置
├── docs/                    # 文档
│   ├── PROJECT_STATUS_AND_ROADMAP.md  # 项目状态与路线图
│   ├── BUILD_STATUS.md                # 构建状态
│   ├── STAGE1_EMOTION_CHANNEL_REPORT.md  # 阶段 1 报告
│   └── 8CHANNEL_NT_SUMMARY.md         # 8 通道 NT 总结
└── tests/                   # 测试
    ├── test_emotion_8channel.py  # 8 通道 NT 测试
    └── test_acceptance.py        # 验收测试
```

### 1.2 核心类关系

```
APV21Runtime (主引擎)
├── TextSensor (文本传感器)
├── DualEnergyStatePool (状态池)
├── MemoryStore (记忆存储)
├── FocusBuffer (焦点缓冲)
├── AttentionSelector (注意力选择器)
├── CognitiveFeelingGenerator (认知感受生成器)
├── TimeFeelingDetector (时间感受检测器)
├── RhythmDetector (节奏检测器)
├── EmotionModulator (情绪调制器)
├── ActionConsequencePlanner (行动规划器)
└── OnlineEmbedding (在线学习嵌入)
```

---

## 二、主 Tick 流程详解

### 2.1 完整流程

```python
def process_text_tick(text: str) -> dict:
    """
    主 tick 流程（每次输入一个文本）
    
    流程：
    1. 文本传感 → SA 列表
    2. 状态池更新 → 外源 SA 注入
    3. 快系统召回 → fast_bn, fast_cn
    4. 认知感受生成 → 7 种感受
    5. 情绪更新 → 8 通道 NT 状态
    6. 注意力选择 → 焦点 SA
    7. 慢系统召回 → slow_bn, slow_cn
    8. 行动规划 → 行动选择
    9. 行动执行 → 控制项注入
    10. 返回 trace 和 explainability
    """
```

### 2.2 关键数据流

```
输入文本
  ↓
[TextSensor] → SA 列表（带 real_energy）
  ↓
[StatePool] → 注入外源 SA
  ↓
[MemoryStore] → 快系统召回（fast_bn, fast_cn）
  ↓
[CognitiveFeeling] → 生成 7 种感受
  ↓
[EmotionModulator] → 更新 8 通道 NT 状态
  ↓                   输出调制参数（attention, hdb, action）
  ↓
[AttentionSelector] → 选择焦点 SA（受情绪调制）
  ↓
[MemoryStore] → 慢系统召回（slow_bn, slow_cn）
  ↓
[ActionPlanner] → 规划行动（受情绪调制）
  ↓
[StatePool] → 注入控制项
  ↓
返回 trace 和 explainability
```

---

## 三、核心模块实现细节

### 3.1 状态池（DualEnergyStatePool）

**文件**：`core/state_pool/state_pool.py`

**核心概念**：
- **双能量语义**：
  - `real_energy`：外源证据强度（来自传感器）
  - `virtual_energy`：内源预测强度（来自记忆预测）
- **cognitive_pressure**：认知压力（real + virtual 的综合）
- **固定预算读出**：每 tick 只读出固定数量的 SA，不遍历全池

**关键方法**：
```python
def apply_external_items(items, tick_index):
    """注入外源 SA（来自传感器或控制项）"""
    # 设置 real_energy
    # 初始化 virtual_energy
    # 计算 cognitive_pressure

def snapshot():
    """固定预算读出（R_state）"""
    # 多头读出：recent, anchor, global
    # 每头限制数量
    # 返回 snapshot

def decay():
    """能量衰减"""
    # real_energy 衰减
    # virtual_energy 衰减
    # 淘汰低能量 SA
```

**当前问题**：
- ⚠️ 能量更新规则是简化版，需要升级（阶段 2）
- ⚠️ 预测错配未形成正式残差记录（阶段 5）

### 3.2 情绪系统（EmotionModulator）

**文件**：`core/emotion/emotion_state.py`, `core/emotion/emotion_modulator.py`

**核心概念**：
- **8 通道拟人 NT 系统**：模拟真实神经递质
- **向基线衰减**：不是向 0，而是向"性格基线"回归
- **软饱和公式**：防止通道"打满"

**8 个通道**：
| 通道 | 名称 | 基线 | 衰减率 | 作用 |
|------|------|------|--------|------|
| DA | 多巴胺 | 0.12 | 0.91 | 奖励驱动 |
| ADR | 肾上腺素 | 0.05 | 0.85 | 警觉度 |
| OXY | 催产素 | 0.12 | 0.93 | 联结感 |
| SER | 血清素 | 0.18 | 0.94 | 稳定感 |
| END | 内啡肽 | 0.10 | 0.91 | 痛感缓解 |
| COR | 皮质醇 | 0.06 | 0.86 | 警戒度 |
| NOV | 新奇探索 | 0.08 | 0.89 | 探索倾向 |
| FOC | 焦点锁定 | 0.10 | 0.92 | 注意力锁定 |

**关键方法**：
```python
def update(cognitive_feelings, reward, punishment):
    """
    更新 NT 状态
    
    流程：
    1. 衰减（向基线回归）
    2. CFS → NT 映射
    3. Rwd/Pun → NT 映射
    4. 应用增量（软饱和）
    """

def get_modulation():
    """
    输出调制参数
    
    返回：
    {
        "attention": {
            "resource_multiplier": ...,
            "top_n_adjustment": ...,
            "threshold_adjustment": ...
        },
        "hdb": {
            "learning_rate_multiplier": ...,
            "propagation_multiplier": ...,
            "forgetting_multiplier": ...
        },
        "action": {
            "threshold_adjustment": ...,
            "reward_gain_multiplier": ...,
            "exploration_bias": ...
        }
    }
    """
```

**重要公式**：
```python
# 向基线衰减
decayed = baseline + (current - baseline) * decay_ratio

# 软饱和（正增量）
gap = max_value - current
after = max_value - gap * exp(-delta / soft_cap_k)
```

### 3.3 注意力选择（AttentionSelector）

**文件**：`core/attention/selector.py`

**核心概念**：
- 基于 `cognitive_pressure` 选择焦点 SA
- 支持延续偏置（continuation_bias）
- 受情绪调制影响

**关键方法**：
```python
def select(attention_rows, previous_focus_labels, emotion_modulation):
    """
    选择焦点 SA
    
    评分公式：
    base_score = (
        cognitive_pressure * pressure_gain
        + attention_gain * attention_gain_weight
        + virtual_energy * 0.25
        - fatigue * fatigue_weight
        + continuation_bonus
    )
    
    final_score = base_score * emotion_modulation["attention"]["resource_multiplier"]
    """
```

### 3.4 行动规划（ActionConsequencePlanner）

**文件**：`core/action/planner.py`

**核心概念**：
- 生成行动候选（continue_focus, inspect_residual, replay_recent_context, etc.）
- 基于 drive 选择行动
- 受情绪调制影响

**关键方法**：
```python
def plan(tick_index, state_snapshot_items, fast_bn, fast_cn, slow_bn, slow_cn,
         cognitive_feelings, rhythm_trace, time_trace, emotion_modulation):
    """
    规划行动
    
    流程：
    1. 生成行动候选
    2. 计算每个候选的 drive
    3. 应用情绪调制到阈值
    4. 选择 drive 最高且超过阈值的行动
    """
```

**行动候选**：
- `action::continue_focus`：继续当前焦点
- `action::inspect_residual`：检查预测残差
- `action::replay_recent_context`：回放近期上下文
- `action::stabilize_prediction`：稳定预测
- `action::wait`：等待

---

## 四、配置系统

**文件**：`config/defaults.py`

**核心配置类**：
```python
@dataclass(frozen=True)
class RuntimeConfig:
    text_sensor: TextSensorConfig
    state_pool: StatePoolConfig
    memory: MemoryConfig
    attention: AttentionConfig
    short_term: ShortTermConfig
    cognitive_feelings: CognitiveFeelingConfig
    time_feeling: TimeFeelingConfig
    rhythm: RhythmConfig
    action: ActionConfig
    online_embedding: OnlineEmbeddingConfig
    emotion: EmotionConfig  # 8 通道 NT 配置
    allow_memory_bootstrap: bool = True
```

**情绪配置**：
```python
@dataclass(frozen=True)
class EmotionConfig:
    enabled: bool = True
    cfs_gain: float = 1.0        # CFS → NT 映射增益
    rwd_pun_gain: float = 1.0    # Rwd/Pun → NT 映射增益
```

---

## 五、测试系统

### 5.1 单元测试

**8 通道 NT 测试**（`test_emotion_8channel.py`）：
- ✅ 8 通道初始化测试
- ✅ 向基线衰减测试
- ✅ CFS → NT 映射测试
- ✅ NT 调制参数输出测试
- ✅ 软饱和公式测试
- ✅ 系统集成测试

### 5.2 验收测试

**系统验收测试**（`test_acceptance.py`）：
- ✅ 基本文本处理测试
- ✅ 空 tick 延续测试
- ✅ 情绪调制集成测试

### 5.3 核心实验

**四类核心实验**（需要创建）：
1. 同义桥接实验
2. 长距离依赖实验
3. 黄苹果实验
4. 手滑-纠错实验

---

## 六、白箱输出系统

### 6.1 Trace 结构

每个 tick 返回的 `trace` 包含：
```python
{
    "state_pool": {...},           # 状态池快照
    "fast_recall": {...},          # 快系统召回
    "slow_recall": {...},          # 慢系统召回
    "attention": {...},            # 注意力选择
    "cognitive_feelings": {...},   # 认知感受
    "time_feeling": {...},         # 时间感受
    "rhythm": {...},               # 节奏感受
    "emotion": {                   # 情绪系统
        "update": {
            "decay": {...},
            "cfs_deltas": {...},
            "rwd_pun_deltas": {...},
            "emotion_state": {...}
        },
        "modulation": {
            "attention": {...},
            "hdb": {...},
            "action": {...}
        }
    },
    "action": {...},               # 行动规划
    "action_feedback": {...}       # 行动反馈
}
```

### 6.2 Explainability 结构

每个 tick 返回的 `explainability` 包含：
```python
{
    "state_pool": {...},
    "attention": {...},
    "cognitive_feelings": {...},
    "time_feeling": {...},
    "rhythm": {...},
    "emotion": {
        "state": {...},            # 当前 NT 状态
        "cfs_deltas": {...},       # CFS 增量
        "rwd_pun_deltas": {...},   # Rwd/Pun 增量
        "modulation": {...}        # 调制参数
    },
    "action": {...}
}
```

---

## 七、常见问题与解决方案

### 7.1 如何添加新的 NT 通道？

**不要这样做！** 8 个通道是基于 PA 原型的拟人化设计，不应该随意添加或删除。

如果确实需要修改，必须：
1. 参考 PA 原型的设计文档
2. 更新 `NT_CHANNEL_META`
3. 更新 CFS → NT 映射规则
4. 更新 Rwd/Pun → NT 映射规则
5. 更新调制参数计算
6. 更新所有测试

### 7.2 如何修改情绪调制参数？

在 `core/emotion/emotion_modulator.py` 的 `get_modulation()` 方法中修改：

```python
def get_modulation(self) -> dict:
    da = self.state.get_channel("DA")
    # ... 获取其他通道
    
    # 修改这里的公式
    attention_modulation = {
        "resource_multiplier": _round4(
            1.0 + da * 0.35 + foc * 0.28 - cor * 0.18
        ),
        # ...
    }
```

**注意**：修改后要重新运行所有测试！

### 7.3 如何调试情绪系统？

1. 查看 `trace["emotion"]` 了解每个 tick 的情绪变化
2. 查看 `explainability["emotion"]` 了解调制参数的计算过程
3. 使用 `test_emotion_8channel.py` 进行单元测试
4. 打印 NT 状态观察变化趋势

### 7.4 如何确保不破坏现有功能？

每次修改后运行：
1. `python test_emotion_8channel.py` - 8 通道 NT 测试
2. `python test_acceptance.py` - 系统验收测试
3. 四类核心实验（如果已实现）

---

## 八、下一步工作指南

### 8.1 阶段 2：状态池能量更新语义升级

**目标文件**：
- `core/state_pool/state_pool.py`（修改）
- `core/state_pool/energy_updater.py`（新建）

**关键任务**：
1. 实现预测错配检测
2. 根据错配更新能量
3. 记录残差信息

**参考**：
- PA 原型的状态池实现
- `docs/CRITICAL_GAPS_AND_ROADMAP.md` 中的详细说明

**测试要求**：
- 能量更新正确反映预测准确度
- 残差记录完整
- 不破坏现有的固定预算读出

### 8.2 阶段 3：行动后果评估链强化

**目标文件**：
- `core/action/planner.py`（修改）
- `core/action/consequence_evaluator.py`（新建）

**关键任务**：
1. 实现多步后果推演
2. 强化后果预测模型
3. 接入情绪调制

**参考**：
- PA 原型的行动系统实现
- 当前的行动规划器实现

**测试要求**：
- 后果预测准确度提升
- 多步推演逻辑正确
- 情绪调制生效

---

## 九、重要提醒

### 9.1 设计原则

1. **不要自作主张**：严格参考 PA 原型和理论文档
2. **保持拟人化**：所有设计要符合拟人化认知架构
3. **白箱可审**：所有决策过程要可追踪
4. **渐进式升级**：每次只改一个模块

### 9.2 代码规范

1. **类型注解**：所有函数都要有类型注解
2. **文档字符串**：关键函数要有文档字符串
3. **测试先行**：每个模块都要有测试
4. **白箱输出**：所有模块都要输出 trace

### 9.3 Git 提交规范

```
feat: 添加新功能
fix: 修复 bug
refactor: 重构代码
test: 添加测试
docs: 更新文档
```

---

**最后更新**：2026-05-26  
**维护者**：APV2.1 开发团队  
**状态**：✅ 阶段 1 已完成
