# APV2.1 Math-8 多位数随机保持曲线与跨列技能稳定性

Math-8 验证 APV2.1 的多位数竖式列处理链能在随机题流中保持、修订并逐渐稳定。

## 结论

- 总体验收: PASS
- seed: 82026
- round_count/practice_count: 4/40
- 加法/减法: 20/20
- 三位/四位: 20/20
- 多列传播/跨零借位: 27/5
- 最终正确: 40/40
- 修订次数: 12
- first-correct 前半/后半: 0.55 -> 0.85
- 第一轮/最后一轮 first-correct: 0.5 -> 0.9
- 第一轮/最后一轮 revision: 5 -> 1
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math8_multi_digit_random_retention\math8_skill_experience_package_v8.json`
- 累计策略: `cumulative_skill_experience_multi_digit_random_retention_only`
- 边界: 本轮是多位数随机保持, 还不是任意位数或完整小学数学。

## 小白解释

这一步像孩子不只会老师给过的多位数例题, 而是连续遇到随机 3/4 位新题。它仍然一列一列写, 错了就回看草稿并重算。

题目由固定随机种子生成, v8 保存的是过程、反馈、修订和曲线, 不是题目答案表。

证明多位数竖式能力已经有受控随机保持雏形: 后期 first-correct 提升, revision 减少, final-correct 保持。

## 哲学护栏
- 通用为主: 随机多位数题复用 v7 列处理链, 不是新增题库答案规则。
- all-SA: 随机题、列、位值、行动、行动反馈、carry/borrow、认知感受、奖惩都进入状态场材料。
- soft bias: process_stability 是累计反馈后的软稳定性, 不是强制脚本。
- teacher-off: 随机多位数 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后出现。
- parameterized action: move/write/propagate/recompute/replace 全部保留 column/place/carry/borrow 参数。
- retention boundary: v8 保存随机保持过程、反馈、修订和 round 曲线, 不保存题目答案表。

## Round 曲线

| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 稳定性 |
|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 0.5 | 1.0 | 5 | 0.36 |
| 2 | 10 | 0.6 | 1.0 | 4 | 0.52 |
| 3 | 10 | 0.8 | 1.0 | 2 | 0.68 |
| 4 | 10 | 0.9 | 1.0 | 1 | 0.84 |

## 典型随机题
### R1: 3401 + 6565
```text
 3401
+6565
-----
 9966
```
- category: `add_plain`; first: `9966`; final: `9966`; corrected: `False`
- carry/borrow: `0` / `0`; stability/slip: `0.36` / `none`
- tick trace:
  - tick 1300: perceive_multi_digit_arithmetic_prompt
  - tick 1301: recall_multi_digit_column_chain
  - tick 1302: derive_cognitive_feelings
  - tick 1303: align_columns
  - tick 1304: action_feedback_enter_state_field
  - tick 1305: successor_bias_recall_next_column_action
  - tick 1306: draw_horizontal_line
  - tick 1307: action_feedback_enter_state_field
  - tick 1308: successor_bias_recall_next_column_action
  - tick 1309: move_math_focus
  - tick 1310: action_feedback_enter_state_field
  - tick 1311: successor_bias_recall_next_column_action
  - tick 1312: compute_column_sum
  - tick 1313: write_column_digit
  - tick 1314: action_feedback_enter_state_field
  - tick 1315: successor_bias_recall_next_column_action
  - tick 1316: move_math_focus
  - tick 1317: action_feedback_enter_state_field

### R1: 7245 - 6344
```text
 7245
-6344
-----
  901
```
- category: `subtract_plain`; first: `901`; final: `901`; corrected: `False`
- carry/borrow: `0` / `1`; stability/slip: `0.36` / `none`
- tick trace:
  - tick 1395: perceive_multi_digit_arithmetic_prompt
  - tick 1396: recall_multi_digit_column_chain
  - tick 1397: derive_cognitive_feelings
  - tick 1398: align_columns
  - tick 1399: action_feedback_enter_state_field
  - tick 1400: successor_bias_recall_next_column_action
  - tick 1401: draw_horizontal_line
  - tick 1402: action_feedback_enter_state_field
  - tick 1403: successor_bias_recall_next_column_action
  - tick 1404: move_math_focus
  - tick 1405: action_feedback_enter_state_field
  - tick 1406: successor_bias_recall_next_column_action
  - tick 1407: compute_column_difference
  - tick 1408: write_column_digit
  - tick 1409: action_feedback_enter_state_field
  - tick 1410: successor_bias_recall_next_column_action
  - tick 1411: move_math_focus
  - tick 1412: action_feedback_enter_state_field

### R1: 802 - 329
```text
  802
- 329
-----
  473
```
- category: `subtract_multi_borrow`; first: `473`; final: `473`; corrected: `False`
- carry/borrow: `0` / `2`; stability/slip: `0.36` / `none`
- tick trace:
  - tick 1490: perceive_multi_digit_arithmetic_prompt
  - tick 1491: recall_multi_digit_column_chain
  - tick 1492: derive_cognitive_feelings
  - tick 1493: align_columns
  - tick 1494: action_feedback_enter_state_field
  - tick 1495: successor_bias_recall_next_column_action
  - tick 1496: draw_horizontal_line
  - tick 1497: action_feedback_enter_state_field
  - tick 1498: successor_bias_recall_next_column_action
  - tick 1499: move_math_focus
  - tick 1500: action_feedback_enter_state_field
  - tick 1501: successor_bias_recall_next_column_action
  - tick 1502: propagate_borrow
  - tick 1503: propagate_borrow
  - tick 1504: compute_column_difference
  - tick 1505: write_column_digit
  - tick 1506: action_feedback_enter_state_field
  - tick 1507: successor_bias_recall_next_column_action

### R1: 360 + 185
```text
  360
+ 185
-----
  545
```
- category: `add_plain`; first: `545`; final: `545`; corrected: `False`
- carry/borrow: `1` / `0`; stability/slip: `0.36` / `none`
- tick trace:
  - tick 1585: perceive_multi_digit_arithmetic_prompt
  - tick 1586: recall_multi_digit_column_chain
  - tick 1587: derive_cognitive_feelings
  - tick 1588: align_columns
  - tick 1589: action_feedback_enter_state_field
  - tick 1590: successor_bias_recall_next_column_action
  - tick 1591: draw_horizontal_line
  - tick 1592: action_feedback_enter_state_field
  - tick 1593: successor_bias_recall_next_column_action
  - tick 1594: move_math_focus
  - tick 1595: action_feedback_enter_state_field
  - tick 1596: successor_bias_recall_next_column_action
  - tick 1597: compute_column_sum
  - tick 1598: write_column_digit
  - tick 1599: action_feedback_enter_state_field
  - tick 1600: successor_bias_recall_next_column_action
  - tick 1601: move_math_focus
  - tick 1602: action_feedback_enter_state_field

### R1: 5589 + 2762
```text
 5589
+2762
-----
 8351
```
- category: `add_multi_carry`; first: `7351`; final: `8351`; corrected: `True`
- carry/borrow: `3` / `0`; stability/slip: `0.36` / `drop_highest_carry`
- tick trace:
  - tick 1680: perceive_multi_digit_arithmetic_prompt
  - tick 1681: recall_multi_digit_column_chain
  - tick 1682: derive_cognitive_feelings
  - tick 1683: align_columns
  - tick 1684: action_feedback_enter_state_field
  - tick 1685: successor_bias_recall_next_column_action
  - tick 1686: draw_horizontal_line
  - tick 1687: action_feedback_enter_state_field
  - tick 1688: successor_bias_recall_next_column_action
  - tick 1689: move_math_focus
  - tick 1690: action_feedback_enter_state_field
  - tick 1691: successor_bias_recall_next_column_action
  - tick 1692: compute_column_sum
  - tick 1693: propagate_carry
  - tick 1694: write_column_digit
  - tick 1695: action_feedback_enter_state_field
  - tick 1696: successor_bias_recall_next_column_action
  - tick 1697: move_math_focus

### R1: 697 + 293
```text
  697
+ 293
-----
  990
```
- category: `add_multi_carry`; first: `990`; final: `990`; corrected: `False`
- carry/borrow: `2` / `0`; stability/slip: `0.36` / `none`
- tick trace:
  - tick 1775: perceive_multi_digit_arithmetic_prompt
  - tick 1776: recall_multi_digit_column_chain
  - tick 1777: derive_cognitive_feelings
  - tick 1778: align_columns
  - tick 1779: action_feedback_enter_state_field
  - tick 1780: successor_bias_recall_next_column_action
  - tick 1781: draw_horizontal_line
  - tick 1782: action_feedback_enter_state_field
  - tick 1783: successor_bias_recall_next_column_action
  - tick 1784: move_math_focus
  - tick 1785: action_feedback_enter_state_field
  - tick 1786: successor_bias_recall_next_column_action
  - tick 1787: compute_column_sum
  - tick 1788: propagate_carry
  - tick 1789: write_column_digit
  - tick 1790: action_feedback_enter_state_field
  - tick 1791: successor_bias_recall_next_column_action
  - tick 1792: move_math_focus

### R1: 9000 - 7677
```text
 9000
-7677
-----
 1323
```
- category: `subtract_cross_zero_borrow`; first: `1333`; final: `1323`; corrected: `True`
- carry/borrow: `0` / `3`; stability/slip: `0.36` / `missing_borrow_chain`
- tick trace:
  - tick 1870: perceive_multi_digit_arithmetic_prompt
  - tick 1871: recall_multi_digit_column_chain
  - tick 1872: derive_cognitive_feelings
  - tick 1873: align_columns
  - tick 1874: action_feedback_enter_state_field
  - tick 1875: successor_bias_recall_next_column_action
  - tick 1876: draw_horizontal_line
  - tick 1877: action_feedback_enter_state_field
  - tick 1878: successor_bias_recall_next_column_action
  - tick 1879: move_math_focus
  - tick 1880: action_feedback_enter_state_field
  - tick 1881: successor_bias_recall_next_column_action
  - tick 1882: propagate_borrow
  - tick 1883: propagate_borrow
  - tick 1884: propagate_borrow
  - tick 1885: compute_column_difference
  - tick 1886: write_column_digit
  - tick 1887: action_feedback_enter_state_field

### R1: 756 + 194
```text
  756
+ 194
-----
  950
```
- category: `add_multi_carry`; first: `1050`; final: `950`; corrected: `True`
- carry/borrow: `2` / `0`; stability/slip: `0.36` / `middle_digit_slip`
- tick trace:
  - tick 1965: perceive_multi_digit_arithmetic_prompt
  - tick 1966: recall_multi_digit_column_chain
  - tick 1967: derive_cognitive_feelings
  - tick 1968: align_columns
  - tick 1969: action_feedback_enter_state_field
  - tick 1970: successor_bias_recall_next_column_action
  - tick 1971: draw_horizontal_line
  - tick 1972: action_feedback_enter_state_field
  - tick 1973: successor_bias_recall_next_column_action
  - tick 1974: move_math_focus
  - tick 1975: action_feedback_enter_state_field
  - tick 1976: successor_bias_recall_next_column_action
  - tick 1977: compute_column_sum
  - tick 1978: propagate_carry
  - tick 1979: write_column_digit
  - tick 1980: action_feedback_enter_state_field
  - tick 1981: successor_bias_recall_next_column_action
  - tick 1982: move_math_focus

### R1: 4611 - 548
```text
 4611
- 548
-----
 4063
```
- category: `subtract_multi_borrow`; first: `4073`; final: `4063`; corrected: `True`
- carry/borrow: `0` / `2`; stability/slip: `0.36` / `missing_borrow_chain`
- tick trace:
  - tick 2060: perceive_multi_digit_arithmetic_prompt
  - tick 2061: recall_multi_digit_column_chain
  - tick 2062: derive_cognitive_feelings
  - tick 2063: align_columns
  - tick 2064: action_feedback_enter_state_field
  - tick 2065: successor_bias_recall_next_column_action
  - tick 2066: draw_horizontal_line
  - tick 2067: action_feedback_enter_state_field
  - tick 2068: successor_bias_recall_next_column_action
  - tick 2069: move_math_focus
  - tick 2070: action_feedback_enter_state_field
  - tick 2071: successor_bias_recall_next_column_action
  - tick 2072: propagate_borrow
  - tick 2073: compute_column_difference
  - tick 2074: write_column_digit
  - tick 2075: action_feedback_enter_state_field
  - tick 2076: successor_bias_recall_next_column_action
  - tick 2077: move_math_focus

### R1: 502 - 331
```text
  502
- 331
-----
  171
```
- category: `subtract_cross_zero_borrow`; first: `181`; final: `171`; corrected: `True`
- carry/borrow: `0` / `1`; stability/slip: `0.36` / `missing_borrow_chain`
- tick trace:
  - tick 2155: perceive_multi_digit_arithmetic_prompt
  - tick 2156: recall_multi_digit_column_chain
  - tick 2157: derive_cognitive_feelings
  - tick 2158: align_columns
  - tick 2159: action_feedback_enter_state_field
  - tick 2160: successor_bias_recall_next_column_action
  - tick 2161: draw_horizontal_line
  - tick 2162: action_feedback_enter_state_field
  - tick 2163: successor_bias_recall_next_column_action
  - tick 2164: move_math_focus
  - tick 2165: action_feedback_enter_state_field
  - tick 2166: successor_bias_recall_next_column_action
  - tick 2167: compute_column_difference
  - tick 2168: write_column_digit
  - tick 2169: action_feedback_enter_state_field
  - tick 2170: successor_bias_recall_next_column_action
  - tick 2171: move_math_focus
  - tick 2172: action_feedback_enter_state_field

### R2: 156 + 762
```text
  156
+ 762
-----
  918
```
- category: `add_plain`; first: `918`; final: `918`; corrected: `False`
- carry/borrow: `1` / `0`; stability/slip: `0.52` / `none`
- tick trace:
  - tick 2250: perceive_multi_digit_arithmetic_prompt
  - tick 2251: recall_multi_digit_column_chain
  - tick 2252: derive_cognitive_feelings
  - tick 2253: align_columns
  - tick 2254: action_feedback_enter_state_field
  - tick 2255: successor_bias_recall_next_column_action
  - tick 2256: draw_horizontal_line
  - tick 2257: action_feedback_enter_state_field
  - tick 2258: successor_bias_recall_next_column_action
  - tick 2259: move_math_focus
  - tick 2260: action_feedback_enter_state_field
  - tick 2261: successor_bias_recall_next_column_action
  - tick 2262: compute_column_sum
  - tick 2263: write_column_digit
  - tick 2264: action_feedback_enter_state_field
  - tick 2265: successor_bias_recall_next_column_action
  - tick 2266: move_math_focus
  - tick 2267: action_feedback_enter_state_field

### R2: 6608 + 2839
```text
 6608
+2839
-----
 9447
```
- category: `add_plain`; first: `9447`; final: `9447`; corrected: `False`
- carry/borrow: `2` / `0`; stability/slip: `0.52` / `none`
- tick trace:
  - tick 2345: perceive_multi_digit_arithmetic_prompt
  - tick 2346: recall_multi_digit_column_chain
  - tick 2347: derive_cognitive_feelings
  - tick 2348: align_columns
  - tick 2349: action_feedback_enter_state_field
  - tick 2350: successor_bias_recall_next_column_action
  - tick 2351: draw_horizontal_line
  - tick 2352: action_feedback_enter_state_field
  - tick 2353: successor_bias_recall_next_column_action
  - tick 2354: move_math_focus
  - tick 2355: action_feedback_enter_state_field
  - tick 2356: successor_bias_recall_next_column_action
  - tick 2357: compute_column_sum
  - tick 2358: propagate_carry
  - tick 2359: write_column_digit
  - tick 2360: action_feedback_enter_state_field
  - tick 2361: successor_bias_recall_next_column_action
  - tick 2362: move_math_focus

### R2: 444 - 359
```text
  444
- 359
-----
   85
```
- category: `subtract_multi_borrow`; first: `95`; final: `85`; corrected: `True`
- carry/borrow: `0` / `2`; stability/slip: `0.52` / `missing_borrow_chain`
- tick trace:
  - tick 2440: perceive_multi_digit_arithmetic_prompt
  - tick 2441: recall_multi_digit_column_chain
  - tick 2442: derive_cognitive_feelings
  - tick 2443: align_columns
  - tick 2444: action_feedback_enter_state_field
  - tick 2445: successor_bias_recall_next_column_action
  - tick 2446: draw_horizontal_line
  - tick 2447: action_feedback_enter_state_field
  - tick 2448: successor_bias_recall_next_column_action
  - tick 2449: move_math_focus
  - tick 2450: action_feedback_enter_state_field
  - tick 2451: successor_bias_recall_next_column_action
  - tick 2452: propagate_borrow
  - tick 2453: compute_column_difference
  - tick 2454: write_column_digit
  - tick 2455: action_feedback_enter_state_field
  - tick 2456: successor_bias_recall_next_column_action
  - tick 2457: move_math_focus

### R2: 851 + 118
```text
  851
+ 118
-----
  969
```
- category: `add_plain`; first: `969`; final: `969`; corrected: `False`
- carry/borrow: `0` / `0`; stability/slip: `0.52` / `none`
- tick trace:
  - tick 2535: perceive_multi_digit_arithmetic_prompt
  - tick 2536: recall_multi_digit_column_chain
  - tick 2537: derive_cognitive_feelings
  - tick 2538: align_columns
  - tick 2539: action_feedback_enter_state_field
  - tick 2540: successor_bias_recall_next_column_action
  - tick 2541: draw_horizontal_line
  - tick 2542: action_feedback_enter_state_field
  - tick 2543: successor_bias_recall_next_column_action
  - tick 2544: move_math_focus
  - tick 2545: action_feedback_enter_state_field
  - tick 2546: successor_bias_recall_next_column_action
  - tick 2547: compute_column_sum
  - tick 2548: write_column_digit
  - tick 2549: action_feedback_enter_state_field
  - tick 2550: successor_bias_recall_next_column_action
  - tick 2551: move_math_focus
  - tick 2552: action_feedback_enter_state_field

### R2: 7594 + 725
```text
 7594
+ 725
-----
 8319
```
- category: `add_multi_carry`; first: `7319`; final: `8319`; corrected: `True`
- carry/borrow: `2` / `0`; stability/slip: `0.52` / `drop_highest_carry`
- tick trace:
  - tick 2630: perceive_multi_digit_arithmetic_prompt
  - tick 2631: recall_multi_digit_column_chain
  - tick 2632: derive_cognitive_feelings
  - tick 2633: align_columns
  - tick 2634: action_feedback_enter_state_field
  - tick 2635: successor_bias_recall_next_column_action
  - tick 2636: draw_horizontal_line
  - tick 2637: action_feedback_enter_state_field
  - tick 2638: successor_bias_recall_next_column_action
  - tick 2639: move_math_focus
  - tick 2640: action_feedback_enter_state_field
  - tick 2641: successor_bias_recall_next_column_action
  - tick 2642: compute_column_sum
  - tick 2643: write_column_digit
  - tick 2644: action_feedback_enter_state_field
  - tick 2645: successor_bias_recall_next_column_action
  - tick 2646: move_math_focus
  - tick 2647: action_feedback_enter_state_field

### R2: 3001 - 2283
```text
 3001
-2283
-----
  718
```
- category: `subtract_cross_zero_borrow`; first: `728`; final: `718`; corrected: `True`
- carry/borrow: `0` / `3`; stability/slip: `0.52` / `missing_borrow_chain`
- tick trace:
  - tick 2725: perceive_multi_digit_arithmetic_prompt
  - tick 2726: recall_multi_digit_column_chain
  - tick 2727: derive_cognitive_feelings
  - tick 2728: align_columns
  - tick 2729: action_feedback_enter_state_field
  - tick 2730: successor_bias_recall_next_column_action
  - tick 2731: draw_horizontal_line
  - tick 2732: action_feedback_enter_state_field
  - tick 2733: successor_bias_recall_next_column_action
  - tick 2734: move_math_focus
  - tick 2735: action_feedback_enter_state_field
  - tick 2736: successor_bias_recall_next_column_action
  - tick 2737: propagate_borrow
  - tick 2738: propagate_borrow
  - tick 2739: propagate_borrow
  - tick 2740: compute_column_difference
  - tick 2741: write_column_digit
  - tick 2742: action_feedback_enter_state_field

## 累计摘要

```json
{
  "practice_count": 40,
  "first_correct_count": 28,
  "first_correct_rate": 0.7,
  "final_correct_count": 40,
  "final_correct_rate": 1.0,
  "feedback_count": 52,
  "reward_count": 40,
  "punishment_count": 12,
  "revision_count": 12,
  "process_stability_event_count": 40,
  "retention_round_summary_count": 4,
  "inherited_event_count": 457,
  "new_event_count": 148,
  "cumulative_event_count": 605
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `loaded_math7_package`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `round_count_and_case_count`
- [x] `add_sub_case_count`
- [x] `three_four_digit_case_count`
- [x] `multi_propagation_case_count`
- [x] `cross_zero_borrow_case_count`
- [x] `mostly_new_random_prompts`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `revision_events_recorded`
- [x] `reward_and_punishment_recorded`
- [x] `second_half_first_correct_improves`
- [x] `last_round_first_correct_improves`
- [x] `last_round_revision_decreases`
- [x] `all_rounds_final_correct`
- [x] `all_cases_have_multi_digit_trace`
- [x] `all_cases_move_and_write_multiple_columns`
- [x] `multi_propagation_visible`
- [x] `cross_zero_borrow_has_multiple_propagations`
- [x] `action_feedback_chain_visible`
- [x] `wrong_cases_have_punishment`
- [x] `revised_cases_have_reward`
- [x] `revised_cases_have_reread_recompute_replace`
- [x] `uses_cognitive_feeling_factory`
- [x] `no_lookup_or_teacher_answer_terms_in_package`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-9 乘法表与乘法竖式前置积木: 多位数加减若稳定通过, 下一步应进入乘法表、重复加法和乘法竖式前置技能。
