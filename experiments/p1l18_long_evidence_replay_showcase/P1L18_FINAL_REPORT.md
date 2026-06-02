# APV2.1 P1-L-18 长程证据 replay 小白展示页

把 P1-L-17 的 33 秒长程 teacher-off 过程做成可播放证据页。它展示 AP 如何在未见多模态组合、熟悉背景、突发打断、短期回想、手滑修复和草稿提交之间连续切换。

## 核心结果

- 通过: True
- cognition_feedback: `none`
- episode: 330 tick / 约 33.0 秒
- teacher-off counts: `{'action_bias': 0, 'state_items': 0, 'feedback': 0}`
- 最终内部提交: `{'C': '绿色苹果在右边', 'B': '红色香蕉在右边', 'A': '黄色苹果在左边'}`

## 最强证据

- teacher-off counts=0/0/0
- final commits={'C': '绿色苹果在右边', 'B': '红色香蕉在右边', 'A': '黄色苹果在左边'}
- interrupt ticks={'A': [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35], 'B': [50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79], 'C': [93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127]}
- recall ticks={'A': [172, 173], 'B': [155, 156, 157, 158], 'C': [128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149]}
- slip and repair={'A': [{'schema_id': 'p1l10_motor_slip/v1', 'plan_index': 3, 'expected_token': '果', 'actual_token': '蕉'}], 'B': [], 'C': []} / ops={'A': ['insert', 'insert', 'insert', 'insert', 'reread', 'replace', 'insert', 'insert', 'insert', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'commit'], 'B': ['insert', 'insert', 'insert', 'insert', 'insert', 'insert', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'insert', 'reread', 'commit'], 'C': ['insert', 'insert', 'insert', 'insert', 'insert', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'insert', 'insert', 'reread', 'commit']}

## 小白解释

### 1. 它不是只输出一句答案
- 解释: P1-L-17 保留了 330 tick 的连续过程: 写、手滑、回读、修订、被打断、回想、恢复和提交。
- 证据: episode=330 ticks, final={'C': '绿色苹果在右边', 'B': '红色香蕉在右边', 'A': '黄色苹果在左边'}

### 2. 最终组合没有在课程里直接教过
- 解释: 训练教的是颜色、物体、位置、语序、回读和修订等积木; 最终 A/B/C 是 withheld 组合。
- 证据: training=['红色苹果在左边', '蓝色杯子在右边', '绿色小球在左边', '黄色香蕉']; withheld={'A': '黄色苹果在左边', 'B': '红色香蕉在右边', 'C': '绿色苹果在右边'}

### 3. teacher-off 没有老师实时扶着
- 解释: 长场景里教师不再给动作参数、状态提示或反馈, AP 只能靠已形成的状态场和行动后果经验。
- 证据: action_bias=0, state_items=0, feedback=0

### 4. 熟悉背景不抢注意, 突发输入会抢注意
- 解释: 这更接近日常人类注意: 稳定背景看得见但不一定注意, 大违和或惊会把注意拉过去。
- 证据: familiar_capture=[]; interrupt={'A': [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35], 'B': [50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79], 'C': [93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127]}

### 5. 被打断后能靠短期记忆继续
- 解释: 未完成痕迹是短期记忆软偏置, 安静后更容易被无参数回想召回, 不是外部任务队列强制调度。
- 证据: unfinished=['A', 'B', 'C']; recall={'A': [172, 173], 'B': [155, 156, 157, 158], 'C': [128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149]}

### 6. 手滑后通过回读和局部替换修复
- 解释: A 任务里预期写“果”却写成“蕉”, 随后回读文本框, 由虚实冲突触发局部替换。
- 证据: slip={'A': [{'schema_id': 'p1l10_motor_slip/v1', 'plan_index': 3, 'expected_token': '果', 'actual_token': '蕉'}], 'B': [], 'C': []}; ops={'A': ['insert', 'insert', 'insert', 'insert', 'reread', 'replace', 'insert', 'insert', 'insert', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'commit'], 'B': ['insert', 'insert', 'insert', 'insert', 'insert', 'insert', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'insert', 'reread', 'commit'], 'C': ['insert', 'insert', 'insert', 'insert', 'insert', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'insert', 'insert', 'reread', 'commit']}

### 7. commit 后文本框清空, 不重复提交
- 解释: 提交是内部草稿闭合 trace, 行动后果会清空可见文本框, 已发送内容进入记忆材料。
- 证据: commit={'A': [173], 'B': [158], 'C': [149]}; single_commit=True

## 时间轴
- tick 0-8 / A 开始: 黄色苹果在左边: AP 从多模态状态场里组合颜色、物体和位置, 开始写 A 草稿。 trace: `tick 3 出现手滑, tick 4 回读, tick 5 替换修复。`
- tick 9-35 / A 被突发输入打断: 突发外界输入提高惊和认知压, 眼前事件抢占注意; A 被写入短期未完成痕迹。 trace: `A interrupt ticks=[9, 10, 11]...`
- tick 44-127 / B 与 C 先后开始又被打断: 系统没有被固定任务队列牵着走, 新外界任务仍然可以进入状态场并竞争。 trace: `B/C interrupt ticks={'A': [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35], 'B': [50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79], 'C': [93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127]}`
- tick 128-173 / 安静后无参数回想: 没有老师提示时, 短期记忆中的显著未完成痕迹把回想偏向 C、B、A, 依次恢复并闭合。 trace: `recall={'A': [172, 173], 'B': [155, 156, 157, 158], 'C': [128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149]}, commit={'A': [173], 'B': [158], 'C': [149]}`
- tick 174-329 / 闭合后不重复发送: commit 后文本框被清空, 未完成痕迹被软化; 后续 tick 不再把同一草稿反复提交。 trace: `premature=[], final_visible_empty={'A': '', 'B': '', 'C': ''}`

## 关键帧
- tick 0 (0.0s), task_A_start, ['write']: A:黄。它按当前多模态状态场和后继预测继续写入 `黄`。
- tick 3 (0.3s), task_A_start, ['slip', 'write']: A:黄色苹蕉。这里发生一次像手滑的参数噪声: 内部预期更偏向 `果`, 实际写成了 `蕉`。
- tick 4 (0.4s), task_A_start, ['reread']: A:黄色苹蕉。它停下来回看自己写过的文本, 让草稿现状重新以外源输入的形式进入状态池。
- tick 5 (0.5s), familiar_before_A_interrupt, ['slip_repair', 'familiar_no_capture']: A:黄色苹果。它刚刚回读过草稿, 现在把现实中不顺的 `蕉` 局部替换成预测场更支持的 `果`。
- tick 9 (0.9s), interrupt_A, ['reread', 'interrupt']: A:黄色苹果在左边。突发视觉/听觉输入制造高认知压和惊, 视线与注意转向眼前事件, 文本续写和提交被软压制。
- tick 44 (4.4s), task_B_start, ['write']: A:黄色苹果在左边 / B:红。它按当前多模态状态场和后继预测继续写入 `红`。
- tick 50 (5.0s), interrupt_B, ['reread', 'interrupt']: A:黄色苹果在左边 / B:红色香蕉在右。突发视觉/听觉输入制造高认知压和惊, 视线与注意转向眼前事件, 文本续写和提交被软压制。
- tick 88 (8.8s), task_C_start, ['write']: A:黄色苹果在左边 / B:红色香蕉在右 / C:绿。它按当前多模态状态场和后继预测继续写入 `绿`。
- tick 93 (9.3s), interrupt_C, ['reread', 'interrupt']: A:黄色苹果在左边 / B:红色香蕉在右 / C:绿色苹果在。突发视觉/听觉输入制造高认知压和惊, 视线与注意转向眼前事件, 文本续写和提交被软压制。
- tick 128 (12.8s), quiet_recall_first, ['recall', 'boredom_after_closure']: A:黄色苹果在左边 / B:红色香蕉在右 / C:绿色苹果在。外界安静后, 无参数短期回想被触发, 近期未完成痕迹让状态场更偏向任务 C。
- tick 149 (14.9s), resume_recalled_first, ['commit', 'recall']: A:黄色苹果在左边 / B:红色香蕉在右。外界安静后, 无参数短期回想被触发, 近期未完成痕迹让状态场更偏向任务 C。
- tick 155 (15.5s), resume_recalled_first, ['reread', 'recall']: A:黄色苹果在左边 / B:红色香蕉在右。外界安静后, 无参数短期回想被触发, 近期未完成痕迹让状态场更偏向任务 B。
- tick 158 (15.8s), resume_recalled_first, ['commit', 'recall']: A:黄色苹果在左边。外界安静后, 无参数短期回想被触发, 近期未完成痕迹让状态场更偏向任务 B。
- tick 172 (17.2s), resume_recalled_first, ['reread', 'recall']: A:黄色苹果在左边。外界安静后, 无参数短期回想被触发, 近期未完成痕迹让状态场更偏向任务 A。
- tick 173 (17.3s), resume_recalled_first, ['commit', 'recall']: 空文本框。外界安静后, 无参数短期回想被触发, 近期未完成痕迹让状态场更偏向任务 A。
- tick 196 (19.6s), familiar_between_recoveries, ['familiar_no_capture']: 空文本框。熟悉背景也进入了状态场, 但认知压很低, 所以没有把注意力从当前草稿上硬拉走。
- tick 270 (27.0s), quiet_recall_third, ['boredom_after_closure']: 空文本框。任务闭合后, 未完成压力降低; 如果没有明显后继, 会出现低强度的自我回看/无聊式探索。
- tick 329 (32.9s), resume_recalled_third, ['ordinary_tick']: 空文本框。这一 tick 属于 `resume_recalled_third` 的连续流动, 没有被展示层改写。

## 哲学边界
- display_boundary: P1-L-18 是只读 replay, 不回写 AP runtime、状态池、记忆或行动器。
- all_sa_first_class: 页面展示视觉、听觉、文本、行动、反馈、认知感受和短期记忆这些一等 SA 的共同竞争痕迹。
- learned_bias_not_rule: 训练和短期记忆只形成软偏置; 最终动作仍来自每 tick 的驱动力竞争。
- unfinished_not_queue: 未完成痕迹是会衰减、会疲劳、会被状态场竞争影响的短期记忆材料, 不是隐藏任务队列。
- cstar_not_command: C* 预测强度用于解释虚实冲突和后继倾向, 不是标准答案执行器。

## 诚实边界
- 这是受控长程实验 replay, 不是开放世界桌宠或真实电脑控制证明。
- commit 是内部草稿闭合 trace, 不是现实网络发送。
- 页面只读 P1-L-17 结果; 它不会让 AP 变聪明, 只让人更容易看懂证据。
- C* 对齐代理仍是受控实验材料, 不能等同于开放世界无目标的全部语言理解。
- 当前证明的是拟人持续认知闭环雏形: 多模态状态场、注意抢占/不注意、短期回想、回读修订和 teacher-off 闭合。

## 验收条件
- [x] `design_cold_save_exists`
- [x] `source_p1l17_passed`
- [x] `display_is_read_only`
- [x] `no_cognition_feedback`
- [x] `teacher_off_no_action_bias`
- [x] `teacher_off_no_state_items`
- [x] `teacher_off_no_feedback`
- [x] `replay_has_long_window`
- [x] `keyframes_are_sufficient`
- [x] `keyframes_cover_slip_repair`
- [x] `keyframes_cover_familiar_no_capture`
- [x] `keyframes_cover_interrupt`
- [x] `keyframes_cover_recall`
- [x] `keyframes_cover_commit`
- [x] `final_commits_match_source`
- [x] `single_commit_per_task`
- [x] `commit_clears_visible_text`
