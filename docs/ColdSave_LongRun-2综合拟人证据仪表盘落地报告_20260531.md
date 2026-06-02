# ColdSave: LongRun-2 综合拟人证据仪表盘落地报告

日期: 2026-05-31

## 1. 本轮完成

LongRun-2 已落地为 APV2.1 当前的“综合拟人证据仪表盘”。它不是新增认知模块, 而是把已经通过的代表实验读出来, 组合成一份可以给研究者和小白读者同时看的证据地图:

```text
LongRun-1 预测误差与注意基线
+ P1-J-16 短期记忆/回想
+ P1-J-18 打断恢复
+ needle 压力/疼痛 -> 躲避行动倾向
+ runtime spontaneous commit 草稿满意度/自主提交倾向
-> LongRun-2 综合拟人证据报告
```

本轮保持 `cognition_feedback = none`: 报告只读取实验结果, 不写回 AP runtime、状态池、记忆、行动器或学习层。

## 2. 设计与自审冷保存

- `docs/ColdSave_LongRun-2综合拟人证据仪表盘设计_20260531.md`
- `docs/ColdSave_LongRun-2综合拟人证据仪表盘自审修正_20260531.md`

关键自审约束:

1. 不能把多个代表实验包装成“同一 runtime 的小时级连续生命体长跑”。
2. 每个能力项都必须写清楚“证明了什么”和“不证明什么”。
3. needle 和 commit 只证明内部行动节点 drive 与反馈闭环, 不证明真实外部执行。
4. 短期记忆是近几 tick 的显著残留/回想窗口, 不是长期数据库召回替代品。
5. 代表项失败时必须进入失败/边界区, 不能隐藏。

## 3. 代码落地

新增:

- `experiments/longrun2_integrated_evidence.py`
- `scripts/run_longrun2_integrated_evidence.py`
- `tests/test_longrun2_integrated_evidence.py`

修改:

- `experiments/longrun2_integrated_evidence.py`
  - 补充 `_html_escape` 和 `_svg_escape`, 防止后续报告文本中出现 HTML/SVG 注入或展示破坏。
  - 该修正只影响展示层, 不改变任何 AP 认知流程和实验判定。
- `docs/APV2.1实验总表_20260530.md`
  - 增加 LongRun-2 作为综合拟人证据入口。

## 4. 正式产物

默认正式产物:

- `experiments/longrun2_integrated_evidence/longrun2_integrated_evidence_latest.json`
- `experiments/longrun2_integrated_evidence/APV21_LongRun2_integrated_evidence.html`
- `experiments/longrun2_integrated_evidence/APV21_LongRun2_integrated_evidence.md`
- `experiments/longrun2_integrated_evidence/longrun2_capability_map.svg`
- `experiments/longrun2_integrated_evidence/APV21_LongRun2_summary.png`

子产物:

- `experiments/longrun2_integrated_evidence/longrun1_base/*`
- `experiments/longrun2_integrated_evidence/p1j16_short_term_memory/*`
- `experiments/longrun2_integrated_evidence/p1j18_interruption_recovery/*`
- `experiments/longrun2_integrated_evidence/needle_action_tendency_closure.json`
- `experiments/longrun2_integrated_evidence/runtime_spontaneous_commit_satisfaction.json`

## 5. 实际结果

正式脚本:

```text
python scripts\run_longrun2_integrated_evidence.py
```

结果:

```json
{
  "passed": true,
  "json_path": "experiments\\longrun2_integrated_evidence\\longrun2_integrated_evidence_latest.json",
  "html_path": "experiments\\longrun2_integrated_evidence\\APV21_LongRun2_integrated_evidence.html",
  "markdown_path": "experiments\\longrun2_integrated_evidence\\APV21_LongRun2_integrated_evidence.md",
  "summary_png_path": "experiments\\longrun2_integrated_evidence\\APV21_LongRun2_summary.png"
}
```

正式默认 run 摘要:

```text
conditions: 8 / 8
capabilities: 5 / 5
attention ticks: 240
cognition_feedback: none
```

代表项指标:

```text
预测误差与注意分配:
- LongRun-1 子条件 9/9。
- 2 个注意 episode, 总计 240 ticks, 约 24.0 秒。
- stable_side_gaze_rate_avg = 0.0。
- max_anomaly_side_gaze_rate_avg = 0.6312。

短期记忆与回想:
- first_selected_items = 2。
- first_candidate_count = 4。
- cued_selected_events = 2。
- runtime_window_size = 16。

打断后的回想与继续:
- first_runtime_recovery_tick = 5。
- design_boundary = unfinished_is_soft_decaying_working_memory_bias_not_task_queue。

压力/疼痛预测到躲避行动倾向:
- pain_virtual = 0.8928。
- avoid_virtual = 0.3008。
- avoid_drive_before = 0.1159。
- avoid_drive_after = 0.3455。

草稿满意度与自主提交倾向:
- baseline_commit_drive = 0.8078。
- habit_commit_drive = 0.9918。
- continuation_insert_drive = 1.7578。
- continuation_commit_drive = 0.4215。
- risky_commit_drive = 0.0164。
```

## 6. 哲学解释

LongRun-2 的意义不是“多放几个图更漂亮”, 而是把 AP 的几个核心闭环放在同一张证据地图上:

1. 预测误差与注意分配证明 AP 不是单 tick 机械反射系统。稳定、熟悉、符合预期的输入可以不抢注意; 违和、异常、高认知压输入更容易抢占注意。
2. 短期记忆与回想证明 AP 不是只能看眼前输入。它可以在短期窗口里回想刚刚想过、看过、听过的显著片段, 并支持线索偏置和疲劳。
3. 打断恢复证明 AP 的“没想完”不是硬任务队列, 而是会衰减的工作记忆偏置。新任务结束后, 原先未完成的思路更容易回来。
4. needle 行动倾向证明 action SA 是一等公民。看到针头时, 疼痛/压力/躲避可以通过 C* 预测 payload 和 planner drive 进入行动倾向, 而不是被排除在认知场之外。
5. 草稿满意度与自主提交证明发送/提交不是外部命令按钮, 而是行动竞争的一部分。习惯、任务锚、后继偏置、风险和奖惩都会塑形 commit drive。

这些都遵守 APV2.1 基线: `1 tick ~= 0.1s`, 拟人行为按 5-10 tick 或更长趋势窗口判断; C* virtual energy 表示预测强烈度/把握, 不是发生次数; 所有 SA 在状态场中保持一等公民地位。

## 7. 小白解释

如果给完全不了解 AP 的人看, 可以这样解释:

AP 不是一个先训练好再回答问题的传统神经网络模型。它更像一个持续运转的白箱认知系统: 每一小步都接收输入, 把当前状态和过去经验对照, 产生预测, 再让注意、感受、行动和学习一起决定下一步。

LongRun-2 证明的是当前 APV2.1 已经出现了一组像人的雏形行为:

- 熟悉背景不一定会打断它, 异常变化更容易吸引它。
- 它能回想刚刚发生或刚刚想过的内容。
- 它被打断后, 安静下来能继续之前没想完的思路。
- 它看到可能带来压力的东西, 会出现躲避倾向。
- 它写完一段内容后, commit/继续写/风险审查会作为行动倾向竞争。

这些不是“最终智能证明”, 但已经比单点 demo 更有说服力: 它们把预测、注意、记忆、打断恢复和行动能动性串成了一个可检查的闭环。

## 8. 验收

编译:

```text
python -m py_compile experiments\longrun2_integrated_evidence.py scripts\run_longrun2_integrated_evidence.py
```

结果:

```text
通过, 无编译错误。
```

LongRun-2 专项:

```text
python -m pytest tests\test_longrun2_integrated_evidence.py -q
```

结果:

```text
5 passed, 1 warning
```

正式产物静态检查:

```text
passed = True
summary = {
  "conditions_passed": 8,
  "conditions_total": 8,
  "capability_count": 5,
  "capabilities_passed": 5,
  "total_attention_ticks": 240,
  "read_only": "none"
}
```

产物大小检查:

```text
longrun2_integrated_evidence_latest.json: 7834 bytes
APV21_LongRun2_integrated_evidence.html: 13758 bytes
APV21_LongRun2_integrated_evidence.md: 6813 bytes
longrun2_capability_map.svg: 5945 bytes
APV21_LongRun2_summary.png: 123818 bytes
```

编码检查:

```text
HTML/Markdown/SVG 均未发现问号串或常见中文 mojibake 乱码标记。
```

相邻回归:

```text
python -m pytest tests\test_longrun2_integrated_evidence.py tests\test_longrun1_evidence_dashboard.py tests\test_p1j16_short_term_memory_window.py tests\test_p1j18_continuous_interruption_recovery.py tests\test_needle_action_tendency_closure.py tests\test_runtime_spontaneous_commit_satisfaction.py -q
```

结果:

```text
28 passed, 1 warning
```

警告来自 legacy APV2 hearing sensor 使用 Python `audioop`, 与本轮 LongRun-2 逻辑无关。

## 9. 当前边界

LongRun-2 仍然有明确边界:

1. 它不是同一 runtime 的小时级/天级连续生命体长跑。
2. 它不证明最终开放世界通用智能。
3. 它不证明真实 OS/鼠标键盘外部执行已经安全接通。
4. 它不证明所有多模态复杂任务已经掌握。
5. 它是代表项综合证据, 不是所有实验的全量重跑。

这些边界不是缺点, 而是为了让报告在对外展示时保持可信。可信的证据要知道自己证明了什么, 也要知道自己没有证明什么。

## 10. 下一步建议

下一步建议推进 LongRun-3, 但不要急着扩大外部能力:

1. 把 LongRun-2 的代表项扩展到更长 episode, 例如 600-1800 ticks, 对应约 1-3 分钟的人类时间片段。
2. 做固定随机种子和多组外界扰动 seed, 观察注意、短期记忆、打断恢复、行动 drive 是否稳定。
3. 加入定期采样和失败 replay, 让报告不只显示通过, 也能展示系统什么时候犹豫、什么时候恢复、什么时候风险审查。
4. 再接 P1-H PostgreSQL 冷/热加载审计, 检查长期证据在持久化后是否可复现。
5. 最后再考虑把 P1-J 多模态观测台的图像/音频片段嵌入 LongRun 报告, 做更直观的公开展示。

这一轮的结论是: LongRun-2 已经可以作为“APV2.1 当前综合拟人证据入口”。它足够适合拿去给别人解释当前系统到底证明了什么, 但仍然诚实保留了长期生命体长跑和真实外部行动执行的边界。
