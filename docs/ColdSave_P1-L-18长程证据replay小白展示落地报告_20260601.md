# ColdSave: P1-L-18 长程证据 replay 小白展示落地报告

日期: 2026-06-01

## 1. 本轮目标

本轮完成 P1-L-18: 把 P1-L-17 的长程多模态多任务 teacher-off 证据整理成更适合小白观看的 replay 展示页。

P1-L-18 不改 AP 主链, 只读 P1-L-17 已通过的 JSON trace, 将 330 tick 的连续过程蒸馏为:

- 总览指标。
- 小白解释卡片。
- 时间轴。
- 连续 tick replay 播放器。
- 关键帧索引。
- 状态场能量读出。
- 行动驱动力读出。
- 短期记忆说明。
- 哲学解释与诚实边界。

## 2. 哲学边界确认

P1-L-18 是展示层, 不是认知层。

已明确写入 payload 和报告:

- `cognition_feedback = "none"`。
- `display_only = true`。
- 来源为 P1-L-17 trace。
- 不向 runtime、状态池、短期记忆、行动器、planner、教师系统回写任何内容。
- 不新增行动偏置。
- 不新增奖惩信号。
- 不新增教师 state items。
- 不新增任务队列。
- 不把完整答案伪装成 teacher-off 输入。

这符合 AP 当前哲学:

1. 所有 SA 一等公民。
2. 学习和短期记忆是软偏置, 不是固定规则。
3. 未完成想法是短期记忆中的可衰减痕迹, 不是隐藏任务队列。
4. C* 预测强度不是命令, 也不是标准答案执行器。
5. 展示页只能解释已发生 trace, 不能反向改变 AP 行为。

## 3. 落地文件

新增:

- `docs/ColdSave_P1-L-18长程证据replay小白展示设计_20260601.md`
- `docs/ColdSave_P1-L-18长程证据replay小白展示落地报告_20260601.md`
- `experiments/p1l18_long_evidence_replay_showcase.py`
- `scripts/run_p1l18_long_evidence_replay_showcase.py`
- `tests/test_p1l18_long_evidence_replay_showcase.py`

生成:

- `experiments/p1l18_long_evidence_replay_showcase/p1l18_long_evidence_replay_showcase_latest.json`
- `experiments/p1l18_long_evidence_replay_showcase/APV21_P1L18_long_evidence_replay_showcase.html`
- `experiments/p1l18_long_evidence_replay_showcase/APV21_P1L18_long_evidence_replay_showcase.md`
- `experiments/p1l18_long_evidence_replay_showcase/APV21_P1L18_summary.png`
- `experiments/p1l18_long_evidence_replay_showcase/P1L18_FINAL_REPORT.md`

## 4. P1-L-18 展示内容

### 4.1 总览

展示 P1-L-17 的核心结果:

- source passed: true。
- teacher-off counts: action_bias=0, state_items=0, feedback=0。
- episode: 330 tick, 约 33 秒。
- 最终内部提交:
  - A: 黄色苹果在左边。
  - B: 红色香蕉在右边。
  - C: 绿色苹果在右边。

### 4.2 小白解释卡片

页面说明:

- 它不是只输出一句答案, 而是有连续认知过程。
- 最终组合没有在课程里直接教过。
- teacher-off 没有老师实时扶着。
- 熟悉背景不抢注意, 突发输入会抢注意。
- 被打断后能靠短期记忆继续。
- 手滑后通过回读和局部替换修复。
- commit 后文本框清空, 不重复提交。

### 4.3 replay frames

从 P1-L-17 每个 row 生成一个 display frame, 共 330 帧。

每帧包含:

- tick / seconds。
- phase。
- active_task / recalled_task。
- visible_text_by_task。
- teacher_boundary。
- selected_actions。
- text_events。
- state_energy_bars。
- action_drive_bars。
- top_state_items。
- short_term 摘要。
- cognitive_feelings。
- opportunities。
- slip_event。
- plain_explanation。
- philosophy_explanation。

### 4.4 关键帧

当前关键帧 tick:

`[0, 3, 4, 5, 9, 44, 50, 88, 93, 128, 149, 155, 158, 172, 173, 196, 270, 329]`

覆盖类型:

- `write`
- `slip`
- `reread`
- `slip_repair`
- `familiar_no_capture`
- `interrupt`
- `recall`
- `commit`
- `boredom_after_closure`
- `ordinary_tick`

## 5. 验收结果

### 5.1 编译

通过:

```powershell
python -m py_compile experiments\p1l18_long_evidence_replay_showcase.py scripts\run_p1l18_long_evidence_replay_showcase.py tests\test_p1l18_long_evidence_replay_showcase.py
```

### 5.2 P1-L-18 单测

通过:

```powershell
python -m pytest tests\test_p1l18_long_evidence_replay_showcase.py -q
```

结果:

- 4 passed。
- 只有 legacy `audioop` deprecation warning, 与本轮无关。

### 5.3 P1-L-17 回归

通过:

```powershell
python -m pytest tests\test_p1l17_multimodal_multitask_teacher_off.py -q
```

结果:

- 4 passed。
- 运行约 2 分 35 秒。
- 只有 legacy `audioop` deprecation warning, 与本轮无关。

### 5.4 Runner

通过:

```powershell
python scripts\run_p1l18_long_evidence_replay_showcase.py
```

关键输出:

- `passed: true`
- `episode_ticks: 330`
- `estimated_seconds: 33.0`
- `teacher_off_counts: {"action_bias": 0, "state_items": 0, "feedback": 0}`
- `keyframes: 18`

### 5.5 输出文件与清洁性

已确认输出存在且非空:

- JSON: 约 3.4 MB。
- HTML: 约 2.1 MB。
- Markdown: 约 12 KB。
- PNG: 约 100 KB。
- FINAL_REPORT: 约 12 KB。

测试覆盖:

- 不包含实际测试注入的 API key。
- 不包含 `sk-` 敏感前缀形态。
- 不包含 `\ufffd`。
- 不包含项目坏编码标记。
- HTML/报告包含 P1-L-18、replay、teacher-off、短期记忆、最终提交与核心边界说明。

## 6. 浏览器校验说明

尝试用 in-app Browser 打开:

`experiments/p1l18_long_evidence_replay_showcase/APV21_P1L18_long_evidence_replay_showcase.html`

当前 Codex app Browser 插件返回:

`No Codex browser route is available`

因此本轮没有完成真实浏览器截图验收。文件层和 pytest 已经通过, 用户可直接在本地浏览器打开 HTML 检查 replay 页面。

## 7. 本轮结论

P1-L-18 已完成。

它没有增强或改写 AP 认知主链, 而是把 P1-L-17 的长程证据变成更适合展示的白箱 replay:

- 可以给小白看 AP 做了什么。
- 可以解释它和普通“一次性输出答案”的区别。
- 可以逐 tick 查看状态场、短期记忆、动作选择和文本事件。
- 可以明确 teacher-off 与非作弊边界。
- 可以作为后续 Public 总展板、桌宠/软沙箱开放世界接口规划前的证据入口。

更严谨的对外说法:

当前证明的是“受控长程多模态 teacher-off 场景中的拟人持续认知闭环证据”: AP 能在未见组合、多任务打断、熟悉背景、短期记忆回想、回读修订和内部提交之间形成连续可审计过程。它还不是开放世界桌宠或真实电脑控制证明。

## 8. 下一步建议

下一步建议回到能力本身, 而不是继续无限做展示页:

P1-L-19: 更开放的多模态任务变体与失败/不确定性报告。

重点:

- 增加更多颜色、物体、位置和干扰。
- 加入不完全可判定或把握感不足的题目。
- 验证 AP 是否会等待、回看、回想、请求更多证据, 而不是强行提交。
- 保持 teacher-off, 只允许前置课程和奖惩学习作为偏置。

这一步会更接近开放世界桌宠所需的“不确定时不乱做”的能力。

