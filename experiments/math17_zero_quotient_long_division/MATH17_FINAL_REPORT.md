# APV2.1 Math-17 零商位长除法

Math-17 验证 APV2.1 能否把 Math-16 的一位数除数竖式链条扩展到更长被除数和中间零商位: 早期允许漏 0, 后期通过回读、反向验算、奖惩反馈和经验累计逐渐稳定。

## 结论

- 总体验收: PASS
- seed: 172026
- teacher-off 随机题流: 80 题, 8 轮
- 零商位题 / 高压力题: 48 / 71
- 最终正确: 80/80
- 首次正确 / 提交正确: 37 / 57
- 修订次数 / 提交前 / 奖惩后: 43 / 20 / 23
- 漏 0 修订, 提交前/奖惩后: 12 / 16
- first-correct 前半/后半: 0.2 -> 0.725
- 第一轮/最后一轮 revision: 9 -> 1
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math17_zero_quotient_long_division\math17_skill_experience_package_v17.json`
- 累计策略: `cumulative_skill_experience_zero_quotient_long_division_only`
- 无查询表证据: teacher-off 阶段只输入题目本身, 经验包保存过程、反馈、修订和曲线。
- 边界: 本轮证明一位数除数长除法和零商位保持雏形, 还不宣称完整小学数学全部完成。

## 小白解释

这一步像孩子已经会基本除法竖式后, 开始遇到商里面要写 0 的题。它一开始会把 102 写成 12 这样的错误, 但回读和验算会让它发现不闭合, 后面越练越能记住 0 也要占位。

teacher-off 阶段只给题目本身, 不给商、余数或下一步提示。经验包保存的是过程、感受、行动反馈和修订, 不是题目到答案的查询表。

如果通过, 说明除法技能能从普通题迁移到新的结构难点, 并能像人类练习一样从漏 0 到逐渐稳定。

它还不等于完整小学数学全部掌握, 也还没证明两位数除数、小数、分数和应用题已经完成。

## 它是怎么修的

提交前自修来自回读草稿、位值缺口、反向验算和余数边界不闭合, 没有教师答案参与。

提交后修订来自惩罚反馈, 惩罚 feedback 的 answer_payload 为空, 只触发重算和保持零商位的后继偏置。

## 哲学护栏
- 通用为主: Math-17 只延长一位数除数竖式链条并加入零商位压力, 不新增除法求解器。
- all-SA: 题目、竖式步骤、零商位保持、认知感受、行动反馈、奖惩都作为状态场材料。
- soft bias: 零商位修订来自位值缺口、反向验算、余数边界和行动反馈的软偏置, 不是固定规则。
- teacher-off: 当前题目阶段零 state_items、零 action_biases、零 feedback; 奖惩只在提交后出现。
- practice curve: 早期允许漏 0 和惩罚反馈, 验收重点是首次正确率上升、修订减少和最终闭环。
- parameterized action: 行动参数保留 dividend、divisor、current_prefix、quotient_digit、place_index、partial_remainder。
- 经验包累计: v17 保存过程经验、零位保持、局部重算、修订和反馈, 不保存按题目直接查结果的表。

## 后续小学数学规划
- Math-18: 两位数除数的估商、试商和调商前置积木。
- Math-19: 两位数除数竖式除法 teacher-off 组合实验。
- 后续: 除法应用题、验算式书写、小数除法、分数和单位换算。

## Round 曲线

| Round | 题数 | 零商位题 | 首次正确率 | 提交正确率 | 最终正确率 | 修订 | 反馈后修订 | 漏 0 | 稳定度 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 6 | 0.1 | 0.1 | 1.0 | 9 | 9 | 6 | 0.2 |
| 2 | 10 | 6 | 0.1 | 0.1 | 1.0 | 9 | 9 | 5 | 0.31 |
| 3 | 10 | 6 | 0.2 | 0.8 | 1.0 | 8 | 2 | 5 | 0.42 |
| 4 | 10 | 6 | 0.4 | 0.8 | 1.0 | 6 | 2 | 6 | 0.53 |
| 5 | 10 | 6 | 0.5 | 0.9 | 1.0 | 5 | 1 | 4 | 0.64 |
| 6 | 10 | 6 | 0.7 | 1.0 | 1.0 | 3 | 0 | 1 | 0.75 |
| 7 | 10 | 6 | 0.8 | 1.0 | 1.0 | 2 | 0 | 1 | 0.86 |
| 8 | 10 | 6 | 0.9 | 1.0 | 1.0 | 1 | 0 | 0 | 0.97 |

## 典型随机题
### R1: 2424 / 8
- 最终: `2424 / 8 = 303`
- first / submit / final: `{'quotient': 33, 'remainder': 0}` / `{'quotient': 33, 'remainder': 0}` / `{'quotient': 303, 'remainder': 0}`
- zero place / source / reason: `[3]` / `post_feedback_punishment` / `omit_zero_quotient_digit_under_place_pressure`
- 竖式局部:
  - step 1: 带下 2, 当前数 2, 商位 None, 乘回 0, 余数 2
  - step 2: 带下 4, 当前数 24, 商位 3, 乘回 24, 余数 0
  - step 3: 带下 2, 当前数 2, 商位 0, 乘回 0, 余数 2
  - step 4: 带下 4, 当前数 24, 商位 3, 乘回 24, 余数 0
- tick trace:
  - tick 7600: perceive_zero_quotient_long_division_prompt
  - tick 7601: recall_retained_long_division_chain
  - tick 7602: action_feedback_enter_state_field
  - tick 7603: successor_bias_recall_next_vertical_division_action
  - tick 7604: align_long_zero_quotient_layout
  - tick 7605: bring_down_digit
  - tick 7606: estimate_quotient_digit
  - tick 7607: multiply_quotient_digit_by_divisor
  - tick 7608: subtract_partial_product
  - tick 7609: check_partial_remainder_boundary
  - tick 7610: action_feedback_enter_state_field
  - tick 7611: successor_bias_recall_next_vertical_division_action
  - tick 7612: bring_down_digit
  - tick 7613: estimate_quotient_digit
  - tick 7614: multiply_quotient_digit_by_divisor
  - tick 7615: subtract_partial_product
  - tick 7616: check_partial_remainder_boundary
  - tick 7617: action_feedback_enter_state_field
  - tick 7618: successor_bias_recall_next_vertical_division_action
  - tick 7619: bring_down_digit
  - tick 7620: estimate_quotient_digit
  - tick 7621: preserve_zero_quotient_place
  - tick 7622: multiply_quotient_digit_by_divisor
  - tick 7623: subtract_partial_product
  - tick 7624: check_partial_remainder_boundary
  - tick 7625: action_feedback_enter_state_field
  - tick 7626: successor_bias_recall_next_vertical_division_action
  - tick 7627: bring_down_digit
  - tick 7628: estimate_quotient_digit
  - tick 7629: multiply_quotient_digit_by_divisor

### R1: 7368 / 8
- 最终: `7368 / 8 = 921`
- first / submit / final: `{'quotient': 920, 'remainder': 8}` / `{'quotient': 920, 'remainder': 8}` / `{'quotient': 921, 'remainder': 0}`
- zero place / source / reason: `[]` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 7, 当前数 7, 商位 None, 乘回 0, 余数 7
  - step 2: 带下 3, 当前数 73, 商位 9, 乘回 72, 余数 1
  - step 3: 带下 6, 当前数 16, 商位 2, 乘回 16, 余数 0
  - step 4: 带下 8, 当前数 8, 商位 1, 乘回 8, 余数 0
- tick trace:
  - tick 7730: perceive_zero_quotient_long_division_prompt
  - tick 7731: recall_retained_long_division_chain
  - tick 7732: action_feedback_enter_state_field
  - tick 7733: successor_bias_recall_next_vertical_division_action
  - tick 7734: align_long_zero_quotient_layout
  - tick 7735: bring_down_digit
  - tick 7736: estimate_quotient_digit
  - tick 7737: multiply_quotient_digit_by_divisor
  - tick 7738: subtract_partial_product
  - tick 7739: check_partial_remainder_boundary
  - tick 7740: action_feedback_enter_state_field
  - tick 7741: successor_bias_recall_next_vertical_division_action
  - tick 7742: bring_down_digit
  - tick 7743: estimate_quotient_digit
  - tick 7744: multiply_quotient_digit_by_divisor
  - tick 7745: subtract_partial_product
  - tick 7746: check_partial_remainder_boundary
  - tick 7747: action_feedback_enter_state_field
  - tick 7748: successor_bias_recall_next_vertical_division_action
  - tick 7749: bring_down_digit
  - tick 7750: estimate_quotient_digit
  - tick 7751: multiply_quotient_digit_by_divisor
  - tick 7752: subtract_partial_product
  - tick 7753: check_partial_remainder_boundary
  - tick 7754: action_feedback_enter_state_field
  - tick 7755: successor_bias_recall_next_vertical_division_action
  - tick 7756: bring_down_digit
  - tick 7757: estimate_quotient_digit
  - tick 7758: multiply_quotient_digit_by_divisor
  - tick 7759: subtract_partial_product

### R1: 48032 / 6
- 最终: `48032 / 6 = 8005 r 2`
- first / submit / final: `{'quotient': 805, 'remainder': 2}` / `{'quotient': 805, 'remainder': 2}` / `{'quotient': 8005, 'remainder': 2}`
- zero place / source / reason: `[3, 4]` / `post_feedback_punishment` / `omit_zero_quotient_digit_under_place_pressure`
- 竖式局部:
  - step 1: 带下 4, 当前数 4, 商位 None, 乘回 0, 余数 4
  - step 2: 带下 8, 当前数 48, 商位 8, 乘回 48, 余数 0
  - step 3: 带下 0, 当前数 0, 商位 0, 乘回 0, 余数 0
  - step 4: 带下 3, 当前数 3, 商位 0, 乘回 0, 余数 3
  - step 5: 带下 2, 当前数 32, 商位 5, 乘回 30, 余数 2
- tick trace:
  - tick 7860: perceive_zero_quotient_long_division_prompt
  - tick 7861: recall_retained_long_division_chain
  - tick 7862: action_feedback_enter_state_field
  - tick 7863: successor_bias_recall_next_vertical_division_action
  - tick 7864: align_long_zero_quotient_layout
  - tick 7865: bring_down_digit
  - tick 7866: estimate_quotient_digit
  - tick 7867: multiply_quotient_digit_by_divisor
  - tick 7868: subtract_partial_product
  - tick 7869: check_partial_remainder_boundary
  - tick 7870: action_feedback_enter_state_field
  - tick 7871: successor_bias_recall_next_vertical_division_action
  - tick 7872: bring_down_digit
  - tick 7873: estimate_quotient_digit
  - tick 7874: multiply_quotient_digit_by_divisor
  - tick 7875: subtract_partial_product
  - tick 7876: check_partial_remainder_boundary
  - tick 7877: action_feedback_enter_state_field
  - tick 7878: successor_bias_recall_next_vertical_division_action
  - tick 7879: bring_down_digit
  - tick 7880: estimate_quotient_digit
  - tick 7881: preserve_zero_quotient_place
  - tick 7882: multiply_quotient_digit_by_divisor
  - tick 7883: subtract_partial_product
  - tick 7884: check_partial_remainder_boundary
  - tick 7885: action_feedback_enter_state_field
  - tick 7886: successor_bias_recall_next_vertical_division_action
  - tick 7887: bring_down_digit
  - tick 7888: estimate_quotient_digit
  - tick 7889: preserve_zero_quotient_place

### R1: 4783 / 9
- 最终: `4783 / 9 = 531 r 4`
- first / submit / final: `{'quotient': 530, 'remainder': 13}` / `{'quotient': 530, 'remainder': 13}` / `{'quotient': 531, 'remainder': 4}`
- zero place / source / reason: `[]` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 4, 当前数 4, 商位 None, 乘回 0, 余数 4
  - step 2: 带下 7, 当前数 47, 商位 5, 乘回 45, 余数 2
  - step 3: 带下 8, 当前数 28, 商位 3, 乘回 27, 余数 1
  - step 4: 带下 3, 当前数 13, 商位 1, 乘回 9, 余数 4
- tick trace:
  - tick 7990: perceive_zero_quotient_long_division_prompt
  - tick 7991: recall_retained_long_division_chain
  - tick 7992: action_feedback_enter_state_field
  - tick 7993: successor_bias_recall_next_vertical_division_action
  - tick 7994: align_long_zero_quotient_layout
  - tick 7995: bring_down_digit
  - tick 7996: estimate_quotient_digit
  - tick 7997: multiply_quotient_digit_by_divisor
  - tick 7998: subtract_partial_product
  - tick 7999: check_partial_remainder_boundary
  - tick 8000: action_feedback_enter_state_field
  - tick 8001: successor_bias_recall_next_vertical_division_action
  - tick 8002: bring_down_digit
  - tick 8003: estimate_quotient_digit
  - tick 8004: multiply_quotient_digit_by_divisor
  - tick 8005: subtract_partial_product
  - tick 8006: check_partial_remainder_boundary
  - tick 8007: action_feedback_enter_state_field
  - tick 8008: successor_bias_recall_next_vertical_division_action
  - tick 8009: bring_down_digit
  - tick 8010: estimate_quotient_digit
  - tick 8011: multiply_quotient_digit_by_divisor
  - tick 8012: subtract_partial_product
  - tick 8013: check_partial_remainder_boundary
  - tick 8014: action_feedback_enter_state_field
  - tick 8015: successor_bias_recall_next_vertical_division_action
  - tick 8016: bring_down_digit
  - tick 8017: estimate_quotient_digit
  - tick 8018: multiply_quotient_digit_by_divisor
  - tick 8019: subtract_partial_product

### R1: 3027 / 6
- 最终: `3027 / 6 = 504 r 3`
- first / submit / final: `{'quotient': 54, 'remainder': 3}` / `{'quotient': 54, 'remainder': 3}` / `{'quotient': 504, 'remainder': 3}`
- zero place / source / reason: `[3]` / `post_feedback_punishment` / `omit_zero_quotient_digit_under_place_pressure`
- 竖式局部:
  - step 1: 带下 3, 当前数 3, 商位 None, 乘回 0, 余数 3
  - step 2: 带下 0, 当前数 30, 商位 5, 乘回 30, 余数 0
  - step 3: 带下 2, 当前数 2, 商位 0, 乘回 0, 余数 2
  - step 4: 带下 7, 当前数 27, 商位 4, 乘回 24, 余数 3
- tick trace:
  - tick 8120: perceive_zero_quotient_long_division_prompt
  - tick 8121: recall_retained_long_division_chain
  - tick 8122: action_feedback_enter_state_field
  - tick 8123: successor_bias_recall_next_vertical_division_action
  - tick 8124: align_long_zero_quotient_layout
  - tick 8125: bring_down_digit
  - tick 8126: estimate_quotient_digit
  - tick 8127: multiply_quotient_digit_by_divisor
  - tick 8128: subtract_partial_product
  - tick 8129: check_partial_remainder_boundary
  - tick 8130: action_feedback_enter_state_field
  - tick 8131: successor_bias_recall_next_vertical_division_action
  - tick 8132: bring_down_digit
  - tick 8133: estimate_quotient_digit
  - tick 8134: multiply_quotient_digit_by_divisor
  - tick 8135: subtract_partial_product
  - tick 8136: check_partial_remainder_boundary
  - tick 8137: action_feedback_enter_state_field
  - tick 8138: successor_bias_recall_next_vertical_division_action
  - tick 8139: bring_down_digit
  - tick 8140: estimate_quotient_digit
  - tick 8141: preserve_zero_quotient_place
  - tick 8142: multiply_quotient_digit_by_divisor
  - tick 8143: subtract_partial_product
  - tick 8144: check_partial_remainder_boundary
  - tick 8145: action_feedback_enter_state_field
  - tick 8146: successor_bias_recall_next_vertical_division_action
  - tick 8147: bring_down_digit
  - tick 8148: estimate_quotient_digit
  - tick 8149: multiply_quotient_digit_by_divisor

### R1: 1144 / 9
- 最终: `1144 / 9 = 127 r 1`
- first / submit / final: `{'quotient': 126, 'remainder': 10}` / `{'quotient': 126, 'remainder': 10}` / `{'quotient': 127, 'remainder': 1}`
- zero place / source / reason: `[]` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 1, 当前数 11, 商位 1, 乘回 9, 余数 2
  - step 3: 带下 4, 当前数 24, 商位 2, 乘回 18, 余数 6
  - step 4: 带下 4, 当前数 64, 商位 7, 乘回 63, 余数 1
- tick trace:
  - tick 8250: perceive_zero_quotient_long_division_prompt
  - tick 8251: recall_retained_long_division_chain
  - tick 8252: action_feedback_enter_state_field
  - tick 8253: successor_bias_recall_next_vertical_division_action
  - tick 8254: align_long_zero_quotient_layout
  - tick 8255: bring_down_digit
  - tick 8256: estimate_quotient_digit
  - tick 8257: multiply_quotient_digit_by_divisor
  - tick 8258: subtract_partial_product
  - tick 8259: check_partial_remainder_boundary
  - tick 8260: action_feedback_enter_state_field
  - tick 8261: successor_bias_recall_next_vertical_division_action
  - tick 8262: bring_down_digit
  - tick 8263: estimate_quotient_digit
  - tick 8264: multiply_quotient_digit_by_divisor
  - tick 8265: subtract_partial_product
  - tick 8266: check_partial_remainder_boundary
  - tick 8267: action_feedback_enter_state_field
  - tick 8268: successor_bias_recall_next_vertical_division_action
  - tick 8269: bring_down_digit
  - tick 8270: estimate_quotient_digit
  - tick 8271: multiply_quotient_digit_by_divisor
  - tick 8272: subtract_partial_product
  - tick 8273: check_partial_remainder_boundary
  - tick 8274: action_feedback_enter_state_field
  - tick 8275: successor_bias_recall_next_vertical_division_action
  - tick 8276: bring_down_digit
  - tick 8277: estimate_quotient_digit
  - tick 8278: multiply_quotient_digit_by_divisor
  - tick 8279: subtract_partial_product

### R1: 1831 / 6
- 最终: `1831 / 6 = 305 r 1`
- first / submit / final: `{'quotient': 35, 'remainder': 1}` / `{'quotient': 35, 'remainder': 1}` / `{'quotient': 305, 'remainder': 1}`
- zero place / source / reason: `[3]` / `post_feedback_punishment` / `omit_zero_quotient_digit_under_place_pressure`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 8, 当前数 18, 商位 3, 乘回 18, 余数 0
  - step 3: 带下 3, 当前数 3, 商位 0, 乘回 0, 余数 3
  - step 4: 带下 1, 当前数 31, 商位 5, 乘回 30, 余数 1
- tick trace:
  - tick 8380: perceive_zero_quotient_long_division_prompt
  - tick 8381: recall_retained_long_division_chain
  - tick 8382: action_feedback_enter_state_field
  - tick 8383: successor_bias_recall_next_vertical_division_action
  - tick 8384: align_long_zero_quotient_layout
  - tick 8385: bring_down_digit
  - tick 8386: estimate_quotient_digit
  - tick 8387: multiply_quotient_digit_by_divisor
  - tick 8388: subtract_partial_product
  - tick 8389: check_partial_remainder_boundary
  - tick 8390: action_feedback_enter_state_field
  - tick 8391: successor_bias_recall_next_vertical_division_action
  - tick 8392: bring_down_digit
  - tick 8393: estimate_quotient_digit
  - tick 8394: multiply_quotient_digit_by_divisor
  - tick 8395: subtract_partial_product
  - tick 8396: check_partial_remainder_boundary
  - tick 8397: action_feedback_enter_state_field
  - tick 8398: successor_bias_recall_next_vertical_division_action
  - tick 8399: bring_down_digit
  - tick 8400: estimate_quotient_digit
  - tick 8401: preserve_zero_quotient_place
  - tick 8402: multiply_quotient_digit_by_divisor
  - tick 8403: subtract_partial_product
  - tick 8404: check_partial_remainder_boundary
  - tick 8405: action_feedback_enter_state_field
  - tick 8406: successor_bias_recall_next_vertical_division_action
  - tick 8407: bring_down_digit
  - tick 8408: estimate_quotient_digit
  - tick 8409: multiply_quotient_digit_by_divisor

### R1: 11251 / 7
- 最终: `11251 / 7 = 1607 r 2`
- first / submit / final: `{'quotient': 167, 'remainder': 2}` / `{'quotient': 167, 'remainder': 2}` / `{'quotient': 1607, 'remainder': 2}`
- zero place / source / reason: `[4]` / `post_feedback_punishment` / `omit_zero_quotient_digit_under_place_pressure`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 1, 当前数 11, 商位 1, 乘回 7, 余数 4
  - step 3: 带下 2, 当前数 42, 商位 6, 乘回 42, 余数 0
  - step 4: 带下 5, 当前数 5, 商位 0, 乘回 0, 余数 5
  - step 5: 带下 1, 当前数 51, 商位 7, 乘回 49, 余数 2
- tick trace:
  - tick 8510: perceive_zero_quotient_long_division_prompt
  - tick 8511: recall_retained_long_division_chain
  - tick 8512: action_feedback_enter_state_field
  - tick 8513: successor_bias_recall_next_vertical_division_action
  - tick 8514: align_long_zero_quotient_layout
  - tick 8515: bring_down_digit
  - tick 8516: estimate_quotient_digit
  - tick 8517: multiply_quotient_digit_by_divisor
  - tick 8518: subtract_partial_product
  - tick 8519: check_partial_remainder_boundary
  - tick 8520: action_feedback_enter_state_field
  - tick 8521: successor_bias_recall_next_vertical_division_action
  - tick 8522: bring_down_digit
  - tick 8523: estimate_quotient_digit
  - tick 8524: multiply_quotient_digit_by_divisor
  - tick 8525: subtract_partial_product
  - tick 8526: check_partial_remainder_boundary
  - tick 8527: action_feedback_enter_state_field
  - tick 8528: successor_bias_recall_next_vertical_division_action
  - tick 8529: bring_down_digit
  - tick 8530: estimate_quotient_digit
  - tick 8531: multiply_quotient_digit_by_divisor
  - tick 8532: subtract_partial_product
  - tick 8533: check_partial_remainder_boundary
  - tick 8534: action_feedback_enter_state_field
  - tick 8535: successor_bias_recall_next_vertical_division_action
  - tick 8536: bring_down_digit
  - tick 8537: estimate_quotient_digit
  - tick 8538: preserve_zero_quotient_place
  - tick 8539: multiply_quotient_digit_by_divisor

### R1: 1636 / 4
- 最终: `1636 / 4 = 409`
- first / submit / final: `{'quotient': 49, 'remainder': 0}` / `{'quotient': 49, 'remainder': 0}` / `{'quotient': 409, 'remainder': 0}`
- zero place / source / reason: `[3]` / `post_feedback_punishment` / `omit_zero_quotient_digit_under_place_pressure`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 6, 当前数 16, 商位 4, 乘回 16, 余数 0
  - step 3: 带下 3, 当前数 3, 商位 0, 乘回 0, 余数 3
  - step 4: 带下 6, 当前数 36, 商位 9, 乘回 36, 余数 0
- tick trace:
  - tick 8640: perceive_zero_quotient_long_division_prompt
  - tick 8641: recall_retained_long_division_chain
  - tick 8642: action_feedback_enter_state_field
  - tick 8643: successor_bias_recall_next_vertical_division_action
  - tick 8644: align_long_zero_quotient_layout
  - tick 8645: bring_down_digit
  - tick 8646: estimate_quotient_digit
  - tick 8647: multiply_quotient_digit_by_divisor
  - tick 8648: subtract_partial_product
  - tick 8649: check_partial_remainder_boundary
  - tick 8650: action_feedback_enter_state_field
  - tick 8651: successor_bias_recall_next_vertical_division_action
  - tick 8652: bring_down_digit
  - tick 8653: estimate_quotient_digit
  - tick 8654: multiply_quotient_digit_by_divisor
  - tick 8655: subtract_partial_product
  - tick 8656: check_partial_remainder_boundary
  - tick 8657: action_feedback_enter_state_field
  - tick 8658: successor_bias_recall_next_vertical_division_action
  - tick 8659: bring_down_digit
  - tick 8660: estimate_quotient_digit
  - tick 8661: preserve_zero_quotient_place
  - tick 8662: multiply_quotient_digit_by_divisor
  - tick 8663: subtract_partial_product
  - tick 8664: check_partial_remainder_boundary
  - tick 8665: action_feedback_enter_state_field
  - tick 8666: successor_bias_recall_next_vertical_division_action
  - tick 8667: bring_down_digit
  - tick 8668: estimate_quotient_digit
  - tick 8669: multiply_quotient_digit_by_divisor

### R1: 5933 / 6
- 最终: `5933 / 6 = 988 r 5`
- first / submit / final: `{'quotient': 988, 'remainder': 5}` / `{'quotient': 988, 'remainder': 5}` / `{'quotient': 988, 'remainder': 5}`
- zero place / source / reason: `[]` / `none` / `none`
- 竖式局部:
  - step 1: 带下 5, 当前数 5, 商位 None, 乘回 0, 余数 5
  - step 2: 带下 9, 当前数 59, 商位 9, 乘回 54, 余数 5
  - step 3: 带下 3, 当前数 53, 商位 8, 乘回 48, 余数 5
  - step 4: 带下 3, 当前数 53, 商位 8, 乘回 48, 余数 5
- tick trace:
  - tick 8770: perceive_zero_quotient_long_division_prompt
  - tick 8771: recall_retained_long_division_chain
  - tick 8772: action_feedback_enter_state_field
  - tick 8773: successor_bias_recall_next_vertical_division_action
  - tick 8774: align_long_zero_quotient_layout
  - tick 8775: bring_down_digit
  - tick 8776: estimate_quotient_digit
  - tick 8777: multiply_quotient_digit_by_divisor
  - tick 8778: subtract_partial_product
  - tick 8779: check_partial_remainder_boundary
  - tick 8780: action_feedback_enter_state_field
  - tick 8781: successor_bias_recall_next_vertical_division_action
  - tick 8782: bring_down_digit
  - tick 8783: estimate_quotient_digit
  - tick 8784: multiply_quotient_digit_by_divisor
  - tick 8785: subtract_partial_product
  - tick 8786: check_partial_remainder_boundary
  - tick 8787: action_feedback_enter_state_field
  - tick 8788: successor_bias_recall_next_vertical_division_action
  - tick 8789: bring_down_digit
  - tick 8790: estimate_quotient_digit
  - tick 8791: multiply_quotient_digit_by_divisor
  - tick 8792: subtract_partial_product
  - tick 8793: check_partial_remainder_boundary
  - tick 8794: action_feedback_enter_state_field
  - tick 8795: successor_bias_recall_next_vertical_division_action
  - tick 8796: bring_down_digit
  - tick 8797: estimate_quotient_digit
  - tick 8798: multiply_quotient_digit_by_divisor
  - tick 8799: subtract_partial_product

### R2: 2674 / 7
- 最终: `2674 / 7 = 382`
- first / submit / final: `{'quotient': 381, 'remainder': 7}` / `{'quotient': 381, 'remainder': 7}` / `{'quotient': 382, 'remainder': 0}`
- zero place / source / reason: `[]` / `post_feedback_punishment` / `stopped_one_group_early_remainder_equals_divisor`
- 竖式局部:
  - step 1: 带下 2, 当前数 2, 商位 None, 乘回 0, 余数 2
  - step 2: 带下 6, 当前数 26, 商位 3, 乘回 21, 余数 5
  - step 3: 带下 7, 当前数 57, 商位 8, 乘回 56, 余数 1
  - step 4: 带下 4, 当前数 14, 商位 2, 乘回 14, 余数 0
- tick trace:
  - tick 8900: perceive_zero_quotient_long_division_prompt
  - tick 8901: recall_retained_long_division_chain
  - tick 8902: action_feedback_enter_state_field
  - tick 8903: successor_bias_recall_next_vertical_division_action
  - tick 8904: align_long_zero_quotient_layout
  - tick 8905: bring_down_digit
  - tick 8906: estimate_quotient_digit
  - tick 8907: multiply_quotient_digit_by_divisor
  - tick 8908: subtract_partial_product
  - tick 8909: check_partial_remainder_boundary
  - tick 8910: action_feedback_enter_state_field
  - tick 8911: successor_bias_recall_next_vertical_division_action
  - tick 8912: bring_down_digit
  - tick 8913: estimate_quotient_digit
  - tick 8914: multiply_quotient_digit_by_divisor
  - tick 8915: subtract_partial_product
  - tick 8916: check_partial_remainder_boundary
  - tick 8917: action_feedback_enter_state_field
  - tick 8918: successor_bias_recall_next_vertical_division_action
  - tick 8919: bring_down_digit
  - tick 8920: estimate_quotient_digit
  - tick 8921: multiply_quotient_digit_by_divisor
  - tick 8922: subtract_partial_product
  - tick 8923: check_partial_remainder_boundary
  - tick 8924: action_feedback_enter_state_field
  - tick 8925: successor_bias_recall_next_vertical_division_action
  - tick 8926: bring_down_digit
  - tick 8927: estimate_quotient_digit
  - tick 8928: multiply_quotient_digit_by_divisor
  - tick 8929: subtract_partial_product

### R2: 1533 / 5
- 最终: `1533 / 5 = 306 r 3`
- first / submit / final: `{'quotient': 36, 'remainder': 3}` / `{'quotient': 36, 'remainder': 3}` / `{'quotient': 306, 'remainder': 3}`
- zero place / source / reason: `[3]` / `post_feedback_punishment` / `omit_zero_quotient_digit_under_place_pressure`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 5, 当前数 15, 商位 3, 乘回 15, 余数 0
  - step 3: 带下 3, 当前数 3, 商位 0, 乘回 0, 余数 3
  - step 4: 带下 3, 当前数 33, 商位 6, 乘回 30, 余数 3
- tick trace:
  - tick 9030: perceive_zero_quotient_long_division_prompt
  - tick 9031: recall_retained_long_division_chain
  - tick 9032: action_feedback_enter_state_field
  - tick 9033: successor_bias_recall_next_vertical_division_action
  - tick 9034: align_long_zero_quotient_layout
  - tick 9035: bring_down_digit
  - tick 9036: estimate_quotient_digit
  - tick 9037: multiply_quotient_digit_by_divisor
  - tick 9038: subtract_partial_product
  - tick 9039: check_partial_remainder_boundary
  - tick 9040: action_feedback_enter_state_field
  - tick 9041: successor_bias_recall_next_vertical_division_action
  - tick 9042: bring_down_digit
  - tick 9043: estimate_quotient_digit
  - tick 9044: multiply_quotient_digit_by_divisor
  - tick 9045: subtract_partial_product
  - tick 9046: check_partial_remainder_boundary
  - tick 9047: action_feedback_enter_state_field
  - tick 9048: successor_bias_recall_next_vertical_division_action
  - tick 9049: bring_down_digit
  - tick 9050: estimate_quotient_digit
  - tick 9051: preserve_zero_quotient_place
  - tick 9052: multiply_quotient_digit_by_divisor
  - tick 9053: subtract_partial_product
  - tick 9054: check_partial_remainder_boundary
  - tick 9055: action_feedback_enter_state_field
  - tick 9056: successor_bias_recall_next_vertical_division_action
  - tick 9057: bring_down_digit
  - tick 9058: estimate_quotient_digit
  - tick 9059: multiply_quotient_digit_by_divisor

### R2: 3226 / 4
- 最终: `3226 / 4 = 806 r 2`
- first / submit / final: `{'quotient': 86, 'remainder': 2}` / `{'quotient': 86, 'remainder': 2}` / `{'quotient': 806, 'remainder': 2}`
- zero place / source / reason: `[3]` / `post_feedback_punishment` / `omit_zero_quotient_digit_under_place_pressure`
- 竖式局部:
  - step 1: 带下 3, 当前数 3, 商位 None, 乘回 0, 余数 3
  - step 2: 带下 2, 当前数 32, 商位 8, 乘回 32, 余数 0
  - step 3: 带下 2, 当前数 2, 商位 0, 乘回 0, 余数 2
  - step 4: 带下 6, 当前数 26, 商位 6, 乘回 24, 余数 2
- tick trace:
  - tick 9160: perceive_zero_quotient_long_division_prompt
  - tick 9161: recall_retained_long_division_chain
  - tick 9162: action_feedback_enter_state_field
  - tick 9163: successor_bias_recall_next_vertical_division_action
  - tick 9164: align_long_zero_quotient_layout
  - tick 9165: bring_down_digit
  - tick 9166: estimate_quotient_digit
  - tick 9167: multiply_quotient_digit_by_divisor
  - tick 9168: subtract_partial_product
  - tick 9169: check_partial_remainder_boundary
  - tick 9170: action_feedback_enter_state_field
  - tick 9171: successor_bias_recall_next_vertical_division_action
  - tick 9172: bring_down_digit
  - tick 9173: estimate_quotient_digit
  - tick 9174: multiply_quotient_digit_by_divisor
  - tick 9175: subtract_partial_product
  - tick 9176: check_partial_remainder_boundary
  - tick 9177: action_feedback_enter_state_field
  - tick 9178: successor_bias_recall_next_vertical_division_action
  - tick 9179: bring_down_digit
  - tick 9180: estimate_quotient_digit
  - tick 9181: preserve_zero_quotient_place
  - tick 9182: multiply_quotient_digit_by_divisor
  - tick 9183: subtract_partial_product
  - tick 9184: check_partial_remainder_boundary
  - tick 9185: action_feedback_enter_state_field
  - tick 9186: successor_bias_recall_next_vertical_division_action
  - tick 9187: bring_down_digit
  - tick 9188: estimate_quotient_digit
  - tick 9189: multiply_quotient_digit_by_divisor

### R2: 3545 / 8
- 最终: `3545 / 8 = 443 r 1`
- first / submit / final: `{'quotient': 442, 'remainder': 9}` / `{'quotient': 442, 'remainder': 9}` / `{'quotient': 443, 'remainder': 1}`
- zero place / source / reason: `[]` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 3, 当前数 3, 商位 None, 乘回 0, 余数 3
  - step 2: 带下 5, 当前数 35, 商位 4, 乘回 32, 余数 3
  - step 3: 带下 4, 当前数 34, 商位 4, 乘回 32, 余数 2
  - step 4: 带下 5, 当前数 25, 商位 3, 乘回 24, 余数 1
- tick trace:
  - tick 9290: perceive_zero_quotient_long_division_prompt
  - tick 9291: recall_retained_long_division_chain
  - tick 9292: action_feedback_enter_state_field
  - tick 9293: successor_bias_recall_next_vertical_division_action
  - tick 9294: align_long_zero_quotient_layout
  - tick 9295: bring_down_digit
  - tick 9296: estimate_quotient_digit
  - tick 9297: multiply_quotient_digit_by_divisor
  - tick 9298: subtract_partial_product
  - tick 9299: check_partial_remainder_boundary
  - tick 9300: action_feedback_enter_state_field
  - tick 9301: successor_bias_recall_next_vertical_division_action
  - tick 9302: bring_down_digit
  - tick 9303: estimate_quotient_digit
  - tick 9304: multiply_quotient_digit_by_divisor
  - tick 9305: subtract_partial_product
  - tick 9306: check_partial_remainder_boundary
  - tick 9307: action_feedback_enter_state_field
  - tick 9308: successor_bias_recall_next_vertical_division_action
  - tick 9309: bring_down_digit
  - tick 9310: estimate_quotient_digit
  - tick 9311: multiply_quotient_digit_by_divisor
  - tick 9312: subtract_partial_product
  - tick 9313: check_partial_remainder_boundary
  - tick 9314: action_feedback_enter_state_field
  - tick 9315: successor_bias_recall_next_vertical_division_action
  - tick 9316: bring_down_digit
  - tick 9317: estimate_quotient_digit
  - tick 9318: multiply_quotient_digit_by_divisor
  - tick 9319: subtract_partial_product

### R2: 18233 / 7
- 最终: `18233 / 7 = 2604 r 5`
- first / submit / final: `{'quotient': 264, 'remainder': 5}` / `{'quotient': 264, 'remainder': 5}` / `{'quotient': 2604, 'remainder': 5}`
- zero place / source / reason: `[4]` / `post_feedback_punishment` / `omit_zero_quotient_digit_under_place_pressure`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 8, 当前数 18, 商位 2, 乘回 14, 余数 4
  - step 3: 带下 2, 当前数 42, 商位 6, 乘回 42, 余数 0
  - step 4: 带下 3, 当前数 3, 商位 0, 乘回 0, 余数 3
  - step 5: 带下 3, 当前数 33, 商位 4, 乘回 28, 余数 5
- tick trace:
  - tick 9420: perceive_zero_quotient_long_division_prompt
  - tick 9421: recall_retained_long_division_chain
  - tick 9422: action_feedback_enter_state_field
  - tick 9423: successor_bias_recall_next_vertical_division_action
  - tick 9424: align_long_zero_quotient_layout
  - tick 9425: bring_down_digit
  - tick 9426: estimate_quotient_digit
  - tick 9427: multiply_quotient_digit_by_divisor
  - tick 9428: subtract_partial_product
  - tick 9429: check_partial_remainder_boundary
  - tick 9430: action_feedback_enter_state_field
  - tick 9431: successor_bias_recall_next_vertical_division_action
  - tick 9432: bring_down_digit
  - tick 9433: estimate_quotient_digit
  - tick 9434: multiply_quotient_digit_by_divisor
  - tick 9435: subtract_partial_product
  - tick 9436: check_partial_remainder_boundary
  - tick 9437: action_feedback_enter_state_field
  - tick 9438: successor_bias_recall_next_vertical_division_action
  - tick 9439: bring_down_digit
  - tick 9440: estimate_quotient_digit
  - tick 9441: multiply_quotient_digit_by_divisor
  - tick 9442: subtract_partial_product
  - tick 9443: check_partial_remainder_boundary
  - tick 9444: action_feedback_enter_state_field
  - tick 9445: successor_bias_recall_next_vertical_division_action
  - tick 9446: bring_down_digit
  - tick 9447: estimate_quotient_digit
  - tick 9448: preserve_zero_quotient_place
  - tick 9449: multiply_quotient_digit_by_divisor

### R2: 1249 / 9
- 最终: `1249 / 9 = 138 r 7`
- first / submit / final: `{'quotient': 137, 'remainder': 16}` / `{'quotient': 137, 'remainder': 16}` / `{'quotient': 138, 'remainder': 7}`
- zero place / source / reason: `[]` / `post_feedback_punishment` / `under_estimated_quotient_digit_with_large_remainder`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 2, 当前数 12, 商位 1, 乘回 9, 余数 3
  - step 3: 带下 4, 当前数 34, 商位 3, 乘回 27, 余数 7
  - step 4: 带下 9, 当前数 79, 商位 8, 乘回 72, 余数 7
- tick trace:
  - tick 9550: perceive_zero_quotient_long_division_prompt
  - tick 9551: recall_retained_long_division_chain
  - tick 9552: action_feedback_enter_state_field
  - tick 9553: successor_bias_recall_next_vertical_division_action
  - tick 9554: align_long_zero_quotient_layout
  - tick 9555: bring_down_digit
  - tick 9556: estimate_quotient_digit
  - tick 9557: multiply_quotient_digit_by_divisor
  - tick 9558: subtract_partial_product
  - tick 9559: check_partial_remainder_boundary
  - tick 9560: action_feedback_enter_state_field
  - tick 9561: successor_bias_recall_next_vertical_division_action
  - tick 9562: bring_down_digit
  - tick 9563: estimate_quotient_digit
  - tick 9564: multiply_quotient_digit_by_divisor
  - tick 9565: subtract_partial_product
  - tick 9566: check_partial_remainder_boundary
  - tick 9567: action_feedback_enter_state_field
  - tick 9568: successor_bias_recall_next_vertical_division_action
  - tick 9569: bring_down_digit
  - tick 9570: estimate_quotient_digit
  - tick 9571: multiply_quotient_digit_by_divisor
  - tick 9572: subtract_partial_product
  - tick 9573: check_partial_remainder_boundary
  - tick 9574: action_feedback_enter_state_field
  - tick 9575: successor_bias_recall_next_vertical_division_action
  - tick 9576: bring_down_digit
  - tick 9577: estimate_quotient_digit
  - tick 9578: multiply_quotient_digit_by_divisor
  - tick 9579: subtract_partial_product

## 累计摘要

```json
{
  "practice_count": 80,
  "zero_quotient_case_count": 48,
  "zero_omission_count": 28,
  "first_correct_count": 37,
  "first_correct_rate": 0.4625,
  "submitted_correct_count": 57,
  "submitted_correct_rate": 0.7125,
  "final_correct_count": 80,
  "final_correct_rate": 1.0,
  "vertical_step_event_count": 331,
  "quotient_digit_event_count": 331,
  "partial_product_event_count": 331,
  "partial_subtraction_event_count": 331,
  "zero_place_event_count": 56,
  "reverse_check_event_count": 160,
  "remainder_boundary_event_count": 160,
  "local_recompute_count": 43,
  "revision_count": 43,
  "feedback_count": 103,
  "reward_count": 80,
  "punishment_count": 23,
  "process_stability_event_count": 80,
  "retention_round_summary_count": 8,
  "inherited_event_count": 1357,
  "new_event_count": 2057,
  "cumulative_event_count": 3414
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `landing_report_cold_save_exists`
- [x] `loaded_math16_package`
- [x] `source_is_math16_v16`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `case_count`
- [x] `new_random_prompts`
- [x] `zero_quotient_cases_present`
- [x] `high_pressure_cases_present`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `early_errors_present`
- [x] `first_correct_rate_improves`
- [x] `revision_count_decreases`
- [x] `pre_submit_revision_recorded`
- [x] `post_feedback_revision_recorded`
- [x] `local_recompute_recorded`
- [x] `vertical_process_recorded`
- [x] `zero_place_process_recorded`
- [x] `reverse_and_remainder_checks_recorded`
- [x] `reward_and_punishment_recorded`
- [x] `all_cases_have_required_trace`
- [x] `zero_cases_have_zero_place_trace`
- [x] `corrected_cases_have_recompute_trace`
- [x] `uses_cognitive_feeling_factory`
- [x] `package_has_no_forbidden_terms`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-18: Math-17 若通过, 一位数除数的长除法和零商位保持已经有随机保持证据, 下一步应准备两位数除数所需的估商与调商积木。
