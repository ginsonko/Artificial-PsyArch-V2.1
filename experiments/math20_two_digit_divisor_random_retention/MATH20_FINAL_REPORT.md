# APV2.1 Math-20 两位数除数竖式随机保持曲线

Math-20 验证 APV2.1 的两位数除数竖式除法能否从 Math-19 的组合雏形进入更长随机题流保持。它关注趋势: 早期允许错商、漏零商位和余数边界错, 后期通过回读、反向验算、奖惩反馈和经验累计逐渐稳定。

## 结论

- 总体验收: PASS
- seed: 202026
- 随机 teacher-off 题流: 120 题 / 10 轮
- 零商位 / 三位商 / 有余数 / 整除 / 高压力: 42 / 72 / 89 / 31 / 77
- 最终正确: 120/120
- 首次正确 / 提交正确: 89 / 106
- 修订次数 / 提交前 / 奖惩后: 31 / 17 / 14
- first-correct 前半/后半: 0.5833 -> 0.9
- 第一轮/最后一轮 first-correct: 0.4167 -> 0.9167
- 第一轮/最后一轮 revision: 7 -> 1
- 累计经验包: `H:\AP原型实验第二期\APV2.1_RELEASE\Artificial-PsyArch-V2.1\experiments\math20_two_digit_divisor_random_retention\math20_skill_experience_package_v20.json`
- 累计策略: `cumulative_skill_experience_two_digit_divisor_vertical_division_random_retention_only`
- 无答案表证据: teacher-off 阶段只输入题目本身; 经验包保存过程、反馈、修订和曲线。
- 边界: 本轮证明两位数除数竖式随机保持, 不宣称完整小学数学全部完成。

## 小白解释

这一步像孩子做大量随机除法练习: 一开始还会估商错、漏 0、余数不对, 但越练越能第一次就写对。

teacher-off 阶段只给题目, 不给答案或调商方向。经验包保存的是过程、回读、反馈和曲线, 不是题目到答案的查询表。

如果通过, 说明两位数除数竖式除法不只是受控跑通, 还能在更长随机题流里保持并稳定。

它还不等于全部小学数学, 还没有覆盖小数、分数、单位换算、应用题和开放世界文本理解。

## 它是怎么修的

提交前修订来自回读竖式、反向验算和余数边界不闭合; 没有教师答案参与。

提交后修订来自惩罚反馈; feedback 的 answer_payload 为空, 只触发重跑完整竖式链。

## 哲学护栏
- 通用为主: Math-20 继承 v19 竖式除法经验包, 不新增答案求解器。
- all-SA: 题目、行动参数、局部余数、认知感受、反馈和奖惩都作为状态场材料。
- soft bias: 保持曲线来自回读、反向验算、余数边界、奖惩反馈和经验累计, 不是硬规则。
- teacher-off: 每道随机题只给题目本身, state_items/action_biases/feedback 全为空。
- practice curve: 验收看 first-correct 上升、revision 下降、最终闭合稳定。
- retention policy: soft_two_digit_divisor_vertical_retention_weight_not_hard_rule and cumulative_skill_experience_two_digit_divisor_vertical_division_random_retention_only.

## 后续小学数学规划
- Math-21: 除法应用题和验算式书写。
- Math-22: 小数除法前置积木。
- 后续: 分数、单位换算、混合运算和面向小白的数学能力总展板。

## Round 曲线

| Round | 题数 | 首次正确率 | 提交正确率 | 最终正确率 | 修订 | 反馈后修订 | 零商位 | 高压力 | 稳定度 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 12 | 0.4167 | 0.4167 | 1.0 | 7 | 7 | 6 | 10 | 0.28 |
| 2 | 12 | 0.5 | 0.75 | 1.0 | 6 | 3 | 7 | 9 | 0.355 |
| 3 | 12 | 0.5833 | 0.9167 | 1.0 | 5 | 1 | 5 | 7 | 0.43 |
| 4 | 12 | 0.6667 | 0.9167 | 1.0 | 4 | 1 | 4 | 7 | 0.505 |
| 5 | 12 | 0.75 | 0.9167 | 1.0 | 3 | 1 | 5 | 10 | 0.58 |
| 6 | 12 | 0.8333 | 1.0 | 1.0 | 2 | 0 | 2 | 8 | 0.655 |
| 7 | 12 | 0.9167 | 1.0 | 1.0 | 1 | 0 | 2 | 7 | 0.73 |
| 8 | 12 | 0.9167 | 1.0 | 1.0 | 1 | 0 | 2 | 6 | 0.805 |
| 9 | 12 | 0.9167 | 0.9167 | 1.0 | 1 | 1 | 6 | 7 | 0.88 |
| 10 | 12 | 0.9167 | 1.0 | 1.0 | 1 | 0 | 3 | 6 | 0.94 |

## 典型随机题
### R1: 7722 / 25
- 最终: 商 `308`, 余数 `22`
- first / submit / final: `{'quotient': 38, 'remainder': 22}` / `{'quotient': 38, 'remainder': 22}` / `{'quotient': 308, 'remainder': 22}`
- pressure / source / reason: `10` / `post_feedback_punishment` / `omit_zero_quotient_place_in_full_vertical_chain`
- vertical rows:
  - step 1: prefix=7, q_digit=None, product=0, remainder=7
  - step 2: prefix=77, q_digit=3, product=75, remainder=2
  - step 3: prefix=22, q_digit=0, product=0, remainder=22
  - step 4: prefix=222, q_digit=8, product=200, remainder=22
- tick trace:
  - tick 10400: perceive_two_digit_vertical_division_prompt
  - tick 10401: recall_retained_two_digit_trial_adjust_chain
  - tick 10402: bring_down_digit
  - tick 10403: bring_down_digit
  - tick 10404: estimate_two_digit_trial_quotient_digit
  - tick 10405: trial_multiply_estimated_digit
  - tick 10406: compare_trial_product_to_prefix
  - tick 10407: multiply_back_quotient_digit
  - tick 10408: subtract_trial_product
  - tick 10409: check_partial_remainder_boundary
  - tick 10410: bring_down_digit
  - tick 10411: estimate_two_digit_trial_quotient_digit
  - tick 10412: trial_multiply_estimated_digit
  - tick 10413: compare_trial_product_to_prefix
  - tick 10414: multiply_back_quotient_digit
  - tick 10415: subtract_trial_product
  - tick 10416: check_partial_remainder_boundary
  - tick 10417: bring_down_digit
  - tick 10418: estimate_two_digit_trial_quotient_digit
  - tick 10419: trial_multiply_estimated_digit
  - tick 10420: compare_trial_product_to_prefix
  - tick 10421: multiply_back_quotient_digit
  - tick 10422: subtract_trial_product
  - tick 10423: check_partial_remainder_boundary

### R1: 14863 / 89
- 最终: 商 `167`, 余数 `0`
- first / submit / final: `{'quotient': 166, 'remainder': 89}` / `{'quotient': 166, 'remainder': 89}` / `{'quotient': 167, 'remainder': 0}`
- pressure / source / reason: `8` / `post_feedback_punishment` / `partial_remainder_boundary_not_closed`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=14, q_digit=None, product=0, remainder=14
  - step 3: prefix=148, q_digit=1, product=89, remainder=59
  - step 4: prefix=596, q_digit=6, product=534, remainder=62
  - step 5: prefix=623, q_digit=7, product=623, remainder=0
- tick trace:
  - tick 10535: perceive_two_digit_vertical_division_prompt
  - tick 10536: recall_retained_two_digit_trial_adjust_chain
  - tick 10537: bring_down_digit
  - tick 10538: bring_down_digit
  - tick 10539: bring_down_digit
  - tick 10540: estimate_two_digit_trial_quotient_digit
  - tick 10541: trial_multiply_estimated_digit
  - tick 10542: compare_trial_product_to_prefix
  - tick 10543: multiply_back_quotient_digit
  - tick 10544: subtract_trial_product
  - tick 10545: check_partial_remainder_boundary
  - tick 10546: bring_down_digit
  - tick 10547: estimate_two_digit_trial_quotient_digit
  - tick 10548: trial_multiply_estimated_digit
  - tick 10549: compare_trial_product_to_prefix
  - tick 10550: multiply_back_quotient_digit
  - tick 10551: subtract_trial_product
  - tick 10552: check_partial_remainder_boundary
  - tick 10553: bring_down_digit
  - tick 10554: estimate_two_digit_trial_quotient_digit
  - tick 10555: trial_multiply_estimated_digit
  - tick 10556: compare_trial_product_to_prefix
  - tick 10557: multiply_back_quotient_digit
  - tick 10558: subtract_trial_product

### R1: 22817 / 67
- 最终: 商 `340`, 余数 `37`
- first / submit / final: `{'quotient': 339, 'remainder': 37}` / `{'quotient': 339, 'remainder': 37}` / `{'quotient': 340, 'remainder': 37}`
- pressure / source / reason: `8` / `post_feedback_punishment` / `omit_zero_quotient_place_in_full_vertical_chain`
- vertical rows:
  - step 1: prefix=2, q_digit=None, product=0, remainder=2
  - step 2: prefix=22, q_digit=None, product=0, remainder=22
  - step 3: prefix=228, q_digit=3, product=201, remainder=27
  - step 4: prefix=271, q_digit=4, product=268, remainder=3
  - step 5: prefix=37, q_digit=0, product=0, remainder=37
- tick trace:
  - tick 10670: perceive_two_digit_vertical_division_prompt
  - tick 10671: recall_retained_two_digit_trial_adjust_chain
  - tick 10672: bring_down_digit
  - tick 10673: bring_down_digit
  - tick 10674: bring_down_digit
  - tick 10675: estimate_two_digit_trial_quotient_digit
  - tick 10676: trial_multiply_estimated_digit
  - tick 10677: compare_trial_product_to_prefix
  - tick 10678: multiply_back_quotient_digit
  - tick 10679: subtract_trial_product
  - tick 10680: check_partial_remainder_boundary
  - tick 10681: bring_down_digit
  - tick 10682: estimate_two_digit_trial_quotient_digit
  - tick 10683: trial_multiply_estimated_digit
  - tick 10684: compare_trial_product_to_prefix
  - tick 10685: multiply_back_quotient_digit
  - tick 10686: subtract_trial_product
  - tick 10687: check_partial_remainder_boundary
  - tick 10688: bring_down_digit
  - tick 10689: estimate_two_digit_trial_quotient_digit
  - tick 10690: trial_multiply_estimated_digit
  - tick 10691: compare_trial_product_to_prefix
  - tick 10692: multiply_back_quotient_digit
  - tick 10693: subtract_trial_product

### R1: 15195 / 95
- 最终: 商 `159`, 余数 `90`
- first / submit / final: `{'quotient': 160, 'remainder': 0}` / `{'quotient': 160, 'remainder': 0}` / `{'quotient': 159, 'remainder': 90}`
- pressure / source / reason: `10` / `post_feedback_punishment` / `over_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=15, q_digit=None, product=0, remainder=15
  - step 3: prefix=151, q_digit=1, product=95, remainder=56
  - step 4: prefix=569, q_digit=5, product=475, remainder=94
  - step 5: prefix=945, q_digit=9, product=855, remainder=90
- tick trace:
  - tick 10805: perceive_two_digit_vertical_division_prompt
  - tick 10806: recall_retained_two_digit_trial_adjust_chain
  - tick 10807: bring_down_digit
  - tick 10808: bring_down_digit
  - tick 10809: bring_down_digit
  - tick 10810: estimate_two_digit_trial_quotient_digit
  - tick 10811: trial_multiply_estimated_digit
  - tick 10812: compare_trial_product_to_prefix
  - tick 10813: multiply_back_quotient_digit
  - tick 10814: subtract_trial_product
  - tick 10815: check_partial_remainder_boundary
  - tick 10816: bring_down_digit
  - tick 10817: estimate_two_digit_trial_quotient_digit
  - tick 10818: trial_multiply_estimated_digit
  - tick 10819: compare_trial_product_to_prefix
  - tick 10820: multiply_back_quotient_digit
  - tick 10821: subtract_trial_product
  - tick 10822: check_partial_remainder_boundary
  - tick 10823: bring_down_digit
  - tick 10824: estimate_two_digit_trial_quotient_digit
  - tick 10825: trial_multiply_estimated_digit
  - tick 10826: compare_trial_product_to_prefix
  - tick 10827: multiply_back_quotient_digit
  - tick 10828: subtract_trial_product

### R1: 2232 / 81
- 最终: 商 `27`, 余数 `45`
- first / submit / final: `{'quotient': 26, 'remainder': 126}` / `{'quotient': 26, 'remainder': 126}` / `{'quotient': 27, 'remainder': 45}`
- pressure / source / reason: `6` / `post_feedback_punishment` / `under_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=2, q_digit=None, product=0, remainder=2
  - step 2: prefix=22, q_digit=None, product=0, remainder=22
  - step 3: prefix=223, q_digit=2, product=162, remainder=61
  - step 4: prefix=612, q_digit=7, product=567, remainder=45
- tick trace:
  - tick 10940: perceive_two_digit_vertical_division_prompt
  - tick 10941: recall_retained_two_digit_trial_adjust_chain
  - tick 10942: bring_down_digit
  - tick 10943: bring_down_digit
  - tick 10944: bring_down_digit
  - tick 10945: estimate_two_digit_trial_quotient_digit
  - tick 10946: trial_multiply_estimated_digit
  - tick 10947: compare_trial_product_to_prefix
  - tick 10948: multiply_back_quotient_digit
  - tick 10949: subtract_trial_product
  - tick 10950: check_partial_remainder_boundary
  - tick 10951: bring_down_digit
  - tick 10952: estimate_two_digit_trial_quotient_digit
  - tick 10953: trial_multiply_estimated_digit
  - tick 10954: compare_trial_product_to_prefix
  - tick 10955: multiply_back_quotient_digit
  - tick 10956: subtract_trial_product
  - tick 10957: check_partial_remainder_boundary
  - tick 10958: write_two_digit_vertical_division_candidate
  - tick 10959: reread_two_digit_vertical_division_draft
  - tick 10960: derive_two_digit_vertical_cognitive_feelings
  - tick 10961: reverse_multiply_full_quotient_and_remainder
  - tick 10962: check_final_remainder_boundary
  - tick 10963: computation_pressure_or_early_practice_allows_wrong_submit

### R1: 3184 / 91
- 最终: 商 `34`, 余数 `90`
- first / submit / final: `{'quotient': 33, 'remainder': 181}` / `{'quotient': 33, 'remainder': 181}` / `{'quotient': 34, 'remainder': 90}`
- pressure / source / reason: `7` / `post_feedback_punishment` / `partial_remainder_boundary_not_closed`
- vertical rows:
  - step 1: prefix=3, q_digit=None, product=0, remainder=3
  - step 2: prefix=31, q_digit=None, product=0, remainder=31
  - step 3: prefix=318, q_digit=3, product=273, remainder=45
  - step 4: prefix=454, q_digit=4, product=364, remainder=90
- tick trace:
  - tick 11075: perceive_two_digit_vertical_division_prompt
  - tick 11076: recall_retained_two_digit_trial_adjust_chain
  - tick 11077: bring_down_digit
  - tick 11078: bring_down_digit
  - tick 11079: bring_down_digit
  - tick 11080: estimate_two_digit_trial_quotient_digit
  - tick 11081: trial_multiply_estimated_digit
  - tick 11082: compare_trial_product_to_prefix
  - tick 11083: multiply_back_quotient_digit
  - tick 11084: subtract_trial_product
  - tick 11085: check_partial_remainder_boundary
  - tick 11086: bring_down_digit
  - tick 11087: estimate_two_digit_trial_quotient_digit
  - tick 11088: trial_multiply_estimated_digit
  - tick 11089: compare_trial_product_to_prefix
  - tick 11090: multiply_back_quotient_digit
  - tick 11091: subtract_trial_product
  - tick 11092: check_partial_remainder_boundary
  - tick 11093: write_two_digit_vertical_division_candidate
  - tick 11094: reread_two_digit_vertical_division_draft
  - tick 11095: derive_two_digit_vertical_cognitive_feelings
  - tick 11096: reverse_multiply_full_quotient_and_remainder
  - tick 11097: check_final_remainder_boundary
  - tick 11098: computation_pressure_or_early_practice_allows_wrong_submit

### R1: 3520 / 88
- 最终: 商 `40`, 余数 `0`
- first / submit / final: `{'quotient': 39, 'remainder': 0}` / `{'quotient': 39, 'remainder': 0}` / `{'quotient': 40, 'remainder': 0}`
- pressure / source / reason: `8` / `post_feedback_punishment` / `omit_zero_quotient_place_in_full_vertical_chain`
- vertical rows:
  - step 1: prefix=3, q_digit=None, product=0, remainder=3
  - step 2: prefix=35, q_digit=None, product=0, remainder=35
  - step 3: prefix=352, q_digit=4, product=352, remainder=0
  - step 4: prefix=0, q_digit=0, product=0, remainder=0
- tick trace:
  - tick 11210: perceive_two_digit_vertical_division_prompt
  - tick 11211: recall_retained_two_digit_trial_adjust_chain
  - tick 11212: bring_down_digit
  - tick 11213: bring_down_digit
  - tick 11214: bring_down_digit
  - tick 11215: estimate_two_digit_trial_quotient_digit
  - tick 11216: trial_multiply_estimated_digit
  - tick 11217: compare_trial_product_to_prefix
  - tick 11218: multiply_back_quotient_digit
  - tick 11219: subtract_trial_product
  - tick 11220: check_partial_remainder_boundary
  - tick 11221: bring_down_digit
  - tick 11222: estimate_two_digit_trial_quotient_digit
  - tick 11223: trial_multiply_estimated_digit
  - tick 11224: compare_trial_product_to_prefix
  - tick 11225: multiply_back_quotient_digit
  - tick 11226: subtract_trial_product
  - tick 11227: check_partial_remainder_boundary
  - tick 11228: write_two_digit_vertical_division_candidate
  - tick 11229: reread_two_digit_vertical_division_draft
  - tick 11230: derive_two_digit_vertical_cognitive_feelings
  - tick 11231: reverse_multiply_full_quotient_and_remainder
  - tick 11232: check_final_remainder_boundary
  - tick 11233: computation_pressure_or_early_practice_allows_wrong_submit

### R1: 2299 / 22
- 最终: 商 `104`, 余数 `11`
- first / submit / final: `{'quotient': 104, 'remainder': 11}` / `{'quotient': 104, 'remainder': 11}` / `{'quotient': 104, 'remainder': 11}`
- pressure / source / reason: `8` / `none` / `none`
- vertical rows:
  - step 1: prefix=2, q_digit=None, product=0, remainder=2
  - step 2: prefix=22, q_digit=1, product=22, remainder=0
  - step 3: prefix=9, q_digit=0, product=0, remainder=9
  - step 4: prefix=99, q_digit=4, product=88, remainder=11
- tick trace:
  - tick 11345: perceive_two_digit_vertical_division_prompt
  - tick 11346: recall_retained_two_digit_trial_adjust_chain
  - tick 11347: bring_down_digit
  - tick 11348: bring_down_digit
  - tick 11349: estimate_two_digit_trial_quotient_digit
  - tick 11350: trial_multiply_estimated_digit
  - tick 11351: compare_trial_product_to_prefix
  - tick 11352: multiply_back_quotient_digit
  - tick 11353: subtract_trial_product
  - tick 11354: check_partial_remainder_boundary
  - tick 11355: bring_down_digit
  - tick 11356: estimate_two_digit_trial_quotient_digit
  - tick 11357: trial_multiply_estimated_digit
  - tick 11358: compare_trial_product_to_prefix
  - tick 11359: multiply_back_quotient_digit
  - tick 11360: subtract_trial_product
  - tick 11361: check_partial_remainder_boundary
  - tick 11362: bring_down_digit
  - tick 11363: estimate_two_digit_trial_quotient_digit
  - tick 11364: trial_multiply_estimated_digit
  - tick 11365: compare_trial_product_to_prefix
  - tick 11366: multiply_back_quotient_digit
  - tick 11367: subtract_trial_product
  - tick 11368: check_partial_remainder_boundary

### R1: 14427 / 18
- 最终: 商 `801`, 余数 `9`
- first / submit / final: `{'quotient': 801, 'remainder': 9}` / `{'quotient': 801, 'remainder': 9}` / `{'quotient': 801, 'remainder': 9}`
- pressure / source / reason: `9` / `none` / `none`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=14, q_digit=None, product=0, remainder=14
  - step 3: prefix=144, q_digit=8, product=144, remainder=0
  - step 4: prefix=2, q_digit=0, product=0, remainder=2
  - step 5: prefix=27, q_digit=1, product=18, remainder=9
- tick trace:
  - tick 11480: perceive_two_digit_vertical_division_prompt
  - tick 11481: recall_retained_two_digit_trial_adjust_chain
  - tick 11482: bring_down_digit
  - tick 11483: bring_down_digit
  - tick 11484: bring_down_digit
  - tick 11485: estimate_two_digit_trial_quotient_digit
  - tick 11486: trial_multiply_estimated_digit
  - tick 11487: compare_trial_product_to_prefix
  - tick 11488: multiply_back_quotient_digit
  - tick 11489: subtract_trial_product
  - tick 11490: check_partial_remainder_boundary
  - tick 11491: bring_down_digit
  - tick 11492: estimate_two_digit_trial_quotient_digit
  - tick 11493: trial_multiply_estimated_digit
  - tick 11494: compare_trial_product_to_prefix
  - tick 11495: multiply_back_quotient_digit
  - tick 11496: subtract_trial_product
  - tick 11497: check_partial_remainder_boundary
  - tick 11498: bring_down_digit
  - tick 11499: estimate_two_digit_trial_quotient_digit
  - tick 11500: trial_multiply_estimated_digit
  - tick 11501: compare_trial_product_to_prefix
  - tick 11502: multiply_back_quotient_digit
  - tick 11503: subtract_trial_product

### R1: 473 / 14
- 最终: 商 `33`, 余数 `11`
- first / submit / final: `{'quotient': 33, 'remainder': 11}` / `{'quotient': 33, 'remainder': 11}` / `{'quotient': 33, 'remainder': 11}`
- pressure / source / reason: `5` / `none` / `none`
- vertical rows:
  - step 1: prefix=4, q_digit=None, product=0, remainder=4
  - step 2: prefix=47, q_digit=3, product=42, remainder=5
  - step 3: prefix=53, q_digit=3, product=42, remainder=11
- tick trace:
  - tick 11615: perceive_two_digit_vertical_division_prompt
  - tick 11616: recall_retained_two_digit_trial_adjust_chain
  - tick 11617: bring_down_digit
  - tick 11618: bring_down_digit
  - tick 11619: estimate_two_digit_trial_quotient_digit
  - tick 11620: trial_multiply_estimated_digit
  - tick 11621: compare_trial_product_to_prefix
  - tick 11622: multiply_back_quotient_digit
  - tick 11623: subtract_trial_product
  - tick 11624: check_partial_remainder_boundary
  - tick 11625: bring_down_digit
  - tick 11626: estimate_two_digit_trial_quotient_digit
  - tick 11627: trial_multiply_estimated_digit
  - tick 11628: compare_trial_product_to_prefix
  - tick 11629: multiply_back_quotient_digit
  - tick 11630: subtract_trial_product
  - tick 11631: check_partial_remainder_boundary
  - tick 11632: write_two_digit_vertical_division_candidate
  - tick 11633: reread_two_digit_vertical_division_draft
  - tick 11634: derive_two_digit_vertical_cognitive_feelings
  - tick 11635: reverse_multiply_full_quotient_and_remainder
  - tick 11636: check_final_remainder_boundary
  - tick 11637: submit_two_digit_vertical_division_answer
  - tick 11638: reward_feedback

### R1: 2834 / 26
- 最终: 商 `109`, 余数 `0`
- first / submit / final: `{'quotient': 109, 'remainder': 0}` / `{'quotient': 109, 'remainder': 0}` / `{'quotient': 109, 'remainder': 0}`
- pressure / source / reason: `9` / `none` / `none`
- vertical rows:
  - step 1: prefix=2, q_digit=None, product=0, remainder=2
  - step 2: prefix=28, q_digit=1, product=26, remainder=2
  - step 3: prefix=23, q_digit=0, product=0, remainder=23
  - step 4: prefix=234, q_digit=9, product=234, remainder=0
- tick trace:
  - tick 11750: perceive_two_digit_vertical_division_prompt
  - tick 11751: recall_retained_two_digit_trial_adjust_chain
  - tick 11752: bring_down_digit
  - tick 11753: bring_down_digit
  - tick 11754: estimate_two_digit_trial_quotient_digit
  - tick 11755: trial_multiply_estimated_digit
  - tick 11756: compare_trial_product_to_prefix
  - tick 11757: multiply_back_quotient_digit
  - tick 11758: subtract_trial_product
  - tick 11759: check_partial_remainder_boundary
  - tick 11760: bring_down_digit
  - tick 11761: estimate_two_digit_trial_quotient_digit
  - tick 11762: trial_multiply_estimated_digit
  - tick 11763: compare_trial_product_to_prefix
  - tick 11764: multiply_back_quotient_digit
  - tick 11765: subtract_trial_product
  - tick 11766: check_partial_remainder_boundary
  - tick 11767: bring_down_digit
  - tick 11768: estimate_two_digit_trial_quotient_digit
  - tick 11769: trial_multiply_estimated_digit
  - tick 11770: compare_trial_product_to_prefix
  - tick 11771: multiply_back_quotient_digit
  - tick 11772: subtract_trial_product
  - tick 11773: check_partial_remainder_boundary

### R1: 4275 / 93
- 最终: 商 `45`, 余数 `90`
- first / submit / final: `{'quotient': 45, 'remainder': 90}` / `{'quotient': 45, 'remainder': 90}` / `{'quotient': 45, 'remainder': 90}`
- pressure / source / reason: `7` / `none` / `none`
- vertical rows:
  - step 1: prefix=4, q_digit=None, product=0, remainder=4
  - step 2: prefix=42, q_digit=None, product=0, remainder=42
  - step 3: prefix=427, q_digit=4, product=372, remainder=55
  - step 4: prefix=555, q_digit=5, product=465, remainder=90
- tick trace:
  - tick 11885: perceive_two_digit_vertical_division_prompt
  - tick 11886: recall_retained_two_digit_trial_adjust_chain
  - tick 11887: bring_down_digit
  - tick 11888: bring_down_digit
  - tick 11889: bring_down_digit
  - tick 11890: estimate_two_digit_trial_quotient_digit
  - tick 11891: trial_multiply_estimated_digit
  - tick 11892: compare_trial_product_to_prefix
  - tick 11893: multiply_back_quotient_digit
  - tick 11894: subtract_trial_product
  - tick 11895: check_partial_remainder_boundary
  - tick 11896: bring_down_digit
  - tick 11897: estimate_two_digit_trial_quotient_digit
  - tick 11898: trial_multiply_estimated_digit
  - tick 11899: compare_trial_product_to_prefix
  - tick 11900: multiply_back_quotient_digit
  - tick 11901: subtract_trial_product
  - tick 11902: check_partial_remainder_boundary
  - tick 11903: write_two_digit_vertical_division_candidate
  - tick 11904: reread_two_digit_vertical_division_draft
  - tick 11905: derive_two_digit_vertical_cognitive_feelings
  - tick 11906: reverse_multiply_full_quotient_and_remainder
  - tick 11907: check_final_remainder_boundary
  - tick 11908: submit_two_digit_vertical_division_answer

### R2: 9620 / 74
- 最终: 商 `130`, 余数 `0`
- first / submit / final: `{'quotient': 129, 'remainder': 0}` / `{'quotient': 130, 'remainder': 0}` / `{'quotient': 130, 'remainder': 0}`
- pressure / source / reason: `10` / `pre_submit_reread_recompute` / `omit_zero_quotient_place_in_full_vertical_chain`
- vertical rows:
  - step 1: prefix=9, q_digit=None, product=0, remainder=9
  - step 2: prefix=96, q_digit=1, product=74, remainder=22
  - step 3: prefix=222, q_digit=3, product=222, remainder=0
  - step 4: prefix=0, q_digit=0, product=0, remainder=0
- tick trace:
  - tick 12020: perceive_two_digit_vertical_division_prompt
  - tick 12021: recall_retained_two_digit_trial_adjust_chain
  - tick 12022: bring_down_digit
  - tick 12023: bring_down_digit
  - tick 12024: estimate_two_digit_trial_quotient_digit
  - tick 12025: trial_multiply_estimated_digit
  - tick 12026: compare_trial_product_to_prefix
  - tick 12027: multiply_back_quotient_digit
  - tick 12028: subtract_trial_product
  - tick 12029: check_partial_remainder_boundary
  - tick 12030: bring_down_digit
  - tick 12031: estimate_two_digit_trial_quotient_digit
  - tick 12032: trial_multiply_estimated_digit
  - tick 12033: compare_trial_product_to_prefix
  - tick 12034: multiply_back_quotient_digit
  - tick 12035: subtract_trial_product
  - tick 12036: check_partial_remainder_boundary
  - tick 12037: bring_down_digit
  - tick 12038: estimate_two_digit_trial_quotient_digit
  - tick 12039: trial_multiply_estimated_digit
  - tick 12040: compare_trial_product_to_prefix
  - tick 12041: multiply_back_quotient_digit
  - tick 12042: subtract_trial_product
  - tick 12043: check_partial_remainder_boundary

### R2: 6650 / 95
- 最终: 商 `70`, 余数 `0`
- first / submit / final: `{'quotient': 69, 'remainder': 95}` / `{'quotient': 69, 'remainder': 95}` / `{'quotient': 70, 'remainder': 0}`
- pressure / source / reason: `8` / `post_feedback_punishment` / `partial_remainder_boundary_not_closed`
- vertical rows:
  - step 1: prefix=6, q_digit=None, product=0, remainder=6
  - step 2: prefix=66, q_digit=None, product=0, remainder=66
  - step 3: prefix=665, q_digit=7, product=665, remainder=0
  - step 4: prefix=0, q_digit=0, product=0, remainder=0
- tick trace:
  - tick 12155: perceive_two_digit_vertical_division_prompt
  - tick 12156: recall_retained_two_digit_trial_adjust_chain
  - tick 12157: bring_down_digit
  - tick 12158: bring_down_digit
  - tick 12159: bring_down_digit
  - tick 12160: estimate_two_digit_trial_quotient_digit
  - tick 12161: trial_multiply_estimated_digit
  - tick 12162: compare_trial_product_to_prefix
  - tick 12163: multiply_back_quotient_digit
  - tick 12164: subtract_trial_product
  - tick 12165: check_partial_remainder_boundary
  - tick 12166: bring_down_digit
  - tick 12167: estimate_two_digit_trial_quotient_digit
  - tick 12168: trial_multiply_estimated_digit
  - tick 12169: compare_trial_product_to_prefix
  - tick 12170: multiply_back_quotient_digit
  - tick 12171: subtract_trial_product
  - tick 12172: check_partial_remainder_boundary
  - tick 12173: write_two_digit_vertical_division_candidate
  - tick 12174: reread_two_digit_vertical_division_draft
  - tick 12175: derive_two_digit_vertical_cognitive_feelings
  - tick 12176: reverse_multiply_full_quotient_and_remainder
  - tick 12177: check_final_remainder_boundary
  - tick 12178: computation_pressure_or_early_practice_allows_wrong_submit

### R2: 15950 / 55
- 最终: 商 `290`, 余数 `0`
- first / submit / final: `{'quotient': 289, 'remainder': 0}` / `{'quotient': 290, 'remainder': 0}` / `{'quotient': 290, 'remainder': 0}`
- pressure / source / reason: `8` / `pre_submit_reread_recompute` / `omit_zero_quotient_place_in_full_vertical_chain`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=15, q_digit=None, product=0, remainder=15
  - step 3: prefix=159, q_digit=2, product=110, remainder=49
  - step 4: prefix=495, q_digit=9, product=495, remainder=0
  - step 5: prefix=0, q_digit=0, product=0, remainder=0
- tick trace:
  - tick 12290: perceive_two_digit_vertical_division_prompt
  - tick 12291: recall_retained_two_digit_trial_adjust_chain
  - tick 12292: bring_down_digit
  - tick 12293: bring_down_digit
  - tick 12294: bring_down_digit
  - tick 12295: estimate_two_digit_trial_quotient_digit
  - tick 12296: trial_multiply_estimated_digit
  - tick 12297: compare_trial_product_to_prefix
  - tick 12298: multiply_back_quotient_digit
  - tick 12299: subtract_trial_product
  - tick 12300: check_partial_remainder_boundary
  - tick 12301: bring_down_digit
  - tick 12302: estimate_two_digit_trial_quotient_digit
  - tick 12303: trial_multiply_estimated_digit
  - tick 12304: compare_trial_product_to_prefix
  - tick 12305: multiply_back_quotient_digit
  - tick 12306: subtract_trial_product
  - tick 12307: check_partial_remainder_boundary
  - tick 12308: bring_down_digit
  - tick 12309: estimate_two_digit_trial_quotient_digit
  - tick 12310: trial_multiply_estimated_digit
  - tick 12311: compare_trial_product_to_prefix
  - tick 12312: multiply_back_quotient_digit
  - tick 12313: subtract_trial_product

### R2: 7209 / 21
- 最终: 商 `343`, 余数 `6`
- first / submit / final: `{'quotient': 344, 'remainder': 0}` / `{'quotient': 344, 'remainder': 0}` / `{'quotient': 343, 'remainder': 6}`
- pressure / source / reason: `6` / `post_feedback_punishment` / `over_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=7, q_digit=None, product=0, remainder=7
  - step 2: prefix=72, q_digit=3, product=63, remainder=9
  - step 3: prefix=90, q_digit=4, product=84, remainder=6
  - step 4: prefix=69, q_digit=3, product=63, remainder=6
- tick trace:
  - tick 12425: perceive_two_digit_vertical_division_prompt
  - tick 12426: recall_retained_two_digit_trial_adjust_chain
  - tick 12427: bring_down_digit
  - tick 12428: bring_down_digit
  - tick 12429: estimate_two_digit_trial_quotient_digit
  - tick 12430: trial_multiply_estimated_digit
  - tick 12431: compare_trial_product_to_prefix
  - tick 12432: multiply_back_quotient_digit
  - tick 12433: subtract_trial_product
  - tick 12434: check_partial_remainder_boundary
  - tick 12435: bring_down_digit
  - tick 12436: estimate_two_digit_trial_quotient_digit
  - tick 12437: trial_multiply_estimated_digit
  - tick 12438: compare_trial_product_to_prefix
  - tick 12439: multiply_back_quotient_digit
  - tick 12440: subtract_trial_product
  - tick 12441: check_partial_remainder_boundary
  - tick 12442: bring_down_digit
  - tick 12443: estimate_two_digit_trial_quotient_digit
  - tick 12444: trial_multiply_estimated_digit
  - tick 12445: compare_trial_product_to_prefix
  - tick 12446: multiply_back_quotient_digit
  - tick 12447: subtract_trial_product
  - tick 12448: check_partial_remainder_boundary

### R2: 4909 / 68
- 最终: 商 `72`, 余数 `13`
- first / submit / final: `{'quotient': 71, 'remainder': 81}` / `{'quotient': 72, 'remainder': 13}` / `{'quotient': 72, 'remainder': 13}`
- pressure / source / reason: `4` / `pre_submit_reread_recompute` / `under_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=4, q_digit=None, product=0, remainder=4
  - step 2: prefix=49, q_digit=None, product=0, remainder=49
  - step 3: prefix=490, q_digit=7, product=476, remainder=14
  - step 4: prefix=149, q_digit=2, product=136, remainder=13
- tick trace:
  - tick 12560: perceive_two_digit_vertical_division_prompt
  - tick 12561: recall_retained_two_digit_trial_adjust_chain
  - tick 12562: bring_down_digit
  - tick 12563: bring_down_digit
  - tick 12564: bring_down_digit
  - tick 12565: estimate_two_digit_trial_quotient_digit
  - tick 12566: trial_multiply_estimated_digit
  - tick 12567: compare_trial_product_to_prefix
  - tick 12568: multiply_back_quotient_digit
  - tick 12569: subtract_trial_product
  - tick 12570: check_partial_remainder_boundary
  - tick 12571: bring_down_digit
  - tick 12572: estimate_two_digit_trial_quotient_digit
  - tick 12573: trial_multiply_estimated_digit
  - tick 12574: compare_trial_product_to_prefix
  - tick 12575: multiply_back_quotient_digit
  - tick 12576: subtract_trial_product
  - tick 12577: check_partial_remainder_boundary
  - tick 12578: write_two_digit_vertical_division_candidate
  - tick 12579: reread_two_digit_vertical_division_draft
  - tick 12580: derive_two_digit_vertical_cognitive_feelings
  - tick 12581: reverse_multiply_full_quotient_and_remainder
  - tick 12582: check_final_remainder_boundary
  - tick 12583: local_recompute_two_digit_vertical_chain

### R2: 21762 / 27
- 最终: 商 `806`, 余数 `0`
- first / submit / final: `{'quotient': 805, 'remainder': 27}` / `{'quotient': 805, 'remainder': 27}` / `{'quotient': 806, 'remainder': 0}`
- pressure / source / reason: `8` / `post_feedback_punishment` / `partial_remainder_boundary_not_closed`
- vertical rows:
  - step 1: prefix=2, q_digit=None, product=0, remainder=2
  - step 2: prefix=21, q_digit=None, product=0, remainder=21
  - step 3: prefix=217, q_digit=8, product=216, remainder=1
  - step 4: prefix=16, q_digit=0, product=0, remainder=16
  - step 5: prefix=162, q_digit=6, product=162, remainder=0
- tick trace:
  - tick 12695: perceive_two_digit_vertical_division_prompt
  - tick 12696: recall_retained_two_digit_trial_adjust_chain
  - tick 12697: bring_down_digit
  - tick 12698: bring_down_digit
  - tick 12699: bring_down_digit
  - tick 12700: estimate_two_digit_trial_quotient_digit
  - tick 12701: trial_multiply_estimated_digit
  - tick 12702: compare_trial_product_to_prefix
  - tick 12703: multiply_back_quotient_digit
  - tick 12704: subtract_trial_product
  - tick 12705: check_partial_remainder_boundary
  - tick 12706: bring_down_digit
  - tick 12707: estimate_two_digit_trial_quotient_digit
  - tick 12708: trial_multiply_estimated_digit
  - tick 12709: compare_trial_product_to_prefix
  - tick 12710: multiply_back_quotient_digit
  - tick 12711: subtract_trial_product
  - tick 12712: check_partial_remainder_boundary
  - tick 12713: bring_down_digit
  - tick 12714: estimate_two_digit_trial_quotient_digit
  - tick 12715: trial_multiply_estimated_digit
  - tick 12716: compare_trial_product_to_prefix
  - tick 12717: multiply_back_quotient_digit
  - tick 12718: subtract_trial_product

## 累计摘要

```json
{
  "practice_count": 120,
  "first_correct_count": 89,
  "first_correct_rate": 0.7417,
  "submitted_correct_count": 106,
  "submitted_correct_rate": 0.8833,
  "final_correct_count": 120,
  "final_correct_rate": 1.0,
  "vertical_step_event_count": 522,
  "trial_adjust_event_count": 312,
  "multiply_back_event_count": 312,
  "partial_subtraction_event_count": 312,
  "reverse_check_event_count": 240,
  "remainder_boundary_event_count": 240,
  "local_recompute_count": 31,
  "revision_count": 31,
  "feedback_count": 134,
  "reward_count": 120,
  "punishment_count": 14,
  "process_stability_event_count": 120,
  "retention_round_summary_count": 10,
  "inherited_event_count": 1416,
  "new_event_count": 2384,
  "cumulative_event_count": 3800
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `landing_report_cold_save_exists`
- [x] `loaded_math19_package`
- [x] `source_is_math19_v19`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `case_count`
- [x] `new_random_prompts`
- [x] `category_coverage`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `early_errors_present`
- [x] `first_correct_rate_improves`
- [x] `late_first_correct_is_high`
- [x] `revision_count_decreases`
- [x] `pre_submit_revision_recorded`
- [x] `post_feedback_revision_recorded`
- [x] `local_recompute_recorded`
- [x] `vertical_process_recorded`
- [x] `reverse_and_remainder_checks_recorded`
- [x] `reward_and_punishment_recorded`
- [x] `all_cases_have_required_trace`
- [x] `corrected_cases_have_recompute_trace`
- [x] `uses_cognitive_feeling_factory`
- [x] `package_has_no_forbidden_terms`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-21: Math-20 如果通过, 两位数除数竖式已经有随机保持证据, 下一步应测试把计算过程迁移到文字应用题和验算式书写。
