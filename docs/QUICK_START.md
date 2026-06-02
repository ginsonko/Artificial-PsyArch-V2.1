# APV2.1 快速上手指南

**目标读者**：刚接手项目的 AI 模型或开发者  
**阅读时间**：10 分钟

---

## 一、5 分钟了解项目

### 这是什么项目？

APV2.1 是一个**拟人化认知架构原型**，模拟人类的认知过程：
- 不是传统 LLM，而是**持续运行的认知循环**
- 有**记忆、注意力、情绪、行动**等模块
- 能从**闭环统计中学习**，不是硬编码能力

### 当前状态

✅ **已完成**：阶段 1 - 8 通道拟人 NT 情绪系统  
🔄 **进行中**：准备开始阶段 2 - 状态池能量更新语义升级  
📊 **完整性**：75% (目标 100%)

### 核心特点

1. **双能量语义**：real_energy（外源证据）+ virtual_energy（内源预测）
2. **快慢双系统**：快系统全池匹配，慢系统焦点发展
3. **8 通道情绪**：模拟真实神经递质（DA, ADR, OXY, SER, END, COR, NOV, FOC）
4. **白箱可审**：所有决策过程可追踪、可解释

---

## 二、快速运行

### 2.1 运行基本测试

```bash
cd "H:\AP原型实验第二期\APV2.1版本原型测试"

# 测试 8 通道 NT 系统
python test_emotion_8channel.py

# 测试系统集成
python test_acceptance.py
```

### 2.2 运行一个简单示例

```python
from core.runtime.engine import APV21Runtime

# 创建运行时
runtime = APV21Runtime()

# 处理文本
result = runtime.process_text_tick("你好世界")

# 查看情绪状态
emotion_state = result["emotion"]["update"]["emotion_state"]
print("情绪状态:", emotion_state)

# 查看调制参数
modulation = result["emotion"]["modulation"]
print("调制参数:", modulation)
```

---

## 三、关键概念速查

### 3.1 核心术语

| 术语 | 含义 | 示例 |
|------|------|------|
| SA | Stimulus Atom，最小刺激单元 | "你好" 是一个 SA |
| Bn | 当前状态识别 | 识别当前看到的 SA |
| Cn | 未来预测 | 预测接下来会出现的 SA |
| real_energy | 外源证据强度 | 来自传感器的 SA 有高 real_energy |
| virtual_energy | 内源预测强度 | 被预测的 SA 有 virtual_energy |
| cognitive_pressure | 认知压力 | real + virtual 的综合 |
| CFS | Cognitive Feeling Signals | 认知感受信号（惊异、违和感等）|
| NT | NeuroTransmitter | 神经递质（情绪通道）|

### 3.2 8 个情绪通道

| 通道 | 名称 | 作用 |
|------|------|------|
| DA | 多巴胺 | 奖励驱动 |
| ADR | 肾上腺素 | 警觉度 |
| OXY | 催产素 | 联结感 |
| SER | 血清素 | 稳定感 |
| END | 内啡肽 | 痛感缓解 |
| COR | 皮质醇 | 警戒度 |
| NOV | 新奇探索 | 探索倾向 |
| FOC | 焦点锁定 | 注意力锁定 |

### 3.3 主 Tick 流程（简化版）

```
输入文本 → 传感器 → SA 列表
  ↓
状态池注入 → 快系统召回 → 认知感受
  ↓
情绪更新 → 注意力选择 → 慢系统召回
  ↓
行动规划 → 行动执行 → 返回结果
```

---

## 四、必读文档

### 4.1 项目状态（必读）

📄 **`docs/PROJECT_STATUS_AND_ROADMAP.md`**
- 项目概述
- 已完成的工作
- 待完成的工作
- 每个阶段的详细说明

### 4.2 技术实现（必读）

📄 **`docs/TECHNICAL_IMPLEMENTATION_GUIDE.md`**
- 代码结构
- 核心模块实现细节
- 配置系统
- 测试系统
- 常见问题

### 4.3 构建状态（必读）

📄 **`docs/BUILD_STATUS.md`**
- 当前进度
- 九大模块状态
- 关键短板状态
- 最近更新

### 4.4 阶段报告（参考）

📄 **`docs/STAGE1_EMOTION_CHANNEL_REPORT.md`**
- 阶段 1 完成报告
- 8 通道 NT 系统详细说明

📄 **`docs/8CHANNEL_NT_SUMMARY.md`**
- 8 通道 NT 实现总结
- 与 PA 原型的对比

---

## 五、常见任务

### 5.1 查看当前状态

```bash
# 查看项目状态
cat docs/PROJECT_STATUS_AND_ROADMAP.md

# 查看构建状态
cat docs/BUILD_STATUS.md
```

### 5.2 运行测试

```bash
# 8 通道 NT 测试
python test_emotion_8channel.py

# 系统验收测试
python test_acceptance.py
```

### 5.3 查看代码结构

```bash
# 查看核心模块
ls core/

# 查看情绪系统
ls core/emotion/

# 查看配置
cat config/defaults.py
```

### 5.4 调试情绪系统

```python
from core.runtime.engine import APV21Runtime

runtime = APV21Runtime()
result = runtime.process_text_tick("测试")

# 查看完整的情绪 trace
import json
print(json.dumps(result["emotion"], indent=2, ensure_ascii=False))

# 查看白箱解释
print(json.dumps(result["explainability"]["emotion"], indent=2, ensure_ascii=False))
```

---

## 六、重要注意事项

### ⚠️ 不要做的事

1. **不要自作主张设计**
   - ❌ 自己发明新的情绪通道
   - ❌ 自己发明新的认知感受
   - ✅ 严格参考 PA 原型和理论文档

2. **不要破坏现有功能**
   - ❌ 修改代码后不运行测试
   - ❌ 删除白箱输出
   - ✅ 每次修改后运行所有测试

3. **不要忽略文档**
   - ❌ 不看文档就开始写代码
   - ❌ 不更新文档
   - ✅ 先读文档，再写代码，最后更新文档

### ✅ 应该做的事

1. **先读文档**
   - 读 `PROJECT_STATUS_AND_ROADMAP.md` 了解全局
   - 读 `TECHNICAL_IMPLEMENTATION_GUIDE.md` 了解细节
   - 读 `BUILD_STATUS.md` 了解当前状态

2. **测试先行**
   - 修改代码前先运行测试确保基线
   - 修改代码后立即运行测试
   - 添加新功能时先写测试

3. **保持白箱**
   - 所有模块都要输出 trace
   - 所有决策都要可解释
   - 关键逻辑要有注释

---

## 七、下一步做什么？

### 如果你是刚接手的模型

1. **第一步**：阅读本文档（你正在做）
2. **第二步**：阅读 `PROJECT_STATUS_AND_ROADMAP.md`
3. **第三步**：运行测试确保环境正常
4. **第四步**：阅读 `TECHNICAL_IMPLEMENTATION_GUIDE.md`
5. **第五步**：开始阶段 2 的工作

### 如果你要开始阶段 2

1. **阅读**：`docs/CRITICAL_GAPS_AND_ROADMAP.md` 中的阶段 2 说明
2. **参考**：PA 原型的状态池实现
3. **规划**：列出具体的实现步骤
4. **实现**：按步骤实现，每步都测试
5. **文档**：完成后写阶段 2 报告

### 如果你遇到问题

1. **查看文档**：`TECHNICAL_IMPLEMENTATION_GUIDE.md` 的常见问题部分
2. **查看测试**：看看测试是怎么用的
3. **查看 trace**：打印 trace 和 explainability 调试
4. **参考 PA 原型**：看看 PA 原型是怎么实现的

---

## 八、关键文件速查

### 核心代码

| 文件 | 作用 |
|------|------|
| `core/runtime/engine.py` | 主引擎，主 tick 流程 |
| `core/emotion/emotion_state.py` | 8 通道 NT 状态 |
| `core/emotion/emotion_modulator.py` | 8 通道 NT 调制器 |
| `core/state_pool/state_pool.py` | 双能量状态池 |
| `core/attention/selector.py` | 注意力选择器 |
| `core/action/planner.py` | 行动规划器 |
| `config/defaults.py` | 配置文件 |

### 文档

| 文件 | 作用 |
|------|------|
| `docs/PROJECT_STATUS_AND_ROADMAP.md` | 项目状态与路线图 |
| `docs/TECHNICAL_IMPLEMENTATION_GUIDE.md` | 技术实现指南 |
| `docs/BUILD_STATUS.md` | 构建状态 |
| `docs/QUICK_START.md` | 本文档 |

### 测试

| 文件 | 作用 |
|------|------|
| `test_emotion_8channel.py` | 8 通道 NT 测试 |
| `test_acceptance.py` | 系统验收测试 |

---

## 九、联系方式

### 参考资料位置

- **旧仓库**：`H:\AP原型实验第二期\APV2.1版本原型测试\legacy_apv2\`
- **PA 原型**：`H:\PA原型测试\Artificial-PsyArch\`
- **项目文档**：`H:\AP原型实验第二期\APV2.1版本原型测试\docs\`

### 重要提醒

- 这是一个**理论驱动**的项目，不是工程驱动
- 所有设计都要**参考 PA 原型**，不要自作主张
- 保持**白箱可审**，所有决策都要可解释
- **测试先行**，确保不破坏现有功能

---

**最后更新**：2026-05-26  
**维护者**：APV2.1 开发团队  
**状态**：✅ 阶段 1 已完成，准备进入阶段 2

---

## 十、快速命令参考

```bash
# 进入项目目录
cd "H:\AP原型实验第二期\APV2.1版本原型测试"

# 运行测试
python test_emotion_8channel.py
python test_acceptance.py

# 查看文档
cat docs/PROJECT_STATUS_AND_ROADMAP.md
cat docs/TECHNICAL_IMPLEMENTATION_GUIDE.md
cat docs/BUILD_STATUS.md

# 查看代码结构
ls core/
ls core/emotion/
ls memory/
ls sensors/

# 查看配置
cat config/defaults.py
```

---

**祝你顺利！如果有任何问题，先查看文档，再动手实现。**
