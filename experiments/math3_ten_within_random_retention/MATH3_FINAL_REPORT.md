# APV2.1 Math-3 十以内随机保持曲线与累计经验包

Math-3 验证十以内无进位/无借位加减可以在多 seed 随机练习中累计经验, 通过奖惩反馈和回读重算修订逐步提高初次正确率。

## 结论

- 总体验收: PASS
- 练习题: 40
- 最终正确: 40/40
- 初次正确率: 0.65 -> 0.95
- 修订次数: 8
- reward_count/punishment_count: 40/8
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math3_ten_within_random_retention\math3_skill_experience_package_v3.json`
- 累计策略: `cumulative_skill_experience_process_feedback_revision_retention_only`
- 边界: 本轮不是完整小学数学, 只是十以内无进位/无借位的随机保持和经验累计。

## 小白解释

这一步像小孩做越来越多十以内练习题: 新学会 6、7、8、9 和它们的顺序, 然后随机练习。做对会被奖励, 做错会被惩罚, 再自己回看、重新数、改正。

经验包保存的是数字积木、顺序边、数步过程、奖惩反馈和修订过程, 不是题目到答案的查表。

## 哲学护栏
- 通用为主: 十以内题仍由 digit block + successor/predecessor + count_step 完成, 不改 AP core。
- all-SA: 数字、顺序、行动、奖励、惩罚、违和、不确定、步骤闭合都可作为状态场材料。
- soft bias: 奖惩写入经验, 只塑形未来行动倾向, 不直接替换答案。
- teacher-off: 随机练习阶段零 state_items、零 action_biases、零 feedback; 反馈只在行动后出现。
- parameterized action: count_step/write_digit/replace_digit 保留参数。
- persistence boundary: v3 累计包追加数字积木、顺序关系、过程、反馈和修订经验, 不保存题库答案。

## 保持曲线
- round 1: first_correct_rate=0.5, final_correct_rate=1.0, revisions=5, seed=331
- round 2: first_correct_rate=0.8, final_correct_rate=1.0, revisions=2, seed=332
- round 3: first_correct_rate=0.9, final_correct_rate=1.0, revisions=1, seed=333
- round 4: first_correct_rate=1.0, final_correct_rate=1.0, revisions=0, seed=334

## 累计摘要

```json
{
  "practice_count": 40,
  "first_correct_count": 32,
  "first_correct_rate": 0.8,
  "final_correct_count": 40,
  "final_correct_rate": 1.0,
  "feedback_count": 48,
  "reward_count": 40,
  "punishment_count": 8,
  "revision_count": 8,
  "digit_extension_count": 4,
  "relation_extension_count": 4,
  "inherited_event_count": 32,
  "new_event_count": 104,
  "cumulative_event_count": 136
}
```

## 典型题目
### 1 + 7
- round: `1`; seed: `331`
- first: `9`; final: `8`; corrected: `True`
- count_step: `7`; revision_count_step: `7`
- tick trace:
  - tick 500: perceive_arithmetic_prompt
  - tick 501: recall_ten_within_operation_schema
  - tick 502: derive_cognitive_feelings
  - tick 503: execute_parameterized_count_step
  - tick 504: execute_parameterized_count_step
  - tick 505: execute_parameterized_count_step
  - tick 506: execute_parameterized_count_step
  - tick 507: execute_parameterized_count_step
  - tick 508: execute_parameterized_count_step
  - tick 509: execute_parameterized_count_step
  - tick 510: write_digit_candidate
  - tick 511: punishment_feedback

### 5 + 4
- round: `1`; seed: `331`
- first: `9`; final: `9`; corrected: `False`
- count_step: `4`; revision_count_step: `0`
- tick trace:
  - tick 530: perceive_arithmetic_prompt
  - tick 531: recall_ten_within_operation_schema
  - tick 532: derive_cognitive_feelings
  - tick 533: execute_parameterized_count_step
  - tick 534: execute_parameterized_count_step
  - tick 535: execute_parameterized_count_step
  - tick 536: execute_parameterized_count_step
  - tick 537: write_digit_candidate
  - tick 538: reward_feedback
  - tick 539: reread_and_step_closure

### 6 - 6
- round: `1`; seed: `331`
- first: `1`; final: `0`; corrected: `True`
- count_step: `6`; revision_count_step: `6`
- tick trace:
  - tick 560: perceive_arithmetic_prompt
  - tick 561: recall_ten_within_operation_schema
  - tick 562: derive_cognitive_feelings
  - tick 563: execute_parameterized_count_step
  - tick 564: execute_parameterized_count_step
  - tick 565: execute_parameterized_count_step
  - tick 566: execute_parameterized_count_step
  - tick 567: execute_parameterized_count_step
  - tick 568: execute_parameterized_count_step
  - tick 569: write_digit_candidate
  - tick 570: punishment_feedback
  - tick 571: reread_wrong_candidate

### 9 - 6
- round: `1`; seed: `331`
- first: `3`; final: `3`; corrected: `False`
- count_step: `6`; revision_count_step: `0`
- tick trace:
  - tick 590: perceive_arithmetic_prompt
  - tick 591: recall_ten_within_operation_schema
  - tick 592: derive_cognitive_feelings
  - tick 593: execute_parameterized_count_step
  - tick 594: execute_parameterized_count_step
  - tick 595: execute_parameterized_count_step
  - tick 596: execute_parameterized_count_step
  - tick 597: execute_parameterized_count_step
  - tick 598: execute_parameterized_count_step
  - tick 599: write_digit_candidate
  - tick 600: reward_feedback
  - tick 601: reread_and_step_closure

### 8 + 1
- round: `1`; seed: `331`
- first: `8`; final: `9`; corrected: `True`
- count_step: `1`; revision_count_step: `1`
- tick trace:
  - tick 620: perceive_arithmetic_prompt
  - tick 621: recall_ten_within_operation_schema
  - tick 622: derive_cognitive_feelings
  - tick 623: execute_parameterized_count_step
  - tick 624: write_digit_candidate
  - tick 625: punishment_feedback
  - tick 626: reread_wrong_candidate
  - tick 627: recompute_by_count_step
  - tick 628: replace_digit_candidate
  - tick 629: reward_feedback_after_revision
  - tick 630: reread_and_step_closure

### 9 - 5
- round: `1`; seed: `331`
- first: `4`; final: `4`; corrected: `False`
- count_step: `5`; revision_count_step: `0`
- tick trace:
  - tick 650: perceive_arithmetic_prompt
  - tick 651: recall_ten_within_operation_schema
  - tick 652: derive_cognitive_feelings
  - tick 653: execute_parameterized_count_step
  - tick 654: execute_parameterized_count_step
  - tick 655: execute_parameterized_count_step
  - tick 656: execute_parameterized_count_step
  - tick 657: execute_parameterized_count_step
  - tick 658: write_digit_candidate
  - tick 659: reward_feedback
  - tick 660: reread_and_step_closure

### 8 - 3
- round: `1`; seed: `331`
- first: `6`; final: `5`; corrected: `True`
- count_step: `3`; revision_count_step: `3`
- tick trace:
  - tick 680: perceive_arithmetic_prompt
  - tick 681: recall_ten_within_operation_schema
  - tick 682: derive_cognitive_feelings
  - tick 683: execute_parameterized_count_step
  - tick 684: execute_parameterized_count_step
  - tick 685: execute_parameterized_count_step
  - tick 686: write_digit_candidate
  - tick 687: punishment_feedback
  - tick 688: reread_wrong_candidate
  - tick 689: recompute_by_count_step
  - tick 690: recompute_by_count_step
  - tick 691: recompute_by_count_step

### 5 - 4
- round: `1`; seed: `331`
- first: `1`; final: `1`; corrected: `False`
- count_step: `4`; revision_count_step: `0`
- tick trace:
  - tick 710: perceive_arithmetic_prompt
  - tick 711: recall_ten_within_operation_schema
  - tick 712: derive_cognitive_feelings
  - tick 713: execute_parameterized_count_step
  - tick 714: execute_parameterized_count_step
  - tick 715: execute_parameterized_count_step
  - tick 716: execute_parameterized_count_step
  - tick 717: write_digit_candidate
  - tick 718: reward_feedback
  - tick 719: reread_and_step_closure

### 1 - 1
- round: `1`; seed: `331`
- first: `1`; final: `0`; corrected: `True`
- count_step: `1`; revision_count_step: `1`
- tick trace:
  - tick 740: perceive_arithmetic_prompt
  - tick 741: recall_ten_within_operation_schema
  - tick 742: derive_cognitive_feelings
  - tick 743: execute_parameterized_count_step
  - tick 744: write_digit_candidate
  - tick 745: punishment_feedback
  - tick 746: reread_wrong_candidate
  - tick 747: recompute_by_count_step
  - tick 748: replace_digit_candidate
  - tick 749: reward_feedback_after_revision
  - tick 750: reread_and_step_closure

### 8 - 8
- round: `1`; seed: `331`
- first: `0`; final: `0`; corrected: `False`
- count_step: `8`; revision_count_step: `0`
- tick trace:
  - tick 770: perceive_arithmetic_prompt
  - tick 771: recall_ten_within_operation_schema
  - tick 772: derive_cognitive_feelings
  - tick 773: execute_parameterized_count_step
  - tick 774: execute_parameterized_count_step
  - tick 775: execute_parameterized_count_step
  - tick 776: execute_parameterized_count_step
  - tick 777: execute_parameterized_count_step
  - tick 778: execute_parameterized_count_step
  - tick 779: execute_parameterized_count_step
  - tick 780: execute_parameterized_count_step
  - tick 781: write_digit_candidate

### 8 + 1
- round: `2`; seed: `332`
- first: `9`; final: `9`; corrected: `False`
- count_step: `1`; revision_count_step: `0`
- tick trace:
  - tick 800: perceive_arithmetic_prompt
  - tick 801: recall_ten_within_operation_schema
  - tick 802: derive_cognitive_feelings
  - tick 803: execute_parameterized_count_step
  - tick 804: write_digit_candidate
  - tick 805: reward_feedback
  - tick 806: reread_and_step_closure

### 6 - 1
- round: `2`; seed: `332`
- first: `6`; final: `5`; corrected: `True`
- count_step: `1`; revision_count_step: `1`
- tick trace:
  - tick 830: perceive_arithmetic_prompt
  - tick 831: recall_ten_within_operation_schema
  - tick 832: derive_cognitive_feelings
  - tick 833: execute_parameterized_count_step
  - tick 834: write_digit_candidate
  - tick 835: punishment_feedback
  - tick 836: reread_wrong_candidate
  - tick 837: recompute_by_count_step
  - tick 838: replace_digit_candidate
  - tick 839: reward_feedback_after_revision
  - tick 840: reread_and_step_closure

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `loaded_math2_package`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `digit_extension_events_added`
- [x] `relation_extension_events_added`
- [x] `ten_digit_edges_available`
- [x] `round_count_and_case_count`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_answers_correct`
- [x] `reward_and_punishment_recorded`
- [x] `revision_events_recorded`
- [x] `slip_cases_start_wrong_then_correct`
- [x] `wrong_cases_have_punishment`
- [x] `revised_cases_have_reward`
- [x] `revised_cases_have_reread_recompute_replace`
- [x] `count_steps_equal_operand`
- [x] `revision_recompute_steps_equal_operand`
- [x] `uses_six_to_nine_cases`
- [x] `first_correct_rate_improves`
- [x] `uses_cognitive_feeling_factory`
- [x] `no_lookup_or_teacher_answer_terms_in_package`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-4 逢十进一与不够借一: Math-3 若稳定通过, 下一步应把 carry/borrow 作为一等 SA 和带参行动接入, 为两位数竖式做准备。
