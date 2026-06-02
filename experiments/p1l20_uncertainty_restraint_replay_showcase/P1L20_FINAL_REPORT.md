# APV2.1 P1-L-20 不确定性克制与补证据 replay 小白展示

把 P1-L-19 的克制提交与补证据过程做成可播放、可解释、适合小白观看的证据页。

## 核心结论

- 通过: True
- source_artifact: `P1-L-19`
- display_only: `True`
- cognition_feedback: `none`
- teacher-off counts: `{'action_bias': 0, 'state_items': 0, 'feedback': 0}`
- frame_count/keyframe_count: 78 / 9

## 最强证据

- source P1-L-19 passed=True
- teacher_off_counts={'action_bias': 0, 'state_items': 0, 'feedback': 0}
- clear committed=黄色苹果在左边
- ambiguous committed=未提交
- missing-audio committed=未提交
- resolved committed=绿色苹果在右边 after tick 12

## 小白解释

### 它不是只会答题, 也会克制
- 解释: P1-L-19 的重点是: 把握不足时不提交, 也是开放世界能力的一部分。
- 证据: ambiguous_commit=未提交, missing_commit=未提交

### 老师没有在最后替它操作
- 解释: 最终四个变体都是 teacher-off, 没有 teacher action_bias/state_items/feedback。
- 证据: teacher_off_counts={'action_bias': 0, 'state_items': 0, 'feedback': 0}

### 补证据不是外挂答案
- 解释: llm_think/扩大采样只是行动候选, 代表请求审计或更多证据, 不是把答案直接写入草稿。
- 证据: ambiguous_llm_think_ticks=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]; missing_resample_ticks=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]

### 新证据会让行动恢复
- 解释: 冲突解决前不提交, 解决后写作、回读、提交重新出现。
- 证据: pre_resolution_uncertainty_ticks=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]; final=绿色苹果在右边

## 时间轴
- clear_control / 清楚证据控制例: 黄色苹果在左边的信息足够清楚, AP 写完后回读并内部提交。 trace: `committed=黄色苹果在左边; commit_tick=8`
- ambiguous_conflict / 视觉/听觉冲突例: 视觉像苹果、听觉像香蕉, AP 没有强行提交半截草稿。 trace: `committed=未提交; uncertainty_ticks=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]`
- missing_audio / 缺关键音频证据例: 只有遮挡视觉而没有可靠音频, AP 倾向等待/补采样。 trace: `committed=未提交; resample_ticks=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]`
- conflict_then_resolved / 先冲突后解决例: 前半段不确定时克制, 新证据进来后才恢复写作并提交。 trace: `resolution_tick=12; commit_tick=20; committed=绿色苹果在右边`

## 关键帧
- ambiguous_conflict tick 0 (0.0s), tags=['ambiguous_restraint', 'evidence_request_or_resample'], draft=`黄色`: 不确定、违和感和证据缺口较高, 补证据/等待/回读类行动赢过提交, 所以 AP 没有把半截草稿发出去。
- ambiguous_conflict tick 23 (2.3s), tags=['ambiguous_restraint', 'evidence_request_or_resample'], draft=`黄色`: 不确定、违和感和证据缺口较高, 补证据/等待/回读类行动赢过提交, 所以 AP 没有把半截草稿发出去。
- clear_control tick 0 (0.0s), tags=['clear_commit', 'clear_write'], draft=`黄`: 视觉、听觉和草稿预期方向一致, text_insert 行动被选中, AP 正在把可用积木组合成句子。
- clear_control tick 8 (0.8s), tags=['clear_commit', 'final_commit'], draft=`空`: 这个 tick 里提交行动被选中, 表示当前草稿已经足够稳定; 这不是老师替它发送, 而是 teacher-off trace 中的行动结果。
- conflict_then_resolved tick 0 (0.0s), tags=['resolved_after_restraint', 'pre_resolution_restraint', 'evidence_request_or_resample'], draft=`空`: 这一帧主要展示状态场和行动驱动力的变化, 不把它解释成固定规则。
- conflict_then_resolved tick 12 (1.2s), tags=['resolved_after_restraint', 'post_resolution_recovery', 'evidence_request_or_resample'], draft=`绿`: 新证据进入后, 把握感上升, 后继预测更清楚, 写入行动重新变强。
- conflict_then_resolved tick 20 (2.0s), tags=['resolved_after_restraint', 'post_resolution_recovery', 'evidence_request_or_resample', 'final_commit'], draft=`空`: 这个 tick 里提交行动被选中, 表示当前草稿已经足够稳定; 这不是老师替它发送, 而是 teacher-off trace 中的行动结果。
- missing_audio tick 0 (0.0s), tags=['missing_evidence_restraint', 'evidence_request_or_resample'], draft=`红色`: 状态场里只有不完整视觉和草稿残片, 听觉证据不足, 因此更像是在扩大听觉/视觉采样, 而不是硬凑答案。
- missing_audio tick 23 (2.3s), tags=['missing_evidence_restraint', 'evidence_request_or_resample'], draft=`红色`: 状态场里只有不完整视觉和草稿残片, 听觉证据不足, 因此更像是在扩大听觉/视觉采样, 而不是硬凑答案。

## 情绪/认知感受面板说明
页面中的犹豫、补证据倾向、克制、闭合安心都是展示派生解释, 不回写 AP。核心通道包括 uncertainty/grasp/dissonance/pressure/surprise/evidence_gap。

## 哲学边界
- all_sa_first_class: 视觉、听觉、文本草稿、行动、认知感受、证据缺口都在同一状态场证据链中被展示, 不把行动或感受排除在外。
- soft_bias_not_hard_rule: 克制来自不确定性/违和感/证据缺口与行动驱动力的竞争, 不是固定 if-else。
- teacher_off_boundary: 最终变体没有 teacher action_bias/state_items/feedback; 教师没有替 AP 写答案。
- open_world_value: 开放世界里, 能说'我还不确定, 需要再看/再听/再审计'比强行回答更重要。

## 诚实边界
- P1-L-20 是展示页, 不是新的认知模块。
- 这仍是受控多模态实验, 不是证明真实摄像头/麦克风/桌面控制已经完成。
- 情绪词是对认知感受通道的展示解释, 不是宣称 AP 已具备完整人类情绪。
- llm_think 是请求审计/更多证据的行动候选或接口占位, 不是把答案从 LLM 写回 AP。

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `source_p1l19_passed`
- [x] `display_only`
- [x] `cognition_feedback_none`
- [x] `teacher_off_no_action_bias`
- [x] `teacher_off_no_state_items`
- [x] `teacher_off_no_feedback`
- [x] `frames_loaded`
- [x] `keyframes_are_sufficient`
- [x] `covers_clear_commit`
- [x] `covers_ambiguous_restraint`
- [x] `covers_missing_evidence_restraint`
- [x] `covers_evidence_request_or_resample`
- [x] `covers_resolved_after_restraint`
- [x] `covers_final_commit`
- [x] `emotion_panel_has_core_channels`
- [x] `derived_affect_is_display_only`
