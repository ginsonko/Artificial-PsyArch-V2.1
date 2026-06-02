# P1-J-8 视觉探索疲劳与参数化 gaze 后天学习落地记录

日期: 2026-05-29

## 本轮解决的问题

本轮补上了 P1-J 观测台连续内心画面后的一个关键行为闭环: 视觉 gaze 不再只是由先天的认知压/注意力规则触发, 而是开始把实际执行过的 gaze 参数和反馈写入后天行动经验, 再在后续 tick 中以软偏置形式影响行动竞争。

核心目标是打通:

外界视觉输入 -> 状态池认知压/注意力 -> 先天 gaze 行动候选 -> 行动器执行带参数 gaze -> 下一 tick 反馈 -> 参数化行动记忆 -> 后续 gaze candidate 软偏置。

这不是固定扫视脚本, 也不是把行动排除到概念学习之外。AP 状态池中视觉对象、行动节点、反馈节点和控制节点仍是一等公民; 新增模块只负责记录“某类行动带哪些参数执行后更像成功/失败”, 让行动器获得可学习的落点经验。

## 已落地内容

### 1. ActionParameterMemory

新增 `core/action/parameter_memory.py`。

职责:

- 记录 `action_id + params + control_event + observed_feedback`。
- 对 gaze 记录 `old_center_norm`、`new_center_norm`、`delta_norm`、`movement_distance`、`bbox_norm`、`target`、`reason`。
- 从 reward、punishment、correctness、confidence 计算 utility/support。
- 对后续相似 proposed gaze 参数返回 `drive_bias` 和 `pressure_bias`。

设计理由:

`ActionOutcomeMemory` 学的是“某个行动整体好不好”; `ActionParameterMemory` 学的是“这个行动以怎样的参数落地更好”。对视觉来说, 后天学习不能只学 `action::move_gaze_to`, 否则 AP 只知道“移动视线”这个裸节点, 不知道该往哪里、移动多少、类似场景中哪种移动曾经带来更清楚的反馈。

### 2. 视觉探索疲劳

修改 `core/action/planner.py`。

新增短期 `visual_target_fatigue`:

- 被看清、被 hold/zoom 的目标会积累疲劳。
- fatigue 每 tick 衰减。
- fatigue 只软性降低该目标 score 和 hold/zoom drive, 不硬排除目标。
- 如果目标仍有强认知压、运动或显著性, 仍可继续赢得竞争。

设计理由:

这对应人类“看清一个点后会自然给别处一点机会”的探索倾向。它不是“固定扫视”, 而是通过预算竞争让其它仍不清楚或仍有认知压的目标更容易冒出来。

### 3. 参数化 gaze 参与 planner

修改 `core/action/planner.py`。

在生成 `action::move_gaze_to` 候选时:

- 以当前 gaze center 和目标 `x/y/bbox_norm` 形成 proposed delta。
- 查询 `ActionParameterMemory.estimate(...)`。
- 如果相似参数历史反馈好, 给 candidate 增加软 drive bias。
- 如果相似参数历史反馈差, 增加 pressure 或降低 drive。
- 在 params/notes 中写入 `learned_parameter_hint`、`parameter_memory_bias`、`parameter_drive_bias` 等审计字段。

设计理由:

先天触发仍是主入口, 由状态池、注意力、认知压产生; 后天经验只参与竞争, 不强制覆盖当前认知。这保留了 AP 的自由发展性: 它可以因为新认知压改看别处, 也可以因为过去类似 gaze 成功而更愿意重复某种移动样式。

### 4. runtime 反馈闭环

修改 `core/runtime/engine.py`。

已把行动器的参数事件接入 pending feedback:

- `action_trace["feedback_context"]["visual_gaze_events"]`
- `action_trace["feedback_context"]["auditory_band_events"]`
- `_build_action_causal_window(...)`
- `_consume_pending_action_feedback(...)`
- `_structured_action_outcome_events(...)`

结构化行动后果事件中新增 evidence:

- `action_params`
- `parameter_events`
- `parameter_memory_estimate`

设计理由:

这让“行动发生时究竟带了什么参数”进入白箱行动学习证据。以后做教育系统、数数、视焦点移动模仿时, AP 不是只学到“移动视线”, 而是学到“向某个方向/距离/目标框移动后发生了什么”。

### 5. 观测台与播放缓冲

修改 `observatory/server.py`、`observatory/render_model.py`。

观测台 timeline/playback 已暴露:

- `target_fatigue`
- `parameter_memory_bias`
- `parameter_drive_bias`
- `learned_parameter_hint`
- `delta_norm`
- `old_center_norm`
- `new_center_norm`

同时修复了一个 render model 契约问题: 某些外围/回忆对象没有高精度 fovea patch 是合理的, 但 UI 对象 schema 应稳定。因此新增 `_render_payload(...)`, 将缺失 payload 规范成 `{payload_shape: [], payload_values: []}`。

设计理由:

观测台只做白箱解释, 不反馈进认知。稳定 schema 能保证播放、测试和未来分析脚本不会因为某 tick 某对象没有高精度 patch 而误判系统坏了。

## 测试与验收

### 静态检查

命令:

```powershell
python -m py_compile core\action\parameter_memory.py core\action\planner.py core\runtime\engine.py observatory\server.py observatory\render_model.py
```

结果: 通过。

### P1-J-8 专项测试

命令:

```powershell
python -m pytest -q tests\test_p1j8_visual_exploration_parameter_learning.py -vv
```

结果:

```text
3 passed, 1 warning
```

覆盖:

- 参数化 gaze delta + feedback 能形成后天参数记忆。
- 目标 fatigue 会软性提高未看清替代目标的竞争机会。
- runtime 下一 tick 的行动反馈会记录参数化 gaze 学习 evidence。

### 观测台相关回归

命令:

```powershell
python -m pytest -q tests\test_p1j6_visual_gaze_flow.py tests\test_p1j7_observatory_playback.py tests\test_p1j8_visual_exploration_parameter_learning.py tests\test_observatory_server.py
```

结果:

```text
8 passed, 1 warning
```

### 全量回归

命令:

```powershell
python -m pytest -q tests
```

结果:

```text
223 passed, 1 skipped, 1 warning
```

唯一 warning 来自 legacy APV2 的 `audioop` deprecation, 与本轮改动无关。

## 连续 tick API 证据

重启 `http://127.0.0.1:8767/` 后, 连续运行 8 个 demo tick, 检查 `/api/inner-world/playback-buffer`。

摘要:

```json
{
  "schema_id": "apv21_observatory_playback_buffer/v1",
  "frame_count": 8,
  "selected_gaze_frames": 8,
  "movement_delta_frames": 8,
  "fatigue_frames": 7,
  "learned_bias_frames": 2,
  "last_action_id": "action::hold_gaze",
  "last_target": "vision_obj::slot_0",
  "last_delta": "0.0,0.0",
  "last_target_fatigue": 0.84
}
```

逐帧可见:

- tick 1: `move_gaze_to vision_obj::slot_0`, delta `0.0,-0.17`, fatigue `0.2346`。
- tick 2: `move_gaze_to vision::global::spatial`, delta `0.0,0.17`, 出现 `parameter_memory_bias=true`。
- tick 3: 回到 `vision_obj::slot_0`, delta `0.0,-0.17`, 再次出现 learned bias。
- tick 4-8: 多帧 `hold_gaze`, 目标 fatigue 升到 `0.84`。

这说明链条已经发生: 先天 gaze 触发后, 实际移动参数被记录; 后续相似移动候选已经能收到参数记忆软偏置。当前 bias 还很小, 这是合理的, 因为只训练了很短的 8 tick demo; 后续教育协议和长程训练会让它更稳定。

## 浏览器验收

观测台页面已刷新到新服务:

- URL: `http://127.0.0.1:8767/`
- 页面显示 tick playback: `8/16 frames`
- Vision 面板显示 gaze 坐标、clarity、foveated resolution。
- Details/timeline 显示 gaze action、target、movement、fatigue。

截图:

`experiments/p1j8_observatory_visual_exploration.png`

## 哲学检查

本轮没有做:

- 固定扫描顺序。
- 按颜色/位置硬编码目标优先级。
- 把 `action::*`、`feedback::*` 从状态池主认知场排除。
- 让观测台 trace 反向控制 AP。
- 用单 tick 反应作为拟人成功/失败标准。

本轮做的是:

- 保留先天认知压/注意力触发 gaze。
- 将行动器真实执行参数纳入后天行动学习。
- 让后天学习以软偏置参与竞争。
- 用 fatigue 让“看清后探索别处”的趋势自然出现。
- 用观测台解释 5-10 tick 窗口内的连续注意流。

## 剩余边界

1. 参数记忆目前是内存态, 还未接入 P1-H 的长期持久化。
2. 当前 demo 中 learned bias 已出现, 但幅度很小; 需要教育协议/重复训练才能形成稳定技能。
3. 现在只对 gaze 参数学习做了第一层实现; 未来文本 cursor/span、听觉 focus band、数数视焦点移动都应复用同一协议。
4. fatigue 是短期探索机制, 不是长期兴趣模型; 以后可与期待/压力、求知欲和教育系统结合。

## 结论

P1-J-8 已完成。当前 APV2.1 已经具备一个初步但真实的“先天触发 + 后天参数学习”视觉行动闭环: 它可以因为当前认知场产生 gaze 行动, 执行后记录具体移动参数和反馈, 并在后续相似行动中让经验以软偏置形式回到行动竞争中。

这一步对后续教育系统非常关键。因为教育系统可以先用规则演示一段带参数行动流程, 但每一步的动作参数和反馈都正常进入 AP 的认知与行动学习。多次演示后, 规则可以退场, 后天行动记忆仍然保留“怎么做”的经验。
