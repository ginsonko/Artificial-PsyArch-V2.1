# Cold Save: LongRun-5 时间适用性记忆淡化仪表盘设计

日期: 2026-05-31

## 1. 目标

LongRun-5 用于把 P1-L 的时间适用性权重做成可展示、可复查的长期证据仪表盘。

它要展示四个拟人图景:

1. 旧创伤淡化: 同一条旧惩罚/压力记忆, 随天/月尺度变旧后, 当前把握和后果压迫感下降。
2. 新回忆覆盖: 新的正向经验越来越多时, 旧创伤在 Bn 归一化后分到的份额变少。
3. 复健找回手感: 很久没用的技能在最近重新练习后, 最近复健 snapshot 成为更强的 Bn 支点。
4. 旧惩罚 drive 恢复: 旧失败/惩罚不会永久压住行动后果评估, 时间变久或新正反馈出现后, 行动抑制会减弱。

## 2. 哲学边界

LongRun-5 是证据展示层, 不是认知干预层。

- `cognition_feedback = none`
- 不向状态池写回展示结论。
- 不把"时间淡化"做成删除记忆。
- 不按 SA 类型过滤, 仍然保持 action/feeling/feedback/emotion/control/external input 一等公民。
- 不改变 C* 预算语义。虚能量仍是预测强烈度/把握, 不是发生次数。

## 3. 为什么不压缩默认半衰期

P1-L 的默认半衰期约 30 天, 这是拟人时间尺度。为了让报告看见天/月效果, LongRun-5 不把默认参数调短, 而是写入相隔很多 tick 的历史 snapshot, 再在多个"当前时间点"做稀疏查询。

由于 `1 tick ~= 0.1s`, 1 天约为:

```
24 * 60 * 60 / 0.1 = 864000 ticks
```

因此本报告可以直接查询 day 0、day 7、day 30、day 60、day 120 对应的 tick, 不需要真的跑几个月。

## 4. 实验结构

### 4.1 旧创伤淡化曲线

写入:

- day 0: `text::needle`, `feeling::pressure`, `action::avoid`

查询:

- day 0, 1, 7, 30, 60, 120

观察:

- `temporal_applicability`
- `score`
- `grasp_confidence`
- `temporal_applicability_phase`

### 4.2 新回忆覆盖曲线

写入:

- old trauma: day 0
- positive repair memories: day 30 起逐步增加

查询:

- 每次增加新回忆后, 查询当前类似 cue。

观察:

- old trauma 的 normalized_weight 是否下降。
- positive memories 的总 normalized_weight 是否上升。

### 4.3 复健找回手感

写入:

- day 0: `text::piano`, `action::play`, `feeling::clumsy`
- day 60: `text::piano`, `action::play`, `feeling::flow`

查询:

- day 59: 只看旧技能记忆。
- day 61: 复健后再看。

观察:

- top Bn 从 old lesson 转向 recent refresher。
- recent refresher 处于 `recent_gain`。

### 4.4 旧惩罚 drive 恢复

写入:

- old cue -> old action_feedback punishment
- newer cue -> newer action_feedback reward

查询:

- 短期: old punishment 仍强。
- 长期: old punishment support 降低。
- 新正反馈出现后: reward estimate 超过 punishment estimate。

观察:

- `ActionConsequenceEvaluator` 的 support / punishment / reward / pressure。
- `suppression_pressure = support * (punishment + pressure)`。

## 5. 展示产物

新增:

- `experiments/longrun5_temporal_applicability_dashboard.py`
- `scripts/run_longrun5_temporal_applicability_dashboard.py`
- `tests/test_longrun5_temporal_applicability_dashboard.py`

输出:

- `longrun5_temporal_applicability_latest.json`
- `APV21_LongRun5_temporal_applicability_dashboard.html`
- `APV21_LongRun5_temporal_applicability_dashboard.md`
- `longrun5_temporal_curves.svg`
- `APV21_LongRun5_summary.png`

## 6. 验收标准

1. 报告只读: `cognition_feedback = none`。
2. 旧创伤曲线: day 120 temporal_applicability < day 0。
3. 新回忆覆盖: 新回忆增加后 old normalized_weight 下降。
4. 复健: recent refresher 成为 top Bn, 且 `recent_gain` 可见。
5. 行动后果: 旧惩罚 suppression pressure 长期下降, 新正反馈后 reward > punishment。
6. HTML/Markdown 具备小白解释、哲学解释、失败/边界区。
7. 报告无乱码。

