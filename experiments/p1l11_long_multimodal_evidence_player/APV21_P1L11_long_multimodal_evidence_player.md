# APV2.1 P1-L-11 长时多模态拟人证据播放器

- 通过: True
- episode: 106 tick / 约 10.6 秒
- teacher-off 最终内部提交: `黄色香蕉在右边`
- teacher-off 目标: `黄色香蕉在右边`
- 操作顺序: `['insert', 'insert', 'insert', 'insert', 'reread', 'replace', 'insert', 'insert', 'insert', 'reread', 'commit']`

## 小白版: 这个实验在干什么

让路人能看懂 AP 是怎样在连续 tick 中看图、听提示、写草稿、回读、修订并内部提交。

## 教了什么积木
- 颜色积木: 红色、蓝色、绿色、黄色
- 物体积木: 苹果、杯子、小球、香蕉
- 位置积木: 在左边、在右边
- 语序积木: 颜色 + 物体 + 位置
- 行动节奏: 写入、回读、局部替换/删除、稳定后内部提交
- 奖惩积木: 结果变好奖励, 结果变差惩罚, 反馈不携带行动参数

## 最终考题

- 视觉输入: 右边黄色香蕉, 左边绿色小球作为干扰
- 音频输入: 请描述右边的水果
- 期望内部提交: `黄色香蕉在右边`
- teacher-off 边界: action_bias=0, state_items=0, feedback=0
- 完整答案没有作为行动参数传给 AP: True

## 关键拟人过程
- tick 0 (0.0s): `红` - 它按当前多模态状态场里最强的后继倾向继续写 `红`。
- tick 89 (8.9s): `黄色香球` - 这里发生一次手滑: 内在预测更偏向 `蕉`, 但实际写成 `球`。
- tick 91 (9.1s): `黄色香蕉` - 它已经回读过草稿, 现在把现实中更强的 `球` 和预测中更强的 `蕉` 做局部替换。
- tick 96 (9.6s): `黄色香蕉在右边` - 草稿已经稳定, 近期回读后没有更强修订机会, 所以内在提交动作被触发。

## 哲学解释
- all_sa_first_class: 视觉、音频、文字、行动、感受、反馈都进入同一个状态场故事。
- cstar_energy: C* 虚能量表示预测强烈度, 不是命令, 也不是标准答案。
- teacher_boundary: 教师是教育协议, 不是 AP 内部器官; 关闭时不能给动作参数、状态提示或奖惩。
- display_boundary: 证据播放器只读 trace, 不反过来控制 AP。
- audio_boundary: 内听音频是状态池能量加权合成, 不是原音频回放, 也不是高保真中文内心独白。

## 验收项
- source_p1l10_passed: True
- episode_has_100_plus_ticks: True
- teacher_off_final_commit_matches: True
- teacher_off_no_action_bias: True
- teacher_off_no_state_hint: True
- teacher_off_no_feedback: True
- teacher_off_has_slip_reread_replace_commit: True
- frames_have_energy_field: True
- frames_have_cstar_and_revision_trace: True
- media_artifacts_exist: True
- inner_audio_longer_than_p1l10: True
- inner_audio_not_raw_replay: True
- text_process_events_present: True

## 诚实边界
- 这不是开放世界完整视觉识别或语音理解证明。
- 内听音频主要证明状态池能量可重建为听觉表征, 不保证人耳能听懂中文内容。
- 完整答案只在外部评估/受控 C* 代理中出现, 不作为 teacher-off 行动参数。
- 内部 commit 是草稿闭合 trace, 不是现实网络发送。

## 媒体文件
- 原始音频 episode: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\p1l11_long_multimodal_evidence_player\p1l11_original_audio_episode.wav`
- 状态池内听 timeline: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\p1l11_long_multimodal_evidence_player\p1l11_state_pool_inner_audio_timeline.wav`
- 关键帧摘要图: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\p1l11_long_multimodal_evidence_player\p1l11_key_cognitive_frames.png`
