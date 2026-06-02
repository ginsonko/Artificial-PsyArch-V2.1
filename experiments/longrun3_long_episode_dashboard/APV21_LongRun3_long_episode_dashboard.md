# APV2.1 LongRun-3 长 episode 拟人证据仪表盘

## 一句话结论

LongRun-3 把 APV2.1 的注意/回想证据放进更长的连续 episode 里观察: 稳定熟悉背景不明显抢注意, 异常输入更容易抢占, 安静后又能出现未完成思路/近因回想恢复。

这是分钟级长 episode 证据仪表盘, 不是小时级/天级真实连续生命体长跑, 也不是最终开放世界通用智能证明。

## 小白解释

可以把本轮理解成让 AP 看几段更长的小电影。画面稳定时, 它不一定被背景牵走; 画面边缘突然有运动或违和变化时, 它更容易看过去; 等环境安静下来, 它又可能回到之前没想完的内容。

## 哲学解释

AP 不是追求单 tick 立刻反射的系统。`1 tick ~= 0.1s`, 拟人行为应该看几秒到几十秒的趋势。LongRun-3 检查的是状态池能量、认知压、注意行动、短期回想和疲劳在长窗口里的共同结果。

C* virtual energy = 预测强烈度/把握, 不是发生次数。所有 SA 仍是一等公民; 本报告只是只读证据层。

## 只读边界

`cognition_feedback = none`

报告层不写回 AP runtime、状态池、记忆、行动器或学习层。

## 时间线

![LongRun-3 时间线](longrun3_attention_timeline.svg)

## episode 明细

| episode | seed | 结果 | tick | 秒 | 稳定侧向 | 异常最大侧向 | 抢占增益 | 安静恢复 |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| long_episode_seed_0 | 0 | 通过 | 600 | 60.0 | 0.0 | 0.675 | 0.675 | True |
| long_episode_seed_1 | 1 | 通过 | 600 | 60.0 | 0.0 | 0.525 | 0.525 | True |

## replay 片段

### long_episode_seed_0

- `stable_baseline` tick 40 / stable_long: 稳定熟悉背景窗口: 用来看 AP 是否把熟悉背景留在后台, 而不是机械抢注意。
- `weak_anomaly` tick 201 / weak_anomaly: 弱异常窗口: 用来看轻微变化是否只形成较弱的注意拉力。
- `strong_capture` tick 532 / strong_anomaly: 强异常窗口: 用来看运动/违和/侧向注视是否明显增强。
- `quiet_recovery` tick 240 / quiet_after_weak: 安静恢复窗口: 用来看异常结束后, 未完成思路或近因回想是否重新出现。

### long_episode_seed_1

- `stable_baseline` tick 40 / stable_long: 稳定熟悉背景窗口: 用来看 AP 是否把熟悉背景留在后台, 而不是机械抢注意。
- `weak_anomaly` tick 218 / weak_anomaly: 弱异常窗口: 用来看轻微变化是否只形成较弱的注意拉力。
- `strong_capture` tick 537 / strong_anomaly: 强异常窗口: 用来看运动/违和/侧向注视是否明显增强。
- `quiet_recovery` tick 240 / quiet_after_weak: 安静恢复窗口: 用来看异常结束后, 未完成思路或近因回想是否重新出现。


这些 replay 是可解释采样窗口, 不是全量 tick 回放。

## 失败/边界区

- 本轮长 episode 代表项均通过; 这仍然只是分钟级证据, 不是小时级/天级真实连续生命体长跑。

## 不证明什么

- 不证明小时级/天级真实连续生命体长跑已经完成。
- 不证明真实 OS/鼠标键盘外部执行已经接通。
- 不证明最终开放世界通用智能。
- 不证明所有多模态复杂任务都已掌握。
