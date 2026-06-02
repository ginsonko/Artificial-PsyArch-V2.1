# APV2.1 Math-2 随机题、错例重算与累计经验包

Math-2 验证基础数学技能经验包可以累计, 并在 teacher-off 随机同类题中通过奖励/惩罚/回读重算修正形成闭环。

## 结论

- 总体验收: PASS
- 随机同类题最终正确: 6/6
- 修正题数量: 2
- reward_count/punishment_count: 6/2
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math2_random_feedback_revision_accumulation\math2_skill_experience_package_v2.json`
- 累计策略: `cumulative_skill_experience_process_feedback_revision_only`
- 使用 `CognitiveFeelingFactory` 生成不确定、计算压力和步骤闭合等非答案感受。
- 边界: 不是完整小学数学, 只是无进位/无借位范围内的随机同类题和错例修正闭环。

## 小白解释

这一步像小孩做练习册: 做对了被表扬, 做错了先被指出不对, 然后自己回看、重算、改正。改正后的经验也会存下来, 下次更稳。

经验包累计的是做题过程、奖惩反馈和修正过程, 不是题目到答案的查表。

## 哲学护栏
- 通用为主: 随机同类题仍由 operation schema + count_step 完成, 不改 AP core。
- all-SA: 奖励、惩罚、错误反馈、违和、不确定、修正行动都可作为状态场材料。
- soft bias: 奖惩写入经验, 只塑形未来行动倾向, 不直接替换答案。
- teacher-off: 题目阶段零 state_items、零 action_biases、零 feedback; 反馈只在行动后出现。
- persistence boundary: 累计包追加过程/反馈/修正经验, 不保存题库答案。
- parameterized action: count_step/write_digit/replace_digit 保留参数。

## 累计摘要

```json
{
  "practice_count": 6,
  "feedback_count": 8,
  "reward_count": 6,
  "punishment_count": 2,
  "revision_count": 2,
  "final_correct_count": 6,
  "base_action_outcome_count": 8,
  "base_training_event_count": 8,
  "cumulative_event_count": 32
}
```

## 练习题
### 随机同类: 0 + 4
- 题目: `0 + 4`
- 初次输出: `4`; 最终输出: `4`; corrected: `False`
- punishment: `None`
- reward_after_revision: `None`
- count_step: `4`; revision_count_step: `0`
- tick trace:
  - tick 300: perceive_arithmetic_prompt
  - tick 301: recall_accumulated_operation_schema
  - tick 302: derive_cognitive_feelings
  - tick 303: execute_parameterized_count_step
  - tick 304: execute_parameterized_count_step
  - tick 305: execute_parameterized_count_step
  - tick 306: execute_parameterized_count_step
  - tick 307: write_digit_candidate
  - tick 308: reward_feedback
  - tick 309: reread_and_step_closure

### 随机同类: 4 + 1
- 题目: `4 + 1`
- 初次输出: `5`; 最终输出: `5`; corrected: `False`
- punishment: `None`
- reward_after_revision: `None`
- count_step: `1`; revision_count_step: `0`
- tick trace:
  - tick 340: perceive_arithmetic_prompt
  - tick 341: recall_accumulated_operation_schema
  - tick 342: derive_cognitive_feelings
  - tick 343: execute_parameterized_count_step
  - tick 344: write_digit_candidate
  - tick 345: reward_feedback
  - tick 346: reread_and_step_closure

### 随机同类: 5 - 0
- 题目: `5 - 0`
- 初次输出: `5`; 最终输出: `5`; corrected: `False`
- punishment: `None`
- reward_after_revision: `None`
- count_step: `0`; revision_count_step: `0`
- tick trace:
  - tick 380: perceive_arithmetic_prompt
  - tick 381: recall_accumulated_operation_schema
  - tick 382: derive_cognitive_feelings
  - tick 383: write_digit_candidate
  - tick 384: reward_feedback
  - tick 385: reread_and_step_closure

### 随机同类: 4 - 3
- 题目: `4 - 3`
- 初次输出: `2`; 最终输出: `1`; corrected: `True`
- punishment: `{'digit': 2, 'punishment': 0.76}`
- reward_after_revision: `{'digit': 1, 'reward': 0.82}`
- count_step: `3`; revision_count_step: `3`
- tick trace:
  - tick 420: perceive_arithmetic_prompt
  - tick 421: recall_accumulated_operation_schema
  - tick 422: derive_cognitive_feelings
  - tick 423: execute_parameterized_count_step
  - tick 424: execute_parameterized_count_step
  - tick 425: execute_parameterized_count_step
  - tick 426: write_digit_candidate
  - tick 427: punishment_feedback
  - tick 428: reread_wrong_candidate
  - tick 429: recompute_by_count_step
  - tick 430: recompute_by_count_step
  - tick 431: recompute_by_count_step
  - tick 432: replace_digit_candidate
  - tick 433: reward_feedback_after_revision
  - tick 434: reread_and_step_closure

### 随机同类: 1 + 4
- 题目: `1 + 4`
- 初次输出: `4`; 最终输出: `5`; corrected: `True`
- punishment: `{'digit': 4, 'punishment': 0.76}`
- reward_after_revision: `{'digit': 5, 'reward': 0.82}`
- count_step: `4`; revision_count_step: `4`
- tick trace:
  - tick 460: perceive_arithmetic_prompt
  - tick 461: recall_accumulated_operation_schema
  - tick 462: derive_cognitive_feelings
  - tick 463: execute_parameterized_count_step
  - tick 464: execute_parameterized_count_step
  - tick 465: execute_parameterized_count_step
  - tick 466: execute_parameterized_count_step
  - tick 467: write_digit_candidate
  - tick 468: punishment_feedback
  - tick 469: reread_wrong_candidate
  - tick 470: recompute_by_count_step
  - tick 471: recompute_by_count_step
  - tick 472: recompute_by_count_step
  - tick 473: recompute_by_count_step
  - tick 474: replace_digit_candidate
  - tick 475: reward_feedback_after_revision
  - tick 476: reread_and_step_closure

### 随机同类: 5 - 2
- 题目: `5 - 2`
- 初次输出: `3`; 最终输出: `3`; corrected: `False`
- punishment: `None`
- reward_after_revision: `None`
- count_step: `2`; revision_count_step: `0`
- tick trace:
  - tick 500: perceive_arithmetic_prompt
  - tick 501: recall_accumulated_operation_schema
  - tick 502: derive_cognitive_feelings
  - tick 503: execute_parameterized_count_step
  - tick 504: execute_parameterized_count_step
  - tick 505: write_digit_candidate
  - tick 506: reward_feedback
  - tick 507: reread_and_step_closure

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `loaded_math1_package`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `base_experience_retained`
- [x] `practice_events_added`
- [x] `feedback_events_added`
- [x] `reward_and_punishment_recorded`
- [x] `revision_events_recorded`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_answers_correct`
- [x] `slip_cases_start_wrong_then_correct`
- [x] `wrong_cases_have_punishment`
- [x] `revised_cases_have_reward`
- [x] `revised_cases_have_reread_recompute_replace`
- [x] `count_steps_equal_operand`
- [x] `revision_recompute_steps_equal_operand`
- [x] `uses_cognitive_feeling_factory`
- [x] `no_lookup_or_teacher_answer_terms`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-3 多 seed 随机题保持曲线: Math-2 已验证累计和错例修正, 下一步应扩大 seed、题目顺序和 slip 随机性, 观察 teacher-off 稳定率曲线。
