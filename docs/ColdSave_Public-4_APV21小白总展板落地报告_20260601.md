# ColdSave: Public-4 APV2.1 小白总展板落地报告

日期: 2026-06-01

## 1. 本轮完成内容

完成 Public-4: `APV2.1 给小白看的拟人证据总展板`。

它是只读综合展示页, 聚合以下证据:

- Public-3: 从积木教学到多 seed 泛化稳定。
- P1-L-7b: 教育退火与 teacher-off 修错保持。
- P1-L-9: 只奖惩、不提供参数提示的修订学习。
- P1-L-10: 多模态草稿修订闭环。
- P1-L-11: 106 tick 长时多模态证据播放器。

新增文件:

- `experiments/public4_apv21_beginner_evidence_showcase.py`
- `scripts/run_public4_apv21_beginner_evidence_showcase.py`
- `tests/test_public4_apv21_beginner_evidence_showcase.py`
- `docs/ColdSave_Public-4_APV21小白总展板设计_20260601.md`
- `docs/ColdSave_Public-4_APV21小白总展板自审_20260601.md`
- `docs/ColdSave_Public-4_APV21小白总展板落地报告_20260601.md`

生成产物:

- `experiments/public4_apv21_beginner_evidence_showcase/APV21_Public4_beginner_evidence_showcase.html`
- `experiments/public4_apv21_beginner_evidence_showcase/APV21_Public4_beginner_evidence_showcase.md`
- `experiments/public4_apv21_beginner_evidence_showcase/APV21_Public4_summary.png`
- `experiments/public4_apv21_beginner_evidence_showcase/public4_apv21_beginner_evidence_showcase_latest.json`

## 2. 面向小白的核心表达

Public-4 的一句话:

`它不是另一个聊天模型, 更像一个能被教学、能回读修错、能把状态场和行动过程摊开给你看的认知原型。`

更完整表达:

APV2.1 当前不是证明“已经超过 Transformer”, 而是展示了一条不同路线:

- 状态场。
- 经验召回。
- C* 预测。
- 行动器。
- 回读与修订。
- 奖惩反馈。
- teacher-off 验证。
- 白箱证据播放器。

## 3. 和 Transformer 的区别

Public-4 中明确写入:

- Transformer / 普通 LLM 强在大规模语言建模、通用知识、推理和表达。
- APV2.1 当前路线强目标是持续认知、行动反馈、可审计经验系统。
- 两者是互补关系: LLM 可做教师、语言辅助、审计者, 不等于 AP 本体由 LLM 代写。

这避免了过度宣称, 也回答了小白朋友最容易问的“这和大模型有什么不一样”。

## 4. 展示的独特价值

Public-4 用五张价值卡解释:

1. 白箱可审计。
2. 行动反馈闭环。
3. 教师可退火。
4. 统一状态场。
5. 可接入真实世界, 适合作为桌宠/软沙箱 agent 的认知底座。

## 5. 代表实验索引

Public-4 索引了:

- P1-L-2: 积木泛化。
- P1-L-5: 长程随机。
- P1-L-6: 多 seed 裁判。
- P1-L-7b: 教育退火。
- P1-L-9: 只奖惩学习。
- P1-L-11: 长时多模态播放器。

同时在“它究竟做了什么”中加入:

- Public-3: 3 seed / 117 trial / 1920 tick。
- P1-L-11: 106 tick / teacher-off 黄色香蕉在右边。
- P1-L-10: 手滑、回读、替换、提交。

## 6. 验收结果

已运行:

- `python -m pytest tests\test_public4_apv21_beginner_evidence_showcase.py -q`
  - 结果: 5 passed, 1 warning。

- `python -m pytest tests\test_public3_apv21_learning_generalization_showcase.py tests\test_public4_apv21_beginner_evidence_showcase.py tests\test_p1l11_long_multimodal_evidence_player.py -q`
  - 结果: 17 passed, 1 warning。

warning:

- legacy `audioop` Python 3.13 弃用提示, 不影响本轮展示。

Public-4 pass_conditions 全部为 true:

- source_public3_passed
- source_p1l7b_passed
- source_p1l9_passed
- source_p1l10_passed
- source_p1l11_passed
- all_sources_read_only
- has_transformer_comparison
- has_beginner_claims
- has_representative_experiments
- has_unique_values
- p1l11_teacher_off_commit_visible

文本/编码验收:

- HTML/Markdown/JSON 均包含: `APV2.1 给小白看的拟人证据总展板`, `Transformer`, `状态场`, `teacher-off`, `黄色香蕉在右边`, `cognition_feedback`。
- 无 `sk-`。
- 无 `\ufffd`。
- 无已知乱码标记。

摘要图已人工查看:

- 标题清晰。
- Public-3 与 P1-L-11 两条主证据明确。
- 定位写明“不是另一个聊天模型, 是白箱认知原型”。
- 诚实边界写明不是开放世界通用智能证明, 也不是宣称已超过 Transformer。

## 7. 哲学边界

Public-4 没有运行 AP, 没有写回状态池、记忆、行动器或学习层。

`cognition_feedback = none`。

Public-4 只是只读聚合展示, 不是新能力实验。

当前严谨结论:

APV2.1 已展示受控课程泛化、teacher-off 保留、拟人草稿修订和白箱状态场证据。它不是另一个聊天模型, 更像一个可教育、可回读修错、可摊开内部过程的认知原型。

不应过度宣称:

- 不说已经超过 Transformer。
- 不说已经开放世界通用智能。
- 不说已经完整真实视觉/语音理解。
- 不说已经没有工程脚手架。

## 8. 展示入口

主展示页:

- `experiments/public4_apv21_beginner_evidence_showcase/APV21_Public4_beginner_evidence_showcase.html`

Markdown:

- `experiments/public4_apv21_beginner_evidence_showcase/APV21_Public4_beginner_evidence_showcase.md`

摘要图:

- `experiments/public4_apv21_beginner_evidence_showcase/APV21_Public4_summary.png`

## 9. 下一步建议

如果继续展示线:

- Public-5: 做 3 分钟讲解版, 更像一个可直接发朋友圈/群聊的版本。
- 增加更大字号、少字版本、二维码/跳转索引、关键动态图 GIF 或短视频导出。

如果继续能力线:

- P1-L-12: 多任务打断、短期记忆回想继续、teacher-off 保持。
- 重点验证: 在更长 episode 中, 任务被打断后能否回想并继续, 同时不损伤 teacher-off 边界。

如果准备桌宠/软沙箱路线:

- 先做受控桌面截图输入 + 安全软沙箱键鼠输出。
- LLM 作为外部教师/审计者, 不作为 AP 内部代写器。

