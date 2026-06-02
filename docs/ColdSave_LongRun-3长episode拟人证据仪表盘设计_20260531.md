# ColdSave: LongRun-3 长 episode 拟人证据仪表盘设计

日期: 2026-05-31

## 1. 目标

LongRun-3 的目标是把 LongRun-2 的“综合证据地图”推进成“更长连续 episode 的拟人证据仪表盘”。

LongRun-2 证明了当前 APV2.1 已经能把预测/注意、短期记忆、打断恢复、行动倾向和草稿满意度串成综合证据。但它仍然更像一张能力地图。LongRun-3 要继续补一个更接近真实体验的证据形态:

```text
一段更长的连续外界场景
-> 多个 seed 形成不同外界扰动
-> 每隔一定 tick 采样
-> 抽取关键 replay 片段
-> 统计稳定不注意、异常抢占、安静恢复、失败/边界
-> 输出小白能看的长场景报告
```

## 2. AP 哲学边界

LongRun-3 仍然必须是证据层, 不是新认知层。

必须保持:

- `1 tick ~= 0.1s`。
- 拟人行为看趋势窗口, 不用单 tick 反射判死刑。
- C* virtual energy 表示预测强烈度/把握, 不是发生次数。
- 所有 SA 仍是一等公民, 不把 action/feeling/emotion/feedback 排除出认知场。
- `cognition_feedback = none`。
- 仪表盘不写回 AP runtime、状态池、记忆、行动器或学习层。
- seed 只改变外界场景扰动, 不是 AP 内部提示。

## 3. 为什么要做 LongRun-3

LongRun-2 已经适合解释“AP 当前有哪些能力”。但如果对外展示, 还会有人问:

1. 它是不是只是一堆单点实验?
2. 能不能连续跑一段时间看趋势?
3. 它什么时候会不注意, 什么时候会被抢注意?
4. 被抢注意后, 会不会安静下来继续之前的内心线索?
5. 失败或边界在哪里?

LongRun-3 的设计就是回答这些问题。它不急着说 AP 已经完成小时级生命体长跑, 而是先做一个 60-180 秒级的连续片段证据容器。

## 4. 面向小白的解释

可以把 LongRun-3 解释成:

```text
让 AP 看一段更长的“小电影”。
它不是每一帧都乱看, 熟悉稳定的画面会逐渐变成背景。
如果画面边上突然出现会动、会变、很突兀的东西, 它更容易看过去。
等异常过去、环境安静下来, 它又能回想刚刚没想完的内容。
报告把这些变化按时间线画出来。
```

这比“某个 tick 触发了某个动作”更像人, 因为人类也是在几秒到几十秒的连续环境里形成注意、忽略、回想和行动倾向。

## 5. 接入与复用

LongRun-3 不新造核心能力, 而是复用现有成熟入口:

- `experiments.p1j22_long_attention_gradient.run_p1j22_long_attention_gradient`
- `experiments.longrun2_integrated_evidence.run_longrun2_integrated_evidence`

P1-J-22 提供长场景连续注意 trace。LongRun-2 提供综合能力基线。LongRun-3 负责把更长 episode 的轨迹聚合、采样、解释和可视化。

## 6. 指标设计

每个 episode 输出:

- `tick_count`: 总 tick 数。
- `duration_seconds`: 拟人时间。
- `sample_frame_count`: 采样帧数。
- `stable_side_gaze_rate`: 稳定阶段侧向注视率。
- `max_anomaly_side_gaze_rate`: 异常阶段最大侧向注视率。
- `attention_capture_gain`: 异常最大侧向注视率 - 稳定阶段侧向注视率。
- `quiet_recovery_visible`: 安静阶段是否出现未完成思路/近因回想恢复。
- `first_strong_side_gaze`: 强异常首次侧向注视 tick。
- `sampled_replay_windows`: 关键 replay 窗口, 用于解释“为什么这一段重要”。

聚合输出:

- 多 seed episode 数。
- 总 tick 和总拟人秒数。
- 平均注意抢占增益。
- 安静恢复 episode 覆盖率。
- 失败/边界记录。

## 7. Replay 片段设计

Replay 不是把所有 tick 都铺出来, 而是选取对人最有解释力的窗口:

1. `stable_baseline`: 稳定熟悉背景, 看系统是否能不被背景抢注意。
2. `weak_anomaly`: 弱异常, 看轻微变化是否只是轻微吸引。
3. `strong_capture`: 强异常, 看侧向注视和行动 drive 是否明显出现。
4. `quiet_recovery`: 安静恢复, 看回想/未完成思路是否回来。
5. `failure_or_boundary`: 如果失败, 展示失败附近; 如果未失败, 展示最接近边界的片段。

这些 replay 只用于报告解释, 不写回认知。

## 8. 报告设计

产物:

- `longrun3_long_episode_dashboard_latest.json`
- `APV21_LongRun3_long_episode_dashboard.html`
- `APV21_LongRun3_long_episode_dashboard.md`
- `longrun3_attention_timeline.svg`
- `APV21_LongRun3_summary.png`

报告必须包含:

- 一句话结论。
- 小白解释。
- 哲学解释。
- episode 表格。
- 时间线图。
- replay 片段。
- 失败/边界区。
- “不证明什么”的说明。

## 9. 验收标准

LongRun-3 通过需要:

1. 至少两个 episode。
2. 每个 episode tick 数达到 `min_required_ticks`。
3. 每个 episode `cognition_feedback = none`。
4. 每个 episode 的稳定侧向注视率不高于异常最大侧向注视率。
5. 至少一个 episode 有安静恢复证据。
6. 平均注意抢占增益为正。
7. 报告包含小白解释、哲学解释、失败/边界区。
8. HTML/Markdown/JSON/SVG/PNG 全部生成。
9. 中文无问号串或常见 mojibake 乱码。

## 10. 非目标

本轮不做:

- 小时级/天级真实长跑。
- 真实 OS/鼠标键盘外部执行。
- 新增 AP 主认知规则。
- 修改状态池、记忆、planner 的主链语义。
- 把 dashboard 结果反馈给 AP 当作奖励或惩罚。

LongRun-3 的价值在于更长时间窗口的证据表达, 不是扩大外部权力。
