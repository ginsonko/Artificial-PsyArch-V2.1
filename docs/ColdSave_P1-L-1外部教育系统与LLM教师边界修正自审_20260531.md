# P1-L-1 外部教育系统与 LLM 教师边界修正自审

日期: 2026-05-31

## 1. 自审结论

修正后的方向通过自审: 教育系统应作为 AP 外部老师存在, AP core 只暴露通用教育介入接收口。这样既能利用 LLM 的判断能力, 又不会把 LLM 变成 AP 的隐藏大脑。

## 2. 对 AP 哲学的检查

### 2.1 是否损伤“一等公民”原则

不损伤。教育提示、行动建议、奖励、惩罚都以 SA 或反馈事件进入系统。它们不被当作特殊黑箱控制, 而是和外界输入、内源想法、行动节点一样被 AP 认知。

### 2.2 是否过度硬编码

上一版风险较高, 因为 `SkillScaffoldController` 在 `core/action` 内部判断何时教。修正后风险降低:

- 技能脚手架迁出 core;
- runtime 不默认启用某个技能;
- 教师逻辑由外部对象产生 intervention;
- AP 只理解通用介入协议。

### 2.3 是否允许 AP 自己拒绝/改造老师建议

允许。教育 action bias 仍进 planner, 仍受 drive、冲突域、疲劳、SafetyGate、行动器参数约束影响。老师建议不是命令。

### 2.4 是否有助于泛化

有助于, 但前提是教师不直接奖励死答案, 而奖励:

- 合理的新组合;
- 正确的回读/比较/修订过程;
- 带参行动迁移;
- 自主探索后接近目标的行为。

这样 AP 学到的是“可复用的经验结构”, 不是某一句固定文本。

## 3. 安全与密钥审查

用户提供的真实 key 不能进入仓库、日志、实验产物或测试命令。本轮只能实现:

- 环境变量读取;
- fake client 验收;
- public trace 自动隐藏 key;
- 文档中只写变量名, 不写真实值。

真实调用由用户本机按需配置:

```powershell
$env:APV21_LLM_TEACHER_API_KEY="..."
$env:APV21_LLM_TEACHER_BASE_URL="..."
$env:APV21_LLM_TEACHER_MODEL="qwen3-32b"
```

## 4. 需要加强的点

1. 教师输出必须做 schema 归一化, 防止 LLM 乱写字段。
2. action bias 必须自动补充 `education_intervention_bias`、`soft_drive_bias_only` 注记。
3. 反馈必须走现有 external feedback 队列, 不新增旁路学习系统。
4. 实验必须证明关闭教师后仍有保持痕迹。
5. 报告必须明确 `text_commit` 是内部草稿闭合, 不是外部发送。

## 5. 通过后落地清单

1. 新增 `education/intervention.py`: 通用介入归一化和 trace。
2. 新增 `education/skill_scaffold.py`: 外部规则教师端脚手架。
3. 新增 `education/llm_teacher.py`: OpenAI-compatible LLM 教师适配器, 默认只从环境变量读取 key。
4. 修改 runtime: 移除内置 `SkillScaffoldController`, 加 `queue_education_intervention` 和每 tick 介入消费。
5. 修改 P1-L-1 实验: 外部教师生成 intervention, AP/ planner 消费 intervention。
6. 新增测试: runtime 无教师可运行, 教师介入可注入带参行动和反馈, fake LLM 可输出规范介入。

