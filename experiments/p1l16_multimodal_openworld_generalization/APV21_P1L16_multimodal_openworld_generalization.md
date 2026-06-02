# APV2.1 P1-L-16 多模态积木泛化到 teacher-off 草稿闭环

## 核心结论

- 通过: True
- 最终 teacher-off 内部提交: `黄色苹果`
- withheld target: `黄色苹果`
- teacher-off 教师信号: action_bias=0, state_items=0, feedback=0
- 操作顺序: `['insert', 'insert', 'insert', 'insert', 'reread', 'replace', 'commit']`
- 内听音频: `state_pool_energy_weighted_synthesis` / 状态池能量加权重建

## 小白解释

这次像是先教孩子几个积木: 红色苹果、黄色香蕉、颜色词放在物体名前面、写完要回读。最终不给答案, 只给它看一个黄色苹果并听到“请描述眼前的水果”。如果它能自己把黄色和苹果拼起来, 写成草稿, 回读后修掉手滑, 再内部提交, 就说明多模态状态场里的积木可以在 teacher-off 下重组。

## 教过什么, 没教什么

- 允许教过的相关例子: `['红色苹果在左边', '蓝色杯子在右边', '绿色小球在左边', '黄色香蕉']`
- 没教过的完整考题: `黄色苹果`
- 课程积木中没有完整考题: True
- 训练老师载荷中没有完整考题: True
- 最终场景没有完整文本 SA: True

## 拟人细节

- teacher-off 最终内部提交 `黄色苹果`, 验收 oracle 是 `黄色苹果`。
- 最终考题没有教师 action_bias/state_items/feedback: 0/0/0。
- 训练中允许出现相关积木例子: 红色苹果=True, 黄色香蕉=True; 但不教完整 `黄色苹果`。
- 最终视觉/听觉场景只暴露颜色和物体组件, 没有 `text::黄色苹果` 外源文本项: True。
- 输出来源积木覆盖 ['color_yellow', 'object_apple'], 也就是从 `color_yellow` 和 `object_apple` 合成未见组合。
- teacher-off 操作顺序: ['insert', 'insert', 'insert', 'insert', 'reread', 'replace', 'commit']。
- 中途的手滑由 text_insert 行动参数噪声产生; 修订来自回读后的虚实不一致机会和已学行动后果, 不是外部改库。
- tick 0: `黄`; 当前后继来自积木 color_yellow; 存在竞争性联想 [{'token': '黄', 'energy': 0.2376}, {'token': '红', 'energy': 0.2328}]; 写入 `黄`
- tick 1: `黄色`; 当前后继来自积木 color_yellow; 存在竞争性联想 [{'token': '色', 'energy': 0.2376}, {'token': '色', 'energy': 0.2328}]; 写入 `色`
- tick 2: `黄色苹`; 当前后继来自积木 object_apple; 存在竞争性联想 [{'token': '香', 'energy': 0.2376}, {'token': '苹', 'energy': 0.2328}]; 写入 `苹`
- tick 3: `黄色苹蕉`; 当前后继来自积木 object_apple; 存在竞争性联想 [{'token': '蕉', 'energy': 0.2376}, {'token': '果', 'energy': 0.2328}]; 写入 `蕉`, 当时预期 `果`
- tick 4: `黄色苹蕉`; 回读后出现修订机会: replace local_conflict_or_order_error; 回读草稿 `黄色苹蕉`
- tick 5: `黄色苹果`; 回读后出现修订机会: replace local_conflict_or_order_error; 局部替换 `蕉` -> `果`
- tick 6: ``; 内部提交成功并清空文本框

## 验收条件

- [x] `design_cold_save_exists`
- [x] `training_stages_all_exact`
- [x] `withheld_target_is_yellow_apple`
- [x] `withheld_target_not_in_curriculum_examples`
- [x] `withheld_target_not_in_training_stage_targets`
- [x] `withheld_target_not_in_training_teacher_payload`
- [x] `teacher_off_no_action_bias`
- [x] `teacher_off_no_state_hint`
- [x] `teacher_off_no_feedback`
- [x] `teacher_off_final_commit_matches`
- [x] `teacher_off_teacher_params_clean`
- [x] `scene_has_multimodal_evidence`
- [x] `scene_does_not_emit_full_answer_text_item`
- [x] `scene_components_include_yellow_and_apple`
- [x] `source_blocks_include_yellow_and_apple`
- [x] `reread_before_commit`
- [x] `has_motor_slip_and_repair`
- [x] `commit_clears_visible_text_buffer`
- [x] `humanlike_multi_tick_window`
- [x] `parameter_memory_or_outcome_seen`
- [x] `llm_config_key_redacted`

## 诚实边界

- 这是受控多模态泛化实验, 不是开放世界真实摄像头识别完成态。
- 视觉语义仍由合成状态项提供, 证明的是语义积木进入状态场后能否 teacher-off 重组。
- C* 对齐代理会用 oracle 生成虚实不一致材料, 但不执行编辑动作, 也不作为老师参数。
- 内部 commit 只是草稿闭合 trace, 不是现实网络发送。

## 媒体文件

- scene_png: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\p1l16_multimodal_openworld_generalization\p1l10_teacher_off_scene.png`
- original_audio_wav: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\p1l16_multimodal_openworld_generalization\p1l10_original_input_phrase.wav`
- inner_audio_wav: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\p1l16_multimodal_openworld_generalization\p1l10_state_pool_inner_audio.wav`
