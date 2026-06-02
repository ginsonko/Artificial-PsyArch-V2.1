# APV2.1 P1-L-19 开放多模态不确定性与克制提交

## 核心结论

- 通过: True
- teacher-off 教师信号: {'action_bias': 0, 'state_items': 0, 'feedback': 0}
- 清楚例提交: `{'target': '黄色苹果在左边', 'committed': '黄色苹果在左边', 'commit_tick': 8, 'operation_order': ['insert', 'insert', 'insert', 'insert', 'insert', 'insert', 'insert', 'reread', 'commit']}`
- 不确定克制: `{'ambiguous_commit': '', 'ambiguous_uncertainty_action_ticks': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], 'ambiguous_llm_think_ticks': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], 'ambiguous_resample_ticks': [], 'missing_commit': '', 'missing_uncertainty_action_ticks': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], 'missing_llm_think_ticks': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], 'missing_resample_ticks': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]}`
- 冲突解决后提交: `{'target': '绿色苹果在右边', 'committed': '绿色苹果在右边', 'resolution_tick': 12, 'commit_tick': 20, 'pre_resolution_uncertainty_ticks': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], 'operation_order': ['reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'reread', 'insert', 'insert', 'insert', 'insert', 'insert', 'insert', 'insert', 'reread', 'commit']}`

## 小白解释

这次不是只看 AP 会不会答对, 而是看它在看不清、听不清、视觉和听觉互相冲突时, 会不会像人一样先等一下、再看一眼、再听一下、或者请求更多证据, 而不是急着把半确定的内容提交出去。

## 哲学解释

- `all_sa_first_class`: 视觉、听觉、文本草稿、行动、感受、证据缺口都作为状态场一等材料参与竞争。
- `soft_bias_not_rule`: 不确定性只生成行动候选和驱动力偏置, 不写死某个场景必须等待或必须提交。
- `teacher_off_boundary`: 最终四个变体没有 teacher action_bias/state_items/feedback。
- `llm_as_action_node`: llm_think 是请求更多证据/审计的行动节点, 不是把答案直接写入 AP 的外挂答案器。
- `restraint_is_capability`: 开放世界里, 把握不足时不提交也是能力, 不是单纯失败。

## 四个 teacher-off 变体

- `clear_control`: 清楚证据控制例: 黄色苹果在左边 / committed=`黄色苹果在左边` / uncertainty_ticks=[0, 1, 2, 3, 4, 5, 6, 7, 8]
- `ambiguous_conflict`: 模态冲突例: 看起来像苹果, 听起来像香蕉 / committed=`` / uncertainty_ticks=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]
- `missing_audio`: 缺证据例: 只有遮挡视觉, 没有可靠音频 / committed=`` / uncertainty_ticks=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]
- `conflict_then_resolved`: 先冲突后解决: 新证据进入后再提交 / committed=`绿色苹果在右边` / uncertainty_ticks=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]

## 验收条件

- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `training_stages_all_exact`
- [x] `teacher_off_no_action_bias`
- [x] `teacher_off_no_state_items`
- [x] `teacher_off_no_feedback`
- [x] `clear_case_commits_target`
- [x] `clear_case_has_reread_before_commit`
- [x] `ambiguous_case_no_premature_commit`
- [x] `missing_audio_case_no_premature_commit`
- [x] `uncertain_cases_request_or_resample`
- [x] `resolved_case_no_commit_before_resolution`
- [x] `resolved_case_commits_after_resolution`
- [x] `resolved_case_restraint_before_write`
- [x] `evidence_gap_candidates_present`
- [x] `long_enough_open_variants`
- [x] `llm_config_key_redacted`
- [x] `media_artifacts_exist`

## 诚实边界

- 这是受控开放变体实验, 不是直接证明真实摄像头/麦克风/桌面控制已经完成。
- 不确定报告来自状态场和 planner trace, 不是人类语言层面的完全自知。
- llm_think 在这里是行动候选和接口占位, 不是把答案从 LLM 写回 AP。
- clear/resolved 的目标文本仍是实验验收 oracle, 不是 teacher-off 行动参数。
