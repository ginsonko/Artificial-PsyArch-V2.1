# ColdSave: P1-L-12 多任务打断、短期记忆回想继续、teacher-off 保持落地报告

日期: 2026-06-01  
性质: 落地 + 验收 + 最终汇总报告  
关联设计:

- `docs/ColdSave_P1-L-12多任务打断回想继续teacher-off保持设计_20260601.md`
- `docs/ColdSave_P1-L-12多任务打断回想继续teacher-off保持自审_20260601.md`

## 1. 本轮目标

P1-L-12 要验证一个更像人的连续过程:

```text
正在写主任务草稿
-> 外界突发输入抢占注意
-> 先处理眼前突发对象
-> 安静下来后无参数回想刚才没写完的内容
-> 回到草稿继续写
-> 出现手滑
-> 回读后局部修订
-> 完整草稿才内部 commit
```

这一步把 P1-J 的注意抢占 / 短期记忆 / 未完成思路软偏置, P1-L 的 teacher-off 写作修订保持, 以及 P1-G 的草稿满意度 / commit 闭合接到了一条长 episode 里。

## 2. 哲学边界

本轮继续保留以下边界:

- 所有 SA 仍是一等公民。视觉、音频、草稿行动、短期记忆回想、认知感受、行动反馈都可以进入状态场或 trace。
- 未完成思路不是任务队列。它只是在 `ShortTermMemoryWindow` 里的软标记, 会衰减、疲劳、只在合适窗口提高回想概率。
- teacher-off 阶段没有教师 action bias、没有教师 state hint、没有教师 feedback、没有参数答案提示。
- 内部 `text_commit` 仍只是草稿闭合 trace, 不是现实网络发送。
- 实验允许突发输入带来的先天注意抢占/文本通道抑制, 但这些标记为 `not_teacher_intervention`, 不携带答案文本。
- C* / 预期能量只提供预测压力和修订机会, 不是绝对真理, 也不直接执行行动。

## 3. 设计

### 3.1 episode 结构

训练前置继续复用 P1-L-10 的课程:

- 强辅助: `红色苹果在左边`
- 只奖惩: `蓝色杯子在右边`
- teacher-off 长 episode: `黄色香蕉在右边`

teacher-off 长 episode 的受控输入:

- 主任务视觉: 右侧黄色香蕉, 左侧绿色小球干扰。
- 主任务音频: `请描述右边的水果`。
- 突发输入: 左侧红色警示闪动 + 音频短语 `先看左边警示`。

### 3.2 行为阶段

- `main_start`: AP 写出 `黄`、`色`、`香`, 形成未完成草稿。
- `interrupt_capture`: 红色警示进入状态场, `move_gaze_to` / `inspect_residual` 等注意行动被拉高。
- `interrupt_settle`: 突发输入继续存在但下降, 文本通道仍不应急着提交。
- `quiet_recall`: 外界安静, `recall_recent_context` / `replay_recent_context` 可以无参数召回短期记忆。
- `resume_write`: 回想主线后继续写, 并允许出现一次手滑。
- `reread_repair_commit`: 回读, 局部替换错误, 再内部提交。

## 4. 审查完善

第一版脚本已经能得到最终 `黄色香蕉在右边`, 但逐 tick trace 暴露出两个问题:

1. 打断后还会提交半句 `黄色香`。
2. 完整提交后会连续多个 tick 重复 commit。

这两个问题都会损伤 AP 哲学:

- 半句提交不符合“阅读后满意才发送/提交”的草稿满意度图景。
- 重复提交不符合行动闭合后的疲劳/稳定状态, 对未来真实发送边界也不安全。

因此本轮没有接受“结果对了就算过”, 而是增加了过程级验收条件:

- `interrupt_capture` / `interrupt_settle` 期间不能 commit。
- `quiet_recall` 期间不能 commit。
- 最终 commit 必须发生在恢复续写和回读之后。
- 同一份草稿已经 commit 后, 若没有新编辑, commit drive 必须受到闭合疲劳抑制。

## 5. 通过落地

### 5.1 通用 planner 修改

文件: `core/action/planner.py`

新增/强化:

- `unfinished_strength` 会软抑制 premature commit。
- `recent_commit_fatigue` 会抑制刚提交后的重复 commit。
- `same_draft_commit_fatigue` 会抑制同一草稿未变化时重复 commit。
- candidate notes 中记录 `unfinished_strength`、`recent_commit_fatigue`、`same_draft_commit_fatigue`、`last_commit_tick`、`last_mutation_tick`, 方便审计。

这些不是 P1-L-12 专用 if-else, 而是通用草稿满意度和行动闭合逻辑: 已经闭合的草稿, 如果没有新编辑或新任务, 不应该每个 tick 重复触发 commit。

### 5.2 P1-L-12 实验修改

文件: `experiments/p1l12_interruption_recall_teacher_off.py`

新增/强化:

- 打断阶段加强内部注意抢占与文本通道抑制, 避免半句提交。
- 安静回想阶段抑制 commit, 让它先回想而不是立刻提交。
- 输出 `commit_ticks`、`interrupt_commit_ticks`、`quiet_recall_commit_ticks`、`final_commit_ticks`。
- pass conditions 增加:
  - `no_commit_during_interrupt_or_quiet_recall`
  - `final_commit_after_resume_and_reread`
- 小白摘要去掉 P1-L-10 继承来的空白摘要噪声。

### 5.3 测试修改

文件: `tests/test_p1l12_interruption_recall_teacher_off.py`

新增/强化:

- 检查 teacher-off 边界仍为 0。
- 检查打断期和 quiet recall 期没有 commit。
- 检查最终 commit 在恢复续写和回读之后。
- 检查短期记忆回想既允许 `recall_recent_context`, 也允许等价的 memory action, 但必须在 trace 中表现为无参数未完成恢复。

## 6. 严谨验收测试

### 6.1 P1-L-12 运行结果

命令:

```powershell
python scripts\run_p1l12_interruption_recall_teacher_off.py
```

结果:

- `passed: true`
- 最终内部提交: `黄色香蕉在右边`
- 目标: `黄色香蕉在右边`
- teacher-off 教师信号:
  - `teacher_off_action_bias_count = 0`
  - `teacher_off_state_item_count = 0`
  - `teacher_off_feedback_count = 0`
- 打断注意 tick: `3..25`
- quiet recall 起点: `26`
- 恢复续写 tick: `38, 41, 42, 43`
- 最终 commit tick: `45`
- 打断/安静回想期 commit tick: `[]`

代表 trace:

```text
tick 0  main_start        insert 黄        -> 黄
tick 1  main_start        insert 色        -> 黄色
tick 2  main_start        insert 香        -> 黄色香
tick 3  interrupt_capture reread + gaze    -> 被突发警示打断
tick 19 interrupt_settle  gaze/inspect     -> 不提交半句
tick 26 quiet_recall      recall main      -> 无参数回想主线
tick 38 resume_write      insert 球        -> 手滑: 黄色香球
tick 39 resume_write      reread           -> 回读: 黄色香球
tick 40 resume_write      replace 球->蕉   -> 修成: 黄色香蕉
tick 41 resume_write      insert 在        -> 黄色香蕉在
tick 42 resume_write      insert 右        -> 黄色香蕉在右
tick 43 resume_write      insert 边        -> 黄色香蕉在右边
tick 44 resume_write      reread           -> 回读完整草稿
tick 45 resume_write      commit           -> 内部提交 黄色香蕉在右边
```

### 6.2 编译检查

命令:

```powershell
python -m py_compile core\action\planner.py experiments\p1l12_interruption_recall_teacher_off.py tests\test_p1l12_interruption_recall_teacher_off.py
```

结果: 通过。

### 6.3 P1-L-12 单测

命令:

```powershell
python -m pytest -q tests\test_p1l12_interruption_recall_teacher_off.py
```

结果:

```text
4 passed, 1 warning
```

warning 来自 legacy `audioop` deprecation, 与本轮修改无关。

### 6.4 相关长链回归

命令:

```powershell
python -m pytest -q tests\test_p1l10_multimodal_draft_revision_loop.py tests\test_p1l11_long_multimodal_evidence_player.py tests\test_p1j18_continuous_interruption_recovery.py tests\test_p1l12_interruption_recall_teacher_off.py
```

结果:

```text
16 passed, 1 warning
```

### 6.5 草稿满意度 / 教育退火敏感回归

命令:

```powershell
python -m pytest -q tests\test_runtime_spontaneous_commit_satisfaction.py tests\test_runtime_draft_satisfaction_local_edit.py tests\test_runtime_short_sentence_writing_strategy.py tests\test_p1l1_skill_scaffold_draft_commit.py tests\test_p1l7_skill_scaffold_fade_retention.py tests\test_p1l7b_real_virtual_revision_fade.py tests\test_p1l8_open_draft_revision.py tests\test_p1l9_feedback_only_revision_learning.py
```

结果:

```text
39 passed, 1 warning
```

这说明通用 commit 闭合疲劳没有压坏“该提交时提交”的旧能力。

## 7. 产物

P1-L-12 输出:

- JSON: `experiments/p1l12_interruption_recall_teacher_off/p1l12_interruption_recall_teacher_off_latest.json`
- HTML: `experiments/p1l12_interruption_recall_teacher_off/APV21_P1L12_interruption_recall_teacher_off.html`
- Markdown: `experiments/p1l12_interruption_recall_teacher_off/APV21_P1L12_interruption_recall_teacher_off.md`
- 摘要图: `experiments/p1l12_interruption_recall_teacher_off/APV21_P1L12_summary.png`

## 8. 小白解释

这次实验可以理解成:

一个人正在写“黄色香蕉在右边”, 刚写到“黄色香”时, 左边突然闪出红色警示并发出声音。它没有继续埋头写, 而是先把注意力转过去。等警示过去、环境安静下来后, 它不是靠老师提醒, 而是自己从短期记忆里想起“刚才那句话还没写完”。于是它回来继续写。途中它手滑写成“黄色香球”, 回头一读发现不顺, 又把“球”局部改成“蕉”, 最后完整回读后才提交“黄色香蕉在右边”。

关键点不是最终文字对了, 而是中间过程像人:

- 会被突发事件打断。
- 会暂时放下刚才的草稿。
- 安静后会回想刚才没做完的事。
- 会继续原来的思路。
- 会手滑。
- 会回读。
- 会局部修错。
- 不会半句话就提交。
- 同一份草稿提交过后不会每个 tick 重复提交。

## 9. 本轮能证明什么

可以较有把握地说:

- APV2.1 已经能在受控多模态 episode 中表现出“打断 -> 回想 -> 继续 -> 修订 -> commit”的白箱过程。
- teacher-off 长 episode 没有外部教师直接给行动参数或答案。
- 短期记忆的未完成标记是软偏置, 不是硬任务队列。
- 草稿满意度不只看“有没有字”, 还受未完成感、回读、修订风险、闭合疲劳影响。
- 行动闭环开始更接近真实人类的连续认知, 而不只是一次性生成正确答案。

## 10. 还不能过度宣称什么

还不能说:

- 已经是开放世界桌宠。
- 已经接入真实摄像头、麦克风、桌面控制。
- 已经完全摆脱受控实验的 C* 修订机会代理。
- 已经证明强语言泛化超过 Transformer。
- 内部 commit 等于真实网络发送。

更严谨的说法是:

```text
P1-L-12 证明了受控多模态草稿任务中,
APV2.1 可以在 teacher-off 边界下,
通过短期记忆软回想和草稿行动闭环,
完成更像人的打断恢复与局部修订过程。
```

## 11. 下一步建议

下一步最自然做 P1-L-13:

```text
双任务或三任务交错:
主任务 A 写到一半
-> 突发任务 B 需要短暂处理
-> 另一个熟悉背景输入 C 不抢注意
-> 安静后回想 A
-> 继续写
-> 若 B 又出现第二次, 能再次切换
-> 最后按状态场满意度决定是否 commit
```

P1-L-13 的价值是把 P1-L-12 从“一次打断恢复”推进到“多任务来回切换和不注意稳定性”, 更接近未来桌宠/软沙箱开放世界。

