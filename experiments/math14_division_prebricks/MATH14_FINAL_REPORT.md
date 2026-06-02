# APV2.1 Math-14 除法前置积木

Math-14 验证 APV2.1 能否在 teacher-off 除法题流中形成除法前置积木: 平均分、包含除、重复减法、乘法反向验证、余数边界和可审计修订。

## 结论

- 总体验收: PASS
- seed: 142026
- teacher-off 除法前置题: 50/50
- 整除题 / 余数题: 24 / 26
- 首次正确 / 提交正确 / 最终正确: 20 / 40 / 50
- 提交前自修: 20
- 奖惩后修订: 10
- repeated subtraction / reverse check / remainder boundary: 50 / 100 / 100
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math14_division_prebricks\math14_skill_experience_package_v14.json`
- 累计策略: `cumulative_skill_experience_division_prebricks_only`
- 边界: 本轮证明除法前置积木, 还不宣称完整除法竖式。

## 小白解释

这一步不是直接教完整除法竖式, 而是先让它学会除法要用的积木: 分组、反复减、用乘法倒回来验算、判断余数是不是小于除数。

有些题在提交前就会回读候选, 发现反向乘法或余数边界不对, 于是自己替换候选; 另一些题会先提交, 只收到错误惩罚, 再回读和重复减法重算后修订。

teacher-off 阶段只给题目本身, 不给商、余数或下一步动作。经验包保存的是分组、重复减法、验算、修订和奖惩过程, 不是除法答案表。

如果通过, 说明 AP 已经有了通往竖式除法的基础过程材料, 并且能区分提交前自检修订和提交后奖惩修订。

它还不证明完整除法竖式、小数除法、分数、应用题或开放世界数学已经完成。

## 哲学护栏
- 通用为主: Math-14 只新增除法前置积木, 不新增除法答案器。
- all-SA: 题目、候选商、候选余数、重复减法、反向乘法检查、认知感受、行动反馈和奖惩都作为状态场材料。
- soft bias: 候选与修订来自过程证据和奖惩后的软后继偏置, 不是固定规则。
- teacher-off: 当前题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后进入状态池。
- parameterized action: division_grouping、repeat_subtract、reverse_multiply、check_remainder、replace_candidate 都保留参数。
- revision audit: pre_submit_revision 表示提交前自检修订; post_feedback_revision 表示提交后奖惩触发修订。
- 无答案表: v14 保存过程、反馈、修订和曲线, 不保存可按题目查最终答案的表。

## 后续小学数学规划
- Math-15: 一位数除两位/三位的竖式雏形, 复用 Math-14 的反向乘法和余数边界积木。
- Math-16: 除法随机保持曲线, 验证 teacher-off 题流中是否越练越稳。
- 后续: 小数、分数、单位换算、应用题阅读和过程纠错。

## Round 曲线

| Round | 题数 | 首次正确率 | 提交正确率 | 最终正确率 | 提交前自修 | 奖惩后修订 | 余数题 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 0.4 | 0.8 | 1.0 | 4 | 2 | 4 |
| 2 | 10 | 0.4 | 0.8 | 1.0 | 4 | 2 | 5 |
| 3 | 10 | 0.4 | 0.8 | 1.0 | 4 | 2 | 6 |
| 4 | 10 | 0.4 | 0.8 | 1.0 | 4 | 2 | 6 |
| 5 | 10 | 0.4 | 0.8 | 1.0 | 4 | 2 | 5 |

## 典型随机题
### R1: 48 / 5
- 最终: `48 / 5 = 9 r 3`
- first / submit / final: `{'quotient': 10, 'remainder': 0}` / `{'quotient': 9, 'remainder': 3}` / `{'quotient': 9, 'remainder': 3}`
- 修订来源: `pre_submit_self_check`; slip: `rounded_up_remainder_slip`
- tick trace:
  - tick 3200: perceive_division_prompt
  - tick 3201: recall_division_prebrick_candidates
  - tick 3202: run_grouping_or_contained_division
  - tick 3203: action_feedback_enter_state_field
  - tick 3204: successor_bias_recall_next_division_action
  - tick 3205: write_division_candidate
  - tick 3206: action_feedback_enter_state_field
  - tick 3207: successor_bias_recall_next_division_action
  - tick 3208: reread_division_candidate
  - tick 3209: derive_cognitive_feelings
  - tick 3210: reverse_multiply_candidate
  - tick 3211: check_remainder_boundary
  - tick 3212: replace_division_candidate_before_submit
  - tick 3213: action_feedback_enter_state_field
  - tick 3214: successor_bias_recall_next_division_action
  - tick 3215: submit_division_answer
  - tick 3216: reward_feedback

### R1: 36 / 3
- 最终: `36 / 3 = 12`
- first / submit / final: `{'quotient': 11, 'remainder': 3}` / `{'quotient': 12, 'remainder': 0}` / `{'quotient': 12, 'remainder': 0}`
- 修订来源: `pre_submit_self_check`; slip: `under_count_exact_division_slip`
- tick trace:
  - tick 3290: perceive_division_prompt
  - tick 3291: recall_division_prebrick_candidates
  - tick 3292: run_grouping_or_contained_division
  - tick 3293: action_feedback_enter_state_field
  - tick 3294: successor_bias_recall_next_division_action
  - tick 3295: write_division_candidate
  - tick 3296: action_feedback_enter_state_field
  - tick 3297: successor_bias_recall_next_division_action
  - tick 3298: reread_division_candidate
  - tick 3299: derive_cognitive_feelings
  - tick 3300: reverse_multiply_candidate
  - tick 3301: check_remainder_boundary
  - tick 3302: replace_division_candidate_before_submit
  - tick 3303: action_feedback_enter_state_field
  - tick 3304: successor_bias_recall_next_division_action
  - tick 3305: submit_division_answer
  - tick 3306: reward_feedback

### R1: 31 / 4
- 最终: `31 / 4 = 7 r 3`
- first / submit / final: `{'quotient': 8, 'remainder': 0}` / `{'quotient': 8, 'remainder': 0}` / `{'quotient': 7, 'remainder': 3}`
- 修订来源: `post_feedback_punishment`; slip: `rounded_up_remainder_slip`
- tick trace:
  - tick 3380: perceive_division_prompt
  - tick 3381: recall_division_prebrick_candidates
  - tick 3382: run_grouping_or_contained_division
  - tick 3383: action_feedback_enter_state_field
  - tick 3384: successor_bias_recall_next_division_action
  - tick 3385: write_division_candidate
  - tick 3386: action_feedback_enter_state_field
  - tick 3387: successor_bias_recall_next_division_action
  - tick 3388: reread_division_candidate
  - tick 3389: derive_cognitive_feelings
  - tick 3390: reverse_multiply_candidate
  - tick 3391: check_remainder_boundary
  - tick 3392: submit_division_answer
  - tick 3393: punishment_feedback
  - tick 3394: derive_post_feedback_cognitive_feelings
  - tick 3395: rerun_repeated_subtraction_after_feedback
  - tick 3396: replace_division_candidate_after_feedback
  - tick 3397: reward_feedback_after_revision

### R1: 56 / 4
- 最终: `56 / 4 = 14`
- first / submit / final: `{'quotient': 14, 'remainder': 0}` / `{'quotient': 14, 'remainder': 0}` / `{'quotient': 14, 'remainder': 0}`
- 修订来源: `none`; slip: `none`
- tick trace:
  - tick 3470: perceive_division_prompt
  - tick 3471: recall_division_prebrick_candidates
  - tick 3472: run_grouping_or_contained_division
  - tick 3473: action_feedback_enter_state_field
  - tick 3474: successor_bias_recall_next_division_action
  - tick 3475: write_division_candidate
  - tick 3476: action_feedback_enter_state_field
  - tick 3477: successor_bias_recall_next_division_action
  - tick 3478: reread_division_candidate
  - tick 3479: derive_cognitive_feelings
  - tick 3480: reverse_multiply_candidate
  - tick 3481: check_remainder_boundary
  - tick 3482: submit_division_answer
  - tick 3483: reward_feedback

### R1: 116 / 7
- 最终: `116 / 7 = 16 r 4`
- first / submit / final: `{'quotient': 16, 'remainder': 4}` / `{'quotient': 16, 'remainder': 4}` / `{'quotient': 16, 'remainder': 4}`
- 修订来源: `none`; slip: `none`
- tick trace:
  - tick 3560: perceive_division_prompt
  - tick 3561: recall_division_prebrick_candidates
  - tick 3562: run_grouping_or_contained_division
  - tick 3563: action_feedback_enter_state_field
  - tick 3564: successor_bias_recall_next_division_action
  - tick 3565: write_division_candidate
  - tick 3566: action_feedback_enter_state_field
  - tick 3567: successor_bias_recall_next_division_action
  - tick 3568: reread_division_candidate
  - tick 3569: derive_cognitive_feelings
  - tick 3570: reverse_multiply_candidate
  - tick 3571: check_remainder_boundary
  - tick 3572: submit_division_answer
  - tick 3573: reward_feedback

### R1: 42 / 3
- 最终: `42 / 3 = 14`
- first / submit / final: `{'quotient': 14, 'remainder': 0}` / `{'quotient': 14, 'remainder': 0}` / `{'quotient': 14, 'remainder': 0}`
- 修订来源: `none`; slip: `none`
- tick trace:
  - tick 3650: perceive_division_prompt
  - tick 3651: recall_division_prebrick_candidates
  - tick 3652: run_grouping_or_contained_division
  - tick 3653: action_feedback_enter_state_field
  - tick 3654: successor_bias_recall_next_division_action
  - tick 3655: write_division_candidate
  - tick 3656: action_feedback_enter_state_field
  - tick 3657: successor_bias_recall_next_division_action
  - tick 3658: reread_division_candidate
  - tick 3659: derive_cognitive_feelings
  - tick 3660: reverse_multiply_candidate
  - tick 3661: check_remainder_boundary
  - tick 3662: submit_division_answer
  - tick 3663: reward_feedback

### R1: 192 / 8
- 最终: `192 / 8 = 24`
- first / submit / final: `{'quotient': 23, 'remainder': 8}` / `{'quotient': 23, 'remainder': 8}` / `{'quotient': 24, 'remainder': 0}`
- 修订来源: `post_feedback_punishment`; slip: `under_count_exact_division_slip`
- tick trace:
  - tick 3740: perceive_division_prompt
  - tick 3741: recall_division_prebrick_candidates
  - tick 3742: run_grouping_or_contained_division
  - tick 3743: action_feedback_enter_state_field
  - tick 3744: successor_bias_recall_next_division_action
  - tick 3745: write_division_candidate
  - tick 3746: action_feedback_enter_state_field
  - tick 3747: successor_bias_recall_next_division_action
  - tick 3748: reread_division_candidate
  - tick 3749: derive_cognitive_feelings
  - tick 3750: reverse_multiply_candidate
  - tick 3751: check_remainder_boundary
  - tick 3752: submit_division_answer
  - tick 3753: punishment_feedback
  - tick 3754: derive_post_feedback_cognitive_feelings
  - tick 3755: rerun_repeated_subtraction_after_feedback
  - tick 3756: replace_division_candidate_after_feedback
  - tick 3757: reward_feedback_after_revision

### R1: 75 / 8
- 最终: `75 / 8 = 9 r 3`
- first / submit / final: `{'quotient': 10, 'remainder': 0}` / `{'quotient': 9, 'remainder': 3}` / `{'quotient': 9, 'remainder': 3}`
- 修订来源: `pre_submit_self_check`; slip: `rounded_up_remainder_slip`
- tick trace:
  - tick 3830: perceive_division_prompt
  - tick 3831: recall_division_prebrick_candidates
  - tick 3832: run_grouping_or_contained_division
  - tick 3833: action_feedback_enter_state_field
  - tick 3834: successor_bias_recall_next_division_action
  - tick 3835: write_division_candidate
  - tick 3836: action_feedback_enter_state_field
  - tick 3837: successor_bias_recall_next_division_action
  - tick 3838: reread_division_candidate
  - tick 3839: derive_cognitive_feelings
  - tick 3840: reverse_multiply_candidate
  - tick 3841: check_remainder_boundary
  - tick 3842: replace_division_candidate_before_submit
  - tick 3843: action_feedback_enter_state_field
  - tick 3844: successor_bias_recall_next_division_action
  - tick 3845: submit_division_answer
  - tick 3846: reward_feedback

### R1: 12 / 2
- 最终: `12 / 2 = 6`
- first / submit / final: `{'quotient': 6, 'remainder': 0}` / `{'quotient': 6, 'remainder': 0}` / `{'quotient': 6, 'remainder': 0}`
- 修订来源: `none`; slip: `none`
- tick trace:
  - tick 3920: perceive_division_prompt
  - tick 3921: recall_division_prebrick_candidates
  - tick 3922: run_grouping_or_contained_division
  - tick 3923: action_feedback_enter_state_field
  - tick 3924: successor_bias_recall_next_division_action
  - tick 3925: write_division_candidate
  - tick 3926: action_feedback_enter_state_field
  - tick 3927: successor_bias_recall_next_division_action
  - tick 3928: reread_division_candidate
  - tick 3929: derive_cognitive_feelings
  - tick 3930: reverse_multiply_candidate
  - tick 3931: check_remainder_boundary
  - tick 3932: submit_division_answer
  - tick 3933: reward_feedback

### R1: 40 / 8
- 最终: `40 / 8 = 5`
- first / submit / final: `{'quotient': 4, 'remainder': 8}` / `{'quotient': 5, 'remainder': 0}` / `{'quotient': 5, 'remainder': 0}`
- 修订来源: `pre_submit_self_check`; slip: `under_count_exact_division_slip`
- tick trace:
  - tick 4010: perceive_division_prompt
  - tick 4011: recall_division_prebrick_candidates
  - tick 4012: run_grouping_or_contained_division
  - tick 4013: action_feedback_enter_state_field
  - tick 4014: successor_bias_recall_next_division_action
  - tick 4015: write_division_candidate
  - tick 4016: action_feedback_enter_state_field
  - tick 4017: successor_bias_recall_next_division_action
  - tick 4018: reread_division_candidate
  - tick 4019: derive_cognitive_feelings
  - tick 4020: reverse_multiply_candidate
  - tick 4021: check_remainder_boundary
  - tick 4022: replace_division_candidate_before_submit
  - tick 4023: action_feedback_enter_state_field
  - tick 4024: successor_bias_recall_next_division_action
  - tick 4025: submit_division_answer
  - tick 4026: reward_feedback

### R2: 84 / 4
- 最终: `84 / 4 = 21`
- first / submit / final: `{'quotient': 20, 'remainder': 4}` / `{'quotient': 20, 'remainder': 4}` / `{'quotient': 21, 'remainder': 0}`
- 修订来源: `post_feedback_punishment`; slip: `under_count_exact_division_slip`
- tick trace:
  - tick 4100: perceive_division_prompt
  - tick 4101: recall_division_prebrick_candidates
  - tick 4102: run_grouping_or_contained_division
  - tick 4103: action_feedback_enter_state_field
  - tick 4104: successor_bias_recall_next_division_action
  - tick 4105: write_division_candidate
  - tick 4106: action_feedback_enter_state_field
  - tick 4107: successor_bias_recall_next_division_action
  - tick 4108: reread_division_candidate
  - tick 4109: derive_cognitive_feelings
  - tick 4110: reverse_multiply_candidate
  - tick 4111: check_remainder_boundary
  - tick 4112: submit_division_answer
  - tick 4113: punishment_feedback
  - tick 4114: derive_post_feedback_cognitive_feelings
  - tick 4115: rerun_repeated_subtraction_after_feedback
  - tick 4116: replace_division_candidate_after_feedback
  - tick 4117: reward_feedback_after_revision

### R2: 86 / 9
- 最终: `86 / 9 = 9 r 5`
- first / submit / final: `{'quotient': 10, 'remainder': 0}` / `{'quotient': 9, 'remainder': 5}` / `{'quotient': 9, 'remainder': 5}`
- 修订来源: `pre_submit_self_check`; slip: `rounded_up_remainder_slip`
- tick trace:
  - tick 4190: perceive_division_prompt
  - tick 4191: recall_division_prebrick_candidates
  - tick 4192: run_grouping_or_contained_division
  - tick 4193: action_feedback_enter_state_field
  - tick 4194: successor_bias_recall_next_division_action
  - tick 4195: write_division_candidate
  - tick 4196: action_feedback_enter_state_field
  - tick 4197: successor_bias_recall_next_division_action
  - tick 4198: reread_division_candidate
  - tick 4199: derive_cognitive_feelings
  - tick 4200: reverse_multiply_candidate
  - tick 4201: check_remainder_boundary
  - tick 4202: replace_division_candidate_before_submit
  - tick 4203: action_feedback_enter_state_field
  - tick 4204: successor_bias_recall_next_division_action
  - tick 4205: submit_division_answer
  - tick 4206: reward_feedback

### R2: 132 / 7
- 最终: `132 / 7 = 18 r 6`
- first / submit / final: `{'quotient': 18, 'remainder': 6}` / `{'quotient': 18, 'remainder': 6}` / `{'quotient': 18, 'remainder': 6}`
- 修订来源: `none`; slip: `none`
- tick trace:
  - tick 4280: perceive_division_prompt
  - tick 4281: recall_division_prebrick_candidates
  - tick 4282: run_grouping_or_contained_division
  - tick 4283: action_feedback_enter_state_field
  - tick 4284: successor_bias_recall_next_division_action
  - tick 4285: write_division_candidate
  - tick 4286: action_feedback_enter_state_field
  - tick 4287: successor_bias_recall_next_division_action
  - tick 4288: reread_division_candidate
  - tick 4289: derive_cognitive_feelings
  - tick 4290: reverse_multiply_candidate
  - tick 4291: check_remainder_boundary
  - tick 4292: submit_division_answer
  - tick 4293: reward_feedback

### R2: 42 / 6
- 最终: `42 / 6 = 7`
- first / submit / final: `{'quotient': 7, 'remainder': 0}` / `{'quotient': 7, 'remainder': 0}` / `{'quotient': 7, 'remainder': 0}`
- 修订来源: `none`; slip: `none`
- tick trace:
  - tick 4370: perceive_division_prompt
  - tick 4371: recall_division_prebrick_candidates
  - tick 4372: run_grouping_or_contained_division
  - tick 4373: action_feedback_enter_state_field
  - tick 4374: successor_bias_recall_next_division_action
  - tick 4375: write_division_candidate
  - tick 4376: action_feedback_enter_state_field
  - tick 4377: successor_bias_recall_next_division_action
  - tick 4378: reread_division_candidate
  - tick 4379: derive_cognitive_feelings
  - tick 4380: reverse_multiply_candidate
  - tick 4381: check_remainder_boundary
  - tick 4382: submit_division_answer
  - tick 4383: reward_feedback

### R2: 88 / 8
- 最终: `88 / 8 = 11`
- first / submit / final: `{'quotient': 10, 'remainder': 8}` / `{'quotient': 11, 'remainder': 0}` / `{'quotient': 11, 'remainder': 0}`
- 修订来源: `pre_submit_self_check`; slip: `under_count_exact_division_slip`
- tick trace:
  - tick 4460: perceive_division_prompt
  - tick 4461: recall_division_prebrick_candidates
  - tick 4462: run_grouping_or_contained_division
  - tick 4463: action_feedback_enter_state_field
  - tick 4464: successor_bias_recall_next_division_action
  - tick 4465: write_division_candidate
  - tick 4466: action_feedback_enter_state_field
  - tick 4467: successor_bias_recall_next_division_action
  - tick 4468: reread_division_candidate
  - tick 4469: derive_cognitive_feelings
  - tick 4470: reverse_multiply_candidate
  - tick 4471: check_remainder_boundary
  - tick 4472: replace_division_candidate_before_submit
  - tick 4473: action_feedback_enter_state_field
  - tick 4474: successor_bias_recall_next_division_action
  - tick 4475: submit_division_answer
  - tick 4476: reward_feedback

### R2: 105 / 9
- 最终: `105 / 9 = 11 r 6`
- first / submit / final: `{'quotient': 12, 'remainder': 0}` / `{'quotient': 11, 'remainder': 6}` / `{'quotient': 11, 'remainder': 6}`
- 修订来源: `pre_submit_self_check`; slip: `rounded_up_remainder_slip`
- tick trace:
  - tick 4550: perceive_division_prompt
  - tick 4551: recall_division_prebrick_candidates
  - tick 4552: run_grouping_or_contained_division
  - tick 4553: action_feedback_enter_state_field
  - tick 4554: successor_bias_recall_next_division_action
  - tick 4555: write_division_candidate
  - tick 4556: action_feedback_enter_state_field
  - tick 4557: successor_bias_recall_next_division_action
  - tick 4558: reread_division_candidate
  - tick 4559: derive_cognitive_feelings
  - tick 4560: reverse_multiply_candidate
  - tick 4561: check_remainder_boundary
  - tick 4562: replace_division_candidate_before_submit
  - tick 4563: action_feedback_enter_state_field
  - tick 4564: successor_bias_recall_next_division_action
  - tick 4565: submit_division_answer
  - tick 4566: reward_feedback

## 累计摘要

```json
{
  "practice_count": 50,
  "first_correct_count": 20,
  "first_correct_rate": 0.4,
  "submitted_correct_count": 40,
  "submitted_correct_rate": 0.8,
  "final_correct_count": 50,
  "final_correct_rate": 1.0,
  "grouping_event_count": 50,
  "repeated_subtraction_event_count": 50,
  "reverse_multiplication_event_count": 100,
  "remainder_boundary_event_count": 100,
  "pre_submit_revision_count": 20,
  "post_feedback_revision_count": 10,
  "feedback_count": 60,
  "reward_count": 50,
  "punishment_count": 10,
  "process_stability_event_count": 0,
  "retention_round_summary_count": 5,
  "inherited_event_count": 498,
  "new_event_count": 445,
  "cumulative_event_count": 943
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `landing_report_cold_save_exists`
- [x] `loaded_math13_package`
- [x] `source_is_math13_v13`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `case_count`
- [x] `exact_and_remainder_cases_present`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `pre_submit_revision_recorded`
- [x] `post_feedback_revision_recorded`
- [x] `grouping_and_subtraction_recorded`
- [x] `reverse_and_remainder_checks_recorded`
- [x] `reward_and_punishment_recorded`
- [x] `all_cases_have_required_trace`
- [x] `pre_submit_revisions_have_self_check_trace`
- [x] `post_feedback_revisions_have_punishment_trace`
- [x] `second_half_first_correct_not_worse`
- [x] `uses_cognitive_feeling_factory`
- [x] `package_has_no_forbidden_terms`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-15: 除法前置积木通过后, 下一步适合组合成一位数除两位/三位竖式雏形, 继续保持无答案表、奖惩后置和参数化行动。
