# P1-L-7b 独立局部修错保持落地报告

日期: 2026-06-01

## 1. 本轮结论

P1-L-7b 已落地并通过验收。当前 APV2.1 在受控内部草稿任务中已经能展示:

- 无教师/无反馈 baseline 下，简单手滑可以通过通用“回读 -> 虚实冲突 -> 局部替换 -> 提交”链条修好。
- 教师强辅助阶段，`text_replace(span,new_text)` 的真实文本行动事件进入 `ActionParameterMemory`。
- 教师弱辅助阶段，在更少软偏置下仍能修复新内容。
- 只奖惩阶段，教师不给 action_bias 和参数，只给事后奖惩，AP 仍能完成修错。
- 教师关闭阶段，`teacher_action_bias_count=0` 且 `teacher_feedback_count=0`，新错例 “我喜换复盘” 被修成并提交为 `我喜欢复盘`。
- 未回读 guard 不会第 0 tick 直接硬替换，先回读后才允许修。
- 正常新文本 guard `我喜欢观察` 不发生随机替换。

这意味着 P1-L-7 早期暴露的“关闭老师后手滑还不会稳定自修”短板，在当前受控文本草稿范围内已经被补上。

## 2. 关键设计修正

### 2.1 runtime 参数事件链补齐

修改 `core/runtime/engine.py`:

- `_build_action_causal_window()` 现在从 `TextActionActuator.parameter_events(output_events)` 提取 `text_parameter_events`。
- `_consume_pending_action_feedback()` 现在把 `text_parameter_events` 和视觉/听觉参数事件一起传入 `planner.record_feedback()`。

意义:

> `text_replace` 不再只是修改了内部 buffer；它的 span、from_token、new_text、expected_token、conflict_index 会进入已有的参数化行动学习系统。

这没有新增外置纠错模块，只是把已有文本行动器与已有 `ActionParameterMemory` 接通。

### 2.2 TextActionActuator 增加只读可见文本接口

修改 `core/action/text_actuator.py`:

- 新增 `visible_text()`，供实验在行动前记录 `before_text`。

意义:

> 只用于实验/报告记录行动前后差异，不参与 AP core 的决策。

### 2.3 P1-L-7 更新为能力升级后的复测报告

修改:

- `experiments/p1l7_skill_scaffold_fade_retention.py`
- `tests/test_p1l7_skill_scaffold_fade_retention.py`

原因:

P1-L-7 原测试期待“无教师手滑失败”。但当前通用修错链已经能在 baseline 中修好简单手滑。继续把成功当失败，会让报告落后于系统现状。

更新后 P1-L-7 继续证明:

- 教师退火后的回读提交节奏保持；
- 早期短板已被当前 P1-L-7b/通用修错链补上；
- 更严格的 teacher-off 修错保持由 P1-L-7b 单独证明。

## 3. 新增实验

新增:

- `experiments/p1l7b_real_virtual_revision_fade.py`
- `scripts/run_p1l7b_real_virtual_revision_fade.py`
- `tests/test_p1l7b_real_virtual_revision_fade.py`

默认产物:

- `experiments/p1l7b_real_virtual_revision_fade/p1l7b_real_virtual_revision_fade_latest.json`
- `experiments/p1l7b_real_virtual_revision_fade/APV21_P1L7b_real_virtual_revision_fade.html`
- `experiments/p1l7b_real_virtual_revision_fade/APV21_P1L7b_real_virtual_revision_fade.md`
- `experiments/p1l7b_real_virtual_revision_fade/APV21_P1L7b_summary.png`

## 4. P1-L-7b 阶段结果

### baseline_no_teacher_slip

- committed: `我喜欢学习`
- first_reread_tick: 3
- first_replace_tick: 6
- teacher_action_bias_count: 0
- teacher_feedback_count: 0

解释:

新 planner 在没有教师和反馈时也能修好简单手滑。这不是外置纠错器，而是现有通用 mismatch 修订链起效: 先写出错字，随后草稿回读进入状态池，虚实冲突产生修订压力，最后局部替换。

### strong_scaffold_revision

- committed: `我喜欢学习`
- first_reread_tick: 1
- first_replace_tick: 6
- teacher_action_bias_count: 29
- teacher_feedback_count: 19

解释:

教师强辅助演示“回读后局部替换”。替换不是教师直接改文本，而是 `action::text_replace` 进入普通行动竞争并由文本行动器执行。

### weak_scaffold_revision

- committed: `我喜欢记录`
- first_reread_tick: 1
- first_replace_tick: 6
- teacher_action_bias_count: 30
- teacher_feedback_count: 19
- action_bias_strength_sum 从强辅助的 6.2354 降到 1.5179

解释:

提示总强度明显降低后，AP 仍能修复新内容。

### feedback_only_revision

- committed: `我喜欢整理`
- first_reread_tick: 1
- first_replace_tick: 6
- teacher_action_bias_count: 0
- teacher_feedback_count: 19

解释:

教师不再给行动偏置和参数，只做事后奖惩。AP 仍能在训练阶段完成修错，并继续把行动结果写入 outcome/parameter memory。

### teacher_off_new_slip

- committed: `我喜欢复盘`
- first_reread_tick: 1
- first_replace_tick: 6
- teacher_action_bias_count: 0
- teacher_feedback_count: 0

解释:

这是本轮最关键证据。教师完全关闭后，AP 面对新短句和新手滑，仍能靠自身状态场、通用修错链、行动后果记忆和参数化替换记忆完成修错。

### teacher_off_no_reread_guard

- immediate_replace_selected: false
- first_reread_tick: 0
- first_replace_tick: 1

解释:

高候选/高虚能量不是硬替换命令。AP 没有在第 0 tick 直接改，而是先回读，再允许修订。这符合“高虚能量必须和文本注意/回读/认知感受/行动评估共同作用”的哲学边界。

### teacher_off_coherent_novel_guard

- committed: `我喜欢观察`
- first_replace_tick: -1
- teacher_action_bias_count: 0
- teacher_feedback_count: 0

解释:

正常的新文本不会被乱改，说明修错不是盲目的 replace 冲动。

## 5. 验收结果

已运行:

- `python -m py_compile core\runtime\engine.py core\action\parameter_memory.py core\action\planner.py core\action\text_actuator.py experiments\p1l7b_real_virtual_revision_fade.py scripts\run_p1l7b_real_virtual_revision_fade.py`
- `python scripts\run_p1l7b_real_virtual_revision_fade.py`
- `python scripts\run_p1l7_skill_scaffold_fade_retention.py`
- `python -m pytest -q tests\test_p1l7_skill_scaffold_fade_retention.py tests\test_p1l7b_real_virtual_revision_fade.py`
- `python -m pytest -q tests\test_p1j8_visual_exploration_parameter_learning.py tests\test_phase1_text_chain.py tests\test_runtime_text_revision_strategy.py tests\test_runtime_draft_satisfaction_local_edit.py`
- `python -m pytest -q tests\test_runtime_short_sentence_writing_strategy.py tests\test_runtime_spontaneous_commit_satisfaction.py tests\test_p1l1_skill_scaffold_draft_commit.py`

结果:

- P1-L-7 + P1-L-7b: `9 passed, 1 warning`
- 视觉参数学习 + 基础文本/修订回归: `92 passed, 1 warning`
- 短句/提交/教育链回归: `16 passed, 1 warning`

唯一 warning:

- legacy 音频模块 `audioop` 的 Python 3.13 弃用警告，与本轮逻辑无关。

## 6. 理论评价

本轮最值得注意的结果不是“它把某个字改对了”，而是:

1. 错误字并没有被硬编码识别。
2. 修错不只依赖高虚能量。
3. 行动必须经过文本回读、状态池可见 mismatch、认知感受、行动竞争、行动反馈。
4. 教师关闭后，新错例仍能在多个 tick 内完成“看一眼 -> 觉得不对 -> 局部修改 -> 提交”的过程。

这更接近你希望的 AP 哲学:

> 具体开放世界答案不靠教师穷举，而是让 AP 学到“某类认知过程下某类行动后果更好”的隐变量经验。

## 7. 诚实边界

当前仍不能过度宣称:

- 这不是开放世界完整语言能力。
- 这不是证明 AP 已经超过 Transformer。
- 这不是对真实聊天软件的外部发送。
- 这是受控内部草稿技能，证明的是教育退火、虚实冲突修订、行动后果学习和 teacher-off 保持的局部闭环。

更严谨的公开说法:

> APV2.1 当前已在受控内部草稿场景中证明: 它可以通过回读自己的文本、感知预测与现实的局部冲突、调用带参替换行动、从奖惩和参数反馈中学习，并在教师关闭后保持简单局部修错能力。

## 8. 下一步建议

短期最自然的下一步:

1. 把 P1-L-7b 汇入 Public-3/总展板，作为“可教育、可退火、关闭教师后保持”的强证据。
2. 做 P1-L-8: 更开放的草稿回复 episode，引入多种错法:
   - 少字；
   - 多字；
   - 字序错；
   - 语义近似但不够好；
   - 多处局部冲突。
3. 做 P1-L-9: 教师只做奖励/惩罚，不给任何参数提示的更长训练，看参数化修订是否还能逐步稳定。
4. 再往后才适合进入桌宠/软沙箱，因为真实桌面回复必须依赖这种“先草稿、回读、自修、再发送”的安全闭环。

