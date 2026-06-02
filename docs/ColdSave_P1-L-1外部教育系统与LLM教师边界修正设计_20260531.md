# P1-L-1 外部教育系统与 LLM 教师边界修正设计

日期: 2026-05-31

## 1. 本轮修正目标

上一版 `SkillScaffoldController` 已经证明“技能脚手架可以用软驱动力让 AP 写完后回读、局部修订、内部提交”。但它被放进 `core/action` 并由 runtime 默认实例化, 这会让边界变得不够干净: 教师系统像是 AP 核心的一部分。

本轮要修正为:

```text
外部教育系统 / LLM 教师 / 人类教师 / 临时规则老师
    -> 产生教育介入事件
AP runtime
    -> 只接收通用教育介入事件
    -> 把其中的状态项、行动软偏置、带参行动提示、反馈信号接入普通认知流程
AP 行动系统 / 状态池 / 记忆 / 反馈学习
    -> 自己决定是否执行, 并把执行结果变成可学习经验
```

教育系统不能直接写 AP 内部技能逻辑, 不能替 AP 生成最终答案, 不能绕过 planner / SafetyGate / actuator / feedback memory。

## 2. AP 哲学边界

### 2.1 AP 主体保持自由发展

AP 主体仍然由以下通用机制构成:

- 状态池统一承载外界输入、内源想法、行动节点、反馈节点、感受和情绪;
- Bn/Cn/C* 召回和预测给出当前直觉;
- planner 根据状态场、感受、后果评估、行动记忆和软偏置形成行动 drive;
- actuator 执行被选中的行动;
- 行动反馈进入状态池和 ActionOutcomeMemory, 影响以后倾向。

教师只能改变“这一刻有哪些提示/鼓励/纠偏信号进入现场”, 不能改写 AP 的认知规则。

### 2.2 所有教育介入也必须是一等 SA

教育提示不是隐形控制量。它应以可观察、可记忆、可疲劳、可召回的形式进入状态场:

```text
education_hint::*      老师提示当前应该关注什么
action::* + params     老师建议尝试的带参行动
signal::reward         老师奖励
signal::punishment     老师惩罚
signal::correctness    老师确认“这样是对的”
```

这些对象不因为“来自教师”而被排除。AP 以后可以记得“当时老师提示我回读, 我回读后发现错字并修好了”, 这才像人类学习。

### 2.3 教师是脚手架, 不是答案脚本

教育系统可以:

- 给 `action::text_reread` 加一点 drive;
- 给 `action::text_replace` 提供 span/new_text 参数;
- 给 `action::move_gaze_to` 提供 x/y 或 bbox 参数;
- 在成功后给 reward/correctness;
- 在危险或错误后给 punishment/pressure;
- 给状态池放入低能量 `education_hint::*` 作为当前教学上下文。

教育系统不应该:

- 直接修改状态池内部结构;
- 直接改 MemoryStore;
- 直接把最终文本写进输出;
- 关闭行动竞争、疲劳、SafetyGate;
- 把固定技能永久硬编码到 AP runtime。

## 3. 通用教育介入协议

一次介入建议采用统一结构:

```json
{
  "schema_id": "education_intervention/v1",
  "source": "external_teacher",
  "teacher_kind": "human|rule_scaffold|llm",
  "goal": "当前教学目标",
  "state_items": [],
  "action_biases": [],
  "feedback": {},
  "notes": []
}
```

### 3.1 state_items

`state_items` 是进入状态场的教育提示, 示例:

```json
{
  "sa_label": "education_hint::reread_before_commit",
  "family": "education_intervention",
  "source_type": "external_teacher",
  "real_energy": 0.18,
  "cognitive_pressure": 0.07,
  "anchor_meta": {
    "meaning": "teacher_hint_not_hard_gate"
  }
}
```

作用: 让 AP 能感到“老师刚才在提示这件事”, 并能把它作为经验的一部分学习。

### 3.2 action_biases

`action_biases` 是软驱动力/带参行动建议, 示例:

```json
{
  "action_id": "action::text_replace",
  "drive_delta": 0.82,
  "params": {
    "span": [2, 3],
    "new_text": "欢",
    "reason": "teacher_hint_fix_recent_mismatch"
  },
  "notes": [
    "education_intervention_bias",
    "soft_drive_bias_only",
    "parameterized_action_hint"
  ]
}
```

作用: 让 planner 把这个行动纳入竞争。若 drive 不够、冲突域中有更强行动、或 SafetyGate 阻止, 它仍可不执行。

### 3.3 feedback

`feedback` 是奖励/惩罚/正确性信号, 示例:

```json
{
  "reward": 0.35,
  "punishment": 0.0,
  "correctness": 0.48,
  "confidence": 0.84,
  "source": "education::llm_teacher"
}
```

作用: 进入现有外部反馈队列, 合并到行动反馈学习链路。它影响以后行动倾向, 但不直接改概念空间。

## 4. LLM 教师的定位

LLM 教师不是 AP 的大脑, 而是外部老师。它看到:

- 当前教学目标;
- 已经教过的“积木”;
- 当前状态池摘要;
- 草稿/视觉/音频/行动反馈摘要;
- AP 允许被提示的行动列表。

它输出:

- 本 tick 是否要提示;
- 提示哪个行动;
- 是否带参数;
- 是否给奖励/惩罚/正确性;
- 给小白可读的教学理由。

系统提示词必须强调:

1. AP 像刚开始学习语言和行动的婴儿, 不默认理解词义;
2. 只能给“教学介入”, 不能直接替 AP 完成任务;
3. 优先鼓励 AP 利用已教过的积木组合;
4. 如果 AP 做出没直接教过但合理的新组合, 应给予鼓励;
5. 输出严格 JSON, 方便白箱审计。

## 5. 泛化实验预期

教育协议的长期路线不是“背答案”, 而是:

```text
照猫画虎
-> 局部替换
-> 多积木组合
-> 带参行动迁移
-> 自己试错
-> 教师奖励合理的新组合
-> AP 后天行动记忆和状态召回固化
```

示例:

- 教过“苹果图像 -> 苹果文字”;
- 教过“香蕉图像 -> 黄色”;
- 教过“看到不确定对象时回看/比较/再写”;
- 后面出现“黄苹果”;
- 若 AP 状态池同时召回苹果和黄色/香蕉, 并写出“黄色苹果”或类似新组合;
- 教师只给 correctness/reward, 不写答案;
- 多次后, AP 可能把“颜色 + 物体”组合模式学成自己的经验。

这就是 AP 的拟人泛化路径: 不是一次性预训练出所有能力, 而是在持续认知中把经验积木重新组合。

## 6. 验收标准

| 验收项 | 通过标准 |
|---|---|
| 边界 | `core/runtime` 不默认实例化具体技能脚手架 |
| 通用性 | runtime 可接收任意 `education_intervention/v1` |
| 软介入 | action bias 只影响 drive, 不绕过 planner |
| 带参行动 | params 进入 selected action / action item / actuator trace |
| 一等 SA | education hint / action / feedback 进入状态场或反馈链 |
| LLM 安全 | key 只从环境变量读取, 不写入代码/报告/JSON |
| 可替换 | fake client、qwen、gpt-mini、人类教师都走同一协议 |
| 回归 | P1-L-1 训练实验与文本行动回归测试通过 |

