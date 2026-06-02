# APV2.1 Math-5 两位数加减竖式与组合行动链

Math-5 验证 APV2.1 可以把两位数加减竖式表达为列对齐、焦点移动、进位/借位、草稿回读、行动反馈链和奖惩修订的累计经验。

## 结论

- 总体验收: PASS
- 练习题: 12
- 加法/减法: 6/6
- 进位/借位: 3/3
- 最终正确: 12/12
- 修订次数: 6
- reward_count/punishment_count: 12/6
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math5_vertical_two_digit_add_sub\math5_skill_experience_package_v5.json`
- 累计策略: `cumulative_skill_experience_vertical_column_action_chain_only`
- 边界: 本轮不是任意位数数学, 只是两位数竖式行动链。

## 小白解释

这一步像孩子开始正式写两位数竖式: 先把个位和个位对齐, 十位和十位对齐, 从个位开始算, 有进位/借位就把痕迹带到十位, 最后回读自己写的草稿。

经验包保存的是动作过程、行动反馈、进位/借位痕迹和奖惩修订, 不是保存每道题的答案。

组合行动不是硬脚本。它先表现为行动反馈连续触发下一步行动的隐式习惯, 再可被抽取成可审计的 action_chain 软经验。

## 哲学护栏
- 通用为主: 竖式是列对齐、焦点移动、计数、进位、借位、草稿回读的过程链, 不是题库答案规则。
- all-SA: 布局、列、行动、行动反馈、carry/borrow、认知感受、奖惩都可以进入状态场。
- soft bias: action_chain 是由成功反馈链抽取的软后继偏置, 不是硬调度器。
- teacher-off: 练习题阶段零 state_items、零 action_biases、零 feedback; 反馈只在行动后出现。
- parameterized action: align/draw/focus/count/carry/borrow/write/reread/replace/compose 全部保留参数。
- persistence boundary: v5 累计包保存过程与后果, 不保存题库答案。

## 典型题目
### 23 + 14
```text
  23
+ 14
----
  37
```
- kind: `vertical_add_two_digit`; first: `37`; final: `37`; corrected: `False`
- carry: `False`; borrow: `False`; slip: `none`
- tick trace:
  - tick 900: perceive_vertical_arithmetic_prompt
  - tick 901: recall_vertical_process_schema
  - tick 902: derive_cognitive_feelings
  - tick 903: align_columns
  - tick 904: action_feedback_enter_state_field
  - tick 905: successor_bias_recall_next_action
  - tick 906: draw_horizontal_line
  - tick 907: action_feedback_enter_state_field
  - tick 908: successor_bias_recall_next_action
  - tick 909: move_math_focus
  - tick 910: action_feedback_enter_state_field
  - tick 911: successor_bias_recall_next_action
  - tick 912: recompute_ones_column
  - tick 913: execute_parameterized_count_step
  - tick 914: execute_parameterized_count_step
  - tick 915: execute_parameterized_count_step
  - tick 916: execute_parameterized_count_step
  - tick 917: write_column_digit
  - tick 918: action_feedback_enter_state_field
  - tick 919: successor_bias_recall_next_action
  - tick 920: move_math_focus
  - tick 921: action_feedback_enter_state_field
  - tick 922: successor_bias_recall_next_action
  - tick 923: recompute_tens_column

### 42 + 35
```text
  42
+ 35
----
  77
```
- kind: `vertical_add_two_digit`; first: `87`; final: `77`; corrected: `True`
- carry: `False`; borrow: `False`; slip: `tens_digit_slip`
- tick trace:
  - tick 970: perceive_vertical_arithmetic_prompt
  - tick 971: recall_vertical_process_schema
  - tick 972: derive_cognitive_feelings
  - tick 973: align_columns
  - tick 974: action_feedback_enter_state_field
  - tick 975: successor_bias_recall_next_action
  - tick 976: draw_horizontal_line
  - tick 977: action_feedback_enter_state_field
  - tick 978: successor_bias_recall_next_action
  - tick 979: move_math_focus
  - tick 980: action_feedback_enter_state_field
  - tick 981: successor_bias_recall_next_action
  - tick 982: recompute_ones_column
  - tick 983: execute_parameterized_count_step
  - tick 984: execute_parameterized_count_step
  - tick 985: execute_parameterized_count_step
  - tick 986: execute_parameterized_count_step
  - tick 987: execute_parameterized_count_step
  - tick 988: write_column_digit
  - tick 989: action_feedback_enter_state_field
  - tick 990: successor_bias_recall_next_action
  - tick 991: move_math_focus
  - tick 992: action_feedback_enter_state_field
  - tick 993: successor_bias_recall_next_action

### 31 + 26
```text
  31
+ 26
----
  57
```
- kind: `vertical_add_two_digit`; first: `57`; final: `57`; corrected: `False`
- carry: `False`; borrow: `False`; slip: `none`
- tick trace:
  - tick 1040: perceive_vertical_arithmetic_prompt
  - tick 1041: recall_vertical_process_schema
  - tick 1042: derive_cognitive_feelings
  - tick 1043: align_columns
  - tick 1044: action_feedback_enter_state_field
  - tick 1045: successor_bias_recall_next_action
  - tick 1046: draw_horizontal_line
  - tick 1047: action_feedback_enter_state_field
  - tick 1048: successor_bias_recall_next_action
  - tick 1049: move_math_focus
  - tick 1050: action_feedback_enter_state_field
  - tick 1051: successor_bias_recall_next_action
  - tick 1052: recompute_ones_column
  - tick 1053: execute_parameterized_count_step
  - tick 1054: execute_parameterized_count_step
  - tick 1055: execute_parameterized_count_step
  - tick 1056: execute_parameterized_count_step
  - tick 1057: execute_parameterized_count_step
  - tick 1058: execute_parameterized_count_step
  - tick 1059: write_column_digit
  - tick 1060: action_feedback_enter_state_field
  - tick 1061: successor_bias_recall_next_action
  - tick 1062: move_math_focus
  - tick 1063: action_feedback_enter_state_field

### 28 + 17
```text
  28
+ 17
----
  45
```
- kind: `vertical_add_two_digit`; first: `35`; final: `45`; corrected: `True`
- carry: `True`; borrow: `False`; slip: `missing_carry_to_tens`
- tick trace:
  - tick 1110: perceive_vertical_arithmetic_prompt
  - tick 1111: recall_vertical_process_schema
  - tick 1112: derive_cognitive_feelings
  - tick 1113: align_columns
  - tick 1114: action_feedback_enter_state_field
  - tick 1115: successor_bias_recall_next_action
  - tick 1116: draw_horizontal_line
  - tick 1117: action_feedback_enter_state_field
  - tick 1118: successor_bias_recall_next_action
  - tick 1119: move_math_focus
  - tick 1120: action_feedback_enter_state_field
  - tick 1121: successor_bias_recall_next_action
  - tick 1122: recompute_ones_column
  - tick 1123: execute_parameterized_count_step
  - tick 1124: carry_one
  - tick 1125: execute_parameterized_count_step
  - tick 1126: execute_parameterized_count_step
  - tick 1127: execute_parameterized_count_step
  - tick 1128: execute_parameterized_count_step
  - tick 1129: execute_parameterized_count_step
  - tick 1130: execute_parameterized_count_step
  - tick 1131: write_carry_marker
  - tick 1132: action_feedback_enter_state_field
  - tick 1133: successor_bias_recall_next_action

### 46 + 38
```text
  46
+ 38
----
  84
```
- kind: `vertical_add_two_digit`; first: `84`; final: `84`; corrected: `False`
- carry: `True`; borrow: `False`; slip: `none`
- tick trace:
  - tick 1180: perceive_vertical_arithmetic_prompt
  - tick 1181: recall_vertical_process_schema
  - tick 1182: derive_cognitive_feelings
  - tick 1183: align_columns
  - tick 1184: action_feedback_enter_state_field
  - tick 1185: successor_bias_recall_next_action
  - tick 1186: draw_horizontal_line
  - tick 1187: action_feedback_enter_state_field
  - tick 1188: successor_bias_recall_next_action
  - tick 1189: move_math_focus
  - tick 1190: action_feedback_enter_state_field
  - tick 1191: successor_bias_recall_next_action
  - tick 1192: recompute_ones_column
  - tick 1193: execute_parameterized_count_step
  - tick 1194: execute_parameterized_count_step
  - tick 1195: execute_parameterized_count_step
  - tick 1196: carry_one
  - tick 1197: execute_parameterized_count_step
  - tick 1198: execute_parameterized_count_step
  - tick 1199: execute_parameterized_count_step
  - tick 1200: execute_parameterized_count_step
  - tick 1201: execute_parameterized_count_step
  - tick 1202: write_carry_marker
  - tick 1203: action_feedback_enter_state_field

### 59 + 24
```text
  59
+ 24
----
  83
```
- kind: `vertical_add_two_digit`; first: `82`; final: `83`; corrected: `True`
- carry: `True`; borrow: `False`; slip: `ones_digit_slip`
- tick trace:
  - tick 1250: perceive_vertical_arithmetic_prompt
  - tick 1251: recall_vertical_process_schema
  - tick 1252: derive_cognitive_feelings
  - tick 1253: align_columns
  - tick 1254: action_feedback_enter_state_field
  - tick 1255: successor_bias_recall_next_action
  - tick 1256: draw_horizontal_line
  - tick 1257: action_feedback_enter_state_field
  - tick 1258: successor_bias_recall_next_action
  - tick 1259: move_math_focus
  - tick 1260: action_feedback_enter_state_field
  - tick 1261: successor_bias_recall_next_action
  - tick 1262: recompute_ones_column
  - tick 1263: carry_one
  - tick 1264: execute_parameterized_count_step
  - tick 1265: execute_parameterized_count_step
  - tick 1266: execute_parameterized_count_step
  - tick 1267: execute_parameterized_count_step
  - tick 1268: write_carry_marker
  - tick 1269: action_feedback_enter_state_field
  - tick 1270: successor_bias_recall_next_action
  - tick 1271: write_column_digit
  - tick 1272: action_feedback_enter_state_field
  - tick 1273: successor_bias_recall_next_action

### 57 - 23
```text
  57
- 23
----
  34
```
- kind: `vertical_subtract_two_digit`; first: `34`; final: `34`; corrected: `False`
- carry: `False`; borrow: `False`; slip: `none`
- tick trace:
  - tick 1320: perceive_vertical_arithmetic_prompt
  - tick 1321: recall_vertical_process_schema
  - tick 1322: derive_cognitive_feelings
  - tick 1323: align_columns
  - tick 1324: action_feedback_enter_state_field
  - tick 1325: successor_bias_recall_next_action
  - tick 1326: draw_horizontal_line
  - tick 1327: action_feedback_enter_state_field
  - tick 1328: successor_bias_recall_next_action
  - tick 1329: move_math_focus
  - tick 1330: action_feedback_enter_state_field
  - tick 1331: successor_bias_recall_next_action
  - tick 1332: recompute_ones_column
  - tick 1333: execute_parameterized_count_step
  - tick 1334: execute_parameterized_count_step
  - tick 1335: execute_parameterized_count_step
  - tick 1336: write_column_digit
  - tick 1337: action_feedback_enter_state_field
  - tick 1338: successor_bias_recall_next_action
  - tick 1339: move_math_focus
  - tick 1340: action_feedback_enter_state_field
  - tick 1341: successor_bias_recall_next_action
  - tick 1342: recompute_tens_column
  - tick 1343: execute_parameterized_count_step

### 86 - 42
```text
  86
- 42
----
  44
```
- kind: `vertical_subtract_two_digit`; first: `54`; final: `44`; corrected: `True`
- carry: `False`; borrow: `False`; slip: `tens_digit_slip`
- tick trace:
  - tick 1390: perceive_vertical_arithmetic_prompt
  - tick 1391: recall_vertical_process_schema
  - tick 1392: derive_cognitive_feelings
  - tick 1393: align_columns
  - tick 1394: action_feedback_enter_state_field
  - tick 1395: successor_bias_recall_next_action
  - tick 1396: draw_horizontal_line
  - tick 1397: action_feedback_enter_state_field
  - tick 1398: successor_bias_recall_next_action
  - tick 1399: move_math_focus
  - tick 1400: action_feedback_enter_state_field
  - tick 1401: successor_bias_recall_next_action
  - tick 1402: recompute_ones_column
  - tick 1403: execute_parameterized_count_step
  - tick 1404: execute_parameterized_count_step
  - tick 1405: write_column_digit
  - tick 1406: action_feedback_enter_state_field
  - tick 1407: successor_bias_recall_next_action
  - tick 1408: move_math_focus
  - tick 1409: action_feedback_enter_state_field
  - tick 1410: successor_bias_recall_next_action
  - tick 1411: recompute_tens_column
  - tick 1412: execute_parameterized_count_step
  - tick 1413: execute_parameterized_count_step

### 74 - 21
```text
  74
- 21
----
  53
```
- kind: `vertical_subtract_two_digit`; first: `53`; final: `53`; corrected: `False`
- carry: `False`; borrow: `False`; slip: `none`
- tick trace:
  - tick 1460: perceive_vertical_arithmetic_prompt
  - tick 1461: recall_vertical_process_schema
  - tick 1462: derive_cognitive_feelings
  - tick 1463: align_columns
  - tick 1464: action_feedback_enter_state_field
  - tick 1465: successor_bias_recall_next_action
  - tick 1466: draw_horizontal_line
  - tick 1467: action_feedback_enter_state_field
  - tick 1468: successor_bias_recall_next_action
  - tick 1469: move_math_focus
  - tick 1470: action_feedback_enter_state_field
  - tick 1471: successor_bias_recall_next_action
  - tick 1472: recompute_ones_column
  - tick 1473: execute_parameterized_count_step
  - tick 1474: write_column_digit
  - tick 1475: action_feedback_enter_state_field
  - tick 1476: successor_bias_recall_next_action
  - tick 1477: move_math_focus
  - tick 1478: action_feedback_enter_state_field
  - tick 1479: successor_bias_recall_next_action
  - tick 1480: recompute_tens_column
  - tick 1481: execute_parameterized_count_step
  - tick 1482: execute_parameterized_count_step
  - tick 1483: write_column_digit

### 53 - 28
```text
  53
- 28
----
  25
```
- kind: `vertical_subtract_two_digit`; first: `35`; final: `25`; corrected: `True`
- carry: `False`; borrow: `True`; slip: `missing_borrow_to_tens`
- tick trace:
  - tick 1530: perceive_vertical_arithmetic_prompt
  - tick 1531: recall_vertical_process_schema
  - tick 1532: derive_cognitive_feelings
  - tick 1533: align_columns
  - tick 1534: action_feedback_enter_state_field
  - tick 1535: successor_bias_recall_next_action
  - tick 1536: draw_horizontal_line
  - tick 1537: action_feedback_enter_state_field
  - tick 1538: successor_bias_recall_next_action
  - tick 1539: move_math_focus
  - tick 1540: action_feedback_enter_state_field
  - tick 1541: successor_bias_recall_next_action
  - tick 1542: recompute_ones_column
  - tick 1543: borrow_one
  - tick 1544: execute_parameterized_count_step
  - tick 1545: execute_parameterized_count_step
  - tick 1546: execute_parameterized_count_step
  - tick 1547: execute_parameterized_count_step
  - tick 1548: execute_parameterized_count_step
  - tick 1549: execute_parameterized_count_step
  - tick 1550: execute_parameterized_count_step
  - tick 1551: execute_parameterized_count_step
  - tick 1552: write_borrow_regroup
  - tick 1553: action_feedback_enter_state_field

### 71 - 46
```text
  71
- 46
----
  25
```
- kind: `vertical_subtract_two_digit`; first: `25`; final: `25`; corrected: `False`
- carry: `False`; borrow: `True`; slip: `none`
- tick trace:
  - tick 1600: perceive_vertical_arithmetic_prompt
  - tick 1601: recall_vertical_process_schema
  - tick 1602: derive_cognitive_feelings
  - tick 1603: align_columns
  - tick 1604: action_feedback_enter_state_field
  - tick 1605: successor_bias_recall_next_action
  - tick 1606: draw_horizontal_line
  - tick 1607: action_feedback_enter_state_field
  - tick 1608: successor_bias_recall_next_action
  - tick 1609: move_math_focus
  - tick 1610: action_feedback_enter_state_field
  - tick 1611: successor_bias_recall_next_action
  - tick 1612: recompute_ones_column
  - tick 1613: borrow_one
  - tick 1614: execute_parameterized_count_step
  - tick 1615: execute_parameterized_count_step
  - tick 1616: execute_parameterized_count_step
  - tick 1617: execute_parameterized_count_step
  - tick 1618: execute_parameterized_count_step
  - tick 1619: execute_parameterized_count_step
  - tick 1620: write_borrow_regroup
  - tick 1621: action_feedback_enter_state_field
  - tick 1622: successor_bias_recall_next_action
  - tick 1623: write_column_digit

### 64 - 39
```text
  64
- 39
----
  25
```
- kind: `vertical_subtract_two_digit`; first: `24`; final: `25`; corrected: `True`
- carry: `False`; borrow: `True`; slip: `ones_digit_slip`
- tick trace:
  - tick 1670: perceive_vertical_arithmetic_prompt
  - tick 1671: recall_vertical_process_schema
  - tick 1672: derive_cognitive_feelings
  - tick 1673: align_columns
  - tick 1674: action_feedback_enter_state_field
  - tick 1675: successor_bias_recall_next_action
  - tick 1676: draw_horizontal_line
  - tick 1677: action_feedback_enter_state_field
  - tick 1678: successor_bias_recall_next_action
  - tick 1679: move_math_focus
  - tick 1680: action_feedback_enter_state_field
  - tick 1681: successor_bias_recall_next_action
  - tick 1682: recompute_ones_column
  - tick 1683: borrow_one
  - tick 1684: execute_parameterized_count_step
  - tick 1685: execute_parameterized_count_step
  - tick 1686: execute_parameterized_count_step
  - tick 1687: execute_parameterized_count_step
  - tick 1688: execute_parameterized_count_step
  - tick 1689: execute_parameterized_count_step
  - tick 1690: execute_parameterized_count_step
  - tick 1691: execute_parameterized_count_step
  - tick 1692: execute_parameterized_count_step
  - tick 1693: write_borrow_regroup

## 累计摘要

```json
{
  "practice_count": 12,
  "first_correct_count": 6,
  "first_correct_rate": 0.5,
  "final_correct_count": 12,
  "final_correct_rate": 1.0,
  "feedback_count": 18,
  "reward_count": 12,
  "punishment_count": 6,
  "revision_count": 6,
  "vertical_layout_event_count": 1,
  "column_alignment_event_count": 1,
  "math_focus_movement_event_count": 2,
  "action_chain_abstraction_event_count": 2,
  "inherited_event_count": 188,
  "new_event_count": 43,
  "cumulative_event_count": 231
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `loaded_math4_package`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `retains_zero_to_nine_digits`
- [x] `retains_carry_borrow_place_value`
- [x] `vertical_material_added`
- [x] `practice_case_count`
- [x] `carry_and_borrow_case_count`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `all_cases_have_vertical_trace`
- [x] `action_feedback_chain_visible`
- [x] `carry_cases_have_carry_one`
- [x] `borrow_cases_have_borrow_one`
- [x] `reward_and_punishment_recorded`
- [x] `revision_events_recorded`
- [x] `slip_cases_start_wrong_then_correct`
- [x] `wrong_cases_have_punishment`
- [x] `revised_cases_have_reward`
- [x] `revised_cases_have_reread_recompute_replace`
- [x] `uses_cognitive_feeling_factory`
- [x] `no_lookup_or_teacher_answer_terms_in_package`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-6 两位数竖式随机保持曲线: Math-5 若稳定通过, 下一步应做更长随机题, 验证经验包不是只适配固定样例。
