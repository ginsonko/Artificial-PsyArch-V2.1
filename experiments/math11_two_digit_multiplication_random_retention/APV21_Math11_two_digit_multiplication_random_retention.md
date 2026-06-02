# APV2.1 Math-11 两位数乘法竖式随机保持曲线

Math-11 验证 APV2.1 的两位数乘法竖式技能能否在 teacher-off 随机新题流中保持、修订并随练习稳定。

## 结论

- 总体验收: PASS
- seed: 112026
- 随机 teacher-off 两位数乘法题: 40/40
- 新随机题数量: 40
- 高压力题: 15
- 修订次数: 13
- 局部重算: 13
- partial row / place shift / partial sum: 80 / 40 / 40
- first-correct 前半/后半: 0.4 -> 0.95
- 第一轮/最后一轮 first-correct: 0.375 -> 1.0
- 第一轮/最后一轮 revision: 5 -> 0
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math11_two_digit_multiplication_random_retention\math11_skill_experience_package_v11.json`
- 累计策略: `cumulative_skill_experience_two_digit_vertical_multiplication_retention_only`
- 边界: 本轮证明两位数乘法竖式随机保持雏形, 还不宣称任意多位乘法、除法或完整小学数学。

## 小白解释

这一步像孩子已经会列两位数乘法竖式以后, 连续做一组没见过的新题。它每题都要自己写第一行部分积、第二行部分积、做位值平移, 再把部分积相加。

teacher-off 阶段只给题目本身, 不给答案、部分积、下一步动作提示。v11 经验包保存的是过程、反馈、修订和曲线, 不是 prompt 阶段可查的答案表。

如果曲线通过, 说明两位数乘法竖式已经出现受控随机保持雏形: 练习后 first-correct 提升、修订减少、最终正确保持。

它还不证明任意多位乘法、除法竖式、应用题理解或完整小学数学已经完成。

## 哲学护栏
- 通用为主: Math-11 只把 Math-10 的两位数乘法竖式过程放进更长随机题流, 不新增外置乘法答案器。
- all-SA: 题目、列、位值、部分积、平移、行动、行动反馈、认知感受、奖惩都可以进入状态场作为后续召回材料。
- soft bias: process_stability 是经验和反馈形成的软稳定度记录, 不是关闭错误或强行给答案的规则。
- teacher-off: 当前随机题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后出现。
- parameterized action: partial_row、shift_place、add_partial_rows、recompute、replace 都保留 row、column、factor、place、carry 参数。
- retention boundary: v11 保存随机保持过程、反馈、修订和 round 曲线, 不保存可供 prompt 阶段查表的题目答案表。

## Round 曲线

| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 高压力题 | 稳定度 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 8 | 0.375 | 1.0 | 5 | 3 | 0.31 |
| 2 | 8 | 0.5 | 1.0 | 4 | 3 | 0.45 |
| 3 | 8 | 0.625 | 1.0 | 3 | 3 | 0.59 |
| 4 | 8 | 0.875 | 1.0 | 1 | 3 | 0.73 |
| 5 | 8 | 1.0 | 1.0 | 0 | 3 | 0.87 |

## 典型随机题
### R1: 52 x 53
```text
   52
x  53
-----
  156
 2600
-----
 2756
```
- partials: `156` + `2600`; first: `2756`; final: `2756`; corrected: `False`
- category / pressure / slip / reason: `mixed_carry` / `3` / `none` / `none`
- tick trace:
  - tick 2400: perceive_random_two_digit_multiplication_prompt
  - tick 2401: recall_vertical_multiplication_composition_chain
  - tick 2402: derive_cognitive_feelings
  - tick 2403: align_vertical_multiplication_layout
  - tick 2404: action_feedback_enter_state_field
  - tick 2405: successor_bias_recall_next_vertical_multiplication_action
  - tick 2406: write_first_partial_row
  - tick 2407: move_math_focus
  - tick 2408: recall_multiplication_fact_for_column
  - tick 2409: write_partial_product_digit
  - tick 2410: action_feedback_enter_state_field
  - tick 2411: successor_bias_recall_next_vertical_multiplication_action
  - tick 2412: move_math_focus
  - tick 2413: recall_multiplication_fact_for_column
  - tick 2414: write_partial_product_digit
  - tick 2415: propagate_multiplication_carry
  - tick 2416: action_feedback_enter_state_field
  - tick 2417: successor_bias_recall_next_vertical_multiplication_action
  - tick 2418: move_math_focus
  - tick 2419: receive_final_multiplication_carry

### R1: 58 x 27
```text
   58
x  27
-----
  406
 1160
-----
 1566
```
- partials: `406` + `1160`; first: `1556`; final: `1566`; corrected: `True`
- category / pressure / slip / reason: `carry_heavy` / `4` / `partial_sum_carry_slip` / `partial_sum_carry_slip`
- tick trace:
  - tick 2530: perceive_random_two_digit_multiplication_prompt
  - tick 2531: recall_vertical_multiplication_composition_chain
  - tick 2532: derive_cognitive_feelings
  - tick 2533: align_vertical_multiplication_layout
  - tick 2534: action_feedback_enter_state_field
  - tick 2535: successor_bias_recall_next_vertical_multiplication_action
  - tick 2536: write_first_partial_row
  - tick 2537: move_math_focus
  - tick 2538: recall_multiplication_fact_for_column
  - tick 2539: write_partial_product_digit
  - tick 2540: propagate_multiplication_carry
  - tick 2541: action_feedback_enter_state_field
  - tick 2542: successor_bias_recall_next_vertical_multiplication_action
  - tick 2543: move_math_focus
  - tick 2544: recall_multiplication_fact_for_column
  - tick 2545: write_partial_product_digit
  - tick 2546: propagate_multiplication_carry
  - tick 2547: action_feedback_enter_state_field
  - tick 2548: successor_bias_recall_next_vertical_multiplication_action
  - tick 2549: move_math_focus

### R1: 39 x 82
```text
   39
x  82
-----
   78
 3120
-----
 3198
```
- partials: `78` + `3120`; first: `3188`; final: `3198`; corrected: `True`
- category / pressure / slip / reason: `mixed_carry` / `3` / `partial_sum_carry_slip` / `partial_sum_carry_slip`
- tick trace:
  - tick 2660: perceive_random_two_digit_multiplication_prompt
  - tick 2661: recall_vertical_multiplication_composition_chain
  - tick 2662: derive_cognitive_feelings
  - tick 2663: align_vertical_multiplication_layout
  - tick 2664: action_feedback_enter_state_field
  - tick 2665: successor_bias_recall_next_vertical_multiplication_action
  - tick 2666: write_first_partial_row
  - tick 2667: move_math_focus
  - tick 2668: recall_multiplication_fact_for_column
  - tick 2669: write_partial_product_digit
  - tick 2670: propagate_multiplication_carry
  - tick 2671: action_feedback_enter_state_field
  - tick 2672: successor_bias_recall_next_vertical_multiplication_action
  - tick 2673: move_math_focus
  - tick 2674: recall_multiplication_fact_for_column
  - tick 2675: write_partial_product_digit
  - tick 2676: action_feedback_enter_state_field
  - tick 2677: successor_bias_recall_next_vertical_multiplication_action
  - tick 2678: write_second_partial_row
  - tick 2679: move_math_focus

### R1: 58 x 38
```text
   58
x  38
-----
  464
 1740
-----
 2204
```
- partials: `464` + `1740`; first: `2194`; final: `2204`; corrected: `True`
- category / pressure / slip / reason: `carry_heavy` / `6` / `partial_sum_carry_slip` / `partial_sum_carry_slip`
- tick trace:
  - tick 2790: perceive_random_two_digit_multiplication_prompt
  - tick 2791: recall_vertical_multiplication_composition_chain
  - tick 2792: derive_cognitive_feelings
  - tick 2793: align_vertical_multiplication_layout
  - tick 2794: action_feedback_enter_state_field
  - tick 2795: successor_bias_recall_next_vertical_multiplication_action
  - tick 2796: write_first_partial_row
  - tick 2797: move_math_focus
  - tick 2798: recall_multiplication_fact_for_column
  - tick 2799: write_partial_product_digit
  - tick 2800: propagate_multiplication_carry
  - tick 2801: action_feedback_enter_state_field
  - tick 2802: successor_bias_recall_next_vertical_multiplication_action
  - tick 2803: move_math_focus
  - tick 2804: recall_multiplication_fact_for_column
  - tick 2805: write_partial_product_digit
  - tick 2806: propagate_multiplication_carry
  - tick 2807: action_feedback_enter_state_field
  - tick 2808: successor_bias_recall_next_vertical_multiplication_action
  - tick 2809: move_math_focus

### R1: 78 x 47
```text
   78
x  47
-----
  546
 3120
-----
 3666
```
- partials: `546` + `3120`; first: `3626`; final: `3666`; corrected: `True`
- category / pressure / slip / reason: `carry_heavy` / `5` / `partial_row_carry_slip` / `partial_row_carry_slip`
- tick trace:
  - tick 2920: perceive_random_two_digit_multiplication_prompt
  - tick 2921: recall_vertical_multiplication_composition_chain
  - tick 2922: derive_cognitive_feelings
  - tick 2923: align_vertical_multiplication_layout
  - tick 2924: action_feedback_enter_state_field
  - tick 2925: successor_bias_recall_next_vertical_multiplication_action
  - tick 2926: write_first_partial_row
  - tick 2927: move_math_focus
  - tick 2928: recall_multiplication_fact_for_column
  - tick 2929: write_partial_product_digit
  - tick 2930: propagate_multiplication_carry
  - tick 2931: action_feedback_enter_state_field
  - tick 2932: successor_bias_recall_next_vertical_multiplication_action
  - tick 2933: move_math_focus
  - tick 2934: recall_multiplication_fact_for_column
  - tick 2935: write_partial_product_digit
  - tick 2936: propagate_multiplication_carry
  - tick 2937: action_feedback_enter_state_field
  - tick 2938: successor_bias_recall_next_vertical_multiplication_action
  - tick 2939: move_math_focus

### R1: 22 x 44
```text
  22
x 44
----
  88
 880
----
 968
```
- partials: `88` + `880`; first: `968`; final: `968`; corrected: `False`
- category / pressure / slip / reason: `plain_two_digit` / `1` / `none` / `none`
- tick trace:
  - tick 3050: perceive_random_two_digit_multiplication_prompt
  - tick 3051: recall_vertical_multiplication_composition_chain
  - tick 3052: derive_cognitive_feelings
  - tick 3053: align_vertical_multiplication_layout
  - tick 3054: action_feedback_enter_state_field
  - tick 3055: successor_bias_recall_next_vertical_multiplication_action
  - tick 3056: write_first_partial_row
  - tick 3057: move_math_focus
  - tick 3058: recall_multiplication_fact_for_column
  - tick 3059: write_partial_product_digit
  - tick 3060: action_feedback_enter_state_field
  - tick 3061: successor_bias_recall_next_vertical_multiplication_action
  - tick 3062: move_math_focus
  - tick 3063: recall_multiplication_fact_for_column
  - tick 3064: write_partial_product_digit
  - tick 3065: action_feedback_enter_state_field
  - tick 3066: successor_bias_recall_next_vertical_multiplication_action
  - tick 3067: write_second_partial_row
  - tick 3068: move_math_focus
  - tick 3069: recall_multiplication_fact_for_column

### R1: 22 x 24
```text
  22
x 24
----
  88
 440
----
 528
```
- partials: `88` + `440`; first: `528`; final: `528`; corrected: `False`
- category / pressure / slip / reason: `plain_two_digit` / `1` / `none` / `none`
- tick trace:
  - tick 3180: perceive_random_two_digit_multiplication_prompt
  - tick 3181: recall_vertical_multiplication_composition_chain
  - tick 3182: derive_cognitive_feelings
  - tick 3183: align_vertical_multiplication_layout
  - tick 3184: action_feedback_enter_state_field
  - tick 3185: successor_bias_recall_next_vertical_multiplication_action
  - tick 3186: write_first_partial_row
  - tick 3187: move_math_focus
  - tick 3188: recall_multiplication_fact_for_column
  - tick 3189: write_partial_product_digit
  - tick 3190: action_feedback_enter_state_field
  - tick 3191: successor_bias_recall_next_vertical_multiplication_action
  - tick 3192: move_math_focus
  - tick 3193: recall_multiplication_fact_for_column
  - tick 3194: write_partial_product_digit
  - tick 3195: action_feedback_enter_state_field
  - tick 3196: successor_bias_recall_next_vertical_multiplication_action
  - tick 3197: write_second_partial_row
  - tick 3198: move_math_focus
  - tick 3199: recall_multiplication_fact_for_column

### R1: 26 x 52
```text
   26
x  52
-----
   52
 1300
-----
 1352
```
- partials: `52` + `1300`; first: `182`; final: `1352`; corrected: `True`
- category / pressure / slip / reason: `mixed_carry` / `3` / `missing_place_shift` / `missing_second_row_place_shift`
- tick trace:
  - tick 3310: perceive_random_two_digit_multiplication_prompt
  - tick 3311: recall_vertical_multiplication_composition_chain
  - tick 3312: derive_cognitive_feelings
  - tick 3313: align_vertical_multiplication_layout
  - tick 3314: action_feedback_enter_state_field
  - tick 3315: successor_bias_recall_next_vertical_multiplication_action
  - tick 3316: write_first_partial_row
  - tick 3317: move_math_focus
  - tick 3318: recall_multiplication_fact_for_column
  - tick 3319: write_partial_product_digit
  - tick 3320: propagate_multiplication_carry
  - tick 3321: action_feedback_enter_state_field
  - tick 3322: successor_bias_recall_next_vertical_multiplication_action
  - tick 3323: move_math_focus
  - tick 3324: recall_multiplication_fact_for_column
  - tick 3325: write_partial_product_digit
  - tick 3326: action_feedback_enter_state_field
  - tick 3327: successor_bias_recall_next_vertical_multiplication_action
  - tick 3328: write_second_partial_row
  - tick 3329: move_math_focus

### R2: 23 x 33
```text
  23
x 33
----
  69
 690
----
 759
```
- partials: `69` + `690`; first: `759`; final: `759`; corrected: `False`
- category / pressure / slip / reason: `plain_two_digit` / `1` / `none` / `none`
- tick trace:
  - tick 3440: perceive_random_two_digit_multiplication_prompt
  - tick 3441: recall_vertical_multiplication_composition_chain
  - tick 3442: derive_cognitive_feelings
  - tick 3443: align_vertical_multiplication_layout
  - tick 3444: action_feedback_enter_state_field
  - tick 3445: successor_bias_recall_next_vertical_multiplication_action
  - tick 3446: write_first_partial_row
  - tick 3447: move_math_focus
  - tick 3448: recall_multiplication_fact_for_column
  - tick 3449: write_partial_product_digit
  - tick 3450: action_feedback_enter_state_field
  - tick 3451: successor_bias_recall_next_vertical_multiplication_action
  - tick 3452: move_math_focus
  - tick 3453: recall_multiplication_fact_for_column
  - tick 3454: write_partial_product_digit
  - tick 3455: action_feedback_enter_state_field
  - tick 3456: successor_bias_recall_next_vertical_multiplication_action
  - tick 3457: write_second_partial_row
  - tick 3458: move_math_focus
  - tick 3459: recall_multiplication_fact_for_column

### R2: 35 x 62
```text
   35
x  62
-----
   70
 2100
-----
 2170
```
- partials: `70` + `2100`; first: `2170`; final: `2170`; corrected: `False`
- category / pressure / slip / reason: `mixed_carry` / `3` / `none` / `none`
- tick trace:
  - tick 3570: perceive_random_two_digit_multiplication_prompt
  - tick 3571: recall_vertical_multiplication_composition_chain
  - tick 3572: derive_cognitive_feelings
  - tick 3573: align_vertical_multiplication_layout
  - tick 3574: action_feedback_enter_state_field
  - tick 3575: successor_bias_recall_next_vertical_multiplication_action
  - tick 3576: write_first_partial_row
  - tick 3577: move_math_focus
  - tick 3578: recall_multiplication_fact_for_column
  - tick 3579: write_partial_product_digit
  - tick 3580: propagate_multiplication_carry
  - tick 3581: action_feedback_enter_state_field
  - tick 3582: successor_bias_recall_next_vertical_multiplication_action
  - tick 3583: move_math_focus
  - tick 3584: recall_multiplication_fact_for_column
  - tick 3585: write_partial_product_digit
  - tick 3586: action_feedback_enter_state_field
  - tick 3587: successor_bias_recall_next_vertical_multiplication_action
  - tick 3588: write_second_partial_row
  - tick 3589: move_math_focus

### R2: 94 x 72
```text
   94
x  72
-----
  188
 6580
-----
 6768
```
- partials: `188` + `6580`; first: `6698`; final: `6768`; corrected: `True`
- category / pressure / slip / reason: `carry_heavy` / `4` / `partial_row_carry_slip` / `partial_row_carry_slip`
- tick trace:
  - tick 3700: perceive_random_two_digit_multiplication_prompt
  - tick 3701: recall_vertical_multiplication_composition_chain
  - tick 3702: derive_cognitive_feelings
  - tick 3703: align_vertical_multiplication_layout
  - tick 3704: action_feedback_enter_state_field
  - tick 3705: successor_bias_recall_next_vertical_multiplication_action
  - tick 3706: write_first_partial_row
  - tick 3707: move_math_focus
  - tick 3708: recall_multiplication_fact_for_column
  - tick 3709: write_partial_product_digit
  - tick 3710: action_feedback_enter_state_field
  - tick 3711: successor_bias_recall_next_vertical_multiplication_action
  - tick 3712: move_math_focus
  - tick 3713: recall_multiplication_fact_for_column
  - tick 3714: write_partial_product_digit
  - tick 3715: propagate_multiplication_carry
  - tick 3716: action_feedback_enter_state_field
  - tick 3717: successor_bias_recall_next_vertical_multiplication_action
  - tick 3718: move_math_focus
  - tick 3719: receive_final_multiplication_carry

### R2: 33 x 22
```text
  33
x 22
----
  66
 660
----
 726
```
- partials: `66` + `660`; first: `726`; final: `726`; corrected: `False`
- category / pressure / slip / reason: `plain_two_digit` / `1` / `none` / `none`
- tick trace:
  - tick 3830: perceive_random_two_digit_multiplication_prompt
  - tick 3831: recall_vertical_multiplication_composition_chain
  - tick 3832: derive_cognitive_feelings
  - tick 3833: align_vertical_multiplication_layout
  - tick 3834: action_feedback_enter_state_field
  - tick 3835: successor_bias_recall_next_vertical_multiplication_action
  - tick 3836: write_first_partial_row
  - tick 3837: move_math_focus
  - tick 3838: recall_multiplication_fact_for_column
  - tick 3839: write_partial_product_digit
  - tick 3840: action_feedback_enter_state_field
  - tick 3841: successor_bias_recall_next_vertical_multiplication_action
  - tick 3842: move_math_focus
  - tick 3843: recall_multiplication_fact_for_column
  - tick 3844: write_partial_product_digit
  - tick 3845: action_feedback_enter_state_field
  - tick 3846: successor_bias_recall_next_vertical_multiplication_action
  - tick 3847: write_second_partial_row
  - tick 3848: move_math_focus
  - tick 3849: recall_multiplication_fact_for_column

### R2: 29 x 63
```text
   29
x  63
-----
   87
 1740
-----
 1827
```
- partials: `87` + `1740`; first: `1767`; final: `1827`; corrected: `True`
- category / pressure / slip / reason: `carry_heavy` / `4` / `partial_row_carry_slip` / `partial_row_carry_slip`
- tick trace:
  - tick 3960: perceive_random_two_digit_multiplication_prompt
  - tick 3961: recall_vertical_multiplication_composition_chain
  - tick 3962: derive_cognitive_feelings
  - tick 3963: align_vertical_multiplication_layout
  - tick 3964: action_feedback_enter_state_field
  - tick 3965: successor_bias_recall_next_vertical_multiplication_action
  - tick 3966: write_first_partial_row
  - tick 3967: move_math_focus
  - tick 3968: recall_multiplication_fact_for_column
  - tick 3969: write_partial_product_digit
  - tick 3970: propagate_multiplication_carry
  - tick 3971: action_feedback_enter_state_field
  - tick 3972: successor_bias_recall_next_vertical_multiplication_action
  - tick 3973: move_math_focus
  - tick 3974: recall_multiplication_fact_for_column
  - tick 3975: write_partial_product_digit
  - tick 3976: action_feedback_enter_state_field
  - tick 3977: successor_bias_recall_next_vertical_multiplication_action
  - tick 3978: write_second_partial_row
  - tick 3979: move_math_focus

### R2: 82 x 59
```text
   82
x  59
-----
  738
 4100
-----
 4838
```
- partials: `738` + `4100`; first: `4828`; final: `4838`; corrected: `True`
- category / pressure / slip / reason: `carry_heavy` / `4` / `partial_sum_carry_slip` / `partial_sum_carry_slip`
- tick trace:
  - tick 4090: perceive_random_two_digit_multiplication_prompt
  - tick 4091: recall_vertical_multiplication_composition_chain
  - tick 4092: derive_cognitive_feelings
  - tick 4093: align_vertical_multiplication_layout
  - tick 4094: action_feedback_enter_state_field
  - tick 4095: successor_bias_recall_next_vertical_multiplication_action
  - tick 4096: write_first_partial_row
  - tick 4097: move_math_focus
  - tick 4098: recall_multiplication_fact_for_column
  - tick 4099: write_partial_product_digit
  - tick 4100: propagate_multiplication_carry
  - tick 4101: action_feedback_enter_state_field
  - tick 4102: successor_bias_recall_next_vertical_multiplication_action
  - tick 4103: move_math_focus
  - tick 4104: recall_multiplication_fact_for_column
  - tick 4105: write_partial_product_digit
  - tick 4106: propagate_multiplication_carry
  - tick 4107: action_feedback_enter_state_field
  - tick 4108: successor_bias_recall_next_vertical_multiplication_action
  - tick 4109: move_math_focus

## 累计摘要

```json
{
  "practice_count": 40,
  "first_correct_count": 27,
  "first_correct_rate": 0.675,
  "final_correct_count": 40,
  "final_correct_rate": 1.0,
  "partial_row_event_count": 80,
  "place_shift_event_count": 40,
  "partial_sum_event_count": 40,
  "local_recompute_count": 13,
  "revision_count": 13,
  "feedback_count": 53,
  "reward_count": 40,
  "punishment_count": 13,
  "process_stability_event_count": 40,
  "retention_round_summary_count": 5,
  "inherited_event_count": 1049,
  "new_event_count": 324,
  "cumulative_event_count": 1373
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `landing_report_cold_save_exists`
- [x] `loaded_math10_package`
- [x] `source_is_math10_v10`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `round_count_and_case_count`
- [x] `carry_heavy_or_high_pressure_count`
- [x] `mostly_new_random_prompts`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `revision_events_recorded`
- [x] `local_recompute_events_recorded`
- [x] `partial_rows_recorded`
- [x] `place_shift_recorded`
- [x] `partial_sum_recorded`
- [x] `reward_and_punishment_recorded`
- [x] `process_stability_recorded`
- [x] `second_half_first_correct_improves`
- [x] `last_round_first_correct_improves`
- [x] `last_round_revision_decreases`
- [x] `all_rounds_final_correct`
- [x] `all_cases_have_vertical_trace`
- [x] `all_cases_have_feedback_successor_chain`
- [x] `revised_cases_have_recompute_replace`
- [x] `uses_cognitive_feeling_factory`
- [x] `package_has_no_forbidden_terms`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-12: 两位数乘法随机保持通过后, 下一步可以扩展到三位数乘两位数, 或先做 Math-Public 小学数学证据展示页。
