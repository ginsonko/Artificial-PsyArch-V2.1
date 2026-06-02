# APV2.1 Math-18 两位数除数试商调商

Math-18 验证 APV2.1 能否把除法经验扩展到两位数除数的局部估商、试商和调商: 早期允许估大/估小, 后期通过试乘比较、余数边界、奖惩反馈和经验累计逐渐稳定。

## 结论

- 总体验收: PASS
- seed: 182026
- teacher-off 局部试商题流: 80 题, 8 轮
- 调小 / 调大 / 零商位 / 高压力: 23 / 13 / 8 / 38
- 最终正确: 80/80
- 首次正确 / 提交正确: 46 / 63
- 修订次数 / 提交前 / 奖惩后: 34 / 17 / 17
- first-correct 前半/后半: 0.375 -> 0.775
- 第一轮/最后一轮 revision: 7 -> 1
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math18_two_digit_divisor_trial_adjust\math18_skill_experience_package_v18.json`
- 累计策略: `cumulative_skill_experience_two_digit_divisor_trial_adjust_only`
- 无查询表证据: teacher-off 阶段只输入局部题目本身, 经验包保存过程、反馈、修订和曲线。
- 边界: 本轮证明两位数除数局部试商调商积木, 还不宣称完整两位数除法竖式已经完成。

## 小白解释

这一步像孩子开始学两位数除法时练试商: 先猜一个商位, 乘回去看看大不大, 大了就调小, 剩下还够除就调大。

teacher-off 阶段只给局部题目, 不给正确商位或调商方向。经验包保存的是估商、试乘、比较、调商和反馈过程, 不是题目到结果的查询表。

如果通过, 说明 AP 能把完整技能拆成可学习积木, 并让估商调商这种小学生常见练习过程逐渐稳定。

它还不等于完整两位数除法竖式已经完成; 下一步才会把这个积木接入完整竖式链条。

## 它是怎么修的

提交前修订来自回读试乘、比较乘回结果和余数边界, 没有教师答案参与。

提交后修订来自惩罚反馈, feedback 的 answer_payload 为空, 只触发重跑试乘比较链和调商偏置。

## 哲学护栏
- 通用为主: Math-18 只新增两位数除数局部估商/试商/调商积木, 不新增完整除法求解器。
- all-SA: 局部数、除数、估商、乘回、比较、调商、认知感受、反馈和奖惩都作为状态场材料。
- soft bias: 调商来自乘回比较和余数边界的软偏置, 不是固定规则。
- teacher-off: 当前题目阶段零 state_items、零 action_biases、零 feedback; 奖惩只在提交后出现。
- practice curve: 早期允许估商过大/过小和惩罚反馈, 验收重点是首次正确率上升、修订减少和最终闭环。
- parameterized action: 行动参数保留 current_prefix、divisor、estimated_digit、trial_product、candidate_remainder、adjustment_direction。
- 经验包累计: v18 保存过程经验、调商、局部重算、反馈和曲线, 不保存按题目直接查结果的表。

## 后续小学数学规划
- Math-19: 两位数除数竖式除法 teacher-off 组合实验。
- Math-20: 两位数除数竖式随机保持曲线。
- 后续: 除法应用题、验算式书写、小数除法、分数和单位换算。

## Round 曲线

| Round | 题数 | 首次正确率 | 提交正确率 | 最终正确率 | 修订 | 反馈后修订 | 零商位 | 高压力 | 稳定度 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 0.3 | 0.3 | 1.0 | 7 | 7 | 1 | 6 | 0.2 |
| 2 | 10 | 0.3 | 0.3 | 1.0 | 7 | 7 | 1 | 6 | 0.31 |
| 3 | 10 | 0.4 | 0.9 | 1.0 | 6 | 1 | 1 | 5 | 0.42 |
| 4 | 10 | 0.5 | 0.9 | 1.0 | 5 | 1 | 1 | 5 | 0.53 |
| 5 | 10 | 0.6 | 0.9 | 1.0 | 4 | 1 | 1 | 4 | 0.64 |
| 6 | 10 | 0.8 | 1.0 | 1.0 | 2 | 0 | 1 | 2 | 0.75 |
| 7 | 10 | 0.8 | 1.0 | 1.0 | 2 | 0 | 1 | 6 | 0.86 |
| 8 | 10 | 0.9 | 1.0 | 1.0 | 1 | 0 | 1 | 4 | 0.97 |

## 典型随机题
### R1: local 869 / 89
- 最终: 商位 `9`, 余数 `68`
- first / submit / final: `{'digit': 9, 'remainder': 68, 'product': 801, 'relation': 'closed'}` / `{'digit': 9, 'remainder': 68}` / `{'digit': 9, 'remainder': 68}`
- category / source / reason: `ordinary_remainder` / `none` / `over_estimated_digit_product_too_large`
- tick trace:
  - tick 9000: perceive_two_digit_divisor_trial_prompt
  - tick 9001: recall_retained_division_trial_adjust_bricks
  - tick 9002: estimate_quotient_digit
  - tick 9003: trial_multiply_estimated_digit
  - tick 9004: compare_trial_product_to_prefix
  - tick 9005: check_trial_remainder_boundary
  - tick 9006: derive_trial_adjust_cognitive_feelings
  - tick 9007: submit_trial_adjust_digit
  - tick 9008: reward_feedback

### R1: local 391 / 58
- 最终: 商位 `6`, 余数 `43`
- first / submit / final: `{'digit': 5, 'remainder': 101, 'product': 290, 'relation': 'remainder_still_contains_divisor'}` / `{'digit': 5, 'remainder': 101}` / `{'digit': 6, 'remainder': 43}`
- category / source / reason: `under_estimate_adjust_up` / `post_feedback_punishment` / `under_estimated_digit_remainder_still_contains_divisor`
- tick trace:
  - tick 9095: perceive_two_digit_divisor_trial_prompt
  - tick 9096: recall_retained_division_trial_adjust_bricks
  - tick 9097: estimate_quotient_digit
  - tick 9098: trial_multiply_estimated_digit
  - tick 9099: compare_trial_product_to_prefix
  - tick 9100: check_trial_remainder_boundary
  - tick 9101: derive_trial_adjust_cognitive_feelings
  - tick 9102: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 9103: submit_trial_adjust_digit
  - tick 9104: punishment_feedback
  - tick 9105: derive_post_feedback_trial_adjust_feelings
  - tick 9106: rerun_trial_multiply_compare_after_feedback
  - tick 9107: adjust_trial_quotient_digit_after_feedback
  - tick 9108: reward_feedback_after_revision

### R1: local 95 / 72
- 最终: 商位 `1`, 余数 `23`
- first / submit / final: `{'digit': 2, 'remainder': -49, 'product': 144, 'relation': 'product_too_large'}` / `{'digit': 2, 'remainder': -49}` / `{'digit': 1, 'remainder': 23}`
- category / source / reason: `over_estimate_adjust_down` / `post_feedback_punishment` / `over_estimated_digit_product_too_large`
- tick trace:
  - tick 9190: perceive_two_digit_divisor_trial_prompt
  - tick 9191: recall_retained_division_trial_adjust_bricks
  - tick 9192: estimate_quotient_digit
  - tick 9193: trial_multiply_estimated_digit
  - tick 9194: compare_trial_product_to_prefix
  - tick 9195: check_trial_remainder_boundary
  - tick 9196: derive_trial_adjust_cognitive_feelings
  - tick 9197: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 9198: submit_trial_adjust_digit
  - tick 9199: punishment_feedback
  - tick 9200: derive_post_feedback_trial_adjust_feelings
  - tick 9201: rerun_trial_multiply_compare_after_feedback
  - tick 9202: adjust_trial_quotient_digit_after_feedback
  - tick 9203: reward_feedback_after_revision

### R1: local 763 / 97
- 最终: 商位 `7`, 余数 `84`
- first / submit / final: `{'digit': 6, 'remainder': 181, 'product': 582, 'relation': 'remainder_still_contains_divisor'}` / `{'digit': 6, 'remainder': 181}` / `{'digit': 7, 'remainder': 84}`
- category / source / reason: `under_estimate_adjust_up` / `post_feedback_punishment` / `under_estimated_digit_remainder_still_contains_divisor`
- tick trace:
  - tick 9285: perceive_two_digit_divisor_trial_prompt
  - tick 9286: recall_retained_division_trial_adjust_bricks
  - tick 9287: estimate_quotient_digit
  - tick 9288: trial_multiply_estimated_digit
  - tick 9289: compare_trial_product_to_prefix
  - tick 9290: check_trial_remainder_boundary
  - tick 9291: derive_trial_adjust_cognitive_feelings
  - tick 9292: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 9293: submit_trial_adjust_digit
  - tick 9294: punishment_feedback
  - tick 9295: derive_post_feedback_trial_adjust_feelings
  - tick 9296: rerun_trial_multiply_compare_after_feedback
  - tick 9297: adjust_trial_quotient_digit_after_feedback
  - tick 9298: reward_feedback_after_revision

### R1: local 593 / 85
- 最终: 商位 `6`, 余数 `83`
- first / submit / final: `{'digit': 7, 'remainder': -2, 'product': 595, 'relation': 'product_too_large'}` / `{'digit': 7, 'remainder': -2}` / `{'digit': 6, 'remainder': 83}`
- category / source / reason: `boundary_high_pressure` / `post_feedback_punishment` / `over_estimated_digit_product_too_large`
- tick trace:
  - tick 9380: perceive_two_digit_divisor_trial_prompt
  - tick 9381: recall_retained_division_trial_adjust_bricks
  - tick 9382: estimate_quotient_digit
  - tick 9383: trial_multiply_estimated_digit
  - tick 9384: compare_trial_product_to_prefix
  - tick 9385: check_trial_remainder_boundary
  - tick 9386: derive_trial_adjust_cognitive_feelings
  - tick 9387: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 9388: submit_trial_adjust_digit
  - tick 9389: punishment_feedback
  - tick 9390: derive_post_feedback_trial_adjust_feelings
  - tick 9391: rerun_trial_multiply_compare_after_feedback
  - tick 9392: adjust_trial_quotient_digit_after_feedback
  - tick 9393: reward_feedback_after_revision

### R1: local 518 / 64
- 最终: 商位 `8`, 余数 `6`
- first / submit / final: `{'digit': 9, 'remainder': -58, 'product': 576, 'relation': 'product_too_large'}` / `{'digit': 9, 'remainder': -58}` / `{'digit': 8, 'remainder': 6}`
- category / source / reason: `over_estimate_adjust_down` / `post_feedback_punishment` / `over_estimated_digit_product_too_large`
- tick trace:
  - tick 9475: perceive_two_digit_divisor_trial_prompt
  - tick 9476: recall_retained_division_trial_adjust_bricks
  - tick 9477: estimate_quotient_digit
  - tick 9478: trial_multiply_estimated_digit
  - tick 9479: compare_trial_product_to_prefix
  - tick 9480: check_trial_remainder_boundary
  - tick 9481: derive_trial_adjust_cognitive_feelings
  - tick 9482: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 9483: submit_trial_adjust_digit
  - tick 9484: punishment_feedback
  - tick 9485: derive_post_feedback_trial_adjust_feelings
  - tick 9486: rerun_trial_multiply_compare_after_feedback
  - tick 9487: adjust_trial_quotient_digit_after_feedback
  - tick 9488: reward_feedback_after_revision

### R1: local 570 / 95
- 最终: 商位 `6`, 余数 `0`
- first / submit / final: `{'digit': 7, 'remainder': -95, 'product': 665, 'relation': 'product_too_large'}` / `{'digit': 7, 'remainder': -95}` / `{'digit': 6, 'remainder': 0}`
- category / source / reason: `exact` / `post_feedback_punishment` / `over_estimated_digit_product_too_large`
- tick trace:
  - tick 9570: perceive_two_digit_divisor_trial_prompt
  - tick 9571: recall_retained_division_trial_adjust_bricks
  - tick 9572: estimate_quotient_digit
  - tick 9573: trial_multiply_estimated_digit
  - tick 9574: compare_trial_product_to_prefix
  - tick 9575: check_trial_remainder_boundary
  - tick 9576: derive_trial_adjust_cognitive_feelings
  - tick 9577: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 9578: submit_trial_adjust_digit
  - tick 9579: punishment_feedback
  - tick 9580: derive_post_feedback_trial_adjust_feelings
  - tick 9581: rerun_trial_multiply_compare_after_feedback
  - tick 9582: adjust_trial_quotient_digit_after_feedback
  - tick 9583: reward_feedback_after_revision

### R1: local 240 / 81
- 最终: 商位 `2`, 余数 `78`
- first / submit / final: `{'digit': 3, 'remainder': -3, 'product': 243, 'relation': 'product_too_large'}` / `{'digit': 3, 'remainder': -3}` / `{'digit': 2, 'remainder': 78}`
- category / source / reason: `boundary_high_pressure` / `post_feedback_punishment` / `over_estimated_digit_product_too_large`
- tick trace:
  - tick 9665: perceive_two_digit_divisor_trial_prompt
  - tick 9666: recall_retained_division_trial_adjust_bricks
  - tick 9667: estimate_quotient_digit
  - tick 9668: trial_multiply_estimated_digit
  - tick 9669: compare_trial_product_to_prefix
  - tick 9670: check_trial_remainder_boundary
  - tick 9671: derive_trial_adjust_cognitive_feelings
  - tick 9672: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 9673: submit_trial_adjust_digit
  - tick 9674: punishment_feedback
  - tick 9675: derive_post_feedback_trial_adjust_feelings
  - tick 9676: rerun_trial_multiply_compare_after_feedback
  - tick 9677: adjust_trial_quotient_digit_after_feedback
  - tick 9678: reward_feedback_after_revision

### R1: local 378 / 45
- 最终: 商位 `8`, 余数 `18`
- first / submit / final: `{'digit': 8, 'remainder': 18, 'product': 360, 'relation': 'closed'}` / `{'digit': 8, 'remainder': 18}` / `{'digit': 8, 'remainder': 18}`
- category / source / reason: `ordinary_remainder` / `none` / `none`
- tick trace:
  - tick 9760: perceive_two_digit_divisor_trial_prompt
  - tick 9761: recall_retained_division_trial_adjust_bricks
  - tick 9762: estimate_quotient_digit
  - tick 9763: trial_multiply_estimated_digit
  - tick 9764: compare_trial_product_to_prefix
  - tick 9765: check_trial_remainder_boundary
  - tick 9766: derive_trial_adjust_cognitive_feelings
  - tick 9767: submit_trial_adjust_digit
  - tick 9768: reward_feedback

### R1: local 37 / 53
- 最终: 商位 `0`, 余数 `37`
- first / submit / final: `{'digit': 0, 'remainder': 37, 'product': 0, 'relation': 'closed'}` / `{'digit': 0, 'remainder': 37}` / `{'digit': 0, 'remainder': 37}`
- category / source / reason: `zero_digit` / `none` / `none`
- tick trace:
  - tick 9855: perceive_two_digit_divisor_trial_prompt
  - tick 9856: recall_retained_division_trial_adjust_bricks
  - tick 9857: estimate_quotient_digit
  - tick 9858: trial_multiply_estimated_digit
  - tick 9859: compare_trial_product_to_prefix
  - tick 9860: check_trial_remainder_boundary
  - tick 9861: derive_trial_adjust_cognitive_feelings
  - tick 9862: submit_trial_adjust_digit
  - tick 9863: reward_feedback

### R2: local 110 / 87
- 最终: 商位 `1`, 余数 `23`
- first / submit / final: `{'digit': 2, 'remainder': -64, 'product': 174, 'relation': 'product_too_large'}` / `{'digit': 2, 'remainder': -64}` / `{'digit': 1, 'remainder': 23}`
- category / source / reason: `over_estimate_adjust_down` / `post_feedback_punishment` / `over_estimated_digit_product_too_large`
- tick trace:
  - tick 9950: perceive_two_digit_divisor_trial_prompt
  - tick 9951: recall_retained_division_trial_adjust_bricks
  - tick 9952: estimate_quotient_digit
  - tick 9953: trial_multiply_estimated_digit
  - tick 9954: compare_trial_product_to_prefix
  - tick 9955: check_trial_remainder_boundary
  - tick 9956: derive_trial_adjust_cognitive_feelings
  - tick 9957: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 9958: submit_trial_adjust_digit
  - tick 9959: punishment_feedback
  - tick 9960: derive_post_feedback_trial_adjust_feelings
  - tick 9961: rerun_trial_multiply_compare_after_feedback
  - tick 9962: adjust_trial_quotient_digit_after_feedback
  - tick 9963: reward_feedback_after_revision

### R2: local 158 / 80
- 最终: 商位 `1`, 余数 `78`
- first / submit / final: `{'digit': 2, 'remainder': -2, 'product': 160, 'relation': 'product_too_large'}` / `{'digit': 2, 'remainder': -2}` / `{'digit': 1, 'remainder': 78}`
- category / source / reason: `boundary_high_pressure` / `post_feedback_punishment` / `over_estimated_digit_product_too_large`
- tick trace:
  - tick 10045: perceive_two_digit_divisor_trial_prompt
  - tick 10046: recall_retained_division_trial_adjust_bricks
  - tick 10047: estimate_quotient_digit
  - tick 10048: trial_multiply_estimated_digit
  - tick 10049: compare_trial_product_to_prefix
  - tick 10050: check_trial_remainder_boundary
  - tick 10051: derive_trial_adjust_cognitive_feelings
  - tick 10052: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 10053: submit_trial_adjust_digit
  - tick 10054: punishment_feedback
  - tick 10055: derive_post_feedback_trial_adjust_feelings
  - tick 10056: rerun_trial_multiply_compare_after_feedback
  - tick 10057: adjust_trial_quotient_digit_after_feedback
  - tick 10058: reward_feedback_after_revision

### R2: local 27 / 55
- 最终: 商位 `0`, 余数 `27`
- first / submit / final: `{'digit': 1, 'remainder': -28, 'product': 55, 'relation': 'product_too_large'}` / `{'digit': 1, 'remainder': -28}` / `{'digit': 0, 'remainder': 27}`
- category / source / reason: `zero_digit` / `post_feedback_punishment` / `over_estimated_digit_product_too_large`
- tick trace:
  - tick 10140: perceive_two_digit_divisor_trial_prompt
  - tick 10141: recall_retained_division_trial_adjust_bricks
  - tick 10142: estimate_quotient_digit
  - tick 10143: trial_multiply_estimated_digit
  - tick 10144: compare_trial_product_to_prefix
  - tick 10145: check_trial_remainder_boundary
  - tick 10146: derive_trial_adjust_cognitive_feelings
  - tick 10147: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 10148: submit_trial_adjust_digit
  - tick 10149: punishment_feedback
  - tick 10150: derive_post_feedback_trial_adjust_feelings
  - tick 10151: rerun_trial_multiply_compare_after_feedback
  - tick 10152: adjust_trial_quotient_digit_after_feedback
  - tick 10153: reward_feedback_after_revision

### R2: local 555 / 58
- 最终: 商位 `9`, 余数 `33`
- first / submit / final: `{'digit': 8, 'remainder': 91, 'product': 464, 'relation': 'remainder_still_contains_divisor'}` / `{'digit': 8, 'remainder': 91}` / `{'digit': 9, 'remainder': 33}`
- category / source / reason: `under_estimate_adjust_up` / `post_feedback_punishment` / `under_estimated_digit_remainder_still_contains_divisor`
- tick trace:
  - tick 10235: perceive_two_digit_divisor_trial_prompt
  - tick 10236: recall_retained_division_trial_adjust_bricks
  - tick 10237: estimate_quotient_digit
  - tick 10238: trial_multiply_estimated_digit
  - tick 10239: compare_trial_product_to_prefix
  - tick 10240: check_trial_remainder_boundary
  - tick 10241: derive_trial_adjust_cognitive_feelings
  - tick 10242: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 10243: submit_trial_adjust_digit
  - tick 10244: punishment_feedback
  - tick 10245: derive_post_feedback_trial_adjust_feelings
  - tick 10246: rerun_trial_multiply_compare_after_feedback
  - tick 10247: adjust_trial_quotient_digit_after_feedback
  - tick 10248: reward_feedback_after_revision

### R2: local 308 / 44
- 最终: 商位 `7`, 余数 `0`
- first / submit / final: `{'digit': 8, 'remainder': -44, 'product': 352, 'relation': 'product_too_large'}` / `{'digit': 8, 'remainder': -44}` / `{'digit': 7, 'remainder': 0}`
- category / source / reason: `exact` / `post_feedback_punishment` / `over_estimated_digit_product_too_large`
- tick trace:
  - tick 10330: perceive_two_digit_divisor_trial_prompt
  - tick 10331: recall_retained_division_trial_adjust_bricks
  - tick 10332: estimate_quotient_digit
  - tick 10333: trial_multiply_estimated_digit
  - tick 10334: compare_trial_product_to_prefix
  - tick 10335: check_trial_remainder_boundary
  - tick 10336: derive_trial_adjust_cognitive_feelings
  - tick 10337: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 10338: submit_trial_adjust_digit
  - tick 10339: punishment_feedback
  - tick 10340: derive_post_feedback_trial_adjust_feelings
  - tick 10341: rerun_trial_multiply_compare_after_feedback
  - tick 10342: adjust_trial_quotient_digit_after_feedback
  - tick 10343: reward_feedback_after_revision

### R2: local 364 / 84
- 最终: 商位 `4`, 余数 `28`
- first / submit / final: `{'digit': 3, 'remainder': 112, 'product': 252, 'relation': 'remainder_still_contains_divisor'}` / `{'digit': 3, 'remainder': 112}` / `{'digit': 4, 'remainder': 28}`
- category / source / reason: `ordinary_remainder` / `post_feedback_punishment` / `under_estimated_digit_remainder_still_contains_divisor`
- tick trace:
  - tick 10425: perceive_two_digit_divisor_trial_prompt
  - tick 10426: recall_retained_division_trial_adjust_bricks
  - tick 10427: estimate_quotient_digit
  - tick 10428: trial_multiply_estimated_digit
  - tick 10429: compare_trial_product_to_prefix
  - tick 10430: check_trial_remainder_boundary
  - tick 10431: derive_trial_adjust_cognitive_feelings
  - tick 10432: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 10433: submit_trial_adjust_digit
  - tick 10434: punishment_feedback
  - tick 10435: derive_post_feedback_trial_adjust_feelings
  - tick 10436: rerun_trial_multiply_compare_after_feedback
  - tick 10437: adjust_trial_quotient_digit_after_feedback
  - tick 10438: reward_feedback_after_revision

## 累计摘要

```json
{
  "practice_count": 80,
  "first_correct_count": 46,
  "first_correct_rate": 0.575,
  "submitted_correct_count": 63,
  "submitted_correct_rate": 0.7875,
  "final_correct_count": 80,
  "final_correct_rate": 1.0,
  "estimate_event_count": 80,
  "trial_product_event_count": 160,
  "comparison_event_count": 160,
  "adjustment_event_count": 34,
  "remainder_boundary_event_count": 160,
  "local_recompute_count": 34,
  "revision_count": 34,
  "feedback_count": 97,
  "reward_count": 80,
  "punishment_count": 17,
  "process_stability_event_count": 80,
  "retention_round_summary_count": 8,
  "inherited_event_count": 2057,
  "new_event_count": 927,
  "cumulative_event_count": 2984
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `landing_report_cold_save_exists`
- [x] `loaded_math17_package`
- [x] `source_is_math17_v17`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `case_count`
- [x] `new_random_prompts`
- [x] `category_coverage`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `early_errors_present`
- [x] `first_correct_rate_improves`
- [x] `revision_count_decreases`
- [x] `pre_submit_revision_recorded`
- [x] `post_feedback_revision_recorded`
- [x] `local_recompute_recorded`
- [x] `trial_process_recorded`
- [x] `reward_and_punishment_recorded`
- [x] `all_cases_have_required_trace`
- [x] `corrected_cases_have_recompute_trace`
- [x] `uses_cognitive_feeling_factory`
- [x] `package_has_no_forbidden_terms`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-19: Math-18 若通过, 两位数除数最关键的局部试商调商积木就具备了过程证据, 下一步适合接入完整两位数除法竖式。
