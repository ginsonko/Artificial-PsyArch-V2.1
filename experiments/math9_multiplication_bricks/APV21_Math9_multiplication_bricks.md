# APV2.1 Math-9 乘法表与乘法竖式前置积木

Math-9 验证 APV2.1 能否在 Math-8 加减竖式经验基础上, 学到乘法表、重复加法验证、位值平移、部分积和部分积相加等乘法竖式前置积木。

## 结论

- 总体验收: PASS
- seed: 92026
- 乘法事实训练: 81
- 乘法表 teacher-off 探测: 48/48
- hard fact 覆盖: 9
- 重复加法慢验证: 12
- 部分积/位值平移/部分积相加: 12/6/6
- 修订次数: 12
- first-correct 前半/后半: 0.625 -> 0.875
- 第一轮/最后一轮 first-correct: 0.5833 -> 0.9167
- 第一轮/最后一轮 revision: 5 -> 1
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math9_multiplication_bricks\math9_skill_experience_package_v9.json`
- 累计策略: `cumulative_skill_experience_multiplication_bricks_only`
- 边界: 本轮是乘法竖式前置积木, 还不是完整两位数乘法竖式。

## 小白解释

这一步像孩子开始背乘法表, 但不是只背一句口诀。它还会在不稳时用重复加法慢慢验算, 并练习把单个乘法结果写成部分积、按位值平移、再把部分积加起来。

teacher-off 随机探测只给乘法题目, 不给答案或动作提示。v9 保存的是乘法事实共现、重复加法过程、部分积过程、反馈和修订, 不是外部求解器分发表。

证明 AP 已经具备乘法竖式前置积木雏形: 快召回、慢验证、部分积、位值平移和部分积相加。

## 哲学护栏
- 通用为主: 乘法表、重复加法、位值平移、部分积和部分积相加都是可复用积木, 不是完整乘法竖式硬脚本。
- all-SA: 因子、乘号、乘法短语、数量、重复加法过程、部分积、位值平移、行动反馈、认知感受、奖惩都可以进入状态场。
- soft bias: 乘法事实是后天共现和反馈形成的快召回材料, 低把握或手滑时可退回重复加法慢验证。
- teacher-off: 随机探测阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后出现。
- parameterized action: repeat_add/shift_place/write_partial_product/add_partial_rows 全部保留 factor/repeat/place/row/column 参数。
- persistence boundary: v9 保存乘法积木过程、反馈、修订和曲线, 不保存外部求解器分发表。

## Round 曲线

| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 稳定性 |
|---:|---:|---:|---:|---:|---:|
| 1 | 12 | 0.5833 | 1.0 | 5 | 0.38 |
| 2 | 12 | 0.6667 | 1.0 | 4 | 0.53 |
| 3 | 12 | 0.8333 | 1.0 | 2 | 0.68 |
| 4 | 12 | 0.9167 | 1.0 | 1 | 0.83 |

## 典型乘法表探测
### R1: 7 x 4
- 口诀: `四七二十八`
- first: `28`; final: `28`; corrected: `False`
- category: `mixed_fact`; stability/slip: `0.38` / `none`
- tick trace:
  - tick 1800: perceive_multiplication_prompt
  - tick 1801: recall_multiplication_fact_candidate
  - tick 1802: derive_cognitive_feelings
  - tick 1803: write_product_candidate
  - tick 1804: reread_product_candidate
  - tick 1805: reward_feedback
  - tick 1806: derive_closure_feeling

### R1: 5 x 2
- 口诀: `二五十`
- first: `10`; final: `10`; corrected: `False`
- category: `mixed_fact`; stability/slip: `0.38` / `none`
- tick trace:
  - tick 1870: perceive_multiplication_prompt
  - tick 1871: recall_multiplication_fact_candidate
  - tick 1872: derive_cognitive_feelings
  - tick 1873: write_product_candidate
  - tick 1874: reread_product_candidate
  - tick 1875: reward_feedback
  - tick 1876: derive_closure_feeling

### R1: 5 x 6
- 口诀: `五六三十`
- first: `30`; final: `30`; corrected: `False`
- category: `mixed_fact`; stability/slip: `0.38` / `none`
- tick trace:
  - tick 1940: perceive_multiplication_prompt
  - tick 1941: recall_multiplication_fact_candidate
  - tick 1942: derive_cognitive_feelings
  - tick 1943: write_product_candidate
  - tick 1944: reread_product_candidate
  - tick 1945: reward_feedback
  - tick 1946: derive_closure_feeling

### R1: 6 x 8
- 口诀: `六八四十八`
- first: `40`; final: `48`; corrected: `True`
- category: `hard_fact`; stability/slip: `0.38` / `nearby_fact_slip`
- tick trace:
  - tick 2010: perceive_multiplication_prompt
  - tick 2011: recall_multiplication_fact_candidate
  - tick 2012: derive_cognitive_feelings
  - tick 2013: write_product_candidate
  - tick 2014: reread_product_candidate
  - tick 2015: punishment_feedback
  - tick 2016: run_repeated_addition_verify
  - tick 2017: replace_product_candidate
  - tick 2018: reward_feedback_after_revision
  - tick 2019: derive_closure_feeling

### R1: 3 x 9
- 口诀: `三九二十七`
- first: `30`; final: `27`; corrected: `True`
- category: `mixed_fact`; stability/slip: `0.38` / `nearby_fact_slip`
- tick trace:
  - tick 2080: perceive_multiplication_prompt
  - tick 2081: recall_multiplication_fact_candidate
  - tick 2082: derive_cognitive_feelings
  - tick 2083: write_product_candidate
  - tick 2084: reread_product_candidate
  - tick 2085: punishment_feedback
  - tick 2086: run_repeated_addition_verify
  - tick 2087: replace_product_candidate
  - tick 2088: reward_feedback_after_revision
  - tick 2089: derive_closure_feeling

### R1: 2 x 4
- 口诀: `二四八`
- first: `8`; final: `8`; corrected: `False`
- category: `mixed_fact`; stability/slip: `0.38` / `none`
- tick trace:
  - tick 2150: perceive_multiplication_prompt
  - tick 2151: recall_multiplication_fact_candidate
  - tick 2152: derive_cognitive_feelings
  - tick 2153: write_product_candidate
  - tick 2154: reread_product_candidate
  - tick 2155: reward_feedback
  - tick 2156: derive_closure_feeling

### R1: 8 x 8
- 口诀: `八八六十四`
- first: `64`; final: `64`; corrected: `False`
- category: `square_fact`; stability/slip: `0.38` / `none`
- tick trace:
  - tick 2220: perceive_multiplication_prompt
  - tick 2221: recall_multiplication_fact_candidate
  - tick 2222: derive_cognitive_feelings
  - tick 2223: write_product_candidate
  - tick 2224: reread_product_candidate
  - tick 2225: reward_feedback
  - tick 2226: derive_closure_feeling

### R1: 4 x 9
- 口诀: `四九三十六`
- first: `36`; final: `36`; corrected: `False`
- category: `mixed_fact`; stability/slip: `0.38` / `none`
- tick trace:
  - tick 2290: perceive_multiplication_prompt
  - tick 2291: recall_multiplication_fact_candidate
  - tick 2292: derive_cognitive_feelings
  - tick 2293: write_product_candidate
  - tick 2294: reread_product_candidate
  - tick 2295: reward_feedback
  - tick 2296: derive_closure_feeling

### R1: 3 x 6
- 口诀: `三六十八`
- first: `12`; final: `18`; corrected: `True`
- category: `mixed_fact`; stability/slip: `0.38` / `nearby_fact_slip`
- tick trace:
  - tick 2360: perceive_multiplication_prompt
  - tick 2361: recall_multiplication_fact_candidate
  - tick 2362: derive_cognitive_feelings
  - tick 2363: write_product_candidate
  - tick 2364: reread_product_candidate
  - tick 2365: punishment_feedback
  - tick 2366: run_repeated_addition_verify
  - tick 2367: replace_product_candidate
  - tick 2368: reward_feedback_after_revision
  - tick 2369: derive_closure_feeling

### R1: 5 x 4
- 口诀: `四五二十`
- first: `20`; final: `20`; corrected: `False`
- category: `mixed_fact`; stability/slip: `0.38` / `none`
- tick trace:
  - tick 2430: perceive_multiplication_prompt
  - tick 2431: recall_multiplication_fact_candidate
  - tick 2432: derive_cognitive_feelings
  - tick 2433: write_product_candidate
  - tick 2434: reread_product_candidate
  - tick 2435: reward_feedback
  - tick 2436: derive_closure_feeling

### R1: 5 x 9
- 口诀: `五九四十五`
- first: `50`; final: `45`; corrected: `True`
- category: `mixed_fact`; stability/slip: `0.38` / `nearby_fact_slip`
- tick trace:
  - tick 2500: perceive_multiplication_prompt
  - tick 2501: recall_multiplication_fact_candidate
  - tick 2502: derive_cognitive_feelings
  - tick 2503: write_product_candidate
  - tick 2504: reread_product_candidate
  - tick 2505: punishment_feedback
  - tick 2506: run_repeated_addition_verify
  - tick 2507: replace_product_candidate
  - tick 2508: reward_feedback_after_revision
  - tick 2509: derive_closure_feeling

### R1: 6 x 2
- 口诀: `二六十二`
- first: `10`; final: `12`; corrected: `True`
- category: `mixed_fact`; stability/slip: `0.38` / `nearby_fact_slip`
- tick trace:
  - tick 2570: perceive_multiplication_prompt
  - tick 2571: recall_multiplication_fact_candidate
  - tick 2572: derive_cognitive_feelings
  - tick 2573: write_product_candidate
  - tick 2574: reread_product_candidate
  - tick 2575: punishment_feedback
  - tick 2576: run_repeated_addition_verify
  - tick 2577: replace_product_candidate
  - tick 2578: reward_feedback_after_revision
  - tick 2579: derive_closure_feeling

### R2: 8 x 5
- 口诀: `五八四十`
- first: `48`; final: `40`; corrected: `True`
- category: `mixed_fact`; stability/slip: `0.53` / `nearby_fact_slip`
- tick trace:
  - tick 2640: perceive_multiplication_prompt
  - tick 2641: recall_multiplication_fact_candidate
  - tick 2642: derive_cognitive_feelings
  - tick 2643: write_product_candidate
  - tick 2644: reread_product_candidate
  - tick 2645: punishment_feedback
  - tick 2646: run_repeated_addition_verify
  - tick 2647: replace_product_candidate
  - tick 2648: reward_feedback_after_revision
  - tick 2649: derive_closure_feeling

### R2: 6 x 2
- 口诀: `二六十二`
- first: `12`; final: `12`; corrected: `False`
- category: `mixed_fact`; stability/slip: `0.53` / `none`
- tick trace:
  - tick 2710: perceive_multiplication_prompt
  - tick 2711: recall_multiplication_fact_candidate
  - tick 2712: derive_cognitive_feelings
  - tick 2713: write_product_candidate
  - tick 2714: reread_product_candidate
  - tick 2715: reward_feedback
  - tick 2716: derive_closure_feeling

### R2: 7 x 3
- 口诀: `三七二十一`
- first: `21`; final: `21`; corrected: `False`
- category: `mixed_fact`; stability/slip: `0.53` / `none`
- tick trace:
  - tick 2780: perceive_multiplication_prompt
  - tick 2781: recall_multiplication_fact_candidate
  - tick 2782: derive_cognitive_feelings
  - tick 2783: write_product_candidate
  - tick 2784: reread_product_candidate
  - tick 2785: reward_feedback
  - tick 2786: derive_closure_feeling

### R2: 7 x 9
- 口诀: `七九六十三`
- first: `70`; final: `63`; corrected: `True`
- category: `hard_fact`; stability/slip: `0.53` / `nearby_fact_slip`
- tick trace:
  - tick 2850: perceive_multiplication_prompt
  - tick 2851: recall_multiplication_fact_candidate
  - tick 2852: derive_cognitive_feelings
  - tick 2853: write_product_candidate
  - tick 2854: reread_product_candidate
  - tick 2855: punishment_feedback
  - tick 2856: run_repeated_addition_verify
  - tick 2857: replace_product_candidate
  - tick 2858: reward_feedback_after_revision
  - tick 2859: derive_closure_feeling

## 前置积木样例
- `23 x 4` -> raw `92`, shifted `92`, place_shift `0`
- `47 x 6` -> raw `282`, shifted `282`, place_shift `0`
- `58 x 7` -> raw `406`, shifted `406`, place_shift `0`
- `36 x 8` -> raw `288`, shifted `288`, place_shift `0`
- `64 x 5` -> raw `320`, shifted `320`, place_shift `0`
- `79 x 3` -> raw `237`, shifted `237`, place_shift `0`
- `25 x 9 shifted 1` -> raw `225`, shifted `2250`, place_shift `1`
- `42 x 6 shifted 1` -> raw `252`, shifted `2520`, place_shift `1`

## 累计摘要

```json
{
  "fact_training_count": 81,
  "table_probe_count": 48,
  "table_first_correct_count": 36,
  "table_first_correct_rate": 0.75,
  "table_final_correct_count": 48,
  "table_final_correct_rate": 1.0,
  "repeated_addition_verify_count": 12,
  "partial_product_event_count": 12,
  "place_shift_event_count": 6,
  "partial_sum_event_count": 6,
  "feedback_count": 78,
  "reward_count": 66,
  "punishment_count": 12,
  "revision_count": 12,
  "retention_round_summary_count": 4,
  "inherited_event_count": 615,
  "new_event_count": 259,
  "cumulative_event_count": 874
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `loaded_math8_package`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `fact_training_covers_1_to_9`
- [x] `table_probe_count`
- [x] `hard_fact_coverage`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_table_final_results_correct`
- [x] `revision_events_recorded`
- [x] `repeated_addition_verify_recorded`
- [x] `partial_product_events_recorded`
- [x] `place_shift_events_recorded`
- [x] `partial_sum_events_recorded`
- [x] `reward_and_punishment_recorded`
- [x] `second_half_first_correct_improves`
- [x] `last_round_first_correct_improves`
- [x] `last_round_revision_decreases`
- [x] `all_rounds_final_correct`
- [x] `probe_trace_has_fact_recall_feeling_write_reread`
- [x] `partial_product_has_column_carry_trace`
- [x] `partial_sum_reuses_addition_chain`
- [x] `uses_cognitive_feeling_factory`
- [x] `package_has_no_forbidden_terms`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-10 两位数乘法竖式 teacher-off 组合实验: Math-9 若稳定通过, 下一步可以把乘法表、部分积、位值平移和加法列链组合成真正两位数乘法竖式。
