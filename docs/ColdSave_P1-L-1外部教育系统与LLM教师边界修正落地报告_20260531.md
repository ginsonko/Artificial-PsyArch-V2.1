# P1-L-1 外部教育系统与 LLM 教师边界修正落地报告

日期: 2026-05-31

## 1. 本轮解决的问题

用户指出: 教育协议不应该写成 AP 内部技能逻辑。合理边界应是:

```text
外部教育系统判断场景
-> 注入状态提示 / 行动驱动力 / 带参行动提示 / 奖惩反馈
-> 这些介入进入 AP 状态池与行动链
-> AP 自己竞争、执行、反馈、学习
```

本轮已按这个方向修正。之前 `core/action/SkillScaffoldController` 被迁出 AP core, 现在它位于 `education.skill_scaffold`, 是外部教师端规则脚手架。AP runtime 只保留通用 `education_intervention/v1` 接收口。

## 2. 设计依据

### 2.1 对 AP 哲学的符合性

- 教师不是 AP 的大脑, 只是老师;
- 教师不直接写最终答案, 只给软提示;
- 教师提示也作为一等 SA 进入状态场;
- 带参行动如 `action::text_replace(span,new_text)` 会进入普通行动选择和 actuator trace;
- 奖励/惩罚/正确性进入原有 external feedback 与 ActionOutcomeMemory 链路;
- 关闭教师后, AP 仍依赖自己已经形成的行动后果记忆。

### 2.2 对 LLM 教师的定位

新增 LLM 教师适配器, 但它只是一种外部教师实现。它可以读取:

- 当前目标;
- 已经教过的“积木”;
- AP 当前 trace 摘要;
- 允许提示的 action_id 列表。

它只能输出:

- `state_items`;
- `action_biases`;
- `feedback`;
- `notes`。

它不能替 AP 直接完成任务, 也不能绕过 planner / SafetyGate / actuator。

## 3. 代码落地

### 3.1 新增外部教育模块

- `education/intervention.py`
  - `normalize_education_intervention(...)`
  - `EducationInterventionBuffer`
  - 负责把人类教师、规则脚手架、LLM 教师输出统一成 `education_intervention/v1`。

- `education/skill_scaffold.py`
  - `SkillScaffoldController`
  - 现在是外部规则教师, 不再属于 AP core action。
  - 产生 `state_items` 和 `action_biases`, 不执行行动。

- `education/llm_teacher.py`
  - `LLMTeacherConfig`
  - `LLMTeacherClient`
  - OpenAI-compatible `/v1/chat/completions` 适配器。
  - key 只从环境变量读取, public trace 只显示是否配置, 不显示 key。

### 3.2 Runtime 通用入口

修改 `core/runtime/engine.py`:

- 新增 `queue_education_intervention(...)`;
- `process_text_tick(...)` / `process_multimodal_tick(...)` 支持 `education_interventions`;
- 每 tick 消费教育介入:
  - `state_items` 写入状态池;
  - `action_biases` 合并到 planner 的软 drive bias;
  - `feedback` 合并到原有 external feedback 链路;
  - trace 中展示 `education_intervention`。

移除 runtime 默认实例化具体技能脚手架的逻辑。

### 3.3 实验更新

重写 `experiments/p1l1_skill_scaffold_draft_commit.py`:

- schema 升级为 `p1l1_external_teacher_skill_scaffold_draft_commit/v2`;
- 证据表述从“内部 scaffold”改为“外部教师”;
- 输出报告中文修复为干净 UTF-8;
- 最终内部提交内容: `我喜欢学习`;
- 明确 `text_commit` 只是内部草稿闭合 trace。

## 4. 安全处理

用户提供了真实 LLM key。本轮没有把 key 写入任何代码、文档、JSON、HTML、Markdown 或命令。

真实调用方式设计为环境变量:

```powershell
$env:APV21_LLM_TEACHER_BASE_URL="..."
$env:APV21_LLM_TEACHER_API_KEY="..."
$env:APV21_LLM_TEACHER_MODEL="qwen3-32b"
```

如需切换更强模型, 只改:

```powershell
$env:APV21_LLM_TEACHER_MODEL="gpt-5-mini"
```

注意: 传仓库前仍应做一次 secret scan。由于 key 已在对话里出现, 从安全习惯上建议后续正式公开前更换一次 key。

## 5. 验收结果

### 5.1 窄测试

```powershell
python -m pytest -q tests\test_p1l1_skill_scaffold_draft_commit.py
```

结果:

```text
8 passed, 1 warning
```

覆盖:

- 外部教师实验通过;
- 最终内部提交内容可见;
- 回读、局部 replace、内部 commit 细节存在;
- 教师只产生 soft bias;
- replace 提示带 span/new_text 参数;
- 关闭教师后仍有保持迹象;
- runtime 可消费通用 education intervention;
- LLM config public trace 不泄露 key。

### 5.2 文本行动回归

```powershell
python -m pytest -q tests\test_runtime_draft_satisfaction_local_edit.py tests\test_runtime_spontaneous_commit_satisfaction.py tests\test_runtime_short_sentence_writing_strategy.py tests\test_runtime_text_revision_strategy.py tests\test_p1l1_skill_scaffold_draft_commit.py
```

结果:

```text
24 passed, 1 warning
```

说明外部教师迁移没有破坏:

- 草稿满意度;
- 自发 commit;
- 短句写作策略;
- 局部编辑/回读/修订链路。

### 5.3 脚本与产物

```powershell
python scripts\run_p1l1_skill_scaffold_draft_commit.py
```

结果:

```json
{"passed": true, "final_committed_text": "我喜欢学习"}
```

产物:

- `experiments/p1l1_skill_scaffold_draft_commit/APV21_P1L1_skill_scaffold_draft_commit.html`
- `experiments/p1l1_skill_scaffold_draft_commit/APV21_P1L1_skill_scaffold_draft_commit.md`
- `experiments/p1l1_skill_scaffold_draft_commit/APV21_P1L1_skill_scaffold_summary.png`
- `experiments/p1l1_skill_scaffold_draft_commit/p1l1_skill_scaffold_draft_commit_latest.json`

### 5.4 编码与密钥检查

用 Python 按 UTF-8 读取产物, 确认:

- 真实内容中文正常;
- 未出现 `sk-`;
- 未出现已知乱码标记。

PowerShell `Get-Content` 在当前终端里仍可能把 UTF-8 中文显示成乱码, 这是终端编码显示问题, 不是文件内容问题。

## 6. 当前能力结论

本轮后, APV2.1 已具备一个更合理的教育协议雏形:

```text
外部老师观察
-> 给软提示/带参行动/奖惩
-> AP 自己执行和学习
-> 教师渐隐
-> AP 保留后天行动痕迹
```

这比“规则写死在 AP 内部”更像人类教育: 老师扶一把, 学生自己形成经验。

## 7. 下一步建议

下一步可以做 `P1-L-2`: LLM 教师假客户端/真实客户端双轨实验。

建议流程:

1. 先用 fake LLM teacher 固定输出, 验证 schema 与安全边界;
2. 再用 qwen3-32b 少量真实调用, 观察它能否稳定输出合法 JSON;
3. 若 qwen 不稳, 切到更强模型;
4. 做“积木教学 -> 新组合奖励”的泛化小实验, 例如:
   - 教苹果、香蕉、黄色、喜欢、学习;
   - 给未直接教过的组合;
   - 只奖励合理组合, 不直接给答案。

