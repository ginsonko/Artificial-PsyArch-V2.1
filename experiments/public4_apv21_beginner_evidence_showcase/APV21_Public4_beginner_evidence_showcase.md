# APV2.1 给小白看的拟人证据总展板

APV2.1 是一个会持续看、想、试、改、记的白箱认知原型。这组实验不是在证明它已经无所不能, 而是在证明一种不同于普通聊天模型的路线: 状态场、经验召回、行动反馈、教育退火和可审计过程。

一句话给朋友: 它不是另一个聊天模型, 更像一个能被教学、能回读修错、能把状态场和行动过程摊开给你看的认知原型。

## 它究竟做了什么

### 1. 先学积木, 再组合没见过的答案
- 小白解释: AP 先被教颜色、物体、位置、语序和写作节奏, 然后在没直接教完整答案的情况下组合出新句子。
- 证据: Public-3 汇总: 第一个未见组合 `黄色苹果`, 多 seed 稳定 `117 trial / 1.0 一致率`。
- 价值: 受控泛化雏形
- 来源: Public-3 / P1-L-2..6

### 2. 老师逐渐放手, 关闭后仍能保留技能
- 小白解释: 强辅助、弱辅助、只奖惩之后, teacher-off 阶段不再给行动提示。AP 仍能靠已学状态场和行动后果完成局部修错。
- 证据: P1-L-7b teacher-off 提交 `我喜欢复盘`, action_bias=0, feedback=0。
- 价值: 教育退火证据
- 来源: P1-L-7b

### 3. 只奖惩, 不给参数提示, 也能塑形行动
- 小白解释: 老师不告诉它替换哪里、删哪里, 只在行动后说结果变好还是变差。这样更接近人类教学里的鼓励和纠正。
- 证据: P1-L-9 teacher-off 提交 `我喜欢安静复盘`, 教师 action_bias/state_items/feedback 均为 0/0/0。
- 价值: 行动后果学习
- 来源: P1-L-9

### 4. 看图听话后写草稿, 手滑后回读修正
- 小白解释: 它看到右边黄色香蕉、听到中文提示, 写草稿时故意手滑, 随后回读发现虚实冲突, 局部替换后再提交。
- 证据: P1-L-10 teacher-off 内部提交 `黄色香蕉在右边`, 操作顺序 ['insert', 'insert', 'insert', 'insert', 'reread', 'replace', 'insert', 'insert', 'insert', 'reread', 'commit']。
- 价值: 拟人草稿闭环
- 来源: P1-L-10

### 5. 连续 10 秒级过程可以逐 tick 审计
- 小白解释: 不是只看最终答案。P1-L-11 把 106 个 tick 做成播放器, 能看到状态场能量、C* 预测、修订机会和行动驱动力如何变化。
- 证据: P1-L-11: 106 tick / 10.6 秒, teacher-off 提交 `黄色香蕉在右边`。
- 价值: 白箱可展示证据
- 来源: P1-L-11

## 和 Transformer 的区别
- 基本路线: Transformer/LLM: Transformer / 普通 LLM 主要靠大规模预训练权重, 根据上下文 token 直接生成后续 token。 APV2.1: 每个 tick 把视觉、音频、文字、行动、感受、反馈放入状态场, 召回经验并形成预测和行动 drive。
- 时间感: Transformer/LLM: 通常是一轮 prompt -> response, 连续性主要靠上下文窗口和外部 agent 框架维持。 APV2.1: 原生按 tick 连续运行, 1 tick 约 0.1 秒, 行为看多 tick 趋势。
- 行动与反馈: Transformer/LLM: 工具调用通常由外部框架包装; 模型本体主要输出文本或工具参数。 APV2.1: 行动器、行动后果、奖惩和参数学习进入同一认知闭环, teacher-off 可验证保持。
- 白箱性: Transformer/LLM: 内部激活很强但难直观解释; 对用户通常是黑箱生成。 APV2.1: 状态场、C* 预测、行动驱动力、修订机会都能导出 trace 和播放器。
- 关系: Transformer/LLM: 强在语言、知识、推理和泛用表达。 APV2.1: 强目标是持续认知、行动反馈、可审计经验系统。两者可以互补, LLM 可做教师/语言辅助/审计者。

## 独特价值
- 白箱可审计: 能看到状态场里哪些东西强、哪些预测强、哪些行动被选中。 以后做桌宠或开放世界 agent 时, 出错后可以追溯原因, 不是只看黑箱回答。
- 行动反馈闭环: 写字、回读、替换、提交这些行动会产生反馈, 反馈又影响下次行动。 这让 AP 更像一个会试、会改、会形成习惯的经验系统。
- 教师可退火: 一开始可以让老师辅助, 后面变成只奖惩, 最后关闭老师验证是否学会。 适合做长期教育系统, 也适合未来 LLM 当教师而不是当代写器。
- 统一状态场: 文字、图像、声音、动作、感受、奖惩都能作为一等信息参与认知。 这更接近多模态身体化经验, 不只是文本补全文字。
- 可接入真实世界: 后续可以接桌面截图、摄像头、麦克风、键鼠软沙箱。 它适合作为桌宠/软沙箱 agent 的认知底座, 先在受控场景打磨, 再挑战开放环境。

## 代表实验
- P1-L-2 积木泛化: 只教黄色和苹果这些积木, 它能不能组合成没直接教过的黄色苹果? 结果: 最终内部提交 `黄色苹果`。 意义: 证明受控单步组合泛化雏形。
- P1-L-5 长程随机: 多做几十道随机题, 还会不会只是挑了一个漂亮例子? 结果: {'passed': True, 'episode_count': 30, 'trial_count': 39, 'global_tick_end': 635, 'grade_counts': {'exact': 27, 'near': 6, 'wrong': 6}, 'retry_improvement_rate': 1.0} 意义: 证明受控课程在较长随机序列中仍能维持。
- P1-L-6 多 seed 裁判: 换三套随机题、事后裁判, 评价是否稳定? 结果: {'passed': True, 'seed_count': 3, 'trial_count': 117, 'aggregate_tick_span': 1920, 'estimated_seconds': 192.0, 'aggregate_grade_counts': {'exact': 81, 'near': 18, 'wrong': 18}, 'reference_agreement_rate': 1.0} 意义: 证明评价协议和多 seed 稳定性。
- P1-L-7b 教育退火: 老师从强辅助到关闭后, 技能还保留吗? 结果: teacher-off `我喜欢复盘`。 意义: 证明不是老师一直扶着走。
- P1-L-9 只奖惩学习: 老师不告诉参数, 只奖惩, 行动结果能被学进去吗? 结果: teacher-off `我喜欢安静复盘`。 意义: 证明行动后果学习开始闭环。
- P1-L-11 长时多模态播放器: 能不能让小白看到它怎么想、写、回读、修? 结果: 106 tick, teacher-off `黄色香蕉在右边`。 意义: 证明过程可展示、可审计。

## 证明了什么
- APV2.1 当前已证明受控课程中的积木泛化雏形, 不是只会复读单个教学样本。
- teacher-off 阶段能在无教师 action_bias/state_items/feedback 下保留部分草稿修订能力。
- AP 可以出现更拟人的过程: 写一点、手滑、回读、感觉不对、局部替换、再提交。
- 状态场能量、C* 预测、修订机会和行动驱动力可以被导出成可审计证据。
- LLM/教师可作为外部教育者或裁判, 不等于 AP 本体由 LLM 代写。

## 没证明什么
- 这还不是开放世界通用智能证明。
- 这还不是证明 AP 已经超过 Transformer 或大模型。
- 这还不是完整真实视觉/语音理解, 目前多模态仍是受控语义桥接和观测台重建。
- 当前仍有先天规则、教师协议和工程脚手架, 只是已经开始验证脚手架可退火/可关闭。
- text_commit 是内部草稿闭合 trace, 不是现实网络发送。

## FAQ
- AP 是什么? AP 是一个白箱持续认知原型。它不是只输入一句话就输出一句话, 而是每个 tick 把输入、记忆、预测、行动、感受、反馈放进一个连续变化的状态场里。
- 它和 Transformer 最大区别是什么? Transformer 强在大规模语言建模和通用知识生成。APV2.1 当前展示的是另一条路线: 连续状态场、行动反馈、teacher-off 学习保持、白箱可审计过程。它们不是谁替代谁, 更像可以互补。
- 这是不是纯 if-else? 不是。当前原型有规则和脚手架, 但测试重点是规则退火后, 状态场、预测、认知感受、行动后果记忆是否还能组织行为。teacher-off 就是为了检查这一点。
- LLM 有没有代写? 没有把最终答案作为 teacher-off 行动参数塞给 AP。LLM/教师的定位是外部教师、裁判或未来语言辅助, 不是替 AP 执行动作的隐藏模块。
- 为什么小白值得关心? 因为它展示了一种可教育、可解释、可回看、可逐步接入真实世界的 agent 路线。它现在还小, 但方向和普通聊天机器人不一样。

## 验收项
- source_public3_passed: True
- source_p1l7b_passed: True
- source_p1l9_passed: True
- source_p1l10_passed: True
- source_p1l11_passed: True
- all_sources_read_only: True
- has_transformer_comparison: True
- has_beginner_claims: True
- has_representative_experiments: True
- has_unique_values: True
- p1l11_teacher_off_commit_visible: True

## 证据入口
- public3_html: `../public3_apv21_learning_generalization_showcase/APV21_Public3_learning_generalization_showcase.html`
- p1l7b_html: `../p1l7b_real_virtual_revision_fade/APV21_P1L7b_real_virtual_revision_fade.html`
- p1l9_html: `../p1l9_feedback_only_revision_learning/APV21_P1L9_feedback_only_revision_learning.html`
- p1l10_html: `../p1l10_multimodal_draft_revision_loop/APV21_P1L10_multimodal_draft_revision_loop.html`
- p1l11_html: `../p1l11_long_multimodal_evidence_player/APV21_P1L11_long_multimodal_evidence_player.html`

cognition_feedback = none
