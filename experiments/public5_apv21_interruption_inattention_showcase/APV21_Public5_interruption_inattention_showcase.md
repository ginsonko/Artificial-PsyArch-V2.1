# APV2.1 Public-5 打断、回想、不注意与提交闭合证据展板

这一页把 P1-L-12 和 P1-L-13 的证据整理成给朋友也能看懂的版本。核心问题是: AP 能不能像人一样写到一半被打断, 处理眼前事, 然后在没有老师提示的情况下想起刚才没写完, 回读、修错、最后只提交一次?

一句话给朋友: 它不是只输出一句答案, 而是能展示一个连续过程: 写到一半被打断, 处理眼前事, 想起没写完, 回读修错, 最后只提交一次。

最终 bot 内部提交: `黄色香蕉在右边`

## 最强指标
- P1-L-12 final_commit=黄色香蕉在右边 tick=[45]
- P1-L-13 final_commit=黄色香蕉在右边 tick=[54]
- P1-L-13 familiar_capture=[] interrupt=[6..33]
- P1-L-13 recall=[35..54] premature=[]

## 拟人细节证据

### 1. 写到一半被打断, 安静后能想回来
- 小白解释: AP 先写主线草稿, 随后被突发警示输入拉走注意力。突发事件过去后, 它没有靠隐藏任务队列强制继续, 而是通过短期记忆里的未完成痕迹无参回想, 回到原来的草稿。
- 哲学含义: 未完成想法是会衰减、会疲劳、会被状态场竞争影响的软偏置, 不是外部调度器。
- 证据: P1-L-12 打断注意 tick [3..25]; 回想 tick [26..45]; 恢复写作 tick [38, 41, 42, 43]。
- 来源: P1-L-12

### 2. 熟悉背景看得到, 但不抢注意
- 小白解释: P1-L-13 在主线任务旁边加入熟悉背景输入。背景仍然进入状态场, 但因为认知压接近零, 没有把注意力抢走; 突发警示出现时, 注意力才明显转向眼前事件。
- 哲学含义: 这符合不注意图景: 不是屏蔽外界输入, 而是让熟悉、可预期、低压输入在竞争里自然变弱。
- 证据: 熟悉背景 tick [3, 4, 5, 34]; 背景抢注意 tick []; 突发注意 tick [6..33]。
- 来源: P1-L-13

### 3. teacher-off 阶段没有老师扶着走
- 小白解释: 最终长 episode 中, 教师不再给行动参数、状态提示或反馈。AP 仍然完成回想、回读、局部修订和最终提交。
- 哲学含义: 教育系统只负责前期塑形和审计, 关闭后不能变成替 AP 写答案的外置模块。
- 证据: P1-L-12 action_bias=0, state_items=0, feedback=0; P1-L-13 action_bias=0, state_items=0, feedback=0; 两者最终提交均为 `黄色香蕉在右边`。
- 来源: P1-L-12 / P1-L-13

### 4. 出现手滑后, 通过回读和局部替换修正
- 小白解释: 实验里故意让一次文本插入行动发生参数噪声, 类似人写字时手滑。AP 回读当前文本框后, 让现实文本和预测文本之间的冲突进入状态场, 再触发局部替换。
- 哲学含义: 修错不是按目标答案硬替换, 而是让查看文本、违和感、虚实冲突、行动后果学习共同参与召回。
- 证据: P1-L-13 操作顺序包含 reread/replace; slip 记录 [{'schema_id': 'p1l10_motor_slip/v1', 'plan_index': 3, 'expected_token': '蕉', 'actual_token': '球'}]; reread_before_repair=True。
- 来源: P1-L-13

### 5. 提交后文本框清空, 已发送内容进短期记忆
- 小白解释: 同一草稿不能每个 tick 重复提交。现在 commit 的行动后果会把可见输入框清空, 同时把已发送文本作为 sent memory 进入短期记忆。
- 哲学含义: 这不是硬 veto 提交行动, 而是行动后果改变了外界可见状态; 后续 tick 面对的是空文本框。
- 证据: P1-L-12 commit tick [45], visible_text_after=``; P1-L-13 commit tick [54], clear_after_commit=True。
- 来源: Text action / P1-L-12 / P1-L-13

### 6. 审计阻止“先错发再重写”的假通过
- 小白解释: 如果 AP 先提交半截草稿, 清空后又重写正确答案, 现在会被判失败。通过条件要求只有最终闭合时提交一次。
- 哲学含义: 这保证展示的不是工程漏洞, 而是连续认知、回想、修订、闭合这条链真正成立。
- 证据: P1-L-12 premature_commit_ticks=[]; P1-L-13 premature_commit_ticks=[]。
- 来源: P1-L-12 / P1-L-13 audit

## 实验流程
- 输入: 主线任务是看图/听短语后写一句描述: 黄色香蕉在右边。 trace: `视觉对象、音频短语、草稿文本、行动反馈都作为状态场材料进入 AP。`
- 熟悉背景: 背景出现但很熟悉, 所以日常稳定情绪下不该抢注意。 trace: `P1-L-13 familiar_background_ticks=[3, 4, 5, 34], capture=[]`
- 突发打断: 突发警示制造高认知压, 让注意力从草稿切到眼前事件。 trace: `P1-L-12 interrupt=[3..25]; P1-L-13 interrupt=[6..33]`
- 无参回想: 事件安静后, AP 通过短期记忆中未完成痕迹回想刚刚没写完的内容。 trace: `P1-L-13 recall=[35..54], main_recall=[35..54]`
- 回读修订: 看到自己写过的文本后, 如果现实文本和预测场不一致, 更容易触发局部替换。 trace: `operation_order=['insert', 'insert', 'insert', 'insert', 'reread', 'replace', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'insert', 'insert', 'insert', 'reread', 'commit']`
- 闭合提交: 只有在草稿读起来足够闭合时提交; 提交后文本框清空, 已发送内容进入短期记忆。 trace: `commit=[{'local_tick': 54, 'phase': 'resume_write', 'token': '黄色香蕉在右边', 'visible_text_before': '黄色香蕉在右边', 'visible_text_after': '', 'clear_after_commit': True, 'notes': ['direct_text_commit_action', 'commit_is_internal_buffer_trace_only', 'commit_clears_visible_text_buffer']}]`

## 和 Transformer / LLM 的区别
- 时间形态: Transformer/LLM: 通常是一次 prompt 到一次 response, 连续性多由外部 agent 框架维护。 APV2.1: AP 以 tick 运行, 每个 tick 都能保留状态、行动反馈、短期记忆和注意变化。
- 行动后果: Transformer/LLM: 工具调用结果通常作为下一轮文本上下文出现。 APV2.1: 行动后果直接改变可见状态并回到状态场, 例如 commit 后文本框清空。
- 不注意: Transformer/LLM: 主要依赖提示词里写明哪些信息重要。 APV2.1: 熟悉输入、惊、违和、短期疲劳、未完成痕迹都能作为状态竞争的一部分。
- 审计方式: Transformer/LLM: 通常只能看输入输出和少量日志。 APV2.1: 可以导出 tick、状态场、行动候选、文本事件、commit 事件和 premature audit。
- 关系: Transformer/LLM: 非常适合做语言教师、审计员、解释器。 APV2.1: 适合做持续认知和行动反馈底座; LLM 可以辅助教学, 但不应替 AP 主链代写。

## 能证明什么
- 当前原型已经能在受控场景中展示: 写作主线被打断后, 在 teacher-off 阶段通过短期记忆回想继续。
- 熟悉背景输入不是被屏蔽, 而是进入状态场后因为低认知压没有抢注意; 大违和/惊输入会赢得注意竞争。
- 回读、手滑、局部修订、提交清空这些行动后果能够形成可审计的连续闭环。
- 提交清空语义更接近真实文本框: 已发送内容进入短期记忆, 不再躺在输入框里导致重复发送。
- P1-L-12/13 的最终阶段没有教师 action_bias/state_items/feedback, 说明展示不是老师实时代写。

## 还不能证明什么
- 这还不是开放世界桌宠或真实微信/桌面控制能力, 当前仍是受控实验。
- commit 是内部草稿闭合 trace, 不是现实网络发送。
- 当前修订机会仍有受控 C* 代理成分, 后续需要更长、更开放的数据来验证泛化稳定性。
- 这不能宣称 AP 已经超过 Transformer; 更严谨的说法是两条路线不同, AP 强在持续状态/行动/反馈白箱闭环。
- 这也不能证明所有错法都会自动修好; 后续还要测多未完成任务、多次打断和更长 teacher-off 保持。

## 下一步
- P1-L-14: 更长多任务交错与多个未完成想法: P1-L-13 证明一次主线被打断后能恢复; 下一步应测多个主线、多次突发、多次熟悉背景, 看 AP 是否能在更真实的几十秒流程中稳定切换。 验收目标: teacher-off 下没有隐藏队列, 能按状态场和短期记忆软偏置恢复合适主线, 仍只在真正闭合时提交。
- P1-L-15: 多种错法的开放草稿修订长测: 当前主要证明了局部替换型手滑。还应覆盖少字、多字、顺序错、语义近似但不够好、多处冲突。 验收目标: 修订行为来自回读后的虚实冲突/违和感/行动后果召回, 而不是每种错法各写一个 if-else。
- P1-M-0: 桌宠软沙箱前置设计: 等受控实验更稳后, 可以规划截图视觉、麦克风/扬声器听觉、键鼠软沙箱和 LLM 教师接入。 验收目标: 先定义安全边界和观测接口, 不急着让 AP 控制真实应用。

## 源证据入口
- p1l12_html: `../p1l12_interruption_recall_teacher_off/APV21_P1L12_interruption_recall_teacher_off.html`
- p1l12_markdown: `../p1l12_interruption_recall_teacher_off/APV21_P1L12_interruption_recall_teacher_off.md`
- p1l12_summary_png: `../p1l12_interruption_recall_teacher_off/APV21_P1L12_summary.png`
- p1l13_html: `../p1l13_multitask_inattention_stability/APV21_p1l13_multitask_inattention_stability.html`
- p1l13_markdown: `../p1l13_multitask_inattention_stability/APV21_p1l13_multitask_inattention_stability.md`
- p1l13_summary_png: `../p1l13_multitask_inattention_stability/APV21_P1L13_summary.png`

## Public-5 自检
- [x] `source_p1l12_passed`
- [x] `source_p1l13_passed`
- [x] `all_sources_read_only`
- [x] `p1l12_teacher_off_no_teacher_signal`
- [x] `p1l13_teacher_off_no_teacher_signal`
- [x] `p1l13_familiar_background_does_not_capture_attention`
- [x] `p1l13_interrupt_then_recall`
- [x] `p1l12_no_premature_commit`
- [x] `p1l13_no_premature_commit`
- [x] `p1l12_commit_clears_textbox`
- [x] `p1l13_commit_clears_textbox`
- [x] `has_beginner_flow`
- [x] `has_claim_cards`
- [x] `has_transformer_comparison`
- [x] `has_next_steps`

cognition_feedback = none
