# APV2.1 Math-16 一位数除法随机保持曲线

Math-16 验证 APV2.1 的一位数除数竖式除法能否在更长 teacher-off 随机题流里像小孩练题一样逐渐稳定: 早期允许错误, 后期首次正确率提高、修订减少, 最终仍可靠闭环。

## 结论

- 总体验收: PASS
- seed: 162026
- 随机 teacher-off 题流: 70 题, 7 轮
- 新随机题数量: 70
- 高压力题: 46
- 最终正确: 70/70
- 首次正确 / 提交正确: 42 / 50
- 修订次数 / 奖惩后修订: 28 / 20
- first-correct 前半/后半: 0.3714 -> 0.8286
- 第一轮/最后一轮 first-correct: 0.3 -> 0.9
- 第一轮/最后一轮 revision: 7 -> 1
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math16_one_digit_division_random_retention\math16_skill_experience_package_v16.json`
- 累计策略: `cumulative_skill_experience_one_digit_vertical_division_retention_only`
- 无答案表证据: teacher-off 阶段只输入题目本身, 经验包保存过程、反馈、修订和曲线。
- 边界: 本轮证明一位数除法随机保持强化, 还不宣称两位数除数、小数、分数或完整小学数学。

## 小白解释

这一步像孩子已经会列一位数除法竖式后, 继续做更长的一串新题。前面它会犯错, 有些错会提交后才被惩罚; 后面因为回读、重算、奖惩和动作反馈越来越稳定, 第一次就做对的比例会上升。

teacher-off 阶段只给题目本身, 不给商、余数或下一步动作。v16 保存的是过程、反馈、修订和保持曲线, 不是题目答案表。

如果曲线通过, 说明一位数除数竖式除法不只是 Math-15 的一次跑通, 而是在更长随机题流里出现练习稳定化趋势。

它还不证明两位数除数、小数、分数、应用题语言理解或完整小学数学全部完成。

## 哲学护栏
- 通用为主: Math-16 只延长一位数除数竖式除法随机题流, 继续复用 v15 竖式链, 不新增除法答案器。
- all-SA: 题目、竖式步骤、商位、部分积、部分余数、回读、认知感受、行动反馈和奖惩都作为状态场材料。
- soft bias: 保持强化来自更长题流中的奖惩和修订经验, 不是固定规则或强制正确。
- teacher-off: 当前题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后进入状态池。
- practice curve: 早期允许错误和惩罚反馈, 验收重点是首次正确率上升、修订减少和最终闭环正确。
- parameterized action: 行动接口保留 dividend、divisor、current_prefix、quotient_digit、partial_product、partial_remainder 等参数。
- 无答案表: v16 保存过程经验、局部重算、修订、奖惩和保持曲线, 不保存可按题目直接查最终答案的表。

## 后续小学数学规划
- Math-17: 多位数除以一位数的更长过程与中间零商位, 检验同一竖式链能否扩展。
- Math-18: 两位数除数的估商、试商和调商前置积木。
- 后续: 除法应用题、验算式书写、小数除法、分数和单位换算。

## Round 曲线

| Round | 题数 | 首次正确率 | 提交正确率 | 最终正确率 | 修订数 | 奖惩后修订 | 高压力题 | 稳定度 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 0.3 | 0.3 | 1.0 | 7 | 7 | 7 | 0.22 |
| 2 | 10 | 0.4 | 0.4 | 1.0 | 6 | 6 | 6 | 0.34 |
| 3 | 10 | 0.5 | 0.8 | 1.0 | 5 | 2 | 7 | 0.46 |
| 4 | 10 | 0.6 | 0.8 | 1.0 | 4 | 2 | 6 | 0.58 |
| 5 | 10 | 0.7 | 0.9 | 1.0 | 3 | 1 | 7 | 0.7 |
| 6 | 10 | 0.8 | 0.9 | 1.0 | 2 | 1 | 6 | 0.82 |
| 7 | 10 | 0.9 | 0.9 | 1.0 | 1 | 1 | 7 | 0.94 |

## 典型随机题
### R1: 645 / 5
- 最终: `645 / 5 = 129`
- first / submit / final: `{'quotient': 128, 'remainder': 5}` / `{'quotient': 128, 'remainder': 5}` / `{'quotient': 129, 'remainder': 0}`
- pressure / source / reason: `5` / `post_feedback_punishment` / `stopped_one_group_early_remainder_equals_divisor`
- 竖式局部:
  - step 1: 带下 6, 当前数 6, 商位 1, 乘回 5, 余数 1
  - step 2: 带下 4, 当前数 14, 商位 2, 乘回 10, 余数 4
  - step 3: 带下 5, 当前数 45, 商位 9, 乘回 45, 余数 0
- tick trace:
  - tick 6100: perceive_random_one_digit_division_prompt
  - tick 6101: recall_retained_vertical_division_chain
  - tick 6102: action_feedback_enter_state_field
  - tick 6103: successor_bias_recall_next_vertical_division_action
  - tick 6104: align_retained_long_division_layout
  - tick 6105: bring_down_digit
  - tick 6106: estimate_quotient_digit
  - tick 6107: multiply_quotient_digit_by_divisor
  - tick 6108: subtract_partial_product
  - tick 6109: check_partial_remainder_boundary
  - tick 6110: action_feedback_enter_state_field
  - tick 6111: successor_bias_recall_next_vertical_division_action
  - tick 6112: bring_down_digit
  - tick 6113: estimate_quotient_digit
  - tick 6114: multiply_quotient_digit_by_divisor
  - tick 6115: subtract_partial_product
  - tick 6116: check_partial_remainder_boundary
  - tick 6117: action_feedback_enter_state_field
  - tick 6118: successor_bias_recall_next_vertical_division_action
  - tick 6119: bring_down_digit
  - tick 6120: estimate_quotient_digit
  - tick 6121: multiply_quotient_digit_by_divisor
  - tick 6122: subtract_partial_product
  - tick 6123: check_partial_remainder_boundary
  - tick 6124: action_feedback_enter_state_field
  - tick 6125: successor_bias_recall_next_vertical_division_action
  - tick 6126: write_retention_division_candidate
  - tick 6127: reread_retained_division_draft

### R1: 483 / 6
- 最终: `483 / 6 = 80 r 3`
- first / submit / final: `{'quotient': 79, 'remainder': 9}` / `{'quotient': 79, 'remainder': 9}` / `{'quotient': 80, 'remainder': 3}`
- pressure / source / reason: `7` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 4, 当前数 4, 商位 None, 乘回 0, 余数 4
  - step 2: 带下 8, 当前数 48, 商位 8, 乘回 48, 余数 0
  - step 3: 带下 3, 当前数 3, 商位 0, 乘回 0, 余数 3
- tick trace:
  - tick 6220: perceive_random_one_digit_division_prompt
  - tick 6221: recall_retained_vertical_division_chain
  - tick 6222: action_feedback_enter_state_field
  - tick 6223: successor_bias_recall_next_vertical_division_action
  - tick 6224: align_retained_long_division_layout
  - tick 6225: bring_down_digit
  - tick 6226: estimate_quotient_digit
  - tick 6227: multiply_quotient_digit_by_divisor
  - tick 6228: subtract_partial_product
  - tick 6229: check_partial_remainder_boundary
  - tick 6230: action_feedback_enter_state_field
  - tick 6231: successor_bias_recall_next_vertical_division_action
  - tick 6232: bring_down_digit
  - tick 6233: estimate_quotient_digit
  - tick 6234: multiply_quotient_digit_by_divisor
  - tick 6235: subtract_partial_product
  - tick 6236: check_partial_remainder_boundary
  - tick 6237: action_feedback_enter_state_field
  - tick 6238: successor_bias_recall_next_vertical_division_action
  - tick 6239: bring_down_digit
  - tick 6240: estimate_quotient_digit
  - tick 6241: multiply_quotient_digit_by_divisor
  - tick 6242: subtract_partial_product
  - tick 6243: check_partial_remainder_boundary
  - tick 6244: action_feedback_enter_state_field
  - tick 6245: successor_bias_recall_next_vertical_division_action
  - tick 6246: write_retention_division_candidate
  - tick 6247: reread_retained_division_draft

### R1: 581 / 5
- 最终: `581 / 5 = 116 r 1`
- first / submit / final: `{'quotient': 117, 'remainder': 0}` / `{'quotient': 117, 'remainder': 0}` / `{'quotient': 116, 'remainder': 1}`
- pressure / source / reason: `6` / `post_feedback_punishment` / `rounded_remainder_into_next_quotient_digit_under_pressure`
- 竖式局部:
  - step 1: 带下 5, 当前数 5, 商位 1, 乘回 5, 余数 0
  - step 2: 带下 8, 当前数 8, 商位 1, 乘回 5, 余数 3
  - step 3: 带下 1, 当前数 31, 商位 6, 乘回 30, 余数 1
- tick trace:
  - tick 6340: perceive_random_one_digit_division_prompt
  - tick 6341: recall_retained_vertical_division_chain
  - tick 6342: action_feedback_enter_state_field
  - tick 6343: successor_bias_recall_next_vertical_division_action
  - tick 6344: align_retained_long_division_layout
  - tick 6345: bring_down_digit
  - tick 6346: estimate_quotient_digit
  - tick 6347: multiply_quotient_digit_by_divisor
  - tick 6348: subtract_partial_product
  - tick 6349: check_partial_remainder_boundary
  - tick 6350: action_feedback_enter_state_field
  - tick 6351: successor_bias_recall_next_vertical_division_action
  - tick 6352: bring_down_digit
  - tick 6353: estimate_quotient_digit
  - tick 6354: multiply_quotient_digit_by_divisor
  - tick 6355: subtract_partial_product
  - tick 6356: check_partial_remainder_boundary
  - tick 6357: action_feedback_enter_state_field
  - tick 6358: successor_bias_recall_next_vertical_division_action
  - tick 6359: bring_down_digit
  - tick 6360: estimate_quotient_digit
  - tick 6361: multiply_quotient_digit_by_divisor
  - tick 6362: subtract_partial_product
  - tick 6363: check_partial_remainder_boundary
  - tick 6364: action_feedback_enter_state_field
  - tick 6365: successor_bias_recall_next_vertical_division_action
  - tick 6366: write_retention_division_candidate
  - tick 6367: reread_retained_division_draft

### R1: 689 / 6
- 最终: `689 / 6 = 114 r 5`
- first / submit / final: `{'quotient': 113, 'remainder': 11}` / `{'quotient': 113, 'remainder': 11}` / `{'quotient': 114, 'remainder': 5}`
- pressure / source / reason: `6` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 6, 当前数 6, 商位 1, 乘回 6, 余数 0
  - step 2: 带下 8, 当前数 8, 商位 1, 乘回 6, 余数 2
  - step 3: 带下 9, 当前数 29, 商位 4, 乘回 24, 余数 5
- tick trace:
  - tick 6460: perceive_random_one_digit_division_prompt
  - tick 6461: recall_retained_vertical_division_chain
  - tick 6462: action_feedback_enter_state_field
  - tick 6463: successor_bias_recall_next_vertical_division_action
  - tick 6464: align_retained_long_division_layout
  - tick 6465: bring_down_digit
  - tick 6466: estimate_quotient_digit
  - tick 6467: multiply_quotient_digit_by_divisor
  - tick 6468: subtract_partial_product
  - tick 6469: check_partial_remainder_boundary
  - tick 6470: action_feedback_enter_state_field
  - tick 6471: successor_bias_recall_next_vertical_division_action
  - tick 6472: bring_down_digit
  - tick 6473: estimate_quotient_digit
  - tick 6474: multiply_quotient_digit_by_divisor
  - tick 6475: subtract_partial_product
  - tick 6476: check_partial_remainder_boundary
  - tick 6477: action_feedback_enter_state_field
  - tick 6478: successor_bias_recall_next_vertical_division_action
  - tick 6479: bring_down_digit
  - tick 6480: estimate_quotient_digit
  - tick 6481: multiply_quotient_digit_by_divisor
  - tick 6482: subtract_partial_product
  - tick 6483: check_partial_remainder_boundary
  - tick 6484: action_feedback_enter_state_field
  - tick 6485: successor_bias_recall_next_vertical_division_action
  - tick 6486: write_retention_division_candidate
  - tick 6487: reread_retained_division_draft

### R1: 153 / 2
- 最终: `153 / 2 = 76 r 1`
- first / submit / final: `{'quotient': 77, 'remainder': 0}` / `{'quotient': 77, 'remainder': 0}` / `{'quotient': 76, 'remainder': 1}`
- pressure / source / reason: `7` / `post_feedback_punishment` / `rounded_remainder_into_next_quotient_digit_under_pressure`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 5, 当前数 15, 商位 7, 乘回 14, 余数 1
  - step 3: 带下 3, 当前数 13, 商位 6, 乘回 12, 余数 1
- tick trace:
  - tick 6580: perceive_random_one_digit_division_prompt
  - tick 6581: recall_retained_vertical_division_chain
  - tick 6582: action_feedback_enter_state_field
  - tick 6583: successor_bias_recall_next_vertical_division_action
  - tick 6584: align_retained_long_division_layout
  - tick 6585: bring_down_digit
  - tick 6586: estimate_quotient_digit
  - tick 6587: multiply_quotient_digit_by_divisor
  - tick 6588: subtract_partial_product
  - tick 6589: check_partial_remainder_boundary
  - tick 6590: action_feedback_enter_state_field
  - tick 6591: successor_bias_recall_next_vertical_division_action
  - tick 6592: bring_down_digit
  - tick 6593: estimate_quotient_digit
  - tick 6594: multiply_quotient_digit_by_divisor
  - tick 6595: subtract_partial_product
  - tick 6596: check_partial_remainder_boundary
  - tick 6597: action_feedback_enter_state_field
  - tick 6598: successor_bias_recall_next_vertical_division_action
  - tick 6599: bring_down_digit
  - tick 6600: estimate_quotient_digit
  - tick 6601: multiply_quotient_digit_by_divisor
  - tick 6602: subtract_partial_product
  - tick 6603: check_partial_remainder_boundary
  - tick 6604: action_feedback_enter_state_field
  - tick 6605: successor_bias_recall_next_vertical_division_action
  - tick 6606: write_retention_division_candidate
  - tick 6607: reread_retained_division_draft

### R1: 185 / 2
- 最终: `185 / 2 = 92 r 1`
- first / submit / final: `{'quotient': 91, 'remainder': 3}` / `{'quotient': 91, 'remainder': 3}` / `{'quotient': 92, 'remainder': 1}`
- pressure / source / reason: `6` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 8, 当前数 18, 商位 9, 乘回 18, 余数 0
  - step 3: 带下 5, 当前数 5, 商位 2, 乘回 4, 余数 1
- tick trace:
  - tick 6700: perceive_random_one_digit_division_prompt
  - tick 6701: recall_retained_vertical_division_chain
  - tick 6702: action_feedback_enter_state_field
  - tick 6703: successor_bias_recall_next_vertical_division_action
  - tick 6704: align_retained_long_division_layout
  - tick 6705: bring_down_digit
  - tick 6706: estimate_quotient_digit
  - tick 6707: multiply_quotient_digit_by_divisor
  - tick 6708: subtract_partial_product
  - tick 6709: check_partial_remainder_boundary
  - tick 6710: action_feedback_enter_state_field
  - tick 6711: successor_bias_recall_next_vertical_division_action
  - tick 6712: bring_down_digit
  - tick 6713: estimate_quotient_digit
  - tick 6714: multiply_quotient_digit_by_divisor
  - tick 6715: subtract_partial_product
  - tick 6716: check_partial_remainder_boundary
  - tick 6717: action_feedback_enter_state_field
  - tick 6718: successor_bias_recall_next_vertical_division_action
  - tick 6719: bring_down_digit
  - tick 6720: estimate_quotient_digit
  - tick 6721: multiply_quotient_digit_by_divisor
  - tick 6722: subtract_partial_product
  - tick 6723: check_partial_remainder_boundary
  - tick 6724: action_feedback_enter_state_field
  - tick 6725: successor_bias_recall_next_vertical_division_action
  - tick 6726: write_retention_division_candidate
  - tick 6727: reread_retained_division_draft

### R1: 52 / 3
- 最终: `52 / 3 = 17 r 1`
- first / submit / final: `{'quotient': 18, 'remainder': 0}` / `{'quotient': 18, 'remainder': 0}` / `{'quotient': 17, 'remainder': 1}`
- pressure / source / reason: `5` / `post_feedback_punishment` / `rounded_remainder_into_next_quotient_digit_under_pressure`
- 竖式局部:
  - step 1: 带下 5, 当前数 5, 商位 1, 乘回 3, 余数 2
  - step 2: 带下 2, 当前数 22, 商位 7, 乘回 21, 余数 1
- tick trace:
  - tick 6820: perceive_random_one_digit_division_prompt
  - tick 6821: recall_retained_vertical_division_chain
  - tick 6822: action_feedback_enter_state_field
  - tick 6823: successor_bias_recall_next_vertical_division_action
  - tick 6824: align_retained_long_division_layout
  - tick 6825: bring_down_digit
  - tick 6826: estimate_quotient_digit
  - tick 6827: multiply_quotient_digit_by_divisor
  - tick 6828: subtract_partial_product
  - tick 6829: check_partial_remainder_boundary
  - tick 6830: action_feedback_enter_state_field
  - tick 6831: successor_bias_recall_next_vertical_division_action
  - tick 6832: bring_down_digit
  - tick 6833: estimate_quotient_digit
  - tick 6834: multiply_quotient_digit_by_divisor
  - tick 6835: subtract_partial_product
  - tick 6836: check_partial_remainder_boundary
  - tick 6837: action_feedback_enter_state_field
  - tick 6838: successor_bias_recall_next_vertical_division_action
  - tick 6839: write_retention_division_candidate
  - tick 6840: reread_retained_division_draft
  - tick 6841: derive_retention_division_cognitive_feelings
  - tick 6842: reverse_multiply_full_quotient_and_remainder
  - tick 6843: check_final_remainder_boundary
  - tick 6844: computation_pressure_or_early_practice_allows_wrong_submit
  - tick 6845: submit_retained_division_answer
  - tick 6846: punishment_feedback
  - tick 6847: derive_post_feedback_retention_division_feelings

### R1: 50 / 2
- 最终: `50 / 2 = 25`
- first / submit / final: `{'quotient': 25, 'remainder': 0}` / `{'quotient': 25, 'remainder': 0}` / `{'quotient': 25, 'remainder': 0}`
- pressure / source / reason: `3` / `none` / `none`
- 竖式局部:
  - step 1: 带下 5, 当前数 5, 商位 2, 乘回 4, 余数 1
  - step 2: 带下 0, 当前数 10, 商位 5, 乘回 10, 余数 0
- tick trace:
  - tick 6940: perceive_random_one_digit_division_prompt
  - tick 6941: recall_retained_vertical_division_chain
  - tick 6942: action_feedback_enter_state_field
  - tick 6943: successor_bias_recall_next_vertical_division_action
  - tick 6944: align_retained_long_division_layout
  - tick 6945: bring_down_digit
  - tick 6946: estimate_quotient_digit
  - tick 6947: multiply_quotient_digit_by_divisor
  - tick 6948: subtract_partial_product
  - tick 6949: check_partial_remainder_boundary
  - tick 6950: action_feedback_enter_state_field
  - tick 6951: successor_bias_recall_next_vertical_division_action
  - tick 6952: bring_down_digit
  - tick 6953: estimate_quotient_digit
  - tick 6954: multiply_quotient_digit_by_divisor
  - tick 6955: subtract_partial_product
  - tick 6956: check_partial_remainder_boundary
  - tick 6957: action_feedback_enter_state_field
  - tick 6958: successor_bias_recall_next_vertical_division_action
  - tick 6959: write_retention_division_candidate
  - tick 6960: reread_retained_division_draft
  - tick 6961: derive_retention_division_cognitive_feelings
  - tick 6962: reverse_multiply_full_quotient_and_remainder
  - tick 6963: check_final_remainder_boundary
  - tick 6963: submit_retained_division_answer
  - tick 6964: reward_feedback

### R1: 763 / 7
- 最终: `763 / 7 = 109`
- first / submit / final: `{'quotient': 109, 'remainder': 0}` / `{'quotient': 109, 'remainder': 0}` / `{'quotient': 109, 'remainder': 0}`
- pressure / source / reason: `6` / `none` / `none`
- 竖式局部:
  - step 1: 带下 7, 当前数 7, 商位 1, 乘回 7, 余数 0
  - step 2: 带下 6, 当前数 6, 商位 0, 乘回 0, 余数 6
  - step 3: 带下 3, 当前数 63, 商位 9, 乘回 63, 余数 0
- tick trace:
  - tick 7060: perceive_random_one_digit_division_prompt
  - tick 7061: recall_retained_vertical_division_chain
  - tick 7062: action_feedback_enter_state_field
  - tick 7063: successor_bias_recall_next_vertical_division_action
  - tick 7064: align_retained_long_division_layout
  - tick 7065: bring_down_digit
  - tick 7066: estimate_quotient_digit
  - tick 7067: multiply_quotient_digit_by_divisor
  - tick 7068: subtract_partial_product
  - tick 7069: check_partial_remainder_boundary
  - tick 7070: action_feedback_enter_state_field
  - tick 7071: successor_bias_recall_next_vertical_division_action
  - tick 7072: bring_down_digit
  - tick 7073: estimate_quotient_digit
  - tick 7074: multiply_quotient_digit_by_divisor
  - tick 7075: subtract_partial_product
  - tick 7076: check_partial_remainder_boundary
  - tick 7077: action_feedback_enter_state_field
  - tick 7078: successor_bias_recall_next_vertical_division_action
  - tick 7079: bring_down_digit
  - tick 7080: estimate_quotient_digit
  - tick 7081: multiply_quotient_digit_by_divisor
  - tick 7082: subtract_partial_product
  - tick 7083: check_partial_remainder_boundary
  - tick 7084: action_feedback_enter_state_field
  - tick 7085: successor_bias_recall_next_vertical_division_action
  - tick 7086: write_retention_division_candidate
  - tick 7087: reread_retained_division_draft

### R1: 742 / 9
- 最终: `742 / 9 = 82 r 4`
- first / submit / final: `{'quotient': 82, 'remainder': 4}` / `{'quotient': 82, 'remainder': 4}` / `{'quotient': 82, 'remainder': 4}`
- pressure / source / reason: `8` / `none` / `none`
- 竖式局部:
  - step 1: 带下 7, 当前数 7, 商位 None, 乘回 0, 余数 7
  - step 2: 带下 4, 当前数 74, 商位 8, 乘回 72, 余数 2
  - step 3: 带下 2, 当前数 22, 商位 2, 乘回 18, 余数 4
- tick trace:
  - tick 7180: perceive_random_one_digit_division_prompt
  - tick 7181: recall_retained_vertical_division_chain
  - tick 7182: action_feedback_enter_state_field
  - tick 7183: successor_bias_recall_next_vertical_division_action
  - tick 7184: align_retained_long_division_layout
  - tick 7185: bring_down_digit
  - tick 7186: estimate_quotient_digit
  - tick 7187: multiply_quotient_digit_by_divisor
  - tick 7188: subtract_partial_product
  - tick 7189: check_partial_remainder_boundary
  - tick 7190: action_feedback_enter_state_field
  - tick 7191: successor_bias_recall_next_vertical_division_action
  - tick 7192: bring_down_digit
  - tick 7193: estimate_quotient_digit
  - tick 7194: multiply_quotient_digit_by_divisor
  - tick 7195: subtract_partial_product
  - tick 7196: check_partial_remainder_boundary
  - tick 7197: action_feedback_enter_state_field
  - tick 7198: successor_bias_recall_next_vertical_division_action
  - tick 7199: bring_down_digit
  - tick 7200: estimate_quotient_digit
  - tick 7201: multiply_quotient_digit_by_divisor
  - tick 7202: subtract_partial_product
  - tick 7203: check_partial_remainder_boundary
  - tick 7204: action_feedback_enter_state_field
  - tick 7205: successor_bias_recall_next_vertical_division_action
  - tick 7206: write_retention_division_candidate
  - tick 7207: reread_retained_division_draft

### R2: 358 / 4
- 最终: `358 / 4 = 89 r 2`
- first / submit / final: `{'quotient': 90, 'remainder': 0}` / `{'quotient': 90, 'remainder': 0}` / `{'quotient': 89, 'remainder': 2}`
- pressure / source / reason: `7` / `post_feedback_punishment` / `rounded_remainder_into_next_quotient_digit_under_pressure`
- 竖式局部:
  - step 1: 带下 3, 当前数 3, 商位 None, 乘回 0, 余数 3
  - step 2: 带下 5, 当前数 35, 商位 8, 乘回 32, 余数 3
  - step 3: 带下 8, 当前数 38, 商位 9, 乘回 36, 余数 2
- tick trace:
  - tick 7300: perceive_random_one_digit_division_prompt
  - tick 7301: recall_retained_vertical_division_chain
  - tick 7302: action_feedback_enter_state_field
  - tick 7303: successor_bias_recall_next_vertical_division_action
  - tick 7304: align_retained_long_division_layout
  - tick 7305: bring_down_digit
  - tick 7306: estimate_quotient_digit
  - tick 7307: multiply_quotient_digit_by_divisor
  - tick 7308: subtract_partial_product
  - tick 7309: check_partial_remainder_boundary
  - tick 7310: action_feedback_enter_state_field
  - tick 7311: successor_bias_recall_next_vertical_division_action
  - tick 7312: bring_down_digit
  - tick 7313: estimate_quotient_digit
  - tick 7314: multiply_quotient_digit_by_divisor
  - tick 7315: subtract_partial_product
  - tick 7316: check_partial_remainder_boundary
  - tick 7317: action_feedback_enter_state_field
  - tick 7318: successor_bias_recall_next_vertical_division_action
  - tick 7319: bring_down_digit
  - tick 7320: estimate_quotient_digit
  - tick 7321: multiply_quotient_digit_by_divisor
  - tick 7322: subtract_partial_product
  - tick 7323: check_partial_remainder_boundary
  - tick 7324: action_feedback_enter_state_field
  - tick 7325: successor_bias_recall_next_vertical_division_action
  - tick 7326: write_retention_division_candidate
  - tick 7327: reread_retained_division_draft

### R2: 161 / 2
- 最终: `161 / 2 = 80 r 1`
- first / submit / final: `{'quotient': 79, 'remainder': 3}` / `{'quotient': 79, 'remainder': 3}` / `{'quotient': 80, 'remainder': 1}`
- pressure / source / reason: `7` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 6, 当前数 16, 商位 8, 乘回 16, 余数 0
  - step 3: 带下 1, 当前数 1, 商位 0, 乘回 0, 余数 1
- tick trace:
  - tick 7420: perceive_random_one_digit_division_prompt
  - tick 7421: recall_retained_vertical_division_chain
  - tick 7422: action_feedback_enter_state_field
  - tick 7423: successor_bias_recall_next_vertical_division_action
  - tick 7424: align_retained_long_division_layout
  - tick 7425: bring_down_digit
  - tick 7426: estimate_quotient_digit
  - tick 7427: multiply_quotient_digit_by_divisor
  - tick 7428: subtract_partial_product
  - tick 7429: check_partial_remainder_boundary
  - tick 7430: action_feedback_enter_state_field
  - tick 7431: successor_bias_recall_next_vertical_division_action
  - tick 7432: bring_down_digit
  - tick 7433: estimate_quotient_digit
  - tick 7434: multiply_quotient_digit_by_divisor
  - tick 7435: subtract_partial_product
  - tick 7436: check_partial_remainder_boundary
  - tick 7437: action_feedback_enter_state_field
  - tick 7438: successor_bias_recall_next_vertical_division_action
  - tick 7439: bring_down_digit
  - tick 7440: estimate_quotient_digit
  - tick 7441: multiply_quotient_digit_by_divisor
  - tick 7442: subtract_partial_product
  - tick 7443: check_partial_remainder_boundary
  - tick 7444: action_feedback_enter_state_field
  - tick 7445: successor_bias_recall_next_vertical_division_action
  - tick 7446: write_retention_division_candidate
  - tick 7447: reread_retained_division_draft

### R2: 217 / 3
- 最终: `217 / 3 = 72 r 1`
- first / submit / final: `{'quotient': 73, 'remainder': 0}` / `{'quotient': 73, 'remainder': 0}` / `{'quotient': 72, 'remainder': 1}`
- pressure / source / reason: `6` / `post_feedback_punishment` / `rounded_remainder_into_next_quotient_digit_under_pressure`
- 竖式局部:
  - step 1: 带下 2, 当前数 2, 商位 None, 乘回 0, 余数 2
  - step 2: 带下 1, 当前数 21, 商位 7, 乘回 21, 余数 0
  - step 3: 带下 7, 当前数 7, 商位 2, 乘回 6, 余数 1
- tick trace:
  - tick 7540: perceive_random_one_digit_division_prompt
  - tick 7541: recall_retained_vertical_division_chain
  - tick 7542: action_feedback_enter_state_field
  - tick 7543: successor_bias_recall_next_vertical_division_action
  - tick 7544: align_retained_long_division_layout
  - tick 7545: bring_down_digit
  - tick 7546: estimate_quotient_digit
  - tick 7547: multiply_quotient_digit_by_divisor
  - tick 7548: subtract_partial_product
  - tick 7549: check_partial_remainder_boundary
  - tick 7550: action_feedback_enter_state_field
  - tick 7551: successor_bias_recall_next_vertical_division_action
  - tick 7552: bring_down_digit
  - tick 7553: estimate_quotient_digit
  - tick 7554: multiply_quotient_digit_by_divisor
  - tick 7555: subtract_partial_product
  - tick 7556: check_partial_remainder_boundary
  - tick 7557: action_feedback_enter_state_field
  - tick 7558: successor_bias_recall_next_vertical_division_action
  - tick 7559: bring_down_digit
  - tick 7560: estimate_quotient_digit
  - tick 7561: multiply_quotient_digit_by_divisor
  - tick 7562: subtract_partial_product
  - tick 7563: check_partial_remainder_boundary
  - tick 7564: action_feedback_enter_state_field
  - tick 7565: successor_bias_recall_next_vertical_division_action
  - tick 7566: write_retention_division_candidate
  - tick 7567: reread_retained_division_draft

### R2: 145 / 3
- 最终: `145 / 3 = 48 r 1`
- first / submit / final: `{'quotient': 47, 'remainder': 4}` / `{'quotient': 47, 'remainder': 4}` / `{'quotient': 48, 'remainder': 1}`
- pressure / source / reason: `7` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 4, 当前数 14, 商位 4, 乘回 12, 余数 2
  - step 3: 带下 5, 当前数 25, 商位 8, 乘回 24, 余数 1
- tick trace:
  - tick 7660: perceive_random_one_digit_division_prompt
  - tick 7661: recall_retained_vertical_division_chain
  - tick 7662: action_feedback_enter_state_field
  - tick 7663: successor_bias_recall_next_vertical_division_action
  - tick 7664: align_retained_long_division_layout
  - tick 7665: bring_down_digit
  - tick 7666: estimate_quotient_digit
  - tick 7667: multiply_quotient_digit_by_divisor
  - tick 7668: subtract_partial_product
  - tick 7669: check_partial_remainder_boundary
  - tick 7670: action_feedback_enter_state_field
  - tick 7671: successor_bias_recall_next_vertical_division_action
  - tick 7672: bring_down_digit
  - tick 7673: estimate_quotient_digit
  - tick 7674: multiply_quotient_digit_by_divisor
  - tick 7675: subtract_partial_product
  - tick 7676: check_partial_remainder_boundary
  - tick 7677: action_feedback_enter_state_field
  - tick 7678: successor_bias_recall_next_vertical_division_action
  - tick 7679: bring_down_digit
  - tick 7680: estimate_quotient_digit
  - tick 7681: multiply_quotient_digit_by_divisor
  - tick 7682: subtract_partial_product
  - tick 7683: check_partial_remainder_boundary
  - tick 7684: action_feedback_enter_state_field
  - tick 7685: successor_bias_recall_next_vertical_division_action
  - tick 7686: write_retention_division_candidate
  - tick 7687: reread_retained_division_draft

### R2: 512 / 4
- 最终: `512 / 4 = 128`
- first / submit / final: `{'quotient': 127, 'remainder': 4}` / `{'quotient': 127, 'remainder': 4}` / `{'quotient': 128, 'remainder': 0}`
- pressure / source / reason: `5` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 5, 当前数 5, 商位 1, 乘回 4, 余数 1
  - step 2: 带下 1, 当前数 11, 商位 2, 乘回 8, 余数 3
  - step 3: 带下 2, 当前数 32, 商位 8, 乘回 32, 余数 0
- tick trace:
  - tick 7780: perceive_random_one_digit_division_prompt
  - tick 7781: recall_retained_vertical_division_chain
  - tick 7782: action_feedback_enter_state_field
  - tick 7783: successor_bias_recall_next_vertical_division_action
  - tick 7784: align_retained_long_division_layout
  - tick 7785: bring_down_digit
  - tick 7786: estimate_quotient_digit
  - tick 7787: multiply_quotient_digit_by_divisor
  - tick 7788: subtract_partial_product
  - tick 7789: check_partial_remainder_boundary
  - tick 7790: action_feedback_enter_state_field
  - tick 7791: successor_bias_recall_next_vertical_division_action
  - tick 7792: bring_down_digit
  - tick 7793: estimate_quotient_digit
  - tick 7794: multiply_quotient_digit_by_divisor
  - tick 7795: subtract_partial_product
  - tick 7796: check_partial_remainder_boundary
  - tick 7797: action_feedback_enter_state_field
  - tick 7798: successor_bias_recall_next_vertical_division_action
  - tick 7799: bring_down_digit
  - tick 7800: estimate_quotient_digit
  - tick 7801: multiply_quotient_digit_by_divisor
  - tick 7802: subtract_partial_product
  - tick 7803: check_partial_remainder_boundary
  - tick 7804: action_feedback_enter_state_field
  - tick 7805: successor_bias_recall_next_vertical_division_action
  - tick 7806: write_retention_division_candidate
  - tick 7807: reread_retained_division_draft

### R2: 404 / 5
- 最终: `404 / 5 = 80 r 4`
- first / submit / final: `{'quotient': 79, 'remainder': 9}` / `{'quotient': 79, 'remainder': 9}` / `{'quotient': 80, 'remainder': 4}`
- pressure / source / reason: `7` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 4, 当前数 4, 商位 None, 乘回 0, 余数 4
  - step 2: 带下 0, 当前数 40, 商位 8, 乘回 40, 余数 0
  - step 3: 带下 4, 当前数 4, 商位 0, 乘回 0, 余数 4
- tick trace:
  - tick 7900: perceive_random_one_digit_division_prompt
  - tick 7901: recall_retained_vertical_division_chain
  - tick 7902: action_feedback_enter_state_field
  - tick 7903: successor_bias_recall_next_vertical_division_action
  - tick 7904: align_retained_long_division_layout
  - tick 7905: bring_down_digit
  - tick 7906: estimate_quotient_digit
  - tick 7907: multiply_quotient_digit_by_divisor
  - tick 7908: subtract_partial_product
  - tick 7909: check_partial_remainder_boundary
  - tick 7910: action_feedback_enter_state_field
  - tick 7911: successor_bias_recall_next_vertical_division_action
  - tick 7912: bring_down_digit
  - tick 7913: estimate_quotient_digit
  - tick 7914: multiply_quotient_digit_by_divisor
  - tick 7915: subtract_partial_product
  - tick 7916: check_partial_remainder_boundary
  - tick 7917: action_feedback_enter_state_field
  - tick 7918: successor_bias_recall_next_vertical_division_action
  - tick 7919: bring_down_digit
  - tick 7920: estimate_quotient_digit
  - tick 7921: multiply_quotient_digit_by_divisor
  - tick 7922: subtract_partial_product
  - tick 7923: check_partial_remainder_boundary
  - tick 7924: action_feedback_enter_state_field
  - tick 7925: successor_bias_recall_next_vertical_division_action
  - tick 7926: write_retention_division_candidate
  - tick 7927: reread_retained_division_draft

## 累计摘要

```json
{
  "practice_count": 70,
  "first_correct_count": 42,
  "first_correct_rate": 0.6,
  "submitted_correct_count": 50,
  "submitted_correct_rate": 0.7143,
  "final_correct_count": 70,
  "final_correct_rate": 1.0,
  "vertical_step_event_count": 196,
  "quotient_digit_event_count": 196,
  "partial_product_event_count": 196,
  "partial_subtraction_event_count": 196,
  "reverse_check_event_count": 140,
  "remainder_boundary_event_count": 140,
  "local_recompute_count": 28,
  "revision_count": 28,
  "feedback_count": 90,
  "reward_count": 70,
  "punishment_count": 20,
  "process_stability_event_count": 70,
  "retention_round_summary_count": 7,
  "inherited_event_count": 915,
  "new_event_count": 1357,
  "cumulative_event_count": 2272
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `landing_report_cold_save_exists`
- [x] `loaded_math15_package`
- [x] `source_is_math15_v15`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `case_count`
- [x] `new_random_prompts`
- [x] `high_pressure_cases_present`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `early_errors_present`
- [x] `first_correct_rate_improves`
- [x] `revision_count_decreases`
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

Math-17: Math-16 若通过, 一位数除数随机保持就有了练习稳定证据, 下一步适合加入更长被除数和中间零商位, 看同一过程链继续扩展。
