# ColdSave: P1-L-14 多任务多未完成想法 teacher-off 长场景落地报告

日期: 2026-06-01

性质: 设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告

## 1. 目标

P1-L-14 用一个更接近真实几十秒场景的 teacher-off episode 检查:

- A 任务写到一半或写完但还没闭合时被打断。
- 熟悉背景输入进入状态场, 但认知压接近 0, 不抢注意。
- B 任务出现并被第二次突发输入打断。
- 安静窗口里不靠老师实时提示, 由短期记忆的未完成痕迹、近因、显著性、疲劳和行动反馈共同决定先恢复哪个想法。
- B 闭合后, B 的未完成压力被 action feedback 软解决, A 再浮上来、回读、提交。

最终目标不是做隐藏任务队列, 而是验证“多个未完成想法在同一状态场/短期记忆窗口中竞争, 关闭一个后另一个自然浮上来”。

## 2. 审查与修正

本轮发现并修了三个通用问题:

1. `ShortTermMemoryWindow._compact_items` 以前先按输入顺序截断, 再排序。课程积木如果排在前面, 当前高能任务 SA 会被提前丢掉。现在改为先收集候选, 再按能量/注意/认知压排序截断, 更符合状态场显著性竞争。

2. 多草稿面板场景中, inactive draft 的 `anchor_meta.schema_id` 仍是 `text_draft_state/v1`, planner 只看 schema 会把已提交清空的 B 面板误当成当前 A 面板。现在 `draft_writing_context` 优先 `active_draft_surface=True` 的草稿面; inactive 草稿仍保留为一等 SA, 但不冒充当前编辑器。

3. 安静回想的第一跳仍是无参数回想; 一旦某个未完成想法浮上来, 后续几 tick 会用当前工作记忆线索轻微维持连续性, 直到提交或让路。这是“顺着刚想起来的事继续想几秒”, 不是任务队列。

## 3. 落地文件

- `memory/short_term/memory_window.py`
- `core/action/planner.py`
- `experiments/p1l14_multi_unfinished_multitask_teacher_off.py`
- `scripts/run_p1l14_multi_unfinished_multitask_teacher_off.py`
- `tests/test_p1l14_multi_unfinished_multitask_teacher_off.py`
- `tests/test_short_term_memory_compaction_salience.py`
- `tests/test_planner_active_draft_surface_context.py`

输出物:

- `experiments/p1l14_multi_unfinished_multitask_teacher_off/p1l14_multi_unfinished_multitask_teacher_off_latest.json`
- `experiments/p1l14_multi_unfinished_multitask_teacher_off/APV21_P1L14_multi_unfinished_multitask_teacher_off.html`
- `experiments/p1l14_multi_unfinished_multitask_teacher_off/APV21_P1L14_multi_unfinished_multitask_teacher_off.md`
- `experiments/p1l14_multi_unfinished_multitask_teacher_off/APV21_P1L14_summary.png`

## 4. 核心结果

P1-L-14 最终通过。

关键 trace:

- teacher-off 长 episode 中 `action_bias=0`, `state_items=0`, `feedback=0`。
- A/B 两个未完成痕迹都成功建立。
- 熟悉背景 tick 为 `[4, 5, 6, 31, 32, 33, 88, 89, 90, 91, 92, 93]`, 抢注意 tick 为 `[]`。
- 两次突发输入都触发注意抢占。
- B 回想 tick 为 `[51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61]`。
- B 在 tick `61` 内部提交 `黄色香蕉在右边`, 并清空 B 草稿面。
- B commit 后 `resolve_unfinished` 软解决 B 的未完成压力。
- A 在 tick `[65, 66]` 浮上来。
- A 在 tick `66` 内部提交 `红色苹果在左边`, 并清空 A 草稿面。
- 无 premature commit。
- B 的手滑 `蕉 -> 球` 被回读和修订链条修回。

这组结果符合预期: 不是固定顺序脚本, 而是由短期记忆分数、近因、未完成强度、疲劳、行动反馈和草稿满意度一起形成行为。

## 5. 哲学对齐

- 所有 SA 仍是一等公民: 视觉、音频、草稿面、行动、反馈、认知感受、短期记忆回想都进入状态场或 trace。
- 未完成想法不是任务队列: `mark_unfinished` 和 `resolve_unfinished` 都只是短期记忆压力的软增减。
- teacher-off 长 episode 没有教师实时参数提示、状态提示或反馈。
- commit 仍是内部草稿闭合 trace, 不是现实网络发送。
- 多草稿面板修正服务未来桌宠/软沙箱: 多窗口文本状态都可被认知, 但当前行动器必须知道自己正在操作哪个面板。

## 6. 验收命令

已通过:

```powershell
python -m py_compile core\action\planner.py memory\short_term\memory_window.py experiments\p1l14_multi_unfinished_multitask_teacher_off.py scripts\run_p1l14_multi_unfinished_multitask_teacher_off.py tests\test_p1l14_multi_unfinished_multitask_teacher_off.py tests\test_planner_active_draft_surface_context.py tests\test_short_term_memory_compaction_salience.py
python scripts\run_p1l14_multi_unfinished_multitask_teacher_off.py
python -m pytest -q tests\test_p1l14_multi_unfinished_multitask_teacher_off.py tests\test_planner_active_draft_surface_context.py tests\test_short_term_memory_compaction_salience.py tests\test_short_term_memory_resolve_unfinished.py
```

当前结果:

- P1-L-14 脚本 `passed: true`
- 新增/相关机制测试 `8 passed`
- 仅有 legacy `audioop` deprecation warning, 与本轮无关

## 7. 诚实边界

P1-L-14 仍是受控实验:

- 不是开放世界完整桌宠能力。
- 不是现实网络发送。
- 任务内容和目标文本仍由受控课程构造。
- 草稿修订仍有受控 C* 修订机会代理, 后续要接更真实的长期经验召回。

但它比 P1-L-13 前进了一步: 已经从“一次打断恢复”推进到“多个未完成想法竞争、一个闭合后另一个自然浮上来”。

## 8. 下一步建议

建议下一步做 P1-L-15: 更长多任务交错 + 多错误草稿修订。

目标是把 P1-L-14 的多未完成恢复, 和 P1-L-8/P1-L-9 的开放草稿修订合并:

- 少字、多字、顺序错、语义近似但不够好、多处局部冲突。
- 多任务打断后恢复对应草稿。
- teacher-off 下回读、修订、提交。
- 保持“没有隐藏任务队列, 没有实时教师参数提示”的边界。
