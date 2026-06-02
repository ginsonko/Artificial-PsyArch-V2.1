# APV2.1 Math-4 进位借位桥接与过程化计算

Math-4 验证 APV2.1 可以把逢十进一和不够借一作为一等 SA、带参行动和可回读过程经验累计起来。

## 结论

- 总体验收: PASS
- 练习题: 16
- 进位/借位: 8/8
- 最终正确: 16/16
- 修订次数: 6
- reward_count/punishment_count: 16/6
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math4_carry_borrow_process_bridge\math4_skill_experience_package_v4.json`
- 累计策略: `cumulative_skill_experience_process_feedback_revision_carry_borrow_only`
- 边界: 本轮不是完整竖式, 只是进位/借位桥接层。

## 小白解释

这一步像小孩开始学跨十: 8+7 不是直接背答案, 而是数到 9 后进一, 个位归零继续数; 13-8 不是直接背答案, 而是发现 3 不够减 8, 从十位借一再减。

经验包保存 carry/borrow 过程、带参行动、奖惩反馈和修订过程, 不是题目到答案的查表。

## 哲学护栏
- 通用为主: carry/borrow 是位值重组过程, 不是题目答案规则。
- all-SA: carry、borrow、位值、过程动作、奖励、惩罚、违和、不确定、步骤闭合都可作为状态场材料。
- soft bias: 奖惩写入经验, 只塑形未来行动倾向, 不直接替换结果。
- teacher-off: 练习题阶段零 state_items、零 action_biases、零 feedback; 反馈只在行动后出现。
- parameterized action: count/carry/borrow/write/replace/compose 全部保留参数。
- persistence boundary: v4 累计包保存过程与后果, 不保存题库答案。

## 典型题目
### 8 + 7
- kind: `carry_add`; first: `5`; final: `15`; corrected: `True`
- carry: `True`; borrow: `False`; slip: `missing_carry_marker`
- tick trace:
  - tick 700: perceive_arithmetic_prompt
  - tick 701: recall_process_schema
  - tick 702: derive_cognitive_feelings
  - tick 703: execute_parameterized_count_step
  - tick 704: carry_one
  - tick 705: execute_parameterized_count_step
  - tick 706: execute_parameterized_count_step
  - tick 707: execute_parameterized_count_step
  - tick 708: execute_parameterized_count_step
  - tick 709: execute_parameterized_count_step
  - tick 710: execute_parameterized_count_step
  - tick 711: write_carry_marker
  - tick 712: compose_result_candidate
  - tick 713: punishment_feedback
  - tick 714: reread_written_process
  - tick 715: recompute_carry_or_borrow
  - tick 716: execute_parameterized_count_step
  - tick 717: carry_one

### 9 + 4
- kind: `carry_add`; first: `13`; final: `13`; corrected: `False`
- carry: `True`; borrow: `False`; slip: `none`
- tick trace:
  - tick 750: perceive_arithmetic_prompt
  - tick 751: recall_process_schema
  - tick 752: derive_cognitive_feelings
  - tick 753: carry_one
  - tick 754: execute_parameterized_count_step
  - tick 755: execute_parameterized_count_step
  - tick 756: execute_parameterized_count_step
  - tick 757: execute_parameterized_count_step
  - tick 758: write_carry_marker
  - tick 759: compose_result_candidate
  - tick 760: reward_feedback
  - tick 761: reread_and_step_closure

### 6 + 8
- kind: `carry_add`; first: `13`; final: `14`; corrected: `True`
- carry: `True`; borrow: `False`; slip: `ones_digit_slip`
- tick trace:
  - tick 800: perceive_arithmetic_prompt
  - tick 801: recall_process_schema
  - tick 802: derive_cognitive_feelings
  - tick 803: execute_parameterized_count_step
  - tick 804: execute_parameterized_count_step
  - tick 805: execute_parameterized_count_step
  - tick 806: carry_one
  - tick 807: execute_parameterized_count_step
  - tick 808: execute_parameterized_count_step
  - tick 809: execute_parameterized_count_step
  - tick 810: execute_parameterized_count_step
  - tick 811: execute_parameterized_count_step
  - tick 812: write_carry_marker
  - tick 813: compose_result_candidate
  - tick 814: punishment_feedback
  - tick 815: reread_written_process
  - tick 816: recompute_carry_or_borrow
  - tick 817: execute_parameterized_count_step

### 7 + 6
- kind: `carry_add`; first: `13`; final: `13`; corrected: `False`
- carry: `True`; borrow: `False`; slip: `none`
- tick trace:
  - tick 850: perceive_arithmetic_prompt
  - tick 851: recall_process_schema
  - tick 852: derive_cognitive_feelings
  - tick 853: execute_parameterized_count_step
  - tick 854: execute_parameterized_count_step
  - tick 855: carry_one
  - tick 856: execute_parameterized_count_step
  - tick 857: execute_parameterized_count_step
  - tick 858: execute_parameterized_count_step
  - tick 859: execute_parameterized_count_step
  - tick 860: write_carry_marker
  - tick 861: compose_result_candidate
  - tick 862: reward_feedback
  - tick 863: reread_and_step_closure

### 5 + 9
- kind: `carry_add`; first: `14`; final: `14`; corrected: `False`
- carry: `True`; borrow: `False`; slip: `none`
- tick trace:
  - tick 900: perceive_arithmetic_prompt
  - tick 901: recall_process_schema
  - tick 902: derive_cognitive_feelings
  - tick 903: execute_parameterized_count_step
  - tick 904: execute_parameterized_count_step
  - tick 905: execute_parameterized_count_step
  - tick 906: execute_parameterized_count_step
  - tick 907: carry_one
  - tick 908: execute_parameterized_count_step
  - tick 909: execute_parameterized_count_step
  - tick 910: execute_parameterized_count_step
  - tick 911: execute_parameterized_count_step
  - tick 912: execute_parameterized_count_step
  - tick 913: write_carry_marker
  - tick 914: compose_result_candidate
  - tick 915: reward_feedback
  - tick 916: reread_and_step_closure

### 4 + 8
- kind: `carry_add`; first: `2`; final: `12`; corrected: `True`
- carry: `True`; borrow: `False`; slip: `missing_carry_marker`
- tick trace:
  - tick 950: perceive_arithmetic_prompt
  - tick 951: recall_process_schema
  - tick 952: derive_cognitive_feelings
  - tick 953: execute_parameterized_count_step
  - tick 954: execute_parameterized_count_step
  - tick 955: execute_parameterized_count_step
  - tick 956: execute_parameterized_count_step
  - tick 957: execute_parameterized_count_step
  - tick 958: carry_one
  - tick 959: execute_parameterized_count_step
  - tick 960: execute_parameterized_count_step
  - tick 961: execute_parameterized_count_step
  - tick 962: write_carry_marker
  - tick 963: compose_result_candidate
  - tick 964: punishment_feedback
  - tick 965: reread_written_process
  - tick 966: recompute_carry_or_borrow
  - tick 967: execute_parameterized_count_step

### 3 + 9
- kind: `carry_add`; first: `12`; final: `12`; corrected: `False`
- carry: `True`; borrow: `False`; slip: `none`
- tick trace:
  - tick 1000: perceive_arithmetic_prompt
  - tick 1001: recall_process_schema
  - tick 1002: derive_cognitive_feelings
  - tick 1003: execute_parameterized_count_step
  - tick 1004: execute_parameterized_count_step
  - tick 1005: execute_parameterized_count_step
  - tick 1006: execute_parameterized_count_step
  - tick 1007: execute_parameterized_count_step
  - tick 1008: execute_parameterized_count_step
  - tick 1009: carry_one
  - tick 1010: execute_parameterized_count_step
  - tick 1011: execute_parameterized_count_step
  - tick 1012: execute_parameterized_count_step
  - tick 1013: write_carry_marker
  - tick 1014: compose_result_candidate
  - tick 1015: reward_feedback
  - tick 1016: reread_and_step_closure

### 2 + 9
- kind: `carry_add`; first: `11`; final: `11`; corrected: `False`
- carry: `True`; borrow: `False`; slip: `none`
- tick trace:
  - tick 1050: perceive_arithmetic_prompt
  - tick 1051: recall_process_schema
  - tick 1052: derive_cognitive_feelings
  - tick 1053: execute_parameterized_count_step
  - tick 1054: execute_parameterized_count_step
  - tick 1055: execute_parameterized_count_step
  - tick 1056: execute_parameterized_count_step
  - tick 1057: execute_parameterized_count_step
  - tick 1058: execute_parameterized_count_step
  - tick 1059: execute_parameterized_count_step
  - tick 1060: carry_one
  - tick 1061: execute_parameterized_count_step
  - tick 1062: execute_parameterized_count_step
  - tick 1063: write_carry_marker
  - tick 1064: compose_result_candidate
  - tick 1065: reward_feedback
  - tick 1066: reread_and_step_closure

### 13 - 8
- kind: `borrow_subtract`; first: `3`; final: `5`; corrected: `True`
- carry: `False`; borrow: `True`; slip: `missing_borrow_regroup`
- tick trace:
  - tick 1100: perceive_arithmetic_prompt
  - tick 1101: recall_process_schema
  - tick 1102: derive_cognitive_feelings
  - tick 1103: borrow_one
  - tick 1104: execute_parameterized_count_step
  - tick 1105: execute_parameterized_count_step
  - tick 1106: execute_parameterized_count_step
  - tick 1107: execute_parameterized_count_step
  - tick 1108: execute_parameterized_count_step
  - tick 1109: execute_parameterized_count_step
  - tick 1110: execute_parameterized_count_step
  - tick 1111: execute_parameterized_count_step
  - tick 1112: write_borrow_regroup
  - tick 1113: compose_result_candidate
  - tick 1114: punishment_feedback
  - tick 1115: reread_written_process
  - tick 1116: recompute_carry_or_borrow
  - tick 1117: borrow_one

### 12 - 7
- kind: `borrow_subtract`; first: `5`; final: `5`; corrected: `False`
- carry: `False`; borrow: `True`; slip: `none`
- tick trace:
  - tick 1150: perceive_arithmetic_prompt
  - tick 1151: recall_process_schema
  - tick 1152: derive_cognitive_feelings
  - tick 1153: borrow_one
  - tick 1154: execute_parameterized_count_step
  - tick 1155: execute_parameterized_count_step
  - tick 1156: execute_parameterized_count_step
  - tick 1157: execute_parameterized_count_step
  - tick 1158: execute_parameterized_count_step
  - tick 1159: execute_parameterized_count_step
  - tick 1160: execute_parameterized_count_step
  - tick 1161: write_borrow_regroup
  - tick 1162: compose_result_candidate
  - tick 1163: reward_feedback
  - tick 1164: reread_and_step_closure

### 15 - 9
- kind: `borrow_subtract`; first: `5`; final: `6`; corrected: `True`
- carry: `False`; borrow: `True`; slip: `ones_digit_slip`
- tick trace:
  - tick 1200: perceive_arithmetic_prompt
  - tick 1201: recall_process_schema
  - tick 1202: derive_cognitive_feelings
  - tick 1203: borrow_one
  - tick 1204: execute_parameterized_count_step
  - tick 1205: execute_parameterized_count_step
  - tick 1206: execute_parameterized_count_step
  - tick 1207: execute_parameterized_count_step
  - tick 1208: execute_parameterized_count_step
  - tick 1209: execute_parameterized_count_step
  - tick 1210: execute_parameterized_count_step
  - tick 1211: execute_parameterized_count_step
  - tick 1212: execute_parameterized_count_step
  - tick 1213: write_borrow_regroup
  - tick 1214: compose_result_candidate
  - tick 1215: punishment_feedback
  - tick 1216: reread_written_process
  - tick 1217: recompute_carry_or_borrow

### 11 - 6
- kind: `borrow_subtract`; first: `5`; final: `5`; corrected: `False`
- carry: `False`; borrow: `True`; slip: `none`
- tick trace:
  - tick 1250: perceive_arithmetic_prompt
  - tick 1251: recall_process_schema
  - tick 1252: derive_cognitive_feelings
  - tick 1253: borrow_one
  - tick 1254: execute_parameterized_count_step
  - tick 1255: execute_parameterized_count_step
  - tick 1256: execute_parameterized_count_step
  - tick 1257: execute_parameterized_count_step
  - tick 1258: execute_parameterized_count_step
  - tick 1259: execute_parameterized_count_step
  - tick 1260: write_borrow_regroup
  - tick 1261: compose_result_candidate
  - tick 1262: reward_feedback
  - tick 1263: reread_and_step_closure

### 14 - 8
- kind: `borrow_subtract`; first: `6`; final: `6`; corrected: `False`
- carry: `False`; borrow: `True`; slip: `none`
- tick trace:
  - tick 1300: perceive_arithmetic_prompt
  - tick 1301: recall_process_schema
  - tick 1302: derive_cognitive_feelings
  - tick 1303: borrow_one
  - tick 1304: execute_parameterized_count_step
  - tick 1305: execute_parameterized_count_step
  - tick 1306: execute_parameterized_count_step
  - tick 1307: execute_parameterized_count_step
  - tick 1308: execute_parameterized_count_step
  - tick 1309: execute_parameterized_count_step
  - tick 1310: execute_parameterized_count_step
  - tick 1311: execute_parameterized_count_step
  - tick 1312: write_borrow_regroup
  - tick 1313: compose_result_candidate
  - tick 1314: reward_feedback
  - tick 1315: reread_and_step_closure

### 16 - 9
- kind: `borrow_subtract`; first: `6`; final: `7`; corrected: `True`
- carry: `False`; borrow: `True`; slip: `missing_borrow_regroup`
- tick trace:
  - tick 1350: perceive_arithmetic_prompt
  - tick 1351: recall_process_schema
  - tick 1352: derive_cognitive_feelings
  - tick 1353: borrow_one
  - tick 1354: execute_parameterized_count_step
  - tick 1355: execute_parameterized_count_step
  - tick 1356: execute_parameterized_count_step
  - tick 1357: execute_parameterized_count_step
  - tick 1358: execute_parameterized_count_step
  - tick 1359: execute_parameterized_count_step
  - tick 1360: execute_parameterized_count_step
  - tick 1361: execute_parameterized_count_step
  - tick 1362: execute_parameterized_count_step
  - tick 1363: write_borrow_regroup
  - tick 1364: compose_result_candidate
  - tick 1365: punishment_feedback
  - tick 1366: reread_written_process
  - tick 1367: recompute_carry_or_borrow

### 10 - 7
- kind: `borrow_subtract`; first: `3`; final: `3`; corrected: `False`
- carry: `False`; borrow: `True`; slip: `none`
- tick trace:
  - tick 1400: perceive_arithmetic_prompt
  - tick 1401: recall_process_schema
  - tick 1402: derive_cognitive_feelings
  - tick 1403: borrow_one
  - tick 1404: execute_parameterized_count_step
  - tick 1405: execute_parameterized_count_step
  - tick 1406: execute_parameterized_count_step
  - tick 1407: execute_parameterized_count_step
  - tick 1408: execute_parameterized_count_step
  - tick 1409: execute_parameterized_count_step
  - tick 1410: execute_parameterized_count_step
  - tick 1411: write_borrow_regroup
  - tick 1412: compose_result_candidate
  - tick 1413: reward_feedback
  - tick 1414: reread_and_step_closure

### 18 - 9
- kind: `borrow_subtract`; first: `9`; final: `9`; corrected: `False`
- carry: `False`; borrow: `True`; slip: `none`
- tick trace:
  - tick 1450: perceive_arithmetic_prompt
  - tick 1451: recall_process_schema
  - tick 1452: derive_cognitive_feelings
  - tick 1453: borrow_one
  - tick 1454: execute_parameterized_count_step
  - tick 1455: execute_parameterized_count_step
  - tick 1456: execute_parameterized_count_step
  - tick 1457: execute_parameterized_count_step
  - tick 1458: execute_parameterized_count_step
  - tick 1459: execute_parameterized_count_step
  - tick 1460: execute_parameterized_count_step
  - tick 1461: execute_parameterized_count_step
  - tick 1462: execute_parameterized_count_step
  - tick 1463: write_borrow_regroup
  - tick 1464: compose_result_candidate
  - tick 1465: reward_feedback
  - tick 1466: reread_and_step_closure

## 累计摘要

```json
{
  "practice_count": 16,
  "first_correct_count": 10,
  "first_correct_rate": 0.625,
  "final_correct_count": 16,
  "final_correct_rate": 1.0,
  "feedback_count": 22,
  "reward_count": 16,
  "punishment_count": 6,
  "revision_count": 6,
  "place_value_event_count": 2,
  "carry_skill_event_count": 1,
  "borrow_skill_event_count": 1,
  "inherited_event_count": 136,
  "new_event_count": 48,
  "cumulative_event_count": 184
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `loaded_math3_package`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `retains_zero_to_nine_digits`
- [x] `place_value_events_added`
- [x] `carry_and_borrow_skill_events_added`
- [x] `practice_case_count`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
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

Math-5 两位数加减竖式: Math-4 若稳定通过, 下一步可以把 place value、carry、borrow 接到正式列对齐和草稿竖式写入。
