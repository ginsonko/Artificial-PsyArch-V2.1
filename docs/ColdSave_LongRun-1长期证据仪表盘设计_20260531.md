# ColdSave: LongRun-1 长期证据仪表盘设计

日期: 2026-05-31

## 1. 目标

LongRun-1 的目标是把 LongRun-0 从“单次综合证据报告”推进为“可持续更新的长期证据仪表盘”。

它要回答的问题不是“AP 是否已经是最终通用智能”, 而是:

1. 同一类能力在更长 tick 窗口中是否仍然稳定。
2. 换不同外界扰动 seed 后, 关键趋势是否还成立。
3. 定期采样 Bn/Cn/C*、注意、行动、短期记忆、重建帧后, 是否能形成可追踪证据链。
4. 失败或边界条件是否被保留下来, 而不是被展示层藏掉。

## 2. AP 哲学边界

LongRun-1 只做证据聚合和只读展示, 不新增 AP 认知捷径。

必须守住:

- `1 tick ~= 0.1s`。
- 拟人行为按 5-10 tick 或更长趋势窗口判断, 不按单 tick 反射判死刑。
- C* virtual energy 表示固定预测预算下的预测强烈度/把握, 不是事件发生次数。
- 所有 SA 仍是一等公民。报告层不得把 action/feeling/emotion/feedback 从主认知哲学中排除。
- `cognition_feedback = none`; 仪表盘不写回 runtime、状态池、记忆、行动器或学习层。
- 随机 seed 只用于外界场景扰动和报告复现, 不能用来给 AP 内部认知直接提示答案。

## 3. 证据来源

LongRun-1 第一版聚合两个主证据源:

1. P1-I-3: 长期预测误差综合课程。
   - Bn/Cn/C* 预测趋势。
   - 冷静重置后 B/C 召回。
   - 噪声学习方向。
   - 能量稳定性。
   - 结构化学习事件覆盖。
2. P1-J-22: 300 tick 或更长的连续注意场景。
   - 稳定背景不抢注意。
   - 异常/移动/违和拉动视线。
   - 安静窗口恢复未完成思路。
   - 采样重建帧和 gaze 轨迹。

LongRun-1 不应把所有展示实验每次都重跑。它作为长期证据总线, 后续可以逐步接入短期记忆、打断恢复、行动能动性、持久化冷启动等代表项。

## 4. 长跑结构

### 4.1 episode

一个 LongRun-1 run 包含若干 episode。

每个 episode 至少包含:

- `episode_id`
- `seed`
- `tick_count`
- `duration_seconds`
- `p1i3_summary`
- `p1j22_summary`
- `sampled_ticks`
- `failure_notes`

### 4.2 seed 的语义

seed 不代表 AP 内部随机思考。seed 只表示“外界场景扰动配置”:

- 左右异常对象的轻微位置变化。
- 颜色/亮度/运动节奏的小幅扰动。
- phase 内局部变化的偏移。

AP 不知道 seed。AP 只能看到被 seed 扰动后的视觉输入、文本输入和后续状态池结果。

### 4.3 定期采样

每个 episode 定期采样:

- 预测误差曲线摘要。
- C* vs top-1 Cn 聚合强度。
- 每个注意 phase 的 side gaze rate、max motion、move drive。
- key tick: 各 phase 峰值、第一次强异常侧向注视、第一次安静恢复。
- sample frame 计数与路径。

采样是只读观测, 不参与 AP 决策。

## 5. 仪表盘输出

产物:

- `longrun1_evidence_dashboard_latest.json`
- `APV21_LongRun1_evidence_dashboard.html`
- `APV21_LongRun1_evidence_dashboard.md`
- `longrun1_prediction_error_by_episode.svg`
- `longrun1_attention_by_seed.svg`
- `longrun1_summary.png`

页面要面向小白, 但保持边界清楚:

- 它证明了什么: 更长窗口、多 seed 下的趋势稳定性。
- 它没有证明什么: 最终开放世界通用智能。
- 它为什么像人: 稳定熟悉环境不抢注意, 异常才更容易抢占; 安静后能继续未完成思路; 预测不是单点记忆, 而是多经验形成 C* 预测场。

## 6. 验收标准

LongRun-1 通过需要:

1. P1-I-3 源证据通过。
2. 至少 2 个 episode 通过。
3. 每个 episode tick 数达到配置的最小值。
4. 每个 episode 的 P1-J-22 `cognition_feedback = none`。
5. 稳定 phase 的侧向注视比例低于异常 phase 的最大值。
6. P1-I-3 的预测误差下降。
7. C* 聚合强于 top-1 Cn。
8. 至少记录一个失败/边界区, 即使没有失败也要说明“本轮未观察到失败, 但不是最终证明”。
9. HTML/Markdown/PNG/SVG/JSON 全部生成。
10. 中文不出现问号乱码或常见 mojibake。

## 7. 实现顺序

1. 让 P1-J-22 支持 `scenario_seed`, 只影响外界场景扰动。
2. 新增 `experiments/longrun1_evidence_dashboard.py`。
3. 新增 `scripts/run_longrun1_evidence_dashboard.py`。
4. 新增 `tests/test_longrun1_evidence_dashboard.py`。
5. 生成实际默认产物。
6. 写落地报告。
