# APV2.1 Math-12 三位数乘两位数竖式扩展实验

Math-12 验证 APV2.1 能否把两位数乘法竖式链自然扩展到三位数乘两位数, 并在 teacher-off 随机题流中回读、修订和稳定。

## 结论

- 总体验收: PASS
- seed: 122026
- 随机 teacher-off 三位数乘两位数题: 40/40
- 新随机题数量: 40
- 高压力题: 15
- 修订次数: 18
- 局部重算: 18
- partial row / place shift / partial sum: 80 / 40 / 40
- first-correct 前半/后半: 0.3 -> 0.8
- 第一轮/最后一轮 first-correct: 0.25 -> 0.875
- 第一轮/最后一轮 revision: 6 -> 1
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math12_three_by_two_vertical_multiplication\math12_skill_experience_package_v12.json`
- 累计策略: `cumulative_skill_experience_three_by_two_vertical_multiplication_extension_only`
- 边界: 本轮证明三位数乘两位数竖式扩展雏形, 还不宣称任意多位乘法、除法或完整小学数学。

## 小白解释

这一步像孩子已经会两位数乘法竖式后, 开始面对三位数乘两位数。它仍然先用个位乘一遍三位数, 再用十位乘一遍三位数并左移一位, 最后把两行部分积相加。

teacher-off 阶段只给题目本身, 不给答案、部分积、下一步动作或三位数专用规则。v12 保存的是动作过程、反馈、修订和曲线, 不是题目答案表。

如果曲线通过, 说明原来的列处理和部分积链能在列数增加时继续工作, 已出现多位乘法扩展雏形。

它还不证明任意多位乘法、除法竖式、应用题语言理解或完整小学数学已经完成。

## 哲学护栏
- 通用为主: Math-12 只把同一套部分积、位值平移、部分积相加、回读修订链扩展到三位数乘两位数, 不新增三位数乘法答案器。
- all-SA: 三位被乘数、两位乘数、列焦点、位值、carry、部分积、行动反馈、认知感受和奖惩都作为状态场材料。
- soft bias: 三位数扩展稳定度只是经验形成的软偏置证据, 不是强制调度或硬答案表。
- teacher-off: 当前题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后进入状态池。
- parameterized action: 复用 partial_row、shift_place、add_partial_rows、recompute、replace, 只让参数的列数和位值自然增加。
- extension boundary: v12 保存三位乘两位的过程、反馈、修订和曲线, 不保存 prompt 阶段可查表的题目答案表。

## Round 曲线

| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 高压力题 | 平均列事件 | 稳定度 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 8 | 0.25 | 1.0 | 6 | 3 | 11.88 | 0.26 |
| 2 | 8 | 0.375 | 1.0 | 5 | 3 | 11.75 | 0.39 |
| 3 | 8 | 0.5 | 1.0 | 4 | 3 | 11.5 | 0.52 |
| 4 | 8 | 0.75 | 1.0 | 2 | 3 | 12.25 | 0.65 |
| 5 | 8 | 0.875 | 1.0 | 1 | 3 | 11.88 | 0.78 |

## 典型随机题
### R1: 237 x 82
```text
   237
x   82
------
   474
 18960
------
 19434
```
- partials: `474` + `18960`; first: `19354`; final: `19434`; corrected: `True`
- category / pressure / columns / reason: `three_by_two_carry_heavy` / `7` / `12` / `partial_row_carry_slip`
- tick trace:
  - tick 2400: perceive_three_by_two_multiplication_prompt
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
  - tick 2416: action_feedback_enter_state_field
  - tick 2417: successor_bias_recall_next_vertical_multiplication_action
  - tick 2418: move_math_focus
  - tick 2419: recall_multiplication_fact_for_column
  - tick 2420: write_partial_product_digit
  - tick 2421: action_feedback_enter_state_field

### R1: 212 x 24
```text
  212
x  24
-----
  848
 4240
-----
 5088
```
- partials: `848` + `4240`; first: `5088`; final: `5088`; corrected: `False`
- category / pressure / columns / reason: `three_by_two_plain` / `1` / `10` / `none`
- tick trace:
  - tick 2530: perceive_three_by_two_multiplication_prompt
  - tick 2531: recall_vertical_multiplication_composition_chain
  - tick 2532: derive_cognitive_feelings
  - tick 2533: align_vertical_multiplication_layout
  - tick 2534: action_feedback_enter_state_field
  - tick 2535: successor_bias_recall_next_vertical_multiplication_action
  - tick 2536: write_first_partial_row
  - tick 2537: move_math_focus
  - tick 2538: recall_multiplication_fact_for_column
  - tick 2539: write_partial_product_digit
  - tick 2540: action_feedback_enter_state_field
  - tick 2541: successor_bias_recall_next_vertical_multiplication_action
  - tick 2542: move_math_focus
  - tick 2543: recall_multiplication_fact_for_column
  - tick 2544: write_partial_product_digit
  - tick 2545: action_feedback_enter_state_field
  - tick 2546: successor_bias_recall_next_vertical_multiplication_action
  - tick 2547: move_math_focus
  - tick 2548: recall_multiplication_fact_for_column
  - tick 2549: write_partial_product_digit
  - tick 2550: action_feedback_enter_state_field
  - tick 2551: successor_bias_recall_next_vertical_multiplication_action

### R1: 656 x 88
```text
   656
x   88
------
  5248
 52480
------
 57728
```
- partials: `5248` + `52480`; first: `57648`; final: `57728`; corrected: `True`
- category / pressure / columns / reason: `three_by_two_carry_heavy` / `8` / `13` / `partial_row_carry_slip`
- tick trace:
  - tick 2660: perceive_three_by_two_multiplication_prompt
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
  - tick 2676: propagate_multiplication_carry
  - tick 2677: action_feedback_enter_state_field
  - tick 2678: successor_bias_recall_next_vertical_multiplication_action
  - tick 2679: move_math_focus
  - tick 2680: recall_multiplication_fact_for_column
  - tick 2681: write_partial_product_digit

### R1: 417 x 23
```text
  417
x  23
-----
 1251
 8340
-----
 9591
```
- partials: `1251` + `8340`; first: `2085`; final: `9591`; corrected: `True`
- category / pressure / columns / reason: `three_by_two_plain` / `3` / `11` / `missing_second_row_place_shift`
- tick trace:
  - tick 2790: perceive_three_by_two_multiplication_prompt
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
  - tick 2806: action_feedback_enter_state_field
  - tick 2807: successor_bias_recall_next_vertical_multiplication_action
  - tick 2808: move_math_focus
  - tick 2809: recall_multiplication_fact_for_column
  - tick 2810: write_partial_product_digit
  - tick 2811: propagate_multiplication_carry

### R1: 142 x 43
```text
  142
x  43
-----
  426
 5680
-----
 6106
```
- partials: `426` + `5680`; first: `6106`; final: `6106`; corrected: `False`
- category / pressure / columns / reason: `three_by_two_mixed_carry` / `4` / `10` / `none`
- tick trace:
  - tick 2920: perceive_three_by_two_multiplication_prompt
  - tick 2921: recall_vertical_multiplication_composition_chain
  - tick 2922: derive_cognitive_feelings
  - tick 2923: align_vertical_multiplication_layout
  - tick 2924: action_feedback_enter_state_field
  - tick 2925: successor_bias_recall_next_vertical_multiplication_action
  - tick 2926: write_first_partial_row
  - tick 2927: move_math_focus
  - tick 2928: recall_multiplication_fact_for_column
  - tick 2929: write_partial_product_digit
  - tick 2930: action_feedback_enter_state_field
  - tick 2931: successor_bias_recall_next_vertical_multiplication_action
  - tick 2932: move_math_focus
  - tick 2933: recall_multiplication_fact_for_column
  - tick 2934: write_partial_product_digit
  - tick 2935: propagate_multiplication_carry
  - tick 2936: action_feedback_enter_state_field
  - tick 2937: successor_bias_recall_next_vertical_multiplication_action
  - tick 2938: move_math_focus
  - tick 2939: recall_multiplication_fact_for_column
  - tick 2940: write_partial_product_digit
  - tick 2941: action_feedback_enter_state_field

### R1: 341 x 36
```text
   341
x   36
------
  2046
 10230
------
 12276
```
- partials: `2046` + `10230`; first: `3069`; final: `12276`; corrected: `True`
- category / pressure / columns / reason: `three_by_two_mixed_carry` / `5` / `13` / `missing_second_row_place_shift`
- tick trace:
  - tick 3050: perceive_three_by_two_multiplication_prompt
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
  - tick 3065: propagate_multiplication_carry
  - tick 3066: action_feedback_enter_state_field
  - tick 3067: successor_bias_recall_next_vertical_multiplication_action
  - tick 3068: move_math_focus
  - tick 3069: recall_multiplication_fact_for_column
  - tick 3070: write_partial_product_digit
  - tick 3071: propagate_multiplication_carry

### R1: 861 x 72
```text
   861
x   72
------
  1722
 60270
------
 61992
```
- partials: `1722` + `60270`; first: `61982`; final: `61992`; corrected: `True`
- category / pressure / columns / reason: `three_by_two_mixed_carry` / `5` / `13` / `partial_sum_carry_slip`
- tick trace:
  - tick 3180: perceive_three_by_two_multiplication_prompt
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
  - tick 3199: recall_multiplication_fact_for_column
  - tick 3200: write_partial_product_digit
  - tick 3201: propagate_multiplication_carry

### R1: 329 x 47
```text
   329
x   47
------
  2303
 13160
------
 15463
```
- partials: `2303` + `13160`; first: `15453`; final: `15463`; corrected: `True`
- category / pressure / columns / reason: `three_by_two_carry_heavy` / `7` / `13` / `partial_sum_carry_slip`
- tick trace:
  - tick 3310: perceive_three_by_two_multiplication_prompt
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
  - tick 3326: propagate_multiplication_carry
  - tick 3327: action_feedback_enter_state_field
  - tick 3328: successor_bias_recall_next_vertical_multiplication_action
  - tick 3329: move_math_focus
  - tick 3330: recall_multiplication_fact_for_column
  - tick 3331: write_partial_product_digit

### R2: 331 x 29
```text
  331
x  29
-----
 2979
 6620
-----
 9599
```
- partials: `2979` + `6620`; first: `9599`; final: `9599`; corrected: `False`
- category / pressure / columns / reason: `three_by_two_plain` / `3` / `11` / `none`
- tick trace:
  - tick 3440: perceive_three_by_two_multiplication_prompt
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
  - tick 3459: recall_multiplication_fact_for_column
  - tick 3460: write_partial_product_digit
  - tick 3461: propagate_multiplication_carry

### R2: 166 x 23
```text
  166
x  23
-----
  498
 3320
-----
 3818
```
- partials: `498` + `3320`; first: `830`; final: `3818`; corrected: `True`
- category / pressure / columns / reason: `three_by_two_mixed_carry` / `5` / `10` / `missing_second_row_place_shift`
- tick trace:
  - tick 3570: perceive_three_by_two_multiplication_prompt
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
  - tick 3590: recall_multiplication_fact_for_column
  - tick 3591: write_partial_product_digit

### R2: 125 x 74
```text
  125
x  74
-----
  500
 8750
-----
 9250
```
- partials: `500` + `8750`; first: `9240`; final: `9250`; corrected: `True`
- category / pressure / columns / reason: `three_by_two_mixed_carry` / `5` / `10` / `partial_sum_carry_slip`
- tick trace:
  - tick 3700: perceive_three_by_two_multiplication_prompt
  - tick 3701: recall_vertical_multiplication_composition_chain
  - tick 3702: derive_cognitive_feelings
  - tick 3703: align_vertical_multiplication_layout
  - tick 3704: action_feedback_enter_state_field
  - tick 3705: successor_bias_recall_next_vertical_multiplication_action
  - tick 3706: write_first_partial_row
  - tick 3707: move_math_focus
  - tick 3708: recall_multiplication_fact_for_column
  - tick 3709: write_partial_product_digit
  - tick 3710: propagate_multiplication_carry
  - tick 3711: action_feedback_enter_state_field
  - tick 3712: successor_bias_recall_next_vertical_multiplication_action
  - tick 3713: move_math_focus
  - tick 3714: recall_multiplication_fact_for_column
  - tick 3715: write_partial_product_digit
  - tick 3716: propagate_multiplication_carry
  - tick 3717: action_feedback_enter_state_field
  - tick 3718: successor_bias_recall_next_vertical_multiplication_action
  - tick 3719: move_math_focus
  - tick 3720: recall_multiplication_fact_for_column
  - tick 3721: write_partial_product_digit

### R2: 538 x 57
```text
   538
x   57
------
  3766
 26900
------
 30666
```
- partials: `3766` + `26900`; first: `30656`; final: `30666`; corrected: `True`
- category / pressure / columns / reason: `three_by_two_carry_heavy` / `9` / `13` / `partial_sum_carry_slip`
- tick trace:
  - tick 3830: perceive_three_by_two_multiplication_prompt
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
  - tick 3850: recall_multiplication_fact_for_column
  - tick 3851: write_partial_product_digit

### R2: 784 x 95
```text
   784
x   95
------
  3920
 70560
------
 74480
```
- partials: `3920` + `70560`; first: `74390`; final: `74480`; corrected: `True`
- category / pressure / columns / reason: `three_by_two_carry_heavy` / `9` / `13` / `partial_row_carry_slip`
- tick trace:
  - tick 3960: perceive_three_by_two_multiplication_prompt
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
  - tick 3976: propagate_multiplication_carry
  - tick 3977: action_feedback_enter_state_field
  - tick 3978: successor_bias_recall_next_vertical_multiplication_action
  - tick 3979: move_math_focus
  - tick 3980: recall_multiplication_fact_for_column
  - tick 3981: write_partial_product_digit

### R2: 429 x 23
```text
  429
x  23
-----
 1287
 8580
-----
 9867
```
- partials: `1287` + `8580`; first: `9867`; final: `9867`; corrected: `False`
- category / pressure / columns / reason: `three_by_two_mixed_carry` / `4` / `11` / `none`
- tick trace:
  - tick 4090: perceive_three_by_two_multiplication_prompt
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
  - tick 4106: action_feedback_enter_state_field
  - tick 4107: successor_bias_recall_next_vertical_multiplication_action
  - tick 4108: move_math_focus
  - tick 4109: recall_multiplication_fact_for_column
  - tick 4110: write_partial_product_digit
  - tick 4111: propagate_multiplication_carry

## 累计摘要

```json
{
  "practice_count": 40,
  "first_correct_count": 22,
  "first_correct_rate": 0.55,
  "final_correct_count": 40,
  "final_correct_rate": 1.0,
  "partial_row_event_count": 80,
  "place_shift_event_count": 40,
  "partial_sum_event_count": 40,
  "local_recompute_count": 18,
  "revision_count": 18,
  "feedback_count": 58,
  "reward_count": 40,
  "punishment_count": 18,
  "process_stability_event_count": 40,
  "extension_round_summary_count": 5,
  "inherited_event_count": 324,
  "new_event_count": 339,
  "cumulative_event_count": 663
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `landing_report_cold_save_exists`
- [x] `loaded_math11_package`
- [x] `source_is_math11_v11`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `round_count_and_case_count`
- [x] `three_by_two_prompt_shape`
- [x] `carry_heavy_or_high_pressure_count`
- [x] `all_prompts_new_vs_math11`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `revision_events_recorded`
- [x] `local_recompute_events_recorded`
- [x] `partial_rows_recorded`
- [x] `place_shift_recorded`
- [x] `partial_sum_recorded`
- [x] `multi_column_rows_visible`
- [x] `partial_sum_multi_column_visible`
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

Math-13: 三位数乘两位数通过后, 下一步可以做更长随机保持曲线, 或先做 Math-Public 小学数学能力证据总展板。
