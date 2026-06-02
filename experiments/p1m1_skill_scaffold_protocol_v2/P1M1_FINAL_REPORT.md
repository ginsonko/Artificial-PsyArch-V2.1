# APV2.1 P1-M-1 通用技能脚手架协议 v2

P1-M-1 验证通用 Skill Scaffold Protocol v2: 同一教育协议能服务文本草稿、数学数数、视觉搜索三类技能, 并能从强辅助退火到 teacher-off。

## 结论

- 总体验收: PASS
- AP core 统一接收 `education_intervention/v1`, 教师只提供 state_items/action_biases/feedback。
- 协议标签: teacher-off / soft bias / all-SA / parameterized action / external teacher, not AP core。
- 同一个 controller 支持草稿回读、数学数数、视觉搜索三类 skill spec。
- 强辅助阶段能输出 state_items/action_biases/feedback。
- feedback_only 阶段只保留反馈, 不给行动参数提示。
- teacher-off 阶段输出零 state_items、零 action_biases、零 feedback。
- 多轮成功观测后 effective_strength 下降, 形成退火。

## 小白解释

这一步不是教会 AP 某一道题, 而是做一个通用教师接口。以后老师可以临时教聊天、数学、游戏、桌面操作等技能; AP 接收到的仍然只是可竞争的提示、行动倾向和奖惩反馈。

如果每个技能都写一个专用控制器, 系统会变成规则集合。P1-M-1 把课程、阶段、积木、退火和 teacher-off 边界抽象成同一协议, 为开放世界短期上岗训练打底。

## 哲学护栏
- 通用为主: 领域内容只写在 skill spec 数据里, controller 不写数学/视觉/草稿特例分支。
- 软偏置: 教师只输出 state_items/action_biases/feedback, AP core 仍通过 planner、状态池、奖惩学习自行竞争。
- teacher-off: 关闭阶段必须输出零 state_items、零 action_biases、零 feedback。
- 全 SA 一等公民: 教师提示、数量、视觉线索、行动参数、反馈都可作为带来源的状态材料。
- 不硬编码答案: teacher-off 不携带答案参数; 强辅助阶段也只演示积木与行动过程。

## 三类技能证据
### 草稿回读后再提交
- skill_id: `skill::draft_reread_before_commit`
- domain_tags: text, draft, revision
- building_blocks: 可见草稿, 回读行动, 局部替换行动, 提交行动
- effective_strength: 0.88 -> 0.3283
- teacher_off_boundary: {'schema_id': 'skill_scaffold_teacher_off_boundary/v2', 'skill_id': 'skill::draft_reread_before_commit', 'phase_id': 'teacher_off', 'active': True, 'state_item_count': 0, 'action_bias_count': 0, 'has_feedback': False, 'passed': True}

### 数学数数基础
- skill_id: `skill::math_counting_basics`
- domain_tags: math, quantity, counting
- building_blocks: 数字符号, 数量对象, 前后继关系, 带参数数数行动, 写数字行动
- effective_strength: 0.88 -> 0.3283
- teacher_off_boundary: {'schema_id': 'skill_scaffold_teacher_off_boundary/v2', 'skill_id': 'skill::math_counting_basics', 'phase_id': 'teacher_off', 'active': True, 'state_item_count': 0, 'action_bias_count': 0, 'has_feedback': False, 'passed': True}

### 视觉搜索与视焦点移动
- skill_id: `skill::visual_search_focus`
- domain_tags: vision, gaze, search
- building_blocks: 目标颜色, 视线移动参数, 扫视视野, 检查目标
- effective_strength: 0.88 -> 0.3283
- teacher_off_boundary: {'schema_id': 'skill_scaffold_teacher_off_boundary/v2', 'skill_id': 'skill::visual_search_focus', 'phase_id': 'teacher_off', 'active': True, 'state_item_count': 0, 'action_bias_count': 0, 'has_feedback': False, 'passed': True}

## 阶段表
- 草稿回读后再提交: strong=1/1/True, feedback_only=0/0/True, teacher_off=0/0/False, strength=0.88->0.3283
- 数学数数基础: strong=2/2/True, feedback_only=0/0/True, teacher_off=0/0/False, strength=0.88->0.3283
- 视觉搜索与视焦点移动: strong=1/2/True, feedback_only=0/0/True, teacher_off=0/0/False, strength=0.88->0.3283

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `three_domains_share_one_protocol`
- [x] `strong_scaffold_emits_all_three_signals`
- [x] `feedback_only_has_no_hints`
- [x] `teacher_off_has_zero_teacher_signal`
- [x] `mastery_anneals_effective_strength`
- [x] `parameterized_actions_preserved`
- [x] `philosophy_terms_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

P1-M-2 认知感受通道工厂或 Math-0 数字/数量/顺序积木: 数学和开放世界技能都需要数量把握感、证据缺口感、步骤闭合感、计算压力等统一 feeling SA, 否则后续实验容易靠任务脚手架而不是 AP 自己的认知隐变量泛化。

边界: P1-M-1 证明的是通用教育协议底座, 不是证明 AP 已经会完整小学数学或真实桌面操作。
