# APV2.1 P1-M-0 原型收敛与小学数学学习可行性

P1-L-20 后的原型短期收敛路线评估, 并回答小学数学学习能力是否适合当前 AP 设计。

## 核心回答

- 短期实验数量: 不含长期长跑和真实桌宠/软沙箱, 短期收敛还需要约 16-26 个节点。
- 时间估算: 按最近迭代节奏, 理想情况下数天可形成受控收敛版; 更稳妥估计是一到两周密集迭代。
- 小学数学判断: 逻辑上可行, 但不能直接跳到开放随机小学题稳定正确; 应从受控课程逐级验证。
- 下一步: P1-M-1 Skill Scaffold Protocol v2

## 哲学护栏
- all-SA: 数字、数量、行动、认知感受、奖惩反馈都应是一等状态场材料。
- soft bias: 教学、奖惩、驱动力和退火只能形成偏置, 不能成为开放世界固定脚本。
- teacher-off: 关闭教师后不得注入 action_bias/state_items/feedback, 答案不能作为行动参数。
- no hardcoded answers: 数学实验不能把题目到答案写成 if-else 或查表答案器。
- parameterized actions: 数数、写数字、回读、重算、替换都应保留行动参数和反馈 trace。

## 已经做到
- 多模态输入与重建: 文本、视觉、听觉都已有 SA 化入口; P1-J 已覆盖叠加重建、视焦点、焦点高分辨、短期视觉/听觉残响和中文内心音频雏形。 限制: 真实摄像头、麦克风、桌面输入还不是稳定主线; 音频长时可懂度仍不足。
- 状态池与预测能量: 双能量、认知压、C* 预算继承、预测疲劳、召回/注意疲劳已有测试; C* 能量语义已固定为预测强烈度而非次数。 限制: 状态池 query view、attention view、feeling projection、prediction trace 还需模块化审计。
- 记忆与持久化: MemoryStore 已有 posting/bigram/sequence/hash vector/ANN/numeric/relation/transition/online embedding 多路组合; PostgreSQL state_field_items 命名对齐已落地。 限制: 真 PG/pgvector 大规模长跑、ANN vs exact、贡献拆解和 miss 诊断还缺规模曲线。
- 注意、不注意与短期记忆: 熟悉稳定输入不抢注意、异常/运动/违和抢占、被打断后无参回想继续、无聊/充实、未完成思路都已有受控证据。 限制: 真实多模态环境下的长时不注意/抢占还没做; 注意资源调参还偏实验参数。
- 教育退火与 teacher-off: P1-L-1..20 已形成外部教育系统、积木泛化、草稿修订、teacher-off 保持、多任务打断、克制补证据和小白 replay 证据链。 限制: Skill Scaffold Protocol 仍需要 v2 化, 掌握度估计、退火曲线、反例教学和关闭后复测要统一。
- 行动器与草稿闭环: 文本行动器已有写、删、替换、回读、commit、提交后清空、同参疲劳; 行动节点和反馈作为 all-SA 进入 state_field。 限制: 真实 OS/鼠标/键盘行动器、外部发送、安全沙箱和复杂多步技能还未进入主线。

## 短期收敛清单
- P1-M-1 / Skill Scaffold Protocol v2 / now / 2-3 节点: 数学、视觉搜索、数数、桌宠技能都需要统一教育退火协议, 否则会变成每个技能一套特例。
- P1-M-2 / 认知感受通道工厂 / now / 2-3 节点: 证据缺口、数量把握、听觉清晰度、计算压力、步骤闭合感都应按统一规则变成可认知 SA。
- P1-M-3 / 状态池/注意力审计标准化 / now / 2-3 节点: 不大改核心也要先把 query view、attention view、feeling projection、prediction trace 统一暴露。
- P1-M-4 / MemoryStore 召回审计 / soon / 2-3 节点: 在真实百万级前, 先用小规模可控数据做 ANN vs exact、各索引贡献和 miss 诊断。
- P1-M-5 / 文本草稿与 sensor 收敛 / soon / 2-3 节点: 文本 sensor 仍有 PHASE1_MINIMAL 债务, 但它是数学题、桌宠回复和长文编辑的共同底座。
- P1-M-6 / 小学数学学习线 / now / 5-8 节点: 这是验证 AP 是否能通过积木教学形成算法化技能的好靶子, 但必须从最小课程开始。

## 暂缓项
- 小时/天级综合长跑: 需要在短期原型能力稳定后再跑, 否则失败原因会混杂在基础债务里。
- 真实桌宠/软沙箱控制: 需要先有教育协议 v2、草稿/数学/视觉搜索等受控技能证据, 再接入安全沙箱。
- 真 PG 百万级/千万级压力: 先做小规模 exact/ANN/贡献审计, 再扩大规模更稳。
- 长期情绪稳态代偿: 需要更长 episode 和自适应调参消费端, 不应和短期技能学习混测。

## 小学数学学习可行性
逻辑上可行, 但不能直接跳到开放随机小学题稳定正确; 应从受控课程逐级验证。

当前支撑:
- P1-L 已证明积木教学和 teacher-off 泛化雏形。
- 文本行动器已支持写入、回读、修订和 commit。
- 短期记忆和不确定补证据已经可用于多 tick 思考。
- 行动后果奖惩学习可以塑形哪些步骤在什么状态下更好。

当前不足:
- 通用计数行动和数量 grounding。
- 数量把握感、计算压力、步骤闭合感的标准化 feeling SA。
- 位值、进位、借位的可学习关系和可视化草稿。
- teacher-off 随机题审计, 确保答案不作为隐藏参数。

必要积木:
- 数字符号 <-> 数量对象 <-> 中文读音绑定。
- successor/predecessor 数字顺序关系。
- count_forward/count_backward 带参行动。
- write_digit/write_answer/reread/recompute/replace/commit 文本行动链。
- reward/punishment 对正确步骤和错误步骤的行动后果塑形。

## 数学课程路线
### Math-0 数字、数量、顺序积木
- 教学: 同时输入数字字符、可视化数量、中文读音、前后继关系; 教师只做演示和奖惩。
- teacher-off 验收: 随机给 0-9 的数量或数字, 要能写对应数字/读出数量/给出前后一个数。
- 风险: 如果没有数量 grounding, 后续加减会退化成文本模式匹配。

### Math-1 单位数无进位加减
- 教学: 用向后数/向前数行动演示 2+3、7-2 等, 让 count_step(action, params) 和草稿写入都进状态池。
- teacher-off 验收: 随机同类题, 答案不能作为参数; AP 需要多 tick 数数、回读、提交。
- 风险: 需要通用带参计数行动, 不能写成每题 if-else。

### Math-2 进位和借位
- 教学: 引入十格/珠子/位值草稿, 教会满十换一、借一当十。
- teacher-off 验收: 随机两位数加减中的小集合, 检查是否出现步骤闭合和重算。
- 风险: 工作记忆压力会明显上升, 需要计算压力/步骤闭合感。

### Math-3 随机同类题 teacher-off
- 教学: 教师只在训练阶段给反馈, 关闭后只给题目。
- teacher-off 验收: 多 seed 随机题, 统计 exact/near/wrong、重算次数、不确定时是否回看。
- 风险: 必须检测 teacher-off 无 action_bias/state_items/feedback。

### Math-4 错例、回读、重算、修正
- 教学: 演示手滑答案、漏位、进位忘记加, 教会发现违和后重算/替换。
- teacher-off 验收: 故意制造中间草稿错误, 看 AP 能否自己回读和修正。
- 风险: 不能靠外部 spellchecker/mathchecker 直接替换答案。

### Math-5 简单应用题
- 教学: 把中文题意转为数量关系: 合并、减少、比较。
- teacher-off 验收: 随机短句应用题, 先提取数量关系再计算。
- 风险: 语言理解会成为新瓶颈, 需要和文本/多模态课程分开评估。

## 推荐下一步

P1-M-1 Skill Scaffold Protocol v2: 它是数学、数数、视觉搜索和桌宠技能教学的共同底座; 先统一协议, 后续实验才不会硬编码化。

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `source_expectation_doc_exists`
- [x] `completed_evidence_covers_core_modules`
- [x] `backlog_has_priorities`
- [x] `math_curriculum_has_teacher_off_probes`
- [x] `math_verdict_is_bounded`
- [x] `teacher_off_boundary_preserved`
- [x] `no_hardcoded_answers_policy`
- [x] `estimate_answers_count_and_time`
- [x] `deferred_excludes_longrun_and_pet`
