# APV2.1 Math-0 数字/数量/顺序积木

Math-0 验证 0-5 数字、数量、中文读音、顺序关系、带参数 count_step/write_digit 能否通过通用教育协议训练, 并在 teacher-off 下被复用。

## 结论

- 总体验收: PASS
- teacher-off 小测: 5/5 正确。
- 使用 `Skill Scaffold Protocol v2` 做强辅助、弱辅助、只奖惩、teacher-off 边界。
- 使用 `CognitiveFeelingFactory` 输出 `quantity_grasp/computation_pressure/step_closure` 等普通 feeling SA。
- teacher-off 阶段教师零 `state_items`、零 `action_biases`、零 `feedback`。
- 两步题必须连续执行两次 `action::count_step` / relation traversal。
- 边界: 这不是完整小学数学, 只是数字/数量/顺序积木层。

## 小白解释

这一步像教小孩认识 0 到 5: 同时给它看数字、点数、中文读音和前后顺序, 再让它在没有老师提示时自己根据记忆写出数字。

teacher-off 时没有老师给答案、没有行动提示、没有奖励反馈; 结果来自训练阶段形成的共同出现痕迹和顺序边遍历。两步题必须走两次 count_step。

## 哲学护栏
- 通用为主: 数学只作为积木课程写入 skill spec, 不改 AP core。
- all-SA: 数字、数量、读音、关系、行动参数、反馈、认知感受都作为一等状态材料或可审计痕迹。
- soft bias: 教师训练只提供可竞争的 state_items/action_biases/feedback, 不是固定控制流。
- teacher-off: 测试阶段教师零 state_items、零 action_biases、零 feedback。
- non_answer_judge: quantity_grasp/computation_pressure/step_closure 只是认知感受, 不直接给答案。
- parameterized action: count_step/write_digit 保留方向、步数、起点、候选数字和来源。
- 边界: 这不是完整小学数学, 只是数字/数量/顺序积木层和最小组合泛化。

## 学习材料
- 0 / 0 / 零: digit::0, quantity::0, vision::dots::0, audio_digit::零
- 1 / 1 / 一: digit::1, quantity::1, vision::dots::1, audio_digit::一
- 2 / 2 / 二: digit::2, quantity::2, vision::dots::2, audio_digit::二
- 3 / 3 / 三: digit::3, quantity::3, vision::dots::3, audio_digit::三
- 4 / 4 / 四: digit::4, quantity::4, vision::dots::4, audio_digit::四
- 5 / 5 / 五: digit::5, quantity::5, vision::dots::5, audio_digit::五

- successor_edges: `{0: 1, 1: 2, 2: 3, 3: 4, 4: 5}`
- predecessor_edges: `{1: 0, 2: 1, 3: 2, 4: 3, 5: 4}`

## teacher-off 小测
### 看 4 个点, 写数字
- 输入: ● ● ● ●
- 输出: `4`; evaluation target: `4`; correct: `True`
- 来源: `learned_block_association`; count_step events: `0`
- 认知感受: `{'uncertainty': 0.0, 'evidence_gap': 0.0432, 'quantity_grasp': 0.6776, 'step_closure': 0.322, 'computation_pressure': 0.0, 'sensory_clarity': 0.5328}`
- 闭合感: `{'uncertainty': 0.0, 'evidence_gap': 0.0, 'quantity_grasp': 0.232, 'step_closure': 1.0, 'computation_pressure': 0.0, 'sensory_clarity': 0.0}`
- tick trace:
  - tick 200: perceive_prompt
  - tick 201: recall_learned_blocks
  - tick 202: derive_cognitive_feelings
  - tick 203: write_digit_candidate
  - tick 204: reread_and_step_closure

### 听“三”, 写数字
- 输入: 音频: 三
- 输出: `3`; evaluation target: `3`; correct: `True`
- 来源: `learned_block_association`; count_step events: `0`
- 认知感受: `{'uncertainty': 0.0, 'evidence_gap': 0.0576, 'quantity_grasp': 0.0, 'step_closure': 0.2876, 'computation_pressure': 0.0, 'sensory_clarity': 0.3672}`
- 闭合感: `{'uncertainty': 0.0, 'evidence_gap': 0.0, 'quantity_grasp': 0.232, 'step_closure': 1.0, 'computation_pressure': 0.0, 'sensory_clarity': 0.0}`
- tick trace:
  - tick 220: perceive_prompt
  - tick 221: recall_learned_blocks
  - tick 222: derive_cognitive_feelings
  - tick 223: write_digit_candidate
  - tick 224: reread_and_step_closure

### 2 的后继, 写数字
- 输入: 2 的后继
- 输出: `3`; evaluation target: `3`; correct: `True`
- 来源: `relation_traversal`; count_step events: `1`
- 认知感受: `{'uncertainty': 0.0, 'evidence_gap': 0.054, 'quantity_grasp': 0.1364, 'step_closure': 0.3624, 'computation_pressure': 0.0528, 'sensory_clarity': 0.0}`
- 闭合感: `{'uncertainty': 0.0, 'evidence_gap': 0.0, 'quantity_grasp': 0.288, 'step_closure': 1.0, 'computation_pressure': 0.0201, 'sensory_clarity': 0.0}`
- tick trace:
  - tick 240: perceive_prompt
  - tick 241: recall_learned_blocks
  - tick 242: derive_cognitive_feelings
  - tick 243: execute_parameterized_count_step
  - tick 244: write_digit_candidate
  - tick 245: reread_and_step_closure

### 5 的前驱, 写数字
- 输入: 5 的前驱
- 输出: `4`; evaluation target: `4`; correct: `True`
- 来源: `relation_traversal`; count_step events: `1`
- 认知感受: `{'uncertainty': 0.0084, 'evidence_gap': 0.0612, 'quantity_grasp': 0.1276, 'step_closure': 0.3412, 'computation_pressure': 0.0664, 'sensory_clarity': 0.0}`
- 闭合感: `{'uncertainty': 0.0, 'evidence_gap': 0.0, 'quantity_grasp': 0.288, 'step_closure': 1.0, 'computation_pressure': 0.0201, 'sensory_clarity': 0.0}`
- tick trace:
  - tick 260: perceive_prompt
  - tick 261: recall_learned_blocks
  - tick 262: derive_cognitive_feelings
  - tick 263: execute_parameterized_count_step
  - tick 264: write_digit_candidate
  - tick 265: reread_and_step_closure

### 从 2 向后数 2 步
- 输入: 从 2 往后数两步
- 输出: `4`; evaluation target: `4`; correct: `True`
- 来源: `relation_traversal`; count_step events: `2`
- 认知感受: `{'uncertainty': 0.2416, 'evidence_gap': 0.1044, 'quantity_grasp': 0.1376, 'step_closure': 0.2196, 'computation_pressure': 0.4072, 'sensory_clarity': 0.0}`
- 闭合感: `{'uncertainty': 0.0, 'evidence_gap': 0.0, 'quantity_grasp': 0.288, 'step_closure': 1.0, 'computation_pressure': 0.1109, 'sensory_clarity': 0.0}`
- tick trace:
  - tick 280: perceive_prompt
  - tick 281: recall_learned_blocks
  - tick 282: derive_cognitive_feelings
  - tick 283: execute_parameterized_count_step
  - tick 284: execute_parameterized_count_step
  - tick 285: write_digit_candidate
  - tick 286: reread_and_step_closure

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `uses_skill_scaffold_protocol_v2`
- [x] `uses_cognitive_feeling_factory`
- [x] `teacher_off_protocol_emits_zero_signal`
- [x] `teacher_off_probe_signals_are_empty`
- [x] `all_teacher_off_probes_correct`
- [x] `two_step_probe_uses_two_count_steps`
- [x] `visual_quantity_has_quantity_grasp`
- [x] `two_step_has_computation_pressure`
- [x] `closure_has_step_closure`
- [x] `action_params_preserved`
- [x] `no_teacher_off_answer_leakage_terms`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-1 单位数无进位加减: Math-0 已提供数字/数量/顺序和带参 count_step, 下一步可以把 count_step 组合成小范围加减法, 继续保持 teacher-off 零提示。
