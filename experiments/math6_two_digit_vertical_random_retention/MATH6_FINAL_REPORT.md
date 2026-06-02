# APV2.1 Math-6 两位数竖式随机保持曲线与经验包复用

Math-6 验证 APV2.1 的两位数竖式行动链能在随机受控题流中复用, 并通过行动反馈、回读修订和奖惩形成保持曲线。

## 结论

- 总体验收: PASS
- seed: 62026
- round_count/practice_count: 4/48
- 加法/减法: 24/24
- 进位/借位: 12/12
- 最终正确: 48/48
- 修订次数: 12
- first-correct 前半/后半: 0.625 -> 0.875
- 第一轮/最后一轮 first-correct: 0.5833 -> 0.9167
- 第一轮/最后一轮 revision: 5 -> 1
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math6_two_digit_vertical_random_retention\math6_skill_experience_package_v6.json`
- 累计策略: `cumulative_skill_experience_vertical_random_retention_only`
- 边界: 本轮是两位数随机保持, 还不是任意位数或完整小学数学。

## 小白解释

这一步像孩子不是只做老师给过的例题, 而是连续遇到随机新题。它仍然按竖式一步一步写, 犯错后回头看自己写的草稿, 重算受影响的列, 再修正。

题目由固定随机种子生成, 经验包保存过程、反馈、修订和轮次曲线, 不保存题目到答案的表。

证明两位数竖式过程链已经有受控随机保持雏形: 后期 first-correct 提升, revision 减少, final-correct 保持。

## 哲学护栏
- 通用为主: 随机题测试 v5 竖式过程复用, 不是新增题库答案规则。
- all-SA: 随机题、布局、列、行动、行动反馈、carry/borrow、认知感受、奖惩都进入状态场材料。
- soft bias: process_stability 是累计反馈后的软稳定性, 不是强制脚本。
- teacher-off: 随机题 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后出现。
- parameterized action: align/draw/focus/count/carry/borrow/write/reread/replace/compose 全部保留参数。
- retention boundary: v6 保存随机保持过程、反馈、修订和 round 曲线, 不保存题目答案表。

## Round 曲线

| Round | 题数 | 首次正确率 | 最终正确率 | 修订数 | 稳定性 |
|---:|---:|---:|---:|---:|---:|
| 1 | 12 | 0.5833 | 1.0 | 5 | 0.42 |
| 2 | 12 | 0.6667 | 1.0 | 4 | 0.56 |
| 3 | 12 | 0.8333 | 1.0 | 2 | 0.7 |
| 4 | 12 | 0.9167 | 1.0 | 1 | 0.84 |

## 典型随机题
### R1: 54 - 10
```text
  54
- 10
----
  44
```
- category: `subtract_plain`; first: `44`; final: `44`; corrected: `False`
- stability/slip: `0.42` / `none`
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
  - tick 913: write_column_digit
  - tick 914: action_feedback_enter_state_field
  - tick 915: successor_bias_recall_next_action
  - tick 916: move_math_focus
  - tick 917: action_feedback_enter_state_field

### R1: 56 - 29
```text
  56
- 29
----
  27
```
- category: `subtract_borrow`; first: `37`; final: `27`; corrected: `True`
- stability/slip: `0.42` / `missing_borrow_to_tens`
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
  - tick 983: borrow_one
  - tick 984: execute_parameterized_count_step
  - tick 985: execute_parameterized_count_step
  - tick 986: execute_parameterized_count_step
  - tick 987: execute_parameterized_count_step

### R1: 50 - 30
```text
  50
- 30
----
  20
```
- category: `subtract_plain`; first: `20`; final: `20`; corrected: `False`
- stability/slip: `0.42` / `none`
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
  - tick 1053: write_column_digit
  - tick 1054: action_feedback_enter_state_field
  - tick 1055: successor_bias_recall_next_action
  - tick 1056: move_math_focus
  - tick 1057: action_feedback_enter_state_field

### R1: 85 - 46
```text
  85
- 46
----
  39
```
- category: `subtract_borrow`; first: `49`; final: `39`; corrected: `True`
- stability/slip: `0.42` / `missing_borrow_to_tens`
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
  - tick 1123: borrow_one
  - tick 1124: execute_parameterized_count_step
  - tick 1125: execute_parameterized_count_step
  - tick 1126: execute_parameterized_count_step
  - tick 1127: execute_parameterized_count_step

### R1: 53 + 15
```text
  53
+ 15
----
  68
```
- category: `add_plain`; first: `68`; final: `68`; corrected: `False`
- stability/slip: `0.42` / `none`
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
  - tick 1196: execute_parameterized_count_step
  - tick 1197: execute_parameterized_count_step

### R1: 52 + 28
```text
  52
+ 28
----
  80
```
- category: `add_carry`; first: `80`; final: `80`; corrected: `False`
- stability/slip: `0.42` / `none`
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
  - tick 1263: execute_parameterized_count_step
  - tick 1264: execute_parameterized_count_step
  - tick 1265: execute_parameterized_count_step
  - tick 1266: execute_parameterized_count_step
  - tick 1267: execute_parameterized_count_step

### R1: 18 + 59
```text
  18
+ 59
----
  77
```
- category: `add_carry`; first: `67`; final: `77`; corrected: `True`
- stability/slip: `0.42` / `missing_carry_to_tens`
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
  - tick 1334: carry_one
  - tick 1335: execute_parameterized_count_step
  - tick 1336: execute_parameterized_count_step
  - tick 1337: execute_parameterized_count_step

### R1: 55 - 26
```text
  55
- 26
----
  29
```
- category: `subtract_borrow`; first: `39`; final: `29`; corrected: `True`
- stability/slip: `0.42` / `missing_borrow_to_tens`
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
  - tick 1403: borrow_one
  - tick 1404: execute_parameterized_count_step
  - tick 1405: execute_parameterized_count_step
  - tick 1406: execute_parameterized_count_step
  - tick 1407: execute_parameterized_count_step

### R1: 53 + 37
```text
  53
+ 37
----
  90
```
- category: `add_carry`; first: `80`; final: `90`; corrected: `True`
- stability/slip: `0.42` / `missing_carry_to_tens`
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
  - tick 1474: execute_parameterized_count_step
  - tick 1475: execute_parameterized_count_step
  - tick 1476: execute_parameterized_count_step
  - tick 1477: execute_parameterized_count_step

### R1: 58 + 20
```text
  58
+ 20
----
  78
```
- category: `add_plain`; first: `78`; final: `78`; corrected: `False`
- stability/slip: `0.42` / `none`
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
  - tick 1543: write_column_digit
  - tick 1544: action_feedback_enter_state_field
  - tick 1545: successor_bias_recall_next_action
  - tick 1546: move_math_focus
  - tick 1547: action_feedback_enter_state_field

### R1: 20 + 59
```text
  20
+ 59
----
  79
```
- category: `add_plain`; first: `79`; final: `79`; corrected: `False`
- stability/slip: `0.42` / `none`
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
  - tick 1613: execute_parameterized_count_step
  - tick 1614: execute_parameterized_count_step
  - tick 1615: execute_parameterized_count_step
  - tick 1616: execute_parameterized_count_step
  - tick 1617: execute_parameterized_count_step

### R1: 32 - 21
```text
  32
- 21
----
  11
```
- category: `subtract_plain`; first: `11`; final: `11`; corrected: `False`
- stability/slip: `0.42` / `none`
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
  - tick 1683: execute_parameterized_count_step
  - tick 1684: write_column_digit
  - tick 1685: action_feedback_enter_state_field
  - tick 1686: successor_bias_recall_next_action
  - tick 1687: move_math_focus

### R2: 68 - 21
```text
  68
- 21
----
  47
```
- category: `subtract_plain`; first: `47`; final: `47`; corrected: `False`
- stability/slip: `0.56` / `none`
- tick trace:
  - tick 1740: perceive_vertical_arithmetic_prompt
  - tick 1741: recall_vertical_process_schema
  - tick 1742: derive_cognitive_feelings
  - tick 1743: align_columns
  - tick 1744: action_feedback_enter_state_field
  - tick 1745: successor_bias_recall_next_action
  - tick 1746: draw_horizontal_line
  - tick 1747: action_feedback_enter_state_field
  - tick 1748: successor_bias_recall_next_action
  - tick 1749: move_math_focus
  - tick 1750: action_feedback_enter_state_field
  - tick 1751: successor_bias_recall_next_action
  - tick 1752: recompute_ones_column
  - tick 1753: execute_parameterized_count_step
  - tick 1754: write_column_digit
  - tick 1755: action_feedback_enter_state_field
  - tick 1756: successor_bias_recall_next_action
  - tick 1757: move_math_focus

### R2: 47 + 27
```text
  47
+ 27
----
  74
```
- category: `add_carry`; first: `84`; final: `74`; corrected: `True`
- stability/slip: `0.56` / `tens_digit_slip`
- tick trace:
  - tick 1810: perceive_vertical_arithmetic_prompt
  - tick 1811: recall_vertical_process_schema
  - tick 1812: derive_cognitive_feelings
  - tick 1813: align_columns
  - tick 1814: action_feedback_enter_state_field
  - tick 1815: successor_bias_recall_next_action
  - tick 1816: draw_horizontal_line
  - tick 1817: action_feedback_enter_state_field
  - tick 1818: successor_bias_recall_next_action
  - tick 1819: move_math_focus
  - tick 1820: action_feedback_enter_state_field
  - tick 1821: successor_bias_recall_next_action
  - tick 1822: recompute_ones_column
  - tick 1823: execute_parameterized_count_step
  - tick 1824: execute_parameterized_count_step
  - tick 1825: carry_one
  - tick 1826: execute_parameterized_count_step
  - tick 1827: execute_parameterized_count_step

### R2: 58 + 10
```text
  58
+ 10
----
  68
```
- category: `add_plain`; first: `68`; final: `68`; corrected: `False`
- stability/slip: `0.56` / `none`
- tick trace:
  - tick 1880: perceive_vertical_arithmetic_prompt
  - tick 1881: recall_vertical_process_schema
  - tick 1882: derive_cognitive_feelings
  - tick 1883: align_columns
  - tick 1884: action_feedback_enter_state_field
  - tick 1885: successor_bias_recall_next_action
  - tick 1886: draw_horizontal_line
  - tick 1887: action_feedback_enter_state_field
  - tick 1888: successor_bias_recall_next_action
  - tick 1889: move_math_focus
  - tick 1890: action_feedback_enter_state_field
  - tick 1891: successor_bias_recall_next_action
  - tick 1892: recompute_ones_column
  - tick 1893: write_column_digit
  - tick 1894: action_feedback_enter_state_field
  - tick 1895: successor_bias_recall_next_action
  - tick 1896: move_math_focus
  - tick 1897: action_feedback_enter_state_field

### R2: 42 + 42
```text
  42
+ 42
----
  84
```
- category: `add_plain`; first: `84`; final: `84`; corrected: `False`
- stability/slip: `0.56` / `none`
- tick trace:
  - tick 1950: perceive_vertical_arithmetic_prompt
  - tick 1951: recall_vertical_process_schema
  - tick 1952: derive_cognitive_feelings
  - tick 1953: align_columns
  - tick 1954: action_feedback_enter_state_field
  - tick 1955: successor_bias_recall_next_action
  - tick 1956: draw_horizontal_line
  - tick 1957: action_feedback_enter_state_field
  - tick 1958: successor_bias_recall_next_action
  - tick 1959: move_math_focus
  - tick 1960: action_feedback_enter_state_field
  - tick 1961: successor_bias_recall_next_action
  - tick 1962: recompute_ones_column
  - tick 1963: execute_parameterized_count_step
  - tick 1964: execute_parameterized_count_step
  - tick 1965: write_column_digit
  - tick 1966: action_feedback_enter_state_field
  - tick 1967: successor_bias_recall_next_action

## 累计摘要

```json
{
  "practice_count": 48,
  "first_correct_count": 36,
  "first_correct_rate": 0.75,
  "final_correct_count": 48,
  "final_correct_rate": 1.0,
  "feedback_count": 60,
  "reward_count": 48,
  "punishment_count": 12,
  "revision_count": 12,
  "process_stability_event_count": 48,
  "retention_round_summary_count": 4,
  "inherited_event_count": 231,
  "new_event_count": 172,
  "cumulative_event_count": 403
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `loaded_math5_package`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `round_count_and_case_count`
- [x] `add_sub_case_count`
- [x] `carry_borrow_case_count`
- [x] `mostly_new_random_prompts`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `revision_events_recorded`
- [x] `reward_and_punishment_recorded`
- [x] `second_half_first_correct_improves`
- [x] `last_round_first_correct_improves`
- [x] `last_round_revision_decreases`
- [x] `all_rounds_final_correct`
- [x] `all_cases_have_vertical_trace`
- [x] `action_feedback_chain_visible`
- [x] `carry_cases_have_carry_one`
- [x] `borrow_cases_have_borrow_one`
- [x] `wrong_cases_have_punishment`
- [x] `revised_cases_have_reward`
- [x] `revised_cases_have_reread_recompute_replace`
- [x] `uses_cognitive_feeling_factory`
- [x] `no_lookup_or_teacher_answer_terms_in_package`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-7 多位数加减竖式: Math-6 若稳定通过, 下一步应测试同一列处理链是否能扩展到更多位数。
