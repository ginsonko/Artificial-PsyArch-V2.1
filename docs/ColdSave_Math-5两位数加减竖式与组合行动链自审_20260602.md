# APV2.1 Math-5 两位数加减竖式与组合行动链自审

日期: 2026-06-02

## 审查结论

Math-5 的设计方向符合当前 APV2.1 哲学，但必须严格守住以下边界:

- 不把竖式写成题库答案表。
- 不在 teacher-off 阶段通过教师注入结果或参数。
- 不把 `action_chain::*` 变成硬调度器。
- 不把组合行动抽象说成“凭空长出新器官”。更准确说法是: 先通过行动反馈链隐式形成习惯，再可选地抽取为更容易召回的经验 SA。

## 对“自己长出组合行动 SA”的评估

用户提出的思路逻辑通顺:

```text
快系统召回某个行动
-> 行动执行
-> 行动反馈进入状态池
-> 行动反馈与当前外源/内源/感受共同触发下一步后继偏置
-> 下一步行动执行
-> 新反馈继续进入状态池
```

这可以在没有显式组合行动节点的情况下，表现出“流畅技能链”。它和人类的习惯动作很像: 熟练后并不是每一步都慢系统显式规划，而是一个反馈接一个反馈地往下走。

但它不能完全替代显式行动接口:

- 教师教学需要可观察、可奖励、可纠错的动作边界。
- 技能包迁移需要能导出的稳定经验材料。
- 白箱审计需要能解释“为什么下一步是这个动作”。
- 开放世界中需要参数化行动，不是裸行动名。

因此更稳妥的路线是:

1. 底层保留简单、带参、可反馈的原子行动。
2. 重复练习时靠快系统/后继偏置形成隐式链。
3. 高成功链条可抽取成 `process_schema` / `action_chain`。
4. 抽取物只是软偏置，不是硬规则。

## 风险 1: 竖式过程变成脚本

风险:

如果代码直接按固定顺序执行 align/draw/focus/count/write，就会像外部脚本，不像 AP 学来的动作。

缓解:

- trace 明确记录每一步的 `action_feedback::*` 进入状态场。
- 记录 `successor_bias_recall_next_action`，表示下一步动作来自反馈后的后继偏置。
- `action_chain_abstraction_events` 标明它是从重复成功链条抽取的软经验，而不是必执行调度器。
- 验收时要求 teacher-off prompt signal 为空。

## 风险 2: 奖惩变成答案注入

风险:

如果奖励/惩罚携带正确结果，就会破坏教育退火哲学。

缓解:

- 奖惩事件只记录 reward/punishment、提交结果、反馈 SA。
- 修订来自回读竖式草稿与重算受影响列。
- 经验包不得出现 `teacher_answer`、`answer_param`、`lookup_answer` 等字段。

## 风险 3: 组合行动抽象过早

风险:

如果第一次成功就固化 `action_chain`，会过拟合。

缓解:

- 本轮只把 `action_chain` 当作“可抽取证据材料”。
- 抽取说明中保留 fatigue/decay/reward/punishment 修正空间。
- 后续 Math-6/Math-7 需要用随机题和保持曲线检验稳定性。

## 风险 4: 数学能力过度宣称

Math-5 通过后，只能说:

- 两位数加减竖式过程链在受控场景中可行。
- 进位/借位/列对齐/回读修订可以进入累计经验包。
- 组合行动链可以作为 AP 技能生长机制的可审计雏形。

不能说:

- 已掌握任意位数四则运算。
- 已证明 AGI。
- 已摆脱所有工程脚手架。

## 验收补充

本轮必须跑:

```text
python scripts\run_math5_vertical_two_digit_add_sub.py
python -m py_compile experiments\math5_vertical_two_digit_add_sub.py scripts\run_math5_vertical_two_digit_add_sub.py tests\test_math5_vertical_two_digit_add_sub.py
python -m pytest -q tests\test_math5_vertical_two_digit_add_sub.py
python -m pytest -q tests\test_p1m1_skill_scaffold_protocol_v2.py tests\test_p1m2_cognitive_feeling_factory.py tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py
```

如果其中任何一项失败，不能宣称 Math-5 通过。
