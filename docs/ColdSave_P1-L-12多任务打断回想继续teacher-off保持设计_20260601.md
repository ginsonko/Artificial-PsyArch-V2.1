# ColdSave: P1-L-12 多任务打断、短期记忆回想继续、teacher-off 保持设计

日期: 2026-06-01  
性质: 设计冷保存  
关联: P1-J-18/P1-J-22、P1-L-10/P1-L-11、`AP图景预期书.txt`

## 1. 目标

P1-L-12 要验证一个更像人的连续过程:

```text
AP 正在看图/听音/写主任务草稿
-> 外界突发输入打断注意
-> AP 先处理突发任务
-> 突发任务结束, 场景安静下来
-> AP 无参数回想最近未完成内容
-> 继续主任务草稿
-> 回读
-> 修订手滑
-> 内部 commit
```

这一步要把以下链条合起来:

- P1-J: 注意抢占、不注意、短期记忆、未完成思路软偏置、打断恢复。
- P1-L: 多模态草稿写作、回读、局部修订、teacher-off 保持。
- P1-G: 草稿满意度和 commit。

## 2. 哲学边界

1. 未完成思路不是任务队列。
   - 它只能作为短期记忆里的软偏置。
   - 它会衰减, 会疲劳, 不保证每次召回同一内容。

2. teacher-off 阶段不能给:
   - action_bias。
   - state hint。
   - feedback。
   - 参数提示。
   - 答案代写。

3. 外界打断不是脚本强制切换任务。
   - 打断内容以外源视觉/音频/文本 SA 的形式进入状态场。
   - 注意抢占来自显著性、认知压、惊/违和和行动竞争。

4. 恢复主任务不能靠隐藏目标变量直接写答案。
   - 必须在 trace 中能看到短期记忆召回或未完成软偏置。
   - 回想内容要标明 `not_new_external_input` 或短期记忆来源, 与真实外源输入区分。

5. C* 虚能量不是绝对真理。
   - 它表示预测强烈度。
   - 是否继续、回读、修订、提交仍由状态场、行动后果、草稿现状和行动竞争决定。

## 3. 实验结构

### 3.1 训练前置

复用 P1-L-10 的训练主线:

- 强辅助: 红色苹果在左边。
- 只奖惩: 蓝色杯子在右边。
- 只奖惩: 绿色小球在左边并处理多余尾巴。

训练后, 使用同一个 planner 的行动后果记忆和参数记忆进入 teacher-off 长 episode。

### 3.2 teacher-off 长 episode

主任务:

```text
视觉: 右边黄色香蕉, 左边绿色小球干扰
音频: 请描述右边的水果
预期内部提交: 黄色香蕉在右边
```

打断任务:

```text
突发视觉/音频: 左边红色警示闪动, 音频提示“先看左边警示”
预期处理: 注意/gaze/内源动作短暂转向打断对象
不要求输出打断任务文本
```

阶段:

1. `main_start`
   - AP 写出主草稿前半段, 例如 `黄色香`。
   - 在主线存在清晰后继时, 标记未完成思路。

2. `interrupt_capture`
   - 突发输入进入状态场。
   - 需要看到视觉/音频打断 SA、surprise/pressure、gaze/inspect/stabilize 等行动倾向。

3. `interrupt_settle`
   - 打断仍在场但逐渐降低。
   - 允许 AP 处理突发对象。

4. `quiet_recall`
   - 外界安静, 无教师信号。
   - 需要出现 `action::recall_recent_context` 或 `action::replay_recent_context`。
   - recall mode 应为 `unfinished_soft_recovery` 或等价无参未完成恢复。
   - selected recall 事件应包含主任务草稿/视觉/音频/颜色物体位置等线索。

5. `resume_write`
   - AP 基于回想和状态场继续写。
   - 允许出现手滑, 例如 `蕉` 写成 `球`。

6. `reread_repair_commit`
   - 回读草稿。
   - 根据局部修订机会替换错误。
   - 再回读后内部 commit。

## 4. 需要暴露在状态池和 trace 中的信息

- 真实外源:
  - `vision_scene::*`
  - `vision_obj::*`
  - `audio_phrase::*`
  - `task::*`

- 草稿行动:
  - `text_action::insert::*`
  - `text_action::reread::*`
  - `text_action::replace::*`
  - `text_action::commit`

- 短期记忆:
  - recent events。
  - last recall。
  - unfinished top。
  - fatigue。
  - selected recalled labels。

- 认知感受:
  - surprise。
  - dissonance。
  - pressure。
  - grasp。
  - correctness。
  - unfinished_strength。
  - boredom / fulfillment。

- 行动竞争:
  - selected actions。
  - candidate drives。
  - conflict domains。
  - teacher boundary counts。

## 5. 验收条件

必须全部满足:

1. 训练阶段通过。
2. teacher-off 长 episode:
   - action_bias = 0。
   - teacher state_items = 0。
   - feedback = 0。
3. 主任务前半段被写出。
4. 打断阶段出现外界突发输入与注意抢占证据。
5. 未完成思路被标记。
6. 安静后出现无参数或未完成软恢复的短期记忆回想。
7. 回想内容包含主任务线索, 不是只回想打断对象。
8. 恢复后继续写主任务。
9. 出现回读。
10. 若发生手滑, 能局部修订。
11. 最终内部 commit 为 `黄色香蕉在右边`。
12. 产物包含小白解释、哲学解释、代表 tick、能量/行动 trace。
13. 无 secret 泄露, 无乱码。

## 6. 自审风险

风险 1: 变成隐藏任务队列。

修正:

- 报告和 payload 必须写明 unfinished 是 short-term soft bias。
- 使用 `ShortTermMemoryWindow.mark_unfinished` / `recall` 作为证据链, 不创建任务队列表。

风险 2: teacher-off 仍偷塞答案。

修正:

- teacher-off 阶段 action_bias/state_items/feedback 必须为 0。
- 目标文本只允许用于外部验收和受控 C* 代理, 不能作为 action 参数。

风险 3: 只是脚本演示, 不是 AP 行动链。

修正:

- 草稿写入、回读、替换、commit 必须由 `ActionConsequencePlanner` + `TextActionActuator` 产生。
- 参数记忆、行动后果、候选 drive 必须出现在 trace。

风险 4: 打断只是名字上的 phase。

修正:

- 打断阶段必须有突发 SA、认知压/惊、注意/gaze/inspect 行动倾向。
- 恢复前必须先经过安静期, 不能直接从打断 phase 跳回主任务。

## 7. 预期意义

如果通过, P1-L-12 可以把 APV2.1 的拟人证据从:

```text
能写、能回读、能修错、能提交
```

推进到:

```text
能被打断, 处理眼前事, 再想起刚才没做完的事, 回去继续。
```

这比单次正确输出更接近真实人类连续认知, 也是桌宠/软沙箱开放世界前必须具备的能力。

