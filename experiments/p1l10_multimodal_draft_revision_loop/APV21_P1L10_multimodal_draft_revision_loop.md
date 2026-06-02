# APV2.1 P1-L-10 多模态草稿修订闭环

- 通过: True
- teacher-off 最终内部提交: `黄色香蕉在右边`
- teacher-off 目标: `黄色香蕉在右边`
- 操作顺序: `['insert', 'insert', 'insert', 'insert', 'reread', 'replace', 'insert', 'insert', 'insert', 'reread', 'commit']`
- 总 tick: 106 / 约 10.6 秒

## 小白解释

这次像是在教一个刚学会写字的小孩: 它先看到图, 又听到一句中文提示, 然后把颜色、物体、位置这些积木拼成一句话。中间它会手滑写错, 之后回看自己写出的草稿, 发现和当前想象/预测里的版本不一致, 再用局部修改把它修好。最后的提交只是内部草稿提交, 不是替你往外发消息。

## 教了什么

课程只教颜色、物体、位置、语序、回读、修订、提交这些积木。完整 teacher-off 组合没有作为动作参数塞给 AP。

## bot 最终发送内容
- strong_red_apple_left: `红色苹果在左边` (mode=strong_scaffold)
- feedback_blue_cup_right: `蓝色杯子在右边` (mode=feedback_only)
- teacher_off_yellow_banana_right: `黄色香蕉在右边` (mode=off)
- teacher_off_coherent_guard: `黄色香蕉在右边` (mode=off)

## 拟人细节
- 多模态 teacher-off 最终内部提交 `黄色香蕉在右边`, 目标 `黄色香蕉在右边`。
- teacher-off 教师信号: action_bias=0, state_items=0, feedback=0。
- teacher-off 操作顺序: ['insert', 'insert', 'insert', 'insert', 'reread', 'replace', 'insert', 'insert', 'insert', 'reread', 'commit']。
- 同一阶段状态场里同时出现视觉对象、音频提示、文字草稿和行动事件。
- 手滑不是外部改库, 而是 text_insert 行动参数在执行时产生一次噪声, 之后由回读和局部替换修复。
- tick 0: `黄`; 多模态后继倾向给出 `黄` 来源 `color_yellow`; 干扰候选仍在场: [{'token': '绿', 'energy': 0.2736}]; 通过文本行动器写入一个 token
- tick 1: `黄色`; 多模态后继倾向给出 `色` 来源 `color_yellow`; 干扰候选仍在场: [{'token': '色', 'energy': 0.2736}]; 通过文本行动器写入一个 token
- tick 2: `黄色香`; 多模态后继倾向给出 `香` 来源 `object_banana`; 干扰候选仍在场: [{'token': '小', 'energy': 0.2736}]; 通过文本行动器写入一个 token
- tick 3: `黄色香球`; 多模态后继倾向给出 `蕉` 来源 `object_banana`; 干扰候选仍在场: [{'token': '球', 'energy': 0.2736}]; 通过文本行动器写入一个 token; 出现一次手滑: 预期 `蕉` 实际写成 `球`
- tick 4: `黄色香球`; 多模态后继倾向给出 `在` 来源 `position_right`; 干扰候选仍在场: [{'token': '在', 'energy': 0.2736}]; 回读后看到局部冲突 replace span=[3, 4] candidate=蕉; 像人一样回看自己刚写出的草稿; 行动参数记忆开始影响候选驱动力
- tick 5: `黄色香蕉`; 多模态后继倾向给出 `在` 来源 `position_right`; 干扰候选仍在场: [{'token': '在', 'energy': 0.2736}]; 回读后看到局部冲突 replace span=[3, 4] candidate=蕉; 发现虚实冲突后做局部替换; 行动参数记忆开始影响候选驱动力
- tick 6: `黄色香蕉在`; 多模态后继倾向给出 `在` 来源 `position_right`; 干扰候选仍在场: [{'token': '在', 'energy': 0.2736}]; 通过文本行动器写入一个 token
- tick 7: `黄色香蕉在右`; 多模态后继倾向给出 `右` 来源 `position_right`; 干扰候选仍在场: [{'token': '左', 'energy': 0.2736}]; 通过文本行动器写入一个 token
- tick 8: `黄色香蕉在右边`; 多模态后继倾向给出 `边` 来源 `position_right`; 干扰候选仍在场: [{'token': '边', 'energy': 0.2736}]; 通过文本行动器写入一个 token
- tick 9: `黄色香蕉在右边`; 像人一样回看自己刚写出的草稿
- tick 10: `黄色香蕉在右边`; 草稿稳定后做内部提交, 不是网络发送

## 哲学解释
- all_sa_first_class: vision, audio, text, draft actions, feelings, reward and punishment enter the same state-field story
- not_spellchecker: no typo dictionary, no grammar checker, no hidden answer module
- high_virtual_energy_not_command: local revision still requires recent reread and normal action competition
- multimodal_boundary: controlled semantic state items stand in for raw open-world recognition at this phase
- humanlike_tick_window: 1 tick ~= 0.1s; the evidence is the multi-tick look/listen/write/reread/revise/commit rhythm

## 验收项
- training_stages_all_exact: True
- teacher_feedback_param_clean: True
- teacher_params_do_not_contain_targets: True
- teacher_off_no_action_bias: True
- teacher_off_no_state_hint: True
- teacher_off_no_feedback: True
- teacher_off_final_commit_matches: True
- teacher_off_reread_before_repair: True
- teacher_off_has_local_revision: True
- teacher_off_has_multimodal_state: True
- teacher_off_has_motor_slip_and_repair: True
- text_actuator_events_present: True
- parameter_memory_seen: True
- no_reread_guard_blocks_immediate_edit: True
- coherent_guard_prevents_random_edit: True
- media_artifacts_exist: True
- inner_audio_not_source_replay: True
- llm_config_key_redacted: True

## 诚实边界
- 这是受控多模态课程实验, 不是开放世界完整视觉识别或语音理解证明。
- 当前仍使用 text_revision_opportunity 作为 C* 对齐代理, 它不是拼写检查器, 也不是老师直接改字。
- 音频原始输入可播放, 内听音频是状态池能量加权重建, 不能等同于真实语音合成意识。
- text_commit 是内部草稿提交 trace, 不是现实网络发送。

## 媒体文件
- scene_png: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\p1l10_multimodal_draft_revision_loop\p1l10_teacher_off_scene.png`
- original_audio_wav: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\p1l10_multimodal_draft_revision_loop\p1l10_original_input_phrase.wav`
- inner_audio_wav: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\p1l10_multimodal_draft_revision_loop\p1l10_state_pool_inner_audio.wav`
