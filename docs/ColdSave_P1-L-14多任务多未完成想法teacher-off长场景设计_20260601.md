# ColdSave: P1-L-14 多任务交错、多个未完成想法与 teacher-off 长场景设计

日期: 2026-06-01

性质: 设计 -> 审查完善 -> 落地前设计记录

## 1. 目标

P1-L-13 已经证明一次主线被打断后, AP 可以在 teacher-off 阶段靠短期记忆软偏置回想继续。

P1-L-14 要推进到更接近真实桌宠/软沙箱的几十秒场景:

```text
主线 A 写到一半
-> 熟悉背景出现但不抢注意
-> 突发打断 A
-> 主线 B 出现并写到一半
-> 第二次突发打断 B
-> 安静窗口中无参回想
-> 先恢复更近/更强/未闭合的 B
-> B 回读、修订、提交并清空文本框
-> B 的未完成压力降低
-> 再次安静后 A 浮上来
-> A 回读、修订、提交并清空文本框
```

核心不是证明它能“按列表做两件事”, 而是证明多个未完成痕迹在同一个短期记忆窗口中竞争, 能靠 recency / salience / unfinished_strength / fatigue / action feedback 自然轮换出来。

## 2. 哲学边界

必须遵守:

- 未完成想法是短期记忆软偏置, 不是任务队列。
- teacher-off 阶段不允许 action_bias / state_items / feedback。
- 熟悉背景仍进入状态场, 只是因为低认知压不抢注意。
- 突发输入可以通过惊/违和/认知压抢占注意。
- 所有 SA 一等公民, 包括视觉、音频、文本草稿、行动、行动反馈、认知感受、短期记忆回想。
- `text_commit` 是内部草稿闭合 trace, 不是现实网络发送。
- commit 后清空当前可见文本框, sent memory 进入短期记忆。
- 完成一个草稿后, 对应未完成压力应通过 action feedback 自然降低, 不能反复浮上来。

## 3. 通用补强: 完成后削弱未完成痕迹

当前 `ShortTermMemoryWindow.mark_unfinished(...)` 能建立未完成软痕迹, recall 时通过 unfinished boost 提高其权重。

P1-L-14 需要一个对称的通用接口:

```text
resolve_unfinished(labels, reason, amount)
```

语义:

- 当某个草稿 commit 成功后, action feedback 表示这条未完成思路已经闭合。
- 短期记忆中与这些 labels 匹配的 unfinished row 强度降低。
- 这不是硬删除任务, 也不是 scheduler 完成队列。
- 它只是行动后果改变状态场: “这件事已经做完”的压力变低。
- 若没有完全闭合, 也可以只降低一部分。

验收重点:

- B commit 后, B 的 unfinished strength 下降。
- 随后 A 更容易被无参回想召回。
- 这体现类似人的“做完眼前事以后, 另一个没做完的事又想起来”。

## 4. P1-L-14 场景设计

任务 A:

- `红色苹果在左边`
- 前半段先写 `红色苹果`
- 第一次突发打断后被标记为未完成。

任务 B:

- `黄色香蕉在右边`
- 中途故意出现一次手滑, 例如 `蕉` 写成 `球`
- 第二次突发打断后被标记为未完成。
- 安静后更近、更强, 先被恢复。

背景:

- 熟悉背景出现多次, 进入状态场但不抢注意。
- 记录 familiar_background_ticks 和 familiar_attention_capture_ticks。

突发:

- 两次不同的 warning 输入。
- 记录 interrupt_attention_ticks_by_event。

teacher-off:

- 长 episode 中 action_bias/state_items/feedback 都为 0。
- 训练阶段可以存在课程和奖惩, 但最终长场景不可实时扶持。

## 5. 验收条件

核心 pass 条件:

- 训练阶段通过。
- teacher-off 无 action_bias / state_items / feedback。
- 存在两个未完成标记: A 和 B。
- 熟悉背景进入状态场但不抢注意。
- 两次突发输入都产生注意抢占。
- 安静后触发无参短期记忆回想。
- B 在第一次恢复窗口先于 A 被召回并恢复写作。
- B 最终提交 `黄色香蕉在右边`, commit 后文本框清空。
- B 闭合后, B 的 unfinished strength 下降。
- 后续 A 被召回并恢复写作。
- A 最终提交 `红色苹果在左边`, commit 后文本框清空。
- 没有突发/安静回想期过早 commit。
- 没有非目标过早 commit。
- 最终内部提交顺序是 B 后 A, 但不是通过硬编码任务队列实现。

## 6. 诚实边界

P1-L-14 仍是受控实验:

- 不是开放世界桌宠实测。
- 不是现实网络发送。
- 任务 A/B 的目标文本仍由实验外部 evaluator 用于验收。
- 当前仍会有受控 C* 修订机会代理。

但它比 P1-L-13 更强:

- 从一次未完成恢复推进到多个未完成痕迹竞争。
- 从单次打断推进到多次背景/突发/安静窗口。
- 从“能恢复”推进到“能闭合一个以后自然想起另一个”。
