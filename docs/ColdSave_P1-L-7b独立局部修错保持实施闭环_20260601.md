# P1-L-7b 独立局部修错保持实施闭环

日期: 2026-06-01

## 1. 当前目标

P1-L-7 已证明 APV2.1 可以在教师强辅助、弱辅助、只奖惩、教师关闭后保持“写完回读再提交”的草稿节奏，但也诚实暴露了一个短板:

- 关闭教师后，如果再次发生局部手滑，AP 还不能稳定自己修错。

P1-L-7b 的短期目标就是补这个短板，但不能把 AP 做成外置纠错器。目标应表述为:

> AP 在教学退火后，面对新的局部虚实冲突，可以先回读文本框，再基于状态池中的真实草稿、虚拟预测、违和/惊/把握感/正确感、行动后果记忆和带参行动记忆，自发选择局部替换，并在教师关闭后完成新错例修复。

## 2. 哲学边界

### 2.1 不能做的事

- 不能在 AP core 里写错字表、拼写检查器、外置 grammar checker。
- 不能把 `target_text` 当作 AP 内部目标答案。
- 不能用教师直接改文本，教师只能注入普通状态项、软行动偏置、带参行动提示、奖惩反馈。
- 不能写成 `if token == 换 then replace 欢` 这种内容规则。
- 不能把“高虚能量”单独当作绝对修正命令。

### 2.2 应该做的事

- 所有 SA 仍是一等公民: 文本输入、草稿行动、认知感受、反馈、教育提示、行动节点都可进入状态池。
- C* 虚能量仍表示预测强烈度/把握/期待压力，不是出现次数。
- 修改行为必须依赖整体认知场:
  - 最近确实回读/查看了文本框；
  - 当前草稿存在实能量文本；
  - C*/历史预测中存在更强的候选文本；
  - 实际草稿与预测候选形成局部冲突；
  - 违和、惊、低把握、正确感下降等感受进入状态池；
  - 替换行动曾经在类似认知过程中带来更高奖励/正确感或更低压力；
  - 带参替换行动记录过 span/from_token/new_text/conflict_index 等参数样式。

因此，正确机制不是:

> 高虚能量 -> 直接替换实能量。

而是:

> 回读中的草稿场 + 虚实冲突 + 认知感受 + 行动后果评估 + 参数化行动记忆 -> text_replace 进入行动竞争并胜出。

### 2.3 开放世界目标的处理

开放世界没有标准答案，所以实验中的 `target_text` 只能属于外部教师与验收脚本。AP core 只能比较行动后果:

- 当前文本直接提交后会怎样；
- 先局部替换成当前认知场中更强的候选，再提交会怎样。

受控实验里教师可以根据 `target_text` 给奖惩，但这相当于人类教师批改作业，不等于 AP 内部拥有答案模块。

## 3. 现状审查

当前代码已经有几个必要基础:

- `TextActionActuator` 支持 `text_insert/text_reread/text_replace/text_commit`。
- `ActionOutcomeMemory` 会从奖惩/正确感中学习某个行动整体是否值得做。
- `ActionParameterMemory` 已从视觉 gaze 扩展到 `action::text_replace`，可记录 span、from_token、new_text、expected_token、conflict_index。
- `ActionConsequencePlanner` 已能根据草稿 mismatch 产生 `text_reread` 与 `text_replace` 候选，并在候选中查询参数化替换记忆。
- `SkillScaffoldController` 位于 `education/`，不是 AP core，可作为外部教师。

当前需要补齐的关键通路:

- runtime 反馈回流时，视觉/听觉参数事件已经传入 `planner.record_feedback()`；
- 文本替换事件已经被 `TextActionActuator.parameter_events()` 暴露，但 runtime 和旧 P1-L-7 实验还没有稳定把它传入 `record_feedback()`；
- P1-L-7 旧实验保留“教师关闭后手滑仍失败”的诚实证据，P1-L-7b 应单独证明补齐后的退火保持能力。

## 4. P1-L-7b 实验设计

实验应使用同一个训练后的 planner，分阶段推进:

1. `baseline_no_teacher_slip`
   - 新 planner，无教师，发生手滑。
   - 预期: 不稳定修错，用来证明不是基础规则天然会修。

2. `strong_scaffold_revision`
   - 教师强辅助，给 `text_reread`、`text_replace(span,new_text)` 软偏置。
   - 教师不直接改文本，只让 AP 的行动器执行。
   - 替换成功后给奖励/正确感，错误提交给惩罚。

3. `weak_scaffold_revision`
   - 教师强度降低。
   - 继续发生不同内容的局部手滑。
   - 预期: AP 仍能通过回读与替换完成修正，且教师 action_bias 总量下降。

4. `feedback_only_revision`
   - 教师不给 action_bias 和参数，只在行动后给奖惩。
   - 预期: AP 仍能在训练中完成部分修正，行动后果和参数记忆继续增强。

5. `teacher_off_new_slip`
   - 教师完全关闭，`action_bias_count=0`，`teacher_feedback_count=0`。
   - 换一个未训练过的新短句和新手滑。
   - 预期: AP 先回读，再局部替换，最后提交正确内部草稿。

6. `teacher_off_no_reread_guard`
   - 人为提供高候选/高虚能量，但没有近期回读。
   - 预期: 不应直接替换，证明不是“高虚能量硬替换”。

7. `teacher_off_coherent_novel_guard`
   - 新文本本身无局部冲突。
   - 预期: 不应乱改，证明修错不是盲目修改冲动。

## 5. 验收标准

P1-L-7b 至少要满足:

- baseline 暴露未训练缺口。
- 强辅助阶段发生真实 `replace` 事件，且事件来自 AP text actuator。
- 强辅助/弱辅助替换事件进入 `ActionParameterMemory`。
- feedback-only 阶段 `teacher_action_bias_count == 0`，但仍有外部奖惩反馈。
- teacher-off 阶段 `teacher_action_bias_count == 0` 且 `teacher_feedback_count == 0`。
- teacher-off 新错例发生 `reread -> replace -> commit`，而不是一步硬改。
- teacher-off 的候选或 drive_state 能看到参数化替换记忆或行动后果记忆参与。
- no-reread guard 不替换。
- coherent-novel guard 不乱改。
- 报告明确说明这是受控草稿技能，不是开放世界完整语言能力，也不是 Transformer 竞争结论。

## 6. 落地顺序

1. 补 runtime 和实验中的 `text_replace` 参数事件反馈链。
2. 新增 P1-L-7b 实验脚本、runner、测试。
3. 生成 JSON/HTML/Markdown/PNG 报告，展示逐 tick trace。
4. 跑编译、P1-L-7b 测试、P1-L-7 回归、P1-J-8 参数化行动学习回归、文本链回归。
5. 最终报告中分清:
   - 已证明: 教师退火后局部修错可保持的受控证据；
   - 还未证明: 开放世界强语言、真实桌面发送、完全无教师长期泛化。

