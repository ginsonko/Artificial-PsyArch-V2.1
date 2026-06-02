# APV2.1 Math-7 多位数竖式跨列传播与列处理链

Math-7 验证 APV2.1 的竖式列处理链能从两位数扩展到三/四位数, 并处理多列进位、连续借位和跨零借位。

## 结论

- 总体验收: PASS
- 练习题: 16
- 加法/减法: 8/8
- 三位/四位: 7/9
- 多列传播/跨零借位: 10/3
- 最终正确: 16/16
- 修订次数: 9
- reward_count/punishment_count: 16/9
- 累计经验包: `H:\AP原型实验第二期\APV2.1版本原型测试\experiments\math7_multi_digit_vertical_add_sub\math7_skill_experience_package_v7.json`
- 累计策略: `cumulative_skill_experience_multi_digit_vertical_column_chain_only`
- 边界: 本轮是 3/4 位受控多位数竖式, 还不是任意位数或完整小学数学。

## 小白解释

这一步像孩子把两位数竖式扩展到更多位: 仍然从个位开始, 一列一列往左看, 有进位或借位就把影响带到下一列。

经验包保存 column_index/place_value 参数化过程、跨列传播、回读修订和奖惩, 不保存题目答案表。

证明同一个列处理链已经能在受控场景中扩展到三位数和四位数, 包括连续进位、连续借位和跨零借位。

## 哲学护栏
- 通用为主: 多位数来自同一列处理链的 column_index/place_value 参数化扩展, 不是新增题库答案规则。
- all-SA: 列、位值、行动、行动反馈、carry/borrow、认知感受、奖惩都可以进入状态场。
- soft bias: repeat_column_chain 是软后继偏置, 不是硬循环调度器。
- teacher-off: 多位数 prompt 阶段零 state_items、零 action_biases、零 feedback; 奖惩只在行动后出现。
- parameterized action: move/write/propagate/recompute/replace 全部保留 column/place/carry/borrow 参数。
- persistence boundary: v7 累计包保存跨列传播过程与后果, 不保存题目答案表。

## 典型题目
### 234 + 125
```text
  234
+ 125
-----
  359
```
- columns: `3`; carry: `0`; borrow: `0`
- first: `359`; final: `359`; corrected: `False`; slip: `none`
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
  - tick 1318: successor_bias_recall_next_column_action
  - tick 1319: compute_column_sum
  - tick 1320: write_column_digit
  - tick 1321: action_feedback_enter_state_field
  - tick 1322: successor_bias_recall_next_column_action
  - tick 1323: move_math_focus

### 678 + 459
```text
  678
+ 459
-----
 1137
```
- columns: `4`; carry: `3`; borrow: `0`
- first: `137`; final: `1137`; corrected: `True`; slip: `drop_highest_carry`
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
  - tick 1407: compute_column_sum
  - tick 1408: propagate_carry
  - tick 1409: write_column_digit
  - tick 1410: action_feedback_enter_state_field
  - tick 1411: successor_bias_recall_next_column_action
  - tick 1412: move_math_focus
  - tick 1413: action_feedback_enter_state_field
  - tick 1414: successor_bias_recall_next_column_action
  - tick 1415: compute_column_sum
  - tick 1416: propagate_carry
  - tick 1417: write_column_digit
  - tick 1418: action_feedback_enter_state_field

### 909 + 108
```text
  909
+ 108
-----
 1017
```
- columns: `4`; carry: `2`; borrow: `0`
- first: `1017`; final: `1017`; corrected: `False`; slip: `none`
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
  - tick 1502: compute_column_sum
  - tick 1503: propagate_carry
  - tick 1504: write_column_digit
  - tick 1505: action_feedback_enter_state_field
  - tick 1506: successor_bias_recall_next_column_action
  - tick 1507: move_math_focus
  - tick 1508: action_feedback_enter_state_field
  - tick 1509: successor_bias_recall_next_column_action
  - tick 1510: compute_column_sum
  - tick 1511: write_column_digit
  - tick 1512: action_feedback_enter_state_field
  - tick 1513: successor_bias_recall_next_column_action

### 1205 + 337
```text
 1205
+ 337
-----
 1542
```
- columns: `4`; carry: `1`; borrow: `0`
- first: `1541`; final: `1542`; corrected: `True`; slip: `ones_digit_slip`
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
  - tick 1598: propagate_carry
  - tick 1599: write_column_digit
  - tick 1600: action_feedback_enter_state_field
  - tick 1601: successor_bias_recall_next_column_action
  - tick 1602: move_math_focus
  - tick 1603: action_feedback_enter_state_field
  - tick 1604: successor_bias_recall_next_column_action
  - tick 1605: compute_column_sum
  - tick 1606: write_column_digit
  - tick 1607: action_feedback_enter_state_field
  - tick 1608: successor_bias_recall_next_column_action

### 4567 + 2384
```text
 4567
+2384
-----
 6951
```
- columns: `4`; carry: `2`; borrow: `0`
- first: `7051`; final: `6951`; corrected: `True`; slip: `middle_digit_slip`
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
  - tick 1698: action_feedback_enter_state_field
  - tick 1699: successor_bias_recall_next_column_action
  - tick 1700: compute_column_sum
  - tick 1701: propagate_carry
  - tick 1702: write_column_digit
  - tick 1703: action_feedback_enter_state_field

### 999 + 1
```text
  999
+   1
-----
 1000
```
- columns: `4`; carry: `3`; borrow: `0`
- first: `0`; final: `1000`; corrected: `True`; slip: `drop_highest_carry`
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
  - tick 1793: action_feedback_enter_state_field
  - tick 1794: successor_bias_recall_next_column_action
  - tick 1795: compute_column_sum
  - tick 1796: propagate_carry
  - tick 1797: write_column_digit
  - tick 1798: action_feedback_enter_state_field

### 305 + 470
```text
  305
+ 470
-----
  775
```
- columns: `3`; carry: `0`; borrow: `0`
- first: `775`; final: `775`; corrected: `False`; slip: `none`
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
  - tick 1882: compute_column_sum
  - tick 1883: write_column_digit
  - tick 1884: action_feedback_enter_state_field
  - tick 1885: successor_bias_recall_next_column_action
  - tick 1886: move_math_focus
  - tick 1887: action_feedback_enter_state_field
  - tick 1888: successor_bias_recall_next_column_action
  - tick 1889: compute_column_sum
  - tick 1890: write_column_digit
  - tick 1891: action_feedback_enter_state_field
  - tick 1892: successor_bias_recall_next_column_action
  - tick 1893: move_math_focus

### 823 + 76
```text
  823
+  76
-----
  899
```
- columns: `3`; carry: `0`; borrow: `0`
- first: `899`; final: `899`; corrected: `False`; slip: `none`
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
  - tick 1978: write_column_digit
  - tick 1979: action_feedback_enter_state_field
  - tick 1980: successor_bias_recall_next_column_action
  - tick 1981: move_math_focus
  - tick 1982: action_feedback_enter_state_field
  - tick 1983: successor_bias_recall_next_column_action
  - tick 1984: compute_column_sum
  - tick 1985: write_column_digit
  - tick 1986: action_feedback_enter_state_field
  - tick 1987: successor_bias_recall_next_column_action
  - tick 1988: move_math_focus

### 456 - 123
```text
  456
- 123
-----
  333
```
- columns: `3`; carry: `0`; borrow: `0`
- first: `333`; final: `333`; corrected: `False`; slip: `none`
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
  - tick 2072: compute_column_difference
  - tick 2073: write_column_digit
  - tick 2074: action_feedback_enter_state_field
  - tick 2075: successor_bias_recall_next_column_action
  - tick 2076: move_math_focus
  - tick 2077: action_feedback_enter_state_field
  - tick 2078: successor_bias_recall_next_column_action
  - tick 2079: compute_column_difference
  - tick 2080: write_column_digit
  - tick 2081: action_feedback_enter_state_field
  - tick 2082: successor_bias_recall_next_column_action
  - tick 2083: move_math_focus

### 732 - 468
```text
  732
- 468
-----
  264
```
- columns: `3`; carry: `0`; borrow: `2`
- first: `274`; final: `264`; corrected: `True`; slip: `missing_borrow_chain`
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
  - tick 2167: propagate_borrow
  - tick 2168: compute_column_difference
  - tick 2169: write_column_digit
  - tick 2170: action_feedback_enter_state_field
  - tick 2171: successor_bias_recall_next_column_action
  - tick 2172: move_math_focus
  - tick 2173: action_feedback_enter_state_field
  - tick 2174: successor_bias_recall_next_column_action
  - tick 2175: propagate_borrow
  - tick 2176: compute_column_difference
  - tick 2177: write_column_digit
  - tick 2178: action_feedback_enter_state_field

### 1002 - 789
```text
 1002
- 789
-----
  213
```
- columns: `4`; carry: `0`; borrow: `3`
- first: `223`; final: `213`; corrected: `True`; slip: `missing_borrow_chain`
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
  - tick 2262: propagate_borrow
  - tick 2263: propagate_borrow
  - tick 2264: propagate_borrow
  - tick 2265: compute_column_difference
  - tick 2266: write_column_digit
  - tick 2267: action_feedback_enter_state_field
  - tick 2268: successor_bias_recall_next_column_action
  - tick 2269: move_math_focus
  - tick 2270: action_feedback_enter_state_field
  - tick 2271: successor_bias_recall_next_column_action
  - tick 2272: compute_column_difference
  - tick 2273: write_column_digit

### 5000 - 1234
```text
 5000
-1234
-----
 3766
```
- columns: `4`; carry: `0`; borrow: `3`
- first: `3866`; final: `3766`; corrected: `True`; slip: `middle_digit_slip`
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
  - tick 2357: propagate_borrow
  - tick 2358: propagate_borrow
  - tick 2359: propagate_borrow
  - tick 2360: compute_column_difference
  - tick 2361: write_column_digit
  - tick 2362: action_feedback_enter_state_field
  - tick 2363: successor_bias_recall_next_column_action
  - tick 2364: move_math_focus
  - tick 2365: action_feedback_enter_state_field
  - tick 2366: successor_bias_recall_next_column_action
  - tick 2367: compute_column_difference
  - tick 2368: write_column_digit

### 803 - 517
```text
  803
- 517
-----
  286
```
- columns: `3`; carry: `0`; borrow: `2`
- first: `296`; final: `286`; corrected: `True`; slip: `missing_borrow_chain`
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
  - tick 2453: propagate_borrow
  - tick 2454: compute_column_difference
  - tick 2455: write_column_digit
  - tick 2456: action_feedback_enter_state_field
  - tick 2457: successor_bias_recall_next_column_action
  - tick 2458: move_math_focus
  - tick 2459: action_feedback_enter_state_field
  - tick 2460: successor_bias_recall_next_column_action
  - tick 2461: compute_column_difference
  - tick 2462: write_column_digit
  - tick 2463: action_feedback_enter_state_field

### 920 - 456
```text
  920
- 456
-----
  464
```
- columns: `3`; carry: `0`; borrow: `2`
- first: `464`; final: `464`; corrected: `False`; slip: `none`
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
  - tick 2547: propagate_borrow
  - tick 2548: compute_column_difference
  - tick 2549: write_column_digit
  - tick 2550: action_feedback_enter_state_field
  - tick 2551: successor_bias_recall_next_column_action
  - tick 2552: move_math_focus
  - tick 2553: action_feedback_enter_state_field
  - tick 2554: successor_bias_recall_next_column_action
  - tick 2555: propagate_borrow
  - tick 2556: compute_column_difference
  - tick 2557: write_column_digit
  - tick 2558: action_feedback_enter_state_field

### 7654 - 3210
```text
 7654
-3210
-----
 4444
```
- columns: `4`; carry: `0`; borrow: `0`
- first: `4444`; final: `4444`; corrected: `False`; slip: `none`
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
  - tick 2642: compute_column_difference
  - tick 2643: write_column_digit
  - tick 2644: action_feedback_enter_state_field
  - tick 2645: successor_bias_recall_next_column_action
  - tick 2646: move_math_focus
  - tick 2647: action_feedback_enter_state_field
  - tick 2648: successor_bias_recall_next_column_action
  - tick 2649: compute_column_difference
  - tick 2650: write_column_digit
  - tick 2651: action_feedback_enter_state_field
  - tick 2652: successor_bias_recall_next_column_action
  - tick 2653: move_math_focus

### 4005 - 2789
```text
 4005
-2789
-----
 1216
```
- columns: `4`; carry: `0`; borrow: `3`
- first: `1215`; final: `1216`; corrected: `True`; slip: `ones_digit_slip`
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
  - tick 2743: successor_bias_recall_next_column_action
  - tick 2744: move_math_focus
  - tick 2745: action_feedback_enter_state_field
  - tick 2746: successor_bias_recall_next_column_action
  - tick 2747: compute_column_difference
  - tick 2748: write_column_digit

## 累计摘要

```json
{
  "practice_count": 16,
  "first_correct_count": 7,
  "first_correct_rate": 0.4375,
  "final_correct_count": 16,
  "final_correct_rate": 1.0,
  "feedback_count": 25,
  "reward_count": 16,
  "punishment_count": 9,
  "revision_count": 9,
  "multi_digit_place_value_event_count": 1,
  "multi_digit_column_chain_event_count": 1,
  "multi_digit_carry_propagation_event_count": 1,
  "multi_digit_borrow_propagation_event_count": 1,
  "inherited_event_count": 403,
  "new_event_count": 54,
  "cumulative_event_count": 457
}
```

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `final_report_cold_save_exists`
- [x] `loaded_math6_package`
- [x] `cumulative_package_persisted`
- [x] `experience_events_accumulated`
- [x] `practice_case_count`
- [x] `add_sub_case_count`
- [x] `three_four_digit_case_count`
- [x] `multi_propagation_case_count`
- [x] `cross_zero_borrow_case_count`
- [x] `teacher_off_prompt_signals_empty`
- [x] `all_final_results_correct`
- [x] `revision_events_recorded`
- [x] `reward_and_punishment_recorded`
- [x] `all_cases_have_multi_digit_trace`
- [x] `all_cases_move_and_write_multiple_columns`
- [x] `addition_multi_carry_visible`
- [x] `subtraction_multi_borrow_visible`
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

Math-8 多位数随机保持曲线: Math-7 若稳定通过, 下一步应把多位数能力放入随机题流, 观察保持和迁移曲线。
