# APV2.1 P1-L-15 多任务多错法草稿修订 teacher-off 长场景落地报告

日期: 2026-06-01

## 结论

P1-L-15 已落地并通过验收。它把 P1-L-9 的只奖惩教育退火、P1-L-14 的多个未完成想法回想、P1-L-8 的多错法草稿修订接到同一个 teacher-off 长场景里。

最终 teacher-off 阶段没有 teacher action_bias、teacher state_items 或 teacher feedback。AP 在三个被打断的草稿任务中, 通过短期记忆回想、回读、虚实不一致状态场材料、参数记忆、行动后果记忆和同参疲劳的竞争, 完成了三份不同错法草稿的局部修订和内部 commit。

## 本轮关键修正

1. 突发视觉输入补充空间参数。

此前突发 warning 只有目标标签, 没有 `x/y` 或 `bbox_norm`。planner 为避免无空间坐标的裸眼动污染参数学习, 会拒绝把它变成 `move_gaze_to` 候选。本轮没有绕过 planner, 而是让突发视觉 SA 自身携带 `vision.spatial`、`vision.focus`、`vision.motion` 和 `bbox_norm`。这样眼动候选仍然来自当前状态场里的外界视觉对象。

2. 短期记忆窗口增加 `unfinished_decay` 参数。

P1-L-15 是 270 tick 长场景。原先未完成痕迹按固定 `0.90/tick` 衰减, 到几十秒后 commit 时可能已经自然消失, 造成 `resolve_unfinished` 审计看不到关闭过程。本轮把未完成衰减做成窗口参数, P1-L-15 使用较慢衰减, 让长场景中的“还没想完”保持为可衰减软偏置。

3. `resolve_unfinished` 收紧为具体标签匹配。

原先只要任意标签相交就会关闭未完成痕迹, 容易因为 `skill::open_draft_revision`、`text_action::draft_state` 这类公共标签把多个未完成任务一起关闭。本轮新增具体标签过滤: 公共技能/角色标签可用于 recall 上下文, 但不能单独关闭未完成痕迹。关闭必须匹配具体任务、文本、视觉对象、音频短语或具体后继内容。

4. 报告补充小白解释和诚实边界。

HTML/Markdown/JSON 报告均明确写出: 短期记忆中的未完成痕迹只是可衰减回想偏置, 不是任务队列; C* alignment proxy 只提供状态场材料, 不执行编辑; 内部 commit 不是现实网络发送。

## 哲学一致性审查

- 没有新增隐藏任务队列。未完成任务由短期记忆窗口中的事件痕迹表达, 会衰减、疲劳, 也会被新的输入压过。
- 没有把答案写入 AP 行动器。受控 `target_text` 只用于评估和生成虚实不一致材料, 编辑仍由 `text_insert/delete/replace/reread/commit` 候选竞争产生。
- 没有用老师在 teacher-off 阶段扶着走。长场景 teacher action_bias/state_items/feedback 全部为 0。
- 没有全局 TopN 行动竞争。行动仍按冲突域并行竞争; 视觉中心只在自己的行动器内选择一个目标。
- 所有 SA 仍是一等公民。视觉、听觉、文本、行动、反馈、认知感受、回想痕迹都进入状态场或审计 trace。

## 关键结果

- A 初始草稿: `红苹果在右边`; 最终 commit: `红色苹果在左边`。
- B 初始草稿: `黄色香蕉球在左边呀`; 最终 commit: `黄色香蕉在右边`。
- C 初始草稿: `球绿色在右边呀`; 最终 commit: `绿色球在左边`。
- 操作覆盖: insert=2, delete=4, replace=3, reread=40, commit=3。
- 熟悉背景 tick 出现但不抢注意。
- 突发输入 A/B/C 均触发视觉注意。
- 三个 commit 后可见文本框清空。
- `resolve_unfinished` 逐个关闭 C、B、A 的具体未完成痕迹, 公共泛化标签被记录为 `generic_overlap_ignored`。

## 输出文件

- `experiments/p1l15_multi_error_multitask_revision_teacher_off/p1l15_multi_error_multitask_revision_teacher_off_latest.json`
- `experiments/p1l15_multi_error_multitask_revision_teacher_off/APV21_P1L15_multi_error_multitask_revision_teacher_off.html`
- `experiments/p1l15_multi_error_multitask_revision_teacher_off/APV21_P1L15_multi_error_multitask_revision_teacher_off.md`
- `experiments/p1l15_multi_error_multitask_revision_teacher_off/APV21_P1L15_summary.png`

## 验收命令

- `python -m py_compile memory\short_term\memory_window.py experiments\p1l15_multi_error_multitask_revision_teacher_off.py scripts\run_p1l15_multi_error_multitask_revision_teacher_off.py tests\test_p1l15_multi_error_multitask_revision_teacher_off.py`
- `python scripts\run_p1l15_multi_error_multitask_revision_teacher_off.py`
- `python -m pytest tests/test_p1l15_multi_error_multitask_revision_teacher_off.py -q`
- `python -m pytest tests/test_p1l14_multi_unfinished_multitask_teacher_off.py -q`
- `python -m pytest tests/test_p1l12_interruption_recall_teacher_off.py tests/test_p1l13_multitask_inattention_stability.py -q`
- `python -m pytest tests/test_p1j20_inattention_attention_capture.py tests/test_public5_apv21_interruption_inattention_showcase.py -q`

## 验收结果

- P1-L-15: 5 passed。
- P1-L-14: 4 passed。
- P1-L-12 + P1-L-13: 8 passed。
- P1-J-20 + Public-5: 7 passed。
- 仅有 legacy `audioop` deprecation warning, 与本轮改动无关。

## 诚实边界

P1-L-15 仍是受控长场景实验, 不是开放世界桌宠完成态。它证明的是: 在受控环境中, 多个未完成草稿、多种错法、熟悉背景不注意、突发注意抢占、无参短期记忆回想、teacher-off 修订和内部提交可以组成一条可审计闭环。下一步还需要更开放的数据、真实视觉/听觉输入、真实软沙箱行动和规模化持久化召回审计。
