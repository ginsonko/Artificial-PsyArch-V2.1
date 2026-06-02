# ColdSave: LongRun-3 长 episode 拟人证据仪表盘落地报告

日期: 2026-05-31

## 1. 本轮完成

LongRun-3 已落地为 APV2.1 的“分钟级长 episode 拟人证据仪表盘”。它在 LongRun-2 综合证据地图的基础上, 进一步把注意/回想行为放进更长的连续场景中观察。

本轮核心链路:

```text
LongRun-2 综合能力基线
+ P1-J-22 长场景连续注意 episode
+ 多外界扰动 seed
+ 关键 replay 窗口
+ 小白解释 / 哲学解释 / 失败边界
-> LongRun-3 长 episode 仪表盘
```

本轮仍保持 `cognition_feedback = none`: 仪表盘只读实验产物, 不写回 AP runtime、状态池、记忆、行动器或学习层。

## 2. 设计与自审冷保存

- `docs/ColdSave_LongRun-3长episode拟人证据仪表盘设计_20260531.md`
- `docs/ColdSave_LongRun-3长episode拟人证据仪表盘自审修正_20260531.md`

关键自审约束:

1. LongRun-3 是分钟级长 episode 证据, 不能宣称小时级/天级真实连续生命体长跑。
2. replay 片段是可解释采样窗口, 不是全量 tick 回放。
3. 即使全部通过, 报告也必须保留失败/边界区。
4. 不为报告效果新增 gaze/recall 的展示专用硬编码行动。

## 3. 代码落地

新增:

- `experiments/longrun3_long_episode_dashboard.py`
- `scripts/run_longrun3_long_episode_dashboard.py`
- `tests/test_longrun3_long_episode_dashboard.py`

修改:

- `docs/APV2.1实验总表_20260530.md`
  - 增加 LongRun-3 仪表盘入口。

实现说明:

- LongRun-3 调用已有 `run_p1j22_long_attention_gradient`, 不修改 AP runtime。
- `scenario_seed` 只改变外界场景扰动, 不是内部认知提示。
- replay 窗口从真实 episode trace 中抽取, 每个窗口有 `selected_reason` 和边界说明。
- HTML/Markdown/SVG/PNG/JSON 都是报告层产物, 没有认知反馈路径。

## 4. 正式产物

默认正式产物:

- `experiments/longrun3_long_episode_dashboard/longrun3_long_episode_dashboard_latest.json`
- `experiments/longrun3_long_episode_dashboard/APV21_LongRun3_long_episode_dashboard.html`
- `experiments/longrun3_long_episode_dashboard/APV21_LongRun3_long_episode_dashboard.md`
- `experiments/longrun3_long_episode_dashboard/longrun3_attention_timeline.svg`
- `experiments/longrun3_long_episode_dashboard/APV21_LongRun3_summary.png`

子产物:

- `experiments/longrun3_long_episode_dashboard/longrun2_baseline/*`
- `experiments/longrun3_long_episode_dashboard/episodes/long_episode_seed_0/*`
- `experiments/longrun3_long_episode_dashboard/episodes/long_episode_seed_1/*`

## 5. 实际结果

正式脚本:

```text
python scripts\run_longrun3_long_episode_dashboard.py
```

结果:

```json
{
  "passed": true,
  "json_path": "experiments\\longrun3_long_episode_dashboard\\longrun3_long_episode_dashboard_latest.json",
  "html_path": "experiments\\longrun3_long_episode_dashboard\\APV21_LongRun3_long_episode_dashboard.html",
  "markdown_path": "experiments\\longrun3_long_episode_dashboard\\APV21_LongRun3_long_episode_dashboard.md",
  "summary_png_path": "experiments\\longrun3_long_episode_dashboard\\APV21_LongRun3_summary.png"
}
```

正式默认 run 摘要:

```text
conditions: 10 / 10
episodes: 2 / 2 passed
total_ticks: 1200
total_duration_seconds: 120.0
avg_attention_capture_gain: 0.6
min_attention_capture_gain: 0.525
quiet_recovery_episode_count: 2
sample_frame_count: 52
cognition_feedback: none
```

episode 明细:

```text
long_episode_seed_0:
- tick_count = 600
- duration_seconds = 60.0
- stable_side_gaze_rate = 0.0
- max_anomaly_side_gaze_rate = 0.675
- attention_capture_gain = 0.675
- quiet_recovery_visible = True
- sample_frame_count = 27

long_episode_seed_1:
- tick_count = 600
- duration_seconds = 60.0
- stable_side_gaze_rate = 0.0
- max_anomaly_side_gaze_rate = 0.525
- attention_capture_gain = 0.525
- quiet_recovery_visible = True
- sample_frame_count = 25
```

这组结果非常适合对外解释: 在两个不同外界扰动 seed 下, AP 对稳定背景都没有机械侧向抢注意, 但异常阶段显著拉动侧向注视; 异常结束后两个 episode 都出现了安静恢复证据。

## 6. 哲学解释

LongRun-3 的价值在于把“像人”的判断从单点事件推进到连续时间片段:

1. 稳定不注意: 熟悉、稳定、符合预期的外界输入不会总是抢占注意, 这对应人类在日常环境中把背景放到后台的能力。
2. 异常抢占: 当边缘出现运动、违和、突兀变化时, 认知压和行动 drive 会更容易推动视线转移。
3. 安静恢复: 外界异常结束后, 短期记忆和未完成偏置能让之前的内源线索重新出现, 这像人类“被打断后又想起刚才在想什么”。
4. replay 解释: 报告不是只给一个通过/失败, 而是把稳定、弱异常、强异常、安静恢复等关键窗口抽出来, 让人能看懂为什么判定通过。

这仍然遵守 APV2.1 基线: `1 tick ~= 0.1s`, 拟人行为看 5-10 tick 或更长趋势窗口; C* virtual energy 表示预测强烈度/把握, 不是发生次数; 所有 SA 在状态场中保持一等公民地位。

## 7. 小白解释

如果给完全不了解 AP 的人看, 可以这样讲:

这次不是问 AP 一个问题, 也不是只看一帧图。我们让 AP 连续看了两段各 60 秒的场景。场景稳定时, 它没有一直被背景牵着跑; 画面边上出现明显变化时, 它会更容易看过去; 等变化过去、环境安静下来, 它又能回到刚才没想完的内容。

这像人类在房间里思考时的状态: 空调声、墙、桌子不会一直抢你的注意; 但如果旁边突然有东西动了, 你会看过去; 等确认没事, 你又能继续刚才的想法。

LongRun-3 证明的就是这种连续认知雏形: 不注意、注意抢占、恢复思路, 能在更长时间片段里一起出现。

## 8. 验收

编译:

```text
python -m py_compile experiments\longrun3_long_episode_dashboard.py scripts\run_longrun3_long_episode_dashboard.py
```

结果:

```text
通过, 无编译错误。
```

LongRun-3 专项:

```text
python -m pytest tests\test_longrun3_long_episode_dashboard.py -q
```

结果:

```text
5 passed, 1 warning
```

正式产物静态检查:

```text
passed = True
summary = {
  "conditions_passed": 10,
  "conditions_total": 10
}
```

产物大小检查:

```text
longrun3_long_episode_dashboard_latest.json: 55007 bytes
APV21_LongRun3_long_episode_dashboard.html: 36938 bytes
APV21_LongRun3_long_episode_dashboard.md: 3287 bytes
longrun3_attention_timeline.svg: 2286 bytes
APV21_LongRun3_summary.png: 57441 bytes
```

编码检查:

```text
HTML/Markdown/SVG 均未发现问号串或常见中文 mojibake 乱码标记。
```

相邻回归:

```text
python -m pytest tests\test_longrun3_long_episode_dashboard.py tests\test_longrun2_integrated_evidence.py tests\test_longrun1_evidence_dashboard.py tests\test_p1j22_long_attention_gradient.py -q
```

结果:

```text
19 passed, 1 warning
```

警告来自 legacy APV2 hearing sensor 使用 Python `audioop`, 与本轮 LongRun-3 逻辑无关。

## 9. 当前边界

LongRun-3 仍然有明确边界:

1. 它是分钟级长 episode, 不是小时级/天级真实连续生命体长跑。
2. 它不证明最终开放世界通用智能。
3. 它不证明真实 OS/鼠标键盘外部执行已经安全接通。
4. replay 是采样解释窗口, 不是全量 tick 回放。
5. 它主要覆盖连续注意、异常抢占和安静恢复, 不是所有 AP 能力的全量长跑。

这些边界是为了保持对外证据可信, 不把好看的结果夸成没有完成的事情。

## 10. 下一步建议

下一步建议推进 LongRun-4, 方向是“持久化与冷/热加载长跑一致性”:

1. 运行 LongRun-3 后保存关键记忆和索引。
2. 冷启动/热启动后复测同类场景。
3. 检查 Bn/Cn/C*、短期恢复、注意抢占、行动 drive 是否还能复现。
4. 把 PostgreSQL P1-H 的持久化健康检查接入长跑报告。
5. 保留失败 replay, 特别是加载后召回偏移、注意过度抢占、短期记忆丢失等情况。

如果想更偏展示, 也可以先做 LongRun-3 的公开展示版, 把每个 replay 窗口的观测台画面、时间线、摘要图放进一个更适合视频/动态展示的页面。
