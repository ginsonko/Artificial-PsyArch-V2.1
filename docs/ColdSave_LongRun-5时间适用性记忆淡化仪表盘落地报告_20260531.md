# Cold Save: LongRun-5 时间适用性记忆淡化仪表盘落地报告

日期: 2026-05-31

## 1. 本轮完成内容

本轮把 P1-L 时间适用性权重从单元测试证据升级为可展示 LongRun 仪表盘。

新增:

- `experiments/longrun5_temporal_applicability_dashboard.py`
- `scripts/run_longrun5_temporal_applicability_dashboard.py`
- `tests/test_longrun5_temporal_applicability_dashboard.py`
- `docs/ColdSave_LongRun-5时间适用性记忆淡化仪表盘设计_20260531.md`
- `docs/ColdSave_LongRun-5时间适用性记忆淡化仪表盘自审修正_20260531.md`
- `docs/ColdSave_LongRun-5时间适用性记忆淡化仪表盘落地报告_20260531.md`

同时更新:

- `docs/APV2.1实验总表_20260530.md`

正式产物:

- `experiments/longrun5_temporal_applicability_dashboard/longrun5_temporal_applicability_latest.json`
- `experiments/longrun5_temporal_applicability_dashboard/APV21_LongRun5_temporal_applicability_dashboard.html`
- `experiments/longrun5_temporal_applicability_dashboard/APV21_LongRun5_temporal_applicability_dashboard.md`
- `experiments/longrun5_temporal_applicability_dashboard/longrun5_temporal_curves.svg`
- `experiments/longrun5_temporal_applicability_dashboard/APV21_LongRun5_summary.png`

## 2. 核心证据

脚本结果:

```json
{
  "passed": true,
  "trauma_temporal_drop": 0.6876,
  "new_memory_weight_gain": 0.8012,
  "old_punishment_suppression_drop": 0.0887
}
```

解释:

- `trauma_temporal_drop = 0.6876`: 同一条旧创伤仍可召回, 但当前时间适用性显著下降。
- `new_memory_weight_gain = 0.8012`: 新的平静/正向经验加入后, 新回忆在 Bn 归一化里获得更多份额。
- `old_punishment_suppression_drop = 0.0887`: 旧惩罚后果对行动的压制随时间变淡。

复健证据:

- day 59 top Bn: `old piano clumsy lesson`
- day 61 top Bn: `recent piano refresher`
- `recent piano refresher` 处于 `recent_gain` 阶段。

## 3. 哲学解释

LongRun-5 没有新增硬编码习惯系统, 也没有把旧记忆删除。

它展示的是同一套 P1-L 主链:

```
全 SA 状态场 -> Bn 召回 -> 时间适用性前置调制 -> 归一化能量分配 -> Cn/C* 和行动后果评估
```

这符合 AP 的拟人哲学:

- 人类不是完全忘记, 而是旧经验的当前把握和情绪冲击下降。
- 新经验不是硬覆盖旧经验, 而是在同一状态场中分走更多能量。
- 最近复健不是技能凭空恢复, 而是最近 snapshot 形成强近因支点。
- 行动后果不是永远被旧惩罚锁死, 而是旧反馈证据会随时间变淡, 新正反馈可重新塑形 drive。

## 4. 小白解释

这个实验可以这样讲:

AP 的记忆像很多张"当时看到什么、做了什么、感觉怎样"的照片。

旧照片还在, 但时间久了, 它没有刚拍下时那么强烈。最近又练过一次钢琴, 新照片就会更容易被翻出来, 所以 AP 表现得像"找回手感"。如果后来又有很多新的好经历, 旧的不舒服经历就不再那么占据脑子。

## 5. 边界

- 这是按真实 `1 tick ~= 0.1s` 尺度做的稀疏跨天/月查询, 不是实际连续运行 120 天。
- `cognition_feedback = none`, 报告层不写回 AP 认知。
- 不证明真实 OS 外部行动已经接通。
- 不证明所有心理创伤模型已经完整拟人。
- 不改变 C* 语义: virtual energy 仍是预测强烈度/把握, 不是发生次数。

## 6. 验收

专项测试:

```text
python -m pytest -q tests\test_longrun5_temporal_applicability_dashboard.py
6 passed, 1 warning
```

P1-L + LongRun-5:

```text
python -m pytest -q tests\test_longrun5_temporal_applicability_dashboard.py tests\test_p1l_temporal_applicability_memory.py
10 passed, 1 warning
```

相邻报告回归:

```text
python -m pytest -q tests\test_longrun4_persistence_replay_dashboard.py tests\test_public1_evidence_showcase.py
9 passed, 1 warning
```

正式产物生成:

```text
python scripts\run_longrun5_temporal_applicability_dashboard.py
passed: true
```

## 7. 下一步建议

下一步最适合做 Public-2: 把 Public-1 加上 LongRun-5 的时间淡化证据, 形成面向路人展示的"APV2.1 四类拟人证据"页面:

1. 预测/注意/短期记忆;
2. 长 episode 不注意与注意抢占;
3. 持久化 warm-load;
4. 时间抚平创伤、复健找回手感。

这会让 AP 的"像人"证据更容易被非技术读者理解。

