# APV2.1 Math-19 两位数除数竖式除法

Math-19 验证 APV2.1 能否把 Math-17 长除法流程和 Math-18 两位数除数试商调商积木组合成完整两位数除数竖式除法。早期允许错商和余数错误, 后期通过回读、反向验算、奖惩反馈和经验累计逐渐稳定。

## 结论

- 总体验收: PASS
- seed: 192026
- teacher-off 完整两位数除数竖式题流: 70 题 / 7 轮
- 零商位 / 三位商 / 有余数 / 整除 / 高压力: 20 / 41 / 55 / 15 / 43
- 最终正确: 70/70
- 首次正确 / 提交正确: 42 / 57
- 修订次数 / 提交前 / 奖惩后: 28 / 15 / 13
- first-correct 前半/后半: 0.3714 -> 0.8286
- 第一轮/最后一轮 revision: 7 -> 1
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math19_two_digit_divisor_vertical_division\math19_skill_experience_package_v19.json`
- 累计策略: `cumulative_skill_experience_two_digit_divisor_vertical_division_only`
- 无查询表证据: teacher-off 阶段只输入题目本身; 经验包保存过程、反馈、修订和曲线。
- 边界: 本轮证明完整两位数除数竖式雏形, 不宣称完整小学数学全部完成。

## 小白解释

这一步像孩子开始完整写两位数除法竖式: 带下一位, 估商, 乘回, 相减, 再带下一位, 最后回读验算。

teacher-off 阶段只给题目本身, 不给商、余数、每步商位或调商方向。经验包保存的是过程和反馈, 不是题目到答案的查询表。

如果通过, 说明 AP 能把已学小积木组合成完整多步技能, 而不只是会孤立的单步计算。

它还不等于完整小学数学全部完成, 也还没有覆盖小数、分数、应用题和复杂文字理解。

## 它是怎么修的

提交前修订来自回读竖式、反向验算和余数边界不闭合; 没有教师答案参与。

提交后修订来自惩罚反馈; feedback 的 answer_payload 为空, 只触发重跑完整竖式链。

## 哲学护栏
- 通用为主: Math-19 组合 Math-17 长除法流程和 Math-18 试商调商, 不新增完整答案表。
- all-SA: 题目、步骤、局部前缀、商位、乘回、相减、认知感受、反馈和奖惩都作为状态场材料。
- soft bias: 修订来自回读、反向验算、余数边界和奖惩反馈, 不是固定规则强制改答案。
- teacher-off: 当前题目阶段 state_items/action_biases/feedback 全为空; 奖惩只在提交后出现。
- practice curve: 早期允许错商、余数边界错和漏零商位, 验收重点是首次正确率上升、修订减少和最终闭环。
- parameterized action: 行动参数保留 dividend、divisor、current_prefix、quotient_digit、trial_product、partial_remainder。
- 经验包累计: v19 保存完整竖式过程、局部调商、回读修订、反馈和曲线, 不保存按题目直接查结果的表。

## 后续小学数学规划
- Math-20: 两位数除数竖式随机保持曲线。
- Math-21: 除法应用题和验算式书写。
- 后续: 小数除法、分数、单位换算和混合运算。

## Round 曲线

| Round | 题数 | 首次正确率 | 提交正确率 | 最终正确率 | 修订 | 反馈后修订 | 零商位 | 高压力 | 稳定度 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 0.3 | 0.3 | 1.0 | 7 | 7 | 4 | 6 | 0.2 |
| 2 | 10 | 0.4 | 0.7 | 1.0 | 6 | 3 | 2 | 6 | 0.32 |
| 3 | 10 | 0.5 | 0.9 | 1.0 | 5 | 1 | 3 | 7 | 0.44 |
| 4 | 10 | 0.6 | 0.9 | 1.0 | 4 | 1 | 3 | 7 | 0.56 |
| 5 | 10 | 0.7 | 0.9 | 1.0 | 3 | 1 | 3 | 5 | 0.68 |
| 6 | 10 | 0.8 | 1.0 | 1.0 | 2 | 0 | 2 | 7 | 0.8 |
| 7 | 10 | 0.9 | 1.0 | 1.0 | 1 | 0 | 3 | 5 | 0.92 |

## 典型随机题
### R1: 2088 / 91
- 最终: 商 `22`, 余数 `86`
- first / submit / final: `{'quotient': 23, 'remainder': 0}` / `{'quotient': 23, 'remainder': 0}` / `{'quotient': 22, 'remainder': 86}`
- category / source / reason: `high_pressure_adjust` / `post_feedback_punishment` / `over_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=2, q_digit=None, product=0, remainder=2
  - step 2: prefix=20, q_digit=None, product=0, remainder=20
  - step 3: prefix=208, q_digit=2, product=182, remainder=26
  - step 4: prefix=268, q_digit=2, product=182, remainder=86
- tick trace:
  - tick 10400: perceive_two_digit_vertical_division_prompt
  - tick 10401: recall_retained_two_digit_trial_adjust_chain
  - tick 10402: bring_down_digit
  - tick 10403: bring_down_digit
  - tick 10404: bring_down_digit
  - tick 10405: estimate_two_digit_trial_quotient_digit
  - tick 10406: trial_multiply_estimated_digit
  - tick 10407: compare_trial_product_to_prefix
  - tick 10408: multiply_back_quotient_digit
  - tick 10409: subtract_trial_product
  - tick 10410: check_partial_remainder_boundary
  - tick 10411: bring_down_digit
  - tick 10412: estimate_two_digit_trial_quotient_digit
  - tick 10413: trial_multiply_estimated_digit
  - tick 10414: compare_trial_product_to_prefix
  - tick 10415: multiply_back_quotient_digit
  - tick 10416: subtract_trial_product
  - tick 10417: check_partial_remainder_boundary
  - tick 10418: write_two_digit_vertical_division_candidate
  - tick 10419: reread_two_digit_vertical_division_draft
  - tick 10420: derive_two_digit_vertical_cognitive_feelings
  - tick 10421: reverse_multiply_full_quotient_and_remainder
  - tick 10422: check_final_remainder_boundary
  - tick 10423: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 10424: submit_two_digit_vertical_division_answer
  - tick 10425: punishment_feedback
  - tick 10426: derive_post_feedback_two_digit_vertical_feelings
  - tick 10427: rerun_two_digit_vertical_chain_after_feedback

### R1: 11151 / 97
- 最终: 商 `114`, 余数 `93`
- first / submit / final: `{'quotient': 113, 'remainder': 190}` / `{'quotient': 113, 'remainder': 190}` / `{'quotient': 114, 'remainder': 93}`
- category / source / reason: `high_pressure_adjust` / `post_feedback_punishment` / `under_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=11, q_digit=None, product=0, remainder=11
  - step 3: prefix=111, q_digit=1, product=97, remainder=14
  - step 4: prefix=145, q_digit=1, product=97, remainder=48
  - step 5: prefix=481, q_digit=4, product=388, remainder=93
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
  - tick 10559: check_partial_remainder_boundary
  - tick 10560: write_two_digit_vertical_division_candidate
  - tick 10561: reread_two_digit_vertical_division_draft
  - tick 10562: derive_two_digit_vertical_cognitive_feelings

### R1: 1476 / 82
- 最终: 商 `18`, 余数 `0`
- first / submit / final: `{'quotient': 17, 'remainder': 82}` / `{'quotient': 17, 'remainder': 82}` / `{'quotient': 18, 'remainder': 0}`
- category / source / reason: `two_digit_quotient_exact` / `post_feedback_punishment` / `partial_remainder_boundary_not_closed`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=14, q_digit=None, product=0, remainder=14
  - step 3: prefix=147, q_digit=1, product=82, remainder=65
  - step 4: prefix=656, q_digit=8, product=656, remainder=0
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
  - tick 10688: write_two_digit_vertical_division_candidate
  - tick 10689: reread_two_digit_vertical_division_draft
  - tick 10690: derive_two_digit_vertical_cognitive_feelings
  - tick 10691: reverse_multiply_full_quotient_and_remainder
  - tick 10692: check_final_remainder_boundary
  - tick 10693: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 10694: submit_two_digit_vertical_division_answer
  - tick 10695: punishment_feedback
  - tick 10696: derive_post_feedback_two_digit_vertical_feelings
  - tick 10697: rerun_two_digit_vertical_chain_after_feedback

### R1: 530 / 15
- 最终: 商 `35`, 余数 `5`
- first / submit / final: `{'quotient': 36, 'remainder': 0}` / `{'quotient': 36, 'remainder': 0}` / `{'quotient': 35, 'remainder': 5}`
- category / source / reason: `two_digit_quotient_remainder` / `post_feedback_punishment` / `over_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=5, q_digit=None, product=0, remainder=5
  - step 2: prefix=53, q_digit=3, product=45, remainder=8
  - step 3: prefix=80, q_digit=5, product=75, remainder=5
- tick trace:
  - tick 10805: perceive_two_digit_vertical_division_prompt
  - tick 10806: recall_retained_two_digit_trial_adjust_chain
  - tick 10807: bring_down_digit
  - tick 10808: bring_down_digit
  - tick 10809: estimate_two_digit_trial_quotient_digit
  - tick 10810: trial_multiply_estimated_digit
  - tick 10811: compare_trial_product_to_prefix
  - tick 10812: multiply_back_quotient_digit
  - tick 10813: subtract_trial_product
  - tick 10814: check_partial_remainder_boundary
  - tick 10815: bring_down_digit
  - tick 10816: estimate_two_digit_trial_quotient_digit
  - tick 10817: trial_multiply_estimated_digit
  - tick 10818: compare_trial_product_to_prefix
  - tick 10819: multiply_back_quotient_digit
  - tick 10820: subtract_trial_product
  - tick 10821: check_partial_remainder_boundary
  - tick 10822: write_two_digit_vertical_division_candidate
  - tick 10823: reread_two_digit_vertical_division_draft
  - tick 10824: derive_two_digit_vertical_cognitive_feelings
  - tick 10825: reverse_multiply_full_quotient_and_remainder
  - tick 10826: check_final_remainder_boundary
  - tick 10827: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 10828: submit_two_digit_vertical_division_answer
  - tick 10829: punishment_feedback
  - tick 10830: derive_post_feedback_two_digit_vertical_feelings
  - tick 10831: rerun_two_digit_vertical_chain_after_feedback
  - tick 10832: replace_two_digit_vertical_answer_after_feedback

### R1: 6626 / 97
- 最终: 商 `68`, 余数 `30`
- first / submit / final: `{'quotient': 67, 'remainder': 127}` / `{'quotient': 67, 'remainder': 127}` / `{'quotient': 68, 'remainder': 30}`
- category / source / reason: `two_digit_quotient_remainder` / `post_feedback_punishment` / `under_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=6, q_digit=None, product=0, remainder=6
  - step 2: prefix=66, q_digit=None, product=0, remainder=66
  - step 3: prefix=662, q_digit=6, product=582, remainder=80
  - step 4: prefix=806, q_digit=8, product=776, remainder=30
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
  - tick 10964: submit_two_digit_vertical_division_answer
  - tick 10965: punishment_feedback
  - tick 10966: derive_post_feedback_two_digit_vertical_feelings
  - tick 10967: rerun_two_digit_vertical_chain_after_feedback

### R1: 16255 / 52
- 最终: 商 `312`, 余数 `31`
- first / submit / final: `{'quotient': 311, 'remainder': 83}` / `{'quotient': 311, 'remainder': 83}` / `{'quotient': 312, 'remainder': 31}`
- category / source / reason: `three_digit_quotient_remainder` / `post_feedback_punishment` / `partial_remainder_boundary_not_closed`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=16, q_digit=None, product=0, remainder=16
  - step 3: prefix=162, q_digit=3, product=156, remainder=6
  - step 4: prefix=65, q_digit=1, product=52, remainder=13
  - step 5: prefix=135, q_digit=2, product=104, remainder=31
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
  - tick 11093: bring_down_digit
  - tick 11094: estimate_two_digit_trial_quotient_digit
  - tick 11095: trial_multiply_estimated_digit
  - tick 11096: compare_trial_product_to_prefix
  - tick 11097: multiply_back_quotient_digit
  - tick 11098: subtract_trial_product
  - tick 11099: check_partial_remainder_boundary
  - tick 11100: write_two_digit_vertical_division_candidate
  - tick 11101: reread_two_digit_vertical_division_draft
  - tick 11102: derive_two_digit_vertical_cognitive_feelings

### R1: 21097 / 69
- 最终: 商 `305`, 余数 `52`
- first / submit / final: `{'quotient': 35, 'remainder': 52}` / `{'quotient': 35, 'remainder': 52}` / `{'quotient': 305, 'remainder': 52}`
- category / source / reason: `three_digit_quotient_remainder` / `post_feedback_punishment` / `omit_zero_quotient_place_in_full_vertical_chain`
- vertical rows:
  - step 1: prefix=2, q_digit=None, product=0, remainder=2
  - step 2: prefix=21, q_digit=None, product=0, remainder=21
  - step 3: prefix=210, q_digit=3, product=207, remainder=3
  - step 4: prefix=39, q_digit=0, product=0, remainder=39
  - step 5: prefix=397, q_digit=5, product=345, remainder=52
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
  - tick 11228: bring_down_digit
  - tick 11229: estimate_two_digit_trial_quotient_digit
  - tick 11230: trial_multiply_estimated_digit
  - tick 11231: compare_trial_product_to_prefix
  - tick 11232: multiply_back_quotient_digit
  - tick 11233: subtract_trial_product
  - tick 11234: check_partial_remainder_boundary
  - tick 11235: write_two_digit_vertical_division_candidate
  - tick 11236: reread_two_digit_vertical_division_draft
  - tick 11237: derive_two_digit_vertical_cognitive_feelings

### R1: 37013 / 61
- 最终: 商 `606`, 余数 `47`
- first / submit / final: `{'quotient': 606, 'remainder': 47}` / `{'quotient': 606, 'remainder': 47}` / `{'quotient': 606, 'remainder': 47}`
- category / source / reason: `zero_quotient_place` / `none` / `none`
- vertical rows:
  - step 1: prefix=3, q_digit=None, product=0, remainder=3
  - step 2: prefix=37, q_digit=None, product=0, remainder=37
  - step 3: prefix=370, q_digit=6, product=366, remainder=4
  - step 4: prefix=41, q_digit=0, product=0, remainder=41
  - step 5: prefix=413, q_digit=6, product=366, remainder=47
- tick trace:
  - tick 11345: perceive_two_digit_vertical_division_prompt
  - tick 11346: recall_retained_two_digit_trial_adjust_chain
  - tick 11347: bring_down_digit
  - tick 11348: bring_down_digit
  - tick 11349: bring_down_digit
  - tick 11350: estimate_two_digit_trial_quotient_digit
  - tick 11351: trial_multiply_estimated_digit
  - tick 11352: compare_trial_product_to_prefix
  - tick 11353: multiply_back_quotient_digit
  - tick 11354: subtract_trial_product
  - tick 11355: check_partial_remainder_boundary
  - tick 11356: bring_down_digit
  - tick 11357: estimate_two_digit_trial_quotient_digit
  - tick 11358: trial_multiply_estimated_digit
  - tick 11359: compare_trial_product_to_prefix
  - tick 11360: multiply_back_quotient_digit
  - tick 11361: subtract_trial_product
  - tick 11362: check_partial_remainder_boundary
  - tick 11363: bring_down_digit
  - tick 11364: estimate_two_digit_trial_quotient_digit
  - tick 11365: trial_multiply_estimated_digit
  - tick 11366: compare_trial_product_to_prefix
  - tick 11367: multiply_back_quotient_digit
  - tick 11368: subtract_trial_product
  - tick 11369: check_partial_remainder_boundary
  - tick 11370: write_two_digit_vertical_division_candidate
  - tick 11371: reread_two_digit_vertical_division_draft
  - tick 11372: derive_two_digit_vertical_cognitive_feelings

### R1: 15600 / 78
- 最终: 商 `200`, 余数 `0`
- first / submit / final: `{'quotient': 200, 'remainder': 0}` / `{'quotient': 200, 'remainder': 0}` / `{'quotient': 200, 'remainder': 0}`
- category / source / reason: `three_digit_quotient_exact` / `none` / `none`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=15, q_digit=None, product=0, remainder=15
  - step 3: prefix=156, q_digit=2, product=156, remainder=0
  - step 4: prefix=0, q_digit=0, product=0, remainder=0
  - step 5: prefix=0, q_digit=0, product=0, remainder=0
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
  - tick 11504: check_partial_remainder_boundary
  - tick 11505: write_two_digit_vertical_division_candidate
  - tick 11506: reread_two_digit_vertical_division_draft
  - tick 11507: derive_two_digit_vertical_cognitive_feelings

### R1: 13689 / 27
- 最终: 商 `507`, 余数 `0`
- first / submit / final: `{'quotient': 507, 'remainder': 0}` / `{'quotient': 507, 'remainder': 0}` / `{'quotient': 507, 'remainder': 0}`
- category / source / reason: `zero_quotient_place` / `none` / `none`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=13, q_digit=None, product=0, remainder=13
  - step 3: prefix=136, q_digit=5, product=135, remainder=1
  - step 4: prefix=18, q_digit=0, product=0, remainder=18
  - step 5: prefix=189, q_digit=7, product=189, remainder=0
- tick trace:
  - tick 11615: perceive_two_digit_vertical_division_prompt
  - tick 11616: recall_retained_two_digit_trial_adjust_chain
  - tick 11617: bring_down_digit
  - tick 11618: bring_down_digit
  - tick 11619: bring_down_digit
  - tick 11620: estimate_two_digit_trial_quotient_digit
  - tick 11621: trial_multiply_estimated_digit
  - tick 11622: compare_trial_product_to_prefix
  - tick 11623: multiply_back_quotient_digit
  - tick 11624: subtract_trial_product
  - tick 11625: check_partial_remainder_boundary
  - tick 11626: bring_down_digit
  - tick 11627: estimate_two_digit_trial_quotient_digit
  - tick 11628: trial_multiply_estimated_digit
  - tick 11629: compare_trial_product_to_prefix
  - tick 11630: multiply_back_quotient_digit
  - tick 11631: subtract_trial_product
  - tick 11632: check_partial_remainder_boundary
  - tick 11633: bring_down_digit
  - tick 11634: estimate_two_digit_trial_quotient_digit
  - tick 11635: trial_multiply_estimated_digit
  - tick 11636: compare_trial_product_to_prefix
  - tick 11637: multiply_back_quotient_digit
  - tick 11638: subtract_trial_product
  - tick 11639: check_partial_remainder_boundary
  - tick 11640: write_two_digit_vertical_division_candidate
  - tick 11641: reread_two_digit_vertical_division_draft
  - tick 11642: derive_two_digit_vertical_cognitive_feelings

### R2: 9391 / 77
- 最终: 商 `121`, 余数 `74`
- first / submit / final: `{'quotient': 122, 'remainder': 0}` / `{'quotient': 121, 'remainder': 74}` / `{'quotient': 121, 'remainder': 74}`
- category / source / reason: `high_pressure_adjust` / `pre_submit_reread_recompute` / `over_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=9, q_digit=None, product=0, remainder=9
  - step 2: prefix=93, q_digit=1, product=77, remainder=16
  - step 3: prefix=169, q_digit=2, product=154, remainder=15
  - step 4: prefix=151, q_digit=1, product=77, remainder=74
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
  - tick 11774: write_two_digit_vertical_division_candidate
  - tick 11775: reread_two_digit_vertical_division_draft
  - tick 11776: derive_two_digit_vertical_cognitive_feelings
  - tick 11777: reverse_multiply_full_quotient_and_remainder

### R2: 21108 / 30
- 最终: 商 `703`, 余数 `18`
- first / submit / final: `{'quotient': 702, 'remainder': 48}` / `{'quotient': 702, 'remainder': 48}` / `{'quotient': 703, 'remainder': 18}`
- category / source / reason: `zero_quotient_place` / `post_feedback_punishment` / `under_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=2, q_digit=None, product=0, remainder=2
  - step 2: prefix=21, q_digit=None, product=0, remainder=21
  - step 3: prefix=211, q_digit=7, product=210, remainder=1
  - step 4: prefix=10, q_digit=0, product=0, remainder=10
  - step 5: prefix=108, q_digit=3, product=90, remainder=18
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
  - tick 11903: bring_down_digit
  - tick 11904: estimate_two_digit_trial_quotient_digit
  - tick 11905: trial_multiply_estimated_digit
  - tick 11906: compare_trial_product_to_prefix
  - tick 11907: multiply_back_quotient_digit
  - tick 11908: subtract_trial_product
  - tick 11909: check_partial_remainder_boundary
  - tick 11910: write_two_digit_vertical_division_candidate
  - tick 11911: reread_two_digit_vertical_division_draft
  - tick 11912: derive_two_digit_vertical_cognitive_feelings

### R2: 1289 / 46
- 最终: 商 `28`, 余数 `1`
- first / submit / final: `{'quotient': 27, 'remainder': 47}` / `{'quotient': 28, 'remainder': 1}` / `{'quotient': 28, 'remainder': 1}`
- category / source / reason: `two_digit_quotient_remainder` / `pre_submit_reread_recompute` / `partial_remainder_boundary_not_closed`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=12, q_digit=None, product=0, remainder=12
  - step 3: prefix=128, q_digit=2, product=92, remainder=36
  - step 4: prefix=369, q_digit=8, product=368, remainder=1
- tick trace:
  - tick 12020: perceive_two_digit_vertical_division_prompt
  - tick 12021: recall_retained_two_digit_trial_adjust_chain
  - tick 12022: bring_down_digit
  - tick 12023: bring_down_digit
  - tick 12024: bring_down_digit
  - tick 12025: estimate_two_digit_trial_quotient_digit
  - tick 12026: trial_multiply_estimated_digit
  - tick 12027: compare_trial_product_to_prefix
  - tick 12028: multiply_back_quotient_digit
  - tick 12029: subtract_trial_product
  - tick 12030: check_partial_remainder_boundary
  - tick 12031: bring_down_digit
  - tick 12032: estimate_two_digit_trial_quotient_digit
  - tick 12033: trial_multiply_estimated_digit
  - tick 12034: compare_trial_product_to_prefix
  - tick 12035: multiply_back_quotient_digit
  - tick 12036: subtract_trial_product
  - tick 12037: check_partial_remainder_boundary
  - tick 12038: write_two_digit_vertical_division_candidate
  - tick 12039: reread_two_digit_vertical_division_draft
  - tick 12040: derive_two_digit_vertical_cognitive_feelings
  - tick 12041: reverse_multiply_full_quotient_and_remainder
  - tick 12042: check_final_remainder_boundary
  - tick 12043: local_recompute_two_digit_vertical_chain
  - tick 12044: replace_two_digit_vertical_answer_before_submit
  - tick 12045: submit_two_digit_vertical_division_answer
  - tick 12046: reward_feedback

### R2: 2215 / 27
- 最终: 商 `82`, 余数 `1`
- first / submit / final: `{'quotient': 83, 'remainder': 0}` / `{'quotient': 83, 'remainder': 0}` / `{'quotient': 82, 'remainder': 1}`
- category / source / reason: `two_digit_quotient_remainder` / `post_feedback_punishment` / `over_estimated_embedded_trial_digit`
- vertical rows:
  - step 1: prefix=2, q_digit=None, product=0, remainder=2
  - step 2: prefix=22, q_digit=None, product=0, remainder=22
  - step 3: prefix=221, q_digit=8, product=216, remainder=5
  - step 4: prefix=55, q_digit=2, product=54, remainder=1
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
  - tick 12179: submit_two_digit_vertical_division_answer
  - tick 12180: punishment_feedback
  - tick 12181: derive_post_feedback_two_digit_vertical_feelings
  - tick 12182: rerun_two_digit_vertical_chain_after_feedback

### R2: 22908 / 74
- 最终: 商 `309`, 余数 `42`
- first / submit / final: `{'quotient': 39, 'remainder': 42}` / `{'quotient': 309, 'remainder': 42}` / `{'quotient': 309, 'remainder': 42}`
- category / source / reason: `zero_quotient_place` / `pre_submit_reread_recompute` / `omit_zero_quotient_place_in_full_vertical_chain`
- vertical rows:
  - step 1: prefix=2, q_digit=None, product=0, remainder=2
  - step 2: prefix=22, q_digit=None, product=0, remainder=22
  - step 3: prefix=229, q_digit=3, product=222, remainder=7
  - step 4: prefix=70, q_digit=0, product=0, remainder=70
  - step 5: prefix=708, q_digit=9, product=666, remainder=42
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
  - tick 12314: check_partial_remainder_boundary
  - tick 12315: write_two_digit_vertical_division_candidate
  - tick 12316: reread_two_digit_vertical_division_draft
  - tick 12317: derive_two_digit_vertical_cognitive_feelings

### R2: 10612 / 55
- 最终: 商 `192`, 余数 `52`
- first / submit / final: `{'quotient': 191, 'remainder': 107}` / `{'quotient': 191, 'remainder': 107}` / `{'quotient': 192, 'remainder': 52}`
- category / source / reason: `three_digit_quotient_remainder` / `post_feedback_punishment` / `partial_remainder_boundary_not_closed`
- vertical rows:
  - step 1: prefix=1, q_digit=None, product=0, remainder=1
  - step 2: prefix=10, q_digit=None, product=0, remainder=10
  - step 3: prefix=106, q_digit=1, product=55, remainder=51
  - step 4: prefix=511, q_digit=9, product=495, remainder=16
  - step 5: prefix=162, q_digit=2, product=110, remainder=52
- tick trace:
  - tick 12425: perceive_two_digit_vertical_division_prompt
  - tick 12426: recall_retained_two_digit_trial_adjust_chain
  - tick 12427: bring_down_digit
  - tick 12428: bring_down_digit
  - tick 12429: bring_down_digit
  - tick 12430: estimate_two_digit_trial_quotient_digit
  - tick 12431: trial_multiply_estimated_digit
  - tick 12432: compare_trial_product_to_prefix
  - tick 12433: multiply_back_quotient_digit
  - tick 12434: subtract_trial_product
  - tick 12435: check_partial_remainder_boundary
  - tick 12436: bring_down_digit
  - tick 12437: estimate_two_digit_trial_quotient_digit
  - tick 12438: trial_multiply_estimated_digit
  - tick 12439: compare_trial_product_to_prefix
  - tick 12440: multiply_back_quotient_digit
  - tick 12441: subtract_trial_product
  - tick 12442: check_partial_remainder_boundary
  - tick 12443: bring_down_digit
  - tick 12444: estimate_two_digit_trial_quotient_digit
  - tick 12445: trial_multiply_estimated_digit
  - tick 12446: compare_trial_product_to_prefix
  - tick 12447: multiply_back_quotient_digit
  - tick 12448: subtract_trial_product
  - tick 12449: check_partial_remainder_boundary
  - tick 12450: write_two_digit_vertical_division_candidate
  - tick 12451: reread_two_digit_vertical_division_draft
  - tick 12452: derive_two_digit_vertical_cognitive_feelings

## 累计摘要

```json
{
  "practice_count": 70,
  "first_correct_count": 42,
  "first_correct_rate": 0.6,
  "submitted_correct_count": 57,
  "submitted_correct_rate": 0.8143,
  "final_correct_count": 70,
  "final_correct_rate": 1.0,
  "vertical_step_event_count": 307,
  "trial_adjust_event_count": 181,
  "multiply_back_event_count": 181,
  "partial_subtraction_event_count": 181,
  "reverse_check_event_count": 140,
  "remainder_boundary_event_count": 140,
  "local_recompute_count": 28,
  "revision_count": 28,
  "feedback_count": 83,
  "reward_count": 70,
  "punishment_count": 13,
  "process_stability_event_count": 70,
  "retention_round_summary_count": 7,
  "inherited_event_count": 927,
  "new_event_count": 1416,
  "cumulative_event_count": 2343
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `landing_report_cold_save_exists`
- [x] `loaded_math18_package`
- [x] `source_is_math18_v18`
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

Math-20: Math-19 如果通过, 完整两位数除数竖式已经有组合证据, 下一步应拉成长随机题流验证保持曲线。
