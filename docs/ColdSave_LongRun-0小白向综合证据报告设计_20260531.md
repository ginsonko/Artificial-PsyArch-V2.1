# ColdSave: LongRun-0 小白向综合证据报告设计
日期: 2026-05-31
阶段: 设计

## 1. 本轮目标

LongRun-0 的目标不是马上做数小时级长跑, 而是把当前已经通过的 P1-I-3 和 P1-J-22 强证据整理成一个面向小白的可视化证据报告。

它要回答外行最关心的几个问题:

1. AP 到底证明了什么?
2. 它是不是只是在跑 if-else 规则?
3. 它有没有学习和泛化雏形?
4. 它和神经网络/Transformer 有什么关系?
5. 当前证据有什么意义, 又有什么边界?

本轮报告只使用已经产生的实验产物:

- P1-I-3: 长期预测误差综合课程, 证明噪声经验后 Bn/Cn/C* 趋势改善。
- P1-J-22: 300 tick 长场景注意抢占梯度, 证明熟悉稳定输入不抢注意, 异常输入可抢占, 安静后可恢复未完成思路。

## 2. 哲学约束

### 2.1 展示只读

报告页必须明确:

```text
cognition_feedback = none
```

它只能读取实验 JSON 并画图, 不能写回 runtime、状态池、记忆、planner 或行动器。

### 2.2 不夸大成熟度

报告可以说“已经证明了若干 APV2.1 原型能力”, 但不能说“已经证明完整通用智能”。正确边界是:

- 短期可靠性证据已经很强;
- 多模态、注意、短期记忆、预测误差已有可复现实验;
- 最终还需要小时级/天级长跑、持久化冷启动和更开放环境测试。

### 2.3 保留 AP 术语, 但先给直觉解释

小白版报告要先解释:

```text
状态池 = 系统此刻的认知背景
Bn = 记忆里和当前状态最像的历史对象
Cn/C* = 这些历史对象接下来发生过什么, 于是当前会预期什么
认知压 = 现实和预测不一致时的压力
```

再给技术字段, 避免一上来堆缩写。

### 2.4 C* 虚能量语义不能写错

报告必须写清:

```text
C* virtual energy = 在固定预测预算下的预测强烈度/把握
不是事件发生次数
```

多 B 聚合强于 top-1 Cn, 表示多个历史经验共同支持同一预测, 不是同一事件被重复计算成多次发生。

### 2.5 拟人时间尺度

报告必须写清:

```text
1 tick ~= 0.1s
APV2.1 不按单 tick 反射判定, 而按 5-10 tick 或更长趋势窗口判断。
```

P1-J-22 的 300 tick 约 30 秒, 这是面向人类观察更有意义的证据。

## 3. 产物设计

新增:

- `experiments/longrun0_public_evidence_report.py`
- `scripts/run_longrun0_public_evidence_report.py`
- `tests/test_longrun0_public_evidence_report.py`
- `docs/ColdSave_LongRun-0小白向综合证据报告落地报告_20260531.md`

生成:

- `experiments/longrun0_public_evidence_report/longrun0_public_evidence_latest.json`
- `experiments/longrun0_public_evidence_report/APV21_LongRun0_public_evidence_report.html`
- `experiments/longrun0_public_evidence_report/APV21_LongRun0_public_evidence_report.md`
- `experiments/longrun0_public_evidence_report/prediction_error_chart.svg`
- `experiments/longrun0_public_evidence_report/cstar_strength_chart.svg`
- `experiments/longrun0_public_evidence_report/attention_gradient_chart.svg`

## 4. 图表设计

### 4.1 预测误差下降图

展示:

- `long_horizon_prediction_error`: initial error -> final error
- `continuous_multimodal_prediction_error`: initial error -> final error

小白解释:

系统一开始不知道接下来会发生什么, 经过多轮噪声经验后, 对正确后继的预测更接近真实后继, 错误后继不再占主导。

### 4.2 C* 聚合强度图

展示:

- final C* correct virtual
- final top1 Cn correct virtual

小白解释:

不是只靠单条记忆猜答案, 而是多个相似历史对象一起形成预测场。

### 4.3 注意抢占梯度图

展示 P1-J-22:

- stable_long side gaze rate
- weak/medium/strong anomaly side gaze rate
- motion / drive 指标

小白解释:

熟悉稳定的背景不会机械抢注意力; 异常、移动、违和更容易把视线拉过去; 安静后还能恢复之前未完成的想法。

## 5. 验收标准

LongRun-0 通过需要:

1. 能成功读取 P1-I-3 和 P1-J-22 最新产物。
2. 生成 JSON、HTML、Markdown、三张 SVG 图。
3. HTML 明确显示 `cognition_feedback = none`。
4. HTML/Markdown 包含小白解释和技术边界。
5. 预测误差图包含两条主证据。
6. C* 图能显示聚合强于 top-1。
7. 注意图能显示稳定场景和异常场景差异。
8. 新增 pytest 通过。
9. 相邻 P1-I/P1-J 回归通过。
10. 用浏览器打开 HTML 验收, 截图保存。

## 6. 本轮不做

- 不重新跑 300 tick 生成新认知证据, 只读取 P1-J-22 已有产物。
- 不做外部发布网页。
- 不接真实外部行动器。
- 不做最终学术论文结论。

本轮是“证据表达层”的加强, 目标是让现有强证据变得直观、稳定、适合展示。
