# P1-L-17 多模态多任务长程 teacher-off 开放泛化落地报告

日期：2026-06-01

## 本轮完成内容

本轮完成了 P1-L-17：多模态多任务长程 teacher-off 开放泛化实验。

新增文件：

- `experiments/p1l17_multimodal_multitask_teacher_off.py`
- `scripts/run_p1l17_multimodal_multitask_teacher_off.py`
- `tests/test_p1l17_multimodal_multitask_teacher_off.py`
- `docs/ColdSave_P1-L-17多模态多任务长程teacher-off开放泛化设计_20260601.md`
- `docs/ColdSave_P1-L-17多模态多任务长程teacher-off开放泛化落地报告_20260601.md`

生成文件：

- `experiments/p1l17_multimodal_multitask_teacher_off/p1l17_multimodal_multitask_teacher_off_latest.json`
- `experiments/p1l17_multimodal_multitask_teacher_off/APV21_P1L17_multimodal_multitask_teacher_off.html`
- `experiments/p1l17_multimodal_multitask_teacher_off/APV21_P1L17_multimodal_multitask_teacher_off.md`
- `experiments/p1l17_multimodal_multitask_teacher_off/APV21_P1L17_summary.png`
- `experiments/p1l17_multimodal_multitask_teacher_off/P1L17_FINAL_REPORT.md`

## 实验目标

本轮把 P1-L-16 的多模态积木泛化，与 P1-L-14/15 的多任务打断、短期记忆回想、teacher-off 修订合并成一个 330 tick 的长 episode。

核心验证目标：

- 最终 teacher-off 阶段不给教师 action_bias、state_items、feedback。
- 不把完整答案作为动作参数、课程样本、训练 target 或外源 scene text SA 输入。
- AP 在同一个长场景中处理三个未见组合：
  - A：黄色苹果在左边
  - B：红色香蕉在右边
  - C：绿色苹果在右边
- 熟悉背景进入状态场但不抢注意。
- 突发视觉/听觉输入抢注意并打断文本闭合。
- 安静后通过短期记忆未完成痕迹回想，恢复草稿、回读、修订、提交。

## 哲学边界

本轮没有新增独立外置控制器，也没有做答案 if-else。

使用的是已有通用机制：

- 全 SA 状态场材料。
- token 级后继预测。
- `TextActionActuator` 的带参插入、替换、删除、回读、提交。
- `ShortTermMemoryWindow` 的短期记忆、未完成标记、回想疲劳、闭合削弱。
- `ActionConsequencePlanner` 的候选行动竞争、同参短期疲劳、参数记忆、行动后果记忆。
- 先天惊/认知压只作为软驱动力，不作为强制流程脚本。

重要边界：

- target text 只作为受控验收 oracle / C* 对齐代理参考，不作为动作执行器。
- 内部 commit 只是草稿闭合 trace，不是现实网络发送。
- 未完成痕迹不是任务队列；恢复顺序由近因、显著性、未完成强度、疲劳和当前状态竞争决定。

## 通过结果

脚本结果：

- `python scripts\run_p1l17_multimodal_multitask_teacher_off.py`
- `passed: true`

最终内部提交：

- C：绿色苹果在右边，tick 149
- B：红色香蕉在右边，tick 158
- A：黄色苹果在左边，tick 173

关键证据：

- teacher-off 信号为 `0/0/0`。
- 三个未见目标均不在课程 examples、训练 targets、教师 payload、teacher-off action params 中。
- 最终外源 scene 不含完整答案 text SA。
- 三个未完成痕迹都成功 stored。
- 熟悉背景出现，但 attention capture tick 为空。
- A/B/C 三次突发输入都触发注意抢占。
- A/B/C 都被短期记忆回想恢复。
- A/B/C 均只 commit 一次，且 commit 后可见文本框为空。
- A 出现一次手滑：预期“果”，实际写成“蕉”，之后回读并局部替换修复。
- 三个未完成痕迹在 commit 后都被 resolve 削弱。

## 验收测试

已通过：

- `python -m py_compile experiments\p1l17_multimodal_multitask_teacher_off.py scripts\run_p1l17_multimodal_multitask_teacher_off.py tests\test_p1l17_multimodal_multitask_teacher_off.py`
- `python -m pytest tests\test_p1l17_multimodal_multitask_teacher_off.py -q`
  - 4 passed
- `python -m pytest tests\test_p1l16_multimodal_openworld_generalization.py tests\test_p1l14_multi_unfinished_multitask_teacher_off.py tests\test_p1l15_multi_error_multitask_revision_teacher_off.py -q`
  - 13 passed

唯一 warning：

- legacy `audioop` deprecation warning，来自 `legacy_apv2\sensors\hearing_sensor_v1.py`，和本轮 P1-L-17 无关。

## 浏览器验证状态

尝试用 Codex in-app browser 打开 P1-L-17 的 `file://` 展示页时，被浏览器插件安全策略拒绝。没有绕过该限制。

页面内容、HTML、Markdown、JSON、PNG 是否存在以及 UTF-8 编码是否干净，已由 `tests/test_p1l17_multimodal_multitask_teacher_off.py` 直接读取文件完成验收。

## 严谨评价

P1-L-17 证明的是：在受控多模态长场景里，APV2.1 能把已学积木组合到未见目标，并在多次打断后靠短期记忆未完成痕迹恢复、回读、局部修订和内部提交。它比 P1-L-16 更像开放世界，因为它不是单一问题的一次完成，而是连续几十秒的多任务认知链。

还不能过度宣称：

- 这不是证明真实摄像头/麦克风开放世界已经完成。
- 这不是证明 AP 已经具备强自然语言理解。
- 当前视觉/听觉语义仍由受控状态项提供。
- C* 对齐代理仍是受控实验材料，不是真实长期经验召回的完全替代。

更严谨的说法是：

P1-L-17 初步证明了“多模态积木泛化 + 多任务注意打断/恢复 + teacher-off 草稿修订闭合 + 白箱证据链”的连续闭环。

## 下一步建议

下一步建议做 P1-L-18：把 P1-L-17 的长程多任务能力接入更真实的观测台/桌宠前置接口。

优先方向：

- 让展示页更适合给小白看，减少巨大 trace，增加时间轴、关键帧和因果解释图。
- 把 P1-L-17 的状态场/短期记忆/行动 trace 做成可播放 replay。
- 为后续桌宠软沙箱做准备：把视觉输入、听觉输入、文本框草稿、鼠标/键盘动作都先抽象成同一套可审计 action/sensor 接口。
