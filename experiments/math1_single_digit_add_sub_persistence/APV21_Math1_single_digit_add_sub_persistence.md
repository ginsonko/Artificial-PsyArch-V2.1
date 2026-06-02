# APV2.1 Math-1 单位数无进位加减与技能持久化

Math-1 验证单位数无进位/无借位加减可以由 Math-0 积木、operation schema、带参数 count_step 组合完成, 并能持久化为冷启动可复用经验包。

## 结论

- 总体验收: PASS
- 冷启动 teacher-off 小测: 5/5 正确。
- 使用 `Skill Scaffold Protocol v2` 完成训练退火边界。
- 使用 `CognitiveFeelingFactory` 生成计算压力、步骤闭合等非答案感受。
- 经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math1_single_digit_add_sub_persistence\math1_skill_experience_package.json`
- 冷启动不重新教学: `training_replayed=False`, `teacher_enabled=False`。
- 持久化策略: `persisted_skill_experience_process_only`。
- 边界: 不是完整小学数学, 只是 0-5 内无进位/无借位单位数加减雏形。

## 小白解释

这一步像小孩学会了数轴上的加减: 加法就是往后数几步, 减法就是往前数几步。学完后把这个数数方法存下来, 下次不用老师重教。

持久化包没有保存题目到答案的表。冷启动时只加载数字顺序、加减操作模式和 count_step 行动经验, 然后按题目一步步数出来。

## 哲学护栏
- 通用为主: 加减法只是 operation schema + count_step 的组合, 不改 AP core。
- all-SA: 数字、操作符、operation schema、行动参数、反馈、认知感受都是状态场材料。
- soft bias: 教师训练只塑形经验; 冷启动 teacher-off 不给提示。
- teacher-off: 冷启动小测零 state_items、零 action_biases、零 feedback。
- persistence boundary: 持久化保存技能经验包, 不是题目答案表。
- non_answer_judge: 感受通道只提供把握/压力/闭合材料, 不计算答案。
- parameterized action: 每一步 count_step 保留 direction/from/to/step_index。

## 冷启动小测
### 冷启动: 1 + 3
- 题目: `1 + 3`
- 输出: `4`; 目标: `4`; correct: `True`
- schema: `operation_schema::add_by_count_forward`
- count_step events: `3`
- 认知感受: `{'uncertainty': 0.1346, 'evidence_gap': 0.0855, 'quantity_grasp': 0.666, 'step_closure': 0.2251, 'computation_pressure': 0.3839, 'sensory_clarity': 0.0}`
- tick trace:
  - tick 200: perceive_arithmetic_prompt
  - tick 201: recall_persisted_operation_schema
  - tick 202: derive_cognitive_feelings
  - tick 203: execute_parameterized_count_step
  - tick 204: execute_parameterized_count_step
  - tick 205: execute_parameterized_count_step
  - tick 206: write_digit_candidate
  - tick 207: reread_and_step_closure

### 冷启动: 2 + 3
- 题目: `2 + 3`
- 输出: `5`; 目标: `5`; correct: `True`
- schema: `operation_schema::add_by_count_forward`
- count_step events: `3`
- 认知感受: `{'uncertainty': 0.1346, 'evidence_gap': 0.0855, 'quantity_grasp': 0.666, 'step_closure': 0.2251, 'computation_pressure': 0.3839, 'sensory_clarity': 0.0}`
- tick trace:
  - tick 230: perceive_arithmetic_prompt
  - tick 231: recall_persisted_operation_schema
  - tick 232: derive_cognitive_feelings
  - tick 233: execute_parameterized_count_step
  - tick 234: execute_parameterized_count_step
  - tick 235: execute_parameterized_count_step
  - tick 236: write_digit_candidate
  - tick 237: reread_and_step_closure

### 冷启动: 5 - 3
- 题目: `5 - 3`
- 输出: `2`; 目标: `2`; correct: `True`
- schema: `operation_schema::subtract_by_count_backward`
- count_step events: `3`
- 认知感受: `{'uncertainty': 0.1346, 'evidence_gap': 0.0855, 'quantity_grasp': 0.666, 'step_closure': 0.2251, 'computation_pressure': 0.3839, 'sensory_clarity': 0.0}`
- tick trace:
  - tick 260: perceive_arithmetic_prompt
  - tick 261: recall_persisted_operation_schema
  - tick 262: derive_cognitive_feelings
  - tick 263: execute_parameterized_count_step
  - tick 264: execute_parameterized_count_step
  - tick 265: execute_parameterized_count_step
  - tick 266: write_digit_candidate
  - tick 267: reread_and_step_closure

### 冷启动: 3 + 2
- 题目: `3 + 2`
- 输出: `5`; 目标: `5`; correct: `True`
- schema: `operation_schema::add_by_count_forward`
- count_step events: `2`
- 认知感受: `{'uncertainty': 0.0912, 'evidence_gap': 0.0738, 'quantity_grasp': 0.666, 'step_closure': 0.2514, 'computation_pressure': 0.259, 'sensory_clarity': 0.0}`
- tick trace:
  - tick 290: perceive_arithmetic_prompt
  - tick 291: recall_persisted_operation_schema
  - tick 292: derive_cognitive_feelings
  - tick 293: execute_parameterized_count_step
  - tick 294: execute_parameterized_count_step
  - tick 295: write_digit_candidate
  - tick 296: reread_and_step_closure

### 冷启动: 5 - 4
- 题目: `5 - 4`
- 输出: `1`; 目标: `1`; correct: `True`
- schema: `operation_schema::subtract_by_count_backward`
- count_step events: `4`
- 认知感受: `{'uncertainty': 0.178, 'evidence_gap': 0.0972, 'quantity_grasp': 0.666, 'step_closure': 0.1988, 'computation_pressure': 0.5088, 'sensory_clarity': 0.0}`
- tick trace:
  - tick 320: perceive_arithmetic_prompt
  - tick 321: recall_persisted_operation_schema
  - tick 322: derive_cognitive_feelings
  - tick 323: execute_parameterized_count_step
  - tick 324: execute_parameterized_count_step
  - tick 325: execute_parameterized_count_step
  - tick 326: execute_parameterized_count_step
  - tick 327: write_digit_candidate
  - tick 328: reread_and_step_closure

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `uses_skill_scaffold_protocol_v2`
- [x] `uses_cognitive_feeling_factory`
- [x] `experience_package_persisted`
- [x] `cold_start_did_not_retrain`
- [x] `teacher_off_protocol_emits_zero_signal`
- [x] `teacher_off_probe_signals_are_empty`
- [x] `cold_teacher_off_probes_all_correct`
- [x] `cold_probes_are_not_training_examples`
- [x] `count_steps_equal_operand`
- [x] `three_or_more_step_pressure_present`
- [x] `closure_has_step_closure`
- [x] `no_problem_answer_table`
- [x] `no_teacher_answer_leakage_terms`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-2 进位/借位前的随机同类题与错例重算: Math-1 已验证冷启动技能复用, 下一步应增加随机题、手滑错误、重算和 teacher-off 保持曲线。
