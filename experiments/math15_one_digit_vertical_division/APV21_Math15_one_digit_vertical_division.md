# APV2.1 Math-15 一位数除数竖式除法

Math-15 验证 APV2.1 能否在 teacher-off 条件下, 复用除法前置积木并组合出一位数除数的竖式除法过程: 带下、估商、乘回去、相减、检查余数、回读、验算、修订、提交。

## 结论

- 总体验收: PASS
- seed: 152026
- teacher-off 题流: 50 题, 5 轮
- 两位数 / 三位数题: 20 / 30
- 整除题 / 有余数题: 20 / 30
- 首次正确 / 提交正确 / 最终正确: 20 / 40 / 50
- 提交前自修: 20
- 奖惩后修订: 10
- 竖式步 / 商位估计 / 部分积 / 部分相减: 130 / 130 / 130 / 130
- 反向验算 / 余数边界检查: 100 / 100
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math15_one_digit_vertical_division\math15_skill_experience_package_v15.json`
- 累计策略: `cumulative_skill_experience_one_digit_vertical_division_only`
- 边界: 本轮证明一位数除数竖式除法雏形, 还不宣称完整小学除法全部完成。

## 小白解释

这一轮像教小孩列竖式除法: 不是只背结果, 而是先把被除数一位一位带下来, 每次估一个商位, 再用商位乘除数、相减, 看剩下的数是不是小于除数。

有些题在提交前会回读自己的竖式草稿, 用 商乘除数再加余数 是否等于原数来验算; 如果不对, 就先修再提交。另一些题会先错交, 系统只给惩罚不告诉答案, 然后它重新回读并重跑竖式链修正。

teacher-off 的题目只给 dividend/divisor, 不给商、余数或下一步动作。经验包保存的是行动参数、局部反馈、认知感受和修订轨迹, 不是按题目查结果的表。

如果通过, 说明 AP 已能把分组、重复减法、反向乘法验算、余数边界和竖式列处理组合成可审计的一位数除法过程。

它还不等于完整小学除法全部完成; 多位除数、小数、分数、应用题读题和长期真实环境仍要继续测。

## 哲学护栏
- 通用为主: Math-15 只把 Math-14 的除法前置积木组合成一位数除数竖式链, 不新增除法答案器。
- all-SA: 题目、布局、当前前缀、商位、部分积、部分余数、回读、认知感受、行动反馈和奖惩都作为状态场材料。
- soft bias: 每步行动来自经验包召回、行动反馈和后继偏置, 不是固定 if-else 脚本强迫正确。
- teacher-off: 当前题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在提交后进入状态池。
- parameterized action: bring_down_digit、estimate_quotient_digit、multiply、subtract、check_remainder、replace_candidate 都保留参数。
- revision audit: pre_submit_revision 表示提交前回读验算自修; post_feedback_revision 表示提交后奖惩触发重跑过程链。
- 无答案表: v15 保存竖式过程、反馈、修订和曲线, 不保存可按题目直接查最终结果的表。

## 后续小学数学规划
- Math-16: 一位数除数竖式除法随机保持曲线, 验证更长题流里是否越练越稳。
- Math-17: 多位数除以一位数的更长过程与中间零商位, 检验同一链条能否自然扩展。
- 后续: 两位数除数、验算式书写、小数除法、分数、单位换算和应用题阅读。

## Round 曲线

| Round | 题数 | 首次正确率 | 提交正确率 | 最终正确率 | 提交前自修 | 奖惩后修订 | 三位数题 | 平均竖式步数 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 0.4 | 0.8 | 1.0 | 4 | 2 | 6 | 2.6 |
| 2 | 10 | 0.4 | 0.8 | 1.0 | 4 | 2 | 6 | 2.6 |
| 3 | 10 | 0.4 | 0.8 | 1.0 | 4 | 2 | 6 | 2.6 |
| 4 | 10 | 0.4 | 0.8 | 1.0 | 4 | 2 | 6 | 2.6 |
| 5 | 10 | 0.4 | 0.8 | 1.0 | 4 | 2 | 6 | 2.6 |

## 典型随机题
### R1: 180 / 2
- 最终: `180 / 2 = 90`
- first / submit / final: `{'quotient': 89, 'remainder': 2}` / `{'quotient': 90, 'remainder': 0}` / `{'quotient': 90, 'remainder': 0}`
- 修订来源: `pre_submit_self_check`; slip: `stopped_one_group_early_remainder_equals_divisor`
- 竖式局部:
  - step 1: 带下 1, 当前数 1, 商位 None, 乘回 0, 余数 1
  - step 2: 带下 8, 当前数 18, 商位 9, 乘回 18, 余数 0
  - step 3: 带下 0, 当前数 0, 商位 0, 乘回 0, 余数 0
- tick trace:
  - tick 4600: perceive_vertical_division_prompt
  - tick 4601: recall_division_prebrick_chain
  - tick 4602: align_long_division_layout
  - tick 4603: action_feedback_enter_state_field
  - tick 4604: successor_bias_recall_next_vertical_division_action
  - tick 4605: bring_down_digit
  - tick 4606: estimate_quotient_digit
  - tick 4607: multiply_quotient_digit_by_divisor
  - tick 4608: subtract_partial_product
  - tick 4609: check_partial_remainder_boundary
  - tick 4610: action_feedback_enter_state_field
  - tick 4611: successor_bias_recall_next_vertical_division_action
  - tick 4612: bring_down_digit
  - tick 4613: estimate_quotient_digit
  - tick 4614: multiply_quotient_digit_by_divisor
  - tick 4615: subtract_partial_product
  - tick 4616: check_partial_remainder_boundary
  - tick 4617: action_feedback_enter_state_field
  - tick 4618: successor_bias_recall_next_vertical_division_action
  - tick 4619: bring_down_digit
  - tick 4620: estimate_quotient_digit
  - tick 4621: multiply_quotient_digit_by_divisor
  - tick 4622: subtract_partial_product
  - tick 4623: check_partial_remainder_boundary
  - tick 4624: action_feedback_enter_state_field
  - tick 4625: successor_bias_recall_next_vertical_division_action
  - tick 4626: write_vertical_division_candidate
  - tick 4627: action_feedback_enter_state_field
  - tick 4628: successor_bias_recall_next_vertical_division_action
  - tick 4629: reread_long_division_draft

### R1: 954 / 9
- 最终: `954 / 9 = 106`
- first / submit / final: `{'quotient': 106, 'remainder': 0}` / `{'quotient': 106, 'remainder': 0}` / `{'quotient': 106, 'remainder': 0}`
- 修订来源: `none`; slip: `none`
- 竖式局部:
  - step 1: 带下 9, 当前数 9, 商位 1, 乘回 9, 余数 0
  - step 2: 带下 5, 当前数 5, 商位 0, 乘回 0, 余数 5
  - step 3: 带下 4, 当前数 54, 商位 6, 乘回 54, 余数 0
- tick trace:
  - tick 4710: perceive_vertical_division_prompt
  - tick 4711: recall_division_prebrick_chain
  - tick 4712: align_long_division_layout
  - tick 4713: action_feedback_enter_state_field
  - tick 4714: successor_bias_recall_next_vertical_division_action
  - tick 4715: bring_down_digit
  - tick 4716: estimate_quotient_digit
  - tick 4717: multiply_quotient_digit_by_divisor
  - tick 4718: subtract_partial_product
  - tick 4719: check_partial_remainder_boundary
  - tick 4720: action_feedback_enter_state_field
  - tick 4721: successor_bias_recall_next_vertical_division_action
  - tick 4722: bring_down_digit
  - tick 4723: estimate_quotient_digit
  - tick 4724: multiply_quotient_digit_by_divisor
  - tick 4725: subtract_partial_product
  - tick 4726: check_partial_remainder_boundary
  - tick 4727: action_feedback_enter_state_field
  - tick 4728: successor_bias_recall_next_vertical_division_action
  - tick 4729: bring_down_digit
  - tick 4730: estimate_quotient_digit
  - tick 4731: multiply_quotient_digit_by_divisor
  - tick 4732: subtract_partial_product
  - tick 4733: check_partial_remainder_boundary
  - tick 4734: action_feedback_enter_state_field
  - tick 4735: successor_bias_recall_next_vertical_division_action
  - tick 4736: write_vertical_division_candidate
  - tick 4737: action_feedback_enter_state_field
  - tick 4738: successor_bias_recall_next_vertical_division_action
  - tick 4739: reread_long_division_draft

### R1: 29 / 2
- 最终: `29 / 2 = 14 r 1`
- first / submit / final: `{'quotient': 15, 'remainder': 0}` / `{'quotient': 15, 'remainder': 0}` / `{'quotient': 14, 'remainder': 1}`
- 修订来源: `post_feedback_punishment`; slip: `rounded_remainder_into_next_quotient_digit`
- 竖式局部:
  - step 1: 带下 2, 当前数 2, 商位 1, 乘回 2, 余数 0
  - step 2: 带下 9, 当前数 9, 商位 4, 乘回 8, 余数 1
- tick trace:
  - tick 4820: perceive_vertical_division_prompt
  - tick 4821: recall_division_prebrick_chain
  - tick 4822: align_long_division_layout
  - tick 4823: action_feedback_enter_state_field
  - tick 4824: successor_bias_recall_next_vertical_division_action
  - tick 4825: bring_down_digit
  - tick 4826: estimate_quotient_digit
  - tick 4827: multiply_quotient_digit_by_divisor
  - tick 4828: subtract_partial_product
  - tick 4829: check_partial_remainder_boundary
  - tick 4830: action_feedback_enter_state_field
  - tick 4831: successor_bias_recall_next_vertical_division_action
  - tick 4832: bring_down_digit
  - tick 4833: estimate_quotient_digit
  - tick 4834: multiply_quotient_digit_by_divisor
  - tick 4835: subtract_partial_product
  - tick 4836: check_partial_remainder_boundary
  - tick 4837: action_feedback_enter_state_field
  - tick 4838: successor_bias_recall_next_vertical_division_action
  - tick 4839: write_vertical_division_candidate
  - tick 4840: action_feedback_enter_state_field
  - tick 4841: successor_bias_recall_next_vertical_division_action
  - tick 4842: reread_long_division_draft
  - tick 4843: derive_long_division_cognitive_feelings
  - tick 4844: reverse_multiply_full_quotient_and_remainder
  - tick 4845: check_final_remainder_boundary
  - tick 4846: computation_pressure_overrides_self_repair
  - tick 4847: submit_vertical_division_answer
  - tick 4848: punishment_feedback
  - tick 4849: derive_post_feedback_long_division_feelings

### R1: 90 / 9
- 最终: `90 / 9 = 10`
- first / submit / final: `{'quotient': 10, 'remainder': 0}` / `{'quotient': 10, 'remainder': 0}` / `{'quotient': 10, 'remainder': 0}`
- 修订来源: `none`; slip: `none`
- 竖式局部:
  - step 1: 带下 9, 当前数 9, 商位 1, 乘回 9, 余数 0
  - step 2: 带下 0, 当前数 0, 商位 0, 乘回 0, 余数 0
- tick trace:
  - tick 4930: perceive_vertical_division_prompt
  - tick 4931: recall_division_prebrick_chain
  - tick 4932: align_long_division_layout
  - tick 4933: action_feedback_enter_state_field
  - tick 4934: successor_bias_recall_next_vertical_division_action
  - tick 4935: bring_down_digit
  - tick 4936: estimate_quotient_digit
  - tick 4937: multiply_quotient_digit_by_divisor
  - tick 4938: subtract_partial_product
  - tick 4939: check_partial_remainder_boundary
  - tick 4940: action_feedback_enter_state_field
  - tick 4941: successor_bias_recall_next_vertical_division_action
  - tick 4942: bring_down_digit
  - tick 4943: estimate_quotient_digit
  - tick 4944: multiply_quotient_digit_by_divisor
  - tick 4945: subtract_partial_product
  - tick 4946: check_partial_remainder_boundary
  - tick 4947: action_feedback_enter_state_field
  - tick 4948: successor_bias_recall_next_vertical_division_action
  - tick 4949: write_vertical_division_candidate
  - tick 4950: action_feedback_enter_state_field
  - tick 4951: successor_bias_recall_next_vertical_division_action
  - tick 4952: reread_long_division_draft
  - tick 4953: derive_long_division_cognitive_feelings
  - tick 4954: reverse_multiply_full_quotient_and_remainder
  - tick 4955: check_final_remainder_boundary
  - tick 4955: submit_vertical_division_answer
  - tick 4956: reward_feedback

### R1: 673 / 7
- 最终: `673 / 7 = 96 r 1`
- first / submit / final: `{'quotient': 97, 'remainder': 0}` / `{'quotient': 96, 'remainder': 1}` / `{'quotient': 96, 'remainder': 1}`
- 修订来源: `pre_submit_self_check`; slip: `rounded_remainder_into_next_quotient_digit`
- 竖式局部:
  - step 1: 带下 6, 当前数 6, 商位 None, 乘回 0, 余数 6
  - step 2: 带下 7, 当前数 67, 商位 9, 乘回 63, 余数 4
  - step 3: 带下 3, 当前数 43, 商位 6, 乘回 42, 余数 1
- tick trace:
  - tick 5040: perceive_vertical_division_prompt
  - tick 5041: recall_division_prebrick_chain
  - tick 5042: align_long_division_layout
  - tick 5043: action_feedback_enter_state_field
  - tick 5044: successor_bias_recall_next_vertical_division_action
  - tick 5045: bring_down_digit
  - tick 5046: estimate_quotient_digit
  - tick 5047: multiply_quotient_digit_by_divisor
  - tick 5048: subtract_partial_product
  - tick 5049: check_partial_remainder_boundary
  - tick 5050: action_feedback_enter_state_field
  - tick 5051: successor_bias_recall_next_vertical_division_action
  - tick 5052: bring_down_digit
  - tick 5053: estimate_quotient_digit
  - tick 5054: multiply_quotient_digit_by_divisor
  - tick 5055: subtract_partial_product
  - tick 5056: check_partial_remainder_boundary
  - tick 5057: action_feedback_enter_state_field
  - tick 5058: successor_bias_recall_next_vertical_division_action
  - tick 5059: bring_down_digit
  - tick 5060: estimate_quotient_digit
  - tick 5061: multiply_quotient_digit_by_divisor
  - tick 5062: subtract_partial_product
  - tick 5063: check_partial_remainder_boundary
  - tick 5064: action_feedback_enter_state_field
  - tick 5065: successor_bias_recall_next_vertical_division_action
  - tick 5066: write_vertical_division_candidate
  - tick 5067: action_feedback_enter_state_field
  - tick 5068: successor_bias_recall_next_vertical_division_action
  - tick 5069: reread_long_division_draft

### R1: 595 / 6
- 最终: `595 / 6 = 99 r 1`
- first / submit / final: `{'quotient': 100, 'remainder': 0}` / `{'quotient': 99, 'remainder': 1}` / `{'quotient': 99, 'remainder': 1}`
- 修订来源: `pre_submit_self_check`; slip: `rounded_remainder_into_next_quotient_digit`
- 竖式局部:
  - step 1: 带下 5, 当前数 5, 商位 None, 乘回 0, 余数 5
  - step 2: 带下 9, 当前数 59, 商位 9, 乘回 54, 余数 5
  - step 3: 带下 5, 当前数 55, 商位 9, 乘回 54, 余数 1
- tick trace:
  - tick 5150: perceive_vertical_division_prompt
  - tick 5151: recall_division_prebrick_chain
  - tick 5152: align_long_division_layout
  - tick 5153: action_feedback_enter_state_field
  - tick 5154: successor_bias_recall_next_vertical_division_action
  - tick 5155: bring_down_digit
  - tick 5156: estimate_quotient_digit
  - tick 5157: multiply_quotient_digit_by_divisor
  - tick 5158: subtract_partial_product
  - tick 5159: check_partial_remainder_boundary
  - tick 5160: action_feedback_enter_state_field
  - tick 5161: successor_bias_recall_next_vertical_division_action
  - tick 5162: bring_down_digit
  - tick 5163: estimate_quotient_digit
  - tick 5164: multiply_quotient_digit_by_divisor
  - tick 5165: subtract_partial_product
  - tick 5166: check_partial_remainder_boundary
  - tick 5167: action_feedback_enter_state_field
  - tick 5168: successor_bias_recall_next_vertical_division_action
  - tick 5169: bring_down_digit
  - tick 5170: estimate_quotient_digit
  - tick 5171: multiply_quotient_digit_by_divisor
  - tick 5172: subtract_partial_product
  - tick 5173: check_partial_remainder_boundary
  - tick 5174: action_feedback_enter_state_field
  - tick 5175: successor_bias_recall_next_vertical_division_action
  - tick 5176: write_vertical_division_candidate
  - tick 5177: action_feedback_enter_state_field
  - tick 5178: successor_bias_recall_next_vertical_division_action
  - tick 5179: reread_long_division_draft

### R1: 95 / 8
- 最终: `95 / 8 = 11 r 7`
- first / submit / final: `{'quotient': 12, 'remainder': 0}` / `{'quotient': 12, 'remainder': 0}` / `{'quotient': 11, 'remainder': 7}`
- 修订来源: `post_feedback_punishment`; slip: `rounded_remainder_into_next_quotient_digit`
- 竖式局部:
  - step 1: 带下 9, 当前数 9, 商位 1, 乘回 8, 余数 1
  - step 2: 带下 5, 当前数 15, 商位 1, 乘回 8, 余数 7
- tick trace:
  - tick 5260: perceive_vertical_division_prompt
  - tick 5261: recall_division_prebrick_chain
  - tick 5262: align_long_division_layout
  - tick 5263: action_feedback_enter_state_field
  - tick 5264: successor_bias_recall_next_vertical_division_action
  - tick 5265: bring_down_digit
  - tick 5266: estimate_quotient_digit
  - tick 5267: multiply_quotient_digit_by_divisor
  - tick 5268: subtract_partial_product
  - tick 5269: check_partial_remainder_boundary
  - tick 5270: action_feedback_enter_state_field
  - tick 5271: successor_bias_recall_next_vertical_division_action
  - tick 5272: bring_down_digit
  - tick 5273: estimate_quotient_digit
  - tick 5274: multiply_quotient_digit_by_divisor
  - tick 5275: subtract_partial_product
  - tick 5276: check_partial_remainder_boundary
  - tick 5277: action_feedback_enter_state_field
  - tick 5278: successor_bias_recall_next_vertical_division_action
  - tick 5279: write_vertical_division_candidate
  - tick 5280: action_feedback_enter_state_field
  - tick 5281: successor_bias_recall_next_vertical_division_action
  - tick 5282: reread_long_division_draft
  - tick 5283: derive_long_division_cognitive_feelings
  - tick 5284: reverse_multiply_full_quotient_and_remainder
  - tick 5285: check_final_remainder_boundary
  - tick 5286: computation_pressure_overrides_self_repair
  - tick 5287: submit_vertical_division_answer
  - tick 5288: punishment_feedback
  - tick 5289: derive_post_feedback_long_division_feelings

### R1: 746 / 8
- 最终: `746 / 8 = 93 r 2`
- first / submit / final: `{'quotient': 94, 'remainder': 0}` / `{'quotient': 93, 'remainder': 2}` / `{'quotient': 93, 'remainder': 2}`
- 修订来源: `pre_submit_self_check`; slip: `rounded_remainder_into_next_quotient_digit`
- 竖式局部:
  - step 1: 带下 7, 当前数 7, 商位 None, 乘回 0, 余数 7
  - step 2: 带下 4, 当前数 74, 商位 9, 乘回 72, 余数 2
  - step 3: 带下 6, 当前数 26, 商位 3, 乘回 24, 余数 2
- tick trace:
  - tick 5370: perceive_vertical_division_prompt
  - tick 5371: recall_division_prebrick_chain
  - tick 5372: align_long_division_layout
  - tick 5373: action_feedback_enter_state_field
  - tick 5374: successor_bias_recall_next_vertical_division_action
  - tick 5375: bring_down_digit
  - tick 5376: estimate_quotient_digit
  - tick 5377: multiply_quotient_digit_by_divisor
  - tick 5378: subtract_partial_product
  - tick 5379: check_partial_remainder_boundary
  - tick 5380: action_feedback_enter_state_field
  - tick 5381: successor_bias_recall_next_vertical_division_action
  - tick 5382: bring_down_digit
  - tick 5383: estimate_quotient_digit
  - tick 5384: multiply_quotient_digit_by_divisor
  - tick 5385: subtract_partial_product
  - tick 5386: check_partial_remainder_boundary
  - tick 5387: action_feedback_enter_state_field
  - tick 5388: successor_bias_recall_next_vertical_division_action
  - tick 5389: bring_down_digit
  - tick 5390: estimate_quotient_digit
  - tick 5391: multiply_quotient_digit_by_divisor
  - tick 5392: subtract_partial_product
  - tick 5393: check_partial_remainder_boundary
  - tick 5394: action_feedback_enter_state_field
  - tick 5395: successor_bias_recall_next_vertical_division_action
  - tick 5396: write_vertical_division_candidate
  - tick 5397: action_feedback_enter_state_field
  - tick 5398: successor_bias_recall_next_vertical_division_action
  - tick 5399: reread_long_division_draft

### R1: 77 / 7
- 最终: `77 / 7 = 11`
- first / submit / final: `{'quotient': 11, 'remainder': 0}` / `{'quotient': 11, 'remainder': 0}` / `{'quotient': 11, 'remainder': 0}`
- 修订来源: `none`; slip: `none`
- 竖式局部:
  - step 1: 带下 7, 当前数 7, 商位 1, 乘回 7, 余数 0
  - step 2: 带下 7, 当前数 7, 商位 1, 乘回 7, 余数 0
- tick trace:
  - tick 5480: perceive_vertical_division_prompt
  - tick 5481: recall_division_prebrick_chain
  - tick 5482: align_long_division_layout
  - tick 5483: action_feedback_enter_state_field
  - tick 5484: successor_bias_recall_next_vertical_division_action
  - tick 5485: bring_down_digit
  - tick 5486: estimate_quotient_digit
  - tick 5487: multiply_quotient_digit_by_divisor
  - tick 5488: subtract_partial_product
  - tick 5489: check_partial_remainder_boundary
  - tick 5490: action_feedback_enter_state_field
  - tick 5491: successor_bias_recall_next_vertical_division_action
  - tick 5492: bring_down_digit
  - tick 5493: estimate_quotient_digit
  - tick 5494: multiply_quotient_digit_by_divisor
  - tick 5495: subtract_partial_product
  - tick 5496: check_partial_remainder_boundary
  - tick 5497: action_feedback_enter_state_field
  - tick 5498: successor_bias_recall_next_vertical_division_action
  - tick 5499: write_vertical_division_candidate
  - tick 5500: action_feedback_enter_state_field
  - tick 5501: successor_bias_recall_next_vertical_division_action
  - tick 5502: reread_long_division_draft
  - tick 5503: derive_long_division_cognitive_feelings
  - tick 5504: reverse_multiply_full_quotient_and_remainder
  - tick 5505: check_final_remainder_boundary
  - tick 5505: submit_vertical_division_answer
  - tick 5506: reward_feedback

### R1: 590 / 7
- 最终: `590 / 7 = 84 r 2`
- first / submit / final: `{'quotient': 84, 'remainder': 2}` / `{'quotient': 84, 'remainder': 2}` / `{'quotient': 84, 'remainder': 2}`
- 修订来源: `none`; slip: `none`
- 竖式局部:
  - step 1: 带下 5, 当前数 5, 商位 None, 乘回 0, 余数 5
  - step 2: 带下 9, 当前数 59, 商位 8, 乘回 56, 余数 3
  - step 3: 带下 0, 当前数 30, 商位 4, 乘回 28, 余数 2
- tick trace:
  - tick 5590: perceive_vertical_division_prompt
  - tick 5591: recall_division_prebrick_chain
  - tick 5592: align_long_division_layout
  - tick 5593: action_feedback_enter_state_field
  - tick 5594: successor_bias_recall_next_vertical_division_action
  - tick 5595: bring_down_digit
  - tick 5596: estimate_quotient_digit
  - tick 5597: multiply_quotient_digit_by_divisor
  - tick 5598: subtract_partial_product
  - tick 5599: check_partial_remainder_boundary
  - tick 5600: action_feedback_enter_state_field
  - tick 5601: successor_bias_recall_next_vertical_division_action
  - tick 5602: bring_down_digit
  - tick 5603: estimate_quotient_digit
  - tick 5604: multiply_quotient_digit_by_divisor
  - tick 5605: subtract_partial_product
  - tick 5606: check_partial_remainder_boundary
  - tick 5607: action_feedback_enter_state_field
  - tick 5608: successor_bias_recall_next_vertical_division_action
  - tick 5609: bring_down_digit
  - tick 5610: estimate_quotient_digit
  - tick 5611: multiply_quotient_digit_by_divisor
  - tick 5612: subtract_partial_product
  - tick 5613: check_partial_remainder_boundary
  - tick 5614: action_feedback_enter_state_field
  - tick 5615: successor_bias_recall_next_vertical_division_action
  - tick 5616: write_vertical_division_candidate
  - tick 5617: action_feedback_enter_state_field
  - tick 5618: successor_bias_recall_next_vertical_division_action
  - tick 5619: reread_long_division_draft

### R2: 480 / 7
- 最终: `480 / 7 = 68 r 4`
- first / submit / final: `{'quotient': 68, 'remainder': 4}` / `{'quotient': 68, 'remainder': 4}` / `{'quotient': 68, 'remainder': 4}`
- 修订来源: `none`; slip: `none`
- 竖式局部:
  - step 1: 带下 4, 当前数 4, 商位 None, 乘回 0, 余数 4
  - step 2: 带下 8, 当前数 48, 商位 6, 乘回 42, 余数 6
  - step 3: 带下 0, 当前数 60, 商位 8, 乘回 56, 余数 4
- tick trace:
  - tick 5700: perceive_vertical_division_prompt
  - tick 5701: recall_division_prebrick_chain
  - tick 5702: align_long_division_layout
  - tick 5703: action_feedback_enter_state_field
  - tick 5704: successor_bias_recall_next_vertical_division_action
  - tick 5705: bring_down_digit
  - tick 5706: estimate_quotient_digit
  - tick 5707: multiply_quotient_digit_by_divisor
  - tick 5708: subtract_partial_product
  - tick 5709: check_partial_remainder_boundary
  - tick 5710: action_feedback_enter_state_field
  - tick 5711: successor_bias_recall_next_vertical_division_action
  - tick 5712: bring_down_digit
  - tick 5713: estimate_quotient_digit
  - tick 5714: multiply_quotient_digit_by_divisor
  - tick 5715: subtract_partial_product
  - tick 5716: check_partial_remainder_boundary
  - tick 5717: action_feedback_enter_state_field
  - tick 5718: successor_bias_recall_next_vertical_division_action
  - tick 5719: bring_down_digit
  - tick 5720: estimate_quotient_digit
  - tick 5721: multiply_quotient_digit_by_divisor
  - tick 5722: subtract_partial_product
  - tick 5723: check_partial_remainder_boundary
  - tick 5724: action_feedback_enter_state_field
  - tick 5725: successor_bias_recall_next_vertical_division_action
  - tick 5726: write_vertical_division_candidate
  - tick 5727: action_feedback_enter_state_field
  - tick 5728: successor_bias_recall_next_vertical_division_action
  - tick 5729: reread_long_division_draft

### R2: 55 / 3
- 最终: `55 / 3 = 18 r 1`
- first / submit / final: `{'quotient': 18, 'remainder': 1}` / `{'quotient': 18, 'remainder': 1}` / `{'quotient': 18, 'remainder': 1}`
- 修订来源: `none`; slip: `none`
- 竖式局部:
  - step 1: 带下 5, 当前数 5, 商位 1, 乘回 3, 余数 2
  - step 2: 带下 5, 当前数 25, 商位 8, 乘回 24, 余数 1
- tick trace:
  - tick 5810: perceive_vertical_division_prompt
  - tick 5811: recall_division_prebrick_chain
  - tick 5812: align_long_division_layout
  - tick 5813: action_feedback_enter_state_field
  - tick 5814: successor_bias_recall_next_vertical_division_action
  - tick 5815: bring_down_digit
  - tick 5816: estimate_quotient_digit
  - tick 5817: multiply_quotient_digit_by_divisor
  - tick 5818: subtract_partial_product
  - tick 5819: check_partial_remainder_boundary
  - tick 5820: action_feedback_enter_state_field
  - tick 5821: successor_bias_recall_next_vertical_division_action
  - tick 5822: bring_down_digit
  - tick 5823: estimate_quotient_digit
  - tick 5824: multiply_quotient_digit_by_divisor
  - tick 5825: subtract_partial_product
  - tick 5826: check_partial_remainder_boundary
  - tick 5827: action_feedback_enter_state_field
  - tick 5828: successor_bias_recall_next_vertical_division_action
  - tick 5829: write_vertical_division_candidate
  - tick 5830: action_feedback_enter_state_field
  - tick 5831: successor_bias_recall_next_vertical_division_action
  - tick 5832: reread_long_division_draft
  - tick 5833: derive_long_division_cognitive_feelings
  - tick 5834: reverse_multiply_full_quotient_and_remainder
  - tick 5835: check_final_remainder_boundary
  - tick 5835: submit_vertical_division_answer
  - tick 5836: reward_feedback

### R2: 458 / 4
- 最终: `458 / 4 = 114 r 2`
- first / submit / final: `{'quotient': 114, 'remainder': 2}` / `{'quotient': 114, 'remainder': 2}` / `{'quotient': 114, 'remainder': 2}`
- 修订来源: `none`; slip: `none`
- 竖式局部:
  - step 1: 带下 4, 当前数 4, 商位 1, 乘回 4, 余数 0
  - step 2: 带下 5, 当前数 5, 商位 1, 乘回 4, 余数 1
  - step 3: 带下 8, 当前数 18, 商位 4, 乘回 16, 余数 2
- tick trace:
  - tick 5920: perceive_vertical_division_prompt
  - tick 5921: recall_division_prebrick_chain
  - tick 5922: align_long_division_layout
  - tick 5923: action_feedback_enter_state_field
  - tick 5924: successor_bias_recall_next_vertical_division_action
  - tick 5925: bring_down_digit
  - tick 5926: estimate_quotient_digit
  - tick 5927: multiply_quotient_digit_by_divisor
  - tick 5928: subtract_partial_product
  - tick 5929: check_partial_remainder_boundary
  - tick 5930: action_feedback_enter_state_field
  - tick 5931: successor_bias_recall_next_vertical_division_action
  - tick 5932: bring_down_digit
  - tick 5933: estimate_quotient_digit
  - tick 5934: multiply_quotient_digit_by_divisor
  - tick 5935: subtract_partial_product
  - tick 5936: check_partial_remainder_boundary
  - tick 5937: action_feedback_enter_state_field
  - tick 5938: successor_bias_recall_next_vertical_division_action
  - tick 5939: bring_down_digit
  - tick 5940: estimate_quotient_digit
  - tick 5941: multiply_quotient_digit_by_divisor
  - tick 5942: subtract_partial_product
  - tick 5943: check_partial_remainder_boundary
  - tick 5944: action_feedback_enter_state_field
  - tick 5945: successor_bias_recall_next_vertical_division_action
  - tick 5946: write_vertical_division_candidate
  - tick 5947: action_feedback_enter_state_field
  - tick 5948: successor_bias_recall_next_vertical_division_action
  - tick 5949: reread_long_division_draft

### R2: 296 / 8
- 最终: `296 / 8 = 37`
- first / submit / final: `{'quotient': 36, 'remainder': 8}` / `{'quotient': 36, 'remainder': 8}` / `{'quotient': 37, 'remainder': 0}`
- 修订来源: `post_feedback_punishment`; slip: `stopped_one_group_early_remainder_equals_divisor`
- 竖式局部:
  - step 1: 带下 2, 当前数 2, 商位 None, 乘回 0, 余数 2
  - step 2: 带下 9, 当前数 29, 商位 3, 乘回 24, 余数 5
  - step 3: 带下 6, 当前数 56, 商位 7, 乘回 56, 余数 0
- tick trace:
  - tick 6030: perceive_vertical_division_prompt
  - tick 6031: recall_division_prebrick_chain
  - tick 6032: align_long_division_layout
  - tick 6033: action_feedback_enter_state_field
  - tick 6034: successor_bias_recall_next_vertical_division_action
  - tick 6035: bring_down_digit
  - tick 6036: estimate_quotient_digit
  - tick 6037: multiply_quotient_digit_by_divisor
  - tick 6038: subtract_partial_product
  - tick 6039: check_partial_remainder_boundary
  - tick 6040: action_feedback_enter_state_field
  - tick 6041: successor_bias_recall_next_vertical_division_action
  - tick 6042: bring_down_digit
  - tick 6043: estimate_quotient_digit
  - tick 6044: multiply_quotient_digit_by_divisor
  - tick 6045: subtract_partial_product
  - tick 6046: check_partial_remainder_boundary
  - tick 6047: action_feedback_enter_state_field
  - tick 6048: successor_bias_recall_next_vertical_division_action
  - tick 6049: bring_down_digit
  - tick 6050: estimate_quotient_digit
  - tick 6051: multiply_quotient_digit_by_divisor
  - tick 6052: subtract_partial_product
  - tick 6053: check_partial_remainder_boundary
  - tick 6054: action_feedback_enter_state_field
  - tick 6055: successor_bias_recall_next_vertical_division_action
  - tick 6056: write_vertical_division_candidate
  - tick 6057: action_feedback_enter_state_field
  - tick 6058: successor_bias_recall_next_vertical_division_action
  - tick 6059: reread_long_division_draft

### R2: 637 / 9
- 最终: `637 / 9 = 70 r 7`
- first / submit / final: `{'quotient': 71, 'remainder': 0}` / `{'quotient': 70, 'remainder': 7}` / `{'quotient': 70, 'remainder': 7}`
- 修订来源: `pre_submit_self_check`; slip: `rounded_remainder_into_next_quotient_digit`
- 竖式局部:
  - step 1: 带下 6, 当前数 6, 商位 None, 乘回 0, 余数 6
  - step 2: 带下 3, 当前数 63, 商位 7, 乘回 63, 余数 0
  - step 3: 带下 7, 当前数 7, 商位 0, 乘回 0, 余数 7
- tick trace:
  - tick 6140: perceive_vertical_division_prompt
  - tick 6141: recall_division_prebrick_chain
  - tick 6142: align_long_division_layout
  - tick 6143: action_feedback_enter_state_field
  - tick 6144: successor_bias_recall_next_vertical_division_action
  - tick 6145: bring_down_digit
  - tick 6146: estimate_quotient_digit
  - tick 6147: multiply_quotient_digit_by_divisor
  - tick 6148: subtract_partial_product
  - tick 6149: check_partial_remainder_boundary
  - tick 6150: action_feedback_enter_state_field
  - tick 6151: successor_bias_recall_next_vertical_division_action
  - tick 6152: bring_down_digit
  - tick 6153: estimate_quotient_digit
  - tick 6154: multiply_quotient_digit_by_divisor
  - tick 6155: subtract_partial_product
  - tick 6156: check_partial_remainder_boundary
  - tick 6157: action_feedback_enter_state_field
  - tick 6158: successor_bias_recall_next_vertical_division_action
  - tick 6159: bring_down_digit
  - tick 6160: estimate_quotient_digit
  - tick 6161: multiply_quotient_digit_by_divisor
  - tick 6162: subtract_partial_product
  - tick 6163: check_partial_remainder_boundary
  - tick 6164: action_feedback_enter_state_field
  - tick 6165: successor_bias_recall_next_vertical_division_action
  - tick 6166: write_vertical_division_candidate
  - tick 6167: action_feedback_enter_state_field
  - tick 6168: successor_bias_recall_next_vertical_division_action
  - tick 6169: reread_long_division_draft

### R2: 76 / 4
- 最终: `76 / 4 = 19`
- first / submit / final: `{'quotient': 19, 'remainder': 0}` / `{'quotient': 19, 'remainder': 0}` / `{'quotient': 19, 'remainder': 0}`
- 修订来源: `none`; slip: `none`
- 竖式局部:
  - step 1: 带下 7, 当前数 7, 商位 1, 乘回 4, 余数 3
  - step 2: 带下 6, 当前数 36, 商位 9, 乘回 36, 余数 0
- tick trace:
  - tick 6250: perceive_vertical_division_prompt
  - tick 6251: recall_division_prebrick_chain
  - tick 6252: align_long_division_layout
  - tick 6253: action_feedback_enter_state_field
  - tick 6254: successor_bias_recall_next_vertical_division_action
  - tick 6255: bring_down_digit
  - tick 6256: estimate_quotient_digit
  - tick 6257: multiply_quotient_digit_by_divisor
  - tick 6258: subtract_partial_product
  - tick 6259: check_partial_remainder_boundary
  - tick 6260: action_feedback_enter_state_field
  - tick 6261: successor_bias_recall_next_vertical_division_action
  - tick 6262: bring_down_digit
  - tick 6263: estimate_quotient_digit
  - tick 6264: multiply_quotient_digit_by_divisor
  - tick 6265: subtract_partial_product
  - tick 6266: check_partial_remainder_boundary
  - tick 6267: action_feedback_enter_state_field
  - tick 6268: successor_bias_recall_next_vertical_division_action
  - tick 6269: write_vertical_division_candidate
  - tick 6270: action_feedback_enter_state_field
  - tick 6271: successor_bias_recall_next_vertical_division_action
  - tick 6272: reread_long_division_draft
  - tick 6273: derive_long_division_cognitive_feelings
  - tick 6274: reverse_multiply_full_quotient_and_remainder
  - tick 6275: check_final_remainder_boundary
  - tick 6275: submit_vertical_division_answer
  - tick 6276: reward_feedback

## 累计摘要

```json
{
  "practice_count": 50,
  "first_correct_count": 20,
  "first_correct_rate": 0.4,
  "submitted_correct_count": 40,
  "submitted_correct_rate": 0.8,
  "final_correct_count": 50,
  "final_correct_rate": 1.0,
  "vertical_step_event_count": 130,
  "quotient_digit_event_count": 130,
  "partial_product_event_count": 130,
  "partial_subtraction_event_count": 130,
  "reverse_check_event_count": 100,
  "remainder_boundary_event_count": 100,
  "pre_submit_revision_count": 20,
  "post_feedback_revision_count": 10,
  "feedback_count": 60,
  "reward_count": 50,
  "punishment_count": 10,
  "process_stability_event_count": 50,
  "retention_round_summary_count": 5,
  "inherited_event_count": 445,
  "new_event_count": 915,
  "cumulative_event_count": 1360
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `landing_report_cold_save_exists`
- [x] `loaded_math14_package`
- [x] `source_is_math14_v14`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `case_count`
- [x] `two_and_three_digit_cases_present`
- [x] `exact_and_remainder_cases_present`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `pre_submit_revision_recorded`
- [x] `post_feedback_revision_recorded`
- [x] `vertical_rows_recorded`
- [x] `quotient_product_subtraction_recorded`
- [x] `reverse_and_remainder_checks_recorded`
- [x] `reward_and_punishment_recorded`
- [x] `all_cases_have_required_trace`
- [x] `pre_submit_revisions_have_self_check_trace`
- [x] `post_feedback_revisions_have_punishment_trace`
- [x] `second_half_first_correct_not_worse`
- [x] `uses_cognitive_feeling_factory`
- [x] `package_has_no_forbidden_terms`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-16: Math-15 若通过, 下一步就该像 Math-8/11/13 那样拉长随机保持曲线, 看一位数竖式除法能否在 teacher-off 练习中继续稳定。
