# APV2.1 Math-10 两位数乘法竖式 teacher-off 组合实验

Math-10 验证 APV2.1 能否在 teacher-off 下把乘法表、部分积、位值平移和加法列链组合成完整两位数乘法竖式。

## 结论

- 总体验收: PASS
- seed: 102026
- teacher-off 两位数乘法题: 24/24
- 修订次数: 9
- 局部重算: 9
- partial row/place shift/partial sum: 48/24/24
- first-correct 前半/后半: 0.5 -> 0.75
- 第一轮/最后一轮 first-correct: 0.5 -> 0.8333
- 第一轮/最后一轮 revision: 3 -> 1
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math10_two_digit_vertical_multiplication\math10_skill_experience_package_v10.json`
- 累计策略: `cumulative_skill_experience_two_digit_vertical_multiplication_only`
- 边界: 本轮是两位数乘法竖式受控组合, 还不是任意多位乘法或除法。

## 小白解释

这一步像孩子真正开始列两位数乘法竖式: 先用个位乘数写第一行, 再用十位乘数写第二行并向左平移, 最后把两行部分积加起来。

teacher-off 只给当前题目, 不给答案、部分积或行动提示。v10 保存的是部分积行、位值平移、部分积相加、回读修订和奖惩, 不是外部乘法答案器。

证明 AP 已能在受控两位数乘法中组合 Math-8/9 的积木形成完整白箱过程。

## 哲学护栏
- 通用为主: 两位数乘法竖式由 Math-9 部分积/位值平移和 Math-8 加法列链组合, 不是外部乘法答案器。
- all-SA: 题目、行、列、部分积、位值平移、部分积相加、行动反馈、认知感受、奖惩都可以进入状态场。
- soft bias: 竖式组合链是后天经验形成的软后继偏置, 不是硬调度器。
- teacher-off: 当前题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后出现。
- parameterized action: partial_row/shift_place/add_partial_rows/recompute/replace 全部保留 row/column/factor/place/carry 参数。
- persistence boundary: v10 保存两位数乘法竖式过程、反馈、修订和曲线, 不保存题目答案表。

## Round 曲线

| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 稳定性 |
|---:|---:|---:|---:|---:|---:|
| 1 | 6 | 0.5 | 1.0 | 3 | 0.36 |
| 2 | 6 | 0.5 | 1.0 | 3 | 0.52 |
| 3 | 6 | 0.6667 | 1.0 | 2 | 0.68 |
| 4 | 6 | 0.8333 | 1.0 | 1 | 0.84 |

## 典型竖式题
### R1: 62 x 45
```text
   62
x  45
-----
  310
 2480
-----
 2790
```
- partials: `310` + `2480`; first: `2790`; final: `2790`; corrected: `False`
- category/slip/reason: `mixed_carry` / `none` / `none`
- tick trace:
  - tick 2400: perceive_two_digit_multiplication_prompt
  - tick 2401: recall_vertical_multiplication_composition_chain
  - tick 2402: derive_cognitive_feelings
  - tick 2403: align_vertical_multiplication_layout
  - tick 2404: action_feedback_enter_state_field
  - tick 2405: successor_bias_recall_next_vertical_multiplication_action
  - tick 2406: write_first_partial_row
  - tick 2407: move_math_focus
  - tick 2408: recall_multiplication_fact_for_column
  - tick 2409: write_partial_product_digit
  - tick 2410: propagate_multiplication_carry
  - tick 2411: action_feedback_enter_state_field
  - tick 2412: successor_bias_recall_next_vertical_multiplication_action
  - tick 2413: move_math_focus
  - tick 2414: recall_multiplication_fact_for_column
  - tick 2415: write_partial_product_digit
  - tick 2416: propagate_multiplication_carry
  - tick 2417: action_feedback_enter_state_field
  - tick 2418: successor_bias_recall_next_vertical_multiplication_action
  - tick 2419: move_math_focus

### R1: 78 x 46
```text
   78
x  46
-----
  468
 3120
-----
 3588
```
- partials: `468` + `3120`; first: `3548`; final: `3588`; corrected: `True`
- category/slip/reason: `carry_heavy` / `partial_row_carry_slip` / `partial_row_carry_slip`
- tick trace:
  - tick 2530: perceive_two_digit_multiplication_prompt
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

### R1: 52 x 72
```text
   52
x  72
-----
  104
 3640
-----
 3744
```
- partials: `104` + `3640`; first: `3744`; final: `3744`; corrected: `False`
- category/slip/reason: `mixed_carry` / `none` / `none`
- tick trace:
  - tick 2660: perceive_two_digit_multiplication_prompt
  - tick 2661: recall_vertical_multiplication_composition_chain
  - tick 2662: derive_cognitive_feelings
  - tick 2663: align_vertical_multiplication_layout
  - tick 2664: action_feedback_enter_state_field
  - tick 2665: successor_bias_recall_next_vertical_multiplication_action
  - tick 2666: write_first_partial_row
  - tick 2667: move_math_focus
  - tick 2668: recall_multiplication_fact_for_column
  - tick 2669: write_partial_product_digit
  - tick 2670: action_feedback_enter_state_field
  - tick 2671: successor_bias_recall_next_vertical_multiplication_action
  - tick 2672: move_math_focus
  - tick 2673: recall_multiplication_fact_for_column
  - tick 2674: write_partial_product_digit
  - tick 2675: propagate_multiplication_carry
  - tick 2676: action_feedback_enter_state_field
  - tick 2677: successor_bias_recall_next_vertical_multiplication_action
  - tick 2678: move_math_focus
  - tick 2679: receive_final_multiplication_carry

### R1: 71 x 28
```text
   71
x  28
-----
  568
 1420
-----
 1988
```
- partials: `568` + `1420`; first: `1988`; final: `1988`; corrected: `False`
- category/slip/reason: `mixed_carry` / `none` / `none`
- tick trace:
  - tick 2790: perceive_two_digit_multiplication_prompt
  - tick 2791: recall_vertical_multiplication_composition_chain
  - tick 2792: derive_cognitive_feelings
  - tick 2793: align_vertical_multiplication_layout
  - tick 2794: action_feedback_enter_state_field
  - tick 2795: successor_bias_recall_next_vertical_multiplication_action
  - tick 2796: write_first_partial_row
  - tick 2797: move_math_focus
  - tick 2798: recall_multiplication_fact_for_column
  - tick 2799: write_partial_product_digit
  - tick 2800: action_feedback_enter_state_field
  - tick 2801: successor_bias_recall_next_vertical_multiplication_action
  - tick 2802: move_math_focus
  - tick 2803: recall_multiplication_fact_for_column
  - tick 2804: write_partial_product_digit
  - tick 2805: propagate_multiplication_carry
  - tick 2806: action_feedback_enter_state_field
  - tick 2807: successor_bias_recall_next_vertical_multiplication_action
  - tick 2808: move_math_focus
  - tick 2809: receive_final_multiplication_carry

### R1: 75 x 86
```text
   75
x  86
-----
  450
 6000
-----
 6450
```
- partials: `450` + `6000`; first: `6440`; final: `6450`; corrected: `True`
- category/slip/reason: `carry_heavy` / `partial_sum_carry_slip` / `partial_sum_carry_slip`
- tick trace:
  - tick 2920: perceive_two_digit_multiplication_prompt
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

### R1: 72 x 77
```text
   72
x  77
-----
  504
 5040
-----
 5544
```
- partials: `504` + `5040`; first: `1008`; final: `5544`; corrected: `True`
- category/slip/reason: `carry_heavy` / `missing_place_shift` / `missing_second_row_place_shift`
- tick trace:
  - tick 3050: perceive_two_digit_multiplication_prompt
  - tick 3051: recall_vertical_multiplication_composition_chain
  - tick 3052: derive_cognitive_feelings
  - tick 3053: align_vertical_multiplication_layout
  - tick 3054: action_feedback_enter_state_field
  - tick 3055: successor_bias_recall_next_vertical_multiplication_action
  - tick 3056: write_first_partial_row
  - tick 3057: move_math_focus
  - tick 3058: recall_multiplication_fact_for_column
  - tick 3059: write_partial_product_digit
  - tick 3060: propagate_multiplication_carry
  - tick 3061: action_feedback_enter_state_field
  - tick 3062: successor_bias_recall_next_vertical_multiplication_action
  - tick 3063: move_math_focus
  - tick 3064: recall_multiplication_fact_for_column
  - tick 3065: write_partial_product_digit
  - tick 3066: propagate_multiplication_carry
  - tick 3067: action_feedback_enter_state_field
  - tick 3068: successor_bias_recall_next_vertical_multiplication_action
  - tick 3069: move_math_focus

### R2: 82 x 64
```text
   82
x  64
-----
  328
 4920
-----
 5248
```
- partials: `328` + `4920`; first: `820`; final: `5248`; corrected: `True`
- category/slip/reason: `mixed_carry` / `missing_place_shift` / `missing_second_row_place_shift`
- tick trace:
  - tick 3180: perceive_two_digit_multiplication_prompt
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
  - tick 3195: propagate_multiplication_carry
  - tick 3196: action_feedback_enter_state_field
  - tick 3197: successor_bias_recall_next_vertical_multiplication_action
  - tick 3198: move_math_focus
  - tick 3199: receive_final_multiplication_carry

### R2: 34 x 22
```text
  34
x 22
----
  68
 680
----
 748
```
- partials: `68` + `680`; first: `748`; final: `748`; corrected: `False`
- category/slip/reason: `plain_two_digit` / `none` / `none`
- tick trace:
  - tick 3310: perceive_two_digit_multiplication_prompt
  - tick 3311: recall_vertical_multiplication_composition_chain
  - tick 3312: derive_cognitive_feelings
  - tick 3313: align_vertical_multiplication_layout
  - tick 3314: action_feedback_enter_state_field
  - tick 3315: successor_bias_recall_next_vertical_multiplication_action
  - tick 3316: write_first_partial_row
  - tick 3317: move_math_focus
  - tick 3318: recall_multiplication_fact_for_column
  - tick 3319: write_partial_product_digit
  - tick 3320: action_feedback_enter_state_field
  - tick 3321: successor_bias_recall_next_vertical_multiplication_action
  - tick 3322: move_math_focus
  - tick 3323: recall_multiplication_fact_for_column
  - tick 3324: write_partial_product_digit
  - tick 3325: action_feedback_enter_state_field
  - tick 3326: successor_bias_recall_next_vertical_multiplication_action
  - tick 3327: write_second_partial_row
  - tick 3328: move_math_focus
  - tick 3329: recall_multiplication_fact_for_column

### R2: 40 x 24
```text
  40
x 24
----
 160
 800
----
 960
```
- partials: `160` + `800`; first: `960`; final: `960`; corrected: `False`
- category/slip/reason: `plain_two_digit` / `none` / `none`
- tick trace:
  - tick 3440: perceive_two_digit_multiplication_prompt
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
  - tick 3455: propagate_multiplication_carry
  - tick 3456: action_feedback_enter_state_field
  - tick 3457: successor_bias_recall_next_vertical_multiplication_action
  - tick 3458: move_math_focus
  - tick 3459: receive_final_multiplication_carry

### R2: 36 x 86
```text
   36
x  86
-----
  216
 2880
-----
 3096
```
- partials: `216` + `2880`; first: `504`; final: `3096`; corrected: `True`
- category/slip/reason: `carry_heavy` / `missing_place_shift` / `missing_second_row_place_shift`
- tick trace:
  - tick 3570: perceive_two_digit_multiplication_prompt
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
  - tick 3586: propagate_multiplication_carry
  - tick 3587: action_feedback_enter_state_field
  - tick 3588: successor_bias_recall_next_vertical_multiplication_action
  - tick 3589: move_math_focus

### R2: 53 x 52
```text
   53
x  52
-----
  106
 2650
-----
 2756
```
- partials: `106` + `2650`; first: `2756`; final: `2756`; corrected: `False`
- category/slip/reason: `plain_two_digit` / `none` / `none`
- tick trace:
  - tick 3700: perceive_two_digit_multiplication_prompt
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

### R2: 24 x 76
```text
   24
x  76
-----
  144
 1680
-----
 1824
```
- partials: `144` + `1680`; first: `1754`; final: `1824`; corrected: `True`
- category/slip/reason: `mixed_carry` / `partial_row_carry_slip` / `partial_row_carry_slip`
- tick trace:
  - tick 3830: perceive_two_digit_multiplication_prompt
  - tick 3831: recall_vertical_multiplication_composition_chain
  - tick 3832: derive_cognitive_feelings
  - tick 3833: align_vertical_multiplication_layout
  - tick 3834: action_feedback_enter_state_field
  - tick 3835: successor_bias_recall_next_vertical_multiplication_action
  - tick 3836: write_first_partial_row
  - tick 3837: move_math_focus
  - tick 3838: recall_multiplication_fact_for_column
  - tick 3839: write_partial_product_digit
  - tick 3840: propagate_multiplication_carry
  - tick 3841: action_feedback_enter_state_field
  - tick 3842: successor_bias_recall_next_vertical_multiplication_action
  - tick 3843: move_math_focus
  - tick 3844: recall_multiplication_fact_for_column
  - tick 3845: write_partial_product_digit
  - tick 3846: propagate_multiplication_carry
  - tick 3847: action_feedback_enter_state_field
  - tick 3848: successor_bias_recall_next_vertical_multiplication_action
  - tick 3849: move_math_focus

## 累计摘要

```json
{
  "practice_count": 24,
  "first_correct_count": 15,
  "first_correct_rate": 0.625,
  "final_correct_count": 24,
  "final_correct_rate": 1.0,
  "partial_row_event_count": 48,
  "place_shift_event_count": 24,
  "partial_sum_event_count": 24,
  "local_recompute_count": 9,
  "revision_count": 9,
  "feedback_count": 33,
  "reward_count": 24,
  "punishment_count": 9,
  "retention_round_summary_count": 4,
  "inherited_event_count": 874,
  "new_event_count": 175,
  "cumulative_event_count": 1049
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `loaded_math9_package`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `practice_count_and_rounds`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `revision_events_recorded`
- [x] `local_recompute_events_recorded`
- [x] `partial_rows_recorded`
- [x] `place_shift_recorded`
- [x] `partial_sum_recorded`
- [x] `reward_and_punishment_recorded`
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

Math-11 两位数乘法竖式随机保持曲线: Math-10 若通过, 下一步应像 Math-8 一样做更长随机题流, 看两位数乘法竖式是否能随练习稳定化。
